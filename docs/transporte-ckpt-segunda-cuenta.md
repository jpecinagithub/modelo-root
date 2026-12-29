# Modelo ROOT — transporte del checkpoint base a la segunda cuenta

Fecha: 2026-12-29. Contexto: el SFT se cierra HOY con una **segunda cuenta
de Kaggle** (otras 30 h de GPU). El checkpoint base (1,74 GB,
`respaldo-ckpt-final.pt` en este workspace; en Kaggle vive privado como
salida de `jonpecia/modelo-root-entrenamiento`, `salida/ckpt-last.pt`) tiene
que llegar a esa cuenta sin exponer los pesos públicamente. La segunda cuenta es **`jpecina410`** (verificada 2026-12-29).

El notebook `modelo-root-sft` acepta el checkpoint de dos maneras, sin
secretos permanentes:

1. **Por `/kaggle/input`** (opciones a/b/c): fichero llamado exactamente
   `ckpt-base.pt` o `ckpt-last.pt` en cualquier input adjunto. Si hay
   varios con contenido distinto, aborta listándolos; si falta, aborta en
   segundos. Nunca entrena desde cero.
2. **Por URL temporal firmada** (opción d): placeholder `CKPT_BASE_URL`
   que `push_kernel.py --ckpt-url <url> --ckpt-sha256 <sha>` sustituye en
   el momento del lanzamiento. La URL no se imprime en logs ni en el
   dry-run, pero **queda dentro de la versión privada del notebook**
   (historial de versiones incluido): solo vale con caducidad corta.

## Recomendación cerrada (cerrar hoy, mínima fricción): opción (a)

**Crear en la cuenta `jonpecia` un dataset privado desde la salida del
notebook de entrenamiento y compartirlo con `jpecina410` como colaborador
«Can View». Cero bytes se mueven**: el checkpoint ya está en Kaggle, no hay
subida de 1,74 GB desde ningún sitio, sigue privado, y está documentado
que un colaborador viewer de un dataset puede escribir kernels sobre esos
datos (es decir, adjuntarlo como input en su propio notebook).

Qué debe hacer Jon exactamente (UI de Kaggle, cuenta `jonpecia`, ~5 min):

1. Abrir el notebook `modelo-root-entrenamiento` y su pestaña **Output**.
2. **Create Dataset** desde la salida (la guía oficial de datasets lo
   describe así: «click Create Dataset from the Output tab on your
   rendered Notebook and select the files you want to use»). Seleccionar
   solo el checkpoint final (`salida/ckpt-last.pt`; si la UI permite
   renombrar, `ckpt-base.pt` es el nombre más claro, pero el notebook
   acepta ambos).
3. Título/slug: `modelo-root-ckpt-base`. Visibilidad **Private** (es el
   defecto; no tocar a Public). Crear y esperar a que termine el
   procesado.
4. En el dataset → **Settings / Collaborators** (sección Sharing):
   añadir a `jpecina410` con permiso **Can View**.
5. Avisar del usuario exacto de la segunda cuenta. Con eso lanzamos:
   `push_kernel.py sft --usuario jpecina410 --conector custom.kaggle2
   --kernel-source jpecina410/modelo-root-sft-datos
   --dataset-source jonpecia/modelo-root-ckpt-base`.

Riesgos de (a): el buscador de colaboradores puede tardar en indexar una
cuenta recién creada (reportado en el foro de Kaggle: «try again
tomorrow»); si `jpecina410` no aparece hoy, pasar al plan B (c). Y la
segunda cuenta necesita **verificación por teléfono** para GPU e internet
en kernels; sin eso no hay sesión SFT aunque el checkpoint llegue.

## Opciones en detalle

### (a) Compartir dataset/kernel entre cuentas desde la UI

- **Dataset (recomendado)**: como arriba. Pros: sin mover bytes, privado,
  permiso revocable, documentado que el viewer puede usarlo en kernels.
  Contras: pasos manuales de Jon en la UI; posible retraso de indexación
  del usuario nuevo en el buscador de colaboradores.
- **Kernel**: compartir `jonpecia/modelo-root-entrenamiento` como
  colaborador viewer/editor también existe (Share en el editor). Pero no
  consta documentado que la segunda cuenta pueda adjuntar la salida de un
  kernel ajeno compartido como `kernelDataSources` en su propio push por
  API; el dataset sí tiene ese uso documentado. No apostar el cierre de
  hoy a lo no documentado.
- Grupos de Kaggle (Groups): compartir con un grupo también vale, pero
  añade crear grupo + invitación + aceptación; más fricción que un
  colaborador directo para dos cuentas de la misma persona.

