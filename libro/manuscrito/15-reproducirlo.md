# Capítulo 15. Reproducirlo tú: tu propio modelo con servicios gratuitos

## La promesa de este capítulo

Este es el capítulo que convierte el libro en un taller.

Hasta aquí has leído cómo se construye el Modelo ROOT. Ahora te propongo construir el tuyo. No uno parecido en teoría, sino el mismo camino, con las mismas herramientas gratuitas, hasta tener un modelo entrenado por ti, cuantizado y funcionando en un servidor modesto.

No te voy a engañar: lleva tiempo. No por dificultad técnica extrema, sino porque los servicios gratuitos funcionan con colas y cuotas, y el entrenamiento de un modelo, incluso pequeño, se mide en horas de tarjeta gráfica repartidas en varias sesiones. Si buscas un resultado en una tarde, este no es tu capítulo. Si buscas entender de verdad cómo nace un modelo, es exactamente tu capítulo.

La buena noticia, comprobada con ROOT, es que el camino cabe en la capa gratuita. El entrenamiento completo —3.000 millones de tokens para un modelo de 144.988.032 parámetros, con contexto de 1.024 tokens— se cerró el 29 de diciembre de 2026 usando solo las horas gratuitas de Kaggle. En este capítulo te cuento la receta tal como funcionó, incluidos los tropiezos, para que no tengas que repetirlos.

El código completo de ROOT es público en:

**github.com/jpecinagithub/modelo-root**

Solo código: el repositorio no contiene el modelo entrenado ni datos privados. Es la receta abierta para que la sigas, la adaptes y la mejores.

## Antes de empezar: qué necesitas

La lista es corta a propósito.

- Un ordenador con navegador. No necesitas tarjeta gráfica propia; el entrenamiento ocurrirá en la nube gratuita.
- Una cuenta de Kaggle verificada. Kaggle es la plataforma de ciencia de datos de Google donde entrenaremos.
- Una cuenta de GitHub, para guardar tu código y tus avances.
- Paciencia para las colas y un cuaderno —de papel o digital— para tu propio diario.
- Opcionalmente, un servidor modesto donde desplegar el resultado: la capa gratuita de Oracle, como en el capítulo 13, u otro similar.

Y una advertencia de seguridad que repetiré porque importa: **las claves y tokens de acceso nunca se pegan en un chat, ni en un documento compartido, ni en el código que subes a GitHub**. Se guardan por la vía segura que ofrece cada servicio. Enseguida veremos cómo.

## Paso 1. Cuenta de Kaggle verificada

Kaggle ofrece tarjetas gráficas gratuitas, pero no a cualquiera de cualquier manera: para usar la GPU necesitas verificar tu cuenta, normalmente con un número de teléfono. Es su forma de evitar abusos y cuentas falsas que acaparen el recurso compartido.

El proceso general es:

1. Crea tu cuenta en Kaggle.
2. Completa la verificación que te pida la plataforma.
3. Comprueba en tu perfil que la verificación consta como hecha.

Haz esto con tiempo, no el día que quieras entrenar. Si la verificación se atasca, es mejor descubrirlo con calma que con la sesión preparada y la cola avanzando.

Jon, por ejemplo, confirmó el 27 de diciembre de 2026 que ya tenía su cuenta de Kaggle verificada, antes de lanzar la primera sesión de prueba. Ese orden —primero la cuenta, luego el experimento— ahorra frustraciones.

## Paso 2. Consigue el código

El repositorio público contiene el código del proyecto: preparación de datos, tokenizador, modelo, entrenamiento y despliegue. Puedes descargarlo o, mejor, hacer tu propia copia en tu cuenta de GitHub —lo que se llama un *fork*— para ir guardando tus cambios sin tocar el original.

Mi consejo para la primera vez: **no cambies la arquitectura**. Reproduce primero, innova después. Si cambias diez cosas a la vez y algo falla, no sabrás qué lo rompió.

## Paso 3. El token de API, por la vía segura

