# Capítulo 1. Una historia breve de la inteligencia artificial

## Antes de construir, mirar el camino

Para entender qué es el Modelo ROOT conviene saber de dónde viene. No hace falta un curso de historia, ni memorizar fechas. Basta un paseo tranquilo por las ideas principales, en orden, explicando cada palabra rara cuando aparezca.

La historia que sigue es breve y sencilla a propósito. Dejaremos fuera muchos nombres y muchos detalles. Nos quedaremos con el hilo: qué problema tenía cada época, qué idea lo desbloqueó y qué problema nuevo apareció después. Al final del capítulo, el Transformer y los modelos de lenguaje de hoy ya no parecerán magia, sino el último paso —de momento— de una cadena larga.

## 1958: el perceptrón, una neurona de juguete

Todo empieza, para nosotros, en 1958, con una idea llamada **perceptrón**.

Imagina una neurona muy simplificada, como las de nuestro cerebro pero reducida a lo mínimo. Esa neurona recibe varias señales de entrada. Cada señal tiene un peso, es decir, una importancia: unas cuentan mucho y otras cuentan poco. La neurona suma las señales multiplicadas por su peso y, si el total supera un cierto umbral, se activa; si no, se queda apagada.

Es como decidir si sales con paraguas. Miras varias señales: el cielo está gris (pesa mucho), la previsión dice lluvia (pesa mucho), ayer llovió (pesa poco). Sumas, y si pasas del umbral, coges el paraguas.

Lo importante del perceptrón no era la suma, sino el aprendizaje: si la neurona se equivocaba, se podían ajustar los pesos un poco para equivocarse menos la próxima vez. Repetido muchas veces, ese ajuste convertía una máquina tonta en una máquina que clasifica: esto sí, esto no.

Hubo entusiasmo. Se pensó que, juntando muchas neuronas así, pronto tendríamos máquinas que vieran, hablaran y pensaran. Pero el perceptrón solo, con una única capa de neuronas, tenía un límite serio: había problemas sencillos que no podía resolver ni con todo el ajuste del mundo. Un ejemplo famoso es el «o exclusivo»: activar la salida cuando las dos entradas son distintas, pero no cuando son iguales. Para una sola capa, eso es imposible, como intentar separar con una sola línea recta unos puntos que necesitan una curva.

## El invierno: cuando el entusiasmo se congela

Cuando se vio ese límite, y cuando las promesas no se cumplieron al ritmo esperado, llegó lo que se conoce como el **invierno de la inteligencia artificial**: una época larga en la que el dinero para investigar se secó, muchos equipos se deshicieron y el tema dejó de estar de moda.

No fue un solo invierno, sino más bien varias temporadas frías, con algún deshielo en medio. La lección de esos años es útil para nuestro proyecto: en este campo, las promesas exageradas se pagan. Por eso en este libro las estimaciones se llaman estimaciones y los resultados se cuentan solo cuando se miden.

Mientras tanto, en silencio, algunos investigadores siguieron trabajando en la idea clave que faltaba: poner varias capas de neuronas, una detrás de otra.

## Redes multicapa: capas que aprenden juntas

Una **red neuronal** es un conjunto de neuronas artificiales conectadas entre sí. En una red **multicapa**, las neuronas se organizan en pisos: la primera capa recibe los datos, la segunda trabaja con lo que calculó la primera, la tercera con lo de la segunda, y así hasta la salida.

¿Por qué ayuda tener pisos? Porque cada capa puede aprender algo distinto. Piensa en reconocer una cara en una foto. La primera capa detecta bordes: líneas claras y oscuras. La siguiente combina bordes en formas: un ojo, una nariz. La siguiente combina formas en una cara. Ninguna capa hace todo el trabajo; cada una prepara el terreno para la siguiente.

El problema era entrenar eso: si la red se equivoca al final, ¿qué pesos hay que corregir en cada capa, y cuánto? La solución que se popularizó en los años ochenta se llama **retropropagación**. La idea, en lenguaje llano, es repartir la culpa del error hacia atrás: se mide cuánto se ha equivocado la salida, y ese error se reparte entre las capas anteriores según cuánto contribuyó cada neurona al fallo. Luego cada peso se ajusta un poquito en la dirección que reduce el error.

Es como corregir una receta entre varias personas. Si el guiso sale soso, no se cambia todo a la vez: se prueba, se ajusta la sal un poco, se vuelve a probar. La retropropagación es la manera ordenada de decidir qué ajustar y cuánto, en una red con miles o millones de pesos.