### (b) Subir el ckpt como dataset privado en la segunda cuenta desde la UI

Pros: todo queda en la segunda cuenta, sin dependencia de permisos entre
cuentas. Contras: el fichero de 1,74 GB vive en este workspace
(`respaldo-ckpt-final.pt`), **no consta copia en el PC de Jon**; habría
que pasárselo primero y luego subirlo desde su conexión (1,74 GB dos
veces). Es la vía con más fricción para Jon. Solo si (a) y (c) fallan.

### (c) Subida de dataset vía API con el token de la segunda cuenta (plan B)

El flujo oficial de subida sí soporta binarios grandes; es el que usa el
CLI de Kaggle (verificado en la documentación pública y en el SDK
`kagglesdk`, 2026-12-29):

1. `POST /api/v1/datasets/upload/file/{content_length}/{last_modified_epoch_seconds}`
   con `fileName` → devuelve `{token, createUrl}`.
2. `PUT` de los bytes a `createUrl` (URL firmada de Google Cloud Storage;
   la firma es la autorización, el token de Kaggle no va en ese PUT). El
   CLI oficial usa subida reanudable para ficheros grandes.
3. `POST /api/v1/datasets/create` con `ownerSlug`, `slug`, `title`,
   `isPrivate: true` y `files: [{token}]`; esperar a estado `ready`.

Límites que aplican (ya en `docs/kaggle-api-y-limites.md`): 200 GB por
dataset y 200 GB privados por cuenta; 1,74 GB cabe de sobra.

Pros: lo hacemos nosotros desde este workspace con el token de la segunda
cuenta (conector `custom.kaggle2`), sin tocar Jon nada más que registrar
el token; el dataset queda privado en su cuenta. Contras: **no probado en
vivo en este proyecto** (nuestro cliente actual solo hace GET/POST JSON;
habría que añadir el PUT firmado y el create, y probarlo: el primer paso
JSON es trivial, el PUT de 1,74 GB desde esta VM y el procesado hasta
`ready` son lo no medido). Es el plan B si el colaborador no aparece en
el buscador hoy. No se ha lanzado ni probado nada de esto en esta tarea.

### (d) URL temporal firmada desde Oracle embebida en el notebook

Servir `respaldo-ckpt-final.pt` desde Oracle con una URL firmada de
caducidad corta y pasarla con `push_kernel.py sft --ckpt-url ... 
--ckpt-sha256 ...` en el lanzamiento; el notebook la descarga a
`/kaggle/working/ckpt-base.pt` y verifica el hash.

Pros: no depende de permisos entre cuentas ni de la API de datasets; el
notebook ya lo soporta. Contras: el checkpoint no consta en Oracle (habría
que subir 1,74 GB allí y montar la firma en Caddy: trabajo nuevo hoy), la
URL queda en el historial de versiones del notebook privado (con
caducidad de horas el riesgo es bajo, pero existe), y Kaggle descarga
desde Oracle a velocidad no medida. Viable como último recurso, no como
plan A.

### (e) Otras vías descartadas

- **Dataset público temporal**: expone los pesos a cualquiera; descartado
  por requisito.
- **Hugging Face privado / GitHub release / Drive**: mover 1,74 GB a un
  tercer servicio y gestionar otro token en el notebook (secreto en
  celda = mala práctica; los Secrets de Kaggle son UI por cuenta). Más
  fricción y más superficie que (a)/(c).
- **Trocear el checkpoint en el notebook** (base64): 1,74 GB → ~2,3 GB de
  texto; inviable.

## Resumen para Jon

1. Registrar el token de la segunda cuenta por la vía segura como
   `custom.kaggle2` y decirnos su usuario exacto (`jpecina410`).
2. Verificar la segunda cuenta por teléfono si aún no lo está (GPU +
   internet).
3. En `jonpecia`: dataset privado `modelo-root-ckpt-base` desde la salida
   de `modelo-root-entrenamiento` (solo el checkpoint) y compartirlo con
   `jpecina410` como **Can View**.
4. Si `jpecina410` no aparece en el buscador de colaboradores, decirlo: se
   pasa al plan B (c), subida por API desde aquí con su token.

Fuentes (leídas 2026-12-29): guía oficial de datasets de Kaggle
(creación desde salida de notebook, Sharing privado/colaboradores),
documentación de Groups de Kaggle (permisos Can View/Edit/Administrate),
`kagglesdk` datasets (`ApiUploadDatasetFileRequest` →
`/api/v1/datasets/upload/file/...`, token + `createUrl`), y
`docs/kaggle-api-y-limites.md` de este repo.
