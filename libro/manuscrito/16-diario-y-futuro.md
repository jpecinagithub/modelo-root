# Capítulo 16. Diario de construcción y futuro: dónde estamos y qué viene

## Por qué cerrar con un diario

La mayoría de los libros técnicos se escriben al final, cuando todo ha salido bien y la historia se puede contar limpia, sin tropiezos. Este libro ha elegido otro camino: contarse mientras ocurre.

Por eso este capítulo es un diario con fecha. Lo que sigue es el estado real del Modelo ROOT a **29 de diciembre de 2026**, sin adornar: el arranque del 27, las sesiones del 28 y el cierre del entrenamiento el 29. Si lees este libro meses después, el diario vivo del aula te contará qué vino después. Pero me parece importante que quede constancia de estos tres días tal como fueron: con su cola, su error de memoria, sus mediciones y su aritmética de cuota.

## El arranque: un proyecto nuevo e independiente

El Modelo ROOT nace el 27 de diciembre de 2026 como un proyecto nuevo e independiente. No es la continuación de ningún modelo anterior ni se apoya en ellos: se empieza de cero, deliberadamente, para que el recorrido completo —datos, tokenizador, entrenamiento, despliegue— quede documentado como una sola historia.

El nombre también se fijó ese día, con una corrección expresa de Jon: se llama **«Modelo ROOT»**, así, exacto. *Root* significa «raíz» en inglés, y la idea es esa: la raíz como prolegómeno y fundamento de su formación en inteligencia artificial. No la copa del árbol, que es lo que todo el mundo mira, sino la parte que sostiene todo lo demás y que casi nadie ve.

Jon delegó el liderazgo completo del proyecto y puso un objetivo exigente: la aplicación educativa implementada en el servidor Oracle en tres días, con fecha objetivo del 30 de diciembre de 2026. Delegar así no significa desentenderse; significa confiar la ejecución y reservarse las decisiones que importan. Y hubo varias.

## Las decisiones del primer día

El 27 de diciembre se tomaron, en pocas horas, las decisiones que definen el proyecto. Las resumo porque cada una enseña algo.

**El tamaño.** Un modelo general bilingüe, en español e inglés, de unos 145 millones de parámetros: exactamente 144.988.032, con 12 capas, contexto de 1.024 tokens y vocabulario de 32.768 piezas. Ni tan pequeño que no aprenda nada interesante, ni tan grande que no quepa en los recursos gratuitos. El tamaño no es un número de marketing; es el resultado de cruzar lo que queremos enseñar con lo que podemos entrenar y servir gratis.

**Los datos.** 3.000 millones de tokens con una mezcla del 55 % en inglés, 35 % en español y 10 % de matemáticas, y **cero código**, por falta de una fuente de código con licencia clara. Jon delegó la mezcla y esta fue la decisión razonada: bilingüe porque el aula lo es, algo de matemáticas para dar estructura, y nada de código porque la licencia manda sobre las ganas.

**El entrenamiento.** Desde cero, en las tarjetas gráficas gratuitas de Kaggle —dos T4 y unas 30 horas semanales de cuota— en sesiones reanudables, con un límite propio de 9,5 horas por sesión. Con una advertencia hecha desde el primer día: 3.000 millones de tokens suponen decenas de horas de GPU, y caben en tres días solo si la medición de humo confirma un ritmo alto. Si no, se recortan tokens o se baja el tamaño del modelo antes que entregar tarde. Poner la advertencia por escrito, antes de empezar, es una forma de respeto al lector y al propio proyecto.

**El despliegue.** Cuantizado en el servidor Oracle de Jon, diseñado con un presupuesto de 16 GB de memoria RAM y 200 GB de disco, conviviendo con otros servicios. Nada de máquina dedicada ni de factura mensual.

**Lo formativo como requisito.** Jon pidió expresamente que el proceso de elaboración fuera interactivo y realmente educativo: entender al máximo posible cómo se elabora el modelo. De ahí que la cabina sea un aula interactiva —lecciones por fase, predicciones antes de ver resultados, laboratorio por *checkpoint*— y no solo un panel de estado. Y pidió también, expresamente, un chat para probar el modelo y ver cómo responde, aparte de la aplicación educativa. Aprender y tocar: las dos cosas.

**El código público.** Repositorio en GitHub, público, solo con código: github.com/jpecinagithub/modelo-root. La receta abierta para que cualquiera pueda reproducirla, como viste en el capítulo anterior.

