# Capítulo 12. Cuantización: adelgazar el modelo sin que pierda la cabeza

## El problema: un modelo recién entrenado pesa mucho

El entrenamiento de ROOT ya terminó: el 29 de diciembre de 2026 llegó al paso 11.444 de 11.444, con 2.999.975.936 tokens y una validación final de 3,1707 en español y 3,1062 en inglés. Ahora sí hay un *checkpoint* final real —esa copia de seguridad del aprendizaje— respaldado fuera de Kaggle, listo para convertir.

Entonces intentas abrirlo en un ordenador normal. Y descubres el problema.

El Modelo ROOT tiene 144.988.032 parámetros. Recuerda: un parámetro es, en esencia, un número ajustable. Un numerito que el entrenamiento ha ido moviendo poco a poco hasta que el conjunto empezó a escribir con sentido. Casi 145 millones de numeritos.

¿Y cuánto ocupa cada numerito? Depende de cómo lo guardes. Si lo guardas con mucha precisión, como quien anota un precio con diez decimales, cada número ocupa más espacio. Si lo guardas con menos precisión, ocupa menos.

Aquí está la cuenta sencilla. En el formato habitual de entrenamiento, cada parámetro se guarda usando 2 bytes. Un byte es la unidad mínima práctica con la que medimos ficheros: una letra sencilla ocupa más o menos eso. Dos bytes por parámetro, multiplicado por casi 145 millones de parámetros, da unos 290 megabytes. Casi 300 MB.

El primero es la memoria de trabajo, la RAM. Para usar el modelo no basta con tener el fichero en el disco: hay que cargarlo en memoria y, además, dejar sitio para los cálculos temporales que hace mientras escribe. Todo eso suma.

El segundo problema es la velocidad. Cada vez que el modelo genera una palabra —mejor dicho, un *token*, un trocito de texto—, tiene que recorrer prácticamente todos sus parámetros. Si cada parámetro es grande y pesado, ese recorrido tarda más. En un servidor sin tarjeta gráfica potente, como el del capítulo siguiente, eso se nota muchísimo.

La solución tiene un nombre que asusta un poco: **cuantización**. Pero la idea es de lo más cotidiana.

## La idea: redondear precios

Piensa en cómo apuntas los precios en una libreta.

Si vas al mercado y quieres recordar cuánto costaba cada cosa, podrías anotar: 3,472918 euros. Con seis decimales. Muy preciso. Pero ¿de verdad necesitas seis decimales? Para acordarte de si algo era caro o barato, te basta con anotar 3,47. Incluso 3,5 te serviría casi siempre.

Con los parámetros del modelo pasa algo parecido. Durante el entrenamiento sí hace falta mucha precisión, porque los ajustes son minúsculos: mover un parámetro una pizca puede importar cuando se repite millones de veces. Pero una vez entrenado, cuando el modelo ya solo tiene que *usar* lo aprendido para escribir, esa precisión extrema ya no es imprescindible.

Cuantizar es, en pocas palabras, **guardar cada número con menos decimales**.

No es tirar información a lo loco. Es redondear con cabeza. Como quien pasa de anotar precios con seis decimales a anotarlos con dos: pierdes un pelín de exactitud, pero la libreta se vuelve mucho más ligera y rápida de consultar.

## Los niveles de redondeo: Q8, Q4 y compañía

En el mundo de los modelos pequeños hay una forma muy extendida de nombrar estos niveles de redondeo: con la letra Q seguida de un número.

- **Q8** significa, a grandes rasgos, guardar cada parámetro usando 8 bits. Un bit es la unidad más pequeña de información: un interruptor que puede estar encendido o apagado. Ocho bits forman un byte. Es decir, en Q8 cada parámetro ocupa aproximadamente 1 byte, la mitad que en el formato de entrenamiento.
- **Q4** significa guardar cada parámetro usando, de media, unos 4 bits. Es decir, medio byte. La cuarta parte del tamaño original.

