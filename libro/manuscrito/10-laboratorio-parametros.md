# Capítulo 10. El laboratorio de parámetros: tocar y entender

## Aprender tocando, no solo leyendo

Hay dos maneras de aprender cómo funciona una máquina. Una es leer el manual. La otra es tocar los mandos y ver qué pasa.

Este libro intenta hacer las dos cosas. Pero el aula de ROOT, en https://jpecina.duckdns.org/root/, apuesta fuerte por la segunda: incluye un **laboratorio** donde puedes cambiar parámetros y observar el efecto con tus propios ojos.

Un parámetro, en este capítulo, no es una de las ruedecitas internas del modelo. Es un **mando** que tú ajustas desde fuera: un número que controla cómo se comporta el modelo o cómo se entrena. En el mundo técnico se les suele llamar hiperparámetros, pero no necesitas esa palabra. Quédate con «mandos».

Este capítulo presenta los mandos que más inciden, explica qué hace cada uno con ejemplos cotidianos y describe el método de aprendizaje del laboratorio. No hace falta saber programar para seguirlo. Hace falta curiosidad.

Una precisión de fecha, para no mezclar lo real con lo esperado: el entrenamiento de ROOT terminó el **29 de diciembre de 2026**, con su curva real de validación de **115 puntos** y sus checkpoints guardados. Ese mismo día se completaron el chat y el despliegue en Oracle, con velocidad medida en CPU de unos 118 tokens por segundo en español e inglés. Este capítulo distingue con cuidado entre lo que ya es real —el modelo entrenado, sus checkpoints, su curva y sus primeras respuestas, ensalada primero por un tokenizador equivocado y coherentes tras corregirlo— y lo que sigue siendo diseño del laboratorio.

## El método: predice antes de ver

Antes de hablar de mandos concretos, hay que hablar del método, porque es lo que convierte el laboratorio en un aula y no en un juguete.

El método se llama **«predice antes de ver»** y funciona así:

1. El laboratorio te propone un cambio: por ejemplo, subir la temperatura.
2. Antes de mostrarte el resultado, te pregunta: «¿Qué crees que va a pasar?».
3. Tú eliges una predicción y, si quieres, escribes por qué.
4. Solo entonces el laboratorio ejecuta el cambio y te muestra lo que ha pasado de verdad.
5. Comparas tu predicción con el resultado. Si acertaste, tu idea era buena. Si fallaste, acabas de descubrir algo que no sabías que no sabías.

Parece un detalle pequeño, pero cambia todo. Cuando ves un resultado sin haber predicho nada, tu cerebro tiende a decir «claro, era evidente». Es una ilusión muy humana. En cambio, si te has comprometido con una predicción, el error se nota, y lo que se nota se recuerda.

Es el mismo truco que usan los buenos profesores de ciencias: primero la hipótesis, luego el experimento. En el laboratorio de ROOT, cada mando viene con su pregunta previa. No es un examen; nadie te pone nota. Es una manera de que el aprendizaje se te quede pegado.

## Mando 1: la temperatura

La **temperatura** es el mando más divertido y el primero que todo el mundo toca. Controla cuánto se arriesga el modelo al elegir el siguiente token.

Recuerda cómo genera texto el modelo: en cada paso, calcula qué tokens son más probables a continuación. Después hay que elegir uno. La temperatura decide cómo se hace esa elección.

- Con **temperatura baja**, el modelo elige casi siempre el token más probable. El texto sale ordenado, previsible y un poco aburrido. Como un alumno prudente que solo dice lo que está seguro de saber.
- Con **temperatura alta**, el modelo se permite elegir tokens menos probables. El texto sale más variado y sorprendente, pero también puede descarrilar y volverse un disparate. Como un alumno lanzado que improvisa: a veces brillante, a veces incoherente.
- Con **temperatura cero**, no hay azar: siempre gana el token más probable. El mismo comienzo produce siempre el mismo texto.

