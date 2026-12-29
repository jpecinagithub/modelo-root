# Capítulo 11. Del modelo base al chatbot: enseñarle a obedecer

## Un modelo que continúa no es un asistente

El entrenamiento ya terminó. El 29 de diciembre de 2026, ROOT llegó al paso 11.444 de 11.444, con 2.999.975.936 tokens entrenados. Su validación final fue de 3,1707 en español y 3,1062 en inglés, y su mejor pérdida combinada, 3,1382. El *checkpoint* final quedó respaldado fuera de Kaggle.

Imagina ahora que lo abres, escribes «¿Cuál es la capital de España?» y esperas la respuesta. Esto es un ejemplo para pensar, no una respuesta real que hayamos medido todavía en el chat.

¿Qué podría hacer el modelo? Recuerda lo único que ha aprendido a hacer: **continuar texto**. Podría responder «Madrid». O podría continuar con otra pregunta: «¿Cuál es la capital de Francia? ¿Cuál es la capital de Italia?». O podría seguir como si fuera un examen, una lista de preguntas o el guion de un concurso de televisión.

No es que sea tonto. Es que nadie le ha enseñado que tu texto es una pregunta que espera una respuesta. Para el modelo base, tu pregunta es simplemente el comienzo de un texto, y su trabajo es seguirlo de la manera más parecida a los textos que vio durante el entrenamiento.

Este es uno de los malentendidos más comunes sobre los modelos de lenguaje, y conviene dejarlo claro:

- El **modelo base** continúa texto. Es un lector voraz que ha aprendido cómo suenan el español, el inglés y algo de matemáticas.
- El **asistente** obedece instrucciones. Responde preguntas, sigue órdenes y conversa por turnos.

Entre uno y otro hay un paso más de entrenamiento. Ese paso se llama **ajuste por instrucciones**, y es el tema de este capítulo. Conviene decirlo sin rodeos desde el principio: **ROOT, tal como terminó de entrenarse, es un modelo base y no ha recibido ese ajuste**. Por tanto, puede no obedecer una instrucción, aunque el texto que continúe suene convincente.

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

ROOT es un modelo bilingüe desde su nacimiento: su mezcla de entrenamiento fue 55 % inglés, 35 % español y 10 % matemáticas, sin código. Si algún día se hace el ajuste, sería absurdo hacerlo solo en un idioma y dejar el otro como modelo base desobediente.

Por eso los ejemplos de un posible ajuste deberían ser en los dos idiomas. La idea es que el comportamiento de asistente exista en ambos: que responda en español cuando le hablas en español y en inglés cuando le hablas en inglés, sin mezclarlos sin motivo.

Esto también permite comprobar algo interesante: si el ajuste en un idioma mejora al otro o lo empeora. Con un modelo de 145 millones de parámetros, la capacidad es limitada, y cada cosa que aprende ocupa sitio. Observar ese equilibrio formaría parte del aprendizaje del proyecto, y debería medirse con la batería de evaluación de la que hablaremos al final del capítulo.

## El chatbot de prueba del aula

El aula de ROOT, en https://jpecina.duckdns.org/root/, ya está viva, con la curva real de entrenamiento publicada. El 29 de diciembre de 2026, Jon autorizó la conversión a GGUF, el despliegue en Oracle y la apertura del chat, y ese mismo día el chat quedó abierto respondiendo de verdad. No es un producto comercial ni pretende competir con los grandes asistentes. Es un banco de pruebas: el sitio donde se ve, se toca y se mide cómo responde el modelo.

Sus características están pensadas para enseñar, no para impresionar:

- **Respuesta en streaming, token a token.** La idea es que las palabras vayan apareciendo una a una, tal como el modelo las genera. No hay truco: se verá el ritmo real de generación, con sus pausas. Es la diferencia entre ver una foto y ver la película.
- **Métricas reales de velocidad, ya medidas.** La estimación previa era de 25 a 80 tokens por segundo; la medida real a través del chat público fue mejor: unos 118 tokens por segundo en español e inglés, con unos 216 MiB de RAM del servicio de inferencia.
- **Historial en el navegador.** El diseño guarda la conversación en tu propio navegador, no en una cuenta ni en una base de datos del servidor. Es una decisión de privacidad y de sencillez: sin cuentas, sin registros, sin datos personales que custodiar.
- **Cabecera honesta.** El chat está etiquetado con el modelo que responde: modelo base, 2.999.975.936 tokens, validación ES 3,17 y EN 3,11, continúa texto y no está ajustado a instrucciones. Nada de nombres misteriosos ni de disfrazarlo de asistente.

Y hay un detalle que resume la filosofía del proyecto. El 27 y el 28 de diciembre de 2026, mientras el entrenamiento estaba en marcha, el chat mostraba un mensaje que decía, en esencia: **«ROOT aún no ha nacido»**.

