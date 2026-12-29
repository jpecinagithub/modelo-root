# Capítulo 4. Los mandos del modelo: parámetros y la primera neurona

## Una mesa de mezclas gigantesca

Imagina una mesa de mezclas de un estudio de música. Tiene filas y filas de mandos redondos. Cada mando se puede girar un poco hacia la izquierda o hacia la derecha. Si giras uno, cambia el volumen de una guitarra. Si giras otro, cambia el brillo de una voz. Ningún mando, por sí solo, es la canción. Pero la posición de todos los mandos, en conjunto, decide cómo suena la mezcla.

Un modelo de lenguaje se parece mucho a eso, solo que a una escala difícil de imaginar. En lugar de decenas de mandos, tiene millones. En lugar de girarlos con los dedos, los gira un programa durante el entrenamiento. Y en lugar de decidir cómo suena una canción, deciden qué palabra es más probable que venga después de otra.

A cada uno de esos mandos lo llamamos **parámetro**.

Un parámetro es, simplemente, un número ajustable. Nada más misterioso que eso. Puede ser 0,37, puede ser −1,24, puede ser 2,05. Durante el entrenamiento, ese número se va moviendo poco a poco: sube un poquito, baja un poquito, hasta encontrar una posición que ayuda al modelo a acertar más veces.

Cuando alguien dice «este modelo tiene 145 millones de parámetros», en realidad está diciendo: «esta mesa de mezclas tiene 145 millones de mandos». El Modelo ROOT, el protagonista de este libro, tiene exactamente 144.988.032 parámetros. Casi 145 millones de numeritos ajustables.

Un dato que ayuda a imaginar dónde están esos mandos: solo la tabla de fichas de su vocabulario —32.768 tokens, cada uno con una ficha de 896 números, como veremos en el capítulo siguiente— suma 32.768 × 896 = **29.360.128 parámetros**, aproximadamente **una quinta parte** de todos los mandos del modelo. Es decir: una de cada cinco ruedecillas de la mesa sirve para representar las piezas del idioma; las demás hacen el trabajo de mirar y pensar.

Pero antes de llegar a los 145 millones, conviene empezar por el principio. Por una sola neurona artificial. Por un solo puñado de mandos.

## El perceptrón: una decisión muy sencilla

La neurona artificial más antigua y más simple se llama **perceptrón**. Nació a finales de los años cincuenta del siglo pasado, inspirada —de forma muy libre— en las neuronas de nuestro cerebro. No es un cerebro en miniatura ni pretende serlo. Es una pequeña máquina de tomar decisiones con números.

Vamos a construir una con un ejemplo de cocina.

Imagina que quieres decidir si una sopa necesita más sal. Te fijas en tres cosas:

- Cuánta sal echaste al principio.
- Cuánta agua tiene la olla.
- Si lleva ingredientes ya salados, como jamón o queso curado.

Cada una de esas cosas es una **entrada**: un dato que entra en la decisión. En un perceptrón, las entradas son números. Por ejemplo, podríamos poner un 1 si lleva jamón y un 0 si no lo lleva. O medir la sal en gramos y el agua en litros.

Ahora viene la parte importante. No todas las entradas importan igual. Si la sopa lleva jamón, eso pesa mucho en la decisión. El agua también importa, pero quizá de otra manera. A esa importancia que damos a cada entrada la llamamos **peso**.

Cada entrada tiene su propio peso, y ese peso es un parámetro: un mando ajustable. Si el peso es grande y positivo, esa entrada empuja fuerte en una dirección. Si el peso es pequeño, apenas influye. Si el peso es negativo, empuja en la dirección contraria.

El perceptrón hace tres cosas, siempre en el mismo orden:

1. **Multiplica** cada entrada por su peso.
2. **Suma** todos esos resultados, y añade un número extra llamado **sesgo**, que funciona como un empujón inicial: hay sopas que, de entrada, tienden a pedir sal, y otras que no.
3. **Decide**: si la suma supera un umbral, dice «sí»; si no lo supera, dice «no».

Eso es, en esencia, todo el truco de las redes neuronales. Lo demás es repetir esta idea millones de veces, con muchas neuronas conectadas entre sí.

## Aprender es girar mandos

¿Cómo sabe el perceptrón hacia dónde girar cada mando? Necesita que alguien le diga cuándo se equivoca.

