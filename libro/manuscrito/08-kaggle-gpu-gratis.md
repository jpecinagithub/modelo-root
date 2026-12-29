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

Por eso ROOT se entrenó con GPU y su despliegue, completado el 29 de diciembre de 2026, funciona sin ella. Nuestro servidor final, en Oracle, tiene 4 CPU de tipo ARM y un presupuesto de diseño de 16 GB de memoria y 200 GB de disco. No es una máquina potente. Es, a propósito, una máquina humilde. Si ROOT funciona ahí, cualquiera puede entender que no hace falta un centro de datos para usar un modelo pequeño ya entrenado.

El entrenamiento terminó el 29 de diciembre de 2026. Ese mismo día se completaron el despliegue en Oracle y el chat, y la velocidad de respuesta en CPU ya es un dato medido, no una estimación: 105,7 tokens por segundo en español y 109,2 en inglés a través del chat público, con unos 216 MiB de RAM del servicio de inferencia.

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
| Memoria de cada T4 | 16 GB nominales; 14,56 GiB disponibles en la práctica |
| Tiempo gratuito | Unas 30 horas por semana |
| Duración de nuestras sesiones largas | 9,5 horas, límite propio que nos pusimos |
| Espacio de trabajo | Unos 20 GB |

Fíjate en lo que significan esos límites. No tenemos una máquina para siempre. Tenemos turnos. Como quien reserva una pista de pádel o una sala de estudio: entras, trabajas unas horas y, cuando se acaba tu turno, tienes que salir y dejar todo recogido.

Por eso el entrenamiento de ROOT se pensó desde el principio para hacerse **por sesiones**. No fue un único maratón sin interrupciones. Fueron varias jornadas encadenadas, y entre jornada y jornada hubo que guardar el trabajo de forma que la siguiente pudiera continuar exactamente donde terminó la anterior. De eso hablaremos mucho en el capítulo siguiente, porque es una de las claves del proyecto.

También hay un requisito práctico: para usar las GPU de Kaggle hay que **verificar la cuenta con un número de teléfono**. Es una medida contra el abuso. Si cualquiera pudiera crear mil cuentas falsas, la cocina gratuita se llenaría de gente acaparando turnos. La verificación por teléfono es la manera de decir: «soy una persona real, dadme mi turno».

El 27 de diciembre de 2026, Jon ya tenía su cuenta de Kaggle verificada. Ese paso, que parece menor, fue en realidad la puerta de entrada a todo el entrenamiento.

Antes de gastar horas de GPU, los datos se prepararon en CPU. Esa preparación llevó **1 hora y 41 minutos**, no tuvo cola y **no consumió cuota de GPU**. Es un detalle importante para la cuenta final: no todo el trabajo de un proyecto así sale del mismo bolsillo de horas.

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

Nuestra medición de humo tenía que comprobar cinco cosas:

1. **Que Kaggle nos asigna de verdad las GPU.** No basta con pedirlas; hay que ver que las dos T4 están ahí.
2. **Que el código corre sin errores.** Que arranca, lee los datos y empieza a entrenar.
3. **Que la pérdida baja.** La pérdida es el número que mide cuánto se equivoca el modelo. Si baja, está aprendiendo. Si no baja, algo está roto.
4. **Que el checkpoint permite reanudar.** Un checkpoint es una foto completa del modelo guardada en disco. Hay que comprobar que, al cargar esa foto, el entrenamiento continúa donde iba.
5. **A qué velocidad vamos.** Cuántos tokens por segundo procesa la máquina. Este número es el que decide cuánto durará todo.

Fíjate en que la prueba de humo no busca un modelo bueno. Busca información. Es como encender el horno de la cocina prestada durante diez minutos para comprobar que calienta, que no salta el automático y cuánto tarda en llegar a su temperatura. Nadie pretende servir la cena con esa prueba. Pero sin ella, la cena es una apuesta a ciegas.

## La cola y el primer tropiezo: 27 de diciembre de 2026

Y aquí llega la parte que ningún libro bonito suele contar, pero que este libro sí va a contar, porque forma parte real del proceso gratuito.

La primera medición de humo se lanzó **en lote** el 27 de diciembre de 2026. «En lote» quiere decir que dejas el trabajo encargado y Kaggle lo ejecuta cuando le toca, sin que estés delante mirando. Antes de arrancar, esperó en cola unas **2,5 horas**.

