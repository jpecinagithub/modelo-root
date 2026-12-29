# Capítulo 3. El token y el tokenizador

## La pieza con la que trabaja el modelo

En el capítulo anterior dijimos que un modelo de lenguaje predice «la siguiente pieza de texto». Ha llegado el momento de mirar esa pieza de cerca. Se llama **token**.

Un token es un trozo de texto: a veces una palabra entera, a veces un trozo de palabra, a veces un signo de puntuación o incluso un espacio pegado a lo siguiente. Como regla orientativa, un token equivale a unas tres cuartas partes de una palabra en promedio. Dicho de otro modo: cuatro tokens vienen a ser unas tres palabras.

¿Por qué no trabajar directamente con palabras enteras? Porque hay demasiadas. Solo en español, entre conjugaciones, plurales y palabras raras, el número de palabras distintas es inmenso, y siempre aparecería una nueva que el modelo no conoce. ¿Y por qué no trabajar letra a letra? Porque entonces las frases se harían larguísimas en piezas, y el modelo gastaría su memoria —recuerda: 1.024 piezas de contexto— en deletrear en lugar de pensar.

El token es el término medio: trozos lo bastante grandes para que el texto sea corto en piezas, y lo bastante pequeños para que cualquier palabra, por rara que sea, se pueda montar combinando trozos conocidos. Como las piezas de un juego de construcción: con un conjunto limitado de piezas se puede montar casi cualquier cosa.

## El tokenizador: las tijeras del modelo

Al programa que trocea el texto en tokens se le llama **tokenizador**. Es, literalmente, las tijeras con las que se corta todo lo que el modelo lee y todo lo que escribe.

El tokenizador hace dos trabajos:

- **Al leer:** convierte el texto que le das en una lista de tokens, y cada token en un número. El modelo, por dentro, solo ve números.
- **Al escribir:** hace el camino contrario. El modelo produce números, uno a uno, y el tokenizador los convierte de nuevo en trozos de texto que tú puedes leer.

El conjunto de todos los tokens posibles se llama **vocabulario**. En ROOT, el vocabulario tiene **32.768 tokens**. Ese número no es casual: es una potencia de dos, cómoda para los ordenadores, y es un tamaño razonable para un modelo bilingüe pequeño: lo bastante amplio para guardar trozos frecuentes del español y del inglés, y lo bastante contenido para no gastar demasiados parámetros solo en la lista de piezas.

El tokenizador definitivo de ROOT, con sus 32.768 tokens, quedó verificado antes del entrenamiento, y es el mismo que troceó los 2.999.975.936 tokens que el modelo leyó hasta terminar, el 29 de diciembre de 2026. Cada token del vocabulario tiene su número de identidad, como el número de una ficha en un archivador. Y cada token tendrá, además, su lista de números aprendida —su *embedding*, del que hablamos en el capítulo 1— que representa su significado en el mapa del modelo.

## BPE: aprender a trocear contando parejas

¿Cómo se decide qué trozos forman el vocabulario? No lo decide una persona con una lista a mano. Se aprende de los propios textos con un método llamado **BPE**, siglas del inglés *Byte Pair Encoding*, algo así como «codificación por parejas».

La idea es sencilla y bonita. Vamos a verla paso a paso con un ejemplo de juguete.

### Ejemplo paso a paso

Imagina que nuestro mundo entero de textos es esta frase repetida con variaciones:

> «la raíz, la raíz, la rama, la raíz»

**Paso 1: empezar por las letras.** Al principio, cada letra es un token: `l`, `a`, `r`, `a`, `í`, `z`… y también el espacio. Es un vocabulario diminuto, pero las frases quedan muy largas en piezas.

**Paso 2: contar parejas vecinas.** El método mira qué parejas de tokens aparecen juntas más a menudo. En nuestro ejemplo, la pareja `l` + `a` aparece muchísimo, porque «la» está en todas partes. También aparece mucho `r` + `a`, de «raíz» y «rama».

**Paso 3: fusionar la pareja más frecuente.** Se crea un token nuevo, `la`, que sustituye a la pareja `l` + `a` en todos los textos. El vocabulario crece en uno, y los textos se acortan un poco.

**Paso 4: repetir.** Se vuelve a contar parejas con los tokens ya fusionados. Ahora quizá la pareja más frecuente sea `la` + `␣` (el espacio), o `ra` + `í`. Se fusiona, se crea otro token, y así sucesivamente.

