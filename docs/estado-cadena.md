# Modelo ROOT — estado de la cadena en lote

Fichero vivo: lo actualiza la vigilancia automática (`modelo-root-cadena`,
cada 30 min) en cada cambio de fase. Cualquier sesión futura debe leer este
fichero y `docs/cadena-lote.md` antes de tocar la cadena. No depender de
memoria: el estado real se confirma siempre por API de Kaggle.

## Autorización

Jon dio su OK expreso el 2026-12-27 20:04 CET, literal: «Lanza la cadena
en lote de Modelo ROOT con el código embebido: sesión de datos en CPU y
sesiones de entrenamiento GPU encadenadas en Kaggle reanudando del
checkpoint, aunque esté fuera.» Jon estará fuera 5 días desde el 1 de
enero con el PC cerrado: todo en lote vía API, sin él.

## Configuración

- 144.988.032 parámetros, 3.000 M tokens (55/35/10 EN/ES/mate, sin código).
- micro=8, accum=16, 262.144 tokens/paso, 11.444 pasos, variante
  micro8+KV+CE+compile medida a 28.375 tok/s → ~29,4 h GPU puras.
- Cuota ~29 h la semana del 27-12; renueva sábado 2 de enero 01:00 Madrid.
- Aula: https://jpecina.duckdns.org/root/ (Oracle /opt/modelo-root).

## Fase actual

- **Fase: ENTRENAMIENTO COMPLETADO el 2026-12-29. La GPU 4 corta
  (v4, lanzada 06:33 CET con `--expect-resume --max-minutes 180`)
  cerró los 525 pasos que faltaban: paso 11.444/11.444,
  2.999.975.936 tokens, validación final ES 3,1707 / EN 3,1062,
  mejor val 3,1382. Curva final publicada en el aula con
  `--finished` (115 puntos, verificada desde fuera). La vigilancia
  automática se desactiva; siguiente fase (GGUF + despliegue en
  Oracle + chat) se coordina con Jon.**
- Datos CPU `jonpecia/modelo-root-datos` v1: lanzado 20:04 CET, `complete`
  a las 21:45 CET (1 h 41 min), sin errores. Manifiesto verificado por API:
  2.866.196.009 tokens únicos de entrenamiento (EN 1.650.729.108 =
  FineWeb-Edu 1.200.081.659 + Cosmopedia 300.142.896 + Wikipedia
  150.504.553; ES 1.050.997.453 = FineWeb-2 840.224.538 + Wikipedia
  210.772.915; mate 164.469.448) + validación val_en 2.154.917 /
  val_es 2.250.087. Bins ~5,73 GB. Tokenizador definitivo BPE verificado:
  vocab 32.768, 32.507 merges.
- Matiz mate: la fuente dio 164 M de los 300 M previstos (solo se
  configuraron 2 shards auto_math_text + Khan Academy y se agotaron). El
  mezclador pondera 55/35/10 y rebobina mate (~1,82 épocas) para llegar a
  3.000 M entrenados; el resto va ~1 época. Decisión: no repetir la sesión
  de datos por esto; queda registrado aquí y en el diario.
- GPU 1 `jonpecia/modelo-root-entrenamiento` v1 lanzada 2026-12-27
  21:46 CET, `running` 22:54 CET, **`complete` confirmado por API el
  2026-12-28 08:24 CET**, sin errores: paso 3.877/11.444,
  1.016.332.288 tokens, ritmo real ~30.600 tok/s (mejor que los 28.375
  del humo), mejor val 3.4206; última validación paso 3.800:
  val_es 3.4661 / val_en 3.3751 (paso 100: 6.2961 / 6.2752). Curva real
  publicada en el aula (38 puntos, verificada desde fuera vía
  `/root/api/status` y `/root/api/metrics`). Respaldo
  `respaldo-ckpt-s1.pt` (1.740.013.963 bytes) en `~/workspace/modelo-root/`
  (ignorado por git, no subir). Diario ES/EN actualizado.
  OJO permisos: tras scp de métricas a `/opt/modelo-root/data/` hay que
  `chmod 644` (llegan 660 y el contenedor del aula no los lee; verificado
  2026-12-28).
