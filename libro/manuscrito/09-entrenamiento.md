# Capítulo 9. El entrenamiento, paso a paso

## Qué significa entrenar, en una frase

Entrenar el Modelo ROOT significa enseñarle, a base de ejemplos, a adivinar qué token viene después en un texto.

Nada más que eso. Y nada menos que eso.

El modelo lee un trozo de texto, intenta predecir la pieza siguiente, se equivoca, se le corrige un poco y vuelve a intentarlo con otro trozo. Repetido miles de millones de veces, ese juego sencillo de «adivina lo que sigue» acaba produciendo algo sorprendente: un sistema que escribe en español y en inglés y que continúa frases con sentido. Ponerlo a responder en un chat fue el paso siguiente, completado el 29 de diciembre de 2026.

En este capítulo vamos a bajar a la cocina y mirar el proceso con calma. Sin fórmulas. Con números reales de ROOT y con comparaciones cotidianas.

Recuerda los datos de partida:

- ROOT tiene **144.988.032 parámetros**, repartidos en **12 capas**.
- Su vocabulario es de **32.768 tokens**.
- Su contexto es de **1.024 tokens**: eso es lo máximo que puede tener delante de los ojos de una vez.
- Se entrenó con un objetivo de **3.000 millones de tokens** y cerró el 29 de diciembre de 2026 con **2.999.975.936 tokens** procesados.
- La mezcla de textos es **55 % / 35 % / 10 %**, en español, inglés y matemáticas, con **cero código**, porque no encontramos una fuente de código con una licencia clara para usarla.

Todo lo demás en este capítulo sale de esos números.

## Una iteración no es una frase

La palabra clave del entrenamiento es **iteración**. Una iteración es un paso completo de aprendizaje: el modelo ve un montón de texto, hace sus predicciones, recibe la corrección y ajusta sus ruedecitas internas una vez.

Mucha gente imagina que una iteración es una frase. «El gato duerme en el sofá», corrección, siguiente frase. No es así, ni de lejos.

En ROOT, **cada iteración procesó 262.144 tokens**. Para hacerte una idea: si un token es, de media, algo menos que una palabra, una sola iteración contiene texto como para llenar varios libros cortos. No es una frase. Es una biblioteca pequeña, leída de golpe, en cada paso.

¿Por qué tanto texto de golpe? Por dos razones.

La primera es la velocidad. La GPU es la cocina con miles de ayudantes. Si le das una sola frase, casi todos los ayudantes se quedan mirando. Hay que darles trabajo a todos a la vez.

La segunda es la calidad de la corrección. Si corriges al alumno después de una sola frase, la corrección puede ser caprichosa: esa frase era rara, o muy fácil, o muy difícil. Si le corriges después de leer miles de frases, la corrección es más justa y más estable. Aprende la tendencia general, no la anécdota.

## Cuántas iteraciones hicieron falta

La cuenta es sencilla y conviene hacerla en voz alta:

3.000 millones de tokens divididos entre 262.144 tokens por iteración dan **11.444 iteraciones**.

Ese fue el tamaño del entrenamiento de ROOT: once mil cuatrocientas cuarenta y cuatro vueltas de aprendizaje. Ni cinco millones, ni cincuenta. Once mil correcciones grandes, cada una alimentada por un cuarto de millón de tokens.

Dicho de otro modo: el modelo no aprendió de un goteo infinito de frases sueltas. Aprendió en unos miles de pasos grandes y bien alimentados. Cada paso movió un poco sus 145 millones de ruedecitas. Al cabo de miles de pasos, las ruedecitas encontraron una posición en la que el modelo acierta mucho más que al principio.

Y la cuenta cerró de verdad: el 29 de diciembre de 2026, la cadena llegó al paso **11.444 de 11.444**, con **2.999.975.936 tokens** procesados. No es el plan redondeado; es el total real registrado.

## El lote: el montón que se lee de golpe

El montón de texto que el modelo procesa en cada iteración se llama **lote**, o *batch* en inglés.

Piensa en un profesor que corrige exámenes. Puede corregir uno y devolverlo, o puede reunir un montón, corregirlos todos y luego explicar a la clase los errores más comunes. El lote es ese montón.