**Paso 5: parar en el tamaño elegido.** El proceso se repite miles de veces hasta que el vocabulario alcanza el tamaño deseado. En ROOT, hasta llegar a 32.768 tokens.

El resultado es un vocabulario a la medida de los textos de entrenamiento: los trozos frecuentes —«ción», «mente», «the», «ing», palabras enteras muy comunes— acaban siendo tokens únicos, mientras que las palabras raras quedan troceadas en piezas más pequeñas. Nadie ha tenido que decirle al sistema qué es una sílaba o una raíz gramatical: la frecuencia lo ha descubierto sola.

Fíjate en una consecuencia importante: el tokenizador aprende de la mezcla de textos que se le da. Como ROOT leyó 55 % en inglés, 35 % en español y 10 % de matemáticas, su vocabulario de 32.768 piezas se repartió entre esos tres mundos. Si el español tuviera muy poco peso en la mezcla, sus trozos serían peores y cada frase en español costaría más tokens. La mezcla no solo decide qué sabe el modelo: decide también con qué tijeras corta cada idioma.

## Un ejemplo real, medido

Dejemos el juguete y vayamos a una medida real del tokenizador de ROOT, tal como se puede comprobar en el probador del aula. Una advertencia de honestidad que este libro se ganó a pulso el 29 de diciembre de 2026: durante unas horas, el probador del aula y el chat usaron por error un tokenizador provisional de la primera oleada del proyecto en vez del definitivo entrenado en la sesión de datos. Ambos tenían 32.768 piezas, pero solo 345 compartían el mismo número de identidad, y el modelo respondió ensalada hasta que se corrigió (la historia completa está en el capítulo del chatbot). Los conteos de este capítulo están remedidos con el tokenizador definitivo, el que troceó los datos de entrenamiento; en el ejemplo que sigue, el resultado no cambió: 8 tokens en español y 9 en inglés, igual que con el provisional. Que el conteo coincidiera no significaba que las tijeras fueran las mismas: dos ficheros con el mismo tamaño no son el mismo fichero.

La frase:

> «La raíz del modelo crece en español.»

se trocea en **8 tokens**.

Su traducción al inglés:

> «The root of the model grows in Spanish.»

se trocea en **9 tokens**.

Es un resultado curioso y conviene no sacar conclusiones exageradas de una sola frase. Pero ilustra dos cosas. La primera: el tokenizador de ROOT trata bien al español, porque el español tiene un peso serio en su mezcla —un 35 %—, y no es un invitado de última hora. La segunda: contar tokens no es lo mismo que contar palabras. La frase española tiene 7 palabras y 8 tokens; la inglesa, 8 palabras y 9 tokens. El punto final también cuenta como pieza, y alguna palabra puede partirse en dos.

En el aula, en **https://jpecina.duckdns.org/root/**, hay un probador del tokenizador real del proyecto. Te invitamos a abrirlo ahora y a jugar:

- Escribe tu nombre y mira en cuántos trozos se parte.
- Escribe la misma frase en español y en inglés y compara el número de tokens.
- Escribe una palabra inventada y observa cómo, aun así, se monta con piezas conocidas.
- Escribe un número largo y fíjate en cómo se trocea, de lo que hablaremos en seguida.

Ese juego de cinco minutos enseña más sobre tokens que cualquier definición. Y es exactamente para eso para lo que existe el aula: para que cada idea del libro se pueda tocar.

El probador tiene además una ayuda pensada para comparar idiomas sin saber el otro: si escribes una frase, puede mostrarte su **traducción automática** entre español e inglés y trocear también la traducción. Conviene saber cómo funciona por dentro, sin dejar nada por entendido: la traducción la hace un servicio externo —principalmente **MyMemory**, con el servicio *gtx* de Google como reserva si el primero falla—, no el propio ROOT. Por eso el probador incluye una **nota de privacidad**: el texto que pides traducir viaja a ese servicio. Y una regla de honestidad del aula: si ningún servicio responde, el probador lo dice y **nunca se inventa una traducción**.

## Por qué el español puede salir más caro o más barato

En muchos modelos comerciales, escribir en español «cuesta» más que escribir en inglés, porque se cobra por token y el español se trocea en más tokens para decir lo mismo. ¿Por qué pasa eso?

La razón principal es el vocabulario. Si un tokenizador se ha entrenado sobre todo con texto en inglés, los trozos frecuentes del inglés serán tokens únicos y eficientes, mientras que el español tendrá que montarse con piezas más pequeñas y numerosas. Es como una despensa organizada para cocinar un tipo de comida: para ese menú todo está a mano; para otro menú, hay que improvisar con lo que hay.

