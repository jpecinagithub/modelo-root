# Modelo ROOT — Fuentes de datos

Fecha de verificación: 2026-12-27. Método: API pública de Hugging Face
(`GET /api/datasets/<id>?full=true` y `GET /api/datasets/<id>/tree/main/<ruta>?recursive=true&expand=true`,
solo metadatos, sin descargar corpus) y lectura de las tarjetas (README) de cada dataset.
Convención: **verificado** = leído hoy en la API/tarjeta; **estimado** = cálculo propio
(los tokens dependen del tokenizador; las tarjetas cuentan con GPT-2, Mistral o palabras).

Modelo de referencia: ~145 M parámetros (vocab 32.768, dim 896, 12 capas, 14Q/7KV GQA,
contexto 1.024, MLP SwiGLU 2.688, embeddings atados). Recuento exacto con esa
configuración: 144.988.032 parámetros (embedding 29.360.128 = 20,3 % del total).

## 1. Fuentes candidatas verificadas

### 1.1 FineWeb-Edu — inglés educativo (fuente principal EN)

- Dataset: `HuggingFaceFW/fineweb-edu`, config `sample-10BT`. No gated, no privado.
- Licencia **verificada**: `odc-by` en metadatos y tarjeta: Open Data Commons
  Attribution License (ODC-By) v1.0, y uso sujeto además a los Terms of Use de
  Common Crawl.
- `sample-10BT`: **14 shards** parquet en `sample/10BT/`, **28,518 GB** en total
  (verificado por árbol de ficheros). Trece shards de ≈2,15 GB y uno final de
  0,54 GB; media 2,037 GB/shard.
- Tokens: la tarjeta dice «around 10B gpt2 tokens» (muestra aleatoria de
  sample-100BT ← sample-350BT). Ratio derivado: **≈351 M tokens GPT-2 por GB de
  parquet**; un shard completo ≈750 M tokens. Con nuestro BPE bilingüe de 32k el
  conteo EN será parecido (±10 %, estimado).
- El dataset completo es 1,3 T tokens (score ≥3); no lo necesitamos.

### 1.2 FineWeb-2 español — fuente principal ES

- Dataset: `HuggingFaceFW/fineweb-2`, config `spa_Latn`. No gated.
- Licencia **verificada**: ODC-By v1.0 + Terms of Use de Common Crawl (igual que
  FineWeb-Edu).
- `spa_Latn/train`: **146 shards**, **637,611 GB** de parquet (verificado);
  `spa_Latn/test`: 1 shard de 0,060 GB. Shards típicos de ≈4,85 GB (los últimos
  de cada volcado de Common Crawl son pequeños; media 4,34 GB).
- Tamaño según tarjeta: **261.523.749.595 palabras**, 441.287.261 documentos,
  1,32 TB de texto, 593,82 GB en disco. Ojo: la cifra de disco de la tarjeta
  (593,82 GB) no coincide con el árbol actual (637,6 GB); probablemente la
  tabla es de una versión anterior. Para planificar manda el árbol.
- Tokens **estimados**: 261,5 mil M palabras × 1,25–1,45 tokens/palabra (BPE
  bilingüe 32k en español) ≈ **330–380 mil M tokens** en total, es decir
  **≈520–600 M tokens por GB de parquet** y **≈2,5–2,9 mil M tokens por shard
  completo de 4,85 GB**. Un solo shard ya duplica todo el español que
  necesitamos: hay que leer en streaming y parar, o descargar el shard y usar
  una parte. Para no sesgar por un único volcado de Common Crawl, conviene
  tomar porciones de 5–6 shards distintos (los shards van agrupados por
  volcado) en vez del principio de uno solo.

### 1.3 Wikipedia ES/EN — calidad alta, licencia con condiciones

- Dataset: `wikimedia/wikipedia`, configs `20231101.es` y `20231101.en`
  (son las actuales en ese repo; última modificación 2024-01-09). No gated.