- GPU 2 v2 lanzada 2026-12-28 08:35 CET con `--expect-resume` y ambas
  fuentes kernel (datos + entrenamiento v1); `queued` al lanzar y
  `running` confirmado por API el 2026-12-28 09:54 CET. Es la primera
  prueba en vivo de la auto-referencia: si el checkpoint no llega, aborta
  en segundos (error) y toca la reserva de cadena-lote.md; la reanudación
  efectiva se confirmará con el log/métricas al completar.
- Aritmética tras GPU 1: quedan 1.984 M tokens ≈ 18 h a 30.600 tok/s.
  Cuota semana: ~19,5 h restantes tras 9,5 consumidas → GPU 2 (9,5 h) +
  GPU 3 (~8,5 h) podrían cerrar esta semana si las colas son cortas;
  train.py para solo al llegar a 3.000 M. Si la cuota corta, relanzar
  tras la renovación del 2 de enero 01:00 Madrid.
- GPU 2 v2 `complete` confirmado por API el 2026-12-28 19:15 CET, sin
  errores: reanudación exacta del checkpoint de GPU 1 probada en vivo
  (la auto-referencia funciona). GPU 3 v3 lanzada 19:16 CET con
  `--expect-resume`, `queued` por API, sin duplicar (el cron aún no la
  había lanzado). OJO lección: la API `/kernels/output` solo expone la
  salida de la ÚLTIMA versión; al lanzar la v3, las métricas y el
  checkpoint de la v2 dejaron de ser descargables por API (probado:
  `kernelVersion`/`version` → 400). No se pierden: el notebook de la
  GPU 3 copia `metrics.jsonl`, `ckpt-last.pt` y `ckpt-best.pt` de la
  salida anterior a su propia salida, así que las cifras exactas de la
  GPU 2 y el respaldo se recuperan al completar la GPU 3. Para el
  futuro: descargar métricas y respaldo ANTES de lanzar la siguiente
  sesión si la cola lo permite. Estimación GPU 2 (no medida): paso
  ~7.700, ~2.020 M tokens acumulados; quedan ~980 M ≈ 8,9 h a
  30.600 tok/s, dentro del defecto de 570 min (train.py para solo en
  3.000 M). Cuota semana: ~19,5 h consumidas (humo ~0,5 + 9,5 + 9,5),
  quedan ~10,5 h → la GPU 3 cabe esta semana con ~1,5 h de margen.
- GPU 3 v3 `complete` confirmado por API el 2026-12-29 06:24 CET, sin
  errores (paró por max-minutes): paso 10.919/11.444,
  2.862.350.336 tokens, mejor val 3.1424; última validación paso
  10.900: val_es 3.1751 / val_en 3.1096. Cifras exactas GPU 2
  recuperadas de las métricas copiadas: validación paso 7.200
  val_es 3.2739 / val_en 3.1967. Curva real publicada en el aula
  (109 puntos, verificada desde fuera vía `/root/api/status`,
  `/root/api/metrics` y `/root/diario.json` con 17 entradas). Respaldo
  `respaldo-ckpt-s3.pt` (1.740.014.091 bytes) descargado ANTES de
  lanzar la GPU 4. Diario ES/EN actualizado y aula redesplegada.
  OJO rsync: sincronizar web/, server/ y deploy/ cada uno a su
  subdirectorio en /opt/modelo-root/ (el rsync agrupado a la raíz
  aplanó contenidos y dejó /opt/modelo-root/data en 2770, aula en 502;
  reparado con chmod 755 en data/ y 644 en sus ficheros).
