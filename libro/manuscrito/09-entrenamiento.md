# Capítulo 9. El entrenamiento, paso a paso

## Qué significa entrenar, en una frase

Entrenar el Modelo ROOT significa enseñarle, a base de ejemplos, a adivinar qué token viene después en un texto.

Nada más que eso. Y nada menos que eso.

El modelo lee un trozo de texto, intenta predecir la pieza siguiente, se equivoca, se le corrige un poco y vuelve a intentarlo con otro trozo. Repetido miles de millones de veces, ese juego sencillo de «adivina lo que sigue» acaba produciendo algo sorprendente: un sistema que escribe en español y en inglés, que continúa frases con sentido y que, con un ajuste posterior, puede llegar a responder como un asistente.

En este capítulo vamos a bajar a la cocina y mirar el proceso con calma. Sin fórmulas. Con números reales de ROOT y con comparaciones cotidianas.

Recuerda los datos de partida:

- ROOT tiene **144.988.032 parámetros**, repartidos en **12 capas**.
- Su vocabulario es de **32.768 tokens**.
- Su contexto es de **1.024 tokens**: eso es lo máximo que puede tener delante de los ojos de una vez.
- Se entrenará con **3.000 millones de tokens**.
- La mezcla de textos es **55 % / 35 % / 10 %**, en español, inglés y matemáticas, con **cero código**, porque no encontramos una fuente de código con una licencia clara para usarla.

Todo lo demás en este capítulo sale de esos números.

## Una iteración no es una frase

La palabra clave del entrenamiento es **iteración**. Una iteración es un paso completo de aprendizaje: el modelo ve un montón de texto, hace sus predicciones, recibe la corrección y ajusta sus ruedecitas internas una vez.

Mucha gente imagina que una iteración es una frase. «El gato duerme en el sofá», corrección, siguiente frase. No es así, ni de lejos.

En ROOT, **cada iteración procesa 524.288 tokens**. Para hacerte una idea: si un token es, de media, algo menos que una palabra, una sola iteración contiene texto como para llenar varios libros cortos. No es una frase. Es una biblioteca pequeña, leída de golpe, en cada paso.

¿Por qué tanto texto de golpe? Por dos razones.

La primera es la velocidad. La GPU es la cocina con miles de ayudantes. Si le das una sola frase, casi todos los ayudantes se quedan mirando. Hay que darles trabajo a todos a la vez.

La segunda es la calidad de la corrección. Si corriges al alumno después de una sola frase, la corrección puede ser caprichosa: esa frase era rara, o muy fácil, o muy difícil. Si le corriges después de leer miles de frases, la corrección es más justa y más estable. Aprende la tendencia general, no la anécdota.

## Cuántas iteraciones hacen falta

La cuenta es sencilla y conviene hacerla en voz alta:

3.000 millones de tokens divididos entre 524.288 tokens por iteración dan unas **5.722 iteraciones**.

Ese es el tamaño del entrenamiento de ROOT: unas cinco mil setecientas vueltas de aprendizaje. Ni cinco millones, ni cincuenta. Cinco mil setecientas correcciones grandes, cada una alimentada por medio millón de tokens.

Dicho de otro modo: el modelo no aprende de un goteo infinito de frases sueltas. Aprende en unos miles de pasos grandes y bien alimentados. Cada paso mueve un poco sus 145 millones de ruedecitas. Al cabo de miles de pasos, las ruedecitas han encontrado una posición en la que el modelo acierta mucho más que al principio.

Hay una condición importante, heredada del capítulo anterior: esos 3.000 millones de tokens son el plan si la medición de humo confirma que la velocidad lo permite. Si el ritmo real es menor, se recorta el total según la regla ya escrita. El número de iteraciones bajaría en la misma proporción.

## El lote: el montón que se lee de golpe

El montón de texto que el modelo procesa en cada iteración se llama **lote**, o *batch* en inglés.

Piensa en un profesor que corrige exámenes. Puede corregir uno y devolverlo, o puede reunir un montón, corregirlos todos y luego explicar a la clase los errores más comunes. El lote es ese montón.

