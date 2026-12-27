"""Envoltura del cliente Kaggle verificado (solo JSON, secreto por surrogate).

Ruta del cliente configurable por entorno ``KAGGLE_API_CLIENT``; por defecto
el conector custom.kaggle de Jon. IMPORTANTE: el cliente ya incluye
``BASE=https://www.kaggle.com/api/v1``, así que las rutas van SIN ``/api/v1``
(p. ej. ``/kernels/list``; con el prefijo duplicado devuelve 404 HTML).

El cliente solo hace GET y POST JSON: no puede subir binarios (datasets con
ficheros) ni descargar ficheros binarios directamente. Para descargar
outputs se usa ``/kernels/output``, que devuelve URLs firmadas temporales.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.parse

CLIENTE_DEFECTO = os.path.expanduser(
    "~/workspace/custom-connectors/custom.kaggle/bin/kaggle_api.py")
USUARIO = "jonpecia"  # verificado 2026-12-27 con kernels/list group=profile


def _cliente() -> str:
    return os.environ.get("KAGGLE_API_CLIENT", CLIENTE_DEFECTO)


def _ejecutar(argumentos: list[str], entrada: str | None = None) -> dict:
    r = subprocess.run([sys.executable, _cliente()] + argumentos,
                       input=entrada, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"cliente Kaggle falló: {r.stdout} {r.stderr}")
    return json.loads(r.stdout)


def get(ruta: str, query: dict | None = None) -> dict:
    """GET /ruta?query -> cuerpo JSON de la respuesta."""
    args = ["get", ruta]
    if query:
        args.append(urllib.parse.urlencode(query))
    return _ejecutar(args)["body"]


def post_json(ruta: str, payload: dict) -> dict:
    """POST JSON a /ruta (payload por stdin, nunca a un fichero con secreto:
    aquí no hay secreto, el surrogate lo pone el cliente)."""
    return _ejecutar(["post-json", ruta, "-"],
                     entrada=json.dumps(payload))["body"]
