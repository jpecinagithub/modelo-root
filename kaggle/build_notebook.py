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
  modelo-root-sft-datos.ipynb      CPU, datos SFT OASST2+Aya (2ª cuenta)
  modelo-root-sft.ipynb            GPU T4x2, ajuste por instrucciones

SFT (2026-12-29, segunda cuenta de Kaggle): la segunda cuenta no tiene la
salida de modelo-root-datos, así que el tokenizador DEFINITIVO
(server/data/tokenizer.json, 2,3 MB) va embebido en ambos notebooks SFT
(gzip+base64, ~0,54 MB) y se verifica por sha256 al extraer; si no
coincide, la celda aborta. Interfaz usada tal cual:
  python src/sft_data.py --out-dir DIR --tokenizer RUTA
      -> sft_train.jsonl, sft_val.jsonl, manifest-sft.json
  python src/train_sft.py --config configs/root-sft.json --data-dir DIR
      --out-dir DIR --init-from CKPT_BASE --max-minutes N
      --micro-batch 8 --grad-accum 4 --ce-chunk 2048 --compile
      --tokenizer RUTA

Uso: python kaggle/build_notebook.py
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import os
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notebooks")

# Tokenizador definitivo (docs/diagnostico-tokenizador.md): si el fichero
# local no da este hash, no se genera ningún notebook SFT.
TOKENIZADOR_RUTA = os.path.join(RAIZ, "server", "data", "tokenizer.json")
TOKENIZADOR_SHA256 = ("5d93d51e179fb3f5a44bf7f2ea448ab59995103bbf318e83a"
                      "906e303a0cb202c")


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


def tokenizador_b64() -> str:
    """Tokenizador definitivo en gzip+base64, verificado por sha256."""
    with open(TOKENIZADOR_RUTA, "rb") as f:
        crudo = f.read()
    sha = hashlib.sha256(crudo).hexdigest()
    assert sha == TOKENIZADOR_SHA256, (
        f"tokenizer.json local NO es el definitivo: sha256 {sha} != "
        f"{TOKENIZADOR_SHA256}; no se generan notebooks SFT")
    # mtime=0: gzip reproducible, el notebook no cambia entre builds.
    return base64.b64encode(gzip.compress(crudo, 9, mtime=0)).decode()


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
           "--micro-batch", "4", "--grad-accum", "32", "--synthetic",
           # Sin esto las métricas solo se registran cada 10 pasos y el
           # resumen veía un único registro (paso 10) el 27-12-2026.
           "--log-every-steps", "1"]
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