Para que tus sesiones de Kaggle puedan guardar resultados y comunicarse con otros servicios, necesitarás en algún momento un **token de API**: una clave larga y secreta que identifica a tu cuenta, como una contraseña especial para programas.

Reglas de oro:

- El token se genera en la página oficial del servicio, dentro de tu cuenta.
- Se guarda usando el mecanismo de secretos de la plataforma —en Kaggle, su apartado de secretos para cuadernos— o en un fichero local que nunca subes a GitHub.
- **Nunca lo pegues en un chat**, ni con una persona ni con un asistente de inteligencia artificial. Nunca lo incluyas en el código. Nunca lo compartas en una captura de pantalla.
- Si sospechas que se ha filtrado, revócalo y genera uno nuevo. Es gratis y tarda un minuto.

## Paso 4. Sesión de CPU para preparar los datos

El entrenamiento necesita datos: en el caso de ROOT, 3.000 millones de tokens entrenados con una mezcla del 55 % en inglés, 35 % en español y 10 % de matemáticas, y cero código, por no disponer de una fuente de código con licencia clara. Esa mezcla fue una decisión delegada y razonada, no un capricho: bilingüe porque el aula lo es, matemáticas para darle algo de estructura numérica, y nada de código porque la licencia manda.

Tú puedes mantener esa mezcla o diseñar la tuya, pero respeta siempre las licencias de las fuentes. Que un texto esté en internet no significa que puedas entrenar con él. Busca conjuntos de datos con licencia clara para este uso y anota de dónde sale cada cosa en tu diario.

La preparación de datos —descargar, limpiar, mezclar y tokenizar— no necesita tarjeta gráfica. Se hace en una **sesión de CPU** de Kaggle, que es más fácil de conseguir que una de GPU y **no consume tu cuota gráfica**. En ROOT esa sesión tardó 1 hora y 41 minutos y dejó preparados 2.866 millones de tokens únicos: 1.651 millones en inglés, 1.051 millones en español y 164 millones de matemáticas, además de pequeños conjuntos de validación en ambos idiomas que nunca se entrenan.

Fíjate en el matiz, porque es una lección real: la fuente de matemáticas con licencia clara dio 164 millones de tokens, no los 300 millones previstos. En vez de repetir toda la sesión de datos, el mezclador rebobinó esa parte y el modelo la vio unas 1,8 veces, manteniendo la mezcla de entrenamiento en 55/35/10 hasta llegar a los 3.000 millones de tokens entrenados. No es lo ideal —repetir datos enseña menos que datos nuevos—, pero quedó registrado con honestidad y no bloqueó el proyecto. Si te pasa, decide con números y escríbelo en tu diario; no lo escondas.

En esa misma sesión se entrenó el tokenizador definitivo, de tipo BPE, con un vocabulario de 32.768 piezas, aprendido de una muestra del propio corpus para que el español no pague más tokens que el inglés por decir lo mismo.

Ojo con el disco: el espacio de trabajo en Kaggle ronda los **20 GB**. Miles de millones de tokens, guardados de forma eficiente, ocupan varios gigabytes. Planifica qué guardas, borra lo temporal y no intentes tenerlo todo a la vez. El disco lleno a mitad de sesión es uno de los errores más comunes y más tontos.

## Paso 5. La sesión de humo: medir antes de decidir

Antes del entrenamiento serio, haz una **sesión de humo**: una prueba corta, de minutos, cuyo único objetivo es comprobar que todo el circuito funciona y medir la velocidad real.

El nombre viene de la electrónica: conectas el aparato y miras si sale humo. Si no sale, probablemente está bien conectado. En ROOT salió humo de verdad, y por eso este paso merece detalle.

La primera medición se lanzó en lote —sin vigilar, a la cola de Kaggle— y tras esperar su turno falló en el primer paso: **se quedó sin memoria en la tarjeta gráfica** (lo que se llama un error OOM, de *out of memory*). La causa: el micro-lote de 16 secuencias de 1.024 tokens no cabía en las tarjetas T4 con este modelo. La lección es sencilla: el tamaño de lote que cabe en tu cabeza puede no caber en la tarjeta, y descubrirlo en una prueba de minutos es mucho mejor que descubrirlo a las cinco horas de entrenamiento.

