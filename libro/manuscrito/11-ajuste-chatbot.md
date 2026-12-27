# Capítulo 11. Del modelo base al chatbot: enseñarle a obedecer

## Un modelo que continúa no es un asistente

Imagina que terminas el entrenamiento del capítulo 9. Tienes en las manos el Modelo ROOT ya entrenado con sus 3.000 millones de tokens. Lo abres, escribes «¿Cuál es la capital de España?» y esperas la respuesta.

¿Qué hace el modelo? Recuerda lo único que ha aprendido a hacer: **continuar texto**. Así que podría responder «Madrid». O podría continuar con otra pregunta: «¿Cuál es la capital de Francia? ¿Cuál es la capital de Italia?». O podría seguir como si fuera un examen, una lista de preguntas o el guion de un concurso de televisión.

No es que sea tonto. Es que nadie le ha enseñado que tu texto es una pregunta que espera una respuesta. Para el modelo base, tu pregunta es simplemente el comienzo de un texto, y su trabajo es seguirlo de la manera más parecida a los textos que vio durante el entrenamiento.

Este es uno de los malentendidos más comunes sobre los modelos de lenguaje, y conviene dejarlo claro:

- El **modelo base** continúa texto. Es un lector voraz que ha aprendido cómo suenan el español, el inglés y algo de matemáticas.
- El **asistente** obedece instrucciones. Responde preguntas, sigue órdenes y conversa por turnos.

Entre uno y otro hay un paso más de entrenamiento. Ese paso se llama **ajuste por instrucciones**, y es el tema de este capítulo.

## La analogía del actor y el camarero

Piensa en una persona que ha leído millones de libros, periódicos, cuentos y ejercicios de matemáticas. Sabe muchísimo sobre cómo se escribe. Si le das el comienzo de una historia, la continúa de maravilla. Si le das el comienzo de una lista, sigue la lista.

Pero si le pides «por favor, dime la capital de España y nada más», puede que se ponga a recitar un capítulo de geografía. Sabe el dato; lo que no sabe es el papel que le estás pidiendo que interprete.

El ajuste por instrucciones es enseñarle ese papel. Es como pasar de actor que improvisa cualquier texto a camarero que entiende que, cuando un cliente pide algo, hay que traerle eso y no otra cosa.

Fíjate en que el ajuste no le enseña principalmente datos nuevos. Le enseña **comportamiento**: cuándo responder, en qué formato, con qué tono y cuándo parar. El conocimiento viene del entrenamiento grande; los modales vienen del ajuste.

## Cómo se hace el ajuste por instrucciones

El ajuste se hace con ejemplos. Miles de ejemplos, en español y en inglés, con esta forma:

- Una **instrucción** o pregunta de una persona.
- La **respuesta** que un buen asistente debería dar.

Por ejemplo:

| Instrucción | Respuesta deseada |
|---|---|
| ¿Cuál es la capital de España? | La capital de España es Madrid. |
| Resume en una frase: el gato duerme todo el día en el sofá. | El gato pasa el día durmiendo en el sofá. |
| What is two plus three? | Two plus three is five. |

El modelo lee estos ejemplos y se entrena un poco más, ahora con un objetivo distinto: ya no es «continúa este texto como sea», sino «cuando veas una instrucción así, responde de esta manera».

Es un entrenamiento mucho más corto que el principal. El principal usó 3.000 millones de tokens; el ajuste usa miles de ejemplos, una cantidad diminuta en comparación. Pero su efecto sobre el comportamiento es enorme, porque cambia el papel que el modelo interpreta.

También hay que enseñarle el formato de la conversación: dónde termina la pregunta de la persona, dónde empieza su respuesta y, muy importante, **cuándo parar**. Un modelo base no sabe parar; siempre puede seguir continuando. Un asistente debe responder y callarse, esperando el siguiente turno. Esa señal de «he terminado» también se aprende en el ajuste.

## Por qué en español y en inglés

ROOT es un modelo bilingüe desde su nacimiento: su mezcla de entrenamiento es 55 % / 35 % / 10 % entre español, inglés y matemáticas. Sería absurdo ajustar solo en un idioma y dejar el otro como modelo base desobediente.