## El aula viva

Con esas decisiones tomadas, el aula interactiva se construyó y se desplegó en el servidor Oracle, y quedó viva en:

**https://jpecina.duckdns.org/root/**

Allí están la cabina, las lecciones, el probador de tokenizador, el explorador de arquitectura, las simulaciones que recorrimos en el capítulo 14 y, desde que el entrenamiento empezó, la curva real de pérdida y el diario con sus entradas fechadas. El chat, mientras no hubo modelo, mostró su estado de espera honesta —«ROOT aún no ha nacido»—, sin respuestas simuladas. El 29 de diciembre, con el entrenamiento cerrado, quedó activado con el modelo real, como cuento más abajo.

## 27 de diciembre: humo, memoria y la cadena en lote

El primer día no fue solo de decisiones: fue de mediciones, y empezó con un tropiezo.

Jon confirmó que ya tenía su cuenta de Kaggle verificada, requisito para usar la GPU gratuita, y dio el visto bueno a desplegar el aula en Oracle y a lanzar la **sesión de humo**, la prueba corta que debía medir el ritmo real de entrenamiento. Esa primera medición se lanzó en lote y quedó **en cola**: en diciembre de 2026 las colas para las tarjetas gratuitas de Kaggle eran de miles de personas. Cuando por fin arrancó, falló en el primer paso: **se quedó sin memoria en la tarjeta gráfica** (error OOM). El micro-lote de 16 secuencias de 1.024 tokens no cabía en las T4 con este modelo.

La medición se repitió en **sesión interactiva vigilada**, viendo la pantalla en directo. Ahí salieron los números que decidieron el proyecto. La configuración inicial entrenaba a **10.921 tokens por segundo**: a ese ritmo, el objetivo de 3.000 millones de tokens no cabía en la cuota gratuita semanal y habría tocado recortar. Probando variantes una a una —atención eficiente (SDPA) repitiendo las cabezas de clave/valor para desbloquear el camino rápido en las T4, pérdida por trozos y compilación con `torch.compile`— el ritmo subió a **28.375 tokens por segundo**. Con ese velocímetro, la cuenta salió: unas 29 horas y media de GPU, dentro de las ~30 horas gratuitas. Se mantuvo el modelo de 144.988.032 parámetros y el objetivo completo, sin recortes. Medir antes de decidir: esa fue la lección del día.

Con los números claros, Jon autorizó expresamente **la cadena en lote**: sesión de datos en CPU y sesiones de entrenamiento GPU encadenadas en Kaggle, reanudando del *checkpoint*, aunque él estuviera fuera —estaría cinco días fuera desde el 1 de enero, con su ordenador cerrado—. Una vigilancia automática cada 30 minutos seguiría la cadena, publicaría la curva real en el aula tras cada sesión y solo avisaría con hitos reales o problemas.

La primera pieza fue la sesión de datos en CPU, que tardó **1 hora y 41 minutos** y dejó preparados **2.866 millones de tokens únicos**: 1.651 millones en inglés, 1.051 millones en español y 164 millones de matemáticas, más pequeños conjuntos de validación en ambos idiomas que nunca se entrenan. El tokenizador definitivo BPE de 32.768 piezas quedó verificado en esa misma sesión. Un matiz honesto que quedó registrado: la fuente de matemáticas con licencia clara dio 164 millones de tokens, no los 300 millones previstos, así que el mezclador la rebobinó y el modelo la vio unas 1,8 veces para mantener la mezcla 55/35/10 hasta los 3.000 millones entrenados.

Con los datos verificados se lanzó la primera sesión GPU de 9,5 horas, que entró en cola sin consumir cuota —esperar en cola consume calendario, no cuota—. Así terminó el 27 de diciembre: aula viva, datos listos y el entrenamiento en marcha.

## 28 de diciembre: dos sesiones y una lección de API

La **primera sesión GPU** terminó sin errores tras sus 9,5 horas: paso 3.877 de 11.444 y 1.016 millones de tokens entrenados, un tercio del objetivo. El ritmo real en lote fue incluso mejor que el medido en el humo, unos 30.600 tokens por segundo. La pérdida de validación —texto que el modelo nunca entrena— bajó desde 6,30 en español y 6,28 en inglés en el paso 100 hasta **3,4661 en español y 3,3751 en inglés** en el paso 3.800. La curva real se publicó en la cabina del aula y el *checkpoint* quedó respaldado fuera de Kaggle.