La medición se repitió en **sesión interactiva vigilada**, viendo la pantalla en directo, y ahí aparecieron los números que decidieron el proyecto:

- La configuración inicial entrenaba a **10.921 tokens por segundo**. A ese ritmo, 3.000 millones de tokens no cabían en la cuota gratuita semanal: habría tocado recortar tokens o bajar el tamaño del modelo.
- Probando variantes una a una —micro-lote menor con acumulación, atención eficiente (SDPA) repitiendo las cabezas de clave/valor para desbloquear el camino rápido en las T4, pérdida calculada por trozos y compilación del código con `torch.compile`— el ritmo subió a **28.375 tokens por segundo**, unas dos veces y media más.

Con ese número medido, la cuenta salió: 3.000 millones de tokens a unos 28.000 tokens por segundo son unas 29 horas y media de GPU. Justo dentro de la cuota gratuita de unas 30 horas semanales. Por eso se mantuvo el modelo de 144.988.032 parámetros y el objetivo completo, sin recortes.

Quédate con el método, más que con las cifras:

- Que el código arranque sin errores en la GPU asignada.
- Que los datos se carguen y los tokens tengan la forma esperada.
- Que el modelo entrene unos pasos y la pérdida se mueva.
- Que se guarde un *checkpoint* y se pueda volver a cargar reanudando exactamente donde iba.
- Cuántos tokens por segundo procesa la máquina, con cada variante que pruebes. Este número es tu velocímetro: con él estimas cuánto tardará el entrenamiento completo y si cabe en tu cuota.

**Mide antes de decidir.** No fijes el tamaño del modelo ni el número de tokens con estimaciones de un libro —ni siquiera de este—: fíjalos con tu medición de humo. Y si la primera configuración se queda sin memoria o va lenta, no abandones: ajusta el micro-lote, prueba la atención eficiente, compila. En ROOT, esa media hora de mediciones fue la diferencia entre recortar el proyecto y completarlo entero.

## Paso 6. Sesiones de GPU reanudables y la aritmética de la cuota

Kaggle ofrece dos tarjetas gráficas T4 en sus sesiones gratuitas, con unas **30 horas semanales** de cuota. Nuestro entrenamiento completo no cabía en una sola sesión, y además una sesión puede cortarse.

Por eso el entrenamiento se diseña **reanudable**:

- Cada cierto tiempo se guarda un *checkpoint* completo: parámetros, estado del optimizador y paso actual.
- Al arrancar una sesión nueva, el código busca el último *checkpoint* y continúa desde ahí.
- Si el *checkpoint* esperado no llega, la sesión aborta en segundos en lugar de entrenar desde cero por accidente. Este detalle importa: un reinicio silencioso desde cero te haría perder días sin darte cuenta.
- Si una sesión muere, pierdes como mucho el tramo desde el último guardado, no todo el trabajo.

Piensa en ello como en escribir una novela guardando cada capítulo: si se va la luz, no pierdes el libro.

En ROOT cada sesión de entrenamiento tuvo un **límite propio de 9,5 horas**, puesto por nosotros, no por la plataforma: así cada sesión terminaba de forma ordenada, con su *checkpoint* guardado y tiempo de sobra para respaldarlo, en vez de apurar hasta que Kaggle cortara por su cuenta. El entrenamiento se cerró en cuatro sesiones encadenadas: tres de 9,5 horas y una corta final de unas 1,3 horas, reanudando siempre del *checkpoint* anterior.

Y aquí viene la cuenta que conviene hacer antes de lanzar nada, la **aritmética de la cuota**:

- Mediciones de humo: unas 0,5 horas de GPU.
- Tres sesiones completas: 3 × 9,5 = 28,5 horas.
- Sesión corta de cierre: unas 1,3 horas.
- **Total: en torno a 30 horas** (la suma nominal de límites da unas 30,3; el consumo que Kaggle imputó cupo en la cuota semanal y ninguna sesión se cortó por cuota).

