# Capítulo 14. El aula interactiva: el libro que se puede tocar

## Por qué un aula, además de un libro

Hay cosas que se entienden leyéndolas. Y hay cosas que solo se entienden tocándolas.

Puedes leer diez veces qué hace un tokenizador, pero el momento en que escribes tu nombre y ves cómo se parte en trocitos, algo hace clic. Puedes leer cómo aprende una neurona, pero cuando mueves tú mismo los controles y ves cómo se equivoca y se corrige, el concepto se te queda grabado.

Por eso el Modelo ROOT no es solo este libro. Es también una aplicación web gratuita, el **aula interactiva**, que vive en:

**https://jpecina.duckdns.org/root/**

Piensa en ella como la compañera práctica del libro. El libro explica; el aula deja probar. El libro cuenta la historia en orden; el aula te permite saltar, experimentar y equivocarte sin romper nada.

En este capítulo hacemos un recorrido completo por sus piezas, para que sepas qué hay, para qué sirve cada cosa y cómo combinar libro y aula en tu aprendizaje.

## La cabina: ver el proceso, no solo el resultado

La primera pieza es la **cabina**. El nombre viene de la cabina de un avión o de la sala de control de una fábrica: el sitio desde el que se vigila que todo funciona.

En la cabina puedes ver el estado del proyecto de un vistazo:

- En qué fase está la construcción del modelo. Hoy esa fase dice que el entrenamiento terminó el 29 de diciembre de 2026.
- Los datos clave de la arquitectura: 144.988.032 parámetros, 12 capas, contexto de 1.024 tokens, vocabulario de 32.768 piezas.
- La curva real del entrenamiento, ya publicada con 115 puntos: cuánto error cometía el modelo —la famosa *pérdida*— y cómo fue bajando sesión a sesión hasta el paso 11.444 de 11.444, con 2.999.975.936 tokens y validación final ES 3,1707 / EN 3,1062. Su mejor pérdida combinada fue 3,1382.
- El *checkpoint* final, esa copia del aprendizaje ya terminado, respaldado fuera de Kaggle.

La idea de fondo es que el proceso sea visible. Nada de caja negra que un día escupe un modelo terminado. Cuando el entrenamiento estaba en cola o una sesión se cortaba, la cabina lo contaba; ahora cuenta también el final, con la curva completa a la vista.

## Siete lecciones en bloques

El corazón educativo del aula son **siete lecciones**, organizadas en bloques cortos y autocontenidos. Cada bloque trata una idea, la explica con un ejemplo y te propone algo que hacer antes de pasar al siguiente.

El recorrido sigue, a grandes rasgos, el mismo camino que este libro:

1. **Qué es un modelo de lenguaje**, sin dar nada por sabido.
2. **Tokens y tokenizador**: cómo el texto se convierte en números.
3. **La neurona y el perceptrón**: la pieza mínima que aprende, y su límite famoso con el problema XOR.
4. **Cómo se aprende**: el error, la pérdida y el descenso de gradiente, bajar la montaña a tientas.
5. **La atención y el Transformer**: cómo el modelo decide a qué palabras hacer caso.
6. **El entrenamiento completo**: datos, sesiones, checkpoints y paciencia.
7. **Cuantización y despliegue**: adelgazar el modelo y ponerlo a vivir en un servidor modesto.

## Predice antes de ver

Aquí hay una decisión pedagógica que quiero destacar, porque marca la diferencia entre mirar y aprender.

En varios puntos del aula, antes de mostrarte un resultado, te pide que **predigas** qué va a pasar.

- Antes de tokenizar una frase rara, ¿en cuántos trozos crees que se partirá?
- Antes de entrenar el perceptrón con XOR, ¿crees que lo conseguirá?
- Antes de ver la curva de pérdida, ¿bajará rápido, despacio, se estancará?

No hay nota ni castigo por fallar. Al contrario: fallar la predicción es lo más instructivo que puede pasarte, porque te obliga a preguntarte por qué pensabas otra cosa. Es el método que usan los buenos profesores de ciencias: primero comprométete con una respuesta, luego mira la realidad.

Si aciertas, refuerzas tu intuición. Si fallas, aprendes algo que no sabías que no sabías. En ambos casos sales ganando, y la lección se te queda mucho mejor que si simplemente hubieras leído el resultado.

## El probador de tokenizador

