# Capítulo 6. Los datos: la despensa del modelo

## Un cocinero es tan bueno como su despensa

Puedes tener la mejor cocina del barrio, los cuchillos más afilados y la técnica más depurada. Si tu despensa solo contiene patatas, tus platos sabrán a patata. Con un modelo de lenguaje pasa exactamente lo mismo.

En los capítulos anteriores hemos visto la cocina: los parámetros, las capas, la atención. Todo eso es el recipiente. Pero lo que el modelo aprende —las palabras que conoce, los temas de los que puede hablar, el estilo con el que escribe— viene de los textos con los que se entrena. Los datos deciden la calidad. Un modelo entrenado con textos cuidados y variados escribirá con soltura; uno entrenado con basura repetida producirá basura con mucha confianza.

Por eso, antes de entrenar nada, hay que responder a una pregunta aparentemente sencilla: ¿qué metemos en la despensa, y en qué proporción? A esa proporción la llamamos **la mezcla**.

## La mezcla de ROOT: 55 / 35 / 10

ROOT es un modelo **bilingüe**, pensado para funcionar en español y en inglés. Su objetivo de entrenamiento es de **3.000 millones de tokens**. Recuerda que un token es un trozo de palabra: a veces una palabra entera, a veces media. Tres mil millones de esos trozos, repartidos así:

| Ingrediente | Proporción | Tokens |
|---|---|---|
| Inglés | 55 % | 1.650 millones |
| Español | 35 % | 1.050 millones |
| Matemáticas | 10 % | 300 millones |
| Código de programación | 0 % | Nada |

Fíjate en que la tabla suma: 1.650 + 1.050 + 300 = 3.000 millones. En un proyecto así, las cuentas tienen que cuadrar antes de empezar, porque cada token cuesta tiempo de entrenamiento, y el tiempo, como veremos, es el recurso más escaso.

## ¿Por qué más inglés que español?

Si el autor es español y el modelo es bilingüe, ¿por qué no mitad y mitad? Hay dos razones, una práctica y una de aprendizaje.

La razón práctica: hay mucho más texto bueno y libremente utilizable en inglés que en español. Las grandes colecciones de textos educativos filtrados —de las que hablaremos en el capítulo siguiente— nacieron en inglés. Encontrar 1.650 millones de tokens de inglés de calidad, con licencia clara, es relativamente fácil. Encontrar la misma cantidad en español, con la misma calidad y la misma claridad legal, es bastante más difícil.

La razón de aprendizaje es más sutil y muy bonita: lo que el modelo aprende en un idioma le ayuda en el otro. Aprender a razonar, a estructurar una explicación o a seguir el hilo de una historia en inglés también mejora su español, porque gran parte de esas habilidades no dependen del idioma, sino de cómo se organizan las ideas. Es como una persona bilingüe: lo que aprende leyendo en un idioma enriquece también su manera de expresarse en el otro.

Eso sí: que el inglés ayude no significa que el español pueda ser un adorno. Y aquí entra la segunda idea importante de este capítulo.

## La masa crítica del español

Imagina que quieres aprender a cocinar solo mirando vídeos. Si ves diez vídeos, sabrás cuatro cosas sueltas. Si ves mil, empezarás a ver patrones: cómo se sofríe, cuándo se sala, qué combina con qué. Hay un punto, una **masa crítica**, a partir del cual el aprendizaje despega.

Con un idioma pasa igual. Si el español fuera, pongamos, un 5 % de la mezcla, el modelo lo trataría como una curiosidad: sabría algunas palabras, pero escribiría un español torpe, con giros calcados del inglés. Para que el español sea de verdad una de sus dos lenguas —con su gramática, sus expresiones y su ritmo—, necesita una presencia seria en la despensa.

El 35 % elegido, esos 1.050 millones de tokens, busca exactamente eso: superar con holgura la masa crítica del español sin renunciar a la ayuda que aporta el inglés. Es una decisión de diseño, tomada antes de entrenar y con los números sobre la mesa. Cuando el modelo esté entrenado, podremos comprobar si la proporción fue acertada: si el español sale flojo, la siguiente versión de la mezcla deberá darle más peso. Así funciona la ingeniería honesta: se decide, se mide y se corrige.

## Matemáticas sí, código no

La mezcla incluye un 10 % de matemáticas: 300 millones de tokens de problemas, explicaciones y razonamientos con números. ¿Por qué? Porque las matemáticas enseñan algo que el texto normal enseña peor: seguir una cadena de pasos sin saltarse ninguno. Un modelo que ha visto muchos razonamientos ordenados tiende a ser más ordenado también cuando razona con palabras. Es, si quieres, el entrenamiento de lógica de la despensa.

En cambio, hay un ingrediente que brilla por su ausencia: **cero código**. Ni una línea de programación en los datos de entrenamiento.

No es porque el código sea malo. Los modelos que aprenden código suelen razonar mejor, por la misma razón que las matemáticas. El problema es otro: no se encontró una fuente de código con una **licencia clara** que permitiera usarla con tranquilidad en un proyecto abierto como este. El código que circula por internet pertenece a sus autores, cada repositorio tiene sus condiciones, y mezclar millones de ficheros de procedencias distintas sin poder garantizar los permisos es justo lo que este proyecto quiere evitar.