En ROOT el lote total de cada iteración suma 524.288 tokens. Pero hay un matiz práctico: ese montón completo no cabe de una sola vez en la memoria de las GPU T4. Hay que partirlo en trozos más pequeños.

Aquí entra una técnica con nombre aparatoso y idea sencilla: la **acumulación de gradiente**.

## Acumulación de gradiente, en lenguaje llano

«Gradiente» es la palabra técnica para la corrección: cuánto hay que girar cada ruedecita y en qué dirección. No necesitas más definición que esa.

La acumulación funciona así. En vez de leer el montón entero de golpe, el modelo lo lee por partes:

1. Lee la primera parte y anota la corrección que correspondería.
2. Lee la segunda parte y suma su corrección a la anterior.
3. Sigue así con todas las partes.
4. Solo al final, con la corrección total acumulada, gira las ruedecitas una vez.

Es como hacer la compra en varios viajes porque no te cabe todo en el coche, pero pagar una sola vez al final con la cuenta completa. El resultado es el mismo que si hubieras traído todo de golpe: una corrección calculada sobre los 524.288 tokens enteros.

Gracias a este truco, el tamaño del lote lo decide el diseño del aprendizaje, no la memoria de la tarjeta prestada. Es otro ejemplo de la misma filosofía: adaptarnos a la cocina real sin renunciar a la receta.

## Dos GPU trabajando juntas

En Kaggle no tenemos una T4, tenemos dos. Y queremos que trabajen como un equipo, no como dos cocinas separadas haciendo platos distintos.

La técnica que las coordina se llama **DDP**, siglas de *Distributed Data Parallel*. El nombre asusta; la idea es de sentido común.

Cada GPU recibe una mitad distinta del lote. Cada una lee su mitad y calcula su corrección. Después, las dos se ponen de acuerdo: comparten sus correcciones, las promedian y ambas aplican exactamente el mismo ajuste. Así, las dos copias del modelo siguen siendo idénticas, como dos gemelos que estudian el mismo temario y se cuentan lo que han aprendido al final de cada tema.

Si no se pusieran de acuerdo, cada GPU acabaría entrenando su propio modelo por su cuenta, y al final tendríamos dos modelos distintos y peores. El acuerdo en cada iteración es lo que convierte dos tarjetas modestas en una sola máquina de entrenamiento.

## La velocidad de aprendizaje: cuánto girar las ruedecitas

En cada iteración, las ruedecitas se giran un poco. La pregunta es: ¿cuánto es «un poco»?

Eso lo decide un número llamado **velocidad de aprendizaje** o *learning rate*. Es, probablemente, el ajuste más delicado de todo el entrenamiento.

Imagina que buscas el punto más bajo de un valle con los ojos vendados, dando pasos y notando si el suelo baja o sube:

- Si los pasos son **demasiado grandes**, saltarás de una ladera a otra sin llegar nunca al fondo. El modelo no se estabiliza; la pérdida sube y baja como una pelota.
- Si los pasos son **demasiado pequeños**, bajarás muy despacio y quizá no llegues al fondo en las 5.722 iteraciones disponibles. Habrás gastado tus horas gratuitas sin aprender lo suficiente.
- Si los pasos son **los justos**, bajas con decisión al principio y con cuidado al final.

Por eso la velocidad de aprendizaje no es fija durante todo el entrenamiento. Cambia con el tiempo, siguiendo un plan.

## Calentamiento y coseno: el plan de pasos

El plan de ROOT tiene dos fases, y ambas tienen nombres que conviene desmitificar.

La primera fase es el **calentamiento**, o *warmup*. Dura las primeras **200 iteraciones**. Al principio, el modelo es un recién nacido: sus ruedecitas están en posiciones al azar y sus predicciones son un desastre. Si en ese momento diéramos pasos grandes, el desastre se amplificaría. Así que empezamos con pasos muy pequeños y los vamos agrandando poco a poco, como quien calienta antes de correr: primero andar, luego trotar, luego correr.

La segunda fase sigue una curva llamada **coseno**. No hace falta saber trigonometría. Quédate con la forma: la velocidad de aprendizaje empieza alta, se mantiene con energía durante la parte central del entrenamiento y va bajando suavemente hasta casi cero al final.