El **probador de tokenizador** es probablemente la pieza que más vas a usar, porque es inmediata y un poco adictiva.

Escribes cualquier texto —tu nombre, una frase en español, una en inglés, un número largo, un emoji— y el aula te muestra al instante:

- En qué tokens se parte.
- Cuántos tokens son en total.
- El número que identifica a cada token dentro del vocabulario de 32.768 piezas.

Prueba con cosas como estas y observa:

- Una palabra común en español frente a una rara.
- La misma frase con y sin acentos.
- Un número de teléfono o una fecha.
- Texto en inglés, que suele partirse en trozos más eficientes, porque el modelo se entrenó con una mezcla donde el inglés pesa mucho: recuerda, 55 % inglés, 35 % español y 10 % matemáticas, sin código.

El probador incluye además **traducción automática entre español e inglés**, para que puedas comparar cómo se parte la misma idea en los dos idiomas. Usa MyMemory como servicio principal y Google *gtx* como reserva. Y aquí va la nota de privacidad, en lenguaje llano: si usas esa traducción, el texto que quieras traducir se envía a ese servicio externo gratuito solo para traducirlo al otro idioma; la tokenización ocurre en tu navegador y el aula no te pide cuentas. Si prefieres no enviar nada fuera, escribe tú mismo la versión en el otro idioma y tokenízala igual.

## El explorador de arquitectura

Si el tokenizador es la puerta de entrada, el **explorador de arquitectura** es el plano del edificio.

En él puedes recorrer las piezas del Modelo ROOT y ver cómo encajan:

- La tabla de *embeddings*, donde cada token se convierte en una lista de números que representa su significado aprendido.
- Las 12 capas del Transformer, una tras otra, refinando la información.
- El mecanismo de atención dentro de cada capa, que decide qué tokens se miran entre sí.
- La salida final, que convierte todo eso en una probabilidad para cada posible token siguiente.

No necesitas entender cada detalle matemático. La idea es que puedas señalar con el dedo y decir: «esto entra por aquí, pasa por estas capas y sale por allá». Cuando luego leas en el libro la explicación de la atención, tendrás una imagen mental donde colgarla.

## El laboratorio por checkpoint

Un *checkpoint* es una foto del modelo en un momento del entrenamiento. El **laboratorio por checkpoint** te permite comparar esas fotos entre sí.

La idea es sencilla y muy reveladora: el mismo comienzo de frase, completado por el modelo en distintas etapas de su aprendizaje.

- Con un checkpoint temprano, cabría esperar casi un balbuceo.
- Con uno intermedio, empezarían a aparecer palabras reales y algo de gramática.
- Con el checkpoint final, el texto debería ser más coherente, aunque con los límites propios de un modelo de este tamaño.

El *checkpoint* final ya existe y está respaldado fuera de Kaggle. El laboratorio forma parte del aula viva; lo que este libro no hace es inventar salidas de checkpoints que no consten medidas. Cuando una comparación esté conectada y etiquetada con su paso y sus pérdidas, podrás jugar con ella sin necesidad de entrenar nada por tu cuenta.

## Simulaciones: perceptrón, XOR y descenso de gradiente

Tres simulaciones clásicas completan la parte práctica, y son las que más recomiendo si vienes de cero.

**El perceptrón.** Es la neurona artificial más sencilla: recibe unas entradas, las pondera y decide. En la simulación puedes entrenarlo para separar puntos de dos colores en un plano y ver cómo la línea de separación se va colocando sola, error a error.

**El problema XOR.** Es el contraejemplo histórico: una tarea tan simple de enunciar que un perceptrón solo no puede resolverla, por mucho que entrene. Verlo fracasar en directo, y entender por qué hacen falta capas, es entender la razón de ser de las redes profundas. ROOT tiene 12 capas por algo.

**El descenso de gradiente.** Imagina bajar una montaña con los ojos vendados, palpando la pendiente con los pies y dando pasitos cuesta abajo. Así aprende el modelo: mide el error, calcula hacia dónde bajar y ajusta sus parámetros un poco. En la simulación puedes cambiar el tamaño del paso y comprobar qué pasa si es demasiado pequeño —no llegas nunca— o demasiado grande —saltas de un lado a otro sin asentarte—.

Estas tres piezas son pequeñas, pero contienen las ideas madre de todo lo demás. Si las entiendes tocándolas, el resto del libro se vuelve mucho más fácil.

## El chat

