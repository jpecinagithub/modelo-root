# Glosario

Este glosario recoge, en lenguaje llano, los términos que han ido apareciendo en el libro. No pretende ser una definición académica, sino una ayuda rápida: si una palabra te suena a chino, búscala aquí y sigue leyendo.

## Atención

Mecanismo por el que el modelo decide a qué tokens anteriores debe hacer más caso al generar el siguiente. Es como cuando, en una frase, sabes qué palabra lejana es la que manda sobre la que viene ahora. Es la idea central del Transformer.

## Checkpoint

Copia de seguridad del modelo en un momento del entrenamiento, con todo lo necesario para continuar desde ahí. Permite reanudar sesiones interrumpidas y comparar cómo escribía el modelo en distintas etapas de su aprendizaje. En ROOT cada sesión de GPU reanudó del *checkpoint* anterior, y conviene descargar las métricas y el respaldo antes de lanzar la sesión siguiente: hay plataformas cuya API solo expone la salida de la última versión.

## Contexto

Cantidad de tokens que el modelo puede tener en cuenta a la vez al generar texto. En ROOT son 1.024 tokens: todo lo que quede fuera de esa ventana, el modelo ya no lo ve. Es su memoria a corto plazo.

## Cuantización

Guardar los parámetros del modelo con menos precisión, redondeando sus números, para que el fichero ocupe menos y se ejecute más rápido. Se pierde un poco de calidad a cambio de una gran ganancia en ligereza. Q8 y Q4 son niveles habituales de cuantización.

## Cuota

Cantidad de uso gratuito que un servicio te concede por periodo. En Kaggle, unas 30 horas semanales de tarjeta gráfica. Esperar en la cola no consume cuota, y las sesiones de CPU tampoco cuentan contra la de GPU. ROOT entrenó con en torno a 30 horas en total —mediciones, tres sesiones de 9,5 horas y una corta de cierre—, sin necesitar la renovación semanal.

## Descenso de gradiente

Método con el que el modelo aprende: mide su error, calcula hacia dónde bajar para reducirlo y ajusta sus parámetros un pasito en esa dirección. Repetido millones de veces, convierte el balbuceo inicial en texto coherente.

## Despliegue

Poner el modelo a funcionar en un sitio accesible, como un servidor en internet, para que la gente pueda usarlo. Es el paso de «lo tengo en un fichero» a «está vivo y responde».

## Embedding

Lista de números que representa a cada token dentro del modelo. Los tokens con significados parecidos acaban teniendo listas parecidas. Es la forma en que el modelo convierte símbolos en algo con lo que puede calcular.

## Entrenamiento

Proceso en el que el modelo lee enormes cantidades de texto e intenta predecir cada token siguiente, corrigiéndose error a error. Al terminar, sus parámetros guardan lo aprendido. El de ROOT se hizo en tarjetas gráficas gratuitas de Kaggle, en cuatro sesiones reanudables, y se cerró el 29 de diciembre de 2026 con 11.444 pasos y 3.000 millones de tokens vistos.

## GGUF

Formato de fichero en el que viaja el modelo ya cuantizado, con sus parámetros, su arquitectura y su tokenizador empaquetados juntos. Es el formato habitual para ejecutar modelos en ordenadores normales con programas como llama.cpp. En ROOT el GGUF real es Q8_0, de 155.295.552 bytes y 110 tensores, desplegado en el servidor Oracle el 29 de diciembre de 2026.

## Inferencia

Usar el modelo ya entrenado para generar texto. Es lo contrario del entrenamiento: ya no aprende, solo responde. Cuando chateas con un modelo, estás haciendo inferencia.

## llama.cpp

Programa que ejecuta modelos en formato GGUF usando el procesador normal, sin necesidad de tarjeta gráfica. Es el «reproductor» del modelo, como el reproductor de música lo es de un MP3.

## Modelo base

Modelo tal como sale del entrenamiento principal: continúa texto, pero no ha sido ajustado para obedecer instrucciones como un asistente. ROOT es un modelo base bilingüe; un posible ajuste por instrucciones sería una fase posterior, solo si se decide expresamente.

## OOM

Siglas de *out of memory*: quedarse sin memoria. En entrenamiento suele significar que el lote de datos no cabe en la memoria de la tarjeta gráfica y la sesión muere, a veces en el primer paso, como le pasó a la primera sesión de humo de ROOT con un micro-lote de 16 secuencias. Se corrige reduciendo el micro-lote y compensando con acumulación.

## Parámetro

Cada uno de los números ajustables del modelo. El entrenamiento los va moviendo poco a poco hasta que el conjunto escribe con sentido. ROOT tiene 144.988.032 parámetros, casi 145 millones.

## Perceptrón

La neurona artificial más sencilla: recibe entradas, las pondera y decide. Sirve para aprender tareas simples, pero no puede con el problema XOR, y por eso hacen falta redes con capas.

## Pérdida

Número que mide cuánto se equivoca el modelo al predecir el siguiente token. Cuanto más baja, mejor predice. Verla bajar durante el entrenamiento es la señal de que el aprendizaje avanza.

## Q4 y Q8

Niveles de cuantización. En Q8 cada parámetro ocupa aproximadamente un byte; en Q4, medio byte de media. El GGUF real de ROOT en Q8_0 ocupa 155.295.552 bytes; Q4_K_M es imposible porque su dimensión 896 no es múltiplo de 256.

## Safetensors

Formato en el que se guarda el modelo durante el entrenamiento, seguro y rápido de cargar. Al final se convierte a GGUF para servirlo en procesadores normales.

## Sesión de humo

Prueba corta previa al entrenamiento serio que comprueba que todo funciona y mide la velocidad real de la máquina. Con esa medida se decide si el plan de entrenamiento cabe en el tiempo y la cuota disponibles.

## Temperatura

Ajuste que controla cuánto se arriesga el modelo al elegir el siguiente token. Temperatura baja: respuestas seguras y repetitivas. Temperatura alta: más variedad y creatividad, pero también más disparates.

## Token

Trocito de texto con el que trabaja el modelo: puede ser una palabra entera, parte de una palabra, un signo o un número. El modelo no lee palabras como nosotros; lee tokens.

## Tokenizador

La tabla y las reglas que convierten texto en tokens, y tokens de nuevo en texto. El de ROOT tiene un vocabulario de 32.768 piezas posibles. Sin tokenizador, el modelo no sabría ni qué le estás diciendo. Y con el tokenizador equivocado, tampoco: el primer despliegue de ROOT usó uno provisional del mismo tamaño —solo 345 piezas compartían número con el definitivo— y el modelo respondió ensalada hasta que se corrigió. Dos ficheros con el mismo tamaño no son el mismo fichero.

## Transformer

La arquitectura de red neuronal que usan ROOT y casi todos los modelos de lenguaje actuales. Se basa en el mecanismo de atención y en apilar capas que refinan la información. ROOT tiene 12 capas.

## XOR

Problema clásico en el que la respuesta correcta es «uno u otro, pero no ambos». Un perceptrón solo no puede resolverlo, lo que demostró en su día que hacen falta redes con capas ocultas. En el aula puedes verlo fracasar en directo.