Con capas y retropropagación, el límite del perceptrón quedó atrás. El «o exclusivo» y problemas mucho más difíciles se volvieron posibles. Pero aún faltaban dos ingredientes para el salto grande.

## Datos y GPU: los dos ingredientes que faltaban

El primer ingrediente eran los **datos**. Una red aprende de ejemplos, y para aprender cosas complicadas necesita ejemplos en cantidades enormes. Durante años, reunir millones de fotos etiquetadas o millones de textos era caro y lento. Con internet, eso cambió: de pronto había bibliotecas enteras de texto, imágenes y sonido al alcance de un programa.

El segundo ingrediente era la potencia de cálculo, y aquí entra la **GPU**. GPU son las siglas en inglés de «unidad de procesamiento gráfico»: la tarjeta gráfica de un ordenador, inventada para dibujar videojuegos. Resulta que dibujar un juego exige hacer millones de cuentas pequeñas a la vez, todas parecidas. Y entrenar una red neuronal exige exactamente lo mismo: millones de multiplicaciones y sumas en paralelo.

La comparación con la cocina ayuda: un procesador normal, la CPU, es como un cocinero muy listo que hace una cosa cada vez, pero muy bien. Una GPU es como tener mil ayudantes sencillos cortando verdura a la vez. Para ciertas tareas, mil manos sencillas ganan al cocinero genial.

Cuando se juntaron redes multicapa, datos abundantes y GPU potentes, el campo despegó. Las redes empezaron a reconocer imágenes, a transcribir voz y a traducir idiomas mejor que los métodos anteriores. A esa etapa se la llamó **aprendizaje profundo**, porque las redes se hicieron profundas: muchas capas, una sobre otra.

Nuestro ROOT es heredero directo de esa receta: 12 capas, miles de millones de piezas de texto para aprender y una GPU prestada para entrenar. La diferencia es la escala, no la idea.

## Embeddings: palabras convertidas en números con significado

Para trabajar con texto hacía falta resolver un problema previo: un ordenador no entiende palabras, solo números. ¿Cómo se convierte «gato» en números sin perder su significado?

La respuesta son los **embeddings**, que podríamos traducir como «representaciones» o «incrustaciones». Un embedding es una lista de números que representa una palabra —o un trozo de palabra— de tal manera que las palabras con significado parecido tienen listas parecidas.

Imagina un mapa enorme donde cada palabra es un punto. «Gato» y «perro» estarían cerca, porque ambos son animales domésticos. «Gato» y «tornillo» estarían lejos. Nadie dibuja ese mapa a mano: la red lo aprende sola, a fuerza de ver qué palabras aparecen en contextos parecidos. Si «gato» y «perro» suelen aparecer junto a «comida», «veterinario» y «casa», sus puntos acaban vecinos.

Esto fue un cambio profundo. Antes, para una máquina, «gato» y «perro» eran símbolos sin relación, como dos fichas distintas en una caja. Con los embeddings, el significado se vuelve geometría: cercanía, distancia, dirección. Y sobre esa geometría la red puede calcular.

En ROOT, cada una de las 32.768 piezas de su vocabulario tendrá su propia lista de números aprendida. Cuando el modelo lea, lo primero que hará será convertir cada pieza en su lista, y a partir de ahí, todo será cálculo.

## 2017: el Transformer y la atención

En 2017, un equipo de investigadores publicó un artículo con un título atrevido: *«Attention is all you need»*, que significa «La atención es todo lo que necesitas». En él presentaban una arquitectura nueva llamada **Transformer**. Una arquitectura, en este contexto, es el plano del edificio: cómo se organizan las piezas de la red.

La idea central es la **atención**. Hasta entonces, para leer una frase, las redes solían procesarla palabra a palabra, en orden, como quien lee con el dedo y solo recuerda lo último. Eso funcionaba mal con frases largas: al llegar al final, el principio se había difuminado.

La atención cambia el enfoque. Al procesar cada palabra, el modelo puede «mirar» todas las demás palabras de la frase y decidir cuáles son importantes para entender esta. Es como leer una frase con la vista libre: tus ojos saltan de «el banco» a «del río» para saber que no hablamos de dinero, sin necesidad de leer todo lo de en medio con la misma intensidad.

Esa capacidad de mirar a distancia, y de hacerlo para todas las palabras a la vez en paralelo, tuvo dos consecuencias enormes:

- El modelo entiende mejor el contexto, incluso cuando las palabras clave están lejos.
- El entrenamiento se puede repartir muy bien entre los mil ayudantes de la GPU, porque muchas cuentas se hacen a la vez.