En ROOT el lote total de cada iteración sumó 262.144 tokens. Pero hay un matiz práctico: ese montón completo no cabía de una sola vez en la memoria de las GPU T4 —la prueba de humo del capítulo anterior lo demostró quedándose sin memoria—. Hubo que partirlo en trozos más pequeños.

Aquí entra una técnica con nombre aparatoso y idea sencilla: la **acumulación de gradiente**.

## Acumulación de gradiente, en lenguaje llano

«Gradiente» es la palabra técnica para la corrección: cuánto hay que girar cada ruedecita y en qué dirección. No necesitas más definición que esa.

La acumulación funciona así. En vez de leer el montón entero de golpe, el modelo lo lee por partes:

1. Lee la primera parte y anota la corrección que correspondería.
2. Lee la segunda parte y suma su corrección a la anterior.
3. Sigue así con todas las partes.
4. Solo al final, con la corrección total acumulada, gira las ruedecitas una vez.

Es como hacer la compra en varios viajes porque no te cabe todo en el coche, pero pagar una sola vez al final con la cuenta completa. El resultado es el mismo que si hubieras traído todo de golpe: una corrección calculada sobre los 262.144 tokens enteros.

Gracias a este truco, el tamaño del lote lo decide el diseño del aprendizaje, no la memoria de la tarjeta prestada. Es otro ejemplo de la misma filosofía: adaptarnos a la cocina real sin renunciar a la receta.

En ROOT, los trozos fueron estos: cada micro-lote llevó **8 secuencias de 1.024 tokens**, y se acumularon **16 micro-lotes** antes de cada corrección. Como trabajaban dos GPU, la cuenta completa es 8 × 1.024 × 16 × 2 = **262.144 tokens por paso**. Ahí está, sin magia, el número de cada iteración.

## Dos GPU trabajando juntas

En Kaggle no tenemos una T4, tenemos dos. Y queremos que trabajen como un equipo, no como dos cocinas separadas haciendo platos distintos.

La técnica que las coordina se llama **DDP**, siglas de *Distributed Data Parallel*. El nombre asusta; la idea es de sentido común.

Cada GPU recibió una mitad distinta del lote. Cada una leyó su mitad y calculó su corrección. Después, las dos se pusieron de acuerdo: compartieron sus correcciones, las promediaron y ambas aplicaron exactamente el mismo ajuste. Así, las dos copias del modelo siguieron siendo idénticas, como dos gemelos que estudian el mismo temario y se cuentan lo que han aprendido al final de cada tema.

Si no se hubieran puesto de acuerdo, cada GPU habría acabado entrenando su propio modelo por su cuenta, y al final habríamos tenido dos modelos distintos y peores. El acuerdo en cada iteración es lo que convirtió dos tarjetas modestas en una sola máquina de entrenamiento.

## La velocidad de aprendizaje: cuánto girar las ruedecitas

En cada iteración, las ruedecitas se giran un poco. La pregunta es: ¿cuánto es «un poco»?

Eso lo decide un número llamado **velocidad de aprendizaje** o *learning rate*. Es, probablemente, el ajuste más delicado de todo el entrenamiento.

Imagina que buscas el punto más bajo de un valle con los ojos vendados, dando pasos y notando si el suelo baja o sube:

- Si los pasos son **demasiado grandes**, saltarás de una ladera a otra sin llegar nunca al fondo. El modelo no se estabiliza; la pérdida sube y baja como una pelota.
- Si los pasos son **demasiado pequeños**, bajarás muy despacio y quizá no llegues al fondo en las 11.444 iteraciones disponibles. Habrás gastado tus horas gratuitas sin aprender lo suficiente.
- Si los pasos son **los justos**, bajas con decisión al principio y con cuidado al final.

Por eso la velocidad de aprendizaje no es fija durante todo el entrenamiento. Cambia con el tiempo, siguiendo un plan.

## Calentamiento y coseno: el plan de pasos

El plan de ROOT tuvo dos fases, y ambas tienen nombres que conviene desmitificar.

La velocidad de aprendizaje máxima fue de **6e-4**, es decir, **0,0006**. Un número pequeño, como corresponde a girar ruedecitas sin romper nada.

