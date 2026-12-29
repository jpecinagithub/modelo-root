# Introducción

## Una promesa pequeña, pero de verdad

Este libro cuenta cómo se construye un modelo de lenguaje desde cero. No un modelo gigante de una gran empresa. No un asistente capaz de hacerlo todo. Un modelo pequeño, honesto y bilingüe, en español e inglés, llamado **Modelo ROOT**.

La palabra *root* significa «raíz» en inglés. Y esa es justo la idea: ir a la raíz. Entender qué hay debajo de esas aplicaciones que hoy escriben textos, responden preguntas y parecen pensar. Entenderlo no mirando un dibujo bonito desde fuera, sino construyendo una versión pequeña con nuestras propias manos.

Si nunca has oído hablar de un «modelo», no pasa nada. Este libro empieza desde ahí. No daremos nada por entendido. Cada palabra rara se explicará la primera vez que aparezca, con ejemplos de la vida diaria: una cocina, una despensa, una manguera, una receta.

## La gran ventaja de ROOT

Hay una idea que recorre todo el libro y conviene decirla ya, en la primera página, porque es la gran ventaja de este proyecto:

**ROOT necesita una tarjeta gráfica potente para entrenar, pero no la necesita para funcionar después. Una vez entrenado, se despliega en serio en un ordenador normal, con procesador corriente.**

Dicho en lenguaje de cocina: para preparar el guiso hace falta un horno fuerte durante unas horas. Pero para servirlo en la mesa, día tras día, basta una cocina normal. No hay que tener el horno industrial encendido para siempre.

Esto importa mucho. Mucha gente cree que la inteligencia artificial moderna solo puede vivir en centros de datos enormes, con máquinas carísimas funcionando sin parar. Para los modelos gigantes, eso es verdad. Pero un modelo pequeño y bien pensado puede entrenarse una vez, con ayuda prestada, y luego vivir en un servidor modesto, responder a quien lo visite y no costar una fortuna cada mes.

En nuestro caso, el plan era este, y así se ha cumplido en su primera mitad:

- **Entrenamiento:** en la tarjeta gráfica gratuita de Kaggle, una plataforma que presta potencia de cálculo para aprender y experimentar, con dos tarjetas llamadas T4 y una cuota de unas 30 horas por semana. Ese entrenamiento **terminó el 29 de diciembre de 2026**: 11.444 pasos de 11.444 y 2.999.975.936 tokens leídos. Un token es un trozo de texto, como veremos en el capítulo 3.
- **Despliegue:** en un servidor Oracle con procesador ARM de 4 núcleos. ARM es el tipo de procesador que llevan muchos móviles. Es decir: nada exótico. Diseñamos pensando en 16 gigabytes de memoria y 200 gigabytes de disco, que es un presupuesto modesto. Ese despliegue se completó el 29 de diciembre de 2026: ROOT responde en ese servidor solo con CPU, a más de 100 tokens por segundo medidos.
- **Truco para que quepa:** el modelo se guardará «cuantizado». Cuantizar es como comprimir una foto sin que se note mucho: el archivo ocupa menos y el ordenador trabaja más ligero. Lo explicaremos con calma más adelante.

La consecuencia práctica es enorme: el coste de mantener ROOT despierto para que cualquiera lo pruebe es muy bajo. No dependemos de pagar cada respuesta a una gran empresa. El modelo es nuestro y ya está desplegado en nuestro servidor.

## Todo con recursos gratuitos

La segunda promesa del libro es igual de importante: **todo se hace con recursos gratuitos**.

No hay una gran inversión detrás. No hay una sala llena de ordenadores. Hubo una cuenta gratuita en Kaggle para entrenar —y con ella se completó el entrenamiento—, hay un servidor Oracle ya disponible para desplegar, textos de acceso libre para aprender a leer y código que se publica abiertamente.

El código del proyecto está en un repositorio público: **github.com/jpecinagithub/modelo-root**. Un repositorio es, sencillamente, una carpeta pública en internet donde se guarda el código y su historial de cambios. Allí hay solo código, no datos privados de nadie.

¿Por qué insistir en lo gratuito? Porque cambia la pregunta. La pregunta ya no es «¿cuánto dinero hace falta para entrar en este mundo?», sino «¿qué se puede aprender y construir con lo que ya está al alcance de cualquiera?». La respuesta, como verás, es: mucho más de lo que parece, si el modelo es pequeño, el plan es claro y la paciencia es suficiente.

Gratuito no significa sin esfuerzo. Significa sin pagar por la potencia. El esfuerzo —pensar, medir, equivocarse, corregir— lo ponemos nosotros. Y ese esfuerzo es, precisamente, lo que este libro quiere enseñarte.

## Un diario de construcción, no un cuento cerrado