Es el mismo gesto que aparcar un coche. Al principio avanzas con decisión. Cuando te acercas al sitio exacto, vas cada vez más despacio, con toques pequeños al volante, hasta quedarte justo en tu plaza. Los últimos ajustes finos son los que dejan el modelo bien colocado.

## La pérdida: el número que baja

Durante todo el entrenamiento hay un número que miramos como quien mira el termómetro: la **pérdida**, o *loss*.

La pérdida mide cuánto se equivoca el modelo al predecir el siguiente token. Si el modelo acierta mucho, la pérdida es baja. Si acierta poco, la pérdida es alta.

Al principio, con las ruedecitas al azar, la pérdida es alta. El modelo no sabe nada: para él, cualquier token podría venir después de cualquier otro. A medida que entrena, la pérdida debe ir bajando. Esa bajada es la señal visible de que está aprendiendo.

Conviene decir también lo que la pérdida **no** es. No es una nota de examen sobre el mundo. No mide si el modelo dice la verdad, ni si es listo, ni si es útil. Solo mide si predice bien el texto que se parece al texto de entrenamiento. Un modelo puede tener una pérdida estupenda y seguir inventándose datos, como veremos en el capítulo del chatbot. La pérdida es el termómetro del aprendizaje, no el certificado de sabiduría.

## Los exámenes: validación cada 100 iteraciones

Si solo miráramos la pérdida sobre los textos de entrenamiento, podríamos engañarnos. Un alumno puede memorizar las respuestas de los ejercicios que ya ha visto sin haber entendido nada. En los modelos pasa algo parecido: se llama **sobreajuste**.

Para evitar ese autoengaño, reservamos una parte de los textos que el modelo **nunca ve durante el entrenamiento**. Son los textos de validación: el examen con preguntas nuevas.

En ROOT, el examen se hace **cada 100 iteraciones**. Con unas 5.722 iteraciones totales, eso da unos **57 exámenes** a lo largo del entrenamiento.

Y hay un detalle importante para un modelo bilingüe: la validación se hace **en español y en inglés por separado**. No basta con una nota media. Queremos saber si el modelo aprende bien en los dos idiomas o si uno se queda atrás. Si el español mejora y el inglés se estanca, la nota media podría disimular el problema. Con dos notas separadas, el problema se ve.

Es como llevar a un niño bilingüe a dos exámenes distintos, uno en cada lengua, en vez de mezclar las preguntas y dar una sola nota.

## Los checkpoints: guardar la partida

Recuerda que en Kaggle trabajamos por turnos, en sesiones de 12 horas como máximo, con una cuota de unas 30 horas semanales. El entrenamiento completo, según la estimación de 19 a 33 horas, no cabe en una sola sesión. Hay que parar y seguir otro día.

Para eso sirven los **checkpoints**: fotos completas del estado del entrenamiento, guardadas en disco.

En ROOT se guarda un checkpoint **cada 30 minutos**, y cada uno ocupa unos **1,74 GB**. ¿Por qué tanto? Porque la foto no guarda solo el modelo. Guarda también todo lo necesario para reanudar exactamente donde íbamos:

- Las posiciones de los 144.988.032 parámetros.
- El estado interno del optimizador, que es la herramienta que decide cómo girar las ruedecitas. Tiene su propia memoria de los pasos anteriores, y perderla sería como perder el hilo.
- El número de iteración por el que vamos.
- La posición exacta dentro de los datos, para no repetir textos ya vistos ni saltarnos otros.
- El estado del azar controlado que usa el entrenamiento, para que la continuación sea fiel.

Guardar cada media hora es un seguro. Si la sesión se corta de golpe, si Kaggle nos echa o si algo falla, como mucho perdemos media hora de trabajo. En un proyecto con horas gratuitas contadas, perder media hora duele; perder diez horas sería una catástrofe.

## Sesiones encadenadas como relevos

Con los checkpoints, el entrenamiento se convierte en una carrera de relevos.

