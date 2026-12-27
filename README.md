# Modelo ROOT

Modelo de lenguaje bilingüe español-inglés de **144.988.032 parámetros**
(~145 M), entrenado desde cero en la GPU gratuita de Kaggle y desplegado
cuantizado en el servidor Oracle de Jon, con una **aula interactiva** para
entender el proceso de elaboración paso a paso: lecciones guiadas,
predicciones antes de ver resultados, probador de tokenizador, explorador de
arquitectura, curva de pérdida anotada por checkpoint, laboratorio de
generación y diario de elaboración.

La raíz como prolegómeno y fundamento: proyecto nuevo e independiente,
arrancado el 2026-12-27 con objetivo de aplicación viva en Oracle el
2026-12-30. Autor: jpecina.

## Arquitectura (decisión y porqué)

Decoder compatible con Llama, implementación PyTorch propia y comentada en
español (`src/model.py`), con nombres de pesos idénticos a HF
`LlamaForCausalLM` para convertir a GGUF/llama.cpp sin fricción:

| Pieza | Valor |
|---|---|
| Vocabulario BPE byte-level | 32.768 |
| Dimensión | 896 |
| Capas | 12 |
| Cabezas Q / KV (GQA, head_dim 64) | 14 / 7 |
| MLP SwiGLU intermedio | 2.688 |
| Contexto de entrenamiento | 1.024 |
| Norma / posición / sesgos | RMSNorm / RoPE θ=10.000 / sin sesgos |
| Embeddings | atados (tied) |
| **Parámetros exactos** | **144.988.032** (alternativa: 110.119.680) |

El plan inicial citaba MLP 3.584 y 145.905.536 parámetros (MLP clásico);
al pasar a SwiGLU+GQA para compatibilidad llama.cpp, el total exacto es
144.988.032. Cuantizado estimado: Q8_0 ~154 MB, Q4_K_M ~90–100 MB,
RAM de inferencia 300–500 MB en Oracle (a medir).

## Datos (55 % EN / 35 % ES / 10 % mate)

Solo fuentes con licencia clara, verificadas el 2026-12-27
(`docs/fuentes-datos.md`, `data/sources.json`):

- EN: FineWeb-Edu `sample-10BT` (ODC-By) 1.200 M tokens, Cosmopedia
  Stanford (Apache-2.0) 300 M, Wikipedia EN (CC BY-SA+GFDL) 150 M.
- ES: FineWeb-2 `spa_Latn` (ODC-By) 840 M, Wikipedia ES 210 M.
- Mate: Cosmopedia `auto_math_text` (Apache-2.0) 300 M.
- Código: **cero**. Decisión del 2026-12-27 (Jon delegó y se decidió):
  el 10 % íntegro a matemáticas, sin código, porque no apareció fuente
  de código con licencia clara y texto directo (verificado) y no se
  mete código dudoso en el modelo.

Ruta elegida: descarga directa desde Hugging Face **dentro de Kaggle en
sesión CPU** (no quema cuota GPU), leyendo Parquets por row-groups y
parando al objetivo; tokenización a binarios uint16 (3.000 M tokens =
6,0 GB) que viajan entre sesiones como kernel sources. La alternativa
pretokenizada fuera exigiría subir 6 GB, inviable con el cliente API
actual. Detalle y números en `data/README.md`.

Ya existe un **tokenizador BPE real de 32.768 piezas** entrenado con una
muestra de 24 MB de las seis fuentes (6.235 documentos) en
`server/data/tokenizer.json`, que activa el probador del aula. El
definitivo se reentrenará en Kaggle con muestra mayor antes de tokenizar
el corpus. Ejemplo medido: «La raíz del modelo crece en español.» = 8
tokens; «The root of the model grows in English.» = 9.

## Entrenamiento

