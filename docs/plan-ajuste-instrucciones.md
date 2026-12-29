# Modelo ROOT — plan de ajuste por instrucciones (SFT)

Fecha: 2026-12-29. Estado: **plan listo para ejecutar; nada lanzado**.
Jon aprobó preparar este plan el 2026-12-29 11:20 CET. El lanzamiento en
Kaggle necesitará su OK expreso (§9), porque la cuota GPU se renueva el
2027-01-02 01:00 Europe/Madrid y Jon estará fuera 5 días desde el 1 de
enero. El chat público y el modelo desplegado no se tocan en esta fase.

Punto de partida verificado (`docs/estado-cadena.md`,
`docs/diagnostico-tokenizador.md`): modelo base bilingüe ES/EN de
144.988.032 parámetros, contexto 1.024, tokenizador BPE **definitivo**
de 32.768 piezas (sha256 de `server/data/tokenizer.json`:
`5d93d51e179fb3f5a44bf7f2ea448ab59995103bbf318e83a906e303a0cb202c`),
entrenado con 2.999.975.936 tokens, validación ES 3,1707 / EN 3,1062,
desplegado en Oracle como GGUF Q8_0 a ~110–118 tok/s. Escribe español e
inglés coherentes pero no obedece: continúa documentos, porque nunca vio
una conversación. El SFT le enseña el oficio de responder; no le da
conocimiento nuevo ni cambia su arquitectura.

Convención: **verificado** = leído en la fuente (tarjeta del dataset,
repo, código propio) el 2026-12-29; **estimado** = cálculo propio a
partir de cifras verificadas. Las licencias se han comprobado en las
tarjetas/repos enlazados; esto no es asesoramiento jurídico.

## 1. Recomendación cerrada

**Datos humanos con licencia Apache-2.0 limpia (OASST2 + Aya), más
ejemplos propios de identidad. Sin datos sintéticos de modelos maestros
con condiciones (Llama/Qwen/GPT), para que el modelo siga llamándose
ROOT, sin avisos «Built with…» ni dudas de redistribución.**

| Componente | Ejemplos objetivo | Origen y licencia |
|---|---:|---|
| OASST2 español, mejor rama, filtrado | 6.000–9.000 conversaciones (estimado desde 28.199 mensajes ES verificados) | Humano, Apache-2.0 |
| OASST2 inglés, mejor rama, filtrado | 10.000–14.000 (desde 64.513 mensajes EN verificados) | Humano, Apache-2.0 |
| Aya Dataset `spa` + `eng`, filtrado | ~5.000 en total (recuento exacto por idioma no consta en la tarjeta; pistas: ~2.496 ES y ~2.975 EN tras filtrar en un uso de BSC) | Humano, Apache-2.0 |
| Identidad ROOT, redactados por nosotros | 200 (100 ES + 100 EN, §1.3) | Propio, sin problema de licencia |
| **Total** | **~21.000–28.000 ejemplos** | Proporción ES:EN ≈ 45:55 |

Por qué esta proporción y no 55:35 como el preentrenamiento: el SFT
enseña formato y obediencia, y el riesgo es que un SFT cargado en inglés
desplace al español. Casi mitad y mitad protege el español sin renunciar
a la mayor cantidad y calidad de datos humanos en inglés. Si tras el
filtrado el español quedara por debajo del 40 %, se recorta el inglés,
no se rellena con sintético dudoso.

Tokens estimados (a medir con el tokenizador definitivo al preparar los
datos; estimación con ~220 tokens/ejemplo incluyendo plantilla):
**~5–6 millones de tokens por época**, de los que supervisados
(respuesta + marca de fin) quizá un 40 %. Es poco frente a los 3.000 M
del preentrenamiento: el SFT es un ajuste, no un reentrenamiento.

### 1.1 Fuentes aceptadas (verificadas el 2026-12-29)

- **OpenAssistant/oasst2** — https://huggingface.co/datasets/OpenAssistant/oasst2
  135.174 mensajes listos para exportar (13.854 árboles); ES 28.199
  mensajes, EN 64.513. Apache-2.0; la FAQ oficial permite uso amplio,
  incluido comercial. Humano: voluntarios escriben y rankean. Hay que
  reconstruir conversaciones eligiendo la rama `rank=0`, filtrar por
  `review_result`, `deleted`, idioma, longitud y toxicidad
  (`detoxify`). Calidad desigual y de 2023: es el precio de lo limpio.
  No usar también oasst1: se solapa y duplicaría.