Dos cosas que no consumen cuota y que mucha gente confunde: **esperar en la cola no consume cuota** —consume calendario, que es distinto— y **la sesión de CPU que prepara los datos tampoco cuenta** contra la cuota de GPU. En ROOT la cuota se renovaba el 2 de enero de 2027 a la 01:00, hora de Madrid, y ni siquiera hizo falta esperar a esa renovación: la cadena cerró el 29 de diciembre con la cuota de esa misma semana. Si tu cuenta no sale tan justa, no pasa nada: entrenas hasta donde llegue la cuota, y al renovarse relanzas reanudando del *checkpoint*. Nada se pierde; solo se espera.

Una última lección de esta fase, aprendida en carne propia: **descarga las métricas y el respaldo del *checkpoint* antes de lanzar la siguiente sesión**. La API de Kaggle solo expone la salida de la última versión de un cuaderno; al lanzar la tercera sesión de ROOT, las métricas exactas de la segunda dejaron de ser descargables por API. No se perdieron —la sesión siguiente las copiaba junto al *checkpoint* y se recuperaron después—, pero durante un día no pudimos publicar las cifras exactas de esa sesión. Si la cola te lo permite, descarga primero y lanza después.

En ROOT, además, la cadena entera se lanzó **en lote**, con autorización expresa de Jon para que siguiera encadenando sesiones aunque él estuviera fuera, con una vigilancia automática cada 30 minutos que comprobaba el estado, publicaba la curva real en el aula tras cada sesión y solo avisaba con hitos reales o problemas. No necesitas llegar a tanto: puedes lanzar cada sesión a mano. Pero sí necesitas las reglas que esa vigilancia seguía: nunca dos sesiones de GPU a la vez, nunca cancelar por cola larga, y ante un error, leer el registro completo antes de relanzar.

## Paso 7. Cuantizar tu modelo

Con el entrenamiento terminado y el *checkpoint* final a salvo fuera de Kaggle, llega el paso del capítulo 12: convertir a GGUF cuantizando en Q8 y en Q4.

Comprueba los tamaños reales de tus ficheros y compáralos con las estimaciones. Para ROOT esperábamos unos 154 MB en Q8; el fichero real Q8_0 ocupó 155.297.280 bytes, con 110 tensores. El Q4_K_M de 90-100 MB estimados resultó imposible, porque la dimensión 896 no es múltiplo de 256: comprueba ese detalle en tu arquitectura antes de prometer un formato. La velocidad medida en CPU fue de 105,7 tokens por segundo en español y 109,2 en inglés, con unos 216 MiB de RAM. Anota las tuyas en tu diario: son tus primeras medidas propias, no estimaciones de un libro.

Prueba ambas versiones con las mismas frases y juzga por ti mismo si notas diferencia. Esa comparación, hecha con tus ojos, vale más que cualquier tabla.

## Paso 8. Desplegar en un servidor modesto

Por último, pon tu modelo a vivir en algún sitio.

La opción de este libro es un servidor gratuito de Oracle con procesador ARM, como viste en el capítulo 13: contenedor para la aplicación, nginx de portero, llama.cpp como reproductor y una cola de un usuario. Pero cualquier servidor modesto con unos cientos de megabytes libres puede servir, e incluso tu propio ordenador si solo quieres usarlo en casa.

- Limita la longitud de las respuestas y el tiempo de espera.
- Protege el servicio frente a abusos básicos.
- Mide la velocidad real en el procesador donde vivirá, no la estimes: hasta medirla, di que está por medir.
- Si algo no está listo, dilo en la propia página en lugar de fingir. El aula de ROOT mostró «aún no ha nacido» mientras no hubo modelo, sin respuestas simuladas.

## Errores y cuellos de botella frecuentes

Para que no te pillen por sorpresa, estos son los tropiezos más habituales, varios de ellos vividos en ROOT:

