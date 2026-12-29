# Capítulo 13. Despliegue en Oracle: un servidor gratuito y una cola de un usuario

## Primero, ¿qué significa «desplegar»?

Hasta ahora hemos hablado de entrenar el modelo y de adelgazarlo con la cuantización. Pero un modelo guardado en un fichero es como un libro cerrado en un cajón: existe, pero nadie puede leerlo.

**Desplegar** significa ponerlo en un sitio donde funcione de verdad, encendido y accesible, para que tú —y quien tú quieras— puedas usarlo desde el navegador. Es el paso de «lo tengo en mi ordenador» a «está vivo en internet».

En este capítulo te cuento dónde vive el aula, dónde quedó desplegado el Modelo ROOT, por qué ese sitio encaja con la filosofía del proyecto y qué límites honestos tiene. Porque los tiene, y es mejor conocerlos que descubrirlos.

El punto de partida ya cambió: el entrenamiento terminó el 29 de diciembre de 2026, en el paso 11.444 de 11.444, con 2.999.975.936 tokens y validación final ES 3,1707 / EN 3,1062. Ese mismo día, Jon autorizó la conversión a GGUF, el despliegue en Oracle y la apertura del chat, y todo ello quedó completado y verificado desde fuera.

## El servidor de Jon

Jon tiene un servidor en la nube de Oracle. Oracle es una empresa enorme de bases de datos y servicios en la nube, y como otras grandes compañías ofrece una capa gratuita: ciertos recursos sin coste, pensados para que pruebes su plataforma y, de paso, aprendas.

El servidor en cuestión es una máquina virtual —un ordenador simulado dentro de un ordenador físico mucho mayor— con estas características:

- **Procesador ARM de 4 núcleos.** ARM es la familia de procesadores de los móviles y de muchos ordenadores modernos; consume poca energía y rinde muy bien en tareas como la nuestra. Cuatro núcleos significa que puede hacer cuatro hilos de trabajo a la vez.
- **Presupuesto de 16 GB de memoria RAM.** Digo «presupuesto» porque es el marco con el que diseñamos: no queremos que ROOT necesite más que una parte razonable de esa memoria, porque no vive solo.
- **200 GB de disco**, de los que se midieron **144 GB libres**. Es decir, hay sitio de sobra para el modelo, sus copias y la aplicación del aula.
- **Sin tarjeta gráfica.** Todo el trabajo lo hará el procesador. Por eso el capítulo anterior importaba tanto.

## Un servidor compartido: ROOT no vive solo

El servidor de Jon no es un piso vacío esperando a ROOT. Es una casa compartida: en él conviven otros servicios y proyectos suyos que ya funcionan y que la gente usa.

Esto impone una regla de convivencia muy sencilla: **ROOT tiene que ser un buen vecino**.

- No puede comerse toda la memoria.
- No puede acaparar el procesador durante horas.
- No puede llenar el disco de ficheros temporales.
- Si algo falla en ROOT, no debe tumbar lo demás.

Por eso el diseño es tan conservador. Y las cifras ya son medidas, no estimaciones: fichero GGUF Q8_0 de 155.295.552 bytes con 110 tensores, y unos 216 MiB de RAM del servicio de inferencia tras generar. Q4_K_M quedó descartado porque la dimensión 896 de ROOT no es múltiplo de 256. Frente a un presupuesto de 16 GB de RAM, eso es una habitación pequeña en una casa grande. Queda margen de sobra para los demás servicios y para los picos inesperados.

## Desplegar en serio, pero solo con CPU

Hay una diferencia entre «funciona en mi ordenador» y «está desplegado en serio». Lo segundo implica pensar en qué pasa cuando llega una visita de verdad, cuando hay un error, cuando el servidor se reinicia o cuando alguien intenta abusar del servicio.

En el caso de ROOT, el despliegue se apoya en piezas muy conocidas, que te explico en lenguaje llano:

**Un contenedor.** Imagina una caja cerrada donde metes tu aplicación con todo lo que necesita para funcionar: el programa, sus librerías, su configuración. Esa caja se puede llevar de un ordenador a otro y se comporta igual. Si la caja se rompe, la tiras y pones otra idéntica, sin tocar el resto de la casa. Así vive el aula de ROOT en el servidor: en su propio contenedor, aislada de los demás servicios.

**Un servidor web que hace de portero.** En el servidor hay un programa llamado nginx —se pronuncia algo así como «en-yin-ex»— que actúa como portero del edificio. Cuando tu navegador pide una dirección, nginx mira qué piso es, comprueba que todo esté en orden y pasa la petición a la aplicación correspondiente. También se encarga del candado de seguridad que ves en el navegador, ese «https» que garantiza que la conversación viaja cifrada.