CELDA_HUMO2 = '''# --- Humo 2: ¿cuánto ritmo ganan las optimizaciones? (27-12-2026) ---
# El humo 1 dio 10.921 tok/s con micro=4 accum=32 (MFU ~8 % en 2xT4).
# Aquí se comparan variantes con los MISMOS 262.144 tokens/paso, cada una
# en su subproceso y su carpeta; si una desborda memoria, se anota y se
# sigue con la siguiente. Mediana de tokens/s de los pasos 6..10 (fuera
# arranque y compilación). Objetivo: decidir tamaño con el mejor ritmo.
import json, os, statistics, subprocess, sys, time, traceback
VARIANTES = [
  # nombre, micro, accum, pasos, env extra, args extra
  ("base_micro4",        4, 32, 10, {}, []),
  ("micro8",             8, 16, 10, {}, []),
  ("micro8_kv",          8, 16, 10, {"ROOT_SDPA_REPEAT_KV": "1"}, []),
  ("micro8_kv_ce",       8, 16, 10, {"ROOT_SDPA_REPEAT_KV": "1"},
   ["--ce-chunk", "2048"]),
  ("micro8_kv_ce_compile", 8, 16, 14, {"ROOT_SDPA_REPEAT_KV": "1"},
   ["--ce-chunk", "2048", "--compile"]),
]
nproc = max(1, torch.cuda.device_count())
print(f"[humo2] GPUs detectadas: {nproc}", flush=True)
resultados = {}
for nombre, micro, accum, pasos, env_extra, args_extra in VARIANTES:
    salida = f"/kaggle/working/humo2/{nombre}"
    os.makedirs(salida, exist_ok=True)
    cmd = [sys.executable, "-m", "torch.distributed.run", "--standalone",
           f"--nproc_per_node={nproc}",
           f"{DESTINO}/src/train.py",
           "--config", f"{DESTINO}/configs/root-146m.json",
           "--data-dir", "/kaggle/working/humo/datos",
           "--out-dir", salida,
           "--resume", "none", "--max-steps", str(pasos),
           "--micro-batch", str(micro), "--grad-accum", str(accum),
           "--synthetic", "--log-every-steps", "1"] + args_extra
    print(f"\\n=== [humo2] variante {nombre}: micro={micro} accum={accum} "
          f"{env_extra} {args_extra} ===", flush=True)
    env = dict(os.environ,
               PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True",
               PYTHONUNBUFFERED="1", **env_extra)
    t0 = time.time()
    r = subprocess.run(cmd, env=env)
    entrada = {"codigo": r.returncode, "segundos": round(time.time() - t0)}
    ruta_metricas = f"{salida}/metrics.jsonl"
    if r.returncode == 0 and os.path.exists(ruta_metricas):
        metricas = [json.loads(l) for l in open(ruta_metricas)]
        estables = [m["tokens_s"] for m in metricas if m["paso"] >= 6]
        entrada["tokens_s_mediana_pasos6plus"] = (
            int(statistics.median(estables)) if estables else None)
        entrada["tokens_s_por_paso"] = [m["tokens_s"] for m in metricas]
        entrada["perdida_ultima"] = metricas[-1]["perdida_train"]
    else:
        entrada["error"] = ("falló (mira la salida de arriba: OOM u otro); "
                            "se sigue con la siguiente variante")
    resultados[nombre] = entrada
    print(f"[humo2] {nombre}: {entrada}", flush=True)
print("\\nRESUMEN_HUMO2_JSON", flush=True)
print(json.dumps(resultados, indent=2), flush=True)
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

CELDA_ENTRENAMIENTO = '''# --- Entrenamiento en lote: reanuda y entrena hasta el límite ---
# Configuración final (humo 2, 27-12-2026): micro=8 accum=16 (262.144
# tokens/paso), ROOT_SDPA_REPEAT_KV=1, CE por trozos y torch.compile:
# mediana medida 28.375 tok/s en 2xT4. Sesiones de 570 min (9,5 h): tres
# sesiones cubren los 3.000 M tokens (~29,4 h GPU puras).
import glob, json, os, shutil, subprocess, sys
MAX_MINUTOS = 570
ESPERA_CHECKPOINT = False  # push_kernel.py --expect-resume lo pone a True
CONFIG = "root-146m.json"
# Datos SOLO como input adjunto (salida del notebook de datos): preparar
# datos en la sesión GPU quemaría cuota; sin manifiesto se aborta en
# segundos en vez de entrenar sin datos o desde cero por accidente.
datos = None
for manifiesto in glob.glob("/kaggle/input/**/manifest.json", recursive=True):
    datos = os.path.dirname(manifiesto)
    break
assert datos, "Sin datos adjuntos: adjunta jonpecia/modelo-root-datos"
print("Datos en", datos, flush=True)
salida = "/kaggle/working/salida"
os.makedirs(salida, exist_ok=True)
if not os.path.exists(f"{salida}/ckpt-last.pt"):
    for ckpt in glob.glob("/kaggle/input/**/ckpt-last.pt", recursive=True):
        print("Copiando checkpoint anterior:", ckpt, flush=True)
        shutil.copy(ckpt, f"{salida}/ckpt-last.pt")
        for extra in ("metrics.jsonl", "ckpt-best.pt"):
            origen = os.path.join(os.path.dirname(ckpt), extra)
            if os.path.exists(origen):
                shutil.copy(origen, f"{salida}/{extra}")
        break
if ESPERA_CHECKPOINT:
    assert os.path.exists(f"{salida}/ckpt-last.pt"), (
        "Se esperaba checkpoint anterior y no aparece en /kaggle/input: "
        "abortando sin quemar cuota ni entrenar desde cero")