- Faltan 525 pasos = 137.625.600 tokens ≈ 1,3 h a ~29.000 tok/s.
  Cuota semana: ~29 h consumidas estimadas (humo ~0,5 + 3×9,5) sobre
  ~30 → la GPU 4 puede cortarse por cuota antes de cerrar; si pasa,
  leer log, esperar renovación 2 de enero 01:00 Madrid y relanzar
  reanudando del checkpoint de la v4 (guardado en cada validación).
- GPU 4 v4 `complete` confirmado por API el 2026-12-29 08:54 CET, sin
  errores y sin corte de cuota: reanudó del checkpoint de la GPU 3 y
  train.py paró solo al llegar al objetivo, paso 11.444/11.444,
  2.999.975.936 tokens, pérdida train final 2,9007, validación final
  paso 11.444: val_es 3,1707 / val_en 3,1062, mejor val 3,1382, ritmo
  final 28.372 tok/s. Métricas completas descargadas y curva final
  publicada en el aula con `--finished` (115 puntos, chmod 644 tras
  scp, verificada desde fuera vía `/root/api/status` con
  `training: finished` y `/root/api/metrics`). Diario de cierre ES/EN
  (18 entradas) y aula redesplegada verificada desde fuera.
  Respaldo final `respaldo-ckpt-final.pt` (1.740.014.091 bytes,
  integridad zip verificada) fuera de Kaggle en
  `~/workspace/modelo-root/` (ignorado por git, no subir).
- Cadena cerrada: no lanzar más sesiones de entrenamiento. Siguiente
  fase, a coordinar con Jon: conversión GGUF, despliegue cuantizado en
  Oracle y chat del aula etiquetado con paso y pérdidas (modelo base,
  sin ajustar a instrucciones; fase diseñada en `deploy/README.md`).

## Registro de sesiones

| Sesión | Slug | Lanzada | Estado | Notas |
|---|---|---|---|---|
| Datos CPU | jonpecia/modelo-root-datos | 2026-12-27 20:04 CET | complete 21:45 CET | v1, sin cola; 2.866 M tokens únicos verificados |
| GPU 1 (9,5 h) | jonpecia/modelo-root-entrenamiento | 2026-12-27 21:46 CET | complete 2026-12-28 ~07:17 CET | v1, desde cero; paso 3.877, 1.016 M tokens, val ES 3.4661 / EN 3.3751 |
| GPU 2 (9,5 h) | jonpecia/modelo-root-entrenamiento | 2026-12-28 08:35 CET | complete 2026-12-28 19:15 CET | v2, reanudación exacta probada; cifras exactas en metrics copiado a GPU 3 |
| GPU 3 (9,5 h) | jonpecia/modelo-root-entrenamiento | 2026-12-28 19:16 CET | complete 2026-12-29 madrugada (max-minutes) | v3, `--expect-resume`; paso 10.919, 2.862 M tokens, val ES 3.1751 / EN 3.1096 |
| GPU 4 (corta, máx. 3 h) | jonpecia/modelo-root-entrenamiento | 2026-12-29 06:33 CET | complete 2026-12-29 mañana (confirmado por API 08:54 CET) | v4, `--expect-resume --max-minutes 180`; paso 11.444/11.444, 2.999.975.936 tokens, val ES 3,1707 / EN 3,1062, mejor val 3,1382 — ENTRENAMIENTO TERMINADO |

## Reglas de la vigilancia (conservadoras)

1. Nunca dos sesiones GPU a la vez; antes de lanzar, confirmar por API que
   la anterior terminó (complete/error) y que no hay otra en curso.
2. Nunca cancelar ni relanzar por cola larga: en cola no se consume cuota.
3. Ante error: leer el log completo (`download_output.py`) antes de
   relanzar; corregir la causa; relanzar reanudando del último checkpoint
   (pérdida máxima 30 min). Si la causa exige una decisión de Jon (gasto,
   cambio de tamaño/tokens, credenciales), parar y avisarle.
4. Respetar la cuota semanal: si una sesión se corta por cuota, esperar a
   la renovación (2 de enero 01:00 Madrid) y relanzar reanudando.
