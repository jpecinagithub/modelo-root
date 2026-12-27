# Ruta API de Kaggle — Modelo ROOT (ruta principal)

Cliente verificado: `~/workspace/custom-connectors/custom.kaggle/bin/kaggle_api.py`
(configurable con `KAGGLE_API_CLIENT`). El token KGAT va por surrogate, nunca
aparece en código ni en esta carpeta. Usuario verificado: `jonpecia`
(2026-12-27, `GET /kernels/list?group=profile` → 200).

**Trampa conocida:** el cliente ya incluye `BASE=https://www.kaggle.com/api/v1`;
las rutas van **sin** `/api/v1` (`/kernels/list`). Con el prefijo duplicado
devuelve 404 HTML.

## Comandos de la primera sesión de humo (cuando Jon dé el OK)

```bash
cd ~/workspace/modelo-root
python3 kaggle/build_notebook.py                 # regenera notebooks con el código embebido
python3 kaggle/push_kernel.py humo               # dry-run: revisa el payload
python3 kaggle/push_kernel.py humo --execute     # POST /kernels/push (GPU T4x2, internet)
python3 kaggle/kernel_status.py modelo-root-humo # GET /kernels/status (polling 60-120 s)
python3 kaggle/download_output.py modelo-root-humo   # GET /kernels/output: ficheros + log
```

Sesiones siguientes:

```bash
python3 kaggle/push_kernel.py datos --execute    # CPU: tokenizador + bins ~6 GB
python3 kaggle/push_kernel.py entrenamiento --execute \
    --kernel-source jonpecia/modelo-root-datos \
    --kernel-source jonpecia/modelo-root-entrenamiento
python3 kaggle/kernel_status.py modelo-root-entrenamiento
python3 kaggle/download_output.py modelo-root-entrenamiento \
    --download salida/metrics.jsonl --out /tmp/metrics.jsonl
```

## Qué permite y qué no

- **Kernels por API: sí.** `POST /kernels/push` con `enableGpu=true`,
  `machineShape="NvidiaTeslaT4"` (T4×2; sin machineShape puede caer en P100,
  incompatible con el PyTorch actual), `enableInternet=true`,
  `isPrivate=true`, `datasetDataSources`/`kernelDataSources` como inputs.
  El título debe slugificar exactamente al slug.
- **Código al notebook: embebido.** El cliente solo hace GET/POST JSON, no
  sube binarios; crear un dataset con ficheros exige un PUT binario a URL
  firmada (`/datasets/upload/file/...`) que el cliente no puede hacer.
  Por eso `build_notebook.py` incrusta src/+data/+configs en base64 en la
  primera celda (~decenas de KB). `code_dataset.py` deja el zip preparado
  por si el cliente se amplía o Jon lo sube a mano.
- **Datos/checkpoints entre sesiones: kernel sources.** La salida de un
  notebook se adjunta como input de otro (`kernelDataSources`), montada en
  `/kaggle/input/...`. Así los bins (6 GB) y el checkpoint (1,74 GB) nunca
  se descargan ni se suben. Alternativa permanente: convertir la salida de
  datos en dataset privado desde la UI (un clic).
- **Descarga de outputs: sí**, vía URLs firmadas de `GET /kernels/output`
  (`download_output.py`). Útil para métricas/muestras y respaldo ocasional
  del checkpoint; no para el ciclo normal entre sesiones.
- **Límites conocidos** (docs/búsqueda 2026-12-27): GPU ~30 h/semana,
  sesión ≤12 h, `/kaggle/working` 20 GB, dataset ≤200 GB y ≤200 GB privados
  en total, ≤50 ficheros de nivel superior por dataset. La cuota se puede
  consultar con la CLI oficial (`kaggle quota`, CLI 2.x), no con este
  cliente mínimo.

## Por verificar en vivo (primera sesión)

1. Que `POST /kernels/push` acepta el payload tal cual (nombres de campo
   `machineShape`, `kernelDataSources` como strings `usuario/slug`) y que
   el kernel arranca de verdad en T4×2 (el humo imprime las GPU).
2. Tamaño máximo de `text` en el push (nuestro notebook: decenas de KB,
   debería sobrar) y de la salida descargable (checkpoint 1,74 GB).
3. Que un kernel puede adjuntarse **a sí mismo** como kernel source para
   reanudar (salida de la versión anterior). Si no, se alternan dos slugs
   de entrenamiento o se convierte el checkpoint en dataset desde la UI.
4. Que la salida de la sesión de datos (6 GB) se monta completa como input
   y cuánto tarda el montaje.
5. Ritmo real tokens/s y memoria GPU del humo → fija 146 M vs 111 M y el
   calendario de tokens.
