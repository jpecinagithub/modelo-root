# Diagnóstico 2026-12-29: ensalada en el chat = tokenizador equivocado

Jon probó el chat (temperatura 0,80) y dijo «Esto no tiene mucho
sentido». Tenía razón. Esto es lo que se midió y lo que se corrigió.

## Evidencia

Textos fijos de referencia (prosa ES/EN escrita para la prueba,
~110/97 tokens), mismo prompt tokenizado id a id:

| Medición | ES | EN |
|---|---|---|
| Validación del entrenamiento (paso 11.444) | 3,1707 | 3,1062 |
| Pérdida GGUF desplegado (llama.cpp, top-500) | 7,43 | 7,32 |
| Pérdida checkpoint original (forward numpy propio) | 9,83 | 9,64 |
| Pérdida checkpoint con tokenizador definitivo (numpy) | 2,63 | 2,32 |
| Pérdida GGUF corregido (llama.cpp) | 2,84 | 2,31 |

- El top-5 del GGUF y del checkpoint coincidía en ids y logprobs
  (p. ej. prompt ES: ` de` −4,03/−4,02, ` y`, ` that`, `om`, `\n`):
  la conversión (permuta RoPE q/k, GQA 14/7, embeddings atados,
  Q8_0) era fiel. La verificación anterior («top-5 idéntico») era
  correcta pero insuficiente: comparaba dos copias del mismo error.
- El muestreo no era el problema: el aula solo pasa temperatura;
  defaults de llama.cpp sanos (top_k 40, top_p 0,95, min_p 0,05,
  repeat_penalty 1,0). Greedy y temperatura 0,2/0,7 salían igual
  de rotos.
- Causa raíz: `server/data/tokenizer.json` era el tokenizador
  **provisional** de la primera oleada (único commit que lo tocó:
  `4ac0d1f`). El definitivo se entrenó en la sesión de datos de
  Kaggle (`datos/tokenizer.json` en la salida de
  `jonpecia/modelo-root-datos`) y con él se tokenizaron los bins.
  Ambos tienen 32.768 piezas y 32.507 merges, pero solo **345
  piezas comparten id**. El modelo aprendió en el espacio de ids
  definitivo; el GGUF y el probador del aula hablaban el provisional.

## Corrección (2026-12-29)

1. Descargado `datos/tokenizer.json` definitivo de Kaggle y
   sustituido en `server/data/tokenizer.json` y en
   `/opt/modelo-root/data/tokenizer.json` (chmod 644).
2. Reconvertido el checkpoint final a GGUF Q8_0 con ese tokenizador:
   155.295.552 bytes, sha256 `8b78789c…be3f2`. Sustituido en
   `/opt/modelo-root/models/` y reiniciados `root-llm` y aula
   (solo localhost, cola de 1 y límites intactos).
3. Muestras de `checkpoints.json` y diario del aula actualizados
   (entrada 20, ES/EN); aula redesplegada y verificada desde fuera.

## Verificación tras la corrección

- llama.cpp: pérdida 2,84 ES / 2,31 EN sobre los textos fijos;
  top-5 sensato (` se`, ` el`, ` es` / ` it`, ` the`).
- Greedy ES: «se convierte en un lenguaje de signos. El Modelo ROOT
  es un lenguaje de signos que se utiliza para representar la
  realidad…» (con bucle posterior, típico de modelo base pequeño).
- Greedy EN: «it is called a model. The model is a set of rules
  that govern how a language model learns…»
- API pública del aula: 118,1 tok/s ES y 118,4 tok/s EN a
  temperatura 0,8, texto coherente en ambos idiomas.

## Lección

Un tokenizador no se identifica por vocabulario y merges: dos
tokenizadores distintos pueden tener el mismo tamaño. Antes de
convertir o desplegar, verificar la identidad del tokenizador
(hash del vocabulario) contra el manifiesto/salida de la sesión
de datos, y medir la pérdida del artefacto desplegado sobre texto
conocido comparándola con la validación del entrenamiento. Un
top-5 que coincide entre checkpoint y GGUF solo prueba que la
copia es fiel, no que el sistema completo sea correcto.

Nota: los ejemplos de tokenización del libro y del aula anteriores
a esta fecha se midieron con el tokenizador provisional; los
conteos pueden variar ligeramente con el definitivo.
