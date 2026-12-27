"""Genera los notebooks de Kaggle del Modelo ROOT (regenerables).

Cómo llega el código a Kaggle: EMBEBIDO en el propio notebook. Este script
empaqueta src/ + data/ + configs/ en un zip, lo codifica en base64 y lo mete
en la primera celda; al ejecutarse, el notebook lo extrae a
/kaggle/working/modelo-root-code. Motivo: el cliente API disponible solo
habla JSON (no puede subir binarios a un dataset), no hay repo público aún,
y así el notebook es autocontenido y versionado con el código exacto que
ejecuta. Tamaño resultante: decenas de KB, muy por debajo de cualquier
límite razonable de notebook. Si algún día hay dataset de código, la celda
de arranque también busca un zip en /kaggle/input como alternativa.

Notebooks generados en kaggle/notebooks/:
  modelo-root-humo.ipynb           GPU T4x2, 15-30 min, datos sintéticos
  modelo-root-datos.ipynb          CPU, prepara tokenizador + bins (~6 GB)
  modelo-root-entrenamiento.ipynb  GPU T4x2, sesión larga reanudable

Uso: python kaggle/build_notebook.py
"""
from __future__ import annotations

import base64
import io
import json
import os
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notebooks")


def zip_codigo_b64() -> str:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for carpeta in ("src", "data", "configs"):
            base = os.path.join(RAIZ, carpeta)
            for nombre in sorted(os.listdir(base)):
                if nombre.endswith((".py", ".json", ".md")):
                    z.write(os.path.join(base, nombre),
                            arcname=f"{carpeta}/{nombre}")
    return base64.b64encode(buf.getvalue()).decode()


def celda_codigo(fuente: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": fuente.splitlines(keepends=True)}


def celda_md(fuente: str) -> dict:
    return {"cell_type": "markdown", "metadata": {},
            "source": fuente.splitlines(keepends=True)}


def notebook(celdas: list[dict]) -> dict:
    return {"cells": celdas, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python",
                       "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"}},
        "nbformat": 4, "nbformat_minor": 5}


def celda_arranque(b64: str) -> dict:
    trozos = "\n".join(f'    "{b64[i:i+100]}"'
                       for i in range(0, len(b64), 100))
    return celda_codigo(f'''# --- Arranque Modelo ROOT: extrae el código embebido en este notebook ---
import base64, glob, io, os, subprocess, sys, zipfile
CODIGO_B64 = (
{trozos}
)
DESTINO = "/kaggle/working/modelo-root-code"
os.makedirs(DESTINO, exist_ok=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode(CODIGO_B64))).extractall(DESTINO)
print("Código extraído en", DESTINO, sorted(os.listdir(DESTINO)), flush=True)
print("Python", sys.version.split()[0], flush=True)
# Dependencias pequeñas que la imagen de Kaggle suele traer ya.
for paquete, modulo in [("tokenizers", "tokenizers"), ("pyarrow", "pyarrow"),
                        ("huggingface_hub", "huggingface_hub"),
                        ("fsspec", "fsspec")]:
    try:
        __import__(modulo)
    except ImportError:
        print("Instalando", paquete)
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", paquete])
import torch
print("torch", torch.__version__, "| CUDA:", torch.cuda.is_available(),
      "| GPUs:", torch.cuda.device_count(), flush=True)
for i in range(torch.cuda.device_count()):
    p = torch.cuda.get_device_properties(i)
    print(f"  GPU {{i}}: {{p.name}} {{p.total_memory/1e9:.1f}} GB cap {{p.major}}.{{p.minor}}", flush=True)
''')