La primera fase fue el **calentamiento**, o *warmup*. Duró las primeras **200 iteraciones**. Al principio, el modelo era un recién nacido: sus ruedecitas estaban en posiciones al azar y sus predicciones eran un desastre. Si en ese momento hubiéramos dado pasos grandes, el desastre se habría amplificado. Así que empezamos con pasos muy pequeños y los fuimos agrandando poco a poco, como quien calienta antes de correr: primero andar, luego trotar, luego correr.

La segunda fase siguió una curva llamada **coseno**. No hace falta saber trigonometría. Quédate con la forma: la velocidad de aprendizaje empezó alta, se mantuvo con energía durante la parte central del entrenamiento y fue bajando suavemente hasta el **10 % de su valor máximo** al final. No hasta cero: hasta una décima parte, para que los últimos pasos siguieran ajustando, pero con mucho cuidado.

Es el mismo gesto que aparcar un coche. Al principio avanzas con decisión. Cuando te acercas al sitio exacto, vas cada vez más despacio, con toques pequeños al volante, hasta quedarte justo en tu plaza. Los últimos ajustes finos son los que dejan el modelo bien colocado.

## La pérdida: el número que baja

Durante todo el entrenamiento hay un número que miramos como quien mira el termómetro: la **pérdida**, o *loss*.

La pérdida mide cuánto se equivoca el modelo al predecir el siguiente token. Si el modelo acierta mucho, la pérdida es baja. Si acierta poco, la pérdida es alta.

Al principio, con las ruedecitas al azar, la pérdida fue alta. El modelo no sabía nada: para él, cualquier token podía venir después de cualquier otro. A medida que entrenó, la pérdida fue bajando. Esa bajada es la señal visible de que estaba aprendiendo, y más abajo verás sus cifras reales, examen a examen.

Conviene decir también lo que la pérdida **no** es. No es una nota de examen sobre el mundo. No mide si el modelo dice la verdad, ni si es listo, ni si es útil. Solo mide si predice bien el texto que se parece al texto de entrenamiento. Un modelo puede tener una pérdida estupenda y seguir inventándose datos, como veremos en el capítulo del chatbot. La pérdida es el termómetro del aprendizaje, no el certificado de sabiduría.

## Los exámenes: validación cada 100 iteraciones

Si solo miráramos la pérdida sobre los textos de entrenamiento, podríamos engañarnos. Un alumno puede memorizar las respuestas de los ejercicios que ya ha visto sin haber entendido nada. En los modelos pasa algo parecido: se llama **sobreajuste**.

Para evitar ese autoengaño, reservamos una parte de los textos que el modelo **nunca ve durante el entrenamiento**. Son los textos de validación: el examen con preguntas nuevas.

En ROOT, el examen se hizo **cada 100 iteraciones**. Con 11.444 iteraciones totales, la curva de validación final reunió **115 puntos**: esa es la curva real que se muestra en el aula y en la figura de este capítulo.

Y hay un detalle importante para un modelo bilingüe: la validación se hizo **en español y en inglés por separado**. No basta con una nota media. Queremos saber si el modelo aprende bien en los dos idiomas o si uno se queda atrás. Si el español mejora y el inglés se estanca, la nota media podría disimular el problema. Con dos notas separadas, el problema se ve.

Es como llevar a un niño bilingüe a dos exámenes distintos, uno en cada lengua, en vez de mezclar las preguntas y dar una sola nota.

## Los checkpoints: guardar la partida

Recuerda que en Kaggle trabajamos por turnos, con una cuota de unas 30 horas semanales y sesiones largas con límite propio de 9,5 horas. El entrenamiento completo no cabía en una sola sesión. Hubo que parar y seguir, relevo a relevo.

Para eso sirvieron los **checkpoints**: fotos completas del estado del entrenamiento, guardadas en disco.

En ROOT, cada checkpoint se guardó de forma **atómica**. La palabra suena a física, pero la idea es doméstica: la foto se escribe entera o no se escribe; nunca queda una foto a medias que luego no se pueda usar. Es como guardar una partida en un videojuego sin riesgo de corromperla si se va la luz justo en ese momento.

