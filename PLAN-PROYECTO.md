# Modelo ROOT — proyecto con cuellos de botella

Fecha: 2026-12-27. Estado: APROBADO y en marcha. Jon delegó el liderazgo completo, pidió aplicación educativa viva en Oracle en tres días (objetivo 2026-12-30) y confirmó cuenta de Kaggle verificada con token guardado por vía segura (API conectada y verificada en lectura, usuario jonpecia). Sin gasto previsto. Ver «Estado real» al final.

## Idea en una frase

Entrenar desde cero un modelo general bilingüe español-inglés de unos 146 millones de parámetros en la GPU gratuita de Kaggle, en sesiones reanudables, y desplegarlo cuantizado en el Oracle de Jon para servirlo en CPU con una web pública gratuita.

## Recursos reales y cuellos de botella

### Kaggle (entrenamiento)
- Cuota gratuita de GPU: unas 30 horas **por semana** (no al mes), según la documentación citada en fuentes de diciembre de 2026; puede variar según demanda.
- Hardware actual: 2× NVIDIA T4 de 16 GB cada una (la P100 se retiró en septiembre de 2026), 4 CPU y unos 29 GB de RAM por sesión.
- Sesión máxima: 12 horas. Espacio guardado en /kaggle/working: 20 GB.
- Cuellos de botella: sesiones cortadas a las 12 h, cola posible, 20 GB para datos+checkpoints, T4 sin bf16 (se entrena en fp16), y necesidad de cuenta verificada por teléfono para GPU.
- Consecuencia de diseño: entrenamiento **reanudable por sesiones**, checkpoint frecuente, datos pretokenizados y compactos, y nada que exija más de 20 GB en Kaggle.

### Oracle de Jon (despliegue)
- Servidor Linux ARM, 4 CPU, disco de 200 GB (espacio libre real a verificar antes de desplegar; en octubre de 2026 había unos 137 GB libres tras limpieza).
- RAM: 23 GB totales medidos; Jon pide diseñar con **16 GB** como presupuesto, y además convive con GAMER, NEXUS y demás servicios. Presupuesto para este modelo: máximo 2-3 GB de RAM y 1-2 CPU en inferencia.
- Sin GPU: la inferencia será en CPU ARM. Consecuencia: modelo de ~150 M cuantizado (Q8 ≈ 150 MB, Q4 ≈ 80 MB) y generación de un usuario cada vez con cola y límites, como en la app actual.
- Velocidad esperada en Oracle: orden de 5-20 tokens/segundo según cuantización y carga; a medir con prueba real antes de prometer nada.

### Resto de máquinas
- Portátil de Jon (Ryzen 3, 16 GB, sin GPU dedicada): solo para revisar, no entrena.
- VM de Muse (4 CPU virtuales, ~7,8 GB, procesos efímeros): prepara datos y código, pruebas cortas; no entrena el modelo grande.

## Modelo propuesto

- Arquitectura Transformer decoder, como el Toy Story pero a otra escala:
  - 145.905.536 parámetros exactos con: vocabulario 32.768, dimensión 896, 12 capas, 14 cabezas (64 por cabeza), contexto 1.024, MLP 3.584.
  - Alternativa menor si la medición de humo sale lenta: 110.906.112 parámetros (dimensión 768, 12 capas, 12 cabezas).
- Tokenizador BPE propio bilingüe de 32.768 piezas, entrenado con una muestra del corpus.
- Entrenamiento: fp16 en 2×T4 con DDP, lote efectivo de unos 0,5 millones de tokens por paso de optimizador (micro-lotes con acumulación), AdamW, warmup + coseno, checkpoint cada 30 minutos y al final de cada sesión.
- Objetivo de tokens: 3.000 millones (unas 20 veces los parámetros, regla de Chinchilla). A un ritmo estimado de 25.000-45.000 tokens/segundo en 2×T4, son 19-33 horas de GPU: cabe en la cuota de una semana si el ritmo se confirma, o en dos semanas sin prisa.
- Ajuste por instrucciones después: 20.000-50.000 ejemplos ES/EN de instrucciones y respuestas sencillas, 1-2 horas de GPU. Sin esto, el modelo solo continúa texto, como el Toy Story.