Hagamos las cuentas para ROOT. Al principio fueron estimaciones calculadas a partir del número de parámetros; el 29 de diciembre de 2026 Jon autorizó abrir el *checkpoint* final y convertirlo a GGUF, y ya hay tamaño real medido: el fichero Q8_0 ocupa 155.297.280 bytes, con 110 tensores, del paso 11.444. La estimación de unos 154 MB se quedó muy cerca.

| Formato | Bytes por parámetro (aprox.) | Tamaño estimado de ROOT |
|---|---|---|
| Entrenamiento (precisión alta) | 2 | ~290 MB |
| Q8_0 | 1 | ~154 MB |
| Q4_K_M | 0,5 | ~90-100 MB estimados, pero imposible en ROOT: su dimensión 896 no es múltiplo de 256 |

¿Por qué Q8 da unos 154 MB y no exactamente 145? Porque el fichero no contiene solo los parámetros: también guarda información sobre la arquitectura —cuántas capas tiene, cómo se llama cada pieza— y algunos datos que se mantienen con más precisión por seguridad. Lo mismo explica que Q4 no sea exactamente la mitad de Q8.

## ¿Se pierde calidad al redondear?

Sí. Un poco. Sería deshonesto decir lo contrario.

Al redondear cada número, el modelo ya no es exactamente el mismo que salió del entrenamiento. Es una copia ligeramente borrosa, como una fotocopia de una fotocopia. La pregunta importante no es si se pierde algo, sino cuánto, y si merece la pena.

La experiencia acumulada con modelos de todos los tamaños dice algo muy tranquilizador:

- En **Q8**, la pérdida es tan pequeña que en la práctica resulta casi imposible de notar. El modelo escribe prácticamente igual.
- En **Q4**, la pérdida es pequeña pero ya puede notarse en los casos delicados: una frase que se tuerce un poco antes, una respuesta algo menos fina. Aun así, sigue siendo perfectamente usable.

A cambio, la ganancia es enorme: el fichero ocupa la mitad o la cuarta parte, se carga antes, cabe en memorias pequeñas y, sobre todo, **escribe mucho más rápido** en un procesador normal.

Para ROOT, la conversión real eligió Q8_0 como versión fiel y tranquila. La versión ligera Q4_K_M resultó imposible: los bloques de ese formato exigen dimensiones múltiplo de 256, y la dimensión de ROOT es 896, que no lo es. Es una lección bonita de este proyecto: una decisión de arquitectura tomada al principio —896— cierra una puerta de cuantización al final. No pasa nada grave: el Q8_0 real ocupa 155.297.280 bytes, casi sin pérdida, y en el servidor la diferencia de tamaño es irrelevante.

## GGUF: la caja donde viaja el modelo

Un modelo cuantizado necesita un formato de fichero, una caja donde guardarlo todo junto y ordenado. En el ecosistema de modelos que funcionan en ordenadores normales, la caja estándar se llama **GGUF**.

Piensa en GGUF como en una maleta bien hecha. Dentro va:

- Los parámetros ya cuantizados, ordenados por capas.
- La descripción de la arquitectura: 12 capas, contexto de 1.024 tokens, vocabulario de 32.768 piezas.
- El tokenizador, es decir, la tabla que convierte texto en tokens y tokens en texto. Sin él, el modelo sería como un músico sin partitura: sabría tocar, pero no sabría qué notas le estás pidiendo.
- Algunos datos de configuración para quien lo vaya a ejecutar.

Todo en un solo fichero. Lo copias a otro ordenador y funciona. No hay que instalar diez cosas ni reconstruir nada. Esa sencillez es una de las razones por las que GGUF se ha vuelto tan popular para modelos pequeños y medianos.

## Del *checkpoint* final a GGUF: el cambio de caja

Durante el entrenamiento, un modelo se guarda en *checkpoints*: copias con sus tablas de números —los *tensores*— y la información necesaria para reanudar o inspeccionar el aprendizaje. En el ecosistema habitual también verás el formato **safetensors**, cuyo nombre viene de *safe* —seguro— y *tensors* —tensores—: seguro de abrir, rápido de cargar y pensado para no ejecutar código escondido, que era un problema de formatos antiguos.

