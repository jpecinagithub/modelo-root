# Modelo ROOT en Kaggle — ruta manual (alternativa)

La ruta principal es por API (ver `api_route.md`); esto es solo por si un
día quieres lanzarlo tú a mano desde la web. Los notebooks ya llevan el
código dentro: no hay que subir nada más.

## Sesión de humo (15–30 min)

1. Entra en kaggle.com → **Create → New Notebook**.
2. **File → Import Notebook** y sube `kaggle/notebooks/modelo-root-humo.ipynb`.
3. Panel derecho **Settings**: Accelerator → **GPU T4 x2**; Internet → **On**.
4. **Run All**. Al final imprime `RESUMEN_HUMO_JSON`: cópialo y pásalo al
   coordinador (tokens/s, memoria, pérdida, reanudación OK).
5. **Save Version** (arriba a la derecha) para que la salida quede guardada.

## Sesión de datos (CPU, sin gastar GPU)

1. Importa `modelo-root-datos.ipynb` igual que arriba.
2. Accelerator → **None** (CPU); Internet → **On**. Run All (~30–90 min).
3. Save Version. Opcional: en la pestaña **Output**, «New Dataset» para
   convertir los datos (~6 GB) en dataset privado permanente.

## Sesiones de entrenamiento

1. Importa `modelo-root-entrenamiento.ipynb`; Accelerator **GPU T4 x2**,
   Internet **On**.
2. Panel derecho **Input → Add Input**: añade el notebook de datos (o el
   dataset) y, desde la segunda sesión, la salida de la sesión de
   entrenamiento anterior (trae el checkpoint para reanudar).
3. Run All y Save Version al terminar. La sesión para sola antes de las
   12 h guardando checkpoint; repetir hasta completar los tokens.
