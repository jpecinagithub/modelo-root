# Capítulo 7. De dónde salen los textos: fuentes, licencias y la gran biblioteca

## Leer las etiquetas de la despensa

En el capítulo anterior llenamos la despensa: 55 % de inglés, 35 % de español, 10 % de matemáticas. Ahora toca mirar las etiquetas de cada producto. ¿Quién lo produjo? ¿Tenemos permiso para usarlo? ¿Podemos compartir el plato resultante con quien queramos?

Esas preguntas pueden parecer burocracia, pero son el corazón de un proyecto abierto. ROOT quiere ser un modelo que cualquiera pueda estudiar, descargar y reutilizar. Para que eso sea verdad, cada texto de su entrenamiento tiene que venir con un permiso claro. Nada de «lo encontré en internet y lo cogí».

## Qué es una licencia, sin jerga

Una **licencia** es, sencillamente, el permiso escrito que acompaña a una obra. Dice qué puedes hacer con ella: copiarla, modificarla, usarla en un proyecto comercial, compartirla… y bajo qué condiciones, como citar al autor o compartir tus mejoras en las mismas condiciones.

Piensa en la diferencia entre coger fruta de un huerto ajeno sin preguntar y comprarla en el mercado con su ticket. El ticket no es un papel inútil: es la prueba de que la fruta es tuya y de que puedes hacer con ella lo que quieras, incluso vender la mermelada. Una licencia clara es el ticket de los textos.

¿Por qué importa tanto en los modelos de lenguaje? Porque un modelo se entrena con millones de textos de miles de autores. Si esos textos se cogieron sin permiso, el modelo resultante queda en una situación incómoda: nadie sabe si puede usarse, compartirse o venderse. Las grandes empresas a menudo entrenan con datos cuya procedencia no cuentan, y eso ha generado pleitos y desconfianza. Un proyecto pequeño y abierto no puede permitirse esa niebla: necesita que cada ingrediente tenga su etiqueta en regla.

## Las fuentes de ROOT

Con ese criterio, la despensa de ROOT se llenó de fuentes conocidas, públicas y con licencia clara. Y ahora que el entrenamiento terminó —el 29 de diciembre de 2026—, podemos dar las cantidades reales que entró de cada una, en tokens únicos:

- **FineWeb-Edu**, para buena parte del inglés: **1.200 millones de tokens**. Es una gran colección de textos de la web filtrados con un criterio educativo: se quedan los textos que parecen de un libro de texto o de una buena explicación, y se descartan los anuncios, las listas sin sentido y el ruido. Su licencia es **ODC-By**, que en lenguaje llano significa: úsalo, incluso comercialmente, citando la fuente.
- **FineWeb-2**, en su parte en español: **840 millones de tokens**, con la misma filosofía y la misma licencia ODC-By. Es la gran cantera del español.
- **Cosmopedia**: **300 millones de tokens** en inglés. Es una colección de textos educativos generados expresamente para enseñar —explicaciones, ejemplos, ejercicios— con licencia **Apache-2.0**, una de las más permisivas y conocidas del mundo del software abierto: úsalo casi como quieras, manteniendo el aviso de licencia.
- **Wikipedia en inglés y en español**: **151 millones de tokens** de la inglesa y **211 millones** de la española, con licencias **CC BY-SA** y **GFDL**. En resumen: puedes usarla citando la fuente y compartiendo lo derivado en las mismas condiciones. Es el ingrediente «cultura general» de la mezcla.
- **Matemáticas**: **164 millones de tokens únicos** de su fuente con licencia clara. Aquí la despensa se quedó corta respecto al plan de 300 millones, porque esa fuente se agotó; el mezclador rebobinó esos textos unas 1,8 veces para llenar el 10 % de la mezcla, como se contó en el capítulo anterior.

Las cuentas cuadran con lo visto en el capítulo 6: en inglés, 1.200 + 300 + 151 = **1.651 millones** de tokens únicos; en español, 840 + 211 = **1.051 millones**; y con los 164 de matemáticas, el total único fue de **2.866 millones**. Aparte quedaron, intocables, los textos de examen de validación: 2,15 millones de tokens en inglés y 2,25 millones en español, que nunca entraron en el entrenamiento.