La comparación con la cocina funciona otra vez. Temperatura baja es seguir la receta al pie de la letra. Temperatura alta es echar especias a ojo. Un poco de riesgo da sabor; demasiado arruina el plato.

En el laboratorio, el ejercicio típico es generar el mismo comienzo con varias temperaturas y comparar. La predicción previa suele ser: «con temperatura alta saldrá algo más creativo». El resultado real enseña el matiz: más creativo sí, hasta cierto punto; a partir de ahí, simplemente roto.

## Mando 2: la longitud máxima

La **longitud máxima** decide cuántos tokens puede generar el modelo como mucho en una respuesta.

Es un mando sencillo, pero con consecuencias que se notan:

- Si es **muy corta**, las respuestas se cortan a mitad de frase. El modelo no ha terminado su idea y, de pronto, silencio.
- Si es **muy larga**, el modelo puede enrollarse, repetirse o irse por las ramas. Los modelos pequeños, como ROOT, tienden a perder el hilo en textos largos.
- El punto justo depende de lo que pidas: una frase para completar un titular, varios cientos de tokens para un cuento corto.

También hay una razón práctica: generar tokens cuesta tiempo. En el servidor de Oracle, donde ROOT quedó desplegado el 29 de diciembre de 2026, una respuesta larga tarda más en llegar que una corta: a los ~118 tokens por segundo medidos, ochenta tokens llegan en menos de un segundo. La longitud máxima es también un mando de paciencia.

## Mando 3: la velocidad de aprendizaje

Este mando ya apareció en el capítulo anterior. Es el tamaño de los pasos con los que el modelo baja al valle: cuánto se giran las ruedecitas en cada iteración.

En el laboratorio no se puede reentrenar ROOT entero cada vez que tocas un mando; eso llevó, en la realidad, en torno a 30 horas de GPU gratuita entre el 27 y el 29 de diciembre de 2026, y no se repite por cada experimento. Lo que el laboratorio ofrece son **simulaciones etiquetadas como simulaciones**: representaciones simplificadas y honestas de qué pasaría, basadas en el comportamiento conocido de estos sistemas.

La etiqueta importa. Una simulación no es el modelo real, igual que un simulador de vuelo no es un avión. Sirve para aprender el gesto sin gastar el combustible. Pero hay que decirlo claramente, y el laboratorio lo dice: esto es una simulación.

Con la velocidad de aprendizaje, la simulación muestra tres destinos posibles:

| Velocidad | Qué pasa en la simulación |
|---|---|
| Demasiado baja | La pérdida baja lentísima; se acaba el tiempo sin aprender |
| Adecuada | La pérdida baja con decisión y se estabiliza |
| Demasiado alta | La pérdida salta y empeora; el modelo se descontrola |

La predicción previa aquí suele fallar de una manera instructiva: mucha gente predice que «más rápido es mejor». La simulación enseña que pasado cierto punto, más rápido es directamente romper el aprendizaje.

## Mando 4: el tamaño de lote

El **tamaño de lote** es el montón de texto que el modelo lee antes de cada corrección. En ROOT, recuerda, fueron **262.144 tokens por iteración**: micro-lotes de 8 secuencias de 1.024 tokens, acumulados 16 veces en cada una de las dos GPU.

El laboratorio permite explorar, también con simulaciones etiquetadas, qué pasaría con lotes distintos:

- Un **lote pequeño** corrige muy a menudo, con correcciones nerviosas basadas en poco texto. El aprendizaje avanza a trompicones, como quien corrige el volante cada segundo.
- Un **lote grande** corrige con calma, con correcciones basadas en mucho texto. El aprendizaje es más estable, pero cada corrección tarda más en llegar y se necesitan más datos para el mismo número de pasos.

