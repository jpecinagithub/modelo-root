# Datos del Modelo ROOT — decisión de ruta con números

Verificación de fuentes vía API pública de Hugging Face (2026-12-27, solo
metadatos): licencias y tamaños reales de shard en `sources.json`.

## Mezcla (3.000 M tokens objetivo)

| Fuente | Lang | Licencia | Tokens | Shard real |
|---|---|---|---|---|
| FineWeb-Edu `sample/10BT` | EN | ODC-By | 1.200 M | 2,15 GB (~714 M tok/shard) |
| Cosmopedia `stanford` | EN | Apache-2.0 | 300 M | 254 MB |
| Wikipedia EN 20231101 | EN | CC BY-SA 3.0 + GFDL | 150 M | 330–420 MB |
| FineWeb-2 `spa_Latn` | ES | ODC-By | 840 M | **4,85 GB** (146 shards) |
| Wikipedia ES 20231101 | ES | CC BY-SA 3.0 + GFDL | 210 M | 245–688 MB |
| Cosmopedia `auto_math_text` + `khanacademy` | mate | Apache-2.0 | 300 M | 248 MB / 49 MB |
| Val EN: FineWeb-Edu shard 013 (no entrenado) | EN | ODC-By | 2 M | — |
| Val ES: FineWeb-2 `spa_Latn/test` (no entrenado) | ES | ODC-By | 2 M | 59,7 MB |

Reparto: 55 % EN / 35 % ES / 10 % matemáticas, **cero código**.
Decisión del 2026-12-27: Jon delegó la elección y se decidió mate 10 %
íntegro, porque no apareció una fuente de código con licencia clara y
campo `text` directo (tiny-codes está *gated*; codeparrot/the-stack-smol
sin licencia clara; python-edu de smollm-corpus solo trae metadatos, sin
texto — verificado). No se mete código de licencia dudosa. Descartado
también open-web-math (sin licencia declarada en su tarjeta).

## Ruta elegida: descarga directa HF dentro de Kaggle, sesión CPU

1. **Sesión CPU** (notebook `modelo-root-datos`, sin GPU: no quema cuota):
   `prepare_data.py` lee cada Parquet **por row-groups vía HTTP range**
   (HfFileSystem + pyarrow) y para al llegar al objetivo de tokens. Esto
   evita descargar entero el shard español de 4,85 GB y evita el pico de
   disco de guardar Parquets. Fallback si el streaming falla: descarga del
   shard, tokeniza y lo borra.
2. Primero recoge ~25 MB de muestra por fuente (~150 MB) y entrena el BPE
   32.768; después tokeniza a `.bin` uint16 por fuente con manifiesto
   (licencia, tokens, sha256, fecha).
3. La salida (`/kaggle/working/datos`, ~6 GB) se adjunta a las sesiones GPU
   como *kernel source* (o se convierte en dataset privado desde la UI de
   Kaggle, un clic, para que sea permanente).

### Números estimados (a confirmar en la primera sesión)

- Descarga efectiva con streaming hasta objetivo: **~9–12 GB** (EN edu
  ~3,6 GB; ES fineweb2 ~2–4,9 GB según tokens/shard real; resto ~3 GB).
  A 50–200 MB/s de red de Kaggle son 1–4 min puros; con límites de HF,
  presupuestar **10–30 min**.
- Tokenización: ~12 GB de texto (3.000 M tokens × ~4 caracteres) con
  `encode_batch` en 4 CPU: **10–30 min** estimados, más limpieza y
  descompresión Parquet.
- Tokenizador BPE 32.768 sobre ~150 MB: **3–10 min**.
- **Total preparación: 30–90 min de una sesión CPU**, sin tocar la cuota
  GPU de ~30 h/semana.
- Disco: bins 3.000 M × 2 bytes = **6,0 GB** + tokenizador/manifiesto
  despreciables. En sesiones GPU: 6 GB datos (montados, no cuentan en
  working si vienen como input) + checkpoints de **~1,74 GB** cada uno
  (modelo fp32 0,58 GB + AdamW 1,16 GB): último + mejor + 1 periódico
  ≈ 5,2 GB en `/kaggle/working` de 20 GB. Sobrado.

### Por qué no dataset privado pretokenizado desde fuera

Preparar fuera (VM/Oracle/PC) exigiría descargar ~10 GB, tokenizar con CPU
débil y **subir 6 GB a Kaggle**: el cliente API disponible solo hace JSON
(no sube binarios), y la subida manual de 6 GB desde el PC de Jon es lenta
y frágil. La ruta directa en Kaggle hace todo donde está la red rápida y
la CPU de la sesión, y el resultado queda ya dentro de Kaggle.

### Riesgos de datos

- Tokens reales por shard de FineWeb-2 ES y Cosmopedia: no verificados sin
  descargar; si un shard da menos de lo previsto, `sources.json` ya lista
  shards extra y el pipeline sigue hasta el objetivo o agota la lista (el
  manifiesto dice los tokens reales; la mezcla se renormaliza sola).
- Wikipedia CC BY-SA: compartir-igual; el modelo no redistribuye el corpus,
  pero la atribución debe constar en la ficha pública del proyecto.
- Si el humo obliga a recortar tokens, `--scale 0.5` prepara la mitad sin
  cambiar código ni mezcla.
