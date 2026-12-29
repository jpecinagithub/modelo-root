# Capítulo 5. La arquitectura de ROOT, pieza a pieza

## Primero, una palabra tranquilizadora: arquitectura

En este mundo se habla mucho de «arquitectura», y la palabra puede imponer. Pero una arquitectura no es más que el plano del edificio: qué piezas hay, en qué orden van y cómo se conectan. Igual que el plano de una casa dice dónde está la cocina y por dónde se entra, el plano de un modelo dice por dónde entran las palabras, qué les pasa dentro y por dónde sale la respuesta.

ROOT sigue el plano más usado hoy para los modelos de lenguaje: el **Transformer**, en su variante llamada **decoder**. No te preocupes por los nombres en inglés. Quédate con la idea: es una cadena de piezas que se repite, y cada pieza hace un trabajo sencillo y comprensible.

Recorramos el plano en orden, como quien sigue una receta paso a paso.

## Paso 1: convertir tokens en números con significado (embeddings)

El modelo no entiende letras. Solo sabe trabajar con números. Así que el primer paso es traducir cada token a una lista de números.

Imagina un diccionario especial. ROOT conoce 32.768 tokens distintos: ese es su **vocabulario**. A cada token del vocabulario le corresponde una ficha con 896 números. Esa ficha se llama **embedding**.

¿Por qué 896 números y no uno solo? Porque un solo número no puede guardar matices. Piensa en cómo describirías a una persona: no basta con un número; necesitas altura, edad, carácter, aficiones… Con 896 números, la ficha de un token puede guardar muchos matices a la vez: si es un verbo o un nombre, si suena formal o coloquial, si suele aparecer junto a temas de cocina o de fútbol. Nadie escribe esos matices a mano: los números de la ficha son parámetros, mandos que el entrenamiento va ajustando hasta que los tokens que se parecen acaban con fichas parecidas.

El número 896 es la **dimensión** del modelo: el ancho de sus fichas. Todo lo que viaja por dentro de ROOT viaja en forma de listas de 896 números. Es como el ancho de una cinta transportadora: todo lo que se mueve por la fábrica tiene que caber en ella.

## Paso 2: mirar atrás en la frase (la atención)

Una palabra suelta dice poco. «Banco» puede ser un asiento, una entidad donde guardas el dinero o un grupo de peces. Para saber cuál de los tres es, hay que mirar las palabras que la rodean: «me senté en el banco», «pedí un préstamo en el banco».

El mecanismo que permite a cada token mirar a los tokens anteriores se llama **atención**. Es la pieza estrella del Transformer, y su idea es muy humana: cuando lees una frase, no das la misma importancia a todas las palabras anteriores. Te fijas en unas pocas, las que de verdad aclaran el significado.

Funciona así, en lenguaje llano. Cada token hace tres papeles a la vez:

- Hace una **pregunta**: «¿qué información me falta?». Por ejemplo, el token «banco» podría preguntar: «¿hay algo antes que diga si soy un asiento o dinero?».
- Ofrece una **etiqueta**: «esto es lo que yo puedo aportar a quien pregunte». El token «senté» etiqueta, en cierto modo, «yo hablo de sentarse».
- Guarda un **contenido**: la información que entrega si alguien se fija en él.

El modelo compara la pregunta de cada token con las etiquetas de los tokens anteriores. Donde hay buena coincidencia, presta mucha atención; donde no la hay, presta poca. Después mezcla los contenidos en proporción a esa atención. El resultado es una ficha nueva para cada token, ya enriquecida con el contexto: el «banco» de «me senté en el banco» sale de este paso sabiendo que es un asiento. Y ojo: cada token solo mira hacia atrás, nunca a lo que viene después; si pudiera ver el futuro, haría trampas al aprender a predecir. Eso es lo que significa decoder.

## Muchas miradas a la vez: las cabezas

Una sola mirada se queda corta. En una frase pasan muchas cosas a la vez: quién hace la acción, a quién se la hace, si algo ocurrió ayer o ocurrirá mañana, si el tono es serio o de broma. Por eso la atención se reparte entre varias **cabezas**, como si varios lectores leyeran la misma frase fijándose cada uno en una cosa distinta, y luego pusieran en común lo que han visto.

ROOT tiene **14 cabezas** de pregunta. En el argot se las llama cabezas Q, de *query*, «pregunta» en inglés.