- Licencia **verificada**: `cc-by-sa-3.0` + `gfdl` en metadatos. La tarjeta:
  texto bajo GFDL y Creative Commons Attribution-ShareAlike 3.0.
- ES: 1.841.155 artículos, **13 shards, 3,494 GB** parquet (media 269 MB),
  texto 6,033 GB (`dataset_size` de la tarjeta).
- EN: 6.407.814 artículos, **41 shards, 11,631 GB** parquet (media 284 MB),
  texto 20,200 GB.
- Tokens **estimados** (bytes de texto ÷ 3,6–4,0 ES / 4,3–4,7 EN por token):
  ES ≈1,5–1,7 mil M, EN ≈4,3–4,7 mil M. Ratios: ≈450 M tokens/GB parquet ES,
  ≈390 M/GB EN.
- Qué implica CC BY-SA 3.0: atribución obligatoria y «share-alike» sobre el
  material adaptado. Entrenar un modelo no es redistribuir el texto, pero si
  algún día se publica el corpus tokenizado derivado, la parte Wikipedia
  debería ir bajo CC BY-SA. Medidas prácticas: (1) el dataset tokenizado en
  Kaggle se mantiene **privado** (no hay redistribución); (2) la web pública
  incluye página de atribuciones con Wikipedia CC BY-SA 3.0/GFDL y enlace;
  (3) no se promete una licencia permisiva sobre los pesos sin más análisis.
  Con una cuota pequeña (200 M tokens por idioma) el riesgo práctico es bajo y
  la ganancia de calidad, alta.

### 1.4 Cosmopedia — sintético educativo EN

- Dataset: `HuggingFaceTB/cosmopedia`. No gated. Licencia **verificada**:
  `apache-2.0` (tarjeta y metadatos). Generado con Mixtral-8x7B-Instruct.
- Total: **336 shards, 92,201 GB** parquet; la tarjeta declara >30 M ficheros
  y **25 mil M tokens** (tokenizador Mistral-7B) → ≈271 M tokens/GB parquet.
- Configs útiles (shards / GB parquet verificados):
  `auto_math_text` 18 / 4,461 GB · `khanacademy` 1 / 0,049 GB ·
  `openstax` 2 / 0,347 GB · `stanford` 13 / 3,302 GB ·
  `web_samples_v2` 118 / 32,658 GB · `web_samples_v1` 139 / 38,978 GB ·
  `stories` 43 / 11,902 GB · `wikihow` 2 / 0,502 GB.
- Nota: el `dataset_size`/`num_bytes` de la tarjeta está inflado (suma ~176 GB
  de «texto» para 25 mil M tokens); no usarlo para estimar tokens. Usar el
  ratio tokens/GB de arriba.
- Es inglés; sirve para EN educativo y para mate (`auto_math_text`,
  `khanacademy`, `openstax`).

### 1.5 Mate: OpenWebMath — recomendado

- Dataset: `open-web-math/open-web-math`. No gated.
- Licencia **verificada** en la tarjeta: ODC-By 1.0 + Common Crawl ToU
  (el campo `license` no aparece en los metadatos de la API; consta en el
  README). «We do not alter the license of any of the underlying data.»
- **114 shards, 27,431 GB** parquet (media 241 MB, verificado por árbol).
  La tarjeta declara 3 M documentos y **14,7 mil M tokens** → ≈536 M
  tokens/GB parquet. Discrepancia: el `download_size` de la tarjeta
  (16,37 GB) no coincide con el árbol (27,43 GB); manda el árbol.
- Texto web con LaTeX: bueno para que el modelo no sea analfabeto en
  notación, aunque parte es nivel universitario.

### 1.6 Código: opciones y por qué casi todas se descartan

- `bigcode/the-stack-smol`: **gated (auto)**, sin licencia en metadatos,
  31 ficheros JSON por lenguaje, 2,947 GB. La licencia real es la de cada
  fichero/repo de origen. Descartado para el plazo: gate + licencias mixtas.