No hay un tamaño perfecto en abstracto. Hay un equilibrio entre estabilidad, velocidad y memoria disponible. El lote de ROOT fue el equilibrio que funcionó en nuestras dos T4 prestadas para el total de 3.000 millones de tokens: la primera prueba con micro-lote de 16 se quedó sin memoria, y con micro-lote de 8 y acumulación de 16 el entrenamiento cerró sus 11.444 pasos.

## Mando 5: el contexto

El **contexto** es la ventana de texto que el modelo puede tener delante de los ojos. En ROOT son **1.024 tokens**.

Piensa en leer un libro por una ventanita que solo deja ver una página cada vez. Todo lo que quede fuera de la ventanita, para ti, no existe. Al modelo le pasa igual: si una conversación o un texto supera los 1.024 tokens, lo más antiguo se sale por la ventana y el modelo deja de verlo.

Esto explica comportamientos que, sin saberlo, parecen misteriosos:

- El modelo «olvida» lo que dijiste al principio de una conversación larga. No es mala educación; es que ya no está en su ventana.
- No puede resumir un documento enorme de una sola vez, porque el documento no cabe en su ventana.
- En un cuento largo, puede contradecir detalles del comienzo, porque el comienzo ya salió del contexto.

En el laboratorio, este mando se explora de forma visual: ves la ventana, ves qué tokens están dentro y cuáles han quedado fuera, y comprendes de golpe por qué el modelo responde como responde.

Un contexto mayor sería más cómodo, pero cuesta memoria y tiempo de entrenamiento. Los 1.024 tokens de ROOT son una decisión de diseño acorde con su tamaño de 145 millones de parámetros y con el servidor humilde donde vivirá.

## El laboratorio por checkpoint: el mismo prompt, distintos momentos

Hasta aquí, los mandos. Pero el laboratorio tiene otra pieza que, para quien aprende, puede ser la más valiosa de todas: el **laboratorio por checkpoint**.

Recuerda que durante el entrenamiento se guardaron fotos del modelo, los checkpoints, de forma atómica. Cada foto es el modelo en un momento distinto de su aprendizaje: al principio, torpe; a mitad, ya con maneras; al final, en su mejor versión. Esas fotos ya son reales: la cadena de sesiones las usó para reanudar exactamente donde se había parado —la sesión GPU 2 lo probó en la práctica— y la curva de validación que las acompaña tiene **115 puntos reales**, con notas finales de **3,1707 en español y 3,1062 en inglés**.

El laboratorio por checkpoint está pensado para hacer esto: escribir **el mismo comienzo de texto** —el mismo *prompt*, en la jerga— y ver cómo lo continúa el modelo en cada momento de su vida.

Por ejemplo, con el comienzo «La capital de España es», la comparación entre un checkpoint temprano, uno intermedio y el final mostraría, con salidas reales del modelo real, cómo fue cambiando su manera de continuar la frase. Este capítulo no escribe esas continuaciones de memoria ni las inventa a modo de ilustración: las respuestas que se citen serán las que el modelo dé de verdad, etiquetadas con el checkpoint del que salen. Las primeras del checkpoint final, el 29 de diciembre de 2026, salieron rotas por un tokenizador equivocado en el despliegue y coherentes tras corregirlo el mismo día; ni lo uno ni lo otro era el checkpoint, era el sistema que lo rodeaba.

La potencia educativa de esta pieza es enorme. No te cuentan que el modelo aprende: lo ves aprender, foto a foto, con el mismo ejemplo, y puedes contrastarlo con la curva real de 115 puntos. Es como ver crecer a una planta en cámara rápida, pero con frases.

## Atención y embeddings: mirar dentro

El laboratorio también prevé dos ventanas al interior del modelo. Las presentamos aquí con calma, porque sus nombres imponen más de lo que deberían. El modelo ya existe —terminó de entrenarse el 29 de diciembre de 2026—, así que estas ventanas ya no dependen de un modelo imaginado; dependen de conectarlas al modelo desplegado.