Y, por supuesto, está el **chat**: la ventana para hablar con ROOT. El modelo está entrenado y desplegado; el despliegue GGUF en Oracle y la apertura del chat fueron autorizados por Jon el 29 de diciembre de 2026 y quedaron completados ese mismo día.

Su funcionamiento es el que ya conoces del capítulo anterior: escribes, tu petición entra en la cola de un usuario si hay alguien delante, y la respuesta aparece token a token, a unos 118 tokens por segundo en español e inglés según la medida real a través del chat público. La cabecera lo etiqueta como modelo base: 2.999.975.936 tokens, ES 3,17 / EN 3,11, continúa texto y no está ajustado a instrucciones; sus primeras respuestas fueron ensalada por un tokenizador equivocado —también el probador del aula usó unas horas el provisional— y coherentes tras la corrección del mismo día; así se cuentan, con el error incluido.

Conviene ajustar expectativas desde ya. ROOT es un modelo base bilingüe de 144.988.032 parámetros, entrenado con 2.999.975.936 tokens y **sin ajustar a instrucciones**: continúa texto y puede no obedecer. El chat debe etiquetarse con el paso 11.444 y las pérdidas de validación ES 3,1707 / EN 3,1062, para que sepas exactamente quién te responde. Es un modelo pequeño y honesto, pensado para aprender cómo funcionan estas cosas por dentro. No compite con los grandes modelos comerciales y no pretende hacerlo. Puede escribir texto razonable en español e inglés, cometer errores, inventar cosas con total seguridad de vez en cuando y perderse en tareas complejas. Todo eso, bien mirado, también es material de aprendizaje: ver dónde se rompe un modelo pequeño enseña muchísimo sobre cómo funcionan los grandes.

Cuando el chat se abra, será ROOT de verdad: ni un modelo ajeno disfrazado, ni un asistente fingido. Sus respuestas reales y su velocidad medida quedarán para una actualización menor, cuando existan.

## El diario de elaboración

El aula incluye también un **diario de elaboración**: el registro fechado de cómo se ha ido construyendo el proyecto, con 20 entradas en español e inglés.

Decisiones tomadas y por qué. Problemas encontrados. Esperas, colas, cambios de plan y, al final, el cierre del entrenamiento el 29 de diciembre de 2026. Lo que en un proyecto comercial se escondería, aquí se publica, porque el proceso es parte del contenido educativo.

El capítulo 16 de este libro es, en cierto modo, la versión narrada de ese diario. El aula lo mantiene vivo y actualizado, para que puedas seguir lo que ocurra después de que el libro se imprima.

## Tu progreso, en tu navegador y sin cuentas

El aula no te pide correo, ni contraseña, ni nombre. Tu progreso en las lecciones se guarda en tu propio navegador, en tu dispositivo. Si vuelves mañana con el mismo navegador, seguirás donde lo dejaste. Si cambias de dispositivo, empezarás de cero en ese aparato, porque no hay una cuenta central que te siga.

Es una decisión deliberada de privacidad y de sencillez. Para aprender no hace falta entregar tus datos a nadie. Y para el proyecto, no guardar datos de usuarios significa no tener que protegerlos, ni responder por ellos, ni convertir un aula gratuita en una base de datos de personas.

## Cómo usar libro y aula a la vez

Te propongo una forma de trabajar que suele dar buen resultado:

1. **Lee un capítulo del libro** con calma, sin prisas por entenderlo todo a la primera.
2. **Abre el aula** y haz la lección o la simulación correspondiente. Predice antes de ver, equivócate sin miedo.
3. **Vuelve al libro** y relee los párrafos que antes te sonaron a chino. Verás que ahora tienen dónde agarrarse.
4. **Anota tus dudas** en una libreta o en el móvil. Muchas se resuelven solas dos capítulos después; las que no, son preguntas excelentes para seguir investigando.

Si prefieres empezar por el aula y usar el libro como referencia, también funciona. Lo importante es alternar: leer, tocar, leer, tocar. La teoría sin práctica se olvida; la práctica sin teoría se convierte en pulsar botones.

Y si un día solo tienes cinco minutos, entra en el probador de tokenizador y parte tu nombre en trocitos. Aprender también puede ser un juego breve.

En el próximo capítulo daremos el paso más ambicioso: cómo montar tu propio modelo, paso a paso, con servicios gratuitos, siguiendo el mismo camino que ha seguido ROOT.