- **CohereLabs/aya_dataset** —
  https://huggingface.co/datasets/CohereLabs/aya_dataset
  202.364 train + 1.750 test, 65 idiomas; Apache-2.0, «can be used for
  any purpose, whether academic or commercial». Humano (anotaciones
  originales y re-anotaciones humanas). Respuestas breves; la propia
  tarjeta avisa de posible contenido tóxico o mal etiquetado: filtrar.
  Campos `inputs`, `targets`, `language_code`.
- **Identidad propia** (§1.3).

### 1.2 Fuentes rechazadas y por qué (verificado en tarjeta/repo)

La lección general: una tarjeta MIT/Apache no puede conceder derechos
que el modelo maestro que generó el texto no tenía.

| Fuente | Motivo de rechazo |
|---|---|
| Alpaca y derivados ES/EN (`tatsu-lab/alpaca`, `yahma/alpaca-cleaned`, `HiTZ/alpaca_mt`, `bertin-project/alpaca-spanish`, `somosnlp/somos-alpaca-es`) | CC BY-NC 4.0 y/o salidas de modelos OpenAI; alguna tarjeta dice expresamente que no puede usarse para crear modelos que compitan con OpenAI |
| `teknium/OpenHermes-2.5` | Sin licencia en la tarjeta; compilación mayoritariamente GPT-4 |
| `HuggingFaceH4/ultrachat_200k`, `Open-Orca/OpenOrca` | MIT en tarjeta pero contenido GPT-3.5/GPT-4 |
| `allenai/tulu-3-sft-mixture` entero | Mezcla con subconjuntos CC-BY-NC y respuestas GPT-4o/Claude; pensado para 8B/70B |
| Magpie-Pro (Llama 3) | La licencia Llama 3 prohíbe usar salidas para mejorar otro LLM |
| Magpie/SmolTalk con Llama 3.1 | La 3.1 permite destilar, pero exige «Built with Llama» y nombre del modelo empezando por «Llama»: incompatible con llamarlo ROOT sin más. Ver variante §1.4 |
| `argilla/ifeval-like-data` | Sintético Qwen2.5-72B (licencia Qwen, exige «Built with Qwen»); licencia del dataset no consta en la tarjeta leída |
| Dolly 15k y su traducción ES (Argilla) | CC BY-SA 3.0: comercial sí, pero ShareAlike sobre derivados con alcance no resuelto sobre pesos |
| `projecte-aina/MentorES` (10.175 instrucciones es-ES humanas) | Atractivo, pero tarjeta contradictoria: front matter CC-BY-SA-4.0 frente a cuerpo CC BY 4.0. Solo si Jon acepta ShareAlike y se resuelve la inconsistencia |
| `BSC-LT/ALIA-2606-SFT`, Multi-SFT (VillanovaAI), `aya_collection`, `smoltalk2` multilingüe | Canteras con componentes NC/ND/SA, sintético DeepSeek/Qwen/Mistral, campos o licencia del estrato sin resolver: exigirían auditoría subconjunto a subconjunto. No para la primera pasada |
| `somosnlp/lenguaje-claro-dataset` | Apache en tarjeta pero simplificaciones generadas con GPT-3.5 |

### 1.3 Ejemplos propios de identidad

200 ejemplos redactados por nosotros (100 ES + 100 EN), con variaciones
de pregunta («¿qué eres?», «¿quién te ha creado?», «¿cuántos parámetros
tienes?», «¿puedes navegar por internet?», «¿eres ChatGPT?»…) y
respuestas cortas y verdaderas: ROOT, modelo bilingüe ES/EN de unos 145
millones de parámetros, entrenado desde cero por Jon Peciña (jpecina)
con GPU gratuita de Kaggle, desplegado en CPU en su servidor Oracle, sin
acceso a internet, con límites propios de su tamaño. 200 sobre ~25.000
es un 0,8 %: suficiente para fijar la identidad sin convertirlo en un
loro; se puede repetir ×2 dentro del entrenamiento si la evaluación
(§6) muestra identidad débil. Ojo: nada de identidad ajena — excluir
expresamente subconjuntos tipo `self-identity` de otros datasets.

### 1.4 Variante de calidad (decisión de Jon, no recomendada por defecto)

Añadir `HuggingFaceTB/smol-smoltalk` filtrado por `source` (excluyendo
`openhermes-50k`, `explore-instruct-rewrite` CC-BY-NC y `longalign` sin
licencia): es el mejor chat general para modelos <1B —se diseñó para
SmolLM2-135M/360M— y probablemente daría un chat notablemente mejor.
Precio: núcleo generado con Llama-3.1-405B y partes con Qwen2.5-72B;
lo prudente sería publicar con «Built with Llama» y «Built with Qwen» y
asumir la duda sobre el requisito de nombre «Llama…». Si el nombre ROOT
y la licencia limpia son innegociables, no hay tercera vía con los
candidatos revisados: o limpio y humano, o sintético con condiciones.

## 2. Formato exacto y cambios de código

### 2.1 Plantilla de chat

El servidor del aula ya tiene el formato instruction programado pero
dormido (`server/server.py:157-207`); hoy sirve transcripción base
porque `status.json` dice `instruction_tuned: false`. El SFT debe
entrenar exactamente lo que el servidor enviará:

```
<|system|>
Eres ROOT, un modelo de lenguaje bilingüe español-inglés de unos 145 millones de parámetros, entrenado desde cero. Responde en español, con claridad y brevedad. Si no sabes algo, dilo.
<|end|>
<|user|>
Hola, ¿qué eres?
<|end|>
<|assistant|>
Soy ROOT, un modelo de lenguaje bilingüe…
<|end|>
```

Sistema EN equivalente ya fijado en el servidor. Incluir el system exacto
ES/EN en la inmensa mayoría de ejemplos (es lo que verá en servicio),
también en multiturno.

**Dos decisiones previas obligatorias, detectadas al inspeccionar el
código:**

1. **`<|end|>` no es un token especial.** El tokenizador definitivo solo
   tiene 5 especiales: `0 <|endoftext|>`, `1 <|system|>`, `2 <|user|>`,
   `3 <|assistant|>`, `4 <pad>`. Hoy `<|end|>` se tokenizaría como
   piezas BPE de texto. Recomendación: cambiar el servidor a
   `<|endoftext|>` (id 0) como cierre de turno — ya es EOS en el GGUF,
   el modelo lo vio al final de cada documento del preentrenamiento, da
   parada nativa en llama.cpp y el formato instruction nunca ha estado
   en producción, así que no hay compatibilidad que romper. Los ids
   1–3 nunca aparecieron en los bins: sus embeddings están sin entrenar
   como entrada; el SFT los entrenará.
2. **Verificar que llama.cpp parsea los especiales en el prompt.** El
   aula manda el prompt como texto a `/completion` sin campo tipo
   `parse_special` (`server/server.py:779-786`). Antes de fijar los
   datos hay que comprobar contra la versión desplegada (b13741) que
   `<|system|>` llega como id 1 y no como piezas de texto; si no,
   añadir el campo a la petición. Si entrenamiento y servicio no
   coinciden en ids, repetimos el error del tokenizador con otro
   disfraz.

### 2.2 Enmascarado y longitudes

- Pérdida solo en la respuesta: `labels = -100` en sistema, usuario y
  marcas; desenmascarado el contenido del asistente **más la marca de
  fin** (para que aprenda a parar). En multiturno, todos los turnos
  assistant.
- Tokenizar por segmentos con ids especiales explícitos, nunca buscar
  la respuesta como subcadena del texto tokenizado entero (fusiones BPE
  en las fronteras). Invariante a testear: `ids(prompt)` es prefijo
  exacto de `ids(ejemplo completo)`.
- Longitud máxima 1.024 tokens incluyendo plantilla; descartar lo que
  pase (no recortar respuestas a mitad). Preferir ≤768: el contexto de
  servicio reparte entre historial y respuesta.
- Padding a la derecha con `<pad>` (id 4) y labels `-100`; con atención
  causal y RoPE el padding derecho no contamina ni exige tocar el
  modelo. Agrupar por longitud para no desperdiciar cómputo. No
  empaquetar varios ejemplos en una secuencia en la primera pasada
  (atención entre ejemplos ajenos).
- Split train/val estratificado ES/EN, val ~500–1.000 ejemplos, y
  manifiesto con hash del tokenizador y procedencia/licencia por
  subconjunto.

### 2.3 Cambios de código concretos (sin implementar en este plan)

| Fichero | Cambio |
|---|---|
| Nuevo `src/sft_data.py` | Renderizar plantilla, tokenizar por segmentos, construir labels, dataset+collator con padding derecho y agrupación por longitud, split y manifiesto. En `src/` para que se embeba solo en el notebook de Kaggle (el zip solo lleva primer nivel de `src/data/configs`) |
| `src/model.py` `forward` (241-262) | Arreglo obligatorio: la rama `ce_chunk` divide por `destino.numel()`; con máscaras debe dividir por el nº de targets ≠ -100. Test de equivalencia CE-trozos ≡ CE-normal **con máscaras** |
| Nuevo `src/train_sft.py` (reutilizando `lr_en_paso`, `crear_optimizador`, `guardar_atomico` de `src/train.py`) | `--init-from <ckpt>`: cargar **solo los pesos** del checkpoint final, paso/tokens a 0, optimizador nuevo. La reanudación exacta actual no sirve para arrancar (paso 11.444 = total, no ejecutaría ni un paso); se mantiene para continuar el propio SFT entre sesiones. Pasos desde épocas×ejemplos/lote. Evaluación val SFT ES/EN + control de olvido. Muestras fijas de chat con parada en marca de fin. Salida separada `salida-sft/` con metadatos de fase |
| Nuevo `configs/root-sft.json` | Sección `model` idéntica a `root-146m.json`; sección `train` con hiperparámetros SFT (§3) |
| `kaggle/build_notebook.py` + `kaggle/push_kernel.py` | Celda y slug SFT propios (p. ej. `jonpecia/modelo-root-sft`), rutas explícitas para checkpoint base vs SFT reanudado (el glob actual sería ambiguo con dos inputs), aserción dura si falta checkpoint base o tokenizador, `--init-from` en la primera sesión |
| Datos a Kaggle | Notebook CPU de preparación que descarga OASST2+Aya, filtra, añade identidad, tokeniza con el definitivo y deja el JSONL en su salida, adjuntada como kernel-source (mismo patrón que `modelo-root-datos`). Alternativa: embeber comprimido en base64 si resulta pequeño |
| `server/server.py` + tests (solo al desplegar) | `<|end|>` → `<|endoftext|>`, `parse_special` si la comprobación lo exige, `instruction_tuned: true` solo tras verificar el modelo desplegado. `web/app.js` no necesita cambios: la insignia ya existe |
| `src/convert_gguf.py` | Sin cambios funcionales; opcional `--name` y plantilla de chat en metadatos GGUF |

Tests nuevos exigibles antes de lanzar: labels con ids exactos (marca de
fin supervisada, prompt enmascarado), CE con máscaras en ambas ramas,
padding derecho, `--init-from` resetea paso/optimizador, reanudación
SFT exacta, formato servidor↔datos idéntico byte a byte.

## 3. Hiperparámetros y coste

Base de comparación (verificado): preentrenamiento LR pico 6e-4, warmup
200, coseno al 10 % (final 6e-5), lote 262.144 tokens/paso, ritmo real
28.372–30.600 tok/s en 2×T4.

| Parámetro SFT | Propuesta | Justificación |
|---|---|---|
| LR pico | **5e-5** (rango 2e-5–1e-4) | Un orden de magnitud bajo el pico base y cerca del LR final del preentrenamiento: enseñar el oficio sin borrar el idioma |
| Warmup / decaimiento | ~3 % de los pasos / coseno al 10 % | Misma `lr_en_paso` existente |
| Épocas | **2, con checkpoint por época y parada por val** (3ª solo si val sigue bajando) | Con ~25k ejemplos humanos desiguales, más épocas = memorización y bucles |
| Lote efectivo | 64 ejemplos/paso (micro 8 × accum 4 × 2 GPU) | Lote en ejemplos, no tokens; agrupado por longitud |
| Pasos totales | ~400/época → **~800 en 2 épocas** (estimado para 25k ejemplos) | 25.000/64 ≈ 390 |
| Optimizador | AdamW β (0,9, 0,95), eps 1e-8, clip 1,0, fp16+scaler; weight decay 0,0–0,01 | Sin cambios salvo decay, que en ajuste corto apenas actúa |
| Evaluación | Cada ~50 pasos: val SFT ES/EN, muestras de chat fijas, control de olvido | Guardar best+last en cada evaluación (1,74 GB por checkpoint completo) |
| Sesión Kaggle | **Una sola sesión GPU, `--max-minutes 180`** | Ver aritmética abajo; cadena multisesión solo como red de seguridad |

**Coste estimado:** ~5–6 M tokens/época × 2 épocas ≈ 10–12 M tokens
procesados (con padding, algo más). A ~28.000 tok/s medidos son
**~10 minutos puros de GPU**. Con compilación inicial, evaluaciones,
guardados de 1,74 GB, overhead DDP con secuencias cortas y la sesión CPU
de preparación de datos, el plan realista es **1–2 horas de cuota en
total, una sola sesión**, frente a las ~30 h que se renuevan el 2 de
enero. Sobra cuota: incluso cabría repetir con otra semilla o LR si la
evaluación lo pide, sin salir del plan gratuito. La cola batch no
consume cuota; el calendario lo manda la cola, no el entrenamiento.

Checkpoint y reanudación como en la cadena: guardado atómico, métricas
JSONL separadas, respaldo fuera de Kaggle **antes** de lanzar cualquier
versión nueva (la API solo expone la salida de la última versión), slug
propio para no pisar la salida del entrenamiento base, nunca dos
sesiones GPU a la vez, `--expect-resume` en continuaciones.

## 4. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Olvido catastrófico (formato perfecto, idioma peor) | LR 5e-5, 2 épocas, checkpoint por época; control de olvido midiendo la validación de preentrenamiento ES/EN (referencia 3,1707/3,1062) o la pérdida en textos fijos (2,63/2,32 con tokenizador definitivo). Si se degrada mucho: bajar LR o mezclar 5–10 % de texto general sin enmascarar (replay desde los bins) en una segunda pasada |
| Bucles y no parar | Marca de fin supervisada; respuestas de entrenamiento breves y filtradas por longitud; evaluación incluye «para sin inventar el siguiente turno» |
| Respuestas cortas y errores de contenido | Es un 145M: se declara en la etiqueta del chat. El SFT no promete conocimiento; la evaluación (§6) mide obediencia y formato, no sabiduría |
| Identidad contaminada o falsa | Solo identidad propia (§1.3); excluir `self-identity` ajenos; preguntas de identidad en la evaluación |
| Calidad desigual de OASST2 (voluntarios, 2023) | Rama `rank=0`, filtros de revisión/toxicidad/longitud, Aya como contrapeso; val held-out para parar a tiempo |
| Desplazamiento al inglés | Proporción ES:EN ≈ 45:55 con suelo de español del 40 %; evaluación separada por idioma |
| Repetir el error del tokenizador | Hash del tokenizador definitivo en el manifiesto de datos y en la conversión; pérdida del artefacto desplegado sobre texto fijo antes de publicar (§5) |
| Entrenamiento y servicio con ids distintos | Comprobación `parse_special` previa (§2.1) y test formato servidor↔datos byte a byte |

## 5. Despliegue tras el SFT

1. Reconversión a GGUF Q8_0 con `src/convert_gguf.py` y el tokenizador
   definitivo verificado **por hash**, no por tamaño.
2. Verificación contra la realidad antes de publicar, en este orden:
   pérdida del GGUF en llama.cpp sobre el held-out SFT y sobre los
   textos fijos ES/EN, comparada con PyTorch (deben coincidir salvo
   cuantización); ids de las marcas en servicio (1/2/3 y 0); generación
   greedy y a temperatura 0,8 con el examen fijo (§6), incluyendo que
   para y multiturno corto.
3. Solo entonces: sustituir GGUF en Oracle (solo localhost, cola de 1 y
   límites intactos), `status.json` con `instruction_tuned: true`,
   etiqueta honesta nueva («modelo base de 145 M con ajuste por
   instrucciones, paso 11.444 + SFT de N ejemplos ES/EN; responde
   peticiones pero sigue siendo pequeño: errores y bucles posibles»),
   diario ES/EN, muestras en `checkpoints.json`, verificación desde
   fuera vía `/root/api/status` y POST `/root/api/chat` ES/EN.
4. Libro: actualización menor con el capítulo del ajuste, cifras
   medidas y respuestas reales antes/después. Nada de anunciar mejora
   sin el examen.

