# Capítulo 8. Kaggle y la GPU gratuita: la cocina prestada

## Primero, una pregunta muy simple

Si el Modelo ROOT va a vivir al final en un servidor modesto, ¿por qué no lo entrenamos también allí? ¿Por qué hay que irse a otro sitio, pedir turno y esperar en una cola?

La respuesta corta es esta: **entrenar y usar un modelo son dos trabajos completamente distintos**.

Usar el modelo ya entrenado se llama **desplegarlo**. Es como atender a una persona que entra por la puerta y hace una pregunta. El modelo lee, piensa un poco y responde palabra a palabra. En nuestro caso, pieza a pieza, porque recuerda que el modelo no trabaja exactamente con palabras, sino con tokens, esos trocitos de texto de los que hablamos antes.

Entrenar, en cambio, es como preparar a esa persona durante meses antes de que atienda a nadie. Hay que ponerle millones de ejercicios, corregirle millones de veces y ajustar una y otra vez los 144.988.032 parámetros de ROOT. Un parámetro, dicho sin tecnicismos, es como una pequeña ruedecita interna que se gira un poco cada vez que el modelo aprende algo.

Atender a una persona se puede hacer en una mesa pequeña. Prepararla con millones de ejercicios a la vez necesita una cocina enorme.

## Entrenar es hacer millones de ejercicios a la vez

Imagina un alumno que aprende a completar frases. Le enseñas el comienzo: «El gato duerme en…». Él intenta adivinar lo siguiente. Si acierta, bien. Si falla, le corriges un poco. Luego le das otra frase. Y otra. Y otra.

Si lo hicieras de una en una, con 3.000 millones de tokens de entrenamiento, tardarías una eternidad. No es una forma de hablar: sería tan lento que el proyecto no cabría en una vida razonable de trabajo.

La buena noticia es que muchos de esos ejercicios se pueden hacer a la vez. No hace falta esperar a corregir una frase para empezar la siguiente. Se pueden repartir miles de cuentas sencillas entre miles de manos que trabajan al mismo tiempo.

Eso es, en esencia, lo que hace una **GPU**.

## Qué es una GPU, sin miedo

GPU son las siglas en inglés de *Graphics Processing Unit*, unidad de procesamiento gráfico. Nació para dibujar videojuegos: paisajes, luces, sombras y miles de puntitos de colores en la pantalla, todo a la vez y muchas veces por segundo.

Con el tiempo, alguien se dio cuenta de algo importante: ese talento para hacer muchísimas cuentas sencillas al mismo tiempo servía también para entrenar modelos de lenguaje. Porque entrenar un modelo, por debajo, también es hacer muchísimas cuentas sencillas. Millones y millones de sumas y multiplicaciones.

Una comparación ayuda:

- La **CPU**, el procesador normal de un ordenador, es como un cocinero muy listo y muy rápido. Puede hacer casi cualquier tarea, pero va plato a plato.
- La **GPU** es como una cocina con miles de ayudantes. Cada ayudante hace una tarea muy simple, pero todos trabajan a la vez.

Para responder a una sola persona, el cocinero listo se basta. Para preparar millones de platos de práctica, necesitas la cocina llena de ayudantes.

Por eso ROOT se entrena con GPU y se despliega sin ella. Nuestro servidor final, en Oracle, tiene 4 CPU de tipo ARM y un presupuesto de diseño de 16 GB de memoria y 200 GB de disco. No es una máquina potente. Es, a propósito, una máquina humilde. Si ROOT funciona ahí, cualquiera puede entender que no hace falta un centro de datos para usar un modelo pequeño ya entrenado.

La velocidad a la que responderá en Oracle es todavía una **estimación**: calculamos entre 25 y 80 tokens por segundo, y habrá que medirla de verdad cuando el modelo exista. No es un dato, es una previsión etiquetada como tal.

## El problema: no tenemos esa cocina

Una GPU buena cuesta dinero. Comprarla, alquilarla por horas o pagar una nube potente puede salir caro, sobre todo para un proyecto personal y educativo como este.

Aquí aparece la idea central de este capítulo: **pedir prestada la cocina**.

Eso es Kaggle.

## Qué es Kaggle

Kaggle es una plataforma conocida en el mundo de los datos. Nació como un lugar de competiciones: empresas y organizaciones plantean un problema, y miles de personas compiten por resolverlo mejor. Con los años, Kaggle también se convirtió en un sitio donde se puede programar directamente en el navegador, sin instalar nada en tu ordenador.

Y lo más importante para nosotros: Kaggle presta, gratis, máquinas con GPU durante un número limitado de horas.