Pero un *checkpoint* de entrenamiento está pensado para entrenar y para tarjetas gráficas. Para servir el modelo en un procesador normal, hay que convertirlo a GGUF. En ROOT esa conversión ya está hecha: partió del *checkpoint* final real del paso 11.444, respaldado fuera de Kaggle, tras la autorización expresa de Jon el 29 de diciembre de 2026 para abrirlo.

El proceso, simplificado, es este:

1. Se toma el *checkpoint* final.
2. Una herramienta de conversión lee cada tabla de números.
3. Aplica el redondeo elegido: en ROOT, Q8_0, porque Q4_K_M no cabe en su dimensión 896.
4. Escribe el fichero GGUF con todo empaquetado.

Es un paso mecánico que no requiere entrenar nada de nuevo. Como pasar una grabación de un formato de estudio a un MP3 para escucharla en el coche: la música es la misma, cambia el envase y el peso.

Aquí hubo además una lección de seguridad que merece contarse. Un *checkpoint* de PyTorch, en general, puede esconder código que se ejecutaría al cargarlo con las herramientas habituales. Por eso la conversión no se hizo a la ligera: Jon autorizó expresamente abrir el *checkpoint* final de ROOT, y se leyó con un lector propio de lista blanca que solo acepta los tensores y rechaza cualquier otra cosa; no se ejecutó nada del fichero. Después, la conversión se verificó contra una pasada independiente con los mismos pesos: los cinco tokens más probables coincidieron. Abrir ficheros con cuidado y comprobar el resultado: dos hábitos que valen para cualquier proyecto.

## llama.cpp: el reproductor

Un fichero GGUF por sí solo no hace nada, igual que un MP3 no suena sin un reproductor. El reproductor más conocido para estos modelos se llama **llama.cpp**.

El nombre tiene su historia: nació para ejecutar en ordenadores normales una familia de modelos llamada LLaMA, y el «.cpp» indica el lenguaje en el que está escrito, C++, conocido por ser rápido y eficiente. Con el tiempo creció hasta soportar muchas arquitecturas, incluida la familia Transformer que usa ROOT.

Lo importante para ti no es el nombre, sino lo que hace:

- Carga el fichero GGUF en memoria.
- Recibe tu texto, lo convierte en tokens.
- Genera la continuación token a token, usando solo el procesador (la CPU), sin necesitar tarjeta gráfica.
- Te devuelve el texto a medida que lo produce, como si lo estuviera tecleando.

## Por qué todo esto permite usar la CPU

Juntemos las piezas.

Un modelo grande, sin cuantizar, necesita una tarjeta gráfica porque sus parámetros ocupan decenas de gigabytes y cada token exige recorrerlos todos. La tarjeta gráfica es, en esencia, una máquina de hacer muchísimas cuentas sencillas a la vez y de mover datos muy deprisa.

ROOT juega en otra liga:

- Es pequeño: casi 145 millones de parámetros, no miles de millones.
- Cuantizado en Q8_0, su fichero real ocupa 155.297.280 bytes; Q4_K_M es imposible porque su dimensión 896 no es múltiplo de 256.
- Su memoria de trabajo medida tras generar fue de unos 216 MiB de RAM del servicio de inferencia.
- Su contexto es de 1.024 tokens, suficiente para conversar y aprender, sin disparar los cálculos.

Con esos números, un procesador normal de servidor puede recorrer el modelo entero muchas veces por segundo. La estimación previa era de 25 a 80 tokens por segundo; la medida real, a través del chat público en el servidor de Jon, fue mejor: 105,7 tokens por segundo en español y 109,2 en inglés. En el capítulo siguiente hablaremos de ese servidor.

Y eso, para un proyecto que quiere ser una raíz —un fundamento para aprender—, es exactamente lo que buscamos: que un modelo así pueda funcionar en hardware corriente, sin pedir permiso a nadie ni pagar una factura mensual.

En el próximo capítulo veremos dónde vive el aula y dónde quedó desplegado ROOT: un servidor gratuito en la nube, compartido con otros servicios, usando solo el procesador.