Imagina que le enseñamos muchas sopas de ejemplo, y en cada una le decimos la respuesta correcta: «esta necesitaba sal», «esta no». El perceptrón hace su apuesta. Si acierta, no tocamos nada. Si se equivoca, giramos un poco los mandos en la dirección que habría hecho la respuesta correcta más probable.

Guarda esta idea, porque es la misma que usará ROOT, solo que a lo grande: **aprender es ajustar números a partir de ejemplos y errores**.

## El límite del perceptrón: el problema XOR

El perceptrón es simpático, pero tiene un límite famoso. Tan famoso que en los años sesenta contribuyó a que mucha gente dejara de creer en las redes neuronales durante un tiempo. Ese límite tiene nombre propio: el problema **XOR**.

XOR es una operación lógica muy sencilla. Significa «una cosa o la otra, pero no las dos». Piensa en dos interruptores de la luz de un pasillo, uno en cada extremo. La luz se enciende si los interruptores están en posiciones distintas. Si los dos están igual —ambos arriba o ambos abajo—, la luz se apaga.

Resumido en una tablita, con 0 para «abajo» y 1 para «arriba»:

| Interruptor A | Interruptor B | ¿Luz encendida? |
|---|---|---|
| 0 | 0 | No |
| 0 | 1 | Sí |
| 1 | 0 | Sí |
| 1 | 1 | No |

Parece fácil. Pero un solo perceptrón no puede aprenderlo. Por mucho que giremos sus dos pesos y su sesgo, no hay ninguna posición de los mandos que acierte las cuatro filas a la vez.

¿Por qué? Porque un perceptrón solo sabe trazar **una línea recta** que separe los «sí» de los «no». Imagina los cuatro casos como cuatro puntos en un papel: dos esquinas con «no» y las otras dos con «sí», cruzados en diagonal. No existe una única línea recta que deje los dos «sí» a un lado y los dos «no» al otro. Lo intentes como lo intentes, siempre queda un punto en el lado equivocado.

## Capas: la solución que cambió todo

La solución, vista hoy, parece obvia: poner varias neuronas a trabajar en equipo, organizadas en **capas**.

Una capa es un grupo de neuronas que reciben las mismas entradas y producen, cada una, su propia respuesta intermedia. Esas respuestas intermedias se convierten en las entradas de la siguiente capa. Y así, capa tras capa, hasta llegar a la respuesta final.

Volvamos a los interruptores. Una primera capa con dos neuronas puede aprender dos ideas parciales, por ejemplo:

- Una neurona que se activa cuando «al menos uno de los dos interruptores está arriba».
- Otra neurona que se activa cuando «los dos interruptores están arriba».

Ninguna de las dos resuelve el problema sola. Pero una segunda capa puede combinarlas: «enciende la luz si la primera dice sí **y** la segunda dice no». Eso es exactamente XOR. Problema resuelto.

En un modelo de lenguaje ocurre lo mismo, pero con palabras. Las primeras capas pueden fijarse en cosas sencillas, como qué letras o trozos de palabra aparecen juntos. Las capas intermedias pueden captar relaciones entre palabras separadas. Las últimas pueden ocuparse de cosas tan abstractas como el tema del que se está hablando o el tono de la frase. Nadie programa esas ideas a mano: emergen de ajustar millones de mandos con millones de ejemplos.

ROOT tiene 12 capas. En el capítulo siguiente veremos cómo es cada una por dentro.

## Pruébalo tú: las simulaciones del aula

Todo esto se entiende mucho mejor tocándolo. Por eso ROOT no es solo un modelo: viene acompañado de un **aula viva** en internet, en https://jpecina.duckdns.org/root/, donde cada idea importante tiene su pequeña simulación interactiva.

Allí encontrarás, entre otras, dos simulaciones que encajan con este capítulo:

- **El perceptrón y el XOR.** Puedes mover los pesos con controles deslizantes, ver la línea de separación sobre los puntos y comprobar con tus propios ojos que con una sola neurona es imposible separar los «sí» de los «no». Después puedes añadir la capa oculta y ver cómo, de repente, el problema se vuelve fácil.
- **El descenso de gradiente**, del que hablaremos enseguida: una colina, un punto que baja y la sensación de buscar el valle sin ver el paisaje completo.

## De una neurona a 145 millones de parámetros

Hagamos ahora el viaje completo, del perceptrón solitario a ROOT, para que las cifras dejen de dar vértigo.

Un perceptrón con tres entradas tiene cuatro parámetros: tres pesos y un sesgo. Cuatro mandos. Se pueden ajustar a mano, probando.