La **segunda sesión GPU** reanudó exactamente de ese *checkpoint* —la cadena en lote funcionaba sola, sin el ordenador de Jon— y terminó sin errores el 28 de diciembre a las **19:15**. Aquí llegó la lección incómoda del día: para no perder tiempo de cola se lanzó enseguida la tercera sesión, y entonces descubrimos que la API de Kaggle **solo expone la salida de la última versión** de un cuaderno. Las métricas exactas de la segunda sesión dejaron de ser descargables por API. No se perdieron —la tercera sesión las copiaba junto al *checkpoint* al arrancar—, pero sus cifras exactas no se pudieron publicar hasta recuperarlas después: validación en el paso 7.200 de **3,2739 en español y 3,1967 en inglés**. La regla que queda para el futuro, y que ya viste en el capítulo 15: descargar métricas y respaldo antes de lanzar la siguiente sesión, si la cola lo permite.

Al cerrar el 28 de diciembre, ROOT llevaba dos tercios del camino y la tercera sesión estaba en marcha.

## 29 de diciembre: el cierre

La **tercera sesión GPU** terminó en la madrugada del 29 de diciembre al llegar a su límite propio de 9,5 horas: paso 10.919 de 11.444 y 2.862 millones de tokens. Su última validación, en el paso 10.900, dio **3,1751 en español y 3,1096 en inglés**, las mejores hasta ese momento. Faltaban 525 pasos, unos 138 millones de tokens: a ese ritmo, unas 1,3 horas de GPU. El *checkpoint* se respaldó fuera de Kaggle antes de lanzar nada más —lección aprendida— y se lanzó una **cuarta sesión corta** reanudando de él.

Esa sesión cerró el entrenamiento la mañana del 29 de diciembre: **paso 11.444 de 11.444 y 2.999.975.936 tokens vistos**, el objetivo completo de 3.000 millones. La validación final dio pérdida **3,1707 en español y 3,1062 en inglés**, con mejor validación combinada de **3,1382**; la curva del aula muestra los **115 puntos** de validación reales de las cuatro sesiones. El *checkpoint* final quedó respaldado fuera de Kaggle. La vigilancia automática, cumplida su misión, se desactivó.

Conviene detenerse en la cuenta completa, porque es la demostración central de este libro. El entrenamiento de ROOT costó, en GPU gratuita de Kaggle:

- Unas **0,5 horas** de mediciones de humo.
- **Tres sesiones de 9,5 horas**: 28,5 horas.
- Una sesión corta de cierre de unas **1,3 horas**.
- **Total: en torno a 30 horas** (suma nominal de límites: unas 30,3; el consumo imputado por Kaggle cupo en la cuota semanal y ninguna sesión se cortó por cuota).

Las esperas en cola no consumieron cuota. La sesión de datos en CPU, de 1 hora y 41 minutos, tampoco contó contra la cuota de GPU. Y la renovación semanal de la cuota, prevista para el 2 de enero de 2027 a la 01:00 hora de Madrid, **ni siquiera hizo falta**: la cadena cerró el 29 de diciembre con la cuota de esa misma semana, sin que ninguna sesión se cortara por cuota y sin entrenar nunca desde cero por accidente.

El Modelo ROOT es ahora un **modelo base** bilingüe de 144.988.032 parámetros, con contexto de 1.024 tokens y mezcla 55/35/10 sin código: continúa texto en español e inglés, y todavía no está ajustado a instrucciones. No es un asistente; es una raíz entrenada.

## Qué viene ahora

El 29 de diciembre de 2026 se completó la fase siguiente: **convertir el modelo a GGUF Q8_0 —155.295.552 bytes, 110 tensores, paso 11.444—, desplegarlo en CPU en el servidor Oracle y abrir el chat del aula**, etiquetado como modelo base con sus cifras reales: 2.999.975.936 tokens, validación ES 3,17 / EN 3,11. La velocidad medida a través del chat público fue de unos 118 tokens por segundo en español e inglés, con unos 216 MiB de RAM; llama.cpp escucha solo en 127.0.0.1:3971, con 2 CPU, límite de 1 GB, cola de 1 y límites por IP, sin exponer la inferencia a internet.

