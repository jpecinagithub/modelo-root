# Capítulo 2. Qué es un modelo de lenguaje

## Una definición sin humo

Empecemos por la definición más corta y más honesta que podemos dar:

**Un modelo de lenguaje es un programa que, dado el principio de un texto, estima qué pieza de texto viene después.**

Nada más. Y, a la vez, todo eso.

La palabra «modelo» significa aquí una representación simplificada de algo real, como una maqueta de un edificio o un mapa de una ciudad. El modelo de lenguaje es una maqueta del idioma: no es el idioma entero, pero captura sus regularidades lo bastante bien como para anticipar cómo sigue un texto.

Las siglas **LLM**, que verás por todas partes, vienen del inglés *Large Language Model*, «modelo de lenguaje grande». ROOT es un modelo de lenguaje, pero no es grande: es pequeño a propósito. Aun así, funciona con la misma idea que los grandes. Por eso estudiarlo sirve para entender a sus hermanos mayores.

## Predecir la siguiente pieza

Imagina que te enseño este principio de frase:

> «El gato duerme en el…»

¿Qué viene después? Probablemente «sofá», «tejado», «suelo» o «jardín». Muy improbablemente «ordenador» o «democracia». Tú lo sabes porque has leído y escuchado español toda tu vida. Tu cerebro anticipa sin esfuerzo.

Un modelo de lenguaje hace algo parecido, pero con números. No elige una sola palabra con seguridad: reparte probabilidades entre todas las piezas posibles de su vocabulario. Por ejemplo —y estos números son inventados solo para ilustrar— podría estimar: «sofá» 30 %, «tejado» 15 %, «suelo» 12 %, y así con miles de opciones, casi todas con probabilidad casi cero.

Luego se elige una pieza —la más probable, o una al azar entre las probables, según el ajuste— y se añade al texto. Y se repite el proceso: con el texto ya un poco más largo, predecir la siguiente pieza. Y otra. Y otra. Así, pieza a pieza, el modelo «escribe».

Es como un juego de completar frases jugado a velocidad de ordenador. La diferencia con un juguete es la calidad de la anticipación: un buen modelo anticipa tan bien que el texto resultante suena natural, coherente y a veces sorprendentemente inteligente.

En ROOT, el vocabulario tiene 32.768 piezas posibles, y el modelo mira hasta 1.024 piezas hacia atrás para decidir la siguiente. Ese «mirar hacia atrás» se llama **contexto**: es la ventana de texto que el modelo tiene presente. Como cuando lees: recuerdas lo que acabas de leer, pero no la primera página del libro palabra por palabra.

## Nadie le enseña gramática

Una de las cosas que más sorprende a quien se acerca por primera vez es esta: **nadie le enseña gramática al modelo**.

No hay una lección que diga «el sujeto concuerda con el verbo» o «después de un artículo va un sustantivo». No hay diccionario con definiciones escritas por una persona. No hay reglas.

Lo que hay es texto. Mucho texto. En el caso de ROOT, el objetivo era leer 3.000 millones de piezas de texto —recuerda: «millones» en español, *billion* en inglés— con una mezcla pensada: 55 % en inglés, 35 % en español, 10 % de matemáticas y cero código. Y se cumplió: el entrenamiento terminó el 29 de diciembre de 2026 tras 11.444 pasos y **2.999.975.936 tokens** leídos. Y una única tarea repetida sin descanso: adivinar la siguiente pieza, equivocarse, corregirse un poco.

Para acertar cada vez más, el modelo no tiene más remedio que descubrir por su cuenta las regularidades del idioma. Si quiere predecir que tras «los gatos duermen en el» viene «tejado» y no «tejados», tiene que haber captado algo sobre singular y plural. Si quiere completar bien una suma escrita, tiene que haber captado algo sobre los números. La gramática y los hechos no son la lección: son el efecto secundario de aprender a predecir.

Piensa en un niño pequeño que aprende a hablar. Nadie le explica qué es un verbo. Escucha, anticipa, se equivoca, le corrigen con el ejemplo, y un día habla. El modelo hace algo parecido, aunque a una escala de lectura que ningún niño podría igualar: miles de millones de piezas de texto, una detrás de otra, sin dormir.

## La despensa: qué guarda un modelo por dentro

