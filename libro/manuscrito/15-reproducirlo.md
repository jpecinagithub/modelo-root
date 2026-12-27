# Capítulo 15. Reproducirlo tú: tu propio modelo con servicios gratuitos

## La promesa de este capítulo

Este es el capítulo que convierte el libro en un taller.

Hasta aquí has leído cómo se construye el Modelo ROOT. Ahora te propongo construir el tuyo. No uno parecido en teoría, sino el mismo camino, con las mismas herramientas gratuitas, hasta tener un modelo entrenado por ti, cuantizado y funcionando en un servidor modesto.

No te voy a engañar: lleva tiempo. No por dificultad técnica extrema, sino porque los servicios gratuitos funcionan con colas y cuotas, y el entrenamiento de un modelo, incluso pequeño, se mide en horas de tarjeta gráfica repartidas en varias sesiones. Si buscas un resultado en una tarde, este no es tu capítulo. Si buscas entender de verdad cómo nace un modelo, es exactamente tu capítulo.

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

El entrenamiento necesita datos: en el caso de ROOT, 3.000 millones de tokens con una mezcla del 55 % en inglés, 35 % en español y 10 % de matemáticas, y cero código, por no disponer de una fuente de código con licencia clara. Esa mezcla fue una decisión delegada y razonada, no un capricho: bilingüe porque el aula lo es, matemáticas para darle algo de estructura numérica, y nada de código porque la licencia manda.

Tú puedes mantener esa mezcla o diseñar la tuya, pero respeta siempre las licencias de las fuentes. Que un texto esté en internet no significa que puedas entrenar con él. Busca conjuntos de datos con licencia clara para este uso y anota de dónde sale cada cosa en tu diario.

La preparación de datos —descargar, limpiar, mezclar y tokenizar— no necesita tarjeta gráfica. Se hace en una **sesión de CPU** de Kaggle, que es más fácil de conseguir que una de GPU y no consume tu cuota gráfica. El resultado es un conjunto de ficheros binarios de tokens, listos para entrenar.

Ojo con el disco: el espacio de trabajo en Kaggle ronda los **20 GB**. Tres mil millones de tokens, guardados de forma eficiente, ocupan varios gigabytes. Planifica qué guardas, borra lo temporal y no intentes tenerlo todo a la vez. El disco lleno a mitad de sesión es uno de los errores más comunes y más tontos.

## Paso 5. La sesión de humo

Antes del entrenamiento serio, haz una **sesión de humo**: una prueba corta, de minutos, cuyo único objetivo es comprobar que todo el circuito funciona.

El nombre viene de la electrónica: conectas el aparato y miras si sale humo. Si no sale, probablemente está bien conectado.

En tu sesión de humo deberías verificar:

- Que el código arranca sin errores en la GPU asignada.
- Que los datos se cargan y los tokens tienen la forma esperada.
- Que el modelo entrena unos pasos y la pérdida se mueve.
- Que se guarda un *checkpoint* y se puede volver a cargar.
- Cuántos tokens por segundo procesa la máquina. Este número es tu velocímetro: con él podrás estimar cuánto tardará el entrenamiento completo.

Este último punto es clave. ROOT se diseñó con una estimación: 3.000 millones de tokens en dos tarjetas T4 podrían llevar entre 19 y 33 horas de GPU. Si la medición de humo confirma un ritmo alto, el plan cabe en unas tres jornadas de sesiones; si el ritmo es bajo, toca recortar tokens o bajar el tamaño del modelo antes que entregar tarde o quedarse a medias. Tú deberías hacer la misma cuenta con tu medición real, no con la esperanza.

## Paso 6. Sesiones de GPU reanudables

Kaggle ofrece dos tarjetas gráficas T4 en sus sesiones gratuitas, con unas **30 horas semanales** de cuota y sesiones de hasta unas 12 horas. Nuestro entrenamiento completo no cabe necesariamente en una sola sesión, y además una sesión puede cortarse.

Por eso el entrenamiento se diseña **reanudable**:

- Cada cierto tiempo se guarda un *checkpoint* completo: parámetros, estado del optimizador y paso actual.
- Al arrancar una sesión nueva, el código busca el último *checkpoint* y continúa desde ahí.
- Si una sesión muere, pierdes como mucho el tramo desde el último guardado, no todo el trabajo.

Piensa en ello como en escribir una novela guardando cada capítulo: si se va la luz, no pierdes el libro.

## Paso 7. Cuantizar tu modelo

Con el entrenamiento terminado y el *checkpoint* final a salvo, llega el paso del capítulo 12: convertir de safetensors a GGUF cuantizando en Q8 y en Q4.

Comprueba los tamaños reales de tus ficheros y compáralos con las estimaciones. Para ROOT esperábamos unos 154 MB en Q8 y unos 90-100 MB en Q4. Si tu modelo es del mismo tamaño, tus cifras deberían parecerse. Anota las tuyas en tu diario: son tus primeras medidas propias, no estimaciones de un libro.

Prueba ambas versiones con las mismas frases y juzga por ti mismo si notas diferencia. Esa comparación, hecha con tus ojos, vale más que cualquier tabla.

## Paso 8. Desplegar en un servidor modesto

Por último, pon tu modelo a vivir en algún sitio.

La opción de este libro es un servidor gratuito de Oracle con procesador ARM, como viste en el capítulo 13: contenedor para la aplicación, nginx de portero, llama.cpp como reproductor y una cola de un usuario. Pero cualquier servidor modesto con unos cientos de megabytes libres puede servir, e incluso tu propio ordenador si solo quieres usarlo en casa.

- Limita la longitud de las respuestas y el tiempo de espera.
- Protege el servicio frente a abusos básicos.
- Si algo no está listo, dilo en la propia página en lugar de fingir.

## Errores y cuellos de botella frecuentes

Para que no te pillen por sorpresa, estos son los tropiezos más habituales:

**La cola.** Es el cuello de botella número uno en servicios gratuitos. No puedes acelerarla; sí puedes planificarla. Lanza las sesiones con antelación y ten siempre otra tarea útil que hacer mientras esperas: leer el siguiente capítulo, por ejemplo.

**La cuota.** Treinta horas semanales de GPU parecen mucho hasta que un entrenamiento mal lanzado se come diez. La sesión de humo existe para proteger tu cuota. Úsala.

**El disco de 20 GB.** Datos, checkpoints y ficheros temporales compiten por el mismo espacio. Guarda solo los *checkpoints* que necesites, borra lo temporal y comprueba el espacio antes de cada sesión.

**Las licencias.** Entrenar con datos sin licencia clara puede convertir tu proyecto en algo que no puedes compartir. Documenta tus fuentes desde el primer día.

**El token filtrado.** Si subes tu token a GitHub por accidente, revócalo de inmediato. Los programas automáticos escanean repositorios públicos buscando claves.

**Cambiarlo todo a la vez.** Reproduce primero la receta conocida. Cuando funcione, experimenta de uno en uno.

**Esperar un modelo comercial.** Tu modelo de unos 145 millones de parámetros será limitado y cometerá errores. Eso no es un fracaso: es su tamaño. El éxito es que lo has construido tú y entiendes por qué hace lo que hace.

## Lista de comprobación final

Antes de dar tu proyecto por terminado, repasa esta lista:

- [ ] Cuenta de Kaggle verificada y cuota controlada.
- [ ] Código en tu repositorio, sin ningún token ni clave dentro.
- [ ] Datos con licencias claras y mezcla documentada.
- [ ] Sesión de humo hecha, con velocidad medida en tokens por segundo.
- [ ] Entrenamiento reanudable, con *checkpoints* guardados y probados.
- [ ] Curva de pérdida registrada en tu diario.
- [ ] Modelo cuantizado en Q8 y Q4, con tamaños reales anotados.
- [ ] Comparación de calidad entre formatos, con ejemplos.
- [ ] Despliegue en servidor modesto, con cola y límites.
- [ ] Velocidad de respuesta medida, no estimada.
- [ ] Diario de elaboración actualizado, con errores incluidos.

Si marcas todas las casillas, habrás hecho algo que muy poca gente ha hecho: construir un modelo de lenguaje completo, de principio a fin, sin gastar dinero en infraestructura.