Por eso los ejemplos de ajuste serán en los dos idiomas. La idea es que el comportamiento de asistente exista en ambos: que responda en español cuando le hablas en español y en inglés cuando le hablas en inglés, sin mezclarlos sin motivo.

Esto también permite comprobar algo interesante: si el ajuste en un idioma mejora al otro o lo empeora. Con un modelo de 145 millones de parámetros, la capacidad es limitada, y cada cosa que aprende ocupa sitio. Observar ese equilibrio forma parte del aprendizaje del proyecto, y se medirá con la batería de evaluación de la que hablaremos al final del capítulo.

## El chatbot de prueba del aula

El aula de ROOT, en https://jpecina.duckdns.org/root/, incluye un **chatbot de prueba**. No es un producto comercial ni pretende competir con los grandes asistentes. Es un banco de pruebas: el sitio donde se ve, se toca y se mide cómo responde el modelo.

Sus características están pensadas para enseñar, no para impresionar:

- **Respuesta en streaming, token a token.** Las palabras van apareciendo una a una, tal como el modelo las genera. No hay truco: ves el ritmo real de generación, con sus pausas. Es la diferencia entre ver una foto y ver la película.
- **Métricas reales de velocidad.** El chatbot muestra los tokens por segundo medidos en esa respuesta concreta, en el servidor Oracle de 4 CPU donde vive el modelo. Recuerda que la velocidad esperada, entre 25 y 80 tokens por segundo, es una estimación previa; la métrica del chatbot será el dato de verdad.
- **Historial en el navegador.** La conversación se guarda en tu propio navegador, no en una cuenta ni en una base de datos del servidor. Si cierras y vuelves, tu historial sigue ahí; si cambias de navegador, empiezas de cero. Es una decisión de privacidad y de sencillez: sin cuentas, sin registros, sin datos personales que custodiar.
- **Cabecera honesta.** En la parte superior, el chatbot dice exactamente qué modelo te está respondiendo: de qué checkpoint viene, en qué paso del entrenamiento estaba y con qué pérdida. Nada de nombres misteriosos. Si te responde un checkpoint intermedio y torpe, la cabecera lo dice, y su torpeza se entiende como lo que es: un modelo a medio hacer.

Y hay un detalle que resume la filosofía del proyecto. Hoy, a 27 de diciembre de 2026, el chatbot muestra un mensaje que dice, en esencia: **«ROOT aún no ha nacido»**.

Porque es verdad. El entrenamiento no ha empezado; la medición de humo esperaba en la cola de Kaggle. Un chatbot que fingiera responder con un modelo inexistente, o que disfrazara otro modelo como si fuera ROOT, sería una mentira. En su lugar, la página dice la verdad y espera.

Cuando el primer checkpoint real exista, el mensaje cambiará y el chatbot empezará a responder con el modelo de verdad, aunque al principio responda mal. Responder mal de verdad enseña más que responder bien de mentira.

## Los límites: lo que ROOT no será

Este es quizá el apartado más importante del capítulo, porque un libro educativo debe decir no solo lo que una cosa hace, sino también lo que no hace.

ROOT tendrá **144.988.032 parámetros**. Para comparar con algo cotidiano: los grandes asistentes comerciales son cientos o miles de veces más grandes, entrenados con cantidades de texto y de computación que un proyecto personal no puede ni soñar. ROOT es, a propósito, un modelo pequeño. Y un modelo pequeño tiene límites claros:

- **Inventa hechos.** El modelo genera texto que suena plausible, no texto verificado. Puede dar una fecha falsa, un nombre equivocado o una capital incorrecta con total seguridad y perfecta ortografía. Esto se llama a veces «alucinación», aunque el nombre engaña: no ve cosas que no están; simplemente continúa el texto de la manera más probable, y a veces lo probable no es lo verdadero.
- **Su razonamiento largo es débil.** Para un problema de matemáticas de varios pasos o una deducción larga, un modelo de este tamaño se pierde con facilidad. Puede acertar operaciones sencillas, gracias a ese 10 % de matemáticas de su mezcla, pero no es una calculadora ni un demostrador.
- **No es un asistente fiable.** No debe usarse para decisiones médicas, legales, financieras ni de ningún tipo importante. No porque sea un mal proyecto, sino porque no es para eso. Es un instrumento de aprendizaje: sirve para entender cómo funciona un modelo por dentro, no para delegarle tu vida.

