"""Sube (push) un notebook del Modelo ROOT a Kaggle vía API oficial.

Por defecto SOLO muestra el payload (dry-run): nada se lanza sin --execute
explícito. Ejemplos:

  # Ver qué se subiría (sin lanzar nada):
  python kaggle/push_kernel.py humo
  # Lanzar la sesión de humo en GPU T4x2:
  python kaggle/push_kernel.py humo --execute
  # Sesión de datos en CPU:
  python kaggle/push_kernel.py datos --execute
  # Entrenamiento adjuntando datos y sesión anterior como inputs:
  python kaggle/push_kernel.py entrenamiento --execute \
      --kernel-source jonpecia/modelo-root-datos \
      --kernel-source jonpecia/modelo-root-entrenamiento

GPU gratuita: machineShape "NvidiaTeslaT4" (= T4×2) + enableGpu. Sin
machineShape la API puede dar una P100, incompatible con el PyTorch actual.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kaggle_client import USUARIO, post_json  # noqa: E402

NOTEBOOKS = {
    "humo": {"slug": "modelo-root-humo", "gpu": True},
    "datos": {"slug": "modelo-root-datos", "gpu": False},
    "entrenamiento": {"slug": "modelo-root-entrenamiento", "gpu": True},
}


def payload(nombre: str, kernel_sources: list[str],
            dataset_sources: list[str], max_minutos: int = 0,
            expect_resume: bool = False) -> dict:
    info = NOTEBOOKS[nombre]
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "notebooks", f"{info['slug']}.ipynb")
    with open(ruta, encoding="utf-8") as f:
        texto = f.read()
    if max_minutos:
        texto = texto.replace("MAX_MINUTOS = 570",
                              f"MAX_MINUTOS = {max_minutos}")
    if expect_resume:
        assert "ESPERA_CHECKPOINT = False" in texto
        texto = texto.replace("ESPERA_CHECKPOINT = False",
                              "ESPERA_CHECKPOINT = True")
    return {
        "slug": f"{USUARIO}/{info['slug']}",
        "newTitle": info["slug"],  # el título debe slugificar al slug
        "text": texto,
        "language": "python",
        "kernelType": "notebook",
        "isPrivate": True,
        "enableGpu": info["gpu"],
        "enableTpu": False,
        "enableInternet": True,
        "machineShape": "NvidiaTeslaT4" if info["gpu"] else "",
        "datasetDataSources": dataset_sources,
        "kernelDataSources": kernel_sources,
        "competitionDataSources": [],
        "modelDataSources": [],
        "categoryIds": [],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Push de kernel ROOT a Kaggle")
    ap.add_argument("notebook", choices=list(NOTEBOOKS))
    ap.add_argument("--execute", action="store_true",
                    help="lanza de verdad (sin esto, dry-run)")
    ap.add_argument("--kernel-source", action="append", default=[],
                    help="input: salida de otro notebook (usuario/slug)")
    ap.add_argument("--dataset-source", action="append", default=[],
                    help="input: dataset (usuario/slug)")
    ap.add_argument("--max-minutes", type=int, default=0,
                    help="sustituye MAX_MINUTOS en el notebook")
    ap.add_argument("--expect-resume", action="store_true",
                    help="aborta si no llega checkpoint anterior")
    args = ap.parse_args()

    cuerpo = payload(args.notebook, args.kernel_source,
                     args.dataset_source, args.max_minutes,
                     args.expect_resume)
    resumen = {k: (f"<{len(v)} caracteres>" if k == "text" else v)
               for k, v in cuerpo.items()}
    print(json.dumps(resumen, indent=2, ensure_ascii=False))
    if not args.execute:
        print("DRY-RUN: no se ha lanzado nada. Añade --execute para subir.")
        return 0
    respuesta = post_json("/kernels/push", cuerpo)
    print(json.dumps(respuesta, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
