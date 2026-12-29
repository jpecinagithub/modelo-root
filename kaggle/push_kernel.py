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

SFT en la segunda cuenta (usuario desconocido: se pasa siempre explícito;
ver docs/segunda-cuenta-kaggle.md y docs/transporte-ckpt-segunda-cuenta.md):

  python kaggle/push_kernel.py sft-datos --usuario USUARIO2 \
      --conector custom.kaggle2            # dry-run
  python kaggle/push_kernel.py sft --usuario USUARIO2 \
      --conector custom.kaggle2 \
      --kernel-source USUARIO2/modelo-root-sft-datos \
      --dataset-source jonpecia/modelo-root-ckpt-base

Cuenta: --usuario/--conector/--cliente o entorno KAGGLE_USUARIO /
KAGGLE_CONECTOR / KAGGLE_API_CLIENT; por defecto jonpecia/custom.kaggle
(comportamiento de siempre).

GPU gratuita: machineShape "NvidiaTeslaT4" (= T4×2) + enableGpu. Sin
machineShape la API puede dar una P100, incompatible con el PyTorch actual.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kaggle_client import (anadir_argumentos_cuenta,  # noqa: E402
                           aplicar_argumentos_cuenta, describir_cuenta,
                           post_json, usuario)

NOTEBOOKS = {
    "humo": {"slug": "modelo-root-humo", "gpu": True},
    "datos": {"slug": "modelo-root-datos", "gpu": False},
    "entrenamiento": {"slug": "modelo-root-entrenamiento", "gpu": True},
    # SFT (segunda cuenta): datos en CPU, ajuste en GPU T4x2.
    "sft-datos": {"slug": "modelo-root-sft-datos", "gpu": False},
    "sft": {"slug": "modelo-root-sft", "gpu": True},
}


def payload(nombre: str, kernel_sources: list[str],
            dataset_sources: list[str], max_minutos: int = 0,
            expect_resume: bool = False, ckpt_url: str = "",
            ckpt_sha256: str = "") -> dict:
    info = NOTEBOOKS[nombre]
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "notebooks", f"{info['slug']}.ipynb")
    with open(ruta, encoding="utf-8") as f:
        texto = f.read()
    sustituciones = []
    if max_minutos:
        # Sustitución tipo MAX_MINUTOS de siempre, generalizada: cada
        # notebook trae su defecto (570 entrenamiento, 180 sft).
        sustituciones.append((
            r"MAX_MINUTOS = \d+", f"MAX_MINUTOS = {max_minutos}",
            f"{info['slug']} no trae MAX_MINUTOS sustituible"))
    if expect_resume:
        sustituciones.append((
            r"ESPERA_CHECKPOINT = False", "ESPERA_CHECKPOINT = True",
            "--expect-resume solo vale para el notebook de entrenamiento"))
    if ckpt_url:
        # URL temporal firmada del checkpoint base (opción d de
        # docs/transporte-ckpt-segunda-cuenta.md). Queda dentro de la
        # versión PRIVADA del notebook: usar caducidad corta. Nunca se
        # imprime (el dry-run solo muestra la longitud del texto).
        sustituciones.append((
            r'CKPT_BASE_URL = ""',
            f"CKPT_BASE_URL = {json.dumps(ckpt_url)}",
            "--ckpt-url solo vale para el notebook sft"))
    if ckpt_sha256:
        sustituciones.append((
            r'CKPT_BASE_SHA256 = ""',
            f"CKPT_BASE_SHA256 = {json.dumps(ckpt_sha256)}",
            "--ckpt-sha256 solo vale para el notebook sft"))
    if sustituciones:
        # Sustituir sobre el código de las celdas, no sobre el JSON crudo
        # (ahí las comillas van escapadas y CKPT_BASE_URL = "" no casa).
        libro = json.loads(texto)
        for patron, reemplazo, error in sustituciones:
            hechos = 0
            for celda in libro["cells"]:
                fuente = "".join(celda.get("source", []))
                fuente, n = re.subn(patron, lambda _: reemplazo, fuente,
                                    count=1)
                if n:
                    celda["source"] = fuente.splitlines(keepends=True)
                    hechos += n
                    break
            assert hechos == 1, error
        texto = json.dumps(libro, ensure_ascii=False, indent=1)
    return {
        "slug": f"{usuario()}/{info['slug']}",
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
                    help="aborta si no llega checkpoint anterior "
                         "(solo entrenamiento)")
    ap.add_argument("--ckpt-url", default="",
                    help="URL temporal firmada del checkpoint base "
                         "(solo sft; no se imprime nunca)")
    ap.add_argument("--ckpt-sha256", default="",
                    help="sha256 esperado del checkpoint descargado "
                         "por --ckpt-url (solo sft)")
    anadir_argumentos_cuenta(ap)
    args = ap.parse_args()
    aplicar_argumentos_cuenta(args)

    cuerpo = payload(args.notebook, args.kernel_source,
                     args.dataset_source, args.max_minutes,
                     args.expect_resume, args.ckpt_url, args.ckpt_sha256)
    resumen = {k: (f"<{len(v)} caracteres>" if k == "text" else v)
               for k, v in cuerpo.items()}
    print(json.dumps({"cuenta": describir_cuenta(), **resumen},
                     indent=2, ensure_ascii=False))
    if args.ckpt_url:
        print("AVISO: la URL del checkpoint va embebida en la versión "
              "privada del notebook; que caduque pronto (horas, no días).")
    if not args.execute:
        print("DRY-RUN: no se ha lanzado nada. Añade --execute para subir.")
        return 0
    respuesta = post_json("/kernels/push", cuerpo)
    print(json.dumps(respuesta, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