Decir esto no rebaja el proyecto. Al contrario: lo hace honesto. Un microscopio de juguete no es un fracaso por no servir en un hospital; es una herramienta para aprender a mirar. ROOT es eso: el primer LLM de Jon, construido para ser entendido de principio a fin.

## Evaluar antes y después: la batería fija

¿Cómo sabremos si el ajuste por instrucciones ha funcionado? No basta con probar dos preguntas, ver que responde bien y declarar la victoria. Eso sería engañarse con anécdotas.

El método del proyecto es una **batería fija de evaluación**: un conjunto cerrado de preguntas e instrucciones, en español y en inglés, que se prepara antes y no se cambia después.

El procedimiento es este:

1. Se pasa la batería al **modelo base**, antes del ajuste, y se guardan sus respuestas.
2. Se hace el ajuste por instrucciones.
3. Se pasa **exactamente la misma batería** al modelo ajustado.
4. Se comparan las respuestas, pregunta a pregunta.

La batería debe cubrir varias cosas: preguntas de conocimiento sencillo, instrucciones de formato —«responde en una frase», «haz una lista»—, matemáticas elementales, y también preguntas en los dos idiomas para comprobar que el bilingüismo se mantiene.

Como la batería es fija, la comparación es justa. Si el modelo ajustado responde mejor, la mejora es real y visible. Si empeora en algo —por ejemplo, si gana modales pero pierde matemáticas—, también se verá, y habrá que contarlo.

Esta batería es, en pequeño, lo mismo que hacen los grandes laboratorios con sus evaluaciones, pero a nuestra escala y con nuestras preguntas. La lección es general: **sin una medida fija, no hay mejora demostrable; solo hay impresiones**.

## Del nacimiento a la conversación

Si lo miras en conjunto, el viaje de ROOT tiene tres grandes momentos:

1. **El entrenamiento base**, con 3.000 millones de tokens en la cocina prestada de Kaggle, donde aprende el idioma.
2. **El ajuste por instrucciones**, con miles de ejemplos en español e inglés, donde aprende los modales de asistente.
3. **El despliegue**, en el servidor humilde de Oracle, donde cualquiera puede hablar con él desde el aula y ver sus métricas reales.

Cada momento tiene su herramienta de comprobación: la pérdida y la validación en el primero, la batería fija en el segundo, y la cabecera honesta con checkpoint, paso y pérdida en el tercero.

Y todo ello, conviene repetirlo una última vez, está hoy en el punto de partida. A 27 de diciembre de 2026, ROOT aún no ha nacido. Este capítulo describe el plan completo y los límites conocidos, no unos resultados que todavía no existen.

Cuando el modelo exista, este capítulo podrá contar con respuestas reales, aciertos reales y errores reales. Hasta entonces, lo honesto es decir lo que hay: un diseño, una cocina prestada, una cola y una regla de decisión.

## Lo que debes recordar de este capítulo

- El modelo base continúa texto; el asistente obedece instrucciones. Son dos papeles distintos.
- El ajuste por instrucciones enseña comportamiento con miles de ejemplos en español e inglés.
- También enseña el formato de conversación y, muy importante, cuándo parar.
- El chatbot del aula responde token a token, muestra métricas reales y guarda el historial en tu navegador.
- Su cabecera dice el checkpoint, el paso y la pérdida. Hoy dice que ROOT aún no ha nacido, porque es verdad.
- ROOT inventará hechos, razonará mal en problemas largos y no será un asistente fiable. Es un instrumento para aprender.
- La mejora del ajuste se medirá con una batería fija de preguntas en español e inglés, antes y después.
