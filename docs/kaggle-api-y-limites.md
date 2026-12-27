# Modelo ROOT — Kaggle: límites y ruta API

Fecha: 2026-12-27. Fuentes: documentación oficial de Kaggle (Notebooks,
Efficient GPU Usage, Datasets), documentación del CLI oficial
(`Kaggle/kaggle-api`, `docs/kernels_metadata.md`), anuncios del equipo de
Kaggle y guías que citan esas páginas con fecha de lectura en
octubre–diciembre de 2026. Se distingue **verificado en vivo** de
**documentado** y de **por verificar al primer push**.

## 0. Estado de la conexión (verificado en vivo, 2026-12-27)

- Jon ya guardó su token KGAT por la vía segura. **No necesitamos ningún paso
  más de Jon para el token**, y el token no debe aparecer nunca en chat,
  código ni documentos.
- Conector `custom.kaggle` verificado con lectura real:
  `GET https://www.kaggle.com/api/v1/kernels/list?group=profile&pageSize=5`
  → 200, usuario `jonpecia`, 2 notebooks propios.
- Cliente mínimo: `~/workspace/custom-connectors/custom.kaggle/bin/kaggle_api.py`
  con `get <ruta> [query]` y `post-json <ruta> <json>`; el secreto va por
  surrogate y nunca es visible. **Las rutas van SIN `/api/v1`** (el cliente ya
  incluye la base): `get /kernels/list "group=profile&pageSize=5"` → 200;
  con el prefijo duplicado devuelve 404 HTML. Re-verificado hoy con esa
  llamada exacta (200, mismos 2 notebooks).
- La cuenta de Jon ya está verificada (requisito para GPU e internet en
  kernels: verificación por teléfono; algunas GPU escasas/TPU piden además
  identidad, no es nuestro caso con T4).

## 1. Límites de cómputo (documentados)

| Recurso | Valor | Notas |
|---|---|---|
| GPU gratuita | **2× NVIDIA T4, 16 GB cada una** | Opción «GPU T4 x2»; son dos tarjetas separadas, no una de 32 GB. La P100 se retiró el 15-09-2026. |
| CPU / RAM por sesión | 4 núcleos / ~29 GB | Según especificaciones técnicas de Notebooks. |
| Cuota GPU | **30 h/semana** («or sometimes higher depending on demand and resources») | Se reinicia semanalmente, sábado 00:00 UTC según la documentación citada. Hoy es domingo 2026-12-27: la semana en curso empezó el sábado 26; el objetivo del 30-12 cae dentro de la misma semana de cuota. |
| Sesión máxima | **12 h** CPU/GPU (9 h TPU) | Un «Save & Run All»/push debe terminar dentro de ese tope; al llegar, la sesión se corta. |
| Disco guardado | **20 GB en `/kaggle/working`** | Lo que quede ahí al crear la versión se conserva como output. `/kaggle/temp` y el resto se borra. `/kaggle/input` es solo lectura (datasets montados). |
| Internet en kernel | Sí, con `enable_internet: true` | Requiere cuenta verificada. Por defecto en la API es `false`: hay que pedirlo en cada push. |
| Idle timeout (interactivo) | 20 min según una página, 60 min según otra | Discrepancia entre páginas oficiales citada por varias guías. Para pushes por API (ejecución desatendida tipo Save & Run All) no debería aplicar; no confiar en sesiones interactivas abiertas: la cuota corre mientras la sesión GPU está abierta, aunque no entrene. |

Consecuencias para el Modelo ROOT: entrenamiento reanudable por sesiones
(checkpoint frecuente, ≤12 h por sesión), datos pretokenizados montados como
dataset (no descargar corpus dentro de la sesión GPU: quemaría cuota), y
checkpoint completo de 1,74 GB (ver `fuentes-datos.md` §3) que cabe de sobra
en los 20 GB de working junto a una segunda copia en rotación.

## 2. Datasets (documentado)

- **200 GB por dataset** y **200 GB de datasets privados en total** por
  cuenta (anuncio oficial de Kaggle que duplicó los límites anteriores de
  100 GB; la documentación de Datasets lo recoge). Nuestro dataset
  tokenizado (6,0 GB en la opción de 3.000 M tokens) va sobrado.