## Datos (la parte que decide la calidad)

Mezcla propuesta, solo fuentes con licencia clara:
- Inglés educativo y general: FineWeb-Edu (muestra), Wikipedia EN, libros de dominio público.
- Español: FineWeb-2 en español o equivalente abierto, Wikipedia ES, libros de dominio público.
- Sintético educativo tipo Cosmopedia (texto de libro de texto generado), si la licencia encaja.
- Matemáticas para no ser analfabeto en números. **Cero código**:
  decisión del 2026-12-27 (Jon delegó) porque no apareció fuente de
  código con licencia clara verificada; no se mete código dudoso.
- Reparto: 55 % inglés, 35 % español, 10 % matemáticas.
- Preparación fuera de Kaggle (VM de Muse + Oracle): limpieza, deduplicación ligera, tokenización y empaquetado en ficheros binarios compactos. 3.000 M de tokens en uint16 ocupan unos 6 GB: caben en los 20 GB de Kaggle junto a checkpoints si se gestiona bien.
- Validación separada ES y EN, nunca entrenada, para medir de verdad.

## Fases

0. **Medición de humo en Kaggle (1 sesión corta, ~1 h de cuota).** Notebook mínimo que entrena el modelo propuesto 15-30 minutos y mide tokens/segundo reales, memoria y guardado/reanudación de checkpoint. Con ese número se fija tamaño (146 M o 111 M) y calendario. Sin esta medición no se promete fecha.
1. **Datos y tokenizador.** Descarga, limpieza, mezcla, BPE 32.768, binarios train/val ES/EN, subida a Kaggle como dataset privado.
2. **Entrenamiento base por sesiones.** Sesiones de hasta 12 h reanudando desde checkpoint; cabina sencilla de métricas (pérdida ES/EN, tokens/s, ETA) y muestras fijas por checkpoint, como en el Toy Story. Diario de checkpoints.
3. **Ajuste por instrucciones.** Dataset ES/EN pequeño y limpio; entrenamiento corto; evaluación con preguntas fijas antes/después.
4. **Cuantización y despliegue en Oracle.** Exportar a GGUF Q8 y Q4, servir con llama.cpp o equivalente ARM, API con límites y cola de 1, web pública ES/EN estilo GAMER, PWA y tarjeta social, biblioteca de respuestas si Jon quiere.
5. **Evaluación y cierre.** Batería fija de pruebas ES/EN, comparación honesta con el Toy Story, README con números reales y post si Jon quiere.

## Riesgos y límites honestos

- Kaggle puede cambiar cuota, hardware o cola; el plan sobrevive porque todo es reanudable y los datos/checkpoints también viven fuera (Oracle/workspace).
- 146 M no es un asistente fiable: escribirá párrafos coherentes y responderá cosas sencillas tras el ajuste, pero inventará hechos y fallará en razonamiento largo. Es un salto sensible desde cuentos, no un modelo frontera.
- La inferencia pública en Oracle compite con sus otros servicios: límites por visitante y cola obligatorios.
- Licencias de datos: se verifica cada fuente antes de usarla; nada de corpus dudoso.
- Coste previsto: 0 € si Kaggle da las horas; plan B, alquilar una 4090/A100 unas horas (decenas de dólares) solo con OK expreso de Jon y tope cerrado.

## Decisiones de Jon

1. ¿146 M bilingüe como objetivo, con bajada a 111 M si la medición de humo lo pide?
2. ~~¿Mezcla 55/35/10 EN/ES/mate-código?~~ Decidido 2026-12-27:
   55/35/10 EN/ES/matemáticas, cero código (Jon delegó).
3. ¿Nombre del proyecto/modelo?
4. ¿Cuenta de Kaggle: ya tienes una verificada o la creamos/verificamos en la fase 0?


## Estado real a 2026-12-27 (primera oleada construida)

