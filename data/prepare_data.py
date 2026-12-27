"""Pipeline de datos del Modelo ROOT: HF -> limpieza -> BPE -> .bin uint16.

Ruta elegida (números en data/README.md): descarga directa de Hugging Face
DENTRO de Kaggle, en una sesión CPU (no quema cuota GPU), leyendo cada
Parquet por *row-groups* vía HTTP range (HfFileSystem + pyarrow). Así no se
descarga entero el shard español de 4,85 GB: se para al llegar al objetivo
de tokens de cada fuente. Si el streaming fallara, se cae a descargar el
shard con hf_hub_download, tokenizar y borrarlo.

Fases (reanudables por fuente: si el .bin ya existe con su manifiesto, se
salta; una fuente a medias se rehace entera):
  1. Muestra pequeña de cada fuente -> entrena tokenizador BPE 32.768.
  2. Tokeniza cada fuente a <nombre>.bin (uint16) + manifiesto JSON con
     fuente, licencia, tokens, sha256 y fecha.
  3. Validación ES/EN separada (shards nunca usados en entrenamiento).

Uso en Kaggle:
    python data/prepare_data.py --out /kaggle/working/datos
Uso reducido (pruebas / recorte de tokens):
    python data/prepare_data.py --out datos --scale 0.1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_tokenizer import EOS_ID, entrenar_tokenizer  # noqa: E402

MIN_CHARS = 200
MAX_CHARS = 100_000
# Caracteres "normales" ES/EN/mate/código; el resto cuenta como raro.
_NORMAL = re.compile(r"[A-Za-zÀ-ÿ0-9\s\.,;:!?¿¡\(\)\[\]\{\}\"'«»\-—–/\\@#€$%\+=\*<>_&\|~^`]")


def texto_valido(texto: str) -> bool:
    """Limpieza ligera: longitud mínima/máxima y ratio de caracteres raros."""
    if not texto or not (MIN_CHARS <= len(texto) <= MAX_CHARS):
        return False
    muestra = texto[:2000]
    # subn en C: cuenta caracteres raros sin bucle Python por carácter.
    _, normales = _NORMAL.subn("", muestra)
    return (len(muestra) - normales) / len(muestra) <= 0.10


def iter_textos_parquet(repo: str, fichero: str, campo: str):
    """Itera textos de un Parquet de HF por row-groups (streaming con
    rangos HTTP). Fallback: descarga completa a tmp y borrado al final."""
    import pyarrow.parquet as pq

    ruta_hf = f"datasets/{repo}/{fichero}"
    try:
        from huggingface_hub import HfFileSystem
        fs = HfFileSystem()
        f = fs.open(ruta_hf, "rb")
        pf = pq.ParquetFile(f)
        print(f"  streaming {repo}/{fichero}: {pf.num_row_groups} row-groups",
              flush=True)
        for rg in range(pf.num_row_groups):
            tabla = pf.read_row_group(rg, columns=[campo])
            yield from tabla.column(0).to_pylist()
        f.close()
        return
    except Exception as e:  # noqa: BLE001 - fallback deliberado
        print(f"  streaming falló ({e}); descargo el shard entero",
              flush=True)
    from huggingface_hub import hf_hub_download
    local = hf_hub_download(repo, fichero, repo_type="dataset")
    try:
        pf = pq.ParquetFile(local)
        for rg in range(pf.num_row_groups):
            tabla = pf.read_row_group(rg, columns=[campo])
            yield from tabla.column(0).to_pylist()
    finally:
        # Borrar el parquet tras tokenizar: el disco de Kaggle es 20 GB.
        try:
            os.remove(local)
        except OSError:
            pass


def iter_fuente(fuente: dict):
    for fichero in fuente["files"]:
        yield from iter_textos_parquet(
            fuente["repo"], fichero, fuente["text_field"])


def recoger_muestra(fuentes: list[dict], chars_por_fuente: int) -> list[str]:
    """Muestra para el tokenizador: unos MB por fuente, equilibrando ES/EN
    según el peso de cada fuente en la mezcla (aprox. por target_tokens)."""
    muestra: list[str] = []
    for fuente in fuentes:
        objetivo = chars_por_fuente
        acumulado, docs = 0, 0
        print(f"[muestra] {fuente['name']}: objetivo {objetivo/1e6:.0f} MB",
              flush=True)
        for texto in iter_fuente(fuente):
            if texto and len(texto) >= 50:
                muestra.append(texto[:8000])
                acumulado += min(len(texto), 8000)
                docs += 1
                if acumulado >= objetivo:
                    break
        print(f"  {docs} docs, {acumulado/1e6:.1f} MB", flush=True)
    return muestra


def tokenizar_fuente(fuente: dict, tok, out_dir: str, scale: float) -> dict:
    nombre = fuente["name"]
    ruta_bin = os.path.join(out_dir, f"{nombre}.bin")
    objetivo = int(fuente["target_tokens"] * scale)
    tmp = ruta_bin + ".part"
    tokens = docs = descartados = 0
    t0 = time.time()
    lote: list[str] = []
    with open(tmp, "wb") as salida:
        def volcar(lote):
            nonlocal tokens
            codificados = tok.encode_batch(lote)
            for enc in codificados:
                ids = np.array(enc.ids + [EOS_ID], dtype=np.uint16)
                salida.write(ids.tobytes())
                tokens += len(ids)

        for texto in iter_fuente(fuente):
            if not texto_valido(texto or ""):
                descartados += 1
                continue
            lote.append(texto)
            docs += 1
            if len(lote) >= 512:
                volcar(lote)
                lote = []
                if tokens >= objetivo:
                    break
        if lote and tokens < objetivo:
            volcar(lote)
    os.replace(tmp, ruta_bin)
    sha = hashlib.sha256()
    with open(ruta_bin, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            sha.update(bloque)
    info = {
        "name": nombre, "repo": fuente["repo"], "license": fuente["license"],
        "lang": fuente["lang"], "files": fuente["files"],
        "tokens": tokens, "docs": docs, "descartados": descartados,
        "sha256": sha.hexdigest(), "bytes": os.path.getsize(ruta_bin),
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "minutos": round((time.time() - t0) / 60, 2),
    }
    print(f"[bin] {nombre}: {tokens:,} tokens, {docs:,} docs, "
          f"{info['minutos']} min", flush=True)
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepara datos del Modelo ROOT")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sources", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "sources.json"))
    ap.add_argument("--scale", type=float, default=1.0,
                    help="factor sobre target_tokens (recorte si hace falta)")
    ap.add_argument("--vocab", type=int, default=32768)
    ap.add_argument("--sample-mb", type=float, default=25.0,
                    help="MB de muestra por fuente para el tokenizador")
    ap.add_argument("--only", default="",
                    help="lista separada por comas de fuentes a procesar")
    args = ap.parse_args()

    with open(args.sources, encoding="utf-8") as f:
        spec = json.load(f)
    fuentes = spec["fuentes"] + spec["validacion"]
    if args.only:
        queridas = set(args.only.split(","))
        fuentes = [f for f in fuentes if f["name"] in queridas]
    os.makedirs(args.out, exist_ok=True)
    manifiesto_path = os.path.join(args.out, "manifest.json")
    manifiesto = {}
    if os.path.exists(manifiesto_path):
        with open(manifiesto_path, encoding="utf-8") as f:
            manifiesto = json.load(f)

    # Fase 1: tokenizador (solo si no existe).
    ruta_tok = os.path.join(args.out, "tokenizer.json")
    if not os.path.exists(ruta_tok):
        muestra = recoger_muestra(
            spec["fuentes"], int(args.sample_mb * 1e6))
        print(f"[tokenizador] entrenando BPE {args.vocab} con "
              f"{len(muestra):,} docs…", flush=True)
        tok = entrenar_tokenizer(muestra, vocab_size=args.vocab)
        tok.save(ruta_tok)
        print(f"[tokenizador] guardado en {ruta_tok}", flush=True)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(ruta_tok)
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "true")

    # Fase 2: tokenizar fuentes pendientes.
    for fuente in fuentes:
        nombre = fuente["name"]
        ruta_bin = os.path.join(args.out, f"{nombre}.bin")
        if nombre in manifiesto and os.path.exists(ruta_bin):
            print(f"[salto] {nombre} ya hecho "
                  f"({manifiesto[nombre]['tokens']:,} tokens)", flush=True)
            continue
        manifiesto[nombre] = tokenizar_fuente(fuente, tok, args.out,
                                              args.scale)
        with open(manifiesto_path, "w", encoding="utf-8") as f:
            json.dump(manifiesto, f, ensure_ascii=False, indent=2)

    total = sum(v["tokens"] for k, v in manifiesto.items()
                if not k.startswith("val_"))
    print(json.dumps({"tokens_entrenamiento": total,
                      "fuentes": {k: v["tokens"]
                                  for k, v in manifiesto.items()}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
