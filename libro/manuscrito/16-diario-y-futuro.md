# Capítulo 16. Diario de construcción y futuro: dónde estamos y qué viene

## Por qué cerrar con un diario

La mayoría de los libros técnicos se escriben al final, cuando todo ha salido bien y la historia se puede contar limpia, sin tropiezos. Este libro ha elegido otro camino: contarse mientras ocurre.

Por eso este capítulo es un diario con fecha. Lo que sigue es el estado real del Modelo ROOT a **27 de diciembre de 2026**, sin adornar. Lo hecho, lo decidido, lo que espera y lo que falta. Si lees este libro meses después, parte de lo que aquí figura como pendiente estará resuelto, y el diario vivo del aula te contará cómo. Pero me parece importante que quede constancia de este momento: el punto en el que el proyecto ya tiene nombre, aula y plan, pero todavía no tiene modelo entrenado.

## El arranque: un proyecto nuevo e independiente

El Modelo ROOT nace el 27 de diciembre de 2026 como un proyecto nuevo e independiente. No es la continuación de ningún modelo anterior ni se apoya en ellos: se empieza de cero, deliberadamente, para que el recorrido completo —datos, tokenizador, entrenamiento, despliegue— quede documentado como una sola historia.

El nombre también se fijó ese día, con una corrección expresa de Jon: se llama **«Modelo ROOT»**, así, exacto. *Root* significa «raíz» en inglés, y la idea es esa: la raíz como prolegómeno y fundamento de su formación en inteligencia artificial. No la copa del árbol, que es lo que todo el mundo mira, sino la parte que sostiene todo lo demás y que casi nadie ve.

Jon delegó el liderazgo completo del proyecto y puso un objetivo exigente: la aplicación educativa implementada en el servidor Oracle en tres días, con fecha objetivo del 30 de diciembre de 2026. Delegar así no significa desentenderse; significa confiar la ejecución y reservarse las decisiones que importan. Y hubo varias.

## Las decisiones del primer día

El 27 de diciembre se tomaron, en pocas horas, las decisiones que definen el proyecto. Las resumo porque cada una enseña algo.

**El tamaño.** Un modelo general bilingüe, en español e inglés, de unos 145 millones de parámetros: exactamente 144.988.032, con 12 capas, contexto de 1.024 tokens y vocabulario de 32.768 piezas. Ni tan pequeño que no aprenda nada interesante, ni tan grande que no quepa en los recursos gratuitos. El tamaño no es un número de marketing; es el resultado de cruzar lo que queremos enseñar con lo que podemos entrenar y servir gratis.

**Los datos.** 3.000 millones de tokens con una mezcla del 55 % en inglés, 35 % en español y 10 % de matemáticas, y **cero código**, por falta de una fuente de código con licencia clara. Jon delegó la mezcla y esta fue la decisión razonada: bilingüe porque el aula lo es, algo de matemáticas para dar estructura, y nada de código porque la licencia manda sobre las ganas.

**El entrenamiento.** Desde cero, en las tarjetas gráficas gratuitas de Kaggle —dos T4, sesiones de hasta unas 12 horas, unas 30 horas semanales— en sesiones reanudables. Con una advertencia hecha desde el primer día: 3.000 millones de tokens suponen entre 19 y 33 horas de GPU estimadas, y caben en tres días solo si la medición de humo confirma un ritmo alto. Si no, se recortan tokens o se baja el tamaño del modelo antes que entregar tarde. Poner la advertencia por escrito, antes de empezar, es una forma de respeto al lector y al propio proyecto.

**El despliegue.** Cuantizado en el servidor Oracle de Jon, diseñado con un presupuesto de 16 GB de memoria RAM y 200 GB de disco, conviviendo con otros servicios. Nada de máquina dedicada ni de factura mensual.

**Lo formativo como requisito.** Jon pidió expresamente que el proceso de elaboración fuera interactivo y realmente educativo: entender al máximo posible cómo se elabora el modelo. De ahí que la cabina sea un aula interactiva —lecciones por fase, predicciones antes de ver resultados, laboratorio por *checkpoint*— y no solo un panel de estado. Y pidió también, expresamente, un chat para probar el modelo y ver cómo responde, aparte de la aplicación educativa. Aprender y tocar: las dos cosas.

**El código público.** Repositorio en GitHub, público, solo con código: github.com/jpecinagithub/modelo-root. La receta abierta para que cualquiera pueda reproducirla, como viste en el capítulo anterior.

## El aula viva

Con esas decisiones tomadas, el aula interactiva se construyó y se desplegó en el servidor Oracle, y quedó viva en:

**https://jpecina.duckdns.org/root/**

Allí están ya la cabina, las lecciones, el probador de tokenizador, el explorador de arquitectura y las simulaciones que recorrimos en el capítulo 14. El chat, en cambio, muestra su estado de espera honesta, porque el modelo aún no existe como tal: hay arquitectura, hay plan y hay datos definidos, pero no hay parámetros entrenados.

## La sesión de humo, en cola

El otro hito del 27 de diciembre fue lanzar la **sesión de humo** en Kaggle: la prueba corta que debe medir el ritmo real de entrenamiento y confirmar que todo el circuito funciona.