**El reproductor del modelo.** El modelo está entrenado, convertido a GGUF Q8_0 y desplegado. llama.cpp —el reproductor del capítulo anterior— carga el fichero y genera texto usando solo el procesador, en CPU, escuchando únicamente en la propia máquina, en 127.0.0.1:3971, con 2 CPU y un límite de 1 GB. La inferencia no está expuesta a internet: solo el aula le habla por la red interna, y te devuelve las respuestas a medida que se producen, token a token, como si el modelo tecleara delante de ti.

Todo esto con CPU, sin tarjeta gráfica. Hace unos años esto habría sonado a broma. Hoy es posible por la combinación que ya conoces: modelo pequeño, cuantización inteligente y un reproductor muy bien optimizado.

## La cola de un usuario

Aquí viene una decisión de diseño importante, y quiero explicarla sin rodeos.

El procesador del servidor puede generar texto para una conversación cada vez con buena velocidad. Si dos personas escriben a la vez, el trabajo se reparte y ambas van más lentas. Si escriben diez, todas irán a paso de tortuga y el servidor empezará a sufrir, perjudicando también a los otros servicios que conviven en él.

La solución adoptada es una **cola de un usuario**: el modelo atiende una petición cada vez, y las demás esperan su turno unos segundos. Como la cola de una panadería pequeña: no hay diez dependientes, hay uno, pero despacha rápido y todo el mundo sabe a qué atenerse.

Además hay límites sensatos:

- Un máximo de tokens por respuesta, para que nadie bloquee la cola pidiendo un texto infinito.
- Un tiempo máximo de espera, tras el cual se avisa con honestidad en lugar de dejar la pantalla colgada.
- Controles antiabuso básicos, para que un programa automático no pueda acaparar el servicio.

## ¿A qué velocidad escribe? Ya está medido

La pregunta del millón ya tiene respuesta medida. La estimación previa era de 25 a 80 tokens por segundo en el procesador ARM. La medida real, a través del chat público con el modelo de verdad, fue mejor: **unos 118 tokens por segundo en español e inglés**, con unos 216 MiB de RAM del servicio de inferencia tras generar.

Para que te hagas una idea, un token viene a ser unas tres cuartas partes de una palabra en español, así que hablamos de unas 80 palabras por segundo: más rápido de lo que la mayoría de la gente lee. La sensación es de respuesta fluida, casi inmediata, y todo ello con 2 CPU y sin tarjeta gráfica.

La lección no es «acertamos la estimación», porque no la acertamos: nos quedamos cortos. La lección es el método: estimar con etiqueta, medir al desplegar y publicar la medida aunque desmienta la estimación. Así debe funcionar un proyecto educativo: números con su etiqueta, y correcciones a la vista.

## El aula ya está viva

El aula ya funciona y puedes visitarla hoy mismo en esta dirección:

**https://jpecina.duckdns.org/root/**

Allí encontrarás la aplicación educativa que acompaña a este libro: la cabina con la curva real de entrenamiento —115 puntos—, las siete lecciones, el probador de tokenizador, el explorador de arquitectura, el laboratorio, las simulaciones y el diario, que ya suma 20 entradas en español e inglés. Vive en su contenedor, detrás del portero nginx, en el mismo servidor del que estamos hablando.

¿Y el chat con el modelo? Se abrió el 29 de diciembre de 2026, etiquetado con honestidad: modelo base, paso 11.444, 2.999.975.936 tokens, validación ES 3,17 / EN 3,11, continúa texto y no está ajustado a instrucciones, así que puede no obedecer. Nada de respuestas fingidas ni de un modelo ajeno disfrazado de ROOT. Esa transparencia es parte del diseño, no un descuido.

Sus primeras respuestas reales fueron ensalada —«La raíz del, un memory, un vur, c vur…» en español; «a,ro, c, d, e, f,et,un, gra…» en inglés— y al principio se atribuyeron a la torpeza de un modelo base pequeño. Jon dijo «Esto no tiene mucho sentido» y tenía razón: era un fallo nuestro de despliegue. La conversión había usado el tokenizador provisional de la primera oleada en vez del definitivo de la sesión de datos; ambos con 32.768 piezas, pero solo 345 con el mismo número de identidad. La pérdida desplegada era 7,43/7,32 frente a la validación 3,17/3,11; con el tokenizador definitivo cayó a 2,63/2,32 y el GGUF corregido midió 2,84/2,31. Desde la corrección, el mismo día, ROOT continúa texto coherente en los dos idiomas. Sigue siendo un modelo base: puede caer en bucles si genera mucho y no obedece instrucciones. El ajuste por instrucciones sería la fase siguiente, solo si Jon lo pide.