Fíjate en el patrón: ninguna fuente es secreta, todas se pueden consultar, y cualquiera podría repetir la receta. Esa transparencia es parte del proyecto, no un adorno. Si mañana alguien quiere entrenar su propio ROOT, sabrá exactamente qué entró en la despensa, y cuánto de cada cosa.

## Hugging Face: la biblioteca pública de la inteligencia artificial

¿Y dónde se guardan y se comparten estas colecciones? En gran parte, en **Hugging Face**, una plataforma que funciona como la gran biblioteca pública de la inteligencia artificial.

Imagina una biblioteca donde, en lugar de libros, hay modelos y conjuntos de datos. Cualquiera puede entrar, buscar en el catálogo, leer la ficha de cada obra —qué contiene, de dónde salió, qué licencia tiene— y descargarla. Las universidades, las empresas y los aficionados publican allí sus trabajos, y los demás los reutilizan. FineWeb, Cosmopedia y Wikipedia en sus versiones preparadas para entrenar viven en esa biblioteca, listos para quien los necesite.

Para un proyecto como ROOT, esto lo cambia todo. Hace unos años, reunir los 2.866 millones de tokens únicos de texto limpio que ROOT leyó habría exigido meses de trabajo y recursos de empresa grande. Hoy, gracias a la biblioteca pública, una persona puede apoyarse en el trabajo de limpieza que otros ya hicieron y compartirlo, concentrándose en lo que quiere aprender y construir.

## La manguera: leer sin descargar el océano

Hay un problema práctico: esas colecciones son enormes, mucho más grandes de lo que ROOT necesita. FineWeb entero ocuparía un disco tras otro. Descargarlo todo para quedarse con una parte sería como vaciar un embalse para llenar una botella.

La solución es el **streaming**, que aquí llamaremos con cariño **la manguera**. En lugar de descargar la colección completa, el programa abre una conexión y va recibiendo los textos poco a poco, como quien bebe de una manguera: trago a trago, sin necesidad de un depósito gigante.

Los textos viajan en un formato llamado **Parquet**, pensado para guardar tablas enormes de forma compacta. Por dentro, un fichero Parquet está dividido en bloques llamados **row-groups**: imagina un libro gordo encuadernado por fascículos. La manguera puede pedir fascículo a fascículo, y el programa va procesando cada uno: convierte los textos en tokens, los guarda, y sigue con el siguiente.

Y lo mejor: cuando se alcanza el objetivo —por ejemplo, los 1.051 millones de tokens únicos en español que finalmente entraron—, se cierra el grifo y se para. Ni un token más. Así se llenó la despensa con exactamente lo que marcaba la receta, sin descargar océanos ni quedarse corto, salvo en las matemáticas, donde la fuente con licencia clara se agotó en 164 millones de tokens únicos.

## Los formatos: cada cosa en su envase

En este proyecto aparecen varios formatos de fichero, y conviene no confundirlos. Cada uno es un envase para una cosa distinta:

| Formato | Qué guarda | Analogía |
|---|---|---|
| **Parquet** | Las colecciones de textos en la biblioteca | Los fascículos del libro gordo |
| **JSONL** | Textos sueltos, uno por línea, fáciles de leer | Fichas en una caja, una por tarjeta |
| **Binarios uint16** | Los tokens ya convertidos en números | La despensa ya pesada y envasada al vacío |
| **safetensors** | Los parámetros del modelo entrenado | La mesa de mezclas con los mandos en su sitio |
| **GGUF** | El modelo listo para ejecutarse en un ordenador normal | El plato envasado, listo para calentar |

Dos de ellos merecen una frase más. Los **binarios uint16** son el resultado de tokenizar la mezcla completa: unos 3.000 millones de tokens, cada uno guardado como un número de dos bytes, ocupan **6 GB**. Es el fichero que el entrenamiento fue leyendo paso a paso —11.444 pasos hasta terminar, el 29 de diciembre de 2026—, como quien repasa el mismo libro de ejercicios. Y **safetensors** es el formato moderno y seguro en el que quedaron guardados los 144.988.032 mandos ya ajustados, mientras que **GGUF** es su versión empaquetada para que programas como llama.cpp lo ejecuten en un ordenador corriente, como vimos en el capítulo de la arquitectura: esa es la vía del despliegue en Oracle completado el 29 de diciembre.