Jon confirmó ese día que ya tenía su cuenta de Kaggle verificada, requisito para usar la GPU gratuita, y dio el visto bueno tanto a desplegar el aula en Oracle como a lanzar la medición de humo.

¿Y qué pasó? Que la sesión quedó **en cola**.

En diciembre de 2026, las colas para las tarjetas gráficas gratuitas de Kaggle eran de miles de personas. Muchísima gente quiere entrenar modelos sin pagar, y el recurso compartido tiene el tamaño que tiene. Así que la primera sesión de ROOT esperó su turno, como le pasará a la tuya si sigues el capítulo 15.

A fecha de este capítulo, por tanto, el estado es este: **el modelo no está entrenado todavía**. Ni un poco. Está diseñado, el aula está viva y la primera medición espera en la cola de Kaggle.

## Qué falta

Lo que queda por hacer está claro, y lo enumero en orden:

1. **La medición de humo.** Cuando la sesión salga de la cola, sabremos el ritmo real en tokens por segundo y podremos confirmar o ajustar el plan de 3.000 millones de tokens.
2. **El entrenamiento completo.** Varias sesiones de GPU reanudables, con sus *checkpoints* y su curva de pérdida vigilada, hasta completar el presupuesto de tokens o el recorte que la medición aconseje.
3. **El ajuste.** Una vez entrenado el modelo base, valorar si necesita un ajuste posterior para comportarse mejor en el chat —responder como asistente en lugar de limitarse a continuar texto— y hacerlo solo si aporta y con datos adecuados.
4. **La cuantización.** Convertir el resultado a GGUF en Q8 y Q4, medir los tamaños reales y compararlos con las estimaciones de este libro: unos 154 MB y unos 90-100 MB respectivamente.
5. **El despliegue del modelo.** Cargarlo en el servidor Oracle con su cola de un usuario, medir la velocidad real frente a la estimación de 25 a 80 tokens por segundo y encender el chat.
6. **La evaluación.** Probar el modelo con ejemplos en español e inglés, registrar aciertos y fallos con honestidad y publicar esa valoración en el aula y en el diario.

Cada paso puede traer sorpresas. La cola puede alargarse, el ritmo puede obligar a recortar, la calidad puede quedar por debajo de lo esperado. El compromiso del proyecto es contarlo tal como ocurra.

## Qué esperar, honestamente, de un modelo de 145 millones

Conviene cerrar las expectativas con la misma honestidad.

Un modelo de casi 145 millones de parámetros, entrenado con 3.000 millones de tokens, es un modelo **pequeño**. Para comparar: los grandes modelos comerciales son cientos o miles de veces mayores y se entrenan con cantidades de texto y de computación que no caben en ninguna capa gratuita.

¿Qué puede hacer, entonces, ROOT cuando esté entrenado?

- Escribir texto coherente en español e inglés durante párrafos razonables.
- Continuar frases y pequeños textos con gramática mayormente correcta.
- Mostrar, a escala visible, los fenómenos que estudia este libro: tokens, atención, pérdida, cuantización.
- Servir como banco de pruebas para experimentar sin coste.

¿Y qué no hará?

- No razonará como un modelo grande ni resolverá problemas complejos con fiabilidad.
- No tendrá conocimiento enciclopédico ni estará al día de la actualidad: sabrá lo que hubiera en sus datos de entrenamiento, con sus huecos.
- Inventará cosas a veces, con la misma seguridad con la que acierta. Es un fenómeno general de estos modelos, más visible cuanto más pequeños son.
- No sustituirá a un asistente comercial para trabajar. No es su propósito.

## Próximos pasos

A corto plazo, el camino es el de la lista anterior: humo, entrenamiento, cuantización, despliegue y evaluación, con el diario del aula registrando cada avance.

Y a largo plazo, lo que decida quien aprenda con él. Un modelo raíz no es un destino; es un punto de partida. Quien entienda ROOT entenderá los cimientos sobre los que se construye todo lo demás, y podrá seguir hacia modelos mayores, hacia el ajuste fino, hacia la evaluación rigurosa o hacia aplicaciones concretas, sabiendo ya qué hay debajo del capó.

## Epílogo: la raíz

Empezamos este libro sin dar nada por sabido, porque así se construyen los fundamentos: desde abajo, sin saltos.

Hemos visto que un modelo de lenguaje es, en el fondo, una máquina de predecir el siguiente trocito de texto, hecha de millones de numeritos ajustados con paciencia. Que aprende bajando una montaña a tientas. Que se puede adelgazar redondeando sus números. Que puede vivir en un servidor gratuito y responder desde una cola de un usuario. Y que todo el proceso, con sus colas y sus esperas, se puede contar a la vista de cualquiera.

La raíz de un árbol no se ve, pero sin ella no hay copa. Con la inteligencia artificial pasa algo parecido: los titulares hablan de los modelos gigantes, pero lo que sostiene tu comprensión es haber montado uno pequeño con tus propias manos, o haber seguido de cerca cómo se montaba.

Si este libro y su aula te han dado eso —una raíz—, han cumplido su propósito. Lo que crezca a partir de ahí ya es cosa tuya.

Nos vemos en el aula.
