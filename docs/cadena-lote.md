# Modelo ROOT — cadena de entrenamiento en lote (lista para lanzar)

Estado: **LANZADA el 2026-12-27 ~20:04 CET** con el OK expreso de Jon
(«Lanza la cadena en lote de Modelo ROOT con el código embebido… aunque
esté fuera»). Sesión de datos CPU `jonpecia/modelo-root-datos` v1 en
ejecución sin cola al lanzar. Vigilancia automática cada 30 min
(cron `modelo-root-cadena`); estado vivo en `docs/estado-cadena.md`.
Todo comando de lanzamiento lleva `--execute`; sin él, `push_kernel.py`
es dry-run y no lanza nada.

## Configuración final (decidida con el humo 2)

Medido en sesión interactiva de Jon, 2026-12-27 ~20:01 CET, 2×T4:

| Variante | tok/s (mediana pasos 6+) |
|---|---|
| base micro=4 accum=32 | 11.413 |
| micro=8 sin KV repetido | falló (OOM presumible) |
| micro=8 + KV repetido | 20.824 (memoria máx. 12,15 GB) |
| + CE por trozos | 20.803 |
| + torch.compile | **28.375** |

- Modelo: **144.988.032 parámetros**, 3.000 M tokens (55 % EN / 35 % ES /
  10 % matemáticas, sin código), 20,7 tokens/parámetro.
- **262.144 tokens/paso** (micro=8, accum=16, 2 GPU), **11.444 pasos**.
  No se vuelve a 524.288: la variante medida es esta; con 262 k hay el
  doble de actualizaciones (11.444 frente a 5.722), mejor para un modelo
  de este tamaño, y el lote ya está en el rango útil (el lote crítico de
  un 145 M ronda 0,25–0,5 M tokens; por encima, cada token extra por paso
  aporta menos). LR 6e-4 con warmup de 200 pasos (52 M tokens, 1,7 % del
  total) y coseno hasta el 10 %: coherente con este lote.
- **CE por trozos se queda**: no aporta ritmo (20.803 vs 20.824, ruido),
  pero evita materializar logits completos en fp32 y da margen de memoria
  (12,15 GB medidos de 15,6) frente a picos de la validación; equivalencia
  matemática exacta ya probada en CPU.
- `ROOT_SDPA_REPEAT_KV=1` y `--compile` siempre. Si compile fallara en la
  primera sesión batch (no falló en interactiva), la reserva es la misma
  config sin compile a 20.824 tok/s: 3.000 M serían 40 h y habría que
  cruzar al 2 de enero o recortar tokens; se decide con el log delante.
- Validación ES/EN cada 100 pasos (26 M tokens, ~114 puntos), checkpoint
  atómico cada 30 min y en cada validación, rotación último+mejor
  (2 × 1,74 GB = 3,5 GB de salida por sesión, muy por debajo de 20 GB).

## Mecanismo de paso entre sesiones (verificado/documentado)

No hace falta crear datasets: la **salida de un notebook se adjunta como
input de otro** con `kernelDataSources` en el push (documentado en el CLI
oficial y en guías de diciembre de 2026; la salida se conserva hasta 20 GB
en `/kaggle/working`). Los inputs se montan de solo lectura en
`/kaggle/input/...`; el notebook busca por glob `manifest.json` (datos) y
`ckpt-last.pt` (checkpoint), así que no depende de la ruta exacta.

- Datos: la sesión CPU deja ~6 GB de bins + tokenizador + manifiesto en su
  salida; cada sesión GPU la adjunta como `jonpecia/modelo-root-datos`.
  6 GB < 20 GB de output: cabe sin dataset. (Un dataset privado admitiría
  200 GB, pero crearlo desde la salida exigiría UI o subida binaria que
  nuestro cliente JSON no hace; kernel-source lo evita por completo.)
- Checkpoint: cada sesión de entrenamiento adjunta **su propio notebook**
  (`jonpecia/modelo-root-entrenamiento`) como kernel source para montar la
  salida de la versión anterior. Es el patrón documentado de reanudación,
  pero la auto-referencia no está probada en vivo en esta cuenta: por eso
  las sesiones 2 y 3 se lanzan con `--expect-resume`, que hace abortar el
  notebook en segundos si no aparece el checkpoint, sin quemar cuota ni
  entrenar desde cero por accidente. Si la auto-referencia fallara, la
  reserva es descargar `ckpt-last.pt` (1,74 GB) con `download_output.py` y
  subirlo como dataset privado, o usar slugs distintos por sesión.
- Si una sesión muere a mitad: su salida conserva el último checkpoint
  guardado (≤30 min de pérdida) y la siguiente sesión reanuda de ahí. Si
  queda en cola días: no consume cuota mientras espera; el calendario se
  desplaza, el entrenamiento no se rompe.