## GitHub guarda el código, no la despensa

El código de ROOT vive en **GitHub**, en el repositorio github.com/jpecinagithub/modelo-root, abierto para que cualquiera lo lea. GitHub es, en esencia, la biblioteca del código: guarda programas con su historial de cambios, como un cuaderno donde cada versión queda registrada y se puede volver atrás.

¿Por qué no subir también los datos al repositorio? Por tres razones sencillas. Primera, el tamaño: 6 GB de tokens y colecciones aún mayores no caben razonablemente en un repositorio de código. Segunda, la naturaleza: GitHub está pensado para código que cambia línea a línea, no para ficheros gigantes que nunca cambian. Y tercera, la más importante: los datos ya tienen su casa en la biblioteca pública, con sus licencias y sus fichas. Duplicarlos en otro sitio solo crearía confusión sobre cuál es la copia buena.

La regla queda así: **el código, en GitHub; los datos, en la biblioteca; y en el repositorio, las instrucciones para reconstruir la despensa** a partir de las fuentes. Quien quiera repetir el experimento no necesita que le manden 6 GB: le basta seguir la receta.

## Las grandes empresas y la biblioteca pública

Para cerrar, merece la pena mirar el contraste con cómo trabajan las grandes empresas de inteligencia artificial, porque ayuda a entender qué clase de proyecto es ROOT.

Una gran empresa suele tener su **despensa propia y cerrada**: textos comprados, acuerdos con editoriales, datos de sus propios servicios. Además, fabrica **datos sintéticos**, es decir, textos generados por otros modelos más grandes para enseñar al nuevo, como un profesor que escribe ejercicios a medida. Y emplea a miles de **anotadores**, personas que leen respuestas del modelo y marcan cuáles son buenas y cuáles no, para afinar su comportamiento.

Todo eso funciona —los resultados están a la vista—, pero tiene un coste: nadie de fuera puede ver la despensa, ni repetir la receta, ni comprobar qué entró en el modelo. Tienes que fiarte.

ROOT juega en la liga contraria, a propósito. Despensa de la biblioteca pública, licencias claras, código abierto, mezcla publicada con sus porcentajes y sus cuentas. El modelo resultante es mucho más modesto que los de las grandes empresas, eso nadie lo discute: 144.988.032 parámetros, un error final de validación de 3,1707 en español y 3,1062 en inglés, y su despliegue en un servidor modesto completado el 29 de diciembre de 2026, respondiendo en CPU a más de 100 tokens por segundo medidos. Pero todo lo que hay dentro se puede mirar, y eso, para aprender, vale oro. Un modelo que puedes abrir entero enseña más que diez modelos gigantes que solo puedes admirar desde fuera.

## Lo que debes llevarte de este capítulo

- Una **licencia** es el permiso escrito que acompaña a una obra; sin ella, un modelo abierto nace con niebla legal.
- ROOT se entrenó con fuentes públicas y claras: **FineWeb-Edu** (1.200 M de tokens) y **FineWeb-2** en español (840 M), ambas ODC-By; **Cosmopedia** (300 M, Apache-2.0); **Wikipedia** en inglés (151 M) y en español (211 M), CC BY-SA y GFDL; y 164 M únicos de matemáticas, rebobinados unas 1,8 veces. Total único: 2.866 millones de tokens.
- **Hugging Face** es la gran biblioteca pública donde viven esas colecciones.
- Con la **manguera** (streaming Parquet, fascículo a fascículo) se toma solo lo que marca la receta y se para al llegar al objetivo.
- Cada formato guarda una cosa: Parquet, JSONL, binarios uint16 de 6 GB, safetensors y GGUF.
- **GitHub** guarda el código; los datos se quedan en la biblioteca, y el repo guarda la receta para reconstruirlos.
- Frente a la despensa cerrada de las grandes empresas, ROOT apuesta por la transparencia total.

Con la despensa llena y etiquetada, llegó lo más emocionante: encender el horno. En el próximo bloque veremos dónde y cómo se entrenó ROOT sin gastar un euro en computación, hasta completar sus 11.444 pasos el 29 de diciembre de 2026.
