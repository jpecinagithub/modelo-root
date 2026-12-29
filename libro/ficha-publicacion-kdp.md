# Ficha de publicación — «Modelo ROOT: mi primer LLM» (Amazon KDP)

Preparada el 2026-12-27 y actualizada el 2026-12-29 con el entrenamiento
terminado. La publicación la hace Jon desde su cuenta de autor de KDP; nadie
más debe publicar por él.

**Decisión de Jon (2026-12-27): SOLO edición Kindle. Nada de tapa blanda.**

## Datos del libro

- **Título:** Modelo ROOT: mi primer LLM
- **Subtítulo:** Cómo implementar tu primer modelo de lenguaje, explicado de manera sencilla y con servicios gratuitos
- **Autor:** Jon Peciña Iturbe
- **Idioma:** Español
- **Serie:** ninguna (o «Modelo ROOT» si habrá continuación)

## Descripción para Amazon (copiar y pegar)

Entrenar un modelo de lenguaje necesita una GPU. Usarlo, no.

Este libro cuenta, paso a paso y sin dar nada por entendido, cómo se construye
Modelo ROOT: un modelo de lenguaje bilingüe español-inglés de 144.988.032
parámetros, entrenado desde cero con 3.000 millones de tokens en la GPU
gratuita de Kaggle. Y la cifra que lo resume todo: **las 30 horas gratuitas
semanales de Kaggle dieron tiempo**. Mediciones, tres sesiones de 9,5 horas y
una cuarta corta de 1,3 horas: en torno a las 30 horas del cupo semanal, sin
pagar un euro de GPU. Después, el modelo se despliega en serio en la CPU de un
servidor Oracle modesto.

Si no sabes lo que es un token, empiezas por el principio: qué es un token y un
tokenizador, qué son los parámetros, cómo aprende una red desde el perceptrón
y el problema XOR hasta el Transformer, qué datos lee el modelo y con qué
licencias, cómo se entrena por sesiones reanudables, cómo se cuantiza para que
quepa en una CPU y cómo se prueba con un chatbot.

No es un manual de teoría: es un diario de construcción real, con sus números,
su error de memoria GPU, sus colas de espera en la GPU gratuita, su curva de
aprendizaje real en español e inglés (de 6,30/6,28 a 3,17/3,11) y sus límites
honestos. Y no lees solo: el proyecto tiene un aula interactiva viva y gratuita
(cabina con la curva real, lecciones, probador de tokenizador, explorador de
arquitectura, laboratorio, simulaciones y chat) para seguir cada capítulo con
las manos en la masa.

Para curiosos de la inteligencia artificial que quieren entender de verdad cómo
se hace un LLM, sin gastar un euro en infraestructura.

## Palabras clave (7 huecos de KDP)

1. modelo de lenguaje LLM desde cero
2. inteligencia artificial para principiantes
3. entrenar un LLM gratis Kaggle 30 horas
4. Transformer explicado sencillo
5. tokenizador BPE parámetros
6. desplegar modelo en CPU
7. aprendizaje automático divulgación

## Categorías sugeridas (elegir en el árbol de KDP)

- Kindle > Informática y tecnología > Inteligencia artificial
- Libros > Informática, internet y medios digitales > Inteligencia artificial
- Libros > Ciencia y tecnología > Informática > Aprendizaje automático

(Si el árbol español difiere, equivalentes en inglés: Computers & Technology >
Artificial Intelligence > Natural Language Processing.)

## Precio orientativo

- **eBook Kindle:** 4,99 € (banda de regalías del 70 % en KDP: 2,99–9,99 €).
- Sin tapa blanda, por decisión expresa de Jon.

## Ficheros a subir (solo Kindle)

| Edición | Interior | Portada |
|---|---|---|
| Kindle | `modelo-root.epub` (o el DOCX `modelo-root.docx`) | `portada-ebook.jpg` (1600×2560) |

El PDF interior que genera `scripts/maquetar.py` es solo un artefacto interno
de revisión; no es una ruta de publicación.

## Bloqueo KDP y pasos exactos de Jon

KDP bloqueó la creación del título Kindle por el límite semanal de creación de
títulos; el restablecimiento calculado es el **2027-01-03 01:00
Europe/Madrid**. Hasta entonces, guardar el borrador si KDP lo permite.

1. Entrar en kdp.amazon.com con su cuenta y completar, si falta, datos de
   autor, fiscales y bancarios (eso solo puede hacerlo él).
2. «Crear» → «eBook Kindle» (solo Kindle). Idioma español, título y subtítulo
   de arriba, autor Jon Peciña Iturbe.
3. Descripción, palabras clave y categorías de esta ficha.
4. **Declarar el contenido generado con IA** donde KDP lo pregunte: el texto y
   las figuras fueron generados con IA bajo la dirección de Jon, a partir del
   diario y las métricas reales del proyecto.
5. Subir `modelo-root.epub` y `portada-ebook.jpg`.
6. Abrir la vista previa de KDP y revisar: índice navegable, figuras legibles,
   curva real y figura de la cuota de Kaggle correctas.
7. Precio 4,99 € y territorios: todos. Decidir si entra en KDP Select
   (exclusividad de 90 días en Kindle Unlimited) o no. Recomendación: no entrar
   al principio si quiere poder regalar el EPUB fuera de Amazon; entrar si
   prefiere el escaparate de Unlimited.
8. Publicar y esperar la revisión de Amazon (suele tardar de horas a unos días).

## Estado de esta actualización (2026-12-29)

- Entrenamiento terminado el 2026-12-29: paso 11.444/11.444,
  2.999.975.936 tokens, validación final ES 3,1707 / EN 3,1062, curva real de
  115 puntos incorporada como figura (datos en `datos-validacion.csv`).
- Cuota gratuita de Kaggle: en torno a las ~30 h semanales, sin que ninguna sesión se cortara por cuota; las
  colas y la sesión de datos en CPU no consumen cuota GPU.
- Hueco conocido: el despliegue en Oracle y la apertura del chat estaban en
  curso al cerrar esta actualización. Cuando haya velocidad CPU y respuestas
  reales medidas, una actualización menor del manuscrito en KDP puede
  incorporarlas; KDP permite actualizar el interior ya publicado.