- **Nombre exacto: «Modelo ROOT»** (corregido por Jon). Proyecto nuevo e
  independiente; requisito formativo expreso: interacción en el proceso de
  elaboración para entender al máximo cómo se elabora. La cabina es un
  aula interactiva (lecciones por fase en bloques grabables, «Predice
  antes de ver», probador BPE, explorador de arquitectura, curva anotada
  por checkpoint, laboratorio por checkpoint, simulaciones etiquetadas,
  diario y progreso local), no solo un panel de estado.
- **Arquitectura fijada compatible con Llama** (RMSNorm, RoPE, SwiGLU,
  GQA 14Q/7KV, MLP 2.688, embeddings atados, código propio con nombres
  HF) para conversión directa a GGUF/llama.cpp: **144.988.032 parámetros
  exactos** (no 145.905.536 del borrador con MLP clásico); alternativa
  110.119.680.
- **Construido y probado en local:** entrenamiento reanudable DDP/fp16,
  pipeline de datos por streaming HF dentro de Kaggle en sesión CPU,
  notebooks Kaggle (humo/datos/entrenamiento) con ruta API y código
  embebido en base64, aula ES/EN con servidor stdlib, deploy Oracle
  preparado sin ejecutar. Pruebas: núcleo 6/6, servidor 12/12, curl real
  con estado honesto y tokenizador disponible.
- **Tokenizador BPE real de 32.768** ya entrenado con muestra de 24 MB
  de las seis fuentes; el definitivo se reentrena en Kaggle con muestra
  mayor. Fuentes y licencias verificadas en `docs/fuentes-datos.md`;
  código sin fuente de licencia clara: decisión 2026-12-27, 10 %
  matemáticas y cero código.
- **Oracle leído (solo lectura):** ARM 4 CPU, 144 GB libres, 16 GiB RAM
  disponibles, puertos 3970 (aula) y 3971 (llama-server local) libres;
  ruta propuesta `/root/` con grep completo antes de tocar nginx
  (alternativa `/modelo-root/`).
- **Calendario:** 27 construido; 28 humo GPU + datos CPU + sesión larga 1
  y aula en Oracle; 29 sesión 2 + prueba GGUF con checkpoint intermedio;
  30 sesión 3 si hay cuota, ajuste solo si sobra, despliegue final y
  evaluación. Regla tras el humo: tokens = mínimo(3.000 M, ritmo × 26 h)
  reservando ~2 h; si ritmo <22 k tok/s, valorar 110 M. Cuota semanal
  ~30 h es el cuello de botella que manda.
- **OK de Jon (2026-12-27 15:50) ejecutados:** aula desplegada y viva en
  https://jpecina.duckdns.org/root/ (con chatbot de prueba: hoy 503
  honesto «ROOT aún no ha nacido», streaming y métricas al activarse);
  repo público https://github.com/jpecinagithub/modelo-root; mezcla
  delegada y decidida mate 10 % / cero código. **Humo en Kaggle NO
  lanzado**: una comprobación de seguridad exige confirmación expresa
  de Jon tras el aviso de que el notebook lleva el código embebido en
  base64 y se ejecuta en Kaggle; sin kernel creado ni cuota consumida.
  Con ese OK se lanza y se fija tamaño/tokens con la regla ya escrita.
- **Humo lanzado 2026-12-27 15:59 CET** con la confirmación expresa de
  Jon («Lanza el notebook con el código embebido en Kaggle»): push OK
  (jonpecia/modelo-root-humo v1, privado, T4×2, internet), pero a las
  18:00 CET seguía **queued** tras 2 h sin arrancar. Colas GPU de
  diciembre de 2026 disparadas (posiciones >2.000, esperas >40 h
  reportadas; demanda duplicada según Kaggle). Sin ritmo medido no se
  fija tamaño/tokens. Alternativas a decidir por Jon: esperar,
  interactiva vigilada, cancelar/relanzar, TPU v5e-8 (cuota separada
  ~20 h/semana, sesiones ≤9 h, requiere verificación de identidad y
  adaptar el código a PyTorch/XLA) o GPU alquilada unas horas solo con
  OK expreso y tope cerrado. No cancelar ni relanzar sin su elección.