El Transformer se convirtió en la base de casi todo lo que vino después en lenguaje. ROOT también es un Transformer: sus 12 capas son 12 pisos de este tipo de arquitectura. En capítulos posteriores abriremos ese plano pieza a pieza, con el explorador del aula delante.

## GPT: predecir la siguiente palabra, a lo grande

Poco después llegó la familia **GPT**. Las siglas vienen del inglés y significan, en esencia, «transformador preentrenado que genera texto». Quedémonos con la idea, no con las siglas.

La receta de GPT es sorprendentemente simple de enunciar: toma un Transformer, dale una cantidad enorme de texto y entrénalo para una única tarea: **predecir la siguiente pieza de texto**. Le enseñas el principio de una frase y tiene que adivinar cómo sigue. Se equivoca, se le corrige un poco, y a la siguiente. Millones y millones de veces.

Lo asombroso es lo que emerge de esa tarea tan simple. Para predecir bien la siguiente palabra, el modelo se ve obligado a aprender gramática, vocabulario, hechos del mundo, estilos de escritura y hasta cierta lógica. Nadie le da clases de gramática: la gramática es el precio que tiene que pagar para acertar la siguiente palabra.

Es como aprender un idioma viviendo en el país, sin libro de reglas: a fuerza de escuchar y anticipar lo que el otro va a decir, acabas hablando. El siguiente capítulo se dedica entero a esta idea, porque es el corazón de todo.

## La escala: más grande, más capaz (y más caro)

Pronto se descubrió algo que cambió la industria: si haces el modelo más grande, le das más texto y lo entrenas más tiempo, mejora de forma bastante predecible. A esto se le llama **escala**. No es magia: es como una manguera. Si ensanchas la manguera y aumentas la presión, sale más agua. Con los modelos, más parámetros, más datos y más cálculo suelen dar mejor predicción.

La escala trajo modelos capaces de conversar, programar y razonar de maneras que sorprendieron incluso a sus creadores. Pero también trajo un problema: entrenar esos modelos gigantes cuesta cantidades enormes de dinero y de energía, y solo unas pocas empresas pueden pagarlo.

Aquí es donde nuestro proyecto toma otro camino. ROOT no compite en escala. ROOT apuesta por lo contrario: un modelo pequeño, entrenado con recursos gratuitos, que quepa en un servidor modesto. La pregunta que nos hacemos no es «¿cuánto podemos escalar?», sino «¿cuánto se puede aprender y construir en pequeño, entendiendo cada pieza?».

## Modelos abiertos: compartir el plano y los pesos

En paralelo a los modelos gigantes y cerrados, creció otra corriente: los **modelos abiertos**. En ellos, sus creadores publican el código y también los **pesos**, que son los números aprendidos durante el entrenamiento —el «cerebro» ya entrenado, por así decirlo—. Con los pesos publicados, cualquiera puede descargar el modelo, ejecutarlo en su máquina, estudiarlo y adaptarlo.

Esto importa por dos razones. La primera es práctica: no dependes de que una empresa te deje usar su modelo ni de pagar por cada respuesta. La segunda es educativa: puedes mirar dentro, que es justo lo que hace este libro con ROOT, cuyo código es público en github.com/jpecinagithub/modelo-root.

ROOT nace en ese espíritu abierto, aunque a su escala humilde: código público, aula pública y un diario de construcción público. Lo que aprendamos, incluidos los tropiezos, quedará a la vista.

## El hilo completo, en una tabla

Si tuvieras que quedarte con una sola imagen de este capítulo, que sea esta cadena:

| Época | Idea clave | Qué desbloqueó |
|---|---|---|
| 1958 | Perceptrón | Una neurona que aprende ajustando pesos |
| Años fríos | Invierno de la IA | Lección: las promesas exageradas se pagan |
| Años ochenta | Capas + retropropagación | Redes que resuelven problemas complejos |
| Años 2010 | Datos + GPU | Aprendizaje profundo a gran escala |
| Años 2010 | Embeddings | Palabras como puntos en un mapa de significado |
| 2017 | Transformer y atención | Leer mirando todo el contexto a la vez |
| Después | GPT | Aprender prediciendo la siguiente pieza |
| Después | Escala | Modelos enormes, capaces y caros |
| En paralelo | Modelos abiertos | Código y pesos para que cualquiera construya |

ROOT se sienta al final de esa cadena, pero con una decisión propia: usar las ideas de la época de la escala —Transformer, predicción de la siguiente pieza, embeddings— en tamaño pequeño y con recursos gratuitos, para que el proceso entero quepa en un libro y en un aula que cualquiera puede abrir.

Ahora que sabemos de dónde venimos, toca la pregunta central: ¿qué es, exactamente, un modelo de lenguaje?
