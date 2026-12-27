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
    """GET /ruta?query -> cuerpo JSON de la respuesta.

    /kernels/output se pide directo (sin pasar por el cliente CLI, que
    trunca su salida a 20.000 caracteres y rompía el JSON del log: así se
    ocultó la causa del error del humo del 27-12-2026). El secreto sigue
    yendo por surrogate; nunca aparece en este código.
    """
    if ruta == "/kernels/output":
        sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
        from dynamic_credentials import (add_surrogate_to_request,
                                         read_json_response)
        import urllib.request as _urllib_request

        class _SinRedirect(_urllib_request.HTTPRedirectHandler):
            def redirect_request(self, *args):
                raise RuntimeError("redirect refused, verify the endpoint")

        qs = urllib.parse.urlencode(query or {})
        req = _urllib_request.Request(
            "https://www.kaggle.com/api/v1/kernels/output?" + qs,
            headers={"Accept": "application/json"})
        add_surrogate_to_request(req, "custom.kaggle",
                                 allowed_hosts=["www.kaggle.com"])
        with _urllib_request.build_opener(_SinRedirect()).open(
                req, timeout=60) as resp:
            return read_json_response(resp)
    args = ["get", ruta]
    if query:
        args.append(urllib.parse.urlencode(query))
    return _ejecutar(args)["body"]


def post_json(ruta: str, payload: dict) -> dict:
    """POST JSON a /ruta (payload por stdin, nunca a un fichero con secreto:
    aquí no hay secreto, el surrogate lo pone el cliente)."""
    return _ejecutar(["post-json", ruta, "-"],
                     entrada=json.dumps(payload))["body"]