La cola no gasta cuota de GPU: mientras esperas tu turno, no estás usando la cocina. Lo que gasta es el tiempo en que la GPU trabaja de verdad. En las sesiones siguientes, las colas fueron de aproximadamente **1 a 2 horas por sesión**, y tampoco consumieron cuota.

Cuando por fin arrancó aquella primera prueba, falló en el primer paso. El error tiene nombre técnico, **CUDA OOM**, que en lenguaje llano significa: «se acabó la memoria de la tarjeta». Habíamos pedido un micro-lote de **16 secuencias de 1.024 tokens** y el mecanismo de atención pidió **896 MiB más** cuando ya había **13,98 GiB usados de los 14,56 GiB** disponibles en la T4. No cabía. Así de simple y así de rotundo.

¿Es frustrante? Sí. ¿Es un fracaso? No. Es exactamente para lo que sirve una prueba de humo: descubrir en pequeño lo que habría dolido descubrir en grande. El error nos dijo, con números, que aquella configuración no cabía en la cocina prestada.

## La vía interactiva, vigilada con Jon

Después del tropiezo cambiamos de método: en vez de dejar el trabajo en lote y esperar, hicimos las mediciones por la **vía interactiva y vigilada con Jon**, mirando los resultados paso a paso.

La primera medición dio **10.921 tokens por segundo**. Era un ritmo demasiado bajo para el plan: a esa velocidad, los 3.000 millones de tokens no habrían cabido en las horas gratuitas.

Había que optimizar. El problema estaba en cómo se calculaba la atención. ROOT usa una variante llamada **GQA**, en la que varias «cabezas» de atención comparten parte del trabajo para ahorrar memoria. En las T4, que son de una generación llamada Turing, esa variante caía en el camino lento de cálculo, el llamado *backend* matemático, en vez de usar el camino rápido, conocido como **SDPA**.

La solución fue repetir las piezas compartidas —las que en la jerga se llaman K y V— para que el cálculo pudiera ir por el camino rápido, y añadir además una optimización llamada **compile**, que prepara el código para ejecutarse más deprisa. Probamos variantes y los ritmos medidos fueron estos:

| Variante probada | Ritmo medido |
|---|---:|
| Medición inicial | 10.921 tokens/s |
| Primera variante | 11.413 tokens/s |
| Segunda variante | 20.824 tokens/s |
| Tercera variante | 20.803 tokens/s |
| Variante final, con SDPA y compile | 28.375 tokens/s |

Pasamos de unos 11.000 a más de 28.000 tokens por segundo sin cambiar el modelo. Y esa es la decisión que importa: **se mantuvo el modelo de 144.988.032 parámetros y se mantuvo el objetivo de 3.000 millones de tokens**. No hubo que recortar la receta ni hacer un modelo más pequeño. Hubo que cocinar mejor en la misma cocina.

La configuración final quedó así: **262.144 tokens por paso**, con micro-lote de **8**, acumulación de **16** y **11.444 pasos** en total. La velocidad de aprendizaje fue de **6e-4** —es decir, 0,0006—, con calentamiento de 200 pasos y bajada en coseno hasta el 10 % de ese valor. Cada 100 pasos, examen de validación en español y en inglés por separado. Y el checkpoint, la foto completa del entrenamiento, se guardaba de forma **atómica** —de una vez, sin dejar fotos a medias— para poder reanudar exactamente donde se había parado. De todo esto habla el capítulo siguiente.

## La cadena en lote, autorizada aunque Jon estuviera fuera

Con la configuración ya medida, Jon autorizó expresamente lanzar el entrenamiento como una **cadena en lote**, aunque él estuviera fuera. No fue una decisión automática ni un descuido: fue una autorización clara, con reglas claras.

Las reglas de la cadena eran estas:

- **Vigilancia cada 30 minutos**, para comprobar que todo seguía en marcha.
- **Nunca dos sesiones de GPU a la vez.** Un relevo cada vez, sin solapar turnos.
- **Nunca cancelar por la cola.** Si una sesión esperaba turno, se la dejaba esperar: la cola no gasta cuota.
- **Las sesiones a partir de la segunda abortaban si no llegaba el checkpoint** de la anterior. Sin testigo, no hay relevo: mejor parar que entrenar desde un punto equivocado.