nproc = max(1, torch.cuda.device_count())
tok = os.path.join(datos, "tokenizer.json")
cmd = [sys.executable, "-m", "torch.distributed.run", "--standalone",
       f"--nproc_per_node={nproc}", f"{DESTINO}/src/train.py",
       "--config", f"{DESTINO}/configs/{CONFIG}",
       "--data-dir", datos, "--out-dir", salida,
       "--resume", "auto", "--max-minutes", str(MAX_MINUTOS),
       "--micro-batch", "8", "--grad-accum", "16",
       "--ce-chunk", "2048", "--compile",
       "--tokenizer", tok if os.path.exists(tok) else ""]
print(" ".join(cmd), flush=True)
env = dict(os.environ, ROOT_SDPA_REPEAT_KV="1",
           PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True",
           PYTHONUNBUFFERED="1")
r = subprocess.run(cmd, env=env)
print("train.py terminó con código", r.returncode, flush=True)
metricas = [json.loads(l) for l in open(f"{salida}/metrics.jsonl")]
print("RESUMEN_SESION_JSON")
print(json.dumps(metricas[-1], indent=2, ensure_ascii=False))
for nombre in sorted(os.listdir(salida)):
    print(nombre, f"{os.path.getsize(os.path.join(salida, nombre))/1e9:.2f} GB")
assert r.returncode == 0, "train.py falló: traceback en la salida"
'''


def celda_tokenizador(b64: str) -> dict:
    trozos = "\n".join(f'    "{b64[i:i+100]}"'
                       for i in range(0, len(b64), 100))
    return celda_codigo(f'''# --- Tokenizador DEFINITIVO embebido (la 2ª cuenta no tiene la salida
# de modelo-root-datos de jonpecia, así que viaja en el notebook) ---
# server/data/tokenizer.json (2,3 MB) en gzip+base64; se verifica el
# sha256 al extraer y se aborta si no coincide: entrenar con otro
# tokenizador repetiría el error ya diagnosticado.
import base64, gzip, hashlib, os
TOKENIZADOR_B64 = (
{trozos}
)
TOKENIZADOR_SHA256 = "{TOKENIZADOR_SHA256}"
TOKENIZADOR = "/kaggle/working/tokenizer.json"
_crudo = gzip.decompress(base64.b64decode(TOKENIZADOR_B64))
_sha = hashlib.sha256(_crudo).hexdigest()
assert _sha == TOKENIZADOR_SHA256, (
    f"Tokenizador embebido corrupto: sha256 {{_sha}} != "
    f"{{TOKENIZADOR_SHA256}}; abortando sin entrenar")
with open(TOKENIZADOR, "wb") as _f:
    _f.write(_crudo)
print("Tokenizador definitivo en", TOKENIZADOR,
      f"({{len(_crudo)/1e6:.2f}} MB, sha256 verificado)", flush=True)
# sft_data.py descarga OASST2+Aya de Hugging Face: datasets suele venir
# en la imagen de Kaggle; si no, se instala (sesión CPU o arranque GPU).
try:
    import datasets  # noqa: F401
except ImportError:
    import subprocess, sys
    print("Instalando datasets", flush=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q",
                           "datasets"])
''')


CELDA_SFT_DATOS = '''# --- Datos SFT: OASST2 + Aya filtrados e identidad ROOT (sesión CPU) ---
# Deja en /kaggle/working/sft-datos: sft_train.jsonl, sft_val.jsonl y
# manifest-sft.json (licencias y conteos por subconjunto). Sin GPU: no
# quema cuota. Esta salida se adjunta como input al notebook modelo-root-sft
# de la MISMA cuenta (kernel source USUARIO2/modelo-root-sft-datos).
import json, os, subprocess, sys
SALIDA_SFT_DATOS = "/kaggle/working/sft-datos"
os.makedirs(SALIDA_SFT_DATOS, exist_ok=True)
script = f"{DESTINO}/src/sft_data.py"
assert os.path.exists(script), (
    "El código embebido no trae src/sft_data.py: regenera el notebook "
    "con kaggle/build_notebook.py tras terminar el código SFT")
cmd = [sys.executable, script, "--out-dir", SALIDA_SFT_DATOS,
       "--tokenizer", TOKENIZADOR]