La decisión fue, por tanto, deliberada y se tomó con la cabeza fría: matemáticas sí, porque hay fuentes claras; código no, porque no las hay. En el capítulo siguiente veremos qué significa eso de «licencia clara» y por qué importa tanto.

## 3.000 millones de tokens, en perspectiva

Las cifras grandes se nos escapan de las manos. Pongamos los 3.000 millones de tokens en términos humanos. Las equivalencias siguientes son **estimaciones**, útiles para imaginar, no medidas exactas:

- Un token viene a ser, a ojo, tres cuartos de palabra. Así que 3.000 millones de tokens son, aproximadamente, unos **2.250 millones de palabras**.
- Una página de un libro normal tiene unas 300 palabras. Estamos hablando, por tanto, de unos **7,5 millones de páginas**.
- Un libro grueso tiene unas 300 páginas. La despensa de ROOT equivale, en números redondos, a unos **25.000 libros** gruesos.

Veinticinco mil libros. Una biblioteca de barrio entera, leída token a token. Y aun así, ROOT es un modelo pequeño: los grandes modelos comerciales se entrenan con cantidades que son decenas o cientos de veces mayores. La escala de esta industria es difícil de asimilar, y por eso conviene tener siempre a mano comparaciones como estas.

Otra forma de verlo: esos 3.000 millones de tokens, una vez convertidos en números y guardados de forma compacta, ocupan **6 GB**, más o menos lo que una película en alta definición. Toda la biblioteca, en un fichero que cabría en un pendrive corriente. En el capítulo siguiente veremos cómo se guarda exactamente.

## ¿Cuántos datos necesita un modelo? La regla de Chinchilla

Una pregunta natural: ¿por qué 3.000 millones y no 300 millones, o 30.000 millones? ¿Hay alguna regla?

La hay, y tiene un nombre simpático: **Chinchilla**, por un modelo de investigación que la popularizó. La regla dice, en versión sencilla, que para entrenar bien un modelo conviene darle unos **20 tokens por cada parámetro**.

Piensa en los mandos de la mesa de mezclas. Si tienes pocos mandos y les das una cantidad enorme de ejemplos, los mandos se saturan: el modelo memoriza en lugar de aprender, como un estudiante que se aprende el examen de memoria sin entender la materia. Si tienes muchísimos mandos y pocos ejemplos, la mayoría de los mandos apenas se mueven: has construido una mesa gigante para mezclar una sola canción.

El equilibrio está en el medio: unos 20 tokens por parámetro. ROOT tiene casi 145 millones de parámetros. Multiplica: 145 millones × 20 ≈ 2.900 millones de tokens. Y ahí está la respuesta: el objetivo de 3.000 millones de tokens no es un número redondo elegido al azar, es el que marca la regla de Chinchilla para un modelo de este tamaño. Ni despensa vacía ni despensa desbordada: la justa para los mandos que hay.

Conviene ser honesto: es una regla práctica, una guía aproximada nacida de experimentos, no una ley de la física. Pero es la mejor brújula que tenemos para no desperdiciar ni datos ni tiempo de entrenamiento.

## El examen que nunca se estudia: la validación

Queda una pieza pequeña pero crucial: ¿cómo sabremos si el modelo está aprendiendo de verdad, o solo memorizando?

El truco es el mismo que en la escuela. Antes de entrenar, se aparta una pequeña parte de los textos —la **validación**— y esa parte **nunca** se usa para entrenar. Es el examen sorpresa: preguntas que el estudiante no ha visto jamás. Si el modelo mejora también en esos textos apartados, está aprendiendo de verdad. Si solo mejora en los textos de entrenamiento, está memorizando, y hay que corregir el rumbo.

En ROOT, la validación se guarda **separada por idioma**: un conjunto de textos de examen en español y otro en inglés. Así podremos ver no solo si el modelo aprende, sino si aprende en las dos lenguas o si una se está quedando atrás. Si el examen de español sale peor que el de inglés, sabremos que la mezcla necesita ajustes en la siguiente ronda.

Es un detalle que no se ve desde fuera, pero marca la diferencia entre un proyecto serio y uno que se engaña a sí mismo. Medir con un examen que nunca se ha estudiado es la única forma honesta de saber dónde estamos.

## Lo que debes llevarte de este capítulo

- Los **datos deciden la calidad**: el modelo aprende lo que hay en su despensa.
- La mezcla de ROOT es **55 % inglés, 35 % español y 10 % matemáticas**, sobre 3.000 millones de tokens.
- Hay más inglés porque hay más texto bueno disponible y porque lo aprendido en un idioma ayuda al otro.
- El español, con 1.050 millones de tokens, supera su **masa crítica**: será una lengua de verdad, no un adorno.
- **Cero código**, por no haber una fuente con licencia clara; matemáticas sí, por la misma razón al revés.
- La regla de **Chinchilla** —unos 20 tokens por parámetro— explica el objetivo de 3.000 millones.
- La **validación** ES/EN, nunca entrenada, es el examen honesto que dirá si el modelo aprende o memoriza.

En el próximo capítulo abriremos la despensa y miraremos las etiquetas: de dónde salen esos textos, qué permisos traen y cómo se guardan y se mueven por el mundo.