La primera sesión arranca desde cero, entrena durante horas y va guardando sus fotos cada 30 minutos. Cuando el turno se acaba, la última foto queda guardada. La siguiente sesión, quizá al día siguiente, carga esa foto y continúa en la iteración exacta donde se quedó la anterior. Ni un paso atrás, ni un paso repetido.

Relevo a relevo, sesión a sesión, se completan las 5.722 iteraciones. El modelo no sabe ni le importa que haya habido pausas, noches y colas entre medias. Para él, el entrenamiento es una única línea continua de aprendizaje. Para nosotros, es una cadena de turnos en una cocina prestada, y la cadena solo funciona si cada eslabón guarda bien el testigo.

Aquí se entiende por qué la medición de humo del capítulo anterior comprobaba que el checkpoint reanuda. Si el relevo falla, todo el plan se cae.

## La cabina del aula: ver la curva bajar

ROOT no es solo un modelo; es también un aula. La aplicación educativa vive en Oracle, en la dirección https://jpecina.duckdns.org/root/, y su cabina está pensada para que el proceso se vea, no para que se oculte tras una pantalla negra.

En la cabina se podrá seguir, entre otras cosas:

- La **curva de la pérdida** bajando iteración a iteración, con anotaciones que explican qué está pasando en cada tramo.
- Las notas de validación en español y en inglés, examen a examen.
- El avance de las sesiones y los checkpoints guardados.

La curva anotada es importante porque una línea que baja, sin explicación, no enseña nada. Con anotaciones, cada tramo cuenta una historia: aquí el calentamiento, aquí el aprendizaje rápido del principio, aquí la bajada se hace más lenta porque lo fácil ya está aprendido y queda lo difícil.

La idea de fondo es la misma de todo el proyecto: **nada de caja negra**. Si el modelo aprende, queremos verlo aprender.

## Qué esperamos ver, sin inventar resultados

Llegados a este punto, hay que ser muy claros con el lector: a 27 de diciembre de 2026, ROOT **no está entrenado**. La medición de humo esperaba en la cola de Kaggle. No hay curva real que enseñar todavía, ni pérdida final que presumir, ni textos generados por el modelo que citar.

Lo que sí podemos hacer es decir qué esperamos ver, etiquetándolo como lo que es: una **expectativa**, no un resultado.

Esperamos ver una pérdida que empieza alta y baja con rapidez en las primeras iteraciones, cuando el modelo aprende lo más básico: que hay letras, que hay palabras frecuentes, que después de un punto suele venir una mayúscula. Esperamos que la bajada se haga luego más lenta y constante, que es cuando aprende cosas más finas: gramática, vocabulario menos común, algo de matemáticas elementales. Y esperamos que las notas de validación en español e inglés bajen de forma parecida a la pérdida de entrenamiento, sin separarse demasiado. Si se separaran, sería señal de sobreajuste.

También es posible que algo salga mal: que la pérdida se estanque, que una sesión se corte, que el ritmo sea menor que la estimación y haya que recortar tokens. Todo eso forma parte del proceso real y, si ocurre, se contará tal cual.

Un libro honesto no inventa el final antes de que ocurra. Este capítulo describe el plan y el mecanismo. Los resultados, cuando existan, ocuparán su sitio con sus números reales y sus fechas.

## Lo que debes recordar de este capítulo

- Una iteración de ROOT procesa 524.288 tokens; no es una frase, es una biblioteca pequeña.
- El entrenamiento completo son unas 5.722 iteraciones sobre 3.000 millones de tokens.
- El lote se parte en trozos y la corrección se acumula: eso es la acumulación de gradiente.
- Las dos GPU trabajan juntas con DDP, compartiendo la corrección en cada paso.
- La velocidad de aprendizaje se calienta durante 200 iteraciones y luego baja siguiendo una curva coseno.
- La pérdida mide el error de predicción; si baja, el modelo aprende.
- Cada 100 iteraciones hay examen de validación, en español y en inglés por separado: unos 57 exámenes.
- Cada 30 minutos se guarda un checkpoint de unos 1,74 GB que permite reanudar exactamente.
- Las sesiones de Kaggle se encadenan como relevos hasta completar el entrenamiento.