**La cola.** Es el cuello de botella número uno en servicios gratuitos. No puedes acelerarla; sí puedes planificarla. Recuerda que esperar en cola no consume cuota. Lanza las sesiones con antelación y ten siempre otra tarea útil que hacer mientras esperas: leer el siguiente capítulo, por ejemplo.

**Quedarte sin memoria GPU (OOM).** Si el micro-lote es demasiado grande, la sesión muere en el primer paso. Reduce el micro-lote y compensa con acumulación: procesas los mismos tokens por paso, en trozos que sí caben.

**Medir tarde.** Decidir tamaño y tokens sin medición de humo es apostar tu cuota a una estimación. En ROOT la primera configuración iba a 10.921 tokens por segundo y la optimizada a 28.375: sin medir, habríamos recortado el proyecto sin necesidad, o lanzado un entrenamiento que no cabía en la semana.

**La cuota.** Treinta horas semanales de GPU parecen mucho hasta que un entrenamiento mal lanzado se come diez. Haz la aritmética antes: mediciones + sesiones completas + sesión de cierre, y deja margen. La sesión de humo existe para proteger tu cuota. Úsala.

**Lanzar la siguiente sesión sin descargar.** La API solo expone la salida de la última versión. Descarga métricas y respaldo del *checkpoint* antes de lanzar la siguiente, o tus cifras exactas quedarán temporalmente inaccesibles.

**El disco de 20 GB.** Datos, checkpoints y ficheros temporales compiten por el mismo espacio. Guarda solo los *checkpoints* que necesites, borra lo temporal y comprueba el espacio antes de cada sesión.

**Las licencias.** Entrenar con datos sin licencia clara puede convertir tu proyecto en algo que no puedes compartir. Documenta tus fuentes desde el primer día, y si una fuente da menos de lo previsto —como las matemáticas de ROOT—, regístralo y decide con números.

**El token filtrado.** Si subes tu token a GitHub por accidente, revócalo de inmediato. Los programas automáticos escanean repositorios públicos buscando claves.

**Cambiarlo todo a la vez.** Reproduce primero la receta conocida. Cuando funcione, experimenta de uno en uno.

**Esperar un modelo comercial.** Tu modelo de unos 145 millones de parámetros será limitado y cometerá errores. Es un modelo base: continúa texto, no obedece instrucciones como un asistente. Eso no es un fracaso: es su tamaño y su naturaleza. El éxito es que lo has construido tú y entiendes por qué hace lo que hace.

## Lista de comprobación final

Antes de dar tu proyecto por terminado, repasa esta lista:

- [ ] Cuenta de Kaggle verificada y cuota controlada, con su aritmética hecha.
- [ ] Código en tu repositorio, sin ningún token ni clave dentro.
- [ ] Datos con licencias claras y mezcla documentada, incluidos los matices.
- [ ] Sesión de humo hecha, con velocidad medida en tokens por segundo y variantes probadas.
- [ ] Entrenamiento reanudable, con *checkpoints* guardados, probados y respaldados fuera de la plataforma.
- [ ] Métricas descargadas antes de lanzar cada sesión siguiente.
- [ ] Curva de pérdida registrada en tu diario.
- [ ] Modelo cuantizado en Q8 y Q4, con tamaños reales anotados.
- [ ] Comparación de calidad entre formatos, con ejemplos.
- [ ] Despliegue en servidor modesto, con cola y límites.
- [ ] Velocidad de respuesta medida, no estimada.
- [ ] Diario de elaboración actualizado, con errores incluidos.

Si marcas todas las casillas, habrás hecho algo que muy poca gente ha hecho: construir un modelo de lenguaje completo, de principio a fin, sin gastar dinero en infraestructura. ROOT lo hizo en tres días de calendario, del 27 al 29 de diciembre de 2026, con en torno a 30 horas de GPU gratuita. Tu ritmo puede ser otro, y está bien: lo importante es que cada número de tu diario sea medido, no imaginado.
