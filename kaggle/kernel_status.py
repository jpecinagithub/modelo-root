"""Consulta estado de kernels del Modelo ROOT (solo lectura).

  python kaggle/kernel_status.py --list
  python kaggle/kernel_status.py modelo-root-humo
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kaggle_client import USUARIO, get  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Estado de kernels Kaggle")
    ap.add_argument("slug", nargs="?", default="")
    ap.add_argument("--list", action="store_true",
                    help="lista los kernels del perfil")
    args = ap.parse_args()
    if args.list or not args.slug:
        cuerpo = get("/kernels/list", {"group": "profile", "pageSize": 20})
        for k in cuerpo:
            print(k.get("ref"), "| último run:", k.get("lastRunTime"))
        return 0
    cuerpo = get("/kernels/status",
                 {"userName": USUARIO, "kernelSlug": args.slug})
    print(json.dumps(cuerpo, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
