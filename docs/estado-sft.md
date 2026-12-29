# Modelo ROOT — estado del ajuste por instrucciones (SFT)

Actualizado: 2026-12-29 ~11:40 CET.

## Qué pasó hoy

Jon decidió cerrar el SFT hoy en su cuenta principal `jonpecia`
(2026-12-29 11:37 CET), porque la segunda cuenta `jpecina410` fue
rechazada por Kaggle con «Your account is too new to run notebooks.
Please try again later.» al lanzar la sesión CPU de datos; ahí no se
creó sesión ni se consumió cuota.

En `jonpecia`:

1. **Datos SFT en CPU: completos.** `jonpecia/modelo-root-sft-datos` v1
   lanzado 11:38 CET, `complete` a las 11:40 CET, sin GPU y sin cola.
   Manifiesto revisado antes de gastar GPU:
   - Total 14.163 ejemplos: ES 6.662 (47 %) / EN 7.501.
   - Train 13.455 (ES 6.329 / EN 7.126), val 708 (ES 333 / EN 375).
   - Por fuente en train: OASST2 ES 3.885 / EN 4.690; Aya ES 2.344 /
     EN 2.336; identidad propia ES 100 / EN 100.
   - Tokens train 4.306.659 (supervisados 3.020.129); total
     4.523.296. Tokenizador definitivo verificado por sha256
     `5d93d51e…202c`. Licencias: OASST2 y Aya Apache-2.0 humanos,
     identidad propia.
   - Nota honesta: son menos ejemplos que los 21.000–28.000 estimados
     en el plan (el filtrado de OASST2 dejó 4.206 conversaciones ES y
     5.315 EN), pero la proporción ES/EN y el suelo de español del
     40 % se cumplen. A lote 64 serían ~210 pasos/época, ~420 en
     2 épocas: menos GPU de la estimada, no más.
2. **GPU SFT: rechazada por cuota.** Push de `jonpecia/modelo-root-sft`
   con `--max-minutes 35`, kernel-sources
   `jonpecia/modelo-root-sft-datos` +
   `jonpecia/modelo-root-entrenamiento` (checkpoint base en su salida),
   a las 11:40 CET. Kaggle respondió literalmente:
   «Maximum weekly GPU quota of 30.00 hours reached.»
   No se creó kernel ni sesión; no se consumió cuota adicional. La
   estimación previa de ~29,3 h consumidas y ~40 min restantes era
   optimista: la cuota semanal de `jonpecia` está agotada del todo.

## Siguiente paso

La cuota se renueva el **2027-01-02 01:00 Europe/Madrid**. Con el OK
expreso de Jon para lanzar en lote aunque esté fuera, basta relanzar
exactamente:

```bash
cd ~/workspace/modelo-root
python kaggle/push_kernel.py sft \
    --kernel-source jonpecia/modelo-root-sft-datos \
    --kernel-source jonpecia/modelo-root-entrenamiento \
    --max-minutes 180 --execute
python kaggle/kernel_status.py modelo-root-sft
```

Los datos ya están preparados en la salida de
`modelo-root-sft-datos`; no hay que rehacerlos. El notebook aborta si
falta manifiesto o checkpoint base: nunca entrena desde cero. Tras
completar: descargar métricas/checkpoint, respaldar fuera de Kaggle,
examen «después» contra `docs/examen-antes-sft.md` (identidad 0/4,
2/20 en forma) y control de olvido frente a 2,63/2,32. **No desplegar
en el chat público hasta que Jon lo vea** (orden vigente).
