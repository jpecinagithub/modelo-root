# Modelo ROOT — segunda cuenta de Kaggle (SFT, 2026-12-29)

El SFT se cierra con una segunda cuenta de Kaggle (otras 30 h de GPU). Usuario verificado: **`jpecina410`** (conectada 2026-12-29). Los scripts
siguen sin asumirlo: se pasa siempre explícito (`--usuario jpecina410`).

## Conector (registrado por el sistema, no este repo)

Jon guardó el token de la segunda cuenta por la vía segura, con el
mismo patrón que `custom.kaggle`:

- Nombre del conector: **`custom.kaggle2`**.
- Helper esperado:
  `~/workspace/custom-connectors/custom.kaggle2/bin/kaggle_api.py`
  con la misma interfaz que el de `custom.kaggle`
  (`get <ruta> [query]` y `post-json <ruta> <json>`, rutas SIN `/api/v1`,
  secreto por surrogate, host `www.kaggle.com`).
- Estado a 2026-12-29 ~11:33 CET: **`custom.kaggle2` existe y está
  verificado** con lectura inocua (`GET /kernels/list group=profile`
  devolvió 200 con lista vacía, cuenta nueva sin notebooks). Doc del
  conector en `~/workspace/custom-connectors/custom.kaggle2/CONNECTOR.md`.
- **Posible bloqueo:** cuenta nueva; Kaggle suele exigir verificación
  por teléfono para activar GPU e internet en notebooks. Si el primer
  push GPU falla o la sesión no arranca con GPU, Jon debe verificar
  `jpecina410` por teléfono en su perfil de Kaggle y relanzar.

Ningún secreto va en código, comandos ni logs: el token solo vive en el
registro seguro y el helper lo aplica por surrogate.

## Scripts parametrizados por cuenta

`kaggle/kaggle_client.py`, `push_kernel.py`, `kernel_status.py` y
`download_output.py` aceptan:

- `--usuario jpecina410` (o entorno `KAGGLE_USUARIO`),
- `--conector custom.kaggle2` (o `KAGGLE_CONECTOR`),
- `--cliente RUTA` (o `KAGGLE_API_CLIENT`) para apuntar a otro helper.

Precedencia: argumento > entorno > defecto. Sin nada, el comportamiento
es el de siempre (`jonpecia` / `custom.kaggle`). El dry-run de
`push_kernel.py` muestra la cuenta resuelta (usuario, conector, ruta del
helper; sin secretos).

## Secuencia SFT en la segunda cuenta (cuando Jon dé el OK)

```bash
cd ~/workspace/modelo-root
python kaggle/build_notebook.py   # regenerar con src/sft_*.py ya presentes

# 1) Datos en CPU (sin cuota GPU): OASST2+Aya -> /kaggle/working/sft-datos
python kaggle/push_kernel.py sft-datos \
    --usuario jpecina410 --conector custom.kaggle2          # dry-run
python kaggle/push_kernel.py sft-datos \
    --usuario jpecina410 --conector custom.kaggle2 --execute
python kaggle/kernel_status.py modelo-root-sft-datos \
    --usuario jpecina410 --conector custom.kaggle2
python kaggle/download_output.py modelo-root-sft-datos \
    --usuario jpecina410 --conector custom.kaggle2   # manifiesto en el log

# 2) SFT en GPU T4x2 (--max-minutes 180 por defecto en el notebook)
#    Inputs: datos de la misma cuenta + checkpoint base compartido
#    (docs/transporte-ckpt-segunda-cuenta.md, opción a recomendada).
python kaggle/push_kernel.py sft \
    --usuario jpecina410 --conector custom.kaggle2 \
    --kernel-source jpecina410/modelo-root-sft-datos \
    --dataset-source jonpecia/modelo-root-ckpt-base       # dry-run
python kaggle/push_kernel.py sft \
    --usuario jpecina410 --conector custom.kaggle2 \
    --kernel-source jpecina410/modelo-root-sft-datos \
    --dataset-source jonpecia/modelo-root-ckpt-base --execute
python kaggle/kernel_status.py modelo-root-sft \
    --usuario jpecina410 --conector custom.kaggle2
python kaggle/download_output.py modelo-root-sft \
    --usuario jpecina410 --conector custom.kaggle2 \
    --download salida-sft/metrics.jsonl --out /tmp/metrics-sft.jsonl
```

Requisitos de la segunda cuenta: verificación por teléfono (GPU e
internet en kernels) y token registrado como `custom.kaggle2`. El
notebook SFT aborta en segundos si falta el manifiesto de datos o el
checkpoint base, o si hay candidatos ambiguos: nunca entrena desde cero.

## Comprobación parse_special (trampa nº 2 del plan, resuelta)

Verificado el 2026-12-29 contra el llama.cpp desplegado en Oracle
(b13741, solo lectura vía `/tokenize` en localhost): el prompt
`<|system|>\nHola\n<|endoftext|>\n<|user|>\n¿Qué eres?\n<|endoftext|>\n<|assistant|>\n`
tokeniza a `[1, 203, 17539, 203, 0, 203, 2, 203, 3842, 7898, 19106, 35,
203, 0, 203, 3, 203]`. Es decir, las marcas llegan como ids especiales
1/2/3 y el cierre como id 0, igual que en el entrenamiento SFT, sin
necesitar campo `parse_special` en la petición del aula. Queda solo el
cambio `<|end|>` → `<|endoftext|>` en `server/server.py` al desplegar
el modelo ajustado (no antes: el chat público sigue con el base).

## Estado de preparación (2026-12-29, antes del OK de Jon)

- Código SFT + identidad + tests 9/9 OK en CPU; examen «antes» en
  `docs/examen-antes-sft.md` (56/56 llamadas, identidad 0/4, 2/20 en
  forma greedy).
- Notebooks regenerados con el código SFT ya embebido:
  `modelo-root-sft-datos.ipynb` 729 KB (CPU) y `modelo-root-sft.ipynb`
  734 KB (GPU), tokenizador definitivo embebido con hash verificado.
- Dry-runs correctos para `jpecina410`/`custom.kaggle2` (slugs
  `jpecina410/modelo-root-sft-datos` y `jpecina410/modelo-root-sft`).
- Nada lanzado en Kaggle. Falta: OK literal de Jon, transporte del
  checkpoint base (`docs/transporte-ckpt-segunda-cuenta.md`, opción a:
  dataset privado `jonpecia/modelo-root-ckpt-base` compartido con
  `jpecina410` como Can View) y, si Kaggle lo pide, verificación por
  teléfono de la cuenta nueva.