Aquí viene un refinamiento con nombre feo pero idea sencilla: **GQA**. En ROOT hay 14 cabezas que preguntan, pero solo **7** que guardan etiquetas y contenidos (las cabezas KV). Es decir, cada pareja de cabezas que preguntan comparte una misma «biblioteca» de etiquetas y contenidos.

¿Por qué hacer eso? Por ahorrar. Guardar las etiquetas y contenidos de todo lo leído ocupa memoria, y compartirlos entre dos cabezas reduce ese gasto a la mitad, perdiendo muy poca calidad. Es como si dos cocineros compartieran la misma despensa en lugar de tener cada uno la suya: casi todo sigue funcionando igual y se ahorra mucho espacio. Ese ahorro importa en el servidor modesto donde ROOT quedó desplegado el 29 de diciembre de 2026, con el entrenamiento ya terminado.

## Paso 3: pensar lo mirado (el MLP)

Después de mirar atrás, toca pensar. En cada capa, tras la atención viene una pieza llamada **MLP**, siglas en inglés de «perceptrón multicapa». Si has leído el capítulo anterior, el nombre te sonará: es, en esencia, un grupo grande de neuronas de la familia del perceptrón, organizadas en capas, que procesan la ficha de cada token por separado.

Si la atención es «mirar», el MLP es «pensar sobre lo mirado». Aquí es donde el modelo combina lo que ha reunido y extrae conclusiones: «si hay un banco-asiento y alguien se sentó, lo siguiente probablemente hable de descansar, de un parque o de una plaza».

En ROOT, el MLP ensancha la ficha de 896 números a **2.688** números —el triple— para tener espacio de sobra para pensar, y luego la vuelve a estrechar a 896 para que siga cabiendo en la cinta transportadora. La variante concreta que usa se llama **SwiGLU**: quédate solo con la idea de que es una forma moderna y eficiente de hacer ese ensanchado, con una pequeña puerta que decide qué información deja pasar. No necesitas más para seguir el libro.

## Doce pisos iguales: las capas

Atención más MLP forman una **capa**. Y ROOT apila **12 capas** idénticas en estructura, una encima de otra, como los pisos de un edificio. La ficha de cada token entra por la planta baja y va subiendo: en cada piso mira atrás (atención) y piensa (MLP), y su ficha sale un poco más refinada que como entró.

¿Por qué repetir? Porque cada piso puede ocuparse de un nivel distinto de detalle. Los pisos bajos tienden a trabajar con cosas cercanas y concretas: trozos de palabra, concordancias, puntuación. Los pisos altos trabajan con cosas más abstractas: el tema, la intención, el estilo. Nadie les asigna esas tareas; emergen del entrenamiento, igual que en el ejemplo del XOR cada neurona aprendía su parte sin que nadie se la dictara.

## La memoria de trabajo: el contexto de 1.024 tokens

Cuando el modelo lee, ¿cuánto texto puede tener presente a la vez? Esa es su **ventana de contexto**, su memoria de trabajo. En ROOT es de **1.024 tokens**.

Para hacerte una idea: 1.024 tokens vienen a ser, aproximadamente, unas 700 u 800 palabras en español —es una estimación, porque depende del texto—, es decir, algo más de una página de un libro. Todo lo que quede fuera de esa ventana, el modelo simplemente no lo ve. Si la conversación es más larga, lo más antiguo se va quedando fuera, como cuando en una mesa pequeña vas retirando los platos ya usados para hacer sitio a los nuevos.

## Dos piezas pequeñas con nombres raros: RMSNorm y RoPE

En el plano aparecen dos nombres que conviene conocer solo como idea, sin entrar en fórmulas.

**RMSNorm** es un estabilizador. Cuando los números viajan por 12 pisos de multiplicaciones y sumas, corren el riesgo de hacerse enormes o diminutos, y entonces el entrenamiento se vuelve inestable, como una receta en la que las cantidades se descontrolan. RMSNorm reajusta la escala de cada ficha en cada piso, para que los números se mantengan en un rango sano. Nada más.

**RoPE** es el sistema que le dice al modelo en qué posición va cada token. Recuerda que la atención mira atrás, pero necesita saber si una palabra estaba justo antes o veinte palabras antes: no es lo mismo «no es bueno» que «no… [veinte palabras]… es bueno». RoPE introduce esa información de posición girando ligeramente los números de cada ficha según su lugar en la frase, como quien marca cada página con un número. Con eso, el modelo distingue cercanías y lejanías sin necesidad de fichas extra.

