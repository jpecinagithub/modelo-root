/* Modelo ROOT — lecciones guiadas ES/EN.
   Bloques cortos autocontenidos: apertura, bloques, «Predice antes de ver»,
   resumen de cierre y pausa. Lenguaje llano primero, números reales después. */
window.ROOT_LESSONS = [
{
  id: "datos",
  ready: true,
  title: { es: "1 · Los datos y la mezcla", en: "1 · The data and the mix" },
  opening: {
    es: "Un modelo de lenguaje es, en el fondo, lo que ha leído. Antes de hablar de neuronas hay que decidir qué lee el Modelo ROOT, en qué idiomas y en qué proporción. Esta lección explica esa dieta y por qué decide la calidad más que cualquier truco de arquitectura.",
    en: "A language model is, at heart, what it has read. Before talking about neurons we must decide what Modelo ROOT reads, in which languages and in what proportion. This lesson explains that diet and why it decides quality more than any architectural trick."
  },
  blocks: [
    {
      h: { es: "Qué aprende exactamente: predecir la siguiente pieza", en: "What it actually learns: predicting the next piece" },
      p: {
        es: [
          "El entrenamiento de un modelo como ROOT es un juego repetido miles de millones de veces: se le da un texto cortado y tiene que adivinar la siguiente pieza (el siguiente token). Si acierta, casi no cambia; si falla, se ajustan sus parámetros un poco en la dirección que habría hecho el acierto más probable.",
          "Nadie le enseña gramática ni hechos con lecciones explícitas. Todo lo que sabe —que «la raíz» suele seguir «crece», que en inglés «the root» pide un verbo— sale de haber jugado a predecir sobre texto real. Por eso el texto elegido es el currículo completo del modelo: lo que no esté en los datos, no estará en el modelo, y lo que esté mal en los datos saldrá mal en sus respuestas."
        ],
        en: [
          "Training a model like ROOT is one game repeated billions of times: it is given a cut-off text and must guess the next piece (the next token). If it guesses right, it barely changes; if it fails, its parameters are nudged in the direction that would have made the right answer more likely.",
          "Nobody teaches it grammar or facts with explicit lessons. Everything it knows —that “la raíz” is often followed by “crece”, that in English “the root” calls for a verb— comes from playing the prediction game on real text. That is why the chosen text is the model's entire curriculum: what is not in the data will not be in the model, and what is wrong in the data will come out wrong in its answers."
        ]
      },
      predict: {
        q: { es: "Si el corpus contuviera solo novelas del siglo XIX, ¿qué haría ROOT al pedirle que continúe «El parte meteorológico de mañana dice que…»?", en: "If the corpus contained only 19th-century novels, what would ROOT do when asked to continue “Tomorrow's weather forecast says that…”?" },
        options: {
          es: ["Respondería con datos meteorológicos correctos, porque entiende el mundo", "Continuaría en estilo novelesco del siglo XIX, porque solo ha visto ese tipo de texto", "Se negaría a responder por falta de información"],
          en: ["It would answer with correct weather data, because it understands the world", "It would continue in 19th-century novel style, because that is all it has ever seen", "It would refuse to answer for lack of information"]
        },
        correct: 1,
        explain: {
          es: "El modelo no «entiende el mundo» ni se niega: continúa el texto con lo más probable según lo que leyó. Sin partes meteorológicos en su dieta, la continuación más probable es literatura. La dieta manda.",
          en: "The model neither “understands the world” nor refuses: it continues the text with whatever is most likely given what it read. With no weather forecasts in its diet, the most likely continuation is literature. The diet rules."
        }
      }
    },
    {
      h: { es: "La mezcla bilingüe: 55 / 35 / 10", en: "The bilingual mix: 55 / 35 / 10" },
      p: {
        es: [
          "ROOT debe funcionar en español y en inglés. La mezcla propuesta es orientativa: 55 % inglés, 35 % español y 10 % matemáticas, código y otros. ¿Por qué más inglés que español si Jon habla español? Porque el material educativo abierto de calidad es mucho más abundante en inglés, y gran parte de lo aprendido en un idioma —estructura, razonamiento, hechos— se transfiere al otro. Pero el español necesita masa crítica propia: con demasiado poco, el modelo pensaría en inglés y «traduciría» mal.",
          "La pequeña parte de matemáticas y código no busca que ROOT programe: busca que no sea analfabeto en números. Sin ejemplos de aritmética y listas ordenadas, un modelo trata los dígitos como adorno. Con un 10 % aprende que los números tienen estructura."
        ],
        en: [
          "ROOT must work in Spanish and English. The proposed mix is indicative: 55% English, 35% Spanish and 10% maths, code and other. Why more English than Spanish if Jon speaks Spanish? Because high-quality open educational material is far more abundant in English, and much of what is learned in one language —structure, reasoning, facts— transfers to the other. But Spanish needs its own critical mass: with too little, the model would think in English and “translate” badly.",
          "The small maths-and-code share is not meant to make ROOT a programmer: it is there so it is not illiterate with numbers. Without examples of arithmetic and ordered lists, a model treats digits as decoration. With 10% it learns that numbers have structure."
        ]
      },
      numbers: {
        es: ["Objetivo total: ~3.000 millones de tokens.", "En la mezcla 55/35/10: ~1.650 M en inglés, ~1.050 M en español, ~300 M de matemáticas/código/otros.", "Para comparar: 1.050 millones de tokens en español equivalen, a grandes rasgos, a más de diez millones de páginas de libro."],
        en: ["Overall target: ~3 billion tokens.", "At the 55/35/10 mix: ~1,650M in English, ~1,050M in Spanish, ~300M of maths/code/other.", "For scale: 1,050 million Spanish tokens are, roughly, more than ten million book pages."]
      }
    },
    {
      h: { es: "Licencias claras y limpieza", en: "Clear licences and cleaning" },
      p: {
        es: [
          "Solo entran fuentes con licencia clara: corpus educativos abiertos, Wikipedia en ambos idiomas, libros de dominio público y texto sintético de tipo libro de texto si la licencia encaja. Cada fuente se verifica antes de usarla; nada de corpus dudoso.",
          "Antes de entrenar, el texto se limpia: se quitan duplicados (un texto repetido mil veces enseña a repetir, no a generalizar), se filtra el ruido de las páginas web —menús, pies de página, listas de enlaces— y se descarta lo que no es realmente el idioma que dice ser. Esta limpieza es trabajo aburrido y es donde se gana o se pierde la calidad."
        ],
        en: [
          "Only sources with clear licences go in: open educational corpora, Wikipedia in both languages, public-domain books and textbook-style synthetic text if the licence fits. Every source is checked before use; no dubious corpora.",
          "Before training, the text is cleaned: duplicates are removed (a text repeated a thousand times teaches repetition, not generalisation), web noise is filtered out —menus, footers, link lists— and anything that is not really the language it claims to be is discarded. This cleaning is boring work, and it is where quality is won or lost."
        ]
      },
      predict: {
        q: { es: "¿Por qué es peligroso que el mismo texto aparezca repetido muchas veces en el corpus?", en: "Why is it dangerous for the same text to appear many times in the corpus?" },
        options: {
          es: ["Ocupa disco y poco más", "El modelo memoriza ese texto y aprende a repetir en vez de generalizar", "Hace que el tokenizador sea más lento"],
          en: ["It takes up disk space and little else", "The model memorises that text and learns to repeat instead of generalising", "It makes the tokenizer slower"]
        },
        correct: 1,
        explain: {
          es: "Repetir es el atajo más fácil para bajar la pérdida: memorizar. Un modelo que memoriza parece bueno en entrenamiento y decepciona con texto nuevo. Por eso se deduplica.",
          en: "Repeating is the easiest shortcut to lower the loss: memorising. A model that memorises looks good in training and disappoints on new text. That is why we deduplicate."
        }
      }
    },
    {
      h: { es: "Validación separada: el examen que nunca se estudia", en: "Separate validation: the exam that is never studied" },
      p: {
        es: [
          "Una pequeña parte del texto en cada idioma se aparta y nunca se entrena con ella. Es el examen final permanente: durante el entrenamiento medimos la pérdida del modelo sobre ese texto reservado, por separado en español y en inglés. Esas dos curvas son las que verás en la cabina.",
          "Si la pérdida de entrenamiento baja pero la de validación se estanca o sube, el modelo está memorizando en vez de aprender: es el sobreajuste. Y si la curva española va mucho peor que la inglesa, la mezcla está desequilibrada y hay que corregirla. Sin validación separada por idioma, un modelo «bilingüe» puede ser en realidad un modelo inglés con acento."
        ],
        en: [
          "A small part of the text in each language is set aside and never trained on. It is the permanent final exam: during training we measure the model's loss on that held-out text, separately in Spanish and English. Those two curves are what you will see in the cockpit.",
          "If training loss falls but validation loss stalls or rises, the model is memorising instead of learning: that is overfitting. And if the Spanish curve is far worse than the English one, the mix is unbalanced and must be corrected. Without per-language validation, a “bilingual” model can really be an English model with an accent."
        ]
      },
      numbers: {
        es: ["3.000 M de tokens pretokenizados en uint16 ocupan ~6 GB: caben en los 20 GB de Kaggle junto a los checkpoints si se gestiona bien.", "La validación es una fracción pequeña del total, pero es la única medida honesta de progreso."],
        en: ["3 billion pre-tokenized tokens in uint16 take ~6 GB: they fit in Kaggle's 20 GB alongside checkpoints if managed well.", "Validation is a small fraction of the total, but it is the only honest measure of progress."]
      }
    }
  ],
  summary: {
    es: [
      "El modelo aprende jugando a predecir la siguiente pieza sobre texto real; el corpus es su currículo completo.",
      "Mezcla orientativa 55 % inglés / 35 % español / 10 % matemáticas-código, solo con licencias claras, deduplicado y limpio.",
      "Validación separada ES y EN, nunca entrenada: dos curvas honestas en la cabina."
    ],
    en: [
      "The model learns by playing next-piece prediction on real text; the corpus is its entire curriculum.",
      "Indicative mix 55% English / 35% Spanish / 10% maths-code, clear licences only, deduplicated and cleaned.",
      "Separate ES and EN validation, never trained on: two honest curves in the cockpit."
    ]
  }
},
{
  id: "tokenizador",
  ready: true,
  title: { es: "2 · El tokenizador BPE", en: "2 · The BPE tokenizer" },
  opening: {
    es: "El modelo no lee letras ni palabras: lee piezas llamadas tokens. El tokenizador decide cómo se trocea el texto, y ese troceado afecta a todo: a la velocidad, al coste y a si el español paga más que el inglés por decir lo mismo. En esta lección lo entiendes y luego lo compruebas en el probador en vivo.",
    en: "The model reads neither letters nor words: it reads pieces called tokens. The tokenizer decides how text is chopped up, and that chopping affects everything: speed, cost, and whether Spanish pays more than English to say the same thing. In this lesson you understand it, then check it in the live tester."
  },
  blocks: [
    {
      h: { es: "Por qué ni letras ni palabras", en: "Why neither letters nor words" },
      p: {
        es: [
          "Si el modelo leyera letra a letra, cada frase sería larguísima y tendría que aprender a deletrear antes que a pensar. Si leyera palabras enteras, el vocabulario sería infinito: cada nombre propio, cada forma verbal nueva, cada errata sería una palabra desconocida.",
          "La solución intermedia son las subpalabras: piezas frecuentes como «ción», «mente», «ing» o « the» son un solo token; las palabras raras se parten en trozos conocidos. Así, cualquier texto se puede representar con un vocabulario fijo, y las palabras frecuentes cuestan un solo token."
        ],
        en: [
          "If the model read letter by letter, every sentence would be extremely long and it would have to learn spelling before thinking. If it read whole words, the vocabulary would be infinite: every proper name, every new verb form, every typo would be an unknown word.",
          "The middle solution is subwords: frequent pieces like “ción”, “mente”, “ing” or “ the” are a single token; rare words split into known chunks. That way any text can be represented with a fixed vocabulary, and frequent words cost a single token."
        ]
      },
      predict: {
        q: { es: "Con un vocabulario de palabras enteras, ¿qué pasaría al aparecer un apellido nunca visto, como «Peciña»?", en: "With a whole-word vocabulary, what would happen when a never-seen surname like “Peciña” appears?" },
        options: {
          es: ["El modelo lo deletrearía sin problema", "Sería una palabra desconocida: el modelo no podría ni leerla ni escribirla", "El vocabulario crecería solo para incluirla"],
          en: ["The model would spell it out with no problem", "It would be an unknown word: the model could neither read nor write it", "The vocabulary would grow by itself to include it"]
        },
        correct: 1,
        explain: {
          es: "Con palabras enteras, lo no visto no existe. Con subpalabras, «Peciña» se parte en trozos conocidos («Pe», «ci», «ña», por ejemplo) y el modelo puede leerlo y escribirlo aunque nunca lo haya visto entero.",
          en: "With whole words, the unseen does not exist. With subwords, “Peciña” splits into known chunks (“Pe”, “ci”, “ña”, say) and the model can read and write it even if it never saw it whole."
        }
      }
    },
    {
      h: { es: "BPE: fusionar lo que más se repite", en: "BPE: merging what repeats most" },
      p: {
        es: [
          "El algoritmo BPE (codificación por pares de bytes) aprende las piezas desde el propio corpus. Empieza con los 256 bytes posibles como piezas iniciales. Después repite un paso muy simple: busca el par de piezas vecinas que más se repite en el corpus y lo fusiona en una pieza nueva. Miles de fusiones después, las piezas frecuentes son palabras o trozos grandes, y las raras siguen partidas.",
          "El orden de las fusiones importa y queda guardado: para trocear un texto nuevo se aplican las mismas fusiones en el mismo orden. Por eso el tokenizador de ROOT se entrena con una muestra del corpus bilingüe: las fusiones que aprenda reflejarán el español y el inglés reales de su dieta, no los de otro modelo."
        ],
        en: [
          "The BPE algorithm (byte-pair encoding) learns the pieces from the corpus itself. It starts with the 256 possible bytes as initial pieces. Then it repeats one very simple step: find the pair of neighbouring pieces that repeats most in the corpus and merge it into a new piece. Thousands of merges later, frequent pieces are whole words or large chunks, and rare ones stay split.",
          "The order of merges matters and is stored: to chop up new text, the same merges are applied in the same order. That is why ROOT's tokenizer is trained on a sample of the bilingual corpus: the merges it learns will reflect the real Spanish and English of its diet, not another model's."
        ]
      },
      numbers: {
        es: ["Vocabulario de ROOT: 32.768 piezas.", "Empieza con 256 bytes; hacen falta del orden de 32.500 fusiones para llegar a 32.768 piezas.", "Al ser a nivel de byte, cualquier texto —acentos, eñes, emojis— se puede representar: nunca hay «carácter desconocido»."],
        en: ["ROOT's vocabulary: 32,768 pieces.", "It starts from 256 bytes; roughly 32,500 merges are needed to reach 32,768 pieces.", "Being byte-level, any text —accents, ñ, emojis— can be represented: there is never an “unknown character”."]
      }
    },
    {
      h: { es: "El coste oculto: que el español no pague más", en: "The hidden cost: Spanish must not pay more" },
      p: {
        es: [
          "Cada token cuesta: ocupa sitio en el contexto de 1.024, tarda en generarse y cuenta en el presupuesto de entrenamiento. Si un tokenizador entrenado casi solo en inglés trocea el español en piezas diminutas, decir lo mismo en español costará muchos más tokens: menos texto cabe en la ventana y todo va más lento.",
          "Por eso ROOT entrena su propio tokenizador bilingüe en vez de heredar uno ajeno. La comprobación es sencilla y la harás en el probador: la misma frase en español y en inglés debería costar un número parecido de tokens. Si el español costara el doble, el tokenizador estaría mal equilibrado."
        ],
        en: [
          "Every token costs: it takes room in the 1,024 context, takes time to generate and counts against the training budget. If a tokenizer trained almost only on English chops Spanish into tiny pieces, saying the same thing in Spanish will cost many more tokens: less text fits in the window and everything runs slower.",
          "That is why ROOT trains its own bilingual tokenizer instead of inheriting someone else's. The check is simple and you will do it in the tester: the same sentence in Spanish and English should cost a similar number of tokens. If Spanish cost double, the tokenizer would be badly balanced."
        ]
      },
      predict: {
        q: { es: "«La raíz crece bajo la tierra» frente a «The root grows under the ground». Con un buen tokenizador bilingüe, ¿qué esperas?", en: "“La raíz crece bajo la tierra” versus “The root grows under the ground”. With a good bilingual tokenizer, what do you expect?" },
        options: {
          es: ["El español costará el doble de tokens, siempre pasa", "Costes parecidos: ambas frases usan piezas frecuentes en su idioma", "El inglés costará el doble porque tiene más letras"],
          en: ["Spanish will cost double the tokens, that always happens", "Similar costs: both sentences use frequent pieces in their language", "English will cost double because it has more letters"]
        },
        correct: 1,
        explain: {
          es: "Si el tokenizador se entrenó con español e inglés de verdad, las palabras frecuentes de ambos idiomas son piezas grandes y los costes se parecen. El desequilibrio aparece cuando el tokenizador apenas vio español. Lo comprobarás en el probador en cuanto el tokenizador esté publicado.",
          en: "If the tokenizer was trained on real Spanish and English, frequent words in both languages are large pieces and costs are similar. Imbalance appears when the tokenizer barely saw Spanish. You will check this in the tester as soon as the tokenizer is published."
        }
      }
    },
    {
      h: { es: "El vocabulario también es memoria", en: "The vocabulary is also memory" },
      p: {
        es: [
          "Cada pieza del vocabulario tiene un vector de números (su embedding) que el modelo aprende. Con 32.768 piezas y dimensión 896, solo la tabla de embeddings ya son más de 29 millones de parámetros: una quinta parte del modelo. Un vocabulario enorme daría piezas más grandes pero robaría parámetros a las capas que «piensan».",
          "En ROOT los embeddings están atados: la misma tabla sirve para leer tokens a la entrada y para predecirlos a la salida. Es un ahorro grande y funciona bien a esta escala. Lo verás con números exactos en el explorador de arquitectura."
        ],
        en: [
          "Every vocabulary piece has a vector of numbers (its embedding) that the model learns. With 32,768 pieces and dimension 896, the embedding table alone is over 29 million parameters: a fifth of the model. A huge vocabulary would give larger pieces but steal parameters from the layers that “think”.",
          "In ROOT the embeddings are tied: the same table reads tokens at the input and predicts them at the output. It is a large saving and works well at this scale. You will see the exact numbers in the architecture explorer."
        ]
      },
      numbers: {
        es: ["32.768 piezas × 896 dimensiones = 29.360.128 parámetros solo en embeddings.", "Atados: esa tabla se cuenta una sola vez, no dos."],
        en: ["32,768 pieces × 896 dimensions = 29,360,128 parameters in embeddings alone.", "Tied: that table is counted once, not twice."]
      }
    }
  ],
  summary: {
    es: [
      "El modelo lee subpalabras (tokens), ni letras ni palabras enteras: vocabulario fijo y nada desconocido.",
      "BPE aprende las piezas fusionando los pares más frecuentes del propio corpus bilingüe, hasta 32.768 piezas.",
      "Un buen tokenizador bilingüe hace que el español y el inglés cuesten parecido; se comprueba en el probador."
    ],
    en: [
      "The model reads subwords (tokens), neither letters nor whole words: fixed vocabulary, nothing unknown.",
      "BPE learns the pieces by merging the most frequent pairs in the bilingual corpus itself, up to 32,768 pieces.",
      "A good bilingual tokenizer makes Spanish and English cost about the same; check it in the tester."
    ]
  }
},
{
  id: "arquitectura",
  ready: true,
  title: { es: "3 · La arquitectura", en: "3 · The architecture" },
  opening: {
    es: "De tu perceptrón sin capas a un Transformer de 12 capas hay un camino corto de ideas: muchas neuronas, organizadas en capas, con un mecanismo —la atención— que deja a cada token mirar a los demás. Esta lección recorre ese camino y termina en las medidas exactas del Modelo ROOT.",
    en: "From your layerless perceptron to a 12-layer Transformer there is a short path of ideas: many neurons, organised in layers, with one mechanism —attention— that lets each token look at the others. This lesson walks that path and ends at Modelo ROOT's exact measurements."
  },
  blocks: [
    {
      h: { es: "Del perceptrón a las capas", en: "From the perceptron to layers" },
      p: {
        es: [
          "Tu neurona de referencia es el perceptrón: multiplica cada entrada por un peso, suma, compara con un umbral y decide. Con una sola neurona se puede separar lo que una línea recta separa —la puerta AND, la puerta OR— y no se puede con XOR, como comprobarás en el laboratorio de simulaciones: ningún trazo recto deja los unos a un lado y los ceros al otro.",
          "La salida histórica fue poner neuronas en capas: la primera capa crea rasgos intermedios y la siguiente combina esos rasgos. Con capas, XOR se vuelve fácil. Un Transformer es esa idea llevada a escala: capas y capas de operaciones sencillas —multiplicar por matrices de pesos y aplicar una no linealidad— donde cada número de esas matrices es un parámetro que el entrenamiento ajusta."
        ],
        en: [
          "Your reference neuron is the perceptron: it multiplies each input by a weight, adds them up, compares with a threshold and decides. A single neuron can separate what a straight line separates —the AND gate, the OR gate— and cannot do XOR, as you will check in the simulation lab: no straight stroke leaves the ones on one side and the zeros on the other.",
          "The historical way out was putting neurons in layers: the first layer creates intermediate features and the next combines them. With layers, XOR becomes easy. A Transformer is that idea at scale: layer upon layer of simple operations —multiplying by weight matrices and applying a non-linearity— where every number in those matrices is a parameter that training adjusts."
        ]
      },
      predict: {
        q: { es: "¿Por qué una sola neurona no puede con XOR pero dos capas sí?", en: "Why can a single neuron not handle XOR but two layers can?" },
        options: {
          es: ["Porque la segunda capa añade memoria", "Porque una neurona traza una sola línea recta, y las capas combinan varias líneas para rodear la zona", "Porque XOR necesita números negativos"],
          en: ["Because the second layer adds memory", "Because one neuron draws a single straight line, and layers combine several lines to enclose the region", "Because XOR needs negative numbers"]
        },
        correct: 1,
        explain: {
          es: "Una neurona es una frontera recta. XOR pide una frontera que se doble. Cada neurona oculta aporta una línea y la capa siguiente las combina: con dos líneas ya se puede rodear. ROOT tiene 12 capas: fronteras muy dobladas.",
          en: "One neuron is a straight boundary. XOR needs a boundary that bends. Each hidden neuron contributes a line and the next layer combines them: with two lines you can already enclose. ROOT has 12 layers: very bent boundaries."
        }
      }
    },
    {
      h: { es: "La atención: cada token mira a los demás", en: "Attention: each token looks at the others" },
      p: {
        es: [
          "En una frase, el significado de cada token depende de los demás: en «la raíz que planté ayer ya crece», el verbo «crece» se refiere a «la raíz», no a «ayer». La atención es el mecanismo que permite a cada token reunir información de los tokens anteriores que le importan, con pesos aprendidos: cuánto mirar a cada uno.",
          "Cada capa de ROOT tiene 14 cabezas de atención en paralelo: 14 maneras distintas de mirar a la vez (una puede seguir al sujeto, otra a la puntuación, otra a la concordancia). Las cabezas de clave/valor son 7, la mitad: dos cabezas de consulta comparten cada cabeza de clave/valor. Es la atención de consultas agrupadas (GQA): ahorra memoria y cómputo al generar, con pérdida de calidad mínima."
        ],
        en: [
          "In a sentence, each token's meaning depends on the others: in “the root I planted yesterday is already growing”, the verb “growing” refers to “the root”, not to “yesterday”. Attention is the mechanism that lets each token gather information from the previous tokens that matter to it, with learned weights: how much to look at each one.",
          "Each ROOT layer has 14 attention heads in parallel: 14 different ways of looking at once (one may track the subject, another punctuation, another agreement). Key/value heads number 7, half as many: two query heads share each key/value head. That is grouped-query attention (GQA): it saves memory and compute when generating, with minimal quality loss."
        ]
      },
      numbers: {
        es: ["Dimensión del modelo: 896. Cada cabeza trabaja con 64 dimensiones (14 × 64 = 896).", "Contexto: 1.024 tokens. Cada token puede mirar a los 1.023 anteriores como máximo.", "La caché de claves/valores al generar: 12 capas × 7 cabezas KV × 64 × 2 (K y V) = 10.752 números por token guardado."],
        en: ["Model dimension: 896. Each head works with 64 dimensions (14 × 64 = 896).", "Context: 1,024 tokens. Each token can look at up to the 1,023 before it.", "The key/value cache while generating: 12 layers × 7 KV heads × 64 × 2 (K and V) = 10,752 numbers per stored token."]
      }
    },
    {
      h: { es: "El MLP: donde se guarda lo aprendido", en: "The MLP: where what is learned is stored" },
      p: {
        es: [
          "Después de la atención, cada token pasa por una red pequeña llamada MLP: se expande a una dimensión mayor, se aplica una no linealidad (en ROOT, SwiGLU) y se vuelve a comprimir. Si la atención mezcla información entre tokens, el MLP la procesa token a token: es, en gran parte, donde residen los «conocimientos» y las transformaciones aprendidas.",
          "En ROOT el MLP expande de 896 a 2.688 (el triple) con tres matrices por capa. Es la parte más grande de cada capa: más de dos tercios de los parámetros de las capas están en los MLP, no en la atención."
        ],
        en: [
          "After attention, each token passes through a small network called the MLP: it expands to a larger dimension, applies a non-linearity (in ROOT, SwiGLU) and compresses back. If attention mixes information between tokens, the MLP processes it token by token: it is, largely, where the learned “knowledge” and transformations live.",
          "In ROOT the MLP expands from 896 to 2,688 (three times) with three matrices per layer. It is the largest part of each layer: over two thirds of the layers' parameters are in the MLPs, not in attention."
        ]
      }
    },
    {
      h: { es: "Las medidas exactas de ROOT, y por qué forma de Llama", en: "ROOT's exact measurements, and why the Llama shape" },
      p: {
        es: [
          "ROOT usa exactamente la forma de la familia Llama: mismas piezas, mismas proporciones. No es falta de imaginación: es que el ecosistema ya sabe servir esa forma. llama.cpp la ejecuta cuantizada en la CPU ARM del Oracle sin escribir un motor nuevo, y las herramientas de conversión la entienden. La lección está en entrenar el modelo, no en reinventar el reproductor.",
          "En el explorador de arquitectura puedes mover cada medida y ver cómo cambian los parámetros, la memoria y el coste de entrenamiento. La alternativa de reserva, si la medición de velocidad en Kaggle sale lenta, es una versión de unos 111 millones con dimensión 768."
        ],
        en: [
          "ROOT uses exactly the shape of the Llama family: same pieces, same proportions. That is not lack of imagination: the ecosystem already knows how to serve that shape. llama.cpp runs it quantized on the Oracle's ARM CPU without writing a new engine, and conversion tools understand it. The lesson is in training the model, not in reinventing the player.",
          "In the architecture explorer you can move every measurement and see how parameters, memory and training cost change. The fallback, if the speed measurement on Kaggle comes out slow, is a roughly 111-million version with dimension 768."
        ]
      },
      numbers: {
        es: ["Vocabulario 32.768 · dimensión 896 · 12 capas · 14 cabezas Q / 7 KV · contexto 1.024 · MLP 2.688.", "Embeddings atados: 29.360.128 parámetros. Las 12 capas: 115.627.008. Total exacto con la norma final: 144.988.032 (≈145 M).", "Cuantizado: ~154 MB a 8 bits (Q8) y ~90-100 MB a 4 bits (Q4), más la caché de contexto."],
        en: ["Vocabulary 32,768 · dimension 896 · 12 layers · 14 Q heads / 7 KV · context 1,024 · MLP 2,688.", "Tied embeddings: 29,360,128 parameters. The 12 layers: 115,627,008. Exact total with the final norm: 144,988,032 (≈145M).", "Quantized: ~154 MB at 8 bits (Q8) and ~90-100 MB at 4 bits (Q4), plus the context cache."]
      },
      predict: {
        q: { es: "Si duplicáramos las capas de 12 a 24 manteniendo todo lo demás, ¿qué pasaría con los parámetros totales?", en: "If we doubled the layers from 12 to 24 keeping everything else, what would happen to total parameters?" },
        options: {
          es: ["Se duplicarían exactamente: ~290 M", "Crecerían menos del doble, porque los embeddings (29 M) no cambian", "No cambiarían: las capas comparten pesos"],
          en: ["They would exactly double: ~290M", "They would grow by less than double, because the embeddings (29M) do not change", "They would not change: layers share weights"]
        },
        correct: 1,
        explain: {
          es: "Las capas pasarían de 115,6 M a 231,3 M, pero los embeddings seguirían siendo 29,4 M: total ≈260,6 M, no 290 M. Compruébalo moviendo el deslizador de capas en el explorador.",
          en: "Layers would go from 115.6M to 231.3M, but embeddings would stay 29.4M: total ≈260.6M, not 290M. Check it by moving the layers slider in the explorer."
        }
      }
    }
  ],
  summary: {
    es: [
      "Del perceptrón (una línea recta, sin XOR) a las capas que combinan líneas: esa es la base de todo.",
      "Atención con 14 cabezas Q / 7 KV (GQA) mezcla información entre tokens; el MLP SwiGLU de 2.688 la procesa y guarda lo aprendido.",
      "ROOT: vocabulario 32.768, dimensión 896, 12 capas, contexto 1.024, 144.988.032 parámetros exactos, forma Llama para servirse con llama.cpp."
    ],
    en: [
      "From the perceptron (one straight line, no XOR) to layers combining lines: that is the base of everything.",
      "Attention with 14 Q / 7 KV heads (GQA) mixes information between tokens; the 2,688 SwiGLU MLP processes it and stores what is learned.",
      "ROOT: vocabulary 32,768, dimension 896, 12 layers, context 1,024, exactly 144,988,032 parameters, Llama shape to be served with llama.cpp."
    ]
  }
}
,
{
  id: "entrenamiento",
  ready: false,
  activates: {
    es: "Esta lección ya está escrita completa. Cuando el entrenamiento arranque, la cabina mostrará la curva de pérdida real ES/EN y podrás contrastar cada idea de aquí con los números del proceso.",
    en: "This lesson is already fully written. When training starts, the cockpit will show the real ES/EN loss curve and you will be able to check every idea here against the process numbers."
  },
  title: { es: "4 · El entrenamiento: pérdida, optimizador y ritmo", en: "4 · Training: loss, optimiser and pace" },
  opening: {
    es: "Entrenar es bajar una colina a ciegas: la altura es el error del modelo y cada paso se da en la dirección que más baja. Esta lección explica cómo se mide esa altura, quién decide los pasos y por qué el tamaño del paso lo es casi todo.",
    en: "Training is walking down a hill blindfolded: the height is the model's error and each step goes in the direction that descends most. This lesson explains how that height is measured, who decides the steps, and why step size is almost everything."
  },
  blocks: [
    {
      h: { es: "La pérdida: un número que resume el error", en: "The loss: one number summarising the error" },
      p: {
        es: [
          "Para cada token, el modelo reparte probabilidad entre las 32.768 piezas posibles. La pérdida castiga según la probabilidad que le dio a la pieza correcta: si le dio casi 1, castigo casi cero; si le dio muy poca, castigo grande. Promediada sobre millones de tokens, la pérdida es el termómetro del entrenamiento.",
          "Al principio, sin entrenar, el modelo reparte casi al azar: la pérdida inicial esperada es el logaritmo del vocabulario, ln(32.768) ≈ 10,4. Si la primera medición real sale cerca de 10,4, todo está bien conectado. A medida que aprende, la pérdida baja: primero deprisa (aprende lo frecuente), luego cada vez más despacio. La curva típica es una bajada empinada que se va aplanando, nunca una línea recta."
        ],
        en: [
          "For each token, the model spreads probability over the 32,768 possible pieces. The loss penalises according to the probability it gave the correct piece: near 1, almost no penalty; very little, a large penalty. Averaged over millions of tokens, the loss is training's thermometer.",
          "At the start, untrained, the model spreads probability almost at random: the expected initial loss is the logarithm of the vocabulary, ln(32,768) ≈ 10.4. If the first real measurement comes out near 10.4, everything is wired correctly. As it learns, the loss falls: fast at first (it learns the frequent stuff), then ever more slowly. The typical curve is a steep descent that flattens out, never a straight line."
        ]
      },
      numbers: {
        es: ["Pérdida inicial esperada: ln(32.768) ≈ 10,40.", "Una pérdida de 2,0 significa que, en promedio, el modelo duda entre unas e² ≈ 7,4 piezas igual de probables.", "La cabina mostrará la pérdida de validación ES y EN por separado, nunca la de entrenamiento disfrazada."],
        en: ["Expected initial loss: ln(32,768) ≈ 10.40.", "A loss of 2.0 means that, on average, the model is torn between about e² ≈ 7.4 equally likely pieces.", "The cockpit will show ES and EN validation loss separately, never training loss in disguise."]
      },
      predict: {
        q: { es: "La primera pérdida medida del entrenamiento sale 10,38. ¿Qué concluyes?", en: "The first measured training loss comes out at 10.38. What do you conclude?" },
        options: {
          es: ["Algo está roto: debería empezar cerca de 0", "Todo correcto: es el azar sobre 32.768 piezas, ln(32.768) ≈ 10,40", "El modelo ya sabe español e inglés"],
          en: ["Something is broken: it should start near 0", "All correct: that is chance over 32,768 pieces, ln(32,768) ≈ 10.40", "The model already knows Spanish and English"]
        },
        correct: 1,
        explain: {
          es: "Empezar en ~10,4 es la firma de un modelo sin entrenar bien conectado. Empezar mucho más bajo sería sospechoso (¿está viendo la respuesta?) y mucho más alto, también (¿algo mal conectado?).",
          en: "Starting near ~10.4 is the signature of a correctly wired untrained model. Starting much lower would be suspicious (is it peeking at the answer?) and much higher too (something miswired?)."
        }
      }
    },
    {
      h: { es: "El gradiente y el optimizador AdamW", en: "The gradient and the AdamW optimiser" },
      p: {
        es: [
          "Para cada uno de los 145 millones de parámetros se puede calcular cuánto cambiaría la pérdida si ese parámetro se moviera un poco: eso es el gradiente, la pendiente de la colina en cada dirección. Mover todos los parámetros un paso en contra de su gradiente baja la pérdida. Eso es el descenso de gradiente, el mismo que manipularás en el laboratorio de simulaciones, pero en 145 millones de dimensiones.",
          "El optimizador decide cuánto se mueve cada parámetro. ROOT usa AdamW: recuerda la pendiente reciente de cada parámetro y adapta su paso —pasos prudentes donde la pendiente oscila, pasos firmes donde es constante— y además tira suavemente de los pesos hacia cero para que no crezcan sin control. Es el optimizador estándar de los modelos de lenguaje actuales por una razón: funciona sin afinarlo demasiado."
        ],
        en: [
          "For each of the 145 million parameters we can compute how much the loss would change if that parameter moved a little: that is the gradient, the slope of the hill in every direction. Moving all parameters one step against their gradient lowers the loss. That is gradient descent, the same one you will manipulate in the simulation lab, but in 145 million dimensions.",
          "The optimiser decides how much each parameter moves. ROOT uses AdamW: it remembers each parameter's recent slope and adapts its step —cautious steps where the slope oscillates, firm steps where it is steady— and also gently pulls weights towards zero so they do not grow unchecked. It is the standard optimiser for today's language models for a reason: it works without much tuning."
        ]
      }
    },
    {
      h: { es: "El ritmo de aprendizaje: ni tan lento ni tan rápido", en: "The learning rate: neither too slow nor too fast" },
      p: {
        es: [
          "El tamaño global del paso es el ritmo de aprendizaje (learning rate). Demasiado pequeño: el modelo baja la colina a pasitos y desperdicia las horas de GPU. Demasiado grande: salta por encima del valle, la pérdida rebota y puede divergir —explotar a valores absurdos y arruinar el entrenamiento—. En la simulación de descenso verás los tres regímenes con tus propias manos.",
          "La receta habitual es calentar y enfriar: empezar con pasos pequeños que crecen durante un calentamiento (warmup) mientras el optimizador «conoce» el terreno, y luego reducir el paso poco a poco siguiendo una curva coseno hasta casi cero al final. Los últimos pasos pequeños son los que pulen el modelo."
        ],
        en: [
          "The overall step size is the learning rate. Too small: the model descends in baby steps and wastes GPU hours. Too large: it jumps over the valley, the loss bounces and can diverge —explode to absurd values and ruin training—. In the descent simulation you will see all three regimes with your own hands.",
          "The usual recipe is warm up, then cool down: start with small steps that grow during a warmup while the optimiser “gets to know” the terrain, then shrink the step gradually along a cosine curve to almost zero at the end. The final small steps are what polish the model."
        ]
      },
      predict: {
        q: { es: "A mitad de entrenamiento la pérdida salta de 2,8 a 14 y sigue subiendo. ¿Qué ha pasado probablemente?", en: "Mid-training, the loss jumps from 2.8 to 14 and keeps rising. What has probably happened?" },
        options: {
          es: ["El modelo ha terminado de aprender", "El paso era demasiado grande (o un lote corrupto) y el entrenamiento ha divergido", "La validación española ha mejorado"],
          en: ["The model has finished learning", "The step was too large (or a corrupt batch) and training has diverged", "Spanish validation has improved"]
        },
        correct: 1,
        explain: {
          es: "Una pérdida que explota es divergencia: los pasos saltaron fuera del valle. La defensa es el checkpoint: se vuelve al último estado bueno, se baja el ritmo y se sigue. Por eso los checkpoints frecuentes no son burocracia, son el seguro.",
          en: "An exploding loss is divergence: the steps jumped out of the valley. The defence is the checkpoint: go back to the last good state, lower the rate and continue. That is why frequent checkpoints are not bureaucracy, they are insurance."
        }
      }
    },
    {
      h: { es: "Lotes, sesiones y el presupuesto de tokens", en: "Batches, sessions and the token budget" },
      p: {
        es: [
          "El modelo no aprende token a token: aprende por lotes. Cada paso del optimizador consume del orden de medio millón de tokens (micro-lotes acumulados entre las 2 GPU de Kaggle), promedia el gradiente y da un paso. Lotes grandes dan gradientes estables; lotes pequeños, pasos ruidosos.",
          "Como las sesiones de Kaggle se cortan a las 12 horas, el entrenamiento es reanudable: se guarda el estado completo —pesos, optimizador, posición en los datos— y la siguiente sesión continúa donde quedó. El objetivo de ~3.000 millones de tokens es unas veinte veces los parámetros: la proporción de la regla de Chinchilla, que dice que, para un presupuesto de cómputo dado, hay un equilibrio entre tamaño del modelo y cantidad de datos."
        ],
        en: [
          "The model does not learn token by token: it learns in batches. Each optimiser step consumes on the order of half a million tokens (micro-batches accumulated across Kaggle's 2 GPUs), averages the gradient and takes one step. Large batches give stable gradients; small batches, noisy steps.",
          "Because Kaggle sessions are cut at 12 hours, training is resumable: the full state is saved —weights, optimiser, position in the data— and the next session continues where it left off. The ~3 billion token target is about twenty times the parameter count: the Chinchilla-rule ratio, which says that for a given compute budget there is a balance between model size and amount of data."
        ]
      },
      numbers: {
        es: ["3.000 M de tokens ÷ 0,5 M por paso ≈ 6.000 pasos de optimizador.", "A 25.000-45.000 tokens/s estimados: 19-33 horas de GPU. La medición de humo dirá el ritmo real.", "Entrenamiento en fp16: las T4 de Kaggle no tienen bf16."],
        en: ["3 billion tokens ÷ 0.5M per step ≈ 6,000 optimiser steps.", "At an estimated 25,000-45,000 tokens/s: 19-33 GPU hours. The smoke measurement will give the real rate.", "Training in fp16: Kaggle's T4s have no bf16."]
      }
    }
  ],
  summary: {
    es: [
      "La pérdida mide el error medio al predecir; empieza en ~10,4 (azar) y baja en curva que se aplana.",
      "El gradiente dice la pendiente para cada parámetro; AdamW adapta el paso de cada uno.",
      "El ritmo de aprendizaje calienta, luego enfría en coseno; demasiado grande diverge, y el checkpoint es el seguro.",
      "~3.000 M de tokens en sesiones reanudables de Kaggle, ~6.000 pasos de optimizador."
    ],
    en: [
      "The loss measures mean prediction error; it starts near ~10.4 (chance) and falls in a flattening curve.",
      "The gradient gives the slope for every parameter; AdamW adapts each one's step.",
      "The learning rate warms up, then cools on a cosine; too large diverges, and the checkpoint is the insurance.",
      "~3 billion tokens in resumable Kaggle sessions, ~6,000 optimiser steps."
    ]
  }
},
{
  id: "checkpoints",
  ready: false,
  activates: {
    es: "Con el primer checkpoint, el laboratorio de generación por checkpoint se activará: el mismo prompt, varios momentos del entrenamiento, lado a lado. Y los puntos de la curva de la cabina serán pulsables con las muestras de cada momento.",
    en: "With the first checkpoint, the per-checkpoint generation lab will switch on: the same prompt, several moments of training, side by side. And the cockpit curve points will be clickable with each moment's samples."
  },
  title: { es: "5 · Checkpoints: fotos del crecimiento", en: "5 · Checkpoints: photographs of growth" },
  opening: {
    es: "Un checkpoint es una foto completa del modelo en un instante: pesos, optimizador y posición en los datos. Sirve para reanudar, para asegurar contra desastres y —lo más formativo— para ver cómo aprende: el mismo prompt en cada foto cuenta la historia del crecimiento.",
    en: "A checkpoint is a complete photograph of the model at one instant: weights, optimiser and position in the data. It serves to resume, to insure against disaster and —most formatively— to watch it learn: the same prompt in each photograph tells the growth story."
  },
  blocks: [
    {
      h: { es: "Qué guarda exactamente un checkpoint", en: "What a checkpoint stores, exactly" },
      p: {
        es: [
          "Para reanudar un entrenamiento sin perder nada no bastan los pesos: el optimizador AdamW guarda dos números de memoria por cada parámetro, y también hay que saber por dónde iba la lectura de datos. Un checkpoint completo guarda todo eso. Por eso pesa mucho más que el modelo final: del orden de tres veces los pesos en fp32, aunque luego el modelo que se despliega sea una copia pequeña cuantizada.",
          "En ROOT se guardará checkpoint cada 30 minutos de entrenamiento y al final de cada sesión de Kaggle. Si una sesión se corta o el entrenamiento diverge, se pierde como máximo media hora de trabajo."
        ],
        en: [
          "To resume training losing nothing, weights are not enough: the AdamW optimiser keeps two memory numbers per parameter, and we must also know where the data reading had reached. A full checkpoint stores all of that. That is why it weighs far more than the final model: on the order of three times the fp32 weights, even though the deployed model is a small quantized copy.",
          "In ROOT a checkpoint will be saved every 30 minutes of training and at the end of each Kaggle session. If a session is cut or training diverges, at most half an hour of work is lost."
        ]
      },
      numbers: {
        es: ["Pesos fp32: 145 M × 4 bytes ≈ 580 MB. Con los dos estados de AdamW: ~1,7 GB por checkpoint completo.", "El espacio guardado en Kaggle es 20 GB: hay que rotar checkpoints, no acumularlos todos allí."],
        en: ["fp32 weights: 145M × 4 bytes ≈ 580 MB. With AdamW's two states: ~1.7 GB per full checkpoint.", "Kaggle's saved space is 20 GB: checkpoints must be rotated, not all accumulated there."]
      }
    },
    {
      h: { es: "Muestras fijas: el mismo prompt, cada foto", en: "Fixed samples: the same prompt, every photograph" },
      p: {
        es: [
          "La pérdida es un número; las muestras son el modelo hablando. En cada checkpoint se generará texto desde un conjunto fijo de prompts en español e inglés —siempre los mismos, con la misma temperatura— y se guardará junto a la foto. Así, comparar checkpoints es comparar al mismo niño con la misma pregunta a distintas edades.",
          "Lo que cabe esperar: al principio, sopa de piezas frecuentes sin gramática; luego palabras reales y frases cortas con errores; después párrafos coherentes que aún inventan hechos. Ver esa progresión en el laboratorio, lado a lado, enseña más que cualquier curva."
        ],
        en: [
          "The loss is a number; samples are the model speaking. At each checkpoint, text will be generated from a fixed set of Spanish and English prompts —always the same, same temperature— and stored with the photograph. Comparing checkpoints is then comparing the same child answering the same question at different ages.",
          "What to expect: at first, soup of frequent pieces with no grammar; then real words and short sentences with errors; later coherent paragraphs that still invent facts. Seeing that progression side by side in the lab teaches more than any curve."
        ]
      },
      predict: {
        q: { es: "¿Por qué usar siempre los mismos prompts y la misma temperatura en las muestras de cada checkpoint?", en: "Why always use the same prompts and the same temperature for each checkpoint's samples?" },
        options: {
          es: ["Por ahorrar tiempo de cómputo", "Para que la única variable entre fotos sea el entrenamiento: comparación honesta", "Porque el modelo solo sabe responder a esos prompts"],
          en: ["To save compute time", "So the only variable between photographs is the training: an honest comparison", "Because the model only knows how to answer those prompts"]
        },
        correct: 1,
        explain: {
          es: "Si cambian el prompt o la temperatura, no sabes si la mejora viene del entrenamiento o del cambio de condiciones. Fijar todo lo demás convierte las muestras en un experimento controlado.",
          en: "If the prompt or temperature changes, you cannot tell whether improvement came from training or from changed conditions. Fixing everything else turns the samples into a controlled experiment."
        }
      }
    },
    {
      h: { es: "Elegir el checkpoint final no es elegir el último", en: "Choosing the final checkpoint is not choosing the last one" },
      p: {
        es: [
          "El último checkpoint no es automáticamente el mejor: si al final el modelo empieza a memorizar, la pérdida de validación puede empeorar mientras la de entrenamiento sigue bajando. Se elige el checkpoint con mejor validación ES/EN combinada, no el más reciente.",
          "Y una advertencia honesta de escala: 145 millones de parámetros dan párrafos coherentes y respuestas sencillas tras el ajuste, pero inventarán hechos y fallarán en razonamiento largo. Es un salto sensible desde un modelo de cuentos, no un modelo frontera. Las muestras por checkpoint lo mostrarán sin maquillaje."
        ],
        en: [
          "The last checkpoint is not automatically the best: if at the end the model starts memorising, validation loss can worsen while training loss keeps falling. We choose the checkpoint with the best combined ES/EN validation, not the most recent.",
          "And an honest warning about scale: 145 million parameters give coherent paragraphs and simple answers after tuning, but will invent facts and fail at long reasoning. It is a sensible leap from a story model, not a frontier model. The per-checkpoint samples will show that without make-up."
        ]
      }
    }
  ],
  summary: {
    es: [
      "Checkpoint = pesos + optimizador + posición en los datos (~1,7 GB); cada 30 minutos y al cerrar sesión.",
      "Muestras con prompts y temperatura fijos en cada foto: el crecimiento, lado a lado en el laboratorio.",
      "Se despliega el checkpoint con mejor validación ES/EN, no necesariamente el último."
    ],
    en: [
      "Checkpoint = weights + optimiser + data position (~1.7 GB); every 30 minutes and at session end.",
      "Samples with fixed prompts and temperature at every photograph: growth, side by side in the lab.",
      "The checkpoint with the best ES/EN validation gets deployed, not necessarily the last one."
    ]
  }
},
{
  id: "ajuste",
  ready: false,
  activates: {
    es: "Esta fase llega después del entrenamiento base. Cuando exista el modelo base, el laboratorio permitirá comparar el mismo prompt antes y después del ajuste por instrucciones.",
    en: "This phase comes after base training. Once the base model exists, the lab will let you compare the same prompt before and after instruction tuning."
  },
  title: { es: "6 · El ajuste por instrucciones", en: "6 · Instruction tuning" },
  opening: {
    es: "Un modelo base solo continúa texto: si le preguntas algo, puede que continúe con otra pregunta, porque en su lectura eso era lo probable. El ajuste por instrucciones le enseña la forma «pregunta → respuesta» con ejemplos, sin reentrenarlo desde cero.",
    en: "A base model only continues text: ask it something and it may continue with another question, because in its reading that was the likely thing. Instruction tuning teaches it the “question → answer” shape with examples, without retraining from scratch."
  },
  blocks: [
    {
      h: { es: "Continuar no es responder", en: "Continuing is not answering" },
      p: {
        es: [
          "El modelo base ha aprendido la estadística del texto: dado «¿Cuál es la capital de La Rioja?», una continuación muy probable en un examen sería otra pregunta, y en un foro, una respuesta de otro usuario con su nombre delante. No hay nada roto: simplemente nadie le enseñó que a una pregunta le sigue una respuesta y luego se para.",
          "El ajuste por instrucciones (SFT) continúa el entrenamiento con ejemplos de instrucción y respuesta en español e inglés, con un formato fijo y una marca de fin. El modelo aprende el formato y el tono de asistente sencillo. Lo que sabe sigue viniendo del entrenamiento base; el ajuste solo le enseña a presentarlo como respuesta."
        ],
        en: [
          "The base model has learned the statistics of text: given “What is the capital of La Rioja?”, a very likely continuation in an exam would be another question, and in a forum, another user's answer with their name in front. Nothing is broken: nobody taught it that a question is followed by an answer and then it stops.",
          "Instruction tuning (SFT) continues training with instruction-and-answer examples in Spanish and English, in a fixed format with an end marker. The model learns the format and the tone of a simple assistant. What it knows still comes from base training; tuning only teaches it to present that as an answer."
        ]
      },
      predict: {
        q: { es: "Al modelo base le escribes «Traduce al inglés: la raíz crece» y responde con «Traduce al inglés: el tallo crece». ¿Qué ha pasado?", en: "You write to the base model “Translate into English: la raíz crece” and it replies “Translate into English: el tallo crece”. What happened?" },
        options: {
          es: ["Ha entendido la orden y se niega", "Está continuando el patrón de una lista de ejercicios, que es lo probable en su lectura", "El tokenizador ha fallado"],
          en: ["It understood the order and is refusing", "It is continuing the pattern of an exercise list, which is the likely thing in its reading", "The tokenizer failed"]
        },
        correct: 1,
        explain: {
          es: "Exactamente el comportamiento de un modelo base: en los libros, tras un ejercicio de traducción viene otro ejercicio. El ajuste por instrucciones es lo que convierte ese patrón en «pregunta → respuesta».",
          en: "Exactly base-model behaviour: in books, one translation exercise is followed by another. Instruction tuning is what turns that pattern into “question → answer”."
        }
      }
    },
    {
      h: { es: "Pocos ejemplos, muy limpios", en: "Few examples, very clean" },
      p: {
        es: [
          "Frente a los 3.000 millones de tokens del entrenamiento base, el ajuste usa del orden de 20.000-50.000 ejemplos de instrucciones y respuestas sencillas en ES/EN, y 1-2 horas de GPU. Aquí la calidad manda sobre la cantidad: ejemplos claros, respuestas correctas y breves, y variedad de tareas sencillas —traducir, resumir, explicar, listar— acordes a lo que un modelo de 145 M puede hacer de verdad.",
          "También se le enseña a parar: la marca de fin de respuesta es tan importante como la respuesta. Sin ella, el modelo seguiría inventando la siguiente pregunta del usuario."
        ],
        en: [
          "Against base training's 3 billion tokens, tuning uses on the order of 20,000-50,000 examples of instructions and simple answers in ES/EN, and 1-2 GPU hours. Here quality rules over quantity: clear examples, correct brief answers, and a variety of simple tasks —translate, summarise, explain, list— matched to what a 145M model can really do.",
          "It is also taught to stop: the end-of-answer marker matters as much as the answer. Without it, the model would go on inventing the user's next question."
        ]
      },
      numbers: {
        es: ["20.000-50.000 ejemplos ES/EN · 1-2 horas de GPU estimadas.", "Evaluación: preguntas fijas antes/después del ajuste, para medir el cambio con el mismo examen."],
        en: ["20,000-50,000 ES/EN examples · an estimated 1-2 GPU hours.", "Evaluation: fixed questions before/after tuning, to measure the change with the same exam."]
      }
    },
    {
      h: { es: "Lo que el ajuste no puede dar", en: "What tuning cannot give" },
      p: {
        es: [
          "El ajuste no añade conocimiento nuevo ni capacidad de razonamiento largo: ordena lo que hay. Si el modelo base no aprendió un hecho, el ajustado lo inventará con mejor formato. Por eso la evaluación final será honesta y con preguntas fijas: qué responde bien en ES y en EN, dónde inventa y dónde se rompe.",
          "Tampoco convierte a ROOT en un asistente fiable: seguirá siendo un modelo pequeño que escribe párrafos coherentes y responde cosas sencillas. Esa es la promesa real, y el aula la mostrará tal cual."
        ],
        en: [
          "Tuning adds no new knowledge and no long-reasoning ability: it organises what is there. If the base model never learned a fact, the tuned one will invent it in better format. That is why the final evaluation will be honest, with fixed questions: what it answers well in ES and EN, where it invents and where it breaks.",
          "Nor does it turn ROOT into a reliable assistant: it remains a small model that writes coherent paragraphs and answers simple things. That is the real promise, and the classroom will show it as it is."
        ]
      }
    }
  ],
  summary: {
    es: [
      "El modelo base continúa texto; el ajuste le enseña la forma pregunta → respuesta y a parar.",
      "20.000-50.000 ejemplos limpios ES/EN, 1-2 horas de GPU, evaluación antes/después con preguntas fijas.",
      "El ajuste ordena lo aprendido; no crea conocimiento ni fiabilidad de asistente grande."
    ],
    en: [
      "The base model continues text; tuning teaches it the question → answer shape and how to stop.",
      "20,000-50,000 clean ES/EN examples, 1-2 GPU hours, before/after evaluation with fixed questions.",
      "Tuning organises what was learned; it creates neither knowledge nor big-assistant reliability."
    ]
  }
},
{
  id: "cuantizacion",
  ready: false,
  activates: {
    es: "Cuando el modelo esté entrenado, esta lección se contrastará con medidas reales en el Oracle: tamaño del fichero GGUF, tokens por segundo en CPU y memoria ocupada conviviendo con el resto de servicios.",
    en: "Once the model is trained, this lesson will be checked against real measurements on the Oracle: GGUF file size, tokens per second on CPU, and memory used alongside the other services."
  },
  title: { es: "7 · Cuantización y despliegue", en: "7 · Quantization and deployment" },
  opening: {
    es: "El modelo entrenado vive en una GPU; tiene que vivir en el Oracle, una CPU ARM compartida. La cuantización comprime sus números para que quepa y corra rápido, perdiendo un poco de precisión a cambio. Esta lección explica el trato y los límites honestos del despliegue.",
    en: "The trained model lives on a GPU; it has to live on the Oracle, a shared ARM CPU. Quantization compresses its numbers so it fits and runs fast, giving up a little precision in exchange. This lesson explains the trade and the honest limits of the deployment."
  },
  blocks: [
    {
      h: { es: "Menos bits por número", en: "Fewer bits per number" },
      p: {
        es: [
          "Cada parámetro es un número. En fp32 ocupa 4 bytes; en fp16, 2. Cuantizar es guardarlo con menos bits: a 8 bits (Q8) cada peso es un entero de un byte con una escala por bloque; a 4 bits (Q4), medio byte. El modelo se hace 2-4 veces más pequeño y la CPU lo lee mucho más rápido, porque generar texto es, en gran parte, leer todos los pesos por cada token.",
          "El precio es precisión: los pesos redondeados hacen al modelo un poco peor. A 8 bits la pérdida de calidad es casi inapreciable; a 4 bits es pequeña pero medible. La decisión Q8 frente a Q4 se tomará midiendo velocidad y calidad reales en el Oracle, no por fe."
        ],
        en: [
          "Every parameter is a number. In fp32 it takes 4 bytes; in fp16, 2. Quantizing means storing it with fewer bits: at 8 bits (Q8) each weight is a one-byte integer with a per-block scale; at 4 bits (Q4), half a byte. The model becomes 2-4 times smaller and the CPU reads it much faster, because generating text is, largely, reading all the weights for every token.",
          "The price is precision: rounded weights make the model slightly worse. At 8 bits the quality loss is almost unnoticeable; at 4 bits it is small but measurable. The Q8 versus Q4 decision will be made by measuring real speed and quality on the Oracle, not by faith."
        ]
      },
      numbers: {
        es: ["145 M de parámetros: fp16 ≈ 290 MB · Q8 ≈ 145 MB · Q4 ≈ 73 MB (más escalas y la caché de contexto).", "Presupuesto en el Oracle: máximo 2-3 GB de RAM y 1-2 CPU para la inferencia, conviviendo con el resto de servicios.", "Velocidad esperada en CPU ARM: del orden de 5-20 tokens/s según cuantización y carga, a medir."],
        en: ["145M parameters: fp16 ≈ 290 MB · Q8 ≈ 145 MB · Q4 ≈ 73 MB (plus scales and the context cache).", "Oracle budget: at most 2-3 GB of RAM and 1-2 CPUs for inference, alongside the other services.", "Expected speed on ARM CPU: on the order of 5-20 tokens/s depending on quantization and load, to be measured."]
      },
      predict: {
        q: { es: "¿Por qué cuantizar a 4 bits acelera la generación en CPU, si hay que deshacer la compresión al calcular?", en: "Why does 4-bit quantization speed up generation on CPU, if the compression must be undone to compute?" },
        options: {
          es: ["Porque el modelo se vuelve más listo", "Porque generar es sobre todo leer pesos de memoria: la mitad de bytes, casi el doble de rápido", "Porque usa menos contexto"],
          en: ["Because the model becomes smarter", "Because generating is mostly reading weights from memory: half the bytes, almost twice as fast", "Because it uses less context"]
        },
        correct: 1,
        explain: {
          es: "En CPU el cuello de botella es el ancho de banda de memoria, no la aritmética: por cada token hay que leer prácticamente todos los pesos. Menos bytes por peso = menos lectura = más tokens por segundo.",
          en: "On CPU the bottleneck is memory bandwidth, not arithmetic: for each token practically all weights must be read. Fewer bytes per weight = less reading = more tokens per second."
        }
      }
    },
    {
      h: { es: "GGUF y llama.cpp: el reproductor", en: "GGUF and llama.cpp: the player" },
      p: {
        es: [
          "El modelo entrenado se exporta al formato GGUF y lo sirve llama.cpp, el motor abierto especializado en ejecutar modelos de la familia Llama en CPU. Aquí se cobra la decisión de la lección 3: al tener forma Llama, ROOT se sirve con una herramienta madura en vez de un motor casero.",
          "Esta aula ya está preparada para hablar con ese motor: el servidor tiene una cola de una generación cada vez y límites por visitante, y hoy responde con honestidad «modelo aún no desplegado» hasta que el motor esté en marcha en el Oracle."
        ],
        en: [
          "The trained model is exported to GGUF format and served by llama.cpp, the open engine specialised in running Llama-family models on CPU. This is where lesson 3's decision pays off: having the Llama shape, ROOT is served by a mature tool instead of a home-made engine.",
          "This classroom is already prepared to talk to that engine: the server has a queue of one generation at a time and per-visitor limits, and today it honestly answers “model not deployed yet” until the engine is running on the Oracle."
        ]
      }
    },
    {
      h: { es: "Límites honestos de un servidor compartido", en: "Honest limits of a shared server" },
      p: {
        es: [
          "El Oracle no es solo de ROOT: convive con otros servicios de Jon. Por eso la generación pública lleva cola de uno (si alguien está generando, los demás esperan unos segundos), límite de generaciones por visitante y hora/día, y un máximo de tokens por respuesta. No es desconfianza: es que una CPU de 4 núcleos compartida no da para más, y prometer lo contrario sería mentir.",
          "El diseño con 16 GB de RAM como presupuesto —aunque la máquina mida más— deja margen para que nada de lo demás se resienta. Si ROOT algún día necesita más, se decidirá con medidas de uso reales delante."
        ],
        en: [
          "The Oracle is not ROOT's alone: it lives alongside Jon's other services. That is why public generation has a queue of one (if someone is generating, others wait a few seconds), a per-visitor generation limit per hour/day, and a maximum tokens per answer. It is not distrust: a shared 4-core CPU cannot do more, and promising otherwise would be lying.",
          "Designing with a 16 GB RAM budget —even if the machine measures more— leaves headroom so nothing else suffers. If ROOT ever needs more, it will be decided with real usage measurements in front of us."
        ]
      }
    }
  ],
  summary: {
    es: [
      "Cuantizar: fp16 ≈290 MB → Q8 ≈145 MB → Q4 ≈73 MB, con pérdida de calidad pequeña y medible.",
      "GGUF + llama.cpp sirven la forma Llama en CPU ARM; esta aula ya tiene cola de 1 y límites por visitante.",
      "Presupuesto honesto: 2-3 GB de RAM, 5-20 tokens/s esperados a medir, conviviendo con el resto de servicios."
    ],
    en: [
      "Quantizing: fp16 ≈290 MB → Q8 ≈145 MB → Q4 ≈73 MB, with small, measurable quality loss.",
      "GGUF + llama.cpp serve the Llama shape on ARM CPU; this classroom already has a queue of 1 and per-visitor limits.",
      "Honest budget: 2-3 GB of RAM, an expected 5-20 tokens/s to be measured, alongside the other services."
    ]
  }
}
];