## Coste cero como filosofía

Hablemos de dinero, porque es parte central de este proyecto.

El servidor de Oracle está dentro de la capa gratuita. El entrenamiento se hizo en Kaggle, también gratis, como viste en capítulos anteriores. El código vive en un repositorio público de GitHub, gratuito. La aplicación no usa servicios de pago.

**Coste total de infraestructura: cero euros.**

Esto no es un accidente ni una casualidad afortunada. Es una decisión de diseño, casi una filosofía: demostrar que una persona, sin presupuesto, puede construir un modelo de lenguaje completo —datos, tokenizador, entrenamiento, cuantización, despliegue y aula— usando solo recursos gratuitos.

¿Por qué importa? Por tres razones.

La primera es **acceso**. Si aprender esto costara cientos de euros al mes, la mayoría de la gente quedaría fuera. Con coste cero, la única barrera es el tiempo y las ganas.

La tercera es **honestidad de escala**. Diseñar con recursos gratuitos obliga a tomar decisiones sensatas: un modelo de 145 millones de parámetros en lugar de uno de miles de millones, una cola de un usuario en lugar de una granja de servidores. Esas decisiones, bien explicadas, enseñan más que el despilfarro.

## Qué significa «gratis» y cuáles son sus límites

Ahora bien, «gratis» no significa «sin límites» ni «sin coste para nadie». Conviene entenderlo para no llevarse sorpresas, ni en este proyecto ni en el tuyo si decides reproducirlo.

Los servicios gratuitos funcionan con **cuotas**: límites de uso que la empresa pone para que el regalo no se convierta en un agujero. En la práctica, eso significa:

- **Colas.** En Kaggle, las tarjetas gráficas gratuitas se comparten entre muchísima gente. En diciembre de 2026, ROOT tuvo que esperar su turno en más de una sesión. Gratis no significa inmediato.
- **Horas limitadas.** Kaggle ofrece unas 30 horas semanales de GPU gratuita. Hubo que planificar el entrenamiento en sesiones que cupieran en ese presupuesto y que pudieran reanudarse del *checkpoint*; así se llegó, sesión a sesión, hasta el paso final.
- **Recursos modestos.** El servidor gratuito tiene la memoria y el procesador que tiene. No puedes pedirle que se comporte como una máquina de pago.
- **Condiciones que pueden cambiar.** Las empresas pueden modificar o retirar sus capas gratuitas. Un proyecto apoyado en ellas debe estar preparado para mudarse: por eso todo el código es público y el despliegue usa piezas estándar, fáciles de trasladar.
- **Sin garantías.** Si el servidor gratuito se cae un domingo, no hay un teléfono de urgencias. Para un aula educativa es aceptable; para un hospital, no lo sería.

Nada de esto invalida el enfoque. Solo lo sitúa en su sitio: los recursos gratuitos son una herramienta maravillosa para aprender y para proyectos personales, siempre que aceptes sus reglas del juego. La cola y la cuota no son enemigos; son el precio —en tiempo y en paciencia— de no pagar con dinero.

## Resumen del capítulo

- El aula vive en un servidor Oracle gratuito: ARM de 4 núcleos, presupuesto de 16 GB de RAM y 200 GB de disco, con 144 GB libres medidos.
- Comparte casa con otros servicios, así que está diseñada para ser buena vecina: poco consumo y aislamiento en su contenedor.
- El modelo se sirve solo con CPU, con llama.cpp en 127.0.0.1:3971, 2 CPU y límite de 1 GB, nginx de portero y la inferencia sin exponer a internet; cola de 1 y límites por IP.
- Habrá una cola de un usuario y límites sensatos, suficientes para un aula.
- Medido de verdad: GGUF Q8_0 de 155.295.552 bytes y 110 tensores, unos 118 tokens por segundo en español e inglés, unos 216 MiB de RAM.
- El entrenamiento y el despliegue terminaron el 29 de diciembre de 2026; el aula vive en https://jpecina.duckdns.org/root/, con curva real de 115 puntos, diario de 20 entradas ES/EN y chat abierto con etiqueta de modelo base, tokens y pérdidas.
- Todo el proyecto cuesta cero euros, aceptando los límites de lo gratuito: colas, cuotas y sin garantías.

En el siguiente capítulo entraremos en esa aula y la recorreremos pieza a pieza, para que sepas cómo usarla junto a este libro.