¿Y dónde queda guardado todo lo aprendido? En los **parámetros**: los números ajustables del modelo. ROOT tiene 144.988.032 parámetros, unos 145 millones. Cada parámetro es un número que empezó siendo casi aleatorio y que el entrenamiento fue ajustando, poquito a poco, para predecir mejor.

La analogía de la despensa ayuda: imagina una despensa enorme con 145 millones de frascos, cada uno con una cantidad. Al principio, las cantidades son un desastre. Cada vez que el modelo se equivoca al predecir, alguien entra en la despensa y ajusta una pizca de muchos frascos a la vez, en la dirección que habría hecho la predicción un poco mejor. Después de miles de millones de ajustes, la despensa queda ordenada de una manera que «sabe» español e inglés.

Nadie puede leer esa despensa frasco a frasco y decir «aquí está la regla del plural». El conocimiento está repartido, difuso, como el sabor de un guiso está repartido en todo el caldo y no en un solo ingrediente. Por eso decimos que el modelo es una caja en parte opaca: sabemos cómo se construye y cómo se entrena, pero no podemos señalar con el dedo dónde guarda cada cosa.

Esto tiene una consecuencia importante para el libro: aprenderemos a construir la despensa, a llenarla y a medir si el guiso sabe bien. No prometemos poder explicar cada frasco.

## Modelo base frente a asistente

Hay una distinción que conviene tener clara desde el principio, porque explica muchas confusiones:

- Un **modelo base** es el modelo tal como sale del entrenamiento principal: sabe continuar textos. Si le das el principio de una frase, sigue la frase. Si le das el principio de una lista, sigue la lista. No «responde preguntas» por naturaleza: continúa lo que le des, en el estilo que le des.
- Un **asistente** es un modelo base al que después se le ha enseñado a comportarse como ayudante: a responder preguntas, a seguir instrucciones, a ser amable, a negarse a ciertas peticiones. Ese segundo entrenamiento, con ejemplos de conversaciones y con valoraciones humanas, es lo que convierte un continuador de textos en el asistente que la gente usa a diario.

ROOT nació como modelo base bilingüe: su entrenamiento terminó el 29 de diciembre de 2026. Su trabajo natural es continuar textos en español e inglés y resolver cuentas sencillas dentro del texto. En el aula hay un chat para probarlo —desplegado en Oracle el 29 de diciembre de 2026—, pero conviene no confundir la ventana con la casa: detrás del chat hay un modelo base pequeño, no un asistente pulido de gran empresa. En la primera edición de este libro, del 27 de diciembre, el chat aún esperaba y lo decía claramente: «ROOT aún no ha nacido». Dos días después, ya había nacido y tenía casa.

Entender esta diferencia ahorra decepciones. Si a un modelo base le preguntas «¿cuál es la capital de Francia?», puede que responda «París», pero también puede que continúe con más preguntas, como si fuera un examen, porque eso es lo que un texto así suele hacer después. No es que sea tonto: es que su oficio es continuar, no contestar.

## Por qué inventa hechos

Llegamos a la pregunta que todo el mundo hace: si el modelo sabe tanto, ¿por qué a veces se inventa datos con total seguridad?

La respuesta está en su oficio. El modelo no busca la verdad: busca la continuación más probable. Y una continuación puede sonar perfecta y ser falsa. Si ha leído mil veces frases como «el autor de este libro es…», sabe cómo sigue una frase así, pero no necesariamente quién es el autor de *este* libro concreto. Rellenará el hueco con un nombre plausible. Plausible no significa verdadero.

Es como ese amigo que, en una sobremesa, completa cualquier historia con seguridad aunque no la conozca: el relato suena bien, encaja, tiene ritmo… y puede ser inventado. El modelo es ese amigo llevado al extremo, porque su único entrenamiento ha sido que el texto suene como el texto que ha leído.

A este fenómeno se le suele llamar «alucinación», aunque la palabra puede despistar: el modelo no ve cosas que no están; simplemente continúa el texto sin un mecanismo interno que compruebe hechos contra el mundo. No tiene ojos, ni biblioteca de consulta en el momento de responder, ni una noción de «esto lo sé seguro y esto me lo estoy inventando» separada de la probabilidad de las palabras.

En un modelo pequeño como ROOT, esto se notará más: sabrá menos, y rellenará más huecos. Lejos de ser un defecto que esconder, es una de las lecciones centrales del proyecto. Ver a ROOT inventar con seguridad, en pequeño y en directo, enseña a desconfiar con criterio de cualquier modelo, también de los grandes.