Este libro es un diario de construcción real. No está escrito solo al final, cuando todo salió bien y los problemas se pueden maquillar. Nació mientras el proyecto avanzaba, y esta actualización sigue fechando cada etapa con honestidad.

La **primera edición, del 27 de diciembre de 2026**, se escribió con el modelo todavía sin entrenar. En aquella fecha existía ya el aula viva del proyecto, abierta en internet:

**https://jpecina.duckdns.org/root/**

En esa página ya funcionaban la cabina de seguimiento, las lecciones, el probador del tokenizador, el explorador de la arquitectura, el laboratorio y las simulaciones. Lo que todavía no existía era el modelo entrenado, y el chat del aula lo decía con un mensaje honesto: **«ROOT aún no ha nacido»**. El entrenamiento estaba entonces pendiente de las tarjetas gráficas gratuitas de Kaggle, con sus colas y sus esperas.

**Esta actualización es del 29 de diciembre de 2026, y el panorama ha cambiado: el entrenamiento está terminado.** ROOT completó sus 11.444 pasos y leyó 2.999.975.936 tokens. Su examen final de validación —textos que nunca estudió, como explicaremos— dio un error de **3,1707 en español y 3,1062 en inglés**. En el paso 100 ese error era de 6,2961 y 6,2752, respectivamente: la bajada es la huella medible de que aprendió. La mejor nota combinada registrada fue 3,1382, y el aula muestra la curva completa del aprendizaje en 115 puntos.

El 29 de diciembre se completó también el despliegue en Oracle y la puesta en marcha del chat. La velocidad medida a través del chat público fue de unos 118 tokens por segundo en español e inglés, con unos 216 MiB de memoria RAM del servicio de inferencia. Y las primeras respuestas reales se cuentan tal cual salieron, incluida la corrección: al principio fueron ensalada, y no por torpeza del modelo, sino porque el despliegue usó por error un tokenizador provisional en vez del definitivo —ambos de 32.768 piezas, solo 345 con el mismo número—. Jon lo detectó probando el chat («Esto no tiene mucho sentido»), se diagnosticó con pérdidas medidas, se corrigió el mismo día y ROOT empezó a continuar texto coherente en español e inglés. Como modelo base pequeño, puede caer en bucles si genera mucho y no obedece instrucciones; eso sí es ROOT al nacer.

Contarlo así, con la fecha en cada afirmación, es la manera más honesta de narrar cómo se construye algo de verdad: con esperas, con medidas y con decisiones que se tomaron antes de saber si funcionarían.

## Lee este libro con la aplicación abierta

Este no es un libro para leer solo con los ojos. Es un libro para leer con la aplicación abierta al lado, en el móvil o en el ordenador.

La idea es sencilla: cada vez que expliquemos algo, podrás tocarlo. Si hablamos de cómo se parte un texto en piezas, abrirás el probador y partirás tus propias frases. Si hablamos de la arquitectura —es decir, de cómo está construido el modelo por dentro—, abrirás el explorador y verás sus capas una a una. Si hablamos del entrenamiento, mirarás la cabina, que es como el cuadro de mandos de un avión: muestra cómo va el aprendizaje, cuánto falta y si algo va mal.

En el aula encontrarás, entre otras cosas:

- **La cabina:** el panel que siguió el entrenamiento, con sus gráficas y sus números; hoy guarda su curva completa de 115 puntos.
- **El chat:** el lugar donde hablarás con ROOT. Desde el 29 de diciembre de 2026 responde de verdad, etiquetado como modelo base: 2.999.975.936 tokens, validación ES 3,17 / EN 3,11, continúa texto y no está ajustado a instrucciones.
- **Las lecciones:** explicaciones cortas y ordenadas, pensadas para aprender paso a paso.
- **El probador del tokenizador:** una herramienta para ver cómo se trocea cualquier texto que escribas.
- **El explorador de arquitectura:** un recorrido visual por las piezas internas del modelo.
- **El laboratorio y las simulaciones:** pequeños experimentos para jugar con las ideas antes de verlas en grande.

No hace falta que entiendas hoy qué es cada cosa. Basta con que sepas que el libro y el aula se acompañan: el libro explica, el aula deja tocar.

## Qué es ROOT, en una tabla

Antes de entrar en materia, dejemos la ficha del proyecto a la vista. No te preocupes si algún término suena raro: todos se explicarán en los capítulos siguientes.

| Aspecto | Modelo ROOT |
|---|---|
| Idiomas | Español e inglés (bilingüe) |
| Tamaño | 144.988.032 parámetros, unos 145 millones |
| Capas | 12 |
| Contexto | 1.024 piezas de texto a la vez |
| Vocabulario | 32.768 piezas posibles |
| Lectura completada | 2.999.975.936 piezas de texto (11.444 pasos, 29-12-2026) |
| Validación final | Error 3,1707 en español / 3,1062 en inglés |
| Mezcla de lectura | 55 % inglés, 35 % español, 10 % matemáticas, cero código |
| Entrenamiento | GPU gratuita de Kaggle, 2 tarjetas T4 |
| Despliegue | Servidor Oracle ARM de 4 núcleos, modelo cuantizado |
| Aula | https://jpecina.duckdns.org/root/ |
| Código | github.com/jpecinagithub/modelo-root |