- `HuggingFaceTB/smollm-corpus` config `python-edu`: licencia del corpus
  `odc-by`, pero **no contiene código**: solo `blob_id`, repo, ruta y score
  (7.678.448 filas, 2 shards, 0,644 GB). El contenido hay que bajarlo de
  Software Heritage S3 (la tarjeta estima ~6 h en 16 núcleos) y la licencia
  es la de the-stack-v2, por fichero. Descartado.
- `codeparrot/github-code-clean`: tarjeta con `license: apache-2.0`, pero eso
  no puede cubrir el código de terceros que contiene; no fiarse.
- `codeparrot/codeparrot-clean`: ~50 GB de Python, sin licencia de dataset,
  pero **cada fila trae campo `license`**. Es la única vía limpia y rápida:
  filtrar solo licencias permisivas (MIT/Apache-2.0/BSD) y guardar una
  muestra de auditoría. Riesgo residual: etiquetas de licencia erróneas en
  origen. Cuota pequeña (50 M tokens) o sustituir por más mate si filtra mal.

## 2. Mezcla 55/35/10: números

> **Decisión final de mezcla (2026-12-27):** Jon delegó la elección y se
> decidió **10 % matemáticas y cero código**. Motivo: ninguna fuente de
> código con licencia clara y texto directo pasó la verificación (§1.6);
> no se mete código dudoso. La mezcla vigente es la de `data/sources.json`
> (EN 1.650 M / ES 1.050 M / mate Cosmopedia 300 M en la opción de
> 3.000 M); las tablas de opciones de abajo quedan como análisis previo.


Reparto propuesto dentro de cada bloque (tokens contados ya con nuestro
tokenizador al tokenizar; el parquet es lo que hay que leer en streaming o
descargar, estimado con los ratios de §1):

### Opción A — 3.000 M tokens

| Bloque | Fuente | Tokens | Parquet a leer (est.) |
|---|---|---:|---:|
| EN 55 % (1.650 M) | FineWeb-Edu `sample-10BT` | 1.300 M | ≈3,7 GB (2 shards enteros = 4,3 GB) |
| | Wikipedia EN `20231101.en` | 200 M | ≈0,5 GB (2 shards ≈0,57 GB) |
| | Cosmopedia `web_samples_v2`+`stanford`+`openstax` | 150 M | ≈0,55 GB |
| ES 35 % (1.050 M) | FineWeb-2 `spa_Latn` (porciones de 5–6 shards) | 850 M | ≈1,5 GB en streaming (1 shard entero = 4,85 GB) |
| | Wikipedia ES `20231101.es` | 200 M | ≈0,45 GB (2 shards ≈0,54 GB) |
| Mate 10 % (300 M) | OpenWebMath (descartada: sin licencia) | — | — |
| | Cosmopedia `auto_math_text`+`khanacademy` | 100 M | ≈0,3 GB |
| | CodeParrot-clean filtrado permisivo | 50 M | ≈0,15 GB (muy estimado) |
| **Total** | | **3.000 M** | **≈7,5 GB en streaming; ≈13–15 GB si se bajan shards enteros** |

Validación: apartar antes de entrenar ~10 M EN + 10 M ES + 2 M mate de las
mismas fuentes (no entrenar con ellos): +22 M tokens, despreciable en GB.

Tokenizado `uint16`: 3.000 M × 2 B = **6,0 GB** (5,59 GiB) + validación 44 MB.

### Opción B — 2.000 M tokens (reducida)

Mismo reparto escalado ×2/3: EN 1.100 M (FineWeb-Edu 867 M, Wiki EN 133 M,
Cosmopedia 100 M), ES 700 M (FineWeb-2 567 M, Wiki ES 133 M), mate/código
200 M (OpenWebMath 100 M, Cosmopedia mate 67 M, código 33 M).
Parquet en streaming ≈**5,0 GB**; tokenizado `uint16` = **4,0 GB**.