## Cadena paso a paso (comandos exactos)

```bash
cd ~/workspace/modelo-root

# 0) Dry-runs (no lanzan nada)
python3 kaggle/push_kernel.py datos
python3 kaggle/push_kernel.py entrenamiento \
    --kernel-source jonpecia/modelo-root-datos

# 1) Sesión CPU de datos (tokenizador definitivo + bins ~6 GB; 1-3 h est.)
python3 kaggle/push_kernel.py datos --execute
python3 kaggle/kernel_status.py modelo-root-datos        # hasta complete
python3 kaggle/download_output.py modelo-root-datos      # manifiesto en log

# 2) Sesión GPU 1 (9,5 h; desde cero, solo datos adjuntos)
python3 kaggle/push_kernel.py entrenamiento --execute \
    --kernel-source jonpecia/modelo-root-datos
python3 kaggle/kernel_status.py modelo-root-entrenamiento

# 3) Al completar: métricas al aula + respaldo del checkpoint fuera de Kaggle
python3 kaggle/download_output.py modelo-root-entrenamiento \
    --download salida/metrics.jsonl --out /tmp/metrics-train.jsonl
python3 kaggle/publicar_metricas.py /tmp/metrics-train.jsonl --salida-dir /tmp/aula
scp -F ~/.ssh/config /tmp/aula/metrics.jsonl /tmp/aula/status.json \
    appforge-oracle:/opt/modelo-root/data/
python3 kaggle/download_output.py modelo-root-entrenamiento \
    --download salida/ckpt-last.pt --out ~/workspace/modelo-root/respaldo-ckpt-s1.pt

# 4) Sesiones GPU 2 y 3 (9,5 h cada una; reanudan de la anterior)
python3 kaggle/push_kernel.py entrenamiento --execute --expect-resume \
    --kernel-source jonpecia/modelo-root-datos \
    --kernel-source jonpecia/modelo-root-entrenamiento
# repetir el paso 3 tras cada sesión; la última con --finished en publicar
```

Vigilancia sin Jon: `kernel_status.py` por API (queued/running/complete/
error) y el log con `download_output.py`. Tras cada sesión se publican la
curva ES/EN y el estado en el aula (paso 3) y una entrada de diario. El
checkpoint intermedio para el chat: descargar `ckpt-last.pt`, convertir a
GGUF y servir en Oracle etiquetado con paso y pérdidas reales (fase ya
diseñada en `deploy/README.md`).

## Aritmética de calendario

- Ritmo: 28.375 tok/s → 3.000 M tokens = **29,4 h GPU puras**. Con
  compilación inicial (~1 min), validaciones y checkpoints, sesiones de
  9,5 h × 3 = 28,5 h de pared dan ~2.900 M; la tercera sesión puede
  alargarse con `--max-minutes 660` si la cuota lo permite, o una cuarta
  sesión corta cierra el resto. El objetivo exacto lo manda
  `target_tokens`: train.py para al llegar a 3.000 M.
- Cuota: ~29 h restantes esta semana (humo consumió minutos), renueva el
  sábado 2 de enero 00:00 UTC (01:00 Madrid). En cola no se consume cuota.
  Si las tres sesiones corren esta semana, el total (~29–30 h de pared)
  roza el límite: si la tercera se corta por cuota, se relanza el 2 de
  enero con cuota nueva y reanuda del checkpoint. Jon está fuera del 1 al
  5 de enero con el ordenador cerrado: la cadena batch no lo necesita.
- Fechas estimadas desde el OK (datos 1–3 h CPU + colas): sin cola
  apreciable, fin el **29–30 de diciembre**; con colas de ~2,5 h por
  sesión como la del humo, fin el **30–31 de diciembre**; con cola larga
  o corte de cuota, el cierre cruza al **2–3 de enero**.
- Entrega el 30 de diciembre pase lo que pase: aula con la curva ES/EN
  real hasta donde haya llegado, diario al día y, si hay al menos una
  sesión completa (~970 M tokens), checkpoint intermedio en el chat
  etiquetado con paso y pérdidas, avisando de que es modelo base en
  entrenamiento. Nada simulado.

## Contingencias

- Cola batch atascada en ausencia de Jon: no se cancela ni se relanza a
  ciegas (volvería al final de la cola); se espera y se informa. Solo se
  interviene si el estado pasa a error, y entonces se lee el log antes de
  relanzar.
- Error de sesión: log por API, causa, corrección y relanzamiento
  reanudando del último checkpoint; pérdida máxima 30 min de cómputo.
- Auto-referencia kernel-source rechazada: reserva de dataset privado con
  el checkpoint descargado (1,74 GB) o slugs por sesión.
- Compile inestable en batch: misma config sin `--compile` (20.824 tok/s)
  y decisión de tokens/fecha con números delante.