Dos aclaraciones rápidas sobre los números. Primero: cuando decimos «3.000 millones», en español eso es un 3 seguido de nueve ceros. En inglés se dice *3 billion*. Como en los libros en inglés verás mucho la palabra *billion*, conviene no confundirla con nuestro «billón», que es otra cosa mucho mayor.

Segundo: «145 millones de parámetros» puede sonar a mucho, y lo es para una persona, pero es pequeño para un modelo moderno. Los modelos grandes de las grandes empresas tienen cientos de veces más. ROOT es, a propósito, un modelo de bolsillo: lo bastante grande para aprender de verdad, lo bastante pequeño para caber en un servidor modesto y para que podamos seguir su construcción paso a paso.

## Qué aprenderás

Al terminar este libro, si lo lees con calma y con el aula abierta, sabrás responder con tus propias palabras a preguntas como estas:

- ¿Qué es un modelo de lenguaje y por qué predice la siguiente palabra?
- ¿Qué es un *token* y por qué el texto se trocea antes de aprender?
- ¿De dónde salen los textos con los que aprende un modelo, y por qué importa la mezcla?
- ¿Qué es una capa, qué es la atención y qué hace cada pieza por dentro?
- ¿Cómo se entrena: qué significa que el error baje, y cuánto tarda de verdad?
- ¿Por qué un modelo puede inventarse hechos con total seguridad?
- ¿Cómo se pasa de un modelo entrenado a una página web que responde?
- ¿Cuánto cuesta todo esto si se hace con recursos gratuitos?

No necesitas saber programar para seguir el hilo principal. Habrá momentos en los que miremos el código, pero siempre explicando antes qué hace y por qué, como quien enseña una receta antes de encender el fuego.

## Qué no es este libro

También conviene decir lo que este libro no promete, para no crear falsas esperanzas.

Este libro **no promete un asistente de frontera**. «De frontera» es como se llama a los modelos más avanzados del momento, los que escriben código complejo, razonan problemas difíciles y conversan casi como una persona experta. ROOT no será eso, ni lo pretende. Con 145 millones de parámetros y casi 3.000 millones de piezas de texto leídas, el resultado medido hasta hoy es su nota de examen: error de validación de 3,1707 en español y 3,1062 en inglés, frente a 6,2961 y 6,2752 en el paso 100. Lo razonable —y esto sigue siendo una estimación hasta que el chat desplegado se pueda probar— es que escriba español e inglés comprensibles, continúe textos con cierta coherencia y resuelva cuentas sencillas. También se equivocará, se repetirá y a veces dirá cosas sin sentido. Eso forma parte del aprendizaje: ver dónde se rompe un modelo pequeño enseña más que admirar uno gigante desde lejos.

Este libro tampoco es un manual para ganar dinero con inteligencia artificial, ni una guía de trucos para «hablar mejor» con un asistente comercial. Es otra cosa: un taller abierto. Entramos en la cocina, vemos los ingredientes, encendemos el horno prestado y aprendemos por qué el pan sube o no sube.

Y una última advertencia honesta: en este libro las estimaciones se etiquetan como estimaciones. Cuando digamos «creemos que tardará tanto» o «esperamos que aprenda esto», lo diremos como lo que es: una previsión antes de medir. Los resultados, cuando lleguen, se contarán como resultados, con sus números delante. Nada de resultados inventados.

## Cómo está organizado el viaje

El camino tiene un orden pensado para que nadie se pierda. Primero contaremos, en breve y sin tecnicismos sin explicar, cómo hemos llegado hasta aquí: la historia de la inteligencia artificial hasta los modelos de lenguaje de hoy. Después explicaremos qué es exactamente un modelo de lenguaje. Luego bajaremos a la primera pieza concreta: el *token*, el trocito de texto con el que trabaja el modelo. A partir de ahí, cada capítulo añadirá una pieza nueva, siempre apoyándose en la anterior.

Piensa en ello como en montar una bicicleta en el salón de casa: primero miras el conjunto, luego separas las piezas en el suelo, y solo entonces empiezas a atornillar. Al final, la bicicleta —nuestro ROOT— ya está montada y entrenada en una tarjeta gráfica prestada; a 29 de diciembre de 2026 se está poniendo a rodar, tan tranquila, en un procesador corriente.

Esa es la raíz de la que habla el nombre. Empecemos por el principio: ¿cómo hemos llegado hasta aquí?