Los **embeddings** son la forma en que cada token se convierte en una lista de números que el modelo puede manejar. Cada token tiene su lista, y los tokens con significados parecidos acaban teniendo listas parecidas. En el laboratorio se podrá explorar esa cercanía: qué tokens considera el modelo «vecinos» de una palabra dada. Es una manera muy visual de comprobar que el modelo ha aprendido algo sobre el significado, y no solo sobre la ortografía.

La **atención** es el mecanismo por el que el modelo decide, al predecir el siguiente token, a qué tokens anteriores debe prestar más atención. Si el texto dice «María guardó las llaves en el cajón y luego cerró…», para predecir lo siguiente conviene atender a «cajón» y a «cerró». La atención es, en cierto modo, la mirada del modelo moviéndose por el texto.

En el laboratorio, la atención se puede dibujar: líneas que unen el token que se está prediciendo con los tokens a los que más mira. Ver esas líneas es ver, por un momento, el pensamiento del modelo en forma de dibujo.

Ambas ventanas tienen una condición honesta: **solo con datos reales**. Ya hay modelo entrenado, checkpoints y curva real; cuando el despliegue permita abrir estas ventanas, mostrarán los embeddings y la atención de ROOT de verdad, o no se mostrarán. No se rellenará el hueco con dibujos inventados sin etiquetar.

## Simulaciones etiquetadas: la regla de oro

Fíjate en que este capítulo ha distinguido todo el rato entre tres cosas:

1. **Lo real:** el modelo entrenado y desplegado el 29 de diciembre de 2026, sus checkpoints, su curva de validación de 115 puntos y las salidas reales del chat, etiquetadas por checkpoint.
2. **Lo simulado:** representaciones simplificadas para aprender, siempre etiquetadas como simulaciones.
3. **Lo esperado:** ilustraciones de lo que creemos que pasará —por ejemplo, cómo responderá el chat—, etiquetadas como expectativas hasta que se comprueben.

Esta distinción es la regla de oro del aula y de este libro. Mezclar las tres cosas sería muy fácil y muy tentador: una simulación bonita parece un resultado, y una expectativa optimista parece un dato. Pero un proyecto educativo que mezcla lo real con lo imaginado enseña justo lo contrario de lo que pretende.

Por eso cada pieza del laboratorio lleva su etiqueta visible. Si es simulación, lo dice. Si es el modelo real, dice de qué checkpoint sale. Y lo que se completó el 29 de diciembre de 2026 —el chat y el despliegue en Oracle— se cuenta con sus medidas reales: unos 118 tokens por segundo en español e inglés y unos 216 MiB de RAM.

## Lo que debes recordar de este capítulo

- El laboratorio del aula permite tocar mandos y ver el efecto.
- El método es «predice antes de ver»: primero tu hipótesis, luego el resultado.
- La temperatura controla el riesgo al elegir tokens: baja, orden; alta, sorpresa y posible disparate.
- La longitud máxima limita la respuesta y también el tiempo de espera; la velocidad en CPU se citará cuando se mida, no antes.
- La velocidad de aprendizaje y el tamaño de lote se exploran con simulaciones etiquetadas; el lote real de ROOT fue de 262.144 tokens por paso.
- El contexto de ROOT es de 1.024 tokens: lo que sale de la ventana, el modelo deja de verlo.
- El laboratorio por checkpoint muestra el mismo prompt en distintos momentos del aprendizaje; los checkpoints y la curva real de 115 puntos ya existen desde el cierre del entrenamiento, el 29 de diciembre de 2026.
- Atención y embeddings se mostrarán solo con datos reales del modelo ya entrenado y desplegado.
- Real, simulado y esperado van siempre etiquetados por separado; el chat responde desde el 29 de diciembre de 2026 con el modelo base real, sin disfraz, tras corregirse el tokenizador equivocado de su primer despliegue.