En ROOT hemos intentado evitar ese desequilibrio de raíz —nunca mejor dicho— dando al español un 35 % de la mezcla. Aun así, hay factores que juegan en contra y conviene conocerlos:

- **Las tildes y la eñe.** Las letras acentuadas y la «ñ» son menos frecuentes en el conjunto total de textos, así que los trozos que las contienen tienden a ser más pequeños. «Raíz» o «español» pueden partirse donde «root» o «Spanish» no se parten.
- **Las palabras más largas.** El español tiende a palabras algo más largas que el inglés para decir lo mismo, y palabra más larga suele significar más trozos.
- **Las conjugaciones.** El español conjuga mucho: «crezco, creces, crece, crecemos…». Cada forma es un texto distinto que trocear, mientras que el inglés reutiliza más la misma forma.

Y también hay factores que pueden jugar a favor, como en nuestro ejemplo medido: si el vocabulario guarda bien los trozos frecuentes del español —«ción», «mente», «del», «una»—, muchas frases cotidianas se trocean de forma eficiente.

La lección general es esta: **el coste de un idioma en un modelo no es una ley de la naturaleza, es una decisión de diseño**. Depende de la mezcla de textos y del tamaño del vocabulario. En ROOT, esa decisión se ha tomado pensando en que el español sea ciudadano de primera, no traducción de segunda.

## Los números también son tokens

Queda una pieza del puzle: los números. Como el 10 % de la dieta de ROOT son matemáticas, importa mucho cómo se trocean las cifras.

Un número como `2026` podría ser un token único, si aparece con frecuencia, o partirse en `20` y `26`, o incluso cifra a cifra. Y esto no es un detalle menor: si los números se parten de forma irregular —por ejemplo, `123` en un trozo y `124` en dos—, al modelo le cuesta más descubrir las reglas de la aritmética, porque la «forma» de los números cambia sin patrón.

Por eso, al diseñar el tokenizador y la mezcla de matemáticas, se presta atención a que los números se troceen de manera regular y predecible. Es como enseñar a un niño a leer cantidades: si cada número se presentara con una grafía distinta cada vez, aprender a sumar sería mucho más difícil.

En el probador del aula puedes comprobarlo tú mismo: escribe cantidades de distinto tamaño, sumas sencillas y fechas, y mira cómo se parten. ROOT terminó de entrenar y se desplegó para el chat el 29 de diciembre de 2026. Cuando resuelve cuentas dentro del texto, parte de su acierto o de su torpeza viene de estas tijeras.

## Lo que el token explica y lo que no

Cerremos con una idea que te ahorrará confusiones futuras: el modelo no ve palabras, ni letras, ni frases. Ve tokens convertidos en números. Todo lo que «sabe» del idioma lo ha aprendido a través de esa ventana troceada.

Eso explica algunas torpezas famosas de los modelos de lenguaje. Si le pides que cuente las letras de una palabra, puede fallar: él no ve letras sueltas, ve trozos. Si le pides que rime, acierta a menudo pero no siempre: la rima vive en los sonidos, y él solo ha visto texto troceado. No es que sea despistado; es que su mundo de entrada tiene esa forma.

También explica por qué el contexto se mide en tokens y no en palabras: los 1.024 tokens de ventana de ROOT son unas 750 palabras, más o menos, según el idioma y el texto. Es una estimación orientativa, porque depende de cómo se trocee cada frase concreta.

| Concepto | En una frase |
|---|---|
| Token | Trozo de texto, unas tres cuartas partes de palabra |
| Tokenizador | Las tijeras que trocean el texto y lo vuelven a montar |
| BPE | Método que aprende los trozos fusionando parejas frecuentes |
| Vocabulario | La lista de trozos posibles: 32.768 en ROOT |
| Contexto | Cuántos tokens mira el modelo a la vez: 1.024 en ROOT |
| Ejemplo medido | «La raíz del modelo crece en español.» = 8 tokens |

Ya tenemos la primera pieza concreta del modelo entre las manos. Sabemos qué predice —el siguiente token—, con qué tijeras se corta el texto y por qué el español merece su sitio en el vocabulario. El siguiente paso natural es preguntarse de dónde salió todo ese texto que ROOT leyó, y cómo se preparó su dieta: la despensa de datos.