La regla práctica que dejamos aquí, y que vale para todo el libro, es esta: **un modelo de lenguaje es una máquina de texto plausible, no una máquina de verdad**. Todo lo que diga hay que contrastarlo si importa.

## Tres analogías para quedarse con la idea

Si tuvieras que explicárselo a alguien en un café, podrías usar cualquiera de estas tres imágenes:

- **El autocompletado con memoria.** El móvil sugiere la siguiente palabra cuando escribes. Un modelo de lenguaje es eso, pero con una memoria de 1.024 piezas, un vocabulario de 32.768 y 145 millones de números aprendidos leyendo miles de millones de piezas de texto.
- **El cocinero que ha probado mil guisos.** No tiene la receta escrita, pero a fuerza de probar sabe qué ingrediente suele venir después. A veces acierta de pleno; a veces improvisa algo que suena bien y sabe raro.
- **La manguera.** El texto entra por un extremo —tu frase inicial— y sale por el otro, pieza a pieza. El modelo es la forma interna de la manguera, aprendida a base de dejar pasar un río de texto durante el entrenamiento.

Ninguna analogía es perfecta, y conviene decirlo. El modelo no «entiende» como una persona, no tiene experiencias ni intenciones. Pero tampoco es un loro que repite frases memorizadas: generaliza, combina y produce textos que nunca ha visto. Entre el loro y la persona hay un territorio nuevo, y este libro es una manera de explorarlo con las manos.

## Lo que ROOT podrá y no podrá hacer

Cerremos el capítulo separando resultados de expectativas, porque ya hay de las dos cosas.

El **resultado medido** a 29 de diciembre de 2026, con el entrenamiento terminado, es la nota del examen de validación: textos en español e inglés que el modelo nunca estudió. El error final fue de **3,1707 en español y 3,1062 en inglés**, frente a 6,2961 y 6,2752 en el paso 100. La mejor nota combinada registrada fue 3,1382, y la curva completa, con 115 puntos, se puede ver en el aula: https://jpecina.duckdns.org/root/. Cuanto más bajo es ese error, mejor anticipa el modelo la siguiente pieza en textos nuevos. Es la prueba de que la despensa de parámetros quedó ordenada aprendiendo, no memorizando.

Cómo se traduce esa nota en textos concretos ya se ha podido ver en el chat. Sus primeras continuaciones reales fueron ensalada, pero no por la nota ni por el tamaño: el despliegue inicial usó un tokenizador provisional en vez del definitivo, y el modelo recibía los números revueltos. Corregido eso el mismo día, continúa texto coherente en español e inglés, con los límites de un modelo base de 145 millones de parámetros sin ajuste por instrucciones: bucles si genera mucho y ninguna obediencia. Con esa advertencia, lo razonable es esperar que ROOT:

- Escriba español e inglés comprensibles, con frases bien formadas la mayor parte del tiempo.
- Continúe un texto manteniendo el tema durante un rato, sin salirse demasiado.
- Resuelva operaciones matemáticas sencillas cuando aparezcan dentro del texto, gracias a ese 10 % de matemáticas de su dieta.
- Se repita a veces, pierda el hilo en textos largos y se invente datos con seguridad.

Y lo que no hay que esperar:

- Que razone como un asistente de frontera ni que resuelva problemas complejos paso a paso.
- Que sepa cosas muy recientes o muy especializadas: solo sabrá lo que haya en su lectura.
- Que recuerde conversaciones anteriores: su ventana es de 1.024 piezas y, fuera de ahí, no hay memoria.

| Pregunta | Respuesta corta |
|---|---|
| ¿Qué hace un modelo de lenguaje? | Predice la siguiente pieza de texto |
| ¿Quién le enseña gramática? | Nadie: la descubre prediciendo |
| ¿Dónde guarda lo aprendido? | En sus parámetros: 145 millones de números |
| ¿Es un asistente? | ROOT es un modelo base; el asistente es un paso posterior |
| ¿Por qué inventa? | Busca texto plausible, no verdad comprobada |
| ¿Ya está entrenado? | Sí: terminó el 29-12-2026; validación ES 3,1707 / EN 3,1062 |

Ya sabemos qué es un modelo de lenguaje en idea. Ahora toca bajar a la primera pieza concreta, la que se repite en cada frase de este capítulo: esa «pieza de texto» que el modelo predice. Tiene nombre propio: se llama *token*. Y tiene más miga de la que parece.