Las primeras respuestas reales fueron ensalada —«La raíz del, un memory, un vur, c vur…»; «a,ro, c, d, e, f,et,un, gra…»— y este diario las contó al principio como torpeza de modelo base pequeño. Era un error nuestro, detectado porque Jon probó el chat y dijo «Esto no tiene mucho sentido»: el despliegue usaba el tokenizador provisional en vez del definitivo de la sesión de datos (32.768 piezas en ambos, solo 345 con el mismo número). Pérdida desplegada 7,43/7,32 frente a validación 3,17/3,11; corregido el tokenizador, 2,63/2,32 sobre los mismos textos y respuestas coherentes en español e inglés el mismo día. La lección queda en el diario: verificar contra la realidad, no solo entre dos copias del mismo error; dos ficheros con el mismo tamaño no son el mismo fichero. ROOT sigue siendo un modelo base sin ajuste por instrucciones —bucles si genera mucho, obediencia ninguna— y esa sería la fase siguiente, solo si Jon lo pide.

A partir de ahí, el futuro honesto es este, en orden:

1. **Evaluar más muestras.** La velocidad en CPU ya está medida —unos 118 tokens por segundo en español e inglés— y el tamaño Q8_0 también; Q4_K_M no cabe en la dimensión 896. Queda registrar aciertos y fallos con más ejemplos.
3. **Valorar un ajuste por instrucciones, solo si Jon lo decide.** Un modelo base continúa texto; convertirlo en algo que responda como asistente exigiría datos de instrucciones adecuados y una decisión expresa. No está decidido ni se da por hecho.
3. **Actualizar este libro.** Si la evaluación o un ajuste aportan cifras nuevas, habrá actualización en Kindle con lo medido, igual que este capítulo se ha reescrito al cerrarse el entrenamiento y el despliegue.

Cada paso puede traer sorpresas. El compromiso del proyecto sigue siendo el mismo: contarlo tal como ocurra.

## Qué esperar, honestamente, de un modelo de 145 millones

Conviene cerrar las expectativas con la misma honestidad.

Un modelo de casi 145 millones de parámetros, entrenado con 3.000 millones de tokens, es un modelo **pequeño**. Para comparar: los grandes modelos comerciales son cientos o miles de veces mayores y se entrenan con cantidades de texto y de computación que no caben en ninguna capa gratuita.

¿Qué puede hacer, entonces, ROOT?

- Continuar texto coherente en español e inglés, como mostró tras corregirse el tokenizador equivocado de su primer despliegue; con bucles posibles si genera mucho, como corresponde a un modelo base pequeño.
- Mostrar, en sus continuaciones, parte de la gramática y del vocabulario aprendidos, sin la fiabilidad de un asistente.
- Mostrar, a escala visible, los fenómenos que estudia este libro: tokens, atención, pérdida, cuantización.
- Servir como banco de pruebas para experimentar sin coste.

¿Y qué no hará?

- No razonará como un modelo grande ni resolverá problemas complejos con fiabilidad.
- No tendrá conocimiento enciclopédico ni estará al día de la actualidad: sabrá lo que hubiera en sus datos de entrenamiento, con sus huecos.
- Inventará cosas a veces, con la misma seguridad con la que acierta. Es un fenómeno general de estos modelos, más visible cuanto más pequeños son.
- No obedecerá instrucciones como un asistente comercial, porque es un modelo base y no ha sido ajustado para ello. No sustituirá a un asistente para trabajar. No es su propósito.

## Epílogo: la raíz

Empezamos este libro sin dar nada por sabido, porque así se construyen los fundamentos: desde abajo, sin saltos.

Hemos visto que un modelo de lenguaje es, en el fondo, una máquina de predecir el siguiente trocito de texto, hecha de millones de numeritos ajustados con paciencia. Que aprende bajando una montaña a tientas: en ROOT, de una pérdida de validación de 6,30 a una de 3,17 en español, en 11.444 pasos que cualquiera puede ver en la curva del aula. Que se puede adelgazar redondeando sus números. Que puede vivir en un servidor gratuito. Y que todo el proceso —con su cola, su error de memoria, su lección de API y sus en torno a 30 horas de GPU gratuita— se puede contar a la vista de cualquiera.

La raíz de un árbol no se ve, pero sin ella no hay copa. Con la inteligencia artificial pasa algo parecido: los titulares hablan de los modelos gigantes, pero lo que sostiene tu comprensión es haber montado uno pequeño con tus propias manos, o haber seguido de cerca cómo se montaba.

Si este libro y su aula te han dado eso —una raíz—, han cumplido su propósito. Lo que crezca a partir de ahí ya es cosa tuya.

Nos vemos en el aula.