print(" ".join(cmd), flush=True)
env = dict(os.environ, PYTHONUNBUFFERED="1")
r = subprocess.run(cmd, env=env)
assert r.returncode == 0, "sft_data.py falló: revisa la salida de arriba"
for nombre in ("sft_train.jsonl", "sft_val.jsonl", "manifest-sft.json"):
    ruta = os.path.join(SALIDA_SFT_DATOS, nombre)
    assert os.path.exists(ruta), f"Falta {nombre} en la salida de datos SFT"
manifiesto = json.load(open(os.path.join(SALIDA_SFT_DATOS,
                                         "manifest-sft.json")))
ficheros = {}
for nombre in sorted(os.listdir(SALIDA_SFT_DATOS)):
    ruta = os.path.join(SALIDA_SFT_DATOS, nombre)
    if os.path.isfile(ruta):
        ficheros[nombre] = os.path.getsize(ruta)
        print(nombre, f"{os.path.getsize(ruta)/1e6:.2f} MB")
print("RESUMEN_SFT_DATOS_JSON")
print(json.dumps({"tokenizador_sha256": TOKENIZADOR_SHA256,
                  "ficheros_bytes": ficheros,
                  "manifiesto": manifiesto},
                 indent=2, ensure_ascii=False))
'''

CELDA_SFT = '''# --- Ajuste por instrucciones (SFT) desde el checkpoint base ---
# Entradas obligatorias en /kaggle/input, buscadas por nombre exacto:
#   manifest-sft.json          datos (salida de modelo-root-sft-datos)
#   ckpt-base.pt o ckpt-last.pt  checkpoint base (1,74 GB), p. ej. dataset
#                              privado compartido jonpecia/modelo-root-ckpt-base
# Si falta cualquiera, o hay candidatos ambiguos (contenido distinto con
# el mismo nombre), aborta en segundos: NUNCA entrena desde cero.
# Alternativa sin input: CKPT_BASE_URL (URL temporal firmada, la sustituye
# push_kernel.py --ckpt-url en el lanzamiento; no se imprime nunca).
import glob, hashlib, json, os, subprocess, sys, urllib.request
MAX_MINUTOS = 180
CKPT_BASE_URL = ""
CKPT_BASE_SHA256 = ""
SALIDA_SFT = "/kaggle/working/salida-sft"
os.makedirs(SALIDA_SFT, exist_ok=True)


def _sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(trozo)
    return h.hexdigest()


def _unico(nombre, rutas):
    """Un solo fichero con ese nombre en /kaggle/input, sin ambigüedad.

    Kaggle puede montar la misma fuente por dos rutas; copias con el
    mismo contenido cuentan como una. Contenidos distintos = abortar.
    """
    rutas = sorted(set(rutas))
    if not rutas:
        return None
    if len(rutas) == 1:
        return rutas[0]
    hashes = {_sha256(r) for r in rutas}
    assert len(hashes) == 1, (
        f"Ambiguo: {len(rutas)} ficheros {nombre} con contenido "
        f"distinto en /kaggle/input: {rutas}. Adjunta una sola fuente "
        "de cada tipo y relanza.")
    print(f"{nombre}: {len(rutas)} montajes idénticos, uso {rutas[0]}",
          flush=True)
    return rutas[0]


# 1) Datos SFT (obligatorios).
manifiesto_ruta = _unico(
    "manifest-sft.json",
    glob.glob("/kaggle/input/**/manifest-sft.json", recursive=True))
assert manifiesto_ruta, (
    "Sin datos SFT adjuntos: falta manifest-sft.json en /kaggle/input. "
    "Adjunta la salida de modelo-root-sft-datos de esta cuenta como "
    "kernel source. Abortando sin quemar cuota.")
datos = os.path.dirname(manifiesto_ruta)
for nombre in ("sft_train.jsonl", "sft_val.jsonl"):
    assert os.path.exists(os.path.join(datos, nombre)), (
        f"Datos SFT incompletos: falta {nombre} junto al manifiesto "
        f"en {datos}")
print("Datos SFT en", datos, flush=True)

# 2) Checkpoint base (obligatorio; jamás desde cero).
candidatos = (glob.glob("/kaggle/input/**/ckpt-base.pt", recursive=True)
              + glob.glob("/kaggle/input/**/ckpt-last.pt", recursive=True))
