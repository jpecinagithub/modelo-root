"""Convierte metrics.jsonl de train.py al formato del aula y genera status.json.

Uso tras cada sesión batch (descargar antes la salida con download_output.py):
  python kaggle/download_output.py modelo-root-entrenamiento \
      --download salida/metrics.jsonl --out /tmp/metrics-train.jsonl
  python kaggle/publicar_metricas.py /tmp/metrics-train.jsonl --salida-dir /tmp/aula
  scp -F ~/.ssh/config /tmp/aula/metrics.jsonl /tmp/aula/status.json \
      appforge-oracle:/opt/modelo-root/data/
Solo se publican puntos con validación ES/EN (cada 100 pasos): la curva del
aula es de pérdida de validación, no de entrenamiento.
"""
from __future__ import annotations

import argparse
import json
import os
import time

OBJETIVO_TOKENS = 3_000_000_000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("metrics_train")
    ap.add_argument("--salida-dir", required=True)
    ap.add_argument("--finished", action="store_true")
    args = ap.parse_args()
    filas = [json.loads(l) for l in open(args.metrics_train) if l.strip()]
    puntos = [{"step": f["paso"], "tokens_seen": f["tokens_vistos"],
               "loss_es": f["val_es"], "loss_en": f["val_en"]}
              for f in filas if f.get("val_es") is not None]
    if not puntos:
        print("Sin puntos de validación todavía: no se publica nada.")
        return 1
    os.makedirs(args.salida_dir, exist_ok=True)
    with open(os.path.join(args.salida_dir, "metrics.jsonl"), "w") as f:
        for p in puntos:
            f.write(json.dumps(p) + "\n")
    ultimo = puntos[-1]
    estado = {
        "phase": "training",
        "training": "finished" if args.finished else "running",
        "tokens_seen": ultimo["tokens_seen"],
        "step": ultimo["step"],
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "message": (f"{ultimo['tokens_seen']/1e6:.0f} M de "
                    f"{OBJETIVO_TOKENS//10**6} M tokens; validación "
                    f"ES {ultimo['loss_es']} / EN {ultimo['loss_en']} "
                    f"(paso {ultimo['step']})."),
    }
    with open(os.path.join(args.salida_dir, "status.json"), "w") as f:
        json.dump(estado, f, indent=2, ensure_ascii=False)
    print(json.dumps(estado, indent=2, ensure_ascii=False))
    print(f"{len(puntos)} puntos de validación publicados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