La foto no guardaba solo el modelo. Guardaba todo lo necesario para reanudar exactamente donde íbamos:

- Las posiciones de los 144.988.032 parámetros.
- El estado interno del optimizador, que es la herramienta que decide cómo girar las ruedecitas. Tiene su propia memoria de los pasos anteriores, y perderla sería como perder el hilo.
- El número de iteración por el que íbamos.
- La posición exacta dentro de los datos, para no repetir textos ya vistos ni saltarnos otros.
- El estado del azar controlado que usa el entrenamiento, para que la continuación fuera fiel.

## Sesiones encadenadas como relevos: la historia real

Con los checkpoints, el entrenamiento fue una carrera de relevos, y esta es su historia fechada, sesión a sesión. Jon había autorizado la cadena en lote aunque estuviera fuera, con vigilancia cada 30 minutos, nunca dos sesiones de GPU a la vez, nunca cancelar por la cola, y con una regla de seguridad: las sesiones a partir de la segunda abortaban si no llegaba el checkpoint de la anterior. Sin testigo, no hay relevo.

### GPU 1: el primer relevo

La primera sesión arrancó desde cero y llegó al paso **3.877**, con **1.016.332.288 tokens** procesados, a un ritmo de unos **30.600 tokens por segundo**. En el examen del paso 3.800, las notas de validación fueron **3,4661 en español y 3,3751 en inglés**.

Para apreciar la bajada, compáralas con el primer examen, el del paso 100: **6,2961 en español y 6,2752 en inglés**. En 3.700 pasos, el error se había reducido casi a la mitad. El modelo ya no adivinaba a ciegas: estaba aprendiendo de verdad.

### GPU 2: la reanudación exacta, probada

La segunda sesión cargó el checkpoint de la primera y continuó exactamente donde esta se había quedado. Esa **reanudación exacta** quedó probada en la práctica, no solo prometida en el diseño: ni un paso atrás, ni un paso repetido.

La sesión GPU 2 se completó el **28 de diciembre de 2026 a las 19:15**. Sus cifras exactas de validación en el paso 7.200 —**3,2739 en español y 3,1967 en inglés**— se recuperaron después, y el cómo se recuperaron merece contarse, porque es una lección práctica de trabajar con plataformas ajenas.

Resulta que la interfaz de Kaggle para descargar resultados, `/kernels/output`, solo expone la **última versión** de cada trabajo. Al lanzar la sesión GPU 3, la salida de la GPU 2 dejó de ser descargable directamente. Por un momento, aquellas cifras parecían perdidas. Pero la GPU 3 había copiado al arrancar tanto las métricas como el checkpoint de su predecesora, así que todo se recuperó desde ahí. Moraleja: en una cocina prestada, cada relevo debe llevarse consigo el testigo y también el cuaderno de notas.

### GPU 3: el límite propio de 9,5 horas

La tercera sesión corrió hasta su **límite propio de 9,5 horas** sin llegar a cerrar el entrenamiento. Se quedó en el paso **10.919**, con **2.862.350.336 tokens** procesados. Su último examen dio **3,1751 en español y 3,1096 en inglés**, y la curva de validación acumulaba ya **109 puntos**.

Quedaba poco: unos 525 pasos. Pero «poco» en tokens eran unos 138 millones, y hacía falta un último relevo.

### GPU 4: la sesión corta que cerró

La cuarta sesión fue corta, de unas **1,3 horas**, y cerró el entrenamiento el **29 de diciembre de 2026**: paso **11.444 de 11.444** y **2.999.975.936 tokens** en total.

Las notas finales de validación fueron **3,1707 en español y 3,1062 en inglés**, con la mejor nota combinada registrada en **3,1382**. La pérdida de entrenamiento final fue de **2,9007**. Y la curva de validación quedó completa con **115 puntos**.

El modelo no supo ni le importó que hubiera habido pausas, noches y colas entre medias. Para él, el entrenamiento fue una única línea continua de aprendizaje. Para nosotros, fue una cadena de turnos en una cocina prestada, y la cadena funcionó porque cada eslabón guardó bien el testigo.