ckpt_base = _unico("ckpt-base.pt/ckpt-last.pt", candidatos)
if ckpt_base is None and CKPT_BASE_URL:
    destino = "/kaggle/working/ckpt-base.pt"
    print("Descargando checkpoint base por URL temporal firmada "
          "(la URL no se imprime)...", flush=True)
    urllib.request.urlretrieve(CKPT_BASE_URL, destino)
    ckpt_base = destino
assert ckpt_base, (
    "Sin checkpoint base: no hay ckpt-base.pt ni ckpt-last.pt en "
    "/kaggle/input ni URL temporal. Adjunta el dataset privado "
    "compartido con el checkpoint (ver "
    "docs/transporte-ckpt-segunda-cuenta.md). Abortando: el SFT nunca "
    "entrena desde cero.")
ckpt_sha = _sha256(ckpt_base)
if CKPT_BASE_SHA256:
    assert ckpt_sha == CKPT_BASE_SHA256, (
        f"Checkpoint base con sha256 inesperado: {ckpt_sha} != "
        f"{CKPT_BASE_SHA256}; abortando")
print("Checkpoint base:", ckpt_base,
      f"({os.path.getsize(ckpt_base)/1e9:.2f} GB, sha256 {ckpt_sha})",
      flush=True)

# 3) Código SFT presente en el zip embebido.
for rel in ("src/train_sft.py", "configs/root-sft.json"):
    assert os.path.exists(os.path.join(DESTINO, rel)), (
        f"El código embebido no trae {rel}: regenera el notebook con "
        "kaggle/build_notebook.py tras terminar el código SFT")

nproc = max(1, torch.cuda.device_count())
cmd = [sys.executable, "-m", "torch.distributed.run", "--standalone",
       f"--nproc_per_node={nproc}", f"{DESTINO}/src/train_sft.py",
       "--config", f"{DESTINO}/configs/root-sft.json",
       "--data-dir", datos, "--out-dir", SALIDA_SFT,
       "--init-from", ckpt_base, "--max-minutes", str(MAX_MINUTOS),
       "--micro-batch", "8", "--grad-accum", "4",
       "--ce-chunk", "2048", "--compile",
       "--tokenizer", TOKENIZADOR]
print(" ".join(cmd), flush=True)
env = dict(os.environ, ROOT_SDPA_REPEAT_KV="1",
           PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True",
           PYTHONUNBUFFERED="1")
r = subprocess.run(cmd, env=env)
print("train_sft.py terminó con código", r.returncode, flush=True)

# 4) Salida: métricas + checkpoint SFT quedan en /kaggle/working/salida-sft
# (es la salida del notebook) y se resumen en JSON.
ficheros = {}
for raiz, _dirs, nombres in os.walk(SALIDA_SFT):
    for nombre in sorted(nombres):
        ruta = os.path.join(raiz, nombre)
        ficheros[os.path.relpath(ruta, SALIDA_SFT)] = os.path.getsize(ruta)
        print(os.path.relpath(ruta, SALIDA_SFT),
              f"{os.path.getsize(ruta)/1e6:.2f} MB")
ultima_metrica = None
for nombre in sorted(ficheros):
    if nombre.endswith(".jsonl"):
        lineas = [l for l in open(os.path.join(SALIDA_SFT, nombre))
                  if l.strip()]
        if lineas:
            try:
                ultima_metrica = json.loads(lineas[-1])
            except ValueError:
                ultima_metrica = {"linea_cruda": lineas[-1][:500]}
print("RESUMEN_SFT_JSON")
print(json.dumps({
    "codigo_salida": r.returncode,
    "max_minutos": MAX_MINUTOS,
    "datos": datos,
    "ckpt_base": ckpt_base,
    "ckpt_base_sha256": ckpt_sha,
    "tokenizador_sha256": TOKENIZADOR_SHA256,
    "salida": SALIDA_SFT,
    "ficheros_bytes": ficheros,
    "ultima_metrica": ultima_metrica,
}, indent=2, ensure_ascii=False))
assert r.returncode == 0, "train_sft.py falló: traceback en la salida"
assert any(n.endswith(".pt") for n in ficheros), (
    "train_sft.py terminó sin dejar checkpoint .pt en la salida")