Entonces era verdad en el sentido importante: todavía no había un modelo terminado que pudiera responder. Un chatbot que fingiera responder con un modelo inexistente, o que disfrazara otro modelo como si fuera ROOT, habría sido una mentira. En su lugar, la página decía la verdad y esperaba.

Ahora el *checkpoint* final existe, el despliegue terminó y el chat responde ROOT de verdad, como modelo base que a veces no obedece. Responder mal de verdad enseña más que responder bien de mentira.

Y respondió mal, tal cual. Sus primeras continuaciones reales, el 29 de diciembre de 2026, fueron fragmentos como estos:

> En español: «La raíz del, un memory, un vur, c vur…»

> En inglés: «a,ro, c, d, e, f,et,un, gra…»

La primera explicación que dimos fue la cómoda: mezcla de idiomas, palabras inventadas y bucles, «lo que cabe esperar de un modelo base pequeño sin ajuste por instrucciones». La conversión se había verificado contra una pasada independiente con los mismos pesos y los cinco tokens más probables coincidieron, así que el despliegue parecía inocente. Jon probó el chat y dijo la frase que lo cambió todo: **«Esto no tiene mucho sentido»**. Tenía razón, y era peor de lo que un modelo con pérdida de validación 3,17 en español y 3,11 en inglés debería escribir.

El diagnóstico, con números, fue este. Sobre textos fijos de prosa normal, el modelo desplegado daba una pérdida de **7,43 en español y 7,32 en inglés**, muy lejos de su nota de examen. Y el checkpoint original, sin convertir, daba 9,83 y 9,64 sobre los mismos textos: el GGUF era una copia fiel… de un sistema equivocado. La causa estaba en las tijeras del capítulo 3: la conversión a GGUF y el probador del aula usaban el **tokenizador provisional** de la primera oleada del proyecto, no el **definitivo** entrenado en la sesión de datos, con el que se habían troceado los 2.866 millones de tokens únicos. Ambos tokenizadores tienen 32.768 piezas y 32.507 fusiones, pero solo **345 piezas comparten el mismo número de identidad**. El modelo había aprendido en un espacio de números y le estábamos hablando en otro: recibía números revueltos y respondía en números revueltos.

Con el tokenizador definitivo, la pérdida sobre los mismos textos cayó a **2,63 en español y 2,32 en inglés**, y el GGUF reconvertido midió 2,84 y 2,31 en llama.cpp. Y ROOT empezó a escribir como lo que es. En español, continuando en modo voraz —siempre la pieza más probable—: «se convierte en un lenguaje de signos. El Modelo ROOT es un lenguaje de signos que se utiliza para representar la realidad…». En inglés: «it is called a model. The model is a set of rules that govern how a language model learns…». Por la API pública del aula, con temperatura 0,8: «se transforma en una estructura sintáctica, en un lenguaje que se adapta a la comunicación…», a 116,7 tokens por segundo. Coherente en los dos idiomas, con sus límites de modelo base: si genera mucho texto puede caer en bucles de repetición, y no obedece instrucciones, porque nadie le ha enseñado a hacerlo.

La lección vale más que el susto, y es doble. Primera: **verificar contra la realidad, no solo entre dos copias del mismo error**. Que los cinco tokens más probables coincidieran entre el checkpoint y el GGUF solo probaba que la copia era fiel, no que el sistema completo fuera correcto; la prueba que faltaba era medir la pérdida del artefacto desplegado sobre texto conocido y compararla con la validación del entrenamiento. Segunda: **dos ficheros con el mismo tamaño no son el mismo fichero**. Un tokenizador no se identifica por su número de piezas; hay que verificar su identidad —por ejemplo, con una huella o *hash* de su vocabulario— contra el manifiesto de la sesión de datos antes de convertir. Contarlo así, sin maquillar y corrigiendo la explicación anterior, también es parte del proyecto.

## Los límites: lo que ROOT no será

Este es quizá el apartado más importante del capítulo, porque un libro educativo debe decir no solo lo que una cosa hace, sino también lo que no hace.

ROOT tiene **144.988.032 parámetros**. Para comparar con algo cotidiano: los grandes asistentes comerciales son cientos o miles de veces más grandes, entrenados con cantidades de texto y de computación que un proyecto personal no puede ni soñar. ROOT es, a propósito, un modelo pequeño. Y un modelo pequeño tiene límites claros:

