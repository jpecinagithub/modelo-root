# Ficha de publicación — «Modelo ROOT: mi primer LLM» (Amazon KDP)

Preparada el 2026-12-27. La publicación la hace Jon desde su cuenta de autor de KDP;
nadie más debe publicar por él.

## Datos del libro

- **Título:** Modelo ROOT: mi primer LLM
- **Subtítulo:** Cómo implementar tu primer modelo de lenguaje, explicado de manera sencilla y con servicios gratuitos
- **Autor:** Jon Peciña Iturbe
- **Idioma:** Español
- **Serie:** ninguna (o «Modelo ROOT» si habrá continuación con el modelo entrenado)

## Descripción para Amazon (copiar y pegar)

Entrenar un modelo de lenguaje necesita una GPU. Usarlo, no.

Este libro cuenta, paso a paso y sin dar nada por entendido, cómo se construye Modelo ROOT: un modelo de lenguaje bilingüe español-inglés de 145 millones de parámetros, entrenado desde cero con la GPU gratuita de Kaggle y desplegado en serio en la CPU de un servidor Oracle modesto. Todo con recursos gratuitos.

Si no sabes lo que es un token, empiezas por el principio: qué es un token y un tokenizador, qué son los parámetros, cómo aprende una red desde el perceptrón y el problema XOR hasta el Transformer, qué datos lee el modelo y con qué licencias, cómo se entrena por sesiones reanudables, cómo se cuantiza para que quepa en una CPU y cómo se prueba con un chatbot.

No es un manual de teoría: es un diario de construcción real, con sus números, sus colas de espera en la GPU gratuita y sus límites honestos. Y no lees solo: el proyecto tiene un aula interactiva viva y gratuita (cabina, lecciones, probador de tokenizador, explorador de arquitectura, laboratorio, simulaciones y chat) para seguir cada capítulo con las manos en la masa.

Para curiosos de la inteligencia artificial que quieren entender de verdad cómo se hace un LLM, sin gastar un euro en infraestructura.

## Palabras clave (7 huecos de KDP)

1. modelo de lenguaje LLM desde cero
2. inteligencia artificial para principiantes
3. entrenar un LLM gratis Kaggle
4. Transformer explicado sencillo
5. tokenizador BPE parámetros
6. desplegar modelo en CPU
7. aprendizaje automático divulgación

## Categorías sugeridas (elegir en el árbol de KDP)

- Libros > Informática, internet y medios digitales > Inteligencia artificial
- Libros > Ciencia y tecnología > Informática > Aprendizaje automático
- Kindle > Informática y tecnología > Inteligencia artificial

(Si el árbol español difiere, equivalentes en inglés: Computers & Technology >
Artificial Intelligence > Natural Language Processing.)

## Precio orientativo

- **eBook Kindle:** 4,99 € (banda de regalías del 70 % en KDP: 2,99–9,99 €).
- **Tapa blanda 6×9, ~100 páginas, blanco y negro:** 9,99 € orientativo.
  KDP calcula el coste de impresión al subir el interior; ajustar para que la
  regalía quede positiva y el precio siga siendo de divulgación. Revisar el
  precio mínimo que KDP imponga por mercado antes de confirmar.

## Ficheros a subir

| Edición | Interior | Portada |
|---|---|---|
| Tapa blanda 6×9 | `modelo-root-interior.pdf` | `portada-kdp.pdf` (cubierta completa con sangrado) |
| Kindle | `modelo-root.epub` (o el DOCX `modelo-root.docx`) | `portada-ebook.jpg` (1600×2560) |

En tapa blanda: tamaño 6×9 pulgadas, papel blanco, sin sangrado en el interior
(las figuras van dentro de los márgenes), cubierta con sangrado ya incluido.

## Pasos exactos de Jon en KDP

1. Entrar en kdp.amazon.com con su cuenta y completar, si falta, datos de autor,
   fiscales y bancarios (eso solo puede hacerlo él).
2. «Crear» → «Libro de tapa blanda». Idioma español, título y subtítulo de arriba,
   autor Jon Peciña Iturbe. Sin ISBN propio: aceptar el ISBN gratuito de KDP si no quiere
   comprar uno (ojo: ese ISBN solo vale dentro de Amazon).
3. Descripción, palabras clave y categorías de esta ficha. Marcar que el contenido
   es apto para todos los públicos si KDP lo pregunta.
4. Subir `modelo-root-interior.pdf` y `portada-kdp.pdf`. Elegir 6×9, papel blanco,
   interior sin sangrado, cubierta con sangrado.
5. Abrir la vista previa de KDP y revisar: índice, numeración, figuras legibles,
   ninguna página en blanco inesperada, lomo centrado.
6. Precio de tapa blanda (orientativo 9,99 €) y territorios: todos.
7. Crear la edición Kindle enlazada: subir `modelo-root.epub` y `portada-ebook.jpg`,
   precio 4,99 €, y decidir si entra en KDP Select (exclusividad de 90 días en
   Kindle Unlimited) o no. Recomendación: no entrar al principio si quiere poder
   regalar el EPUB fuera de Amazon; entrar si prefiere el escaparate de Unlimited.
8. Publicar y esperar la revisión de Amazon (suele tardar de horas a unos días).
9. Pedir una copia de prueba física antes de anunciarlo, para ver el libro real.

## Avisos honestos antes de publicar

- El libro está escrito el 27-12-2026 con el modelo aún sin entrenar y así lo dice.
  Cuando ROOT esté entrenado y desplegado, conviene una segunda edición o un
  capítulo de cierre con los números reales; KDP permite actualizar el interior.
- Si el conteo final de páginas cambia, hay que regenerar la portada de papel
  (el lomo depende del número de páginas): `LIBRO_PAGINAS=<n> python3 scripts/portada.py`.
- Revisar en la vista previa que las capturas del aula se leen bien en blanco y negro.