Una red pequeña, con unas decenas de neuronas en dos o tres capas, puede tener unos miles de parámetros. Ya no se ajusta a mano: hace falta un programa que gire los mandos siguiendo una regla automática.

ROOT tiene 144.988.032 parámetros. Dicho de otro modo: si cada parámetro fuera un mando físico y tardaras un segundo en girar cada uno, necesitarías más de cuatro años y medio sin dormir para dar una sola vuelta completa a la mesa. Y el entrenamiento dio miles de vueltas: terminó el 29 de diciembre de 2026, tras **11.444 pasos** en los que todos los mandos se ajustaron un poquito cada vez, leyendo en total 2.999.975.936 tokens.

Esa regla tiene nombre: **descenso de gradiente**. Y merece su propia explicación, porque es el motor de todo el aprendizaje.

## Bajar una colina con niebla

Imagina que estás en la ladera de una colina, envuelto en niebla espesa. No ves el valle. No tienes mapa. Solo notas, bajo tus pies, hacia dónde baja el terreno. Tu objetivo es llegar al punto más bajo posible.

¿Qué harías? Darías un paso en la dirección en la que el suelo desciende más. Luego, desde la nueva posición, volverías a tantear con los pies y darías otro paso cuesta abajo. Paso a paso, sin ver nunca el paisaje completo, acabarías en el fondo de algún valle.

El entrenamiento de un modelo funciona así.

La «altura» en esta analogía es el **error**: cuánto se equivoca el modelo al predecir la siguiente palabra. Si el modelo acierta mucho, estamos abajo, en el valle. Si se equivoca mucho, estamos arriba, en la ladera.

La «posición» en la colina es la posición de todos los mandos a la vez. Cada parámetro es una dirección posible de movimiento. En ROOT hay casi 145 millones de direcciones, así que la colina no es una colina normal: es un paisaje con 145 millones de dimensiones. No se puede dibujar, pero las matemáticas funcionan igual.

El **gradiente** es el tanteo con los pies: un cálculo que nos dice, para cada mando, si girarlo un poco hacia un lado aumentaría o reduciría el error, y con qué intensidad. Y el **descenso** es dar el paso: girar cada mando un poquito en la dirección que reduce el error.

En ROOT, esa bajada se puede ver con números reales. El error de validación —el examen con textos nunca estudiados— era de 6,2961 en español y 6,2752 en inglés en el paso 100, y acabó en **3,1707 y 3,1062** al final del entrenamiento. La curva completa de la bajada, con 115 puntos, está dibujada en el aula: https://jpecina.duckdns.org/root/. No fue una caída en picado, sino lo que promete la analogía: miles de pasitos cuesta abajo, cada uno pequeño, hasta llegar mucho más abajo de donde se empezó.

El tamaño del paso importa mucho. Si los pasos son enormes, podemos saltar por encima del valle y acabar en la ladera contraria, peor que antes. Si son diminutos, tardaremos una eternidad en bajar. Encontrar un buen tamaño de paso es parte del arte de entrenar modelos, y en el aula viva puedes verlo con tus propios ojos en la simulación correspondiente: pasos demasiado grandes que rebotan, pasos demasiado pequeños que avanzan a cámara lenta, y pasos bien elegidos que descienden con elegancia.

## Lo que debes llevarte de este capítulo

- Un **parámetro** es un número ajustable, como un mando de una mesa de mezclas. ROOT tiene 144.988.032; 29.360.128 de ellos —una quinta parte— son las fichas de su vocabulario de 32.768 tokens.
- El **perceptrón** es la neurona artificial más simple: multiplica entradas por pesos, suma, y decide sí o no.
- Una sola neurona solo puede trazar una línea recta; por eso no puede resolver el problema **XOR**.
- Las **capas** de neuronas combinan ideas simples en ideas complejas. ROOT tiene 12 capas.
- Aprender es ajustar los mandos a partir de ejemplos y errores, bajando paso a paso la colina del error: el **descenso de gradiente**. En ROOT fueron 11.444 pasos, y el error de validación bajó de unos 6,29 a 3,1707 en español y 3,1062 en inglés.
- En el aula viva puedes tocar todo esto: https://jpecina.duckdns.org/root/

En el próximo capítulo abriremos la caja y miraremos la arquitectura completa de ROOT, pieza a pieza: cómo entran las palabras, cómo se miran unas a otras y cómo sale, al final, la predicción de la siguiente palabra.
