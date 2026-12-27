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

- **Fase: GPU 1 en ejecución (confirmado por API 2026-12-27 22:54 CET;
  lanzada 21:46 CET, salió de la cola entre ambas comprobaciones).**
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
  21:46 CET (un solo push, tras confirmar por API que no existía ninguna
  sesión de entrenamiento creada por el cron): estado `queued` al lanzar y
  `running` confirmado por API a las 22:54 CET, sin mensaje de fallo.
  No cancelar ni relanzar; esperar a que complete.
- Siguiente paso al completar GPU 1: publicar métricas en el aula,
  respaldar `ckpt-last.pt` fuera de Kaggle y lanzar GPU 2 con
  `--expect-resume` + datos + propio notebook (ver docs/cadena-lote.md).

## Registro de sesiones

| Sesión | Slug | Lanzada | Estado | Notas |
|---|---|---|---|---|
| Datos CPU | jonpecia/modelo-root-datos | 2026-12-27 20:04 CET | complete 21:45 CET | v1, sin cola; 2.866 M tokens únicos verificados |
| GPU 1 (9,5 h) | jonpecia/modelo-root-entrenamiento | 2026-12-27 21:46 CET | running 22:54 CET | v1, desde cero, solo datos adjuntos |
| GPU 2 (9,5 h) | jonpecia/modelo-root-entrenamiento | — | pendiente | `--expect-resume` + datos + propio notebook |
| GPU 3 (9,5–11 h) | jonpecia/modelo-root-entrenamiento | — | pendiente | `--expect-resume`; cierra 3.000 M o 4ª corta |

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
