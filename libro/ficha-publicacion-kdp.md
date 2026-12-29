# Ficha de publicación — «Modelo ROOT: mi primer LLM» (Amazon KDP)

Preparada el 2026-12-27 y actualizada el 2026-12-29 con el entrenamiento
terminado y, en actualización menor del mismo día, con el despliegue en
Oracle ya medido y el chat abierto. La publicación la hace Jon desde su cuenta de autor de KDP; nadie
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
pagar un euro de GPU. Después, el modelo quedó desplegado en serio en la CPU de un
servidor Oracle modesto: GGUF Q8_0 de 155.295.552 bytes, chat abierto a
unos 118 tokens por segundo en español e inglés, con unos 216 MiB de
RAM, etiquetado con honestidad como modelo base sin ajustar a instrucciones
—continúa texto coherente en español e inglés, puede caer en bucles si genera
mucho, y el libro cuenta también el error de su primer despliegue: un
tokenizador equivocado que lo hizo responder ensalada hasta que se corrigió
el mismo día—.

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
- Despliegue cerrado el 2026-12-29 e incorporado en actualización menor:
  GGUF Q8_0 de 155.295.552 bytes y 110 tensores (Q4_K_M imposible: la
  dimensión 896 no es múltiplo de 256), llama.cpp en CPU solo en
  127.0.0.1:3971 con 2 CPU, límite 1 GB, cola de 1 y límites por IP,
  inferencia no expuesta a internet; velocidad medida por el chat público
  unos 118 tok/s ES/EN, RAM ~216 MiB; chat etiquetado como
  modelo base (2.999.975.936 tokens, ES 3,17 / EN 3,11). Corrección
  2026-12-29 incorporada: el primer despliegue usó el tokenizador
  provisional (345/32.768 ids comunes con el definitivo; pérdida desplegada
  7,43/7,32 frente a validación 3,17/3,11); corregido, pérdida 2,63/2,32 y
  respuestas coherentes ES/EN; GGUF reconvertido 155.295.552 bytes, ~118
  tok/s. Diario del aula: 20 entradas.
  Ajuste por instrucciones: fase siguiente solo si Jon lo pide.
