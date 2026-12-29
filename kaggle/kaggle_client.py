"""Envoltura del cliente Kaggle verificado (solo JSON, secreto por surrogate).

Cuenta parametrizable (SFT en una segunda cuenta, 2026-12-29): usuario,
conector y ruta del helper se resuelven con esta precedencia:

  1. argumento explícito (--usuario / --conector / --cliente, vía
     ``configurar()``),
  2. variables de entorno ``KAGGLE_USUARIO`` / ``KAGGLE_CONECTOR`` /
     ``KAGGLE_API_CLIENT``,
  3. por defecto la cuenta de siempre: usuario ``jonpecia``, conector
     ``custom.kaggle``, helper
     ``~/workspace/custom-connectors/custom.kaggle/bin/kaggle_api.py``.

Para la segunda cuenta se espera el conector ``custom.kaggle2`` con el
mismo patrón (helper en
``~/workspace/custom-connectors/custom.kaggle2/bin/kaggle_api.py``,
registrado por la vía segura; ver docs/segunda-cuenta-kaggle.md). El
nombre de usuario de esa cuenta NO se asume en ningún sitio: hay que
pasarlo con --usuario o KAGGLE_USUARIO.

IMPORTANTE: el cliente ya incluye ``BASE=https://www.kaggle.com/api/v1``,
así que las rutas van SIN ``/api/v1`` (p. ej. ``/kernels/list``; con el
prefijo duplicado devuelve 404 HTML).

El cliente solo hace GET y POST JSON: no puede subir binarios (datasets con
ficheros) ni descargar ficheros binarios directamente. Para descargar
outputs se usa ``/kernels/output``, que devuelve URLs firmadas temporales.
Ningún secreto pasa por este código ni por los logs: el surrogate lo pone
el helper del conector.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse

USUARIO_DEFECTO = "jonpecia"  # verificado 2026-12-27 con kernels/list
CONECTOR_DEFECTO = "custom.kaggle"
# Compatibilidad con imports antiguos; el valor vivo es usuario().
USUARIO = USUARIO_DEFECTO

# Valores fijados por configurar() (argumentos explícitos de cada script).
_explicito: dict[str, str | None] = {"usuario": None, "conector": None,
                                     "cliente": None}


def configurar(usuario: str | None = None, conector: str | None = None,
               cliente: str | None = None) -> None:
    """Fija la cuenta para este proceso (None = no tocar ese campo)."""
    if usuario:
        _explicito["usuario"] = usuario
    if conector:
        _explicito["conector"] = conector
    if cliente:
        _explicito["cliente"] = cliente


def usuario() -> str:
    return (_explicito["usuario"] or os.environ.get("KAGGLE_USUARIO")
            or USUARIO_DEFECTO)


def conector() -> str:
    nombre = (_explicito["conector"] or os.environ.get("KAGGLE_CONECTOR")
              or CONECTOR_DEFECTO)
    if not re.fullmatch(r"custom\.[A-Za-z0-9_-]+", nombre):
        raise ValueError(
            f"Nombre de conector no válido: {nombre!r} "
            "(se espera custom.<algo>, p. ej. custom.kaggle2)")
    return nombre


def cliente() -> str:
    """Ruta del helper kaggle_api.py de la cuenta elegida."""
    ruta = _explicito["cliente"] or os.environ.get("KAGGLE_API_CLIENT")
    if ruta:
        return os.path.expanduser(ruta)
    return os.path.expanduser(
        f"~/workspace/custom-connectors/{conector()}/bin/kaggle_api.py")


def anadir_argumentos_cuenta(ap: argparse.ArgumentParser) -> None:
    """Añade --usuario/--conector/--cliente a un ArgumentParser."""
    ap.add_argument("--usuario", default=None,
                    help="usuario Kaggle dueño de los kernels "
                         "(defecto: $KAGGLE_USUARIO o jonpecia)")
    ap.add_argument("--conector", default=None,
                    help="conector con el token, p. ej. custom.kaggle2 "
                         "(defecto: $KAGGLE_CONECTOR o custom.kaggle)")
    ap.add_argument("--cliente", default=None,
                    help="ruta del helper kaggle_api.py "
                         "(defecto: $KAGGLE_API_CLIENT o el del conector)")


def aplicar_argumentos_cuenta(args: argparse.Namespace) -> None:
    configurar(usuario=getattr(args, "usuario", None),
               conector=getattr(args, "conector", None),
               cliente=getattr(args, "cliente", None))


def describir_cuenta() -> dict:
    """Resumen sin secretos de la cuenta resuelta (para dry-runs/logs)."""
    return {"usuario": usuario(), "conector": conector(),
            "cliente": cliente()}


def _ejecutar(argumentos: list[str], entrada: str | None = None) -> dict:
    ruta = cliente()
    if not os.path.exists(ruta):
        raise RuntimeError(
            f"No existe el helper del conector {conector()}: {ruta}. "
            "Si es la segunda cuenta, falta registrar custom.kaggle2 por "
            "la vía segura (docs/segunda-cuenta-kaggle.md).")
    r = subprocess.run([sys.executable, ruta] + argumentos,
                       input=entrada, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"cliente Kaggle falló: {r.stdout} {r.stderr}")
    return json.loads(r.stdout)


def get(ruta: str, query: dict | None = None) -> dict:
    """GET /ruta?query -> cuerpo JSON de la respuesta.

    /kernels/output se pide directo (sin pasar por el cliente CLI, que
    trunca su salida a 20.000 caracteres y rompía el JSON del log: así se
    ocultó la causa del error del humo del 27-12-2026). El secreto sigue
    yendo por surrogate, con el conector de la cuenta elegida; nunca
    aparece en este código.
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
        add_surrogate_to_request(req, conector(),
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
