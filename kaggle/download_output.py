"""Lista y descarga la salida de un kernel (checkpoints, métricas).

``GET /kernels/output`` devuelve la lista de ficheros con URLs firmadas
temporales; la descarga del binario va por esa URL (sin secreto: la firma
es la autorización). Ejemplos:

  python kaggle/download_output.py modelo-root-humo
  python kaggle/download_output.py modelo-root-entrenamiento \
      --download salida/metrics.jsonl --out /tmp/metrics.jsonl
  # Segunda cuenta (SFT):
  python kaggle/download_output.py modelo-root-sft \
      --usuario USUARIO2 --conector custom.kaggle2 \
      --download salida-sft/metrics.jsonl --out /tmp/metrics-sft.jsonl

Cuenta: --usuario/--conector/--cliente o entorno KAGGLE_USUARIO /
KAGGLE_CONECTOR / KAGGLE_API_CLIENT; por defecto jonpecia/custom.kaggle.

OJO con checkpoints: ckpt-last.pt pesa ~1,74 GB. Descargar solo cuando haga
falta (respaldo fuera de Kaggle); entre sesiones se adjunta la salida como
kernel source y no se descarga nada.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kaggle_client import (anadir_argumentos_cuenta,  # noqa: E402
                           aplicar_argumentos_cuenta, get, usuario)


def main() -> int:
    ap = argparse.ArgumentParser(description="Salida de un kernel Kaggle")
    ap.add_argument("slug")
    ap.add_argument("--download", default="",
                    help="nombre de fichero de la salida a descargar")
    ap.add_argument("--out", default="")
    anadir_argumentos_cuenta(ap)
    args = ap.parse_args()
    aplicar_argumentos_cuenta(args)

    cuerpo = get("/kernels/output",
                 {"userName": usuario(), "kernelSlug": args.slug})
    ficheros = cuerpo.get("files", []) if isinstance(cuerpo, dict) else []
    for f in ficheros:
        print(f.get("fileName"))
    if cuerpo.get("log"):
        # El log viene como lista JSON de registros {stream_name,time,data}.
        texto = str(cuerpo["log"])
        try:
            registros = json.loads(texto)
            texto = "".join(r.get("data", "") for r in registros)
        except (ValueError, AttributeError):
            pass
        print("--- log (cola) ---")
        print(texto[-4000:])
    if args.download:
        elegido = next((f for f in ficheros
                        if f.get("fileName") == args.download), None)
        if not elegido or not elegido.get("url"):
            print(f"No encontrado en la salida: {args.download}")
            return 1
        destino = args.out or os.path.basename(args.download)
        print(f"Descargando {args.download} -> {destino}")
        urllib.request.urlretrieve(elegido["url"], destino)
        print(f"{destino}: {os.path.getsize(destino):,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