- **Máximo 50 ficheros de primer nivel**; para más, carpetas/archivo. Los
  archivos comprimidos subidos se descomprimen en el lado de Kaggle: evitar
  `.zip` para los `.bin` (doble espacio y sorpresas); subir los shards
  `uint16` como ficheros sueltos de ~500 MB (12 ficheros).
- Privado por defecto al crear por CLI; hacerlo público sería decisión
  expresa (no se hará: el corpus derivado incluye Wikipedia CC BY-SA).
- Límite por fichero en subida por API: no consta una cifra oficial vigente
  en lo consultado; shards de 500 MB son conservadores. **Por verificar** en
  la primera subida real (velocidad y procesado hasta estado `ready`).

## 3. Ruta API oficial (CLI `kaggle`)

El CLI oficial (Python ≥3.11; versión 2.2.5 en noviembre de 2026 según las
guías consultadas) cubre todo el ciclo sin tocar la web:

```bash
# Datos: crear dataset privado y nuevas versiones
kaggle datasets init -p datos/            # genera dataset-metadata.json
kaggle datasets create -p datos/          # privado por defecto
kaggle datasets version -p datos/ -m "v2"
kaggle datasets status jonpecia/<slug>    # esperar a ready

# Kernel: push (crea versión y la ejecuta), estado, logs, output
kaggle kernels push -p kernel/ --accelerator NvidiaTeslaT4 --timeout <segundos>
kaggle kernels status jonpecia/<slug>     # QUEUED / RUNNING / COMPLETE / ERROR
kaggle kernels logs jonpecia/<slug>       # logs (JSON-lines); -f para seguir
kaggle kernels output jonpecia/<slug> -p salida/ [--file-pattern "regex"]
kaggle kernels pull jonpecia/<slug> -p kernel/ -m   # bajar código+metadata

# Cuota (CLI ≥2.2.1)
kaggle quota                              # GPU/TPU: used / remaining / total / refreshAt
```

`kernel-metadata.json` (campos según `docs/kernels_metadata.md` del repo
oficial; ejemplo para este proyecto):

```json
{
  "id": "jonpecia/modelo-root-train",
  "title": "Modelo ROOT train",
  "code_file": "train.py",
  "language": "python",
  "kernel_type": "script",
  "is_private": true,
  "enable_gpu": true,
  "enable_internet": true,
  "machine_shape": "NvidiaTeslaT4",
  "dataset_sources": ["jonpecia/modelo-root-datos"],
  "kernel_sources": ["jonpecia/modelo-root-train"]
}
```

- `machine_shape: "NvidiaTeslaT4"` = **GPU T4 x2** (la gratuita). Es el campo
  que elige la GPU; solo `enable_gpu: true` sin `machine_shape` caía
  históricamente en la P100 por defecto. El flag `--accelerator NvidiaTeslaT4`
  del push lo sobrescribe. Poner ambos, siempre.
- `dataset_sources` monta datasets en `/kaggle/input/...` (solo lectura).
- `kernel_sources` monta el **output de un kernel anterior** como entrada:
  es la vía para reanudar desde el checkpoint de la sesión anterior sin
  descargar 1,74 GB y volver a subirlos como dataset en cada sesión.
- `enable_gpu`/`enable_internet` por defecto `false` si se omiten.
- El slug se deriva del título (minúsculas con guiones): id y título deben
  casar. No se pueden pasar argumentos de línea de comandos al script: la
  configuración va dentro del código que se empuja (o la escribe el lanzador
  en la copia que empuja).
- `--timeout` pone un tope propio menor que 12 h; `--no-run` guarda versión
  sin ejecutar.

### Qué permite la API y qué no

Permite (documentado): crear/versionar datasets privados, lanzar kernels
**con GPU por API** (push + `machine_shape`), seguir estado y logs, descargar
el output de `/kaggle/working`, consultar cuota, montar datasets y outputs de
kernels anteriores como entrada.

No permite / no consta:

- Verificar la cuenta, subir la cuota ni saltarse la cola: eso es de la web
  y de Kaggle. La cola de GPU existe («several minutes, longer if you have
  to wait in a queue»); en diciembre de 2026 hay reportes de cola.
- Extender una sesión más allá de 12 h ni «pausar» cuota: si se corta a las
  12 h, lo salvado es el último checkpoint escrito en `/kaggle/working`.
- Pasar argumentos al kernel ni gestionar secretos de Kaggle (Add-ons →
  Secrets es UI del notebook; la metadata no tiene campo de secretos). Si el
  entrenamiento necesitara un secreto, habría que buscar otra vía; el diseño
  actual no lo necesita (datos ya subidos, sin descargas con credenciales).
- Cancelar una ejecución en curso desde el CLI: no consta comando de
  cancelación en la documentación consultada. Mitigación: `--timeout`
  prudente en pruebas y código que guarda checkpoint y sale limpio ante
  señales/tiempo.
- Garantizar tamaño máximo de output descargable más allá de los 20 GB de
  working: el límite práctico de descarga de un fichero de 1,74 GB por
  `kernels output` está **por verificar en vivo**.

Nuestro cliente mínimo (`kaggle_api.py`) es una vía HTTP directa con el mismo
token; el CLI oficial es la referencia de comportamiento. Para operaciones de
escritura (push, datasets) conviene usar el CLI oficial o replicar sus
llamadas con cuidado, verificando primero con la medición de humo.

## 4. Qué falta verificar en vivo al primer push (checklist)

Nada de esto necesita a Jon; es trabajo nuestro en la fase 0, con una sesión
corta (~1 h de cuota como máximo, idealmente minutos):

1. Push de un kernel de humo con `enable_gpu: true`,
   `machine_shape: "NvidiaTeslaT4"`, `enable_internet: true`: confirmar que
   arranca en **T4 x2** (nvidia-smi / torch.cuda.device_count() == 2), no en
   otra cosa, y cuánto tarda la cola.
2. Internet real desde el kernel (p. ej. resolver y descargar un fichero
   pequeño de Hugging Face).
3. Cuota antes/después con `kaggle quota`: cuánto consume una sesión corta
   y si la cola consume cuota.
4. Dataset privado de prueba montado en `/kaggle/input`: ruta exacta, tiempo
   de procesado de la subida y estado `ready`.
5. Output: escribir un fichero grande (idealmente ~1,8 GB, tamaño de
   checkpoint; puede hacerse en kernel CPU para no gastar GPU) y descargarlo
   con `kernels output --file-pattern`, midiendo tiempo. Esto valida la ruta
   de respaldo del checkpoint fuera de Kaggle.
6. Reanudación: segundo push con `kernel_sources` apuntando al output del
   primero, leyendo el checkpoint desde `/kaggle/input`.
7. Ritmo real de entrenamiento (tokens/s en 2×T4, fp16) para fijar
   3.000 M vs 2.000 M tokens y el calendario hasta el 2026-12-30.

## 5. Riesgos

- **Cuota que se consume también en sesiones fallidas** y mientras la sesión
  GPU está abierta sin entrenar: cerrar/no dejar sesiones interactivas;
  cada push debe ir con código ya probado en local en lo posible.
- **Corte a las 12 h**: checkpoint cada ~30 min y al acercarse el límite
  (salida limpia programada, p. ej. parar de entrenar a las 11,5 h y guardar).
- **Cola**: puede retrasar el arranque; con el objetivo del 2026-12-30 y
  19–33 h estimadas de GPU para 3.000 M tokens, la cuota de 30 h de esta
  semana es justa: la medición de humo decide entre 3.000 M y 2.000 M, y
  conviene no gastar cuota en descargas ni en depuración dentro de Kaggle.
- **Cambios de Kaggle**: cuota, hardware y límites pueden cambiar sin aviso
  (la P100 se retiró en septiembre de 2026). El diseño reanudable y con
  copias fuera (checkpoint descargado a Oracle/workspace) protege el avance.
- **Uso aceptable**: nada de cuentas duplicadas ni usos ajenos a ML; una sola
  cuenta, la de Jon, con su cuota.