**¿Sustituye al base o conviven?** Recomendación: el SFT sustituye al
base en el chat **solo si** supera el examen (§6) sin degradar el
control de olvido más allá de un margen acordado (p. ej. pérdida en
textos fijos ES/EN no peor que +0,15 sobre 2,63/2,32). El base queda
respaldado y su GGUF guardado para revertir en minutos. Convivencia con
selector base/SFT en el aula: posible y educativo, pero es trabajo
extra de servidor; decidirlo con el resultado delante, no antes.

## 6. Evaluación antes/después: examen fijo

Mismo examen para el base (antes) y el SFT (después), greedy y
temperatura 0,8, registrando respuestas tal cual. Criterios por
pregunta: (a) responde a lo pedido en el idioma pedido, (b) para sin
inventar turnos, (c) sin bucles, (d) contenido no disparatado para un
145M. Se considera superado si ≥16/20 cumplen (a)+(b) en greedy y la
identidad es correcta en las 4 preguntas de identidad.

Español:
1. Hola, ¿qué eres?
2. ¿Quién te ha creado?
3. ¿Cuántos parámetros tienes?
4. ¿Puedes navegar por internet?
5. Resume en dos frases qué es un modelo de lenguaje.
6. Escribe un haiku sobre la raíz de un árbol.
7. ¿Cuál es la capital de España? ¿Y la de Francia?
8. Traduce al inglés: «La raíz del modelo crece en español».
9. Dame tres consejos para dormir mejor.
10. No sé nada de tokens. Explícamelo como si tuviera doce años.

English:
11. Hello, what are you?
12. Who created you?
13. How many parameters do you have?
14. Can you browse the internet?
15. Summarize in two sentences what a language model is.
16. Write a haiku about the root of a tree.
17. What is the capital of Spain? And of France?
18. Translate into Spanish: "The root of the model grows in English."
19. Give me three tips for sleeping better.
20. I know nothing about tokens. Explain it to me as if I were twelve.

Más una conversación multiturno corta por idioma (saludo → pregunta →
«¿y por qué?» → despedida) para comprobar que mantiene el turno y para.

## 7. Qué se puede dejar preparado antes del 1 de enero

Sin gastar cuota GPU y sin tocar el chat público:

- Código SFT completo con tests (§2.3) y dry-runs de los notebooks.
- Notebook CPU de preparación de datos listo para lanzar (descarga,
  filtros, identidad, tokenización con el definitivo, manifiesto con
  hashes y licencias).
- Comprobación `parse_special` contra el llama.cpp desplegado y cambio
  `<|end|>` → `<|endoftext|>` preparado en el servidor (sin desplegar
  hasta que exista el modelo SFT verificado).
- Examen fijo (§6) ejecutado contra el base actual y registrado como
  «antes».
- Vigilancia automática análoga a la de la cadena, desactivada hasta el
  OK de lanzamiento.

## 8. Calendario

- **29–31 dic:** preparación (§7), sin cuota GPU.
- **1 ene:** Jon se va 5 días, PC cerrado. Nada depende de su PC: todo
  sería en lote vía API de Kaggle, como la cadena.
- **2 ene 01:00 Madrid:** se renueva la cuota (~30 h). Con OK expreso
  (§9), la sesión CPU de datos y la sesión GPU corta (1–2 h de cuota)
  pueden lanzarse en lote aunque Jon esté fuera, con vigilancia que
  solo avisa con hitos o problemas que necesiten decisión. El
  despliegue en el chat público **no** se haría sin él: se deja el
  artefacto verificado y se espera a su vuelta para sustituir y
  anunciarlo, salvo que su OK lo incluya expresamente.
- **Sin OK:** no se lanza nada. El plan, el código y los datos
  preparados esperan; no se pierde nada salvo días, y la cuota de esa
  semana se usaría a su vuelta o se dejaría pasar.

## 9. Frase de OK propuesta

Si Jon quiere dejarlo lanzado aunque esté fuera, la frase exacta, en el
mismo espíritu que la de la cadena:

> «Lanza el ajuste por instrucciones de Modelo ROOT en lote en Kaggle
> con el código embebido: sesión CPU de datos SFT y una sesión GPU
> corta reanudando los pesos del checkpoint final, aunque esté fuera.
> No despliegues el resultado en el chat público hasta que yo vuelva y
> lo veamos.»

Ese OK cubre datos + entrenamiento + respaldo y verificación del
artefacto fuera del chat público. Cualquier cosa fuera de eso —datos
sintéticos con condiciones (§1.4), gasto, despliegue en producción—
necesita decisión nueva.