`src/train.py`: DDP 2×T4, fp16 con GradScaler (T4 no tiene bf16),
acumulación hasta ~0,5 M tokens/paso, AdamW (0,9/0,95, wd 0,1 solo
matrices 2D), warmup+coseno, clip 1,0, checkpoint atómico cada 30 min /
final / señal / `--max-minutes` (rotación último+mejor+periódico),
reanudación exacta (modelo, optimizador, scaler, paso, offsets por fuente,
RNG), métricas JSONL con pérdida val ES y EN separadas, muestras fijas
ES/EN por checkpoint. Checkpoint completo ~1,74 GB.

Kaggle por API (cuenta de Jon verificada y token guardado por vía segura;
ningún secreto en este repo): el código viaja embebido en base64 en la
primera celda del notebook (32 KB) porque el cliente solo hace GET/POST
JSON. Notebooks generados en `kaggle/notebooks/` (humo GPU, datos CPU,
entrenamiento GPU); scripts en `kaggle/` con dry-run por defecto.
Ruta manual secundaria en `kaggle/INSTRUCCIONES-JON.md`.

## Aula interactiva

`web/` + `server/` (Python solo librería estándar, sin build ni CDN),
ES/EN, responsive, PWA, pop-ups propios:

- Cabina: fases, estado real, curva de pérdida ES/EN con checkpoints
  pulsables (explicación + muestras) cuando haya métricas.
- 7 lecciones en bloques cortos autocontenidos para grabar (datos, BPE,
  arquitectura, entrenamiento, checkpoints, ajuste, cuantización), con
  «Predice antes de ver» y registro de aciertos en el navegador.
- Probador de tokenizador en vivo (BPE en el navegador desde
  `tokenizer.json`), comparación ES vs EN.
- Explorador de arquitectura manipulable con números en vivo y ROOT real
  como referencia.
- Laboratorio de generación por checkpoint y formulario de generación
  (cola de 1, límites por IP; 503 honesto hasta que haya modelo).
- Simulaciones etiquetadas: perceptrón/XOR y descenso de gradiente.
- Diario de elaboración y progreso formativo en localStorage, sin cuentas.
- Atención/embeddings: interfaz y endpoints preparados (501 honesto hasta
  el primer checkpoint).

Sin datos falsos: antes del entrenamiento, estado «entrenamiento
pendiente» y lecciones previas disponibles.

## Calendario de tres días

Cuello de botella real: cuota Kaggle ~30 h GPU/semana (reinicio sábado
00:00 UTC; el objetivo cae en la misma semana) y ritmo sin medir
(3.000 M tokens a 25–45 k tok/s = 19–33 h). Regla de decisión tras el
humo: tokens = mínimo(3.000 M, ritmo × 26 h), reservando ~2 h para ajuste
y fallos; si el ritmo es <22 k tok/s, valorar bajar a 110 M. Prioridad:
aplicación viva con modelo entrenado el día 3, no el número redondo.

- **Día 0 — hoy 2026-12-27 (hecho):** código de entrenamiento/datos,
  notebooks Kaggle, aula interactiva, tokenizador real de muestra,
  licencias verificadas, Oracle leído (puertos 3970/3971 libres,
  144 GB libres, 16 GiB RAM disponibles), pruebas locales verdes.
  Pendiente de OK de Jon: desplegar el aula en Oracle (`/root/`) y lanzar
  la medición de humo en Kaggle por API.
- **Día 1 — 2026-12-28:** humo GPU (15–30 min: tokens/s, memoria,
  guardar/reanudar, kernel-source-a-sí-mismo) → fijar tokens/tamaño.
  Sesión CPU de datos (tokenizador definitivo + bins ~6 GB). Primera
  sesión larga de entrenamiento (≤10 h con `--max-minutes 600`).
  Aula en Oracle mostrando métricas y checkpoints reales.
- **Día 2 — 2026-12-29:** segunda sesión de entrenamiento reanudando;
  con un checkpoint intermedio, probar exportación HF → GGUF Q8/Q4 y
  llama-server en Oracle midiendo tokens/s reales; laboratorio por
  checkpoint activo en el aula.