Con esas reglas, la cadena corrió sesión a sesión entre el 27 y el 29 de diciembre de 2026, y el entrenamiento se cerró el **29 de diciembre**, en el paso **11.444 de 11.444**, con **2.999.975.936 tokens** procesados. El capítulo siguiente cuenta cada relevo con sus cifras.

## La tesis de este capítulo: las 30 horas dieron tiempo

Aquí está la idea central que Jon quiere que quede clara, porque es la lección práctica de todo el proyecto: **las aproximadamente 30 horas gratuitas semanales de Kaggle dieron tiempo para entrenar ROOT con el plan gratuito**. No hizo falta pagar computación. Hizo falta medir, optimizar y encadenar bien las sesiones.

La cuenta estimada del gasto de cuota es esta:

| Concepto | Horas de GPU estimadas |
|---|---:|
| Mediciones interactivas | ~0,5 h |
| Tres sesiones largas, con límite propio de 9,5 h cada una | el grueso de la cuota |
| Sesión corta final | ~1,3 h |
| **Total** | **en torno a las ~30 h gratuitas: cupo y ninguna sesión se cortó por cuota** |

Fíjate en lo que **no** está en esa tabla. Las colas —unas 2,5 horas en la prueba de humo y de 1 a 2 horas por sesión después— no consumieron cuota. La preparación de datos en CPU, 1 hora y 41 minutos, tampoco contó como GPU. Lo que contó fue solo el tiempo de cocina de verdad.

Durante las sesiones, el ritmo real se movió entre unos **29.000 y 30.600 tokens por segundo**, incluso algo por encima de los 28.375 medidos en la prueba interactiva. A ese ritmo, los 3.000 millones de tokens cabían en la cuota semanal. Justo, pero cabían.

Había además una red de seguridad: la cuota se renovaba el **sábado 2 de enero de 2027 a la 01:00, hora de Madrid**. Si algo se hubiera torcido, se habría podido esperar a la renovación y terminar entonces sin perder lo avanzado, gracias a los checkpoints. No hizo falta usarla. El entrenamiento terminó el 29 de diciembre, dentro de la misma semana y dentro del plan gratuito.

Esa es la moraleja honesta: lo gratuito no fue gratis en esfuerzo. Hubo cola, hubo un error de memoria, hubo que optimizar y hubo que vigilar la cadena cada media hora. Pero en dinero de computación, el coste fue cero, y las horas prestadas alcanzaron.

## Lo que debes recordar de este capítulo

- Entrenar necesita GPU porque son millones de ejercicios a la vez; desplegar no, porque es responder de uno en uno.
- Kaggle presta gratis 2 GPU T4 y unas 30 horas por semana; nuestras sesiones largas tuvieron un límite propio de 9,5 horas.
- Las T4 no admiten bf16, así que ROOT usa fp16, la otra forma corta de escribir los números.
- La preparación de datos en CPU llevó 1 hora y 41 minutos, sin cola y sin consumir cuota de GPU.
- La prueba de humo en lote esperó unas 2,5 horas de cola el 27 de diciembre de 2026 y falló en el primer paso por falta de memoria: micro-lote 16×1.024, con 13,98 GiB usados de 14,56 GiB.
- Por la vía interactiva vigilada con Jon pasamos de 10.921 a 28.375 tokens por segundo optimizando la atención (SDPA repitiendo KV) y con compile, manteniendo los 144.988.032 parámetros y el objetivo de 3.000 millones de tokens.
- La cadena en lote fue autorizada por Jon aunque estuviera fuera, con vigilancia cada 30 minutos, nunca dos sesiones de GPU a la vez, nunca cancelar por la cola y aborto si no llegaba el checkpoint.
- La cuenta quedó en torno a las aproximadamente 30 horas gratuitas y ninguna sesión se cortó por cuota: las colas y la CPU no consumieron cuota, y la renovación del sábado 2 de enero de 2027 a la 01:00 de Madrid no hizo falta.
- El entrenamiento se cerró el 29 de diciembre de 2026: paso 11.444 de 11.444 y 2.999.975.936 tokens.

La cocina prestada dio de sí. Ahora toca mirar qué pasó dentro, relevo a relevo.