No es caridad misteriosa. Es una forma de que la gente aprenda, practique y participe. Tú pones tu código y tu paciencia. Kaggle pone, durante un rato, una cocina que en casa no tendrías.

Para ROOT, esa cocina prestada es la que hace posible el entrenamiento sin gastar dinero en computación.

## Qué nos presta exactamente Kaggle

Conviene poner los números sobre la mesa, sin adornarlos:

| Qué nos presta | Cuánto |
|---|---|
| Tarjetas gráficas | 2 GPU llamadas T4 |
| Memoria de cada T4 | 16 GB |
| Tiempo gratuito | Unas 30 horas por semana |
| Duración máxima de cada sesión | 12 horas o menos |
| Espacio de trabajo | Unos 20 GB |

Fíjate en lo que significan esos límites. No tenemos una máquina para siempre. Tenemos turnos. Como quien reserva una pista de pádel o una sala de estudio: entras, trabajas unas horas y, cuando se acaba tu turno, tienes que salir y dejar todo recogido.

Por eso el entrenamiento de ROOT está pensado desde el principio para hacerse **por sesiones**. No es un único maratón sin interrupciones. Son varias jornadas encadenadas, y entre jornada y jornada hay que guardar el trabajo de forma que la siguiente pueda continuar exactamente donde terminó la anterior. De eso hablaremos mucho en el capítulo siguiente, porque es una de las claves del proyecto.

También hay un requisito práctico: para usar las GPU de Kaggle hay que **verificar la cuenta con un número de teléfono**. Es una medida contra el abuso. Si cualquiera pudiera crear mil cuentas falsas, la cocina gratuita se llenaría de gente acaparando turnos. La verificación por teléfono es la manera de decir: «soy una persona real, dadme mi turno».

En el momento de escribir estas líneas, el 27 de diciembre de 2026, Jon ya tiene su cuenta de Kaggle verificada. Ese paso, que parece menor, es en realidad la puerta de entrada a todo el entrenamiento.

## Un detalle con nombre raro: fp16

En la ficha de las T4 aparece un detalle que conviene explicar con calma, porque suena a examen y no lo es.

Los números que maneja el modelo durante el entrenamiento se pueden guardar con más o menos precisión. Piensa en medir una mesa:

- Con mucha precisión dirías: «mide 1,234567 metros».
- Con menos precisión dirías: «mide 1,23 metros».

Para entrenar, muchas veces basta la segunda medida. Ocupa menos espacio, se mueve más rápido y el resultado final es prácticamente igual.

Esa forma abreviada de guardar números se llama **precisión media**. Hay dos sabores conocidos: uno se llama **bf16** y otro se llama **fp16**. No necesitas recordar las siglas. Solo necesitas quedarte con esta idea: son dos maneras de escribir los números en versión corta.

El problema es que las GPU T4 de Kaggle son de una generación que **no admite bf16**. Es como una calculadora antigua que no conoce un formato nuevo. Así que en ROOT usamos fp16, el formato corto que las T4 sí entienden.

¿Es eso un problema grave? No. Es una adaptación normal. Simplemente hay que saberlo antes de empezar, para no escribir el código pensando en bf16 y descubrir el error cuando ya estás dentro de la sesión, gastando tus horas gratuitas.

Esta es una lección que se repite en todo el proyecto: **los límites de la cocina prestada mandan**. No diseñamos el modelo que nos gustaría en un mundo ideal. Diseñamos el modelo que cabe en las máquinas reales que tenemos.

## Antes de cocinar en serio: la medición de humo

Antes de lanzar un entrenamiento de decenas de horas, hay que hacer una prueba pequeña. En el mundo de la programación esa prueba tiene un nombre curioso: **smoke test**, que en español sería «prueba de humo».

El origen del término viene de la electrónica y de la fontanería, según la historia que se suele contar. Cuando se encendía un aparato nuevo, la primera comprobación era muy básica: ¿sale humo? Si salía humo, algo estaba mal y no hacía falta seguir probando. En fontanería se metía humo en las tuberías para ver por dónde se escapaba.

La idea es la misma: antes de la prueba grande, una prueba mínima que responda a la pregunta «¿esto, al menos, funciona?».

Nuestra medición de humo tiene que comprobar cinco cosas:

1. **Que Kaggle nos asigna de verdad las GPU.** No basta con pedirlas; hay que ver que las dos T4 están ahí.
2. **Que el código corre sin errores.** Que arranca, lee los datos y empieza a entrenar.
3. **Que la pérdida baja.** La pérdida es el número que mide cuánto se equivoca el modelo. Si baja, está aprendiendo. Si no baja, algo está roto.
4. **Que el checkpoint permite reanudar.** Un checkpoint es una foto completa del modelo guardada en disco. Hay que comprobar que, al cargar esa foto, el entrenamiento continúa donde iba.
5. **A qué velocidad vamos.** Cuántos tokens por segundo procesa la máquina. Este número es el que decide cuánto durará todo.