## La cabina del aula: ver la curva bajar

ROOT no es solo un modelo; es también un aula. La aplicación educativa vive en Oracle, en la dirección https://jpecina.duckdns.org/root/, y su cabina está pensada para que el proceso se vea, no para que se oculte tras una pantalla negra.

En la cabina se sigue, entre otras cosas:

- La **curva de validación real**, con sus **115 puntos**, examen a examen, en español y en inglés por separado.
- El avance de las sesiones y los checkpoints guardados, relevo a relevo.

La figura de la curva que acompaña a este capítulo no es un esquema ni una ilustración de lo esperado: es la **curva real** del entrenamiento, con los 115 puntos medidos entre el 27 y el 29 de diciembre de 2026. Si ves que la bajada es rápida al principio y luego se hace más lenta, estás viendo exactamente lo que pasó: al principio el modelo aprendió lo más básico —que hay letras, que hay palabras frecuentes, que después de un punto suele venir una mayúscula— y después quedó el aprendizaje fino, más lento.

La idea de fondo es la misma de todo el proyecto: **nada de caja negra**. Si el modelo aprende, queremos verlo aprender. Y ahora la curva que lo muestra es la de verdad, no un dibujo.

## Lo que vimos, sin inventar nada

Conviene cerrar el capítulo separando lo medido de lo que la pérdida no dice.

Lo medido es esto: la validación en español bajó de 6,2961 en el paso 100 a 3,1707 en el paso final, y la de inglés, de 6,2752 a 3,1062. Las dos lenguas bajaron a la par, sin que una se quedara atrás, y la mejor nota combinada fue 3,1382. La pérdida de entrenamiento final fue 2,9007.

Lo que eso **no** garantiza es que el modelo diga la verdad o sea útil como asistente. La pérdida mide si predice bien texto parecido al de entrenamiento; nada más. El 29 de diciembre de 2026 se completaron el chat y el despliegue en Oracle. La velocidad medida en CPU fue de unos 118 tokens por segundo en español e inglés, y las primeras respuestas reales fueron ensalada por un tokenizador equivocado en el despliegue —pérdida desplegada 7,43/7,32 frente a la validación 3,17/3,11—, corregido el mismo día con respuestas ya coherentes: la nota de validación mide predicción de texto, no obediencia ni verdad, y tampoco protege de un error de despliegue.

Un libro honesto no inventa el final antes de que ocurra. Este entrenamiento ya ocurrió, y su final tiene números y fechas: 11.444 pasos, 2.999.975.936 tokens y cierre el 29 de diciembre de 2026.

## Lo que debes recordar de este capítulo

- Una iteración de ROOT procesó 262.144 tokens; no es una frase, es una biblioteca pequeña.
- El entrenamiento completo fueron 11.444 iteraciones y cerró el 29 de diciembre de 2026 con 2.999.975.936 tokens.
- El lote se partió en micro-lotes de 8 secuencias y la corrección se acumuló 16 veces por GPU: 8 × 1.024 × 16 × 2 = 262.144 tokens por paso.
- Las dos GPU trabajaron juntas con DDP, compartiendo la corrección en cada paso.
- La velocidad de aprendizaje máxima fue 6e-4, con calentamiento de 200 iteraciones y bajada en coseno hasta el 10 % de ese valor.
- La pérdida mide el error de predicción; en ROOT bajó de verdad, examen a examen.
- Cada 100 iteraciones hubo examen de validación, en español y en inglés por separado; la curva real final tiene 115 puntos.
- Los checkpoints se guardaron de forma atómica y permitieron reanudar exactamente, como probó la sesión GPU 2.
- Las sesiones se encadenaron como relevos: GPU 1 hasta el paso 3.877, GPU 2 completa el 28 de diciembre a las 19:15, GPU 3 hasta el paso 10.919 en su límite de 9,5 horas y GPU 4, corta, cerró en el paso 11.444.
- Notas finales de validación: 3,1707 en español y 3,1062 en inglés; mejor combinada, 3,1382; pérdida de entrenamiento final, 2,9007.
- La figura de la curva de este capítulo es la curva real de 115 puntos, no un esquema.