5. Tras cada sesión GPU: publicar métricas reales en el aula
   (`kaggle/publicar_metricas.py` → scp a `/opt/modelo-root/data/`),
   respaldar `ckpt-last.pt` fuera de Kaggle, entrada de diario ES/EN,
   redespliegue agrupado en Oracle verificado desde fuera, commit+push.
6. Avisar a Jon solo con hitos reales (datos listos, sesión completada con
   paso/pérdidas ES-EN, entrenamiento terminado, checkpoint en el chat) o
   problemas que necesiten su decisión. Sin novedades, silencio.
7. Actualizar este fichero en cada cambio de fase y hacer commit+push.

## Riesgos abiertos

- Auto-referencia kernel-source (sesión que se adjunta a sí misma) no
  probada en vivo: `--expect-resume` aborta en segundos si no llega el
  checkpoint. Reserva: descargar `ckpt-last.pt` y subirlo como dataset
  privado, o slugs por sesión.
- Cola batch GPU de diciembre: puede alargar el calendario sin consumir
  cuota; el cierre puede cruzar al 2–3 de enero.
- Compile inestable en batch: reserva sin compile a 20.824 tok/s (40 h);
  decisión con log delante, no automática.
- Entrega el 30 de diciembre pase lo que pase: aula con curva real hasta
  donde llegue y, con ≥1 sesión completa, checkpoint intermedio en el
  chat etiquetado como modelo base en entrenamiento.

## Despliegue en Oracle (2026-12-29, OK expreso de Jon 09:43 y 09:51 CET)

- Checkpoint final convertido a GGUF Q8_0 (155.297.280 bytes, sha256
  0f955ccd…f8) con `src/convert_gguf.py` (lector de lista blanca; se
  corrigió para el OrderedDict con `_metadata` y el estado RNG numpy
  del checkpoint real, marcadores inertes, nada ejecutado). Q4_K_M
  imposible: 896/2.688 no son múltiplos de 256.
- Servicio `root-llm` (llama.cpp oficial b13741 arm64 por digest) en
  Oracle solo en 127.0.0.1:3971, 2 CPU / 1 GB, `restart: unless-stopped`,
  GGUF en `/opt/modelo-root/models/` (fuera de GitHub). Aula recreada
  con `ROOT_LLAMA_URL` por red interna de compose; cola de 1 y límites
  por IP activos; inferencia no expuesta a internet.
- `checkpoints.json` y `status.json` (fase `deployment`) publicados en
  `/opt/modelo-root/data/` con chmod 644: paso 11.444,
  2.999.975.936 tokens, ES 3,1707 / EN 3,1062, modelo base sin ajustar.
- Verificado desde fuera: aula 200, `/root/api/status` con
  `chat.available: true` e `instruction_tuned: false`, POST
  `/root/api/chat` ES 105,7 tok/s y EN 109,2 tok/s (80 tokens, SSE),
  RAM root-llm ~216 MiB tras generar. Conversión verificada contra
  pasada numpy de referencia con los mismos pesos: top-5 idéntico en
  prompt corto y largo. Calidad honesta: modelo base pequeño, texto
  torpe con mezclas ES/EN y bucles; muestras reales en
  `checkpoints.json`. Siguiente fase solo si Jon la pide: ajuste por
  instrucciones.

## Corrección tokenizador (2026-12-29, tras prueba de Jon)

- El chat escribía ensalada: la conversión GGUF y el aula usaban el
  tokenizador provisional de la primera oleada, no el definitivo de
  la sesión de datos (solo 345/32.768 piezas con el mismo id).
  Diagnóstico completo con números en `docs/diagnostico-tokenizador.md`.
- Corregido: tokenizador definitivo en `server/data/tokenizer.json`
  y en Oracle, GGUF Q8_0 reconvertido (155.295.552 bytes, sha256
  8b78789c…be3f2), servicios reiniciados, muestras y diario (20
  entradas) actualizados, verificado desde fuera (118 tok/s ES/EN,
  texto coherente). El modelo y el entrenamiento estaban bien.