CELDA_HUMO = '''# --- Humo: entrena el 146M con datos sintéticos y mide ritmo real ---
# micro=4 (no 16): el 27-12-2026 el batch con micro=16 murió por CUDA OOM
# en SDPA (13,98 GiB en uso en cada T4 de 14,56 GiB). accum=32 mantiene
# los mismos 262.144 tokens/paso que se intentaron entonces.
import json, os, subprocess, sys, time, traceback
os.makedirs("/kaggle/working/humo", exist_ok=True)
nproc = max(1, torch.cuda.device_count())
print(f"[humo] GPUs detectadas: {nproc}", flush=True)
for i in range(nproc):
    p = torch.cuda.get_device_properties(i)
    libre, total = torch.cuda.mem_get_info(i)
    print(f"[humo] GPU {i}: {p.name} total {total/1e9:.1f} GB "
          f"libre {libre/1e9:.1f} GB", flush=True)
def lanzar(pasos, etiqueta):
    cmd = [sys.executable, "-m", "torch.distributed.run", "--standalone",
           f"--nproc_per_node={nproc}",
           f"{DESTINO}/src/train.py",
           "--config", f"{DESTINO}/configs/root-146m.json",
           "--data-dir", "/kaggle/working/humo/datos",
           "--out-dir", "/kaggle/working/humo/salida",
           "--resume", "auto", "--max-steps", str(pasos),
           "--micro-batch", "4", "--grad-accum", "32", "--synthetic"]
    print(etiqueta, " ".join(cmd), flush=True)
    t0 = time.time()
    env = dict(os.environ,
               PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True",
               PYTHONUNBUFFERED="1")
    r = subprocess.run(cmd, env=env)
    print(etiqueta, "código", r.returncode, f"{time.time()-t0:.0f} s",
          flush=True)
    if r.returncode != 0:
        raise RuntimeError(
            f"train.py falló con código {r.returncode}: el traceback "
            "completo está en la salida de arriba de esta celda")
try:
    lanzar(12, "[humo 1/2 entrenamiento]")
    lanzar(3, "[humo 2/2 reanudación]")  # debe continuar paso 12 -> 15
    metricas = [json.loads(l) for l in
                open("/kaggle/working/humo/salida/metrics.jsonl")]
    ultimas = metricas[-5:]
    resumen = {
      "gpus": torch.cuda.device_count(),
      "micro_batch": 4, "grad_accum": 32, "tokens_por_paso": 262144,
      "paso_final": metricas[-1]["paso"],
      "tokens_s_mediana_ultimos":
          sorted(m["tokens_s"] for m in ultimas)[len(ultimas)//2],
      "perdida_primera": metricas[0]["perdida_train"],
      "perdida_ultima": metricas[-1]["perdida_train"],
      "checkpoint_bytes":
          os.path.getsize("/kaggle/working/humo/salida/ckpt-last.pt"),
    }
    print("RESUMEN_HUMO_JSON", flush=True)
    print(json.dumps(resumen, indent=2), flush=True)
except Exception:
    print("=== ERROR EN EL HUMO: traceback completo ===", flush=True)
    traceback.print_exc()
    raise
'''

CELDA_DATOS = '''# --- Datos: tokenizador + bins uint16 desde Hugging Face (sesión CPU) ---
import json, os, subprocess, sys
cmd = [sys.executable, f"{DESTINO}/data/prepare_data.py",
       "--out", "/kaggle/working/datos"]
print(" ".join(cmd), flush=True)
r = subprocess.run(cmd)
assert r.returncode == 0, "prepare_data.py falló: revisa la salida"
manifiesto = json.load(open("/kaggle/working/datos/manifest.json"))
print("RESUMEN_DATOS_JSON")
print(json.dumps({k: v["tokens"] for k, v in manifiesto.items()}, indent=2))
for nombre in sorted(os.listdir("/kaggle/working/datos")):
    ruta = f"/kaggle/working/datos/{nombre}"
    print(nombre, f"{os.path.getsize(ruta)/1e9:.2f} GB")
'''