'''


def main() -> int:
    os.makedirs(SALIDA, exist_ok=True)
    b64 = zip_codigo_b64()
    print(f"Código embebido: {len(b64)/1024:.0f} KB en base64")
    tok_b64 = tokenizador_b64()
    print(f"Tokenizador definitivo embebido (solo SFT): "
          f"{len(tok_b64)/1024:.0f} KB en base64, sha256 verificado")
    for rel in ("src/sft_data.py", "src/train_sft.py",
                "configs/root-sft.json"):
        if not os.path.exists(os.path.join(RAIZ, rel)):
            print(f"AVISO: aún no existe {rel}; los notebooks SFT se "
                  "generan igual pero abortarán en Kaggle hasta "
                  "regenerarlos con ese fichero en el zip")
    libros = {
        "modelo-root-humo.ipynb": [
            celda_md("# Modelo ROOT — medición de humo\n\nEntrena el modelo "
                     "de 146 M con datos sintéticos en 2×T4, mide tokens/s "
                     "y memoria, guarda checkpoint y verifica la "
                     "reanudación. Objetivo: 15–30 min. Copia el bloque "
                     "`RESUMEN_HUMO_JSON` final de vuelta al coordinador."),
            celda_arranque(b64), celda_codigo(CELDA_HUMO)],
        "modelo-root-humo2.ipynb": [
            celda_md("# Modelo ROOT — medición de humo 2 (optimizaciones)\n\n"
                     "El humo 1 dio 10.921 tok/s (micro=4). Esta sesión "
                     "compara en una sola pasada: base micro=4, micro=8, "
                     "micro=8 repitiendo cabezas KV, + entropía cruzada "
                     "por trozos y + torch.compile. Mismos 262.144 "
                     "tokens/paso. Copia el bloque `RESUMEN_HUMO2_JSON` "
                     "final de vuelta al coordinador."),
            celda_arranque(b64), celda_codigo(CELDA_HUMO2)],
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
        "modelo-root-sft-datos.ipynb": [
            celda_md("# Modelo ROOT — datos SFT (CPU, segunda cuenta)\n\n"
                     "Descarga OASST2 + Aya de Hugging Face, filtra, añade "
                     "la identidad ROOT y deja `sft_train.jsonl`, "
                     "`sft_val.jsonl` y `manifest-sft.json` (licencias y "
                     "conteos) en `/kaggle/working/sft-datos`. Sin GPU: "
                     "no quema cuota. El tokenizador definitivo va "
                     "embebido y verificado por sha256. Al terminar, "
                     "esta salida se adjunta como input al notebook "
                     "`modelo-root-sft` de la misma cuenta."),
            celda_arranque(b64), celda_tokenizador(tok_b64),
            celda_codigo(CELDA_SFT_DATOS)],
        "modelo-root-sft.ipynb": [
            celda_md("# Modelo ROOT — ajuste por instrucciones (SFT)\n\n"
                     "GPU T4×2, `--max-minutes 180` por defecto. Inputs "
                     "obligatorios en `/kaggle/input`: los datos SFT "
                     "(`manifest-sft.json`, salida de "
                     "`modelo-root-sft-datos` de esta cuenta) y el "
                     "checkpoint base (`ckpt-base.pt` o `ckpt-last.pt`, "
                     "1,74 GB; p. ej. el dataset privado compartido "
                     "`jonpecia/modelo-root-ckpt-base`). Si falta "
                     "cualquiera o hay ambigüedad, aborta en segundos: "
                     "nunca entrena desde cero. Métricas y checkpoint "
                     "SFT quedan en `/kaggle/working/salida-sft`, con "
                     "resumen `RESUMEN_SFT_JSON` al final."),
            celda_arranque(b64), celda_tokenizador(tok_b64),
            celda_codigo(CELDA_SFT)],
    }
    for nombre, celdas in libros.items():
        ruta = os.path.join(SALIDA, nombre)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(notebook(celdas), f, ensure_ascii=False, indent=1)
        print(ruta, f"{os.path.getsize(ruta)/1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