Fíjate en que la prueba de humo no busca un modelo bueno. Busca información. Es como encender el horno de la cocina prestada durante diez minutos para comprobar que calienta, que no salta el automático y cuánto tarda en llegar a su temperatura. Nadie pretende servir la cena con esa prueba. Pero sin ella, la cena es una apuesta a ciegas.

## La cola de diciembre de 2026

Y aquí llega la parte que ningún libro bonito suele contar, pero que este libro sí va a contar, porque forma parte real del proceso gratuito.

En diciembre de 2026, la demanda de GPU gratuitas en Kaggle se duplicó. Muchísima gente quiere usar la misma cocina prestada al mismo tiempo. Cuando eso pasa, Kaggle no te dice «no». Te pone en una **cola**.

Se han reportado posiciones en la cola superiores a 2.000. Y esperas de decenas de horas. Es decir: pides tu turno hoy y quizá te toque mañana, o pasado.

Nuestra propia medición de humo estaba en cola el 27 de diciembre de 2026. A esa fecha, ROOT **todavía no ha nacido**: el modelo no está entrenado, no ha procesado ni un solo token de entrenamiento en serio. Todo lo que hay es el diseño, el código, los datos preparados y una prueba esperando turno.

¿Es frustrante? Sí. ¿Es un fracaso? No. Es el precio de lo gratuito. Cuando algo es gratis y útil, hay cola. Pasa en la sanidad, pasa en las bibliotecas en época de exámenes y pasa con las GPU.

Contarlo así, tal cual, es importante por dos razones. La primera es la honestidad: este libro no quiere venderte que entrenar un modelo es apretar un botón y esperar cinco minutos. La segunda es práctica: si algún día haces tu propio proyecto con recursos gratuitos, la cola no debe pillarte por sorpresa. Debe estar en tu plan desde el primer día, como la lluvia en un viaje al norte.

## La regla de decisión después del humo

La medición de humo no es solo una comprobación. Es el dato que decide el tamaño final del entrenamiento.

Antes de medir, trabajamos con una **estimación**: creemos que las dos T4 procesarán entre 25.000 y 45.000 tokens por segundo. Si esa estimación se cumple, entrenar con 3.000 millones de tokens llevaría entre 19 y 33 horas de GPU. Con una cuota de unas 30 horas semanales, eso cabe en unos tres días de sesiones encadenadas, que es el objetivo del proyecto.

Pero una estimación no es un hecho. Por eso hay una regla de decisión escrita antes de conocer el resultado, para no improvisar después:

- **Tokens de entrenamiento = el menor de estos dos números: 3.000 millones, o el ritmo medido multiplicado por 26 horas.**
- Si el ritmo medido es **menor de 22.000 tokens por segundo**, hay que valorar bajar el modelo a una versión de unos 111 millones de parámetros, más pequeña y más rápida de entrenar.

Traducido a lenguaje llano: si la cocina resulta más lenta de lo previsto, no fingimos que no pasa nada ni estiramos el calendario sin fin. Recortamos la receta. O entrenamos con menos tokens, o hacemos un modelo algo más pequeño. Entregar a tiempo algo real vale más que prometer algo perfecto que nunca llega.

Esta regla también protege contra el optimismo. Es muy fácil, cuando un proyecto ilusiona, decir «seguro que va rápido». La regla dice lo contrario: primero medimos, luego decidimos, y la decisión ya está escrita.

## Lo que debes recordar de este capítulo

- Entrenar necesita GPU porque son millones de ejercicios a la vez; desplegar no, porque es responder de uno en uno.
- Kaggle presta gratis 2 GPU T4 de 16 GB, unas 30 horas por semana, en sesiones de 12 horas como máximo.
- Las T4 no admiten bf16, así que ROOT usa fp16, la otra forma corta de escribir los números.
- Antes de entrenar en serio se hace una medición de humo: comprobar que todo funciona y medir la velocidad real.
- En diciembre de 2026 hay cola, con posiciones reportadas por encima de 2.000. Nuestra prueba esperaba turno el 27 de diciembre de 2026.
- Tras el humo se aplica una regla escrita: ajustar los tokens al ritmo real, y valorar un modelo de 111 millones si el ritmo es menor de 22.000 tokens por segundo.

La cocina está pedida. Ahora toca entender qué pasa dentro cuando por fin nos dan el turno.