- **Día 3 — 2026-12-30:** tercera sesión si la cuota lo permite; ajuste
  por instrucciones corto (1–2 h) solo si el base está cerrado y queda
  cuota, si no queda como fase siguiente declarada; despliegue final del
  modelo en Oracle tras el aula, evaluación ES/EN con batería fija y
  cierre con números reales en el diario.

## Despliegue en Oracle (preparado, no ejecutado)

Una sola operación SSH agrupada (rsync + docker compose + nginx +
verificación), documentada en `deploy/README.md`, a lanzar con OK de Jon
avisando antes por las autorizaciones. Aula en contenedor
`127.0.0.1:3970` tras nginx en `/root/` (grep completo de rutas justo
antes; alternativa `/modelo-root/`), llama-server solo local en 3971
cuando exista el modelo. Detalle en `docs/despliegue-oracle.md`.

## Pruebas locales (2026-12-27, números reales)

- `tests/test_root.py` con el venv de la VM (torch CPU): **6/6 OK** en
  ~52 s — parámetros exactos 144.988.032 / 110.119.680, nombres HF y
  atado, forward/backward, mezcla 0,51 frente a objetivo 0,50 y offsets
  exactos, tokenizador ida-y-vuelta ES/EN, entrenar 6 pasos → reanudar →
  10 (pérdida 6,23 → 5,08, val ES registrada), exportación HF con 38
  tensores idénticos.
- `server/test_server.py`: **20/20 OK** — estado honesto, 404/503/501,
  generación contra stub con cola y límites, API key, anti-traversal y
  chat (503 honesto sin modelo, streaming SSE con stub, métricas,
  recorte de contexto a 1.024, formatos base/instrucciones).
- Servidor arrancado y comprobado con curl: `/` 200, health 200, status
  `training:"pending"` con `tokenizer_available:true`, `/api/tokenizer`
  200 (2.336.601 bytes), generate 503 honesto. JS válido con
  `node --check`. Sin captura visual real (no hay navegador en la VM):
  confirmar en pantalla tras desplegar, sobre todo móvil.
- Kaggle API verificada en lectura: `GET /kernels/list?group=profile`
  → 200, usuario `jonpecia`. Ningún kernel lanzado todavía.

## Estado tras los OK de Jon (2026-12-27)

- **Aula viva en Oracle**: https://jpecina.duckdns.org/root/ (contenedor
  `modelo-root-aula` en 127.0.0.1:3970 tras nginx, verificado desde
  fuera: `/root/` 200, health/status con `training:"pending"` y
  `tokenizer_available:true`, tokenizador 200, chat 503 honesto).
  Incluye la pestaña **Chat** pedida por Jon: hoy muestra «ROOT aún no
  ha nacido: el chat se activa con el primer checkpoint»; con modelo
  responderá en streaming con métricas reales.
- **GitHub público**: https://github.com/jpecinagithub/modelo-root
- **Mezcla decidida** (Jon delegó): 55/35/10 EN/ES/matemáticas, cero
  código por falta de fuente con licencia clara.
- **Medición de humo en Kaggle: pendiente de confirmación expresa de
  Jon** tras aviso de seguridad: el notebook lleva el código del
  proyecto embebido en base64 y se extrae/ejecuta en Kaggle; no se ha
  lanzado ningún kernel ni consumido cuota.
- Pendiente según cuota tras el humo: ajuste por instrucciones el día 3
  o fase siguiente con el base ya vivo.

## Estructura

```
src/       modelo, mezcla de datos, entrenamiento, exportación HF
data/      fuentes, tokenizador, preparación (streaming HF)
kaggle/    notebooks generados + scripts API (dry-run por defecto)
configs/   root-146m.json, root-111m.json, smoke-cpu.json
web/       aula interactiva ES/EN (sin build)
server/    API stdlib + data/tokenizer.json real de muestra
deploy/    Docker, compose, nginx, plan agrupado sin ejecutar
docs/      fuentes/licencias, Kaggle API y límites, despliegue Oracle
tests/     pruebas CPU del núcleo
```
