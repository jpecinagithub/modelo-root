# Humo 2 en sesión interactiva — guía para Jon (27-12-2026)

Por qué: el humo 1 dio **10.921 tokens/s** con micro-lote 4, un ritmo bajo
para 2×T4 (aprovecha ~8 % de la potencia teórica). Antes de decidir si el
modelo baja de 145 M a 111 M, medimos cuánto ganan las optimizaciones.
Una sola sesión, unos **15–25 minutos de cuota** (de las ~29,5 h que quedan
esta semana), sin tocar nada del notebook: él solo compara cinco variantes
y anota el resultado de cada una, aunque alguna falle por memoria.

## Pasos exactos

1. En Kaggle: **Create → New Notebook**.
2. **File → Import Notebook → pestaña GitHub** y pega:
   `https://github.com/jpecinagithub/modelo-root/blob/main/kaggle/notebooks/modelo-root-humo2.ipynb`
   Debe verse el título «Modelo ROOT — medición de humo 2».
3. Panel derecho **Session options**: **Accelerator → GPU T4 x2**,
   **Internet → On** (igual que en el humo 1).
4. **Run → Run All**, pestaña abierta y visible. Verás pasar las variantes
   una a una: `base_micro4`, `micro8`, `micro8_kv`, `micro8_kv_ce` y
   `micro8_kv_ce_compile`. La última tarda más al principio porque compila.
   Si una variante falla (por ejemplo, memoria), el notebook lo anota y
   sigue solo con la siguiente: no pulses nada.
5. Al final aparece el bloque **RESUMEN_HUMO2_JSON**: mándame captura
   completa de ese bloque.
6. **Save Version → Quick Save** (guardando la salida en ajustes
   avanzados) → **Save**. No elijas «Save & Run All».
7. Tres puntos junto a «Draft Session» → **Stop session**, para que la
   cuota deje de correr.

Con la mejor variante aplicamos la regla ya fijada: tokens = ritmo × 26 h
(con tope 3.000 M); si ni optimizado pasa de ~22.000 tok/s, recomendamos
111 M; si lo supera, se queda el 145 M. La decisión final es de Jon.