## La salida: embeddings atados

Al llegar al último piso, cada ficha debe convertirse en una apuesta: de los 32.768 tokens del vocabulario, ¿cuál viene después? Para decidirlo, el modelo compara la ficha final con las fichas de todos los tokens y produce una puntuación para cada uno. El token con más puntuación —o uno elegido entre los mejor puntuados, si queremos algo de variedad— es la predicción. Luego ese token se añade al texto y todo el proceso se repite para predecir el siguiente. Así, token a token, el modelo escribe.

Aquí ROOT usa un truco elegante: los **embeddings atados**. La tabla de fichas que se usa al principio, para convertir tokens en números, es la misma que se usa al final, para convertir números en predicción. Una sola tabla haciendo dos trabajos.

Merece la pena hacer la cuenta, porque sorprende: la tabla tiene 32.768 fichas de 896 números, es decir, 32.768 × 896 = **29.360.128 parámetros**, aproximadamente **una quinta parte** de los 144.988.032 del modelo. Atar los embeddings evita tener que pagar esa tabla dos veces: sin el truco, solo el vocabulario se comería unas dos quintas partes de la mesa de mezclas. En un modelo pequeño, donde cada mando cuenta, ese ahorro es de los que deciden si el plano cabe o no cabe.

## La ficha técnica completa

| Pieza | Valor en ROOT | En lenguaje llano |
|---|---|---|
| Parámetros totales | 144.988.032 | Casi 145 millones de mandos |
| Capas | 12 | Doce pisos de mirar y pensar |
| Dimensión | 896 | Ancho de la ficha de cada token |
| Cabezas de atención | 14 que preguntan / 7 que guardan (GQA) | Catorce miradas compartiendo siete despensas |
| MLP | 2.688 | El espacio para pensar, el triple de ancho |
| Contexto | 1.024 tokens | Memoria de trabajo: algo más de una página |
| Vocabulario | 32.768 tokens | Los trozos de palabra que conoce |
| Tabla de embeddings | 29.360.128 parámetros | Una quinta parte del modelo; atada, hace dos trabajos |

Ese plano ya no es solo un plano: es el modelo que terminó de entrenar el 29 de diciembre de 2026, con 11.444 pasos, 2.999.975.936 tokens leídos y un error final de validación de 3,1707 en español y 3,1062 en inglés.

## Compatible con Llama, y por qué importa

ROOT sigue las mismas convenciones que la familia de modelos **Llama**, muy conocida en el mundo abierto. Es una decisión práctica: al hablar el mismo «idioma» de planos, puede usar herramientas ya existentes como **llama.cpp**, que ejecuta modelos en ordenadores normales con el formato **GGUF**, sin inventar un reproductor nuevo. Esa es justamente la vía del despliegue en Oracle completado el 29 de diciembre de 2026; su velocidad real en el procesador corriente se midió a través del chat público: 105,7 tokens por segundo en español y 109,2 en inglés.

## La alternativa pequeña: 111 millones

En el diseño se contempló también una versión reducida, de unos **111 millones de parámetros**. Era el plan B: si el entrenamiento de la versión de 145 millones resultara demasiado lento con los recursos gratuitos disponibles, se bajaría a la de 111, que entrenaría más rápido a cambio de algo menos de capacidad. Al final no hizo falta: la versión completa de 144.988.032 parámetros terminó de entrenar el 29 de diciembre de 2026. Tener un plan B escrito antes de empezar es una de las lecciones silenciosas de este proyecto: en ingeniería, casi nunca sobra, aunque luego no se use.

## Explóralo tú: el explorador de arquitectura

En el aula viva, https://jpecina.duckdns.org/root/, encontrarás un **explorador de arquitectura**: un dibujo interactivo del plano que acabamos de recorrer. Puedes pulsar en cada pieza —embeddings, atención, MLP, cada una de las 12 capas— y ver qué hace, cuántos parámetros tiene y cómo se conecta con las demás. También puedes cambiar algunos números del plano y ver cómo cambia el total de parámetros, para sentir en los dedos por qué 12 capas y dimensión 896 dan casi 145 millones de mandos.