CELDA_ENTRENAMIENTO = '''# --- Entrenamiento por sesiones: reanuda y entrena hasta el límite ---
import glob, json, os, shutil, subprocess, sys
MAX_MINUTOS = 600          # < 12 h de sesión, con margen para guardar
CONFIG = "root-146m.json"  # o root-111m.json si el humo lo pide
# Datos: input adjunto (notebook de datos o dataset) o preparación al vuelo.
datos = None
for manifiesto in glob.glob("/kaggle/input/**/manifest.json", recursive=True):
    datos = os.path.dirname(manifiesto)
    break
if datos is None:
    datos = "/kaggle/working/datos"
    print("Sin datos adjuntos: preparando (quema tiempo de sesión GPU)...")
    r = subprocess.run([sys.executable, f"{DESTINO}/data/prepare_data.py",
                        "--out", datos])
    assert r.returncode == 0
print("Datos en", datos)
# Checkpoint anterior: salida de la sesión previa adjunta como input.
salida = "/kaggle/working/salida"
os.makedirs(salida, exist_ok=True)
if not os.path.exists(f"{salida}/ckpt-last.pt"):
    for ckpt in glob.glob("/kaggle/input/**/ckpt-last.pt", recursive=True):
        print("Copiando checkpoint anterior:", ckpt)
        shutil.copy(ckpt, f"{salida}/ckpt-last.pt")
        for extra in ("metrics.jsonl", "ckpt-best.pt"):
            origen = os.path.join(os.path.dirname(ckpt), extra)
            if os.path.exists(origen):
                shutil.copy(origen, f"{salida}/{extra}")
        break
nproc = max(1, torch.cuda.device_count())
tok = os.path.join(datos, "tokenizer.json")
cmd = [sys.executable, "-m", "torch.distributed.run", "--standalone",
       f"--nproc_per_node={nproc}", f"{DESTINO}/src/train.py",
       "--config", f"{DESTINO}/configs/{CONFIG}",
       "--data-dir", datos, "--out-dir", salida,
       "--resume", "auto", "--max-minutes", str(MAX_MINUTOS),
       "--tokenizer", tok if os.path.exists(tok) else ""]
print(" ".join(cmd), flush=True)
r = subprocess.run(cmd)
print("train.py terminó con código", r.returncode)
metricas = [json.loads(l) for l in open(f"{salida}/metrics.jsonl")]
print("RESUMEN_SESION_JSON")
print(json.dumps(metricas[-1], indent=2, ensure_ascii=False))
for nombre in sorted(os.listdir(salida)):
    print(nombre, f"{os.path.getsize(os.path.join(salida, nombre))/1e9:.2f} GB")
'''


def main() -> int:
    os.makedirs(SALIDA, exist_ok=True)
    b64 = zip_codigo_b64()
    print(f"Código embebido: {len(b64)/1024:.0f} KB en base64")
    libros = {
        "modelo-root-humo.ipynb": [
            celda_md("# Modelo ROOT — medición de humo\n\nEntrena el modelo "
                     "de 146 M con datos sintéticos en 2×T4, mide tokens/s "
                     "y memoria, guarda checkpoint y verifica la "
                     "reanudación. Objetivo: 15–30 min. Copia el bloque "
                     "`RESUMEN_HUMO_JSON` final de vuelta al coordinador."),
            celda_arranque(b64), celda_codigo(CELDA_HUMO)],
        "modelo-root-datos.ipynb": [
            celda_md("# Modelo ROOT — preparación de datos (CPU)\n\nDescarga "
                     "de Hugging Face por row-groups, entrena el "
                     "tokenizador BPE 32.768 y deja los bins uint16 "
                     "(~6 GB) en `/kaggle/working/datos`. Sin GPU: no quema "
                     "cuota. Al terminar, esta salida se adjunta como "
                     "input a las sesiones de entrenamiento (o se convierte "
                     "en dataset privado desde la UI)."),
            celda_arranque(b64), celda_codigo(CELDA_DATOS)],
        "modelo-root-entrenamiento.ipynb": [
            celda_md("# Modelo ROOT — entrenamiento por sesiones\n\nReanuda "
                     "del último checkpoint adjunto como input (o empieza "
                     "de cero), entrena hasta `MAX_MINUTOS` y deja "
                     "checkpoint + métricas + muestras en la salida. "
                     "Adjunta como inputs: el notebook de datos y la "
                     "sesión de entrenamiento anterior."),
            celda_arranque(b64), celda_codigo(CELDA_ENTRENAMIENTO)],
    }
    for nombre, celdas in libros.items():
        ruta = os.path.join(SALIDA, nombre)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(notebook(celdas), f, ensure_ascii=False, indent=1)
        print(ruta, f"{os.path.getsize(ruta)/1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