- **Puede inventar hechos.** El modelo genera texto que suena plausible, no texto verificado. Puede dar una fecha falsa, un nombre equivocado o una capital incorrecta con total seguridad y perfecta ortografía. Esto se llama a veces «alucinación», aunque el nombre engaña: no ve cosas que no están; simplemente continúa el texto de la manera más probable, y a veces lo probable no es lo verdadero.
- **Su razonamiento largo es débil.** Para un problema de matemáticas de varios pasos o una deducción larga, un modelo de este tamaño se pierde con facilidad. Puede acertar operaciones sencillas, gracias a ese 10 % de matemáticas de su mezcla, pero no es una calculadora ni un demostrador.
- **No es un asistente fiable.** No debe usarse para decisiones médicas, legales, financieras ni de ningún tipo importante. No porque sea un mal proyecto, sino porque no es para eso. Es un instrumento de aprendizaje: sirve para entender cómo funciona un modelo por dentro, no para delegarle tu vida.

Decir esto no rebaja el proyecto. Al contrario: lo hace honesto. Un microscopio de juguete no es un fracaso por no servir en un hospital; es una herramienta para aprender a mirar. ROOT es eso: el primer LLM de Jon, construido para ser entendido de principio a fin.

## Evaluar antes y después: la batería fija

Si en el futuro se hace el ajuste por instrucciones, ¿cómo sabremos si ha funcionado? No bastará con probar dos preguntas, ver que responde bien y declarar la victoria. Eso sería engañarse con anécdotas.

El método adecuado es una **batería fija de evaluación**: un conjunto cerrado de preguntas e instrucciones, en español y en inglés, que se prepara antes y no se cambia después.

El procedimiento sería este:

1. Se pasa la batería al **modelo base**, antes del ajuste, y se guardan sus respuestas.
2. Se hace el ajuste por instrucciones.
3. Se pasa **exactamente la misma batería** al modelo ajustado.
4. Se comparan las respuestas, pregunta a pregunta.

La batería debe cubrir varias cosas: preguntas de conocimiento sencillo, instrucciones de formato —«responde en una frase», «haz una lista»—, matemáticas elementales, y también preguntas en los dos idiomas para comprobar que el bilingüismo se mantiene.

Como la batería es fija, la comparación es justa. Si el modelo ajustado responde mejor, la mejora es real y visible. Si empeora en algo —por ejemplo, si gana modales pero pierde matemáticas—, también se verá, y habrá que contarlo.

Esta batería es, en pequeño, lo mismo que hacen los grandes laboratorios con sus evaluaciones, pero a nuestra escala y con nuestras preguntas. La lección es general: **sin una medida fija, no hay mejora demostrable; solo hay impresiones**.

## Del nacimiento a la conversación

Si lo miras en conjunto, el viaje de ROOT tiene tres grandes momentos:

1. **El entrenamiento base**, ya terminado el 29 de diciembre de 2026 con 2.999.975.936 tokens en la cocina prestada de Kaggle, donde aprendió el idioma.
2. **El ajuste por instrucciones**, con miles de ejemplos en español e inglés, donde un modelo puede aprender los modales de asistente. ROOT todavía no ha pasado por este paso.
3. **El despliegue**, en el servidor humilde de Oracle, autorizado y completado el 29 de diciembre, para poder hablar con el modelo base desde el aula con su etiqueta honesta.

Cada momento tiene su herramienta de comprobación: la pérdida y la validación en el primero —ES 3,1707 y EN 3,1062 al final—, la batería fija si algún día se hace el segundo, y la cabecera honesta con paso y pérdidas en el tercero.

Este capítulo ya cuenta resultados reales completos: el entrenamiento terminó, el *checkpoint* final está respaldado fuera de Kaggle, el chat responde en CPU a unos 118 tokens por segundo en español e inglés, y sus primeras respuestas fueron ensalada por un tokenizador equivocado, corregido el mismo día tras el aviso de Jon; con el tokenizador definitivo escribe texto coherente en español e inglés, como corresponde a un modelo base de su tamaño. El ajuste por instrucciones queda como fase siguiente solo si Jon lo pide.

## Lo que debes recordar de este capítulo

- El modelo base continúa texto; el asistente obedece instrucciones. Son dos papeles distintos.
- El ajuste por instrucciones enseña comportamiento con miles de ejemplos en español e inglés.
- También enseña el formato de conversación y, muy importante, cuándo parar.
- El entrenamiento terminó el 29 de diciembre de 2026: paso 11.444/11.444, validación ES 3,1707 / EN 3,1062.
- ROOT es un modelo base bilingüe, sin ajustar a instrucciones: continúa texto y puede no obedecer.
- El despliegue GGUF en Oracle y la apertura del chat se completaron el 29 de diciembre de 2026; el chat está etiquetado como modelo base con tokens y pérdidas.
- ROOT puede inventar hechos, razonar mal en problemas largos y no es un asistente fiable. Es un instrumento para aprender.
- Si algún día se hace el ajuste, su mejora deberá medirse con una batería fija de preguntas en español e inglés, antes y después.
