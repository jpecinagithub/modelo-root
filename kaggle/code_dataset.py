"""Dataset privado de código: preparación y límite conocido del cliente.

El flujo oficial de la API para crear un dataset con ficheros es:
  1. POST /datasets/upload/file/{bytes}/{fecha} -> {token, createUrl}
  2. PUT binario del fichero a createUrl (URL firmada)
  3. POST /datasets/create/new {title, slug, isPrivate, files:[{token}]}
     (o /datasets/create/version/{owner}/{slug} para nueva versión)

El cliente disponible (custom.kaggle) SOLO hace GET/POST JSON: el paso 2
(PUT binario) no puede hacerlo. Por eso el código viaja EMBEBIDO en los
notebooks (build_notebook.py) y este script solo prepara el zip y la
metadata, dejando el dataset como opción si el cliente se amplía o si Jon
sube el zip a mano desde la UI (Datasets -> New Dataset -> privado).

Uso: python kaggle/code_dataset.py   (prepara kaggle/modelo-root-code.zip)
"""
from __future__ import annotations

import json
import os
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "modelo-root-code.zip")
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for carpeta in ("src", "data", "configs"):
            base = os.path.join(RAIZ, carpeta)
            for nombre in sorted(os.listdir(base)):
                if nombre.endswith((".py", ".json", ".md")):
                    z.write(os.path.join(base, nombre),
                            arcname=f"{carpeta}/{nombre}")
    metadata = {
        "title": "modelo-root-code",
        "id": "jonpecia/modelo-root-code",
        "licenses": [{"name": "CC0-1.0"}],
    }
    ruta_meta = os.path.join(os.path.dirname(destino), "dataset-metadata.json")
    with open(ruta_meta, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"{destino}: {os.path.getsize(destino)/1024:.0f} KB")
    print(f"{ruta_meta} listo. Subida: UI manual o cliente ampliado "
          "(ver docstring); el código ya viaja embebido en los notebooks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
