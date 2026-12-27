# Modelo ROOT — medición de humo en sesión interactiva de Kaggle

Guía para Jon, 27-12-2026. La sesión interactiva la abres tú en tu
navegador; yo no lanzo nada. Objetivo: medir el ritmo real (tokens/s) del
modelo de 145 M en las 2×T4, comprobar que guarda checkpoint y que reanuda.

## Qué pasó con el intento anterior (para que sepas qué cambió)

El notebook enviado por API esperó en cola de 15:59 a 18:32 y al arrancar
falló en el primer paso: **falta de memoria en la GPU** (`CUDA out of
memory`). El micro-lote de 16 secuencias de 1.024 tokens no cabe en una T4
de 16 GB con este modelo. Ya está corregido en el notebook nuevo:
micro-lote de 4 y acumulación de 32, que procesa los mismos 262.144 tokens
por paso sin desbordar la memoria. Por eso hay que usar el notebook
**actualizado**, no el que ya está en tu cuenta de Kaggle.

## Pasos

1. **Descarga el notebook actualizado** desde GitHub:
   <https://raw.githubusercontent.com/jpecinagithub/modelo-root/main/kaggle/notebooks/modelo-root-humo.ipynb>
   (clic derecho → Guardar enlace como…, si el navegador lo abre como texto).
   Debe llamarse `modelo-root-humo.ipynb`.
   - Qué debes ver: un fichero de unos 43 KB en tu carpeta de descargas.

2. **Entra en Kaggle** con tu cuenta (jonpecia) y crea un notebook nuevo:
   botón **Create** (arriba a la izquierda) → **New Notebook**.
   - Qué debes ver: un editor vacío con una celda.

3. **Importa el notebook descargado**: menú **File** → **Import Notebook**
   → elige `modelo-root-humo.ipynb`.
   - Qué debes ver: el título «Modelo ROOT — medición de humo» y dos celdas
     de código (la segunda empieza con «# --- Humo»).
   - Si no encuentras «Import Notebook» o la pantalla difiere, mándame una
     captura de la parte superior del editor y te digo dónde pulsar.

4. **Enciende la GPU y el internet**, en el panel de la derecha,
   **Session options**:
   - **Accelerator** → **GPU T4 x2** (exactamente esa opción).
   - **Internet** → **On**.
   - Qué debes ver: al cambiar el acelerador, Kaggle reinicia la sesión.
     Puede salir un aviso de espera con tu **posición en la cola**; si sale,
     mándame captura con el número: es información valiosa y en la vía por
     API no se veía.
   - Si las opciones de GPU aparecen en gris o no dejan elegir, captura y
     me la mandas; no sigas a ciegas.

5. **Ejecuta todo**: menú **Run** → **Run All** (o el botón de ejecutar
   todo si lo ves). Deja la pestaña abierta y visible.
   - Qué debes ver, en orden:
     - «Código extraído en /kaggle/working/modelo-root-code»
     - «torch 2.11… | CUDA: True | GPUs: 2» y dos líneas «GPU 0/1: Tesla T4»
     - «[humo] GPUs detectadas: 2» con la memoria libre de cada una
     - «[humo 1/2 entrenamiento]» y líneas de pasos con pérdida y tok/s
     - «[humo 2/2 reanudación]» (continúa del paso 12 al 15)
     - Al final, un bloque **RESUMEN_HUMO_JSON** con los números.
   - Duración esperada una vez arranque la máquina: minutos, no horas.
     La sesión interactiva se cierra si pasan unos 20 minutos sin actividad
     en el editor: como el humo es corto, basta con no cerrar la pestaña y
     mover el ratón o hacer clic de vez en cuando si la espera se alarga.
     La cuota de GPU corre mientras la sesión está abierta, así que al
     terminar no la dejes abierta olvidada (paso 7).

6. **Mándame el resultado**: captura de pantalla del bloque final
   `RESUMEN_HUMO_JSON` (o copia y pega ese bloque en el chat). Los números
   que importan: `tokens_s_mediana_ultimos`, `perdida_primera`,
   `perdida_ultima`, `paso_final` (debe ser 15) y `checkpoint_bytes`.
   - Si algo falla, la celda imprimirá «=== ERROR EN EL HUMO: traceback
     completo ===»: mándame captura de ese bloque entero. No reintentes por
     tu cuenta; con el error delante decido el siguiente paso.

7. **Guarda la versión sin re-ejecutar**: botón **Save Version** (arriba a
   la derecha) → tipo de versión **Quick Save** → en ajustes avanzados,
   elige guardar la salida («Save output for this version when creating a
   Quick Save») → **Save**.
   - OJO: **no** elijas «Save & Run All (Commit)»: eso lanzaría otra
     ejecución completa en la cola por lotes, que es justo lo que estamos
     evitando.
   - Después, para la sesión: menú de tres puntos junto a «Draft Session»
     → **Stop session**, para que deje de correr la cuota.

## Qué pasará después, según el resultado

- **Si el humo sale bien**: con los tokens/s reales aplico la regla ya
  fijada —tokens objetivo = mínimo(3.000 M, ritmo × 26 h); si el ritmo es
  menor de 22.000 tok/s, recomiendo bajar a 111 M— y te traigo la decisión
  de tamaño y el plan de sesiones (datos CPU + sesiones largas) para tu OK.
- **Si vuelve a fallar**: con el traceback en pantalla sabremos la causa
  exacta en el acto (esta vez el notebook imprime todo), corrijo y
  repetimos el humo interactivo o valoramos la GPU alquilada con tope.
- **Si la cola interactiva también es larga**: la posición que te muestre
  Kaggle nos dirá cuánto esperar; con ese dato decidimos si seguir
  esperando o cambiar de ruta.