## 3. ¿Cabe en Kaggle? (20 GB en /kaggle/working)

Checkpoint completo reanudable para 145 M parámetros:

| Componente | GB |
|---|---:|
| Pesos fp32 (maestro) | 0,580 |
| AdamW estados m+v fp32 | 1,160 |
| **Checkpoint completo (pesos fp32 + optimizador)** | **1,740** |
| Solo pesos fp16 (para exportar/respaldo ligero) | 0,290 |
| Solo pesos fp32 | 0,580 |

Presupuesto en `/kaggle/working` (opción A, peor caso):

- Datos tokenizados **montados como dataset** en `/kaggle/input` (solo
  lectura): **0 GB** en working. Es la vía recomendada.
- 2 checkpoints completos en rotación: 3,48 GB.
- Logs, muestras, tokenizador: <0,1 GB.
- **Total ≈3,6 GB de 20 GB.** Incluso copiando los 6,0 GB tokenizados dentro
  de working serían ≈9,6 GB: cabe, pero no hace falta.
- Subida del dataset tokenizado: 6,0 GB (A) o 4,0 GB (B), muy por debajo del
  límite de 200 GB/dataset y 200 GB privados totales (ver
  `kaggle-api-y-limites.md`). Trocear en ficheros de ~500 MB (12 ficheros en
  A) para subidas y reanudaciones cómodas, <50 ficheros de primer nivel.

El cuello de botella no es el disco: es descargar el checkpoint de 1,74 GB al
final de cada sesión si se quiere respaldo fuera de Kaggle (tiempo según
ancho de banda; verificar en el primer push) y la cuota semanal de GPU.

## 4. Recomendación final de fuentes exactas

1. **EN**: `HuggingFaceFW/fineweb-edu` config `sample-10BT`, shards
   `sample/10BT/000_00000.parquet` y `001_00000.parquet` (o streaming hasta
   1.300 M tokens); `wikimedia/wikipedia` `20231101.en` 2 shards;
   `HuggingFaceTB/cosmopedia` `web_samples_v2`/`stanford`/`openstax` en
   streaming hasta 150 M.
2. **ES**: `HuggingFaceFW/fineweb-2` config `spa_Latn`, streaming de porciones
   de 5–6 shards de `data/spa_Latn/train/` hasta 850 M tokens (no bajar
   shards enteros de 4,85 GB si el streaming funciona); `wikimedia/wikipedia`
   `20231101.es` 2 shards.
3. **Mate/código**: `open-web-math/open-web-math` streaming hasta 150 M;
   Cosmopedia `auto_math_text` (1–2 shards) + `khanacademy` entero (49 MB);
   `codeparrot/codeparrot-clean` filtrado a MIT/Apache/BSD hasta 50 M, o
   sustituir por +50 M de `auto_math_text` si el filtro da problemas.
4. Tokenizador BPE 32.768 entrenado sobre una muestra de lo ya descargado
   (sin descarga extra), con mezcla ES/EN proporcional.
5. Atribuciones en la web: FineWeb-Edu, FineWeb-2 y OpenWebMath (ODC-By 1.0 +
   Common Crawl ToU), Wikipedia (CC BY-SA 3.0/GFDL), Cosmopedia (Apache-2.0).
   Dataset tokenizado privado en Kaggle, no redistribuido.

Riesgos de datos para el plazo de 3 días: el streaming de FineWeb-2 y el
conteo real de tokens por fuente solo se confirman al tokenizar (los ratios
ES son estimados); si el streaming falla, bajar shards enteros sube la
descarga a ~13–15 GB, asumible fuera de Kaggle pero no dentro de una sesión
GPU (no gastar cuota GPU descargando: preparar y tokenizar fuera, subir el
`uint16` como dataset privado).
