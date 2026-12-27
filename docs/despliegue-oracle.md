# Modelo ROOT — Despliegue en Oracle (inferencia CPU ARM)

Fecha: 2026-12-27. Estado: propuesta verificada en lo posible sin desplegar
nada. La lectura de Oracle de §5 es real (una única sesión SSH de solo
lectura, hoy). Los tamaños GGUF son cálculo; la velocidad es estimación
razonada hasta medir con `llama-bench` en la propia máquina.

Modelo: 144.988.032 parámetros (vocab 32.768, dim 896, 12 capas, 14Q/7KV
GQA con cabeza de 64, contexto 1.024, MLP SwiGLU 2.688, embeddings atados).
El embedding atado es el 20,3 % de los parámetros: pesa mucho en la
cuantización de un modelo tan pequeño.

## 1. Conversión checkpoint → GGUF

Ruta estándar con llama.cpp (documentada en el repo `ggml-org/llama.cpp`):

1. Exportar el checkpoint final a formato Hugging Face Llama:
   `config.json` (hidden 896, 12 capas, 14 cabezas, 7 KV, intermediate 2.688,
   vocab 32.768, `tie_word_embeddings: true`, RoPE y RMSNorm con los valores
   usados al entrenar), pesos `model.safetensors` y el tokenizador
   (`tokenizer.json`/`tokenizer_config.json` con tokens especiales y, si se
   usa, plantilla de chat).
2. Convertir a GGUF F16 con el script del repo (solo está en el código
   fuente y en la imagen Docker `full`; necesita Python con torch,
   transformers, gguf, safetensors):

   ```bash
   python3 convert_hf_to_gguf.py ./modelo-root-hf --outtype f16 \
       --outfile modelo-root-f16.gguf
   ```

3. Cuantizar con `llama-quantize` (binario de llama.cpp):

   ```bash
   llama-quantize modelo-root-f16.gguf modelo-root-Q8_0.gguf Q8_0
   llama-quantize modelo-root-f16.gguf modelo-root-Q4_K_M.gguf Q4_K_M
   ```

4. Validar antes de publicar: misma muestra con semilla fija en PyTorch vs
   GGUF F16 vs Q8_0 vs Q4_K_M, y perplejidad sobre la validación ES/EN
   apartada. Si Q4_K_M degrada demasiado en un modelo de 145 M (plausible),
   se sirve Q8_0: la diferencia de tamaño es irrelevante en Oracle.

Tamaños estimados (cálculo: bits/peso × 145 M; Q8_0 = 8,5 bpw con escalas;
Q4_K_M ≈4,9 bpw de media en modelos grandes, pero en este modelo el
embedding atado suele cuantizarse a mayor precisión, p. ej. Q6_K):

| Fichero | Tamaño estimado |
|---|---:|
| GGUF F16 | ≈290 MB |
| GGUF Q8_0 | ≈154 MB |
| GGUF Q4_K_M | ≈89–102 MB (según precisión del embedding; planificar ~95 MB) |
| Checkpoint HF fp16 | ≈290 MB |
| Checkpoint completo de entrenamiento (respaldo) | 1,74 GB |

Todo el despliegue (GGUFs + F16 + respaldo de checkpoint + imagen Docker
~1,2 GB en disco según mediciones publicadas de la imagen `server`) suma
<5 GB.

## 2. Servir con llama-server en ARM

Opción recomendada: imagen Docker oficial `ghcr.io/ggml-org/llama.cpp:server`.
Su documentación (`docs/docker.md`) declara plataformas `linux/amd64`,
`linux/arm64` y `linux/s390x` para `server` (y también para `full` y
`light`); la imagen `server` contiene solo `llama-server`, escucha en
0.0.0.0:8080 dentro del contenedor y trae healthcheck en `/health`.
Fijar una etiqueta de versión concreta (`server-vX.Y.Z` o `server-bNNNN`),
no `:server` a secas, para que un `pull` futuro no cambie el motor sin
querer.

Alternativa: compilar en Oracle desde el código fuente
(`cmake -B build -DGGML_NATIVE=ON && cmake --build build -j4`), unos minutos
en 4 núcleos. Ventaja: binario ajustado a la CPU concreta (la imagen genérica
arm64 puede no aprovechar instrucciones como dotprod/i8mm si la CPU las
tiene). Plan: empezar con la imagen oficial; si la velocidad medida decepciona,
compilar nativo y comparar con `llama-bench`. No compilar nada hasta el
despliegue real.

Esquema de servicio propuesto (a crear en la fase de despliegue, no ahora):

```yaml
services:
  root-llm:
    image: ghcr.io/ggml-org/llama.cpp:server-<versión-fijada>
    container_name: modelo-root-llm
    restart: unless-stopped
    ports:
      - "127.0.0.1:3971:8080"        # solo local; nunca expuesto directo
    volumes:
      - /opt/modelo-root/models:/models:ro
    cpus: 2.0
    mem_limit: 1g
    command: >
      -m /models/modelo-root-Q8_0.gguf
      -c 1024 --parallel 1
      --threads 2 --threads-batch 2
      --host 0.0.0.0 --port 8080
```

Y la web/API pública en otro contenedor en `127.0.0.1:3970`, que es quien
habla con `root-llm` (cola de 1 usuario, límites por visitante, streaming).
llama-server no se expone a internet: sin clave que gestionar y sin superficie
extra. Si algún día se expusiera, `--api-key` con el valor solo en un fichero
de entorno del servidor, nunca en el repo.

## 3. Velocidad esperada (estimación, no promesa)

La generación en CPU está limitada por ancho de banda de memoria: cada token
lee aproximadamente todos los pesos. Referencias publicadas:

- Raspberry Pi 5 (4× Cortex-A76): modelo 0,5 B en Q8_0 leyendo 525 MB/token
  → 22,6 tokens/s; en Q4_0 leyendo 346 MB → 34,2 tokens/s (mediciones de Arm
  citadas en guías de diciembre de 2026). Escalado a nuestros 154 MB (Q8_0)
  daría ~75 tokens/s en una Pi 5 dedicada.
- Teléfono Snapdragon 870, 4 hilos: SmolLM2-135M Q8_0 con llama.cpp →
  94 tokens/s de generación (medido 23–25 dic 2026).
- Oracle es una VM ARM de 4 vCPU compartida con otros servicios: núcleos más
  lentos que los de arriba y ancho de banda compartido. Estimación prudente
  con 2 hilos y la máquina con su carga habitual:
  **Q8_0 ≈25–60 tokens/s, Q4_K_M ≈35–80 tokens/s** en generación;
  el procesado del prompt (prefill) será más rápido por token.
  Incluso el extremo bajo es >10 tokens/s, ritmo de lectura cómodo.
- A medir al desplegar con `llama-bench` y con una petición real a través de
  nginx antes de anunciar ninguna cifra. Si 2 hilos rinden casi como 4
  (frecuente en modelos pequeños limitados por memoria), quedarse en 2 para
  convivir mejor.

## 4. RAM e hilos conviviendo con el resto

- Pesos Q8_0 mapeados: ~154 MB. KV cache contexto 1.024, 12 capas, 7 KV,
  cabeza 64, f16: 2×12×7×64×2 B = 21.504 B/token → **22 MB** a contexto
  lleno (11 MB si se cuantiza la KV a q8). Buffers de cómputo y overhead del
  servidor: decenas de MB.
- **RSS esperado: ~300–500 MB con Q8_0** (menos con Q4_K_M). Límite de
  contenedor propuesto: 1 GB, muy por debajo del presupuesto de 2–3 GB y de
  los 16 GB de diseño.
- Hilos: `--threads 2 --threads-batch 2` y `cpus: 2.0`; `--parallel 1`
  (un usuario cada vez, cola en la web). Deja 2 vCPU para GAMER/NEXUS y
  demás servicios durante una generación.

## 5. Estado real de Oracle (lectura única, 2026-12-27)

Una sola sesión SSH de solo lectura (`appforge-oracle`), sin modificar nada:

- Máquina: Linux aarch64 (Ubuntu 24.04, kernel Oracle), **4 CPU**.
- Disco `/`: 193 GB totales, 50 GB usados, **144 GB libres** (26 %).
- RAM: 23 GiB totales, 7,2 GiB usados, **16 GiB disponibles**; sin swap.
  Coherente con diseñar con 16 GB.
- Contenedores en marcha (29): entre ellos GAMER (web en 127.0.0.1:8095),
  NEXUS (api en 4000), plataforma-agentes (3940), procurapulse (3930),
  cumbre-clara (3920), amatron (3942), tenderradar-db (3945), nanogpt (3950),
  cuento-ilustrado (3960), voice (3900/3901), portainer (9000/9443) y un
  `gemma-llm` en 127.0.0.1:8082.
- Puertos 39xx en escucha: 3900, 3901, 3910, 3920, 3930, 3940, 3942, 3944,
  3945, 3950, 3960. **Libres, entre otros: 3970 y 3971** (propuestos arriba
  para web y llama-server), también 3980/3990.
- nginx del host: sitios en `/etc/nginx/sites-enabled/` (`gamer`, `mi-gps`,
  `portainer`, `proyectos`, más copias `.bak-*`) y `conf.d/` con límites de
  procurapulse/tenderradar. `server_name jpecina.duckdns.org` con
  `location /<proyecto>/` → `proxy_pass http://127.0.0.1:<puerto>/` como
  patrón establecido (p. ej. `/agentes/` → 3940, `/procurapulse/` → 3930,
  `/cumbre-clara/` → 3920, `/gemma/` → 3910).
- Ruta pública: en el extracto de locations leído **no aparece `/root/`**,
  pero la lectura fue parcial (primeras 120 líneas de coincidencias), así que
  no queda verificado al 100 %. Recomendación: usar **`/modelo-root/`**
  (inequívoco, sigue el patrón de los demás proyectos y evita cualquier
  colisión o confusión con rutas de sistema). Si Jon prefiere `/root/`,
  verificar con un grep completo justo antes de tocar nginx.
- `/opt/modelo-root` no existe todavía (esperado: no se ha desplegado nada).
  `/root` es del usuario root con permisos 700; no se usará para el proyecto.

Propuesta de ruta pública completa:
`https://jpecina.duckdns.org/modelo-root/` → nginx → `127.0.0.1:3970` (web/API)
→ `127.0.0.1:3971` (llama-server, solo local). En nginx, para streaming:
`proxy_buffering off;` y timeouts de lectura generosos en la location de la
API de generación, siguiendo el patrón de límites ya usado en otros proyectos.

## 6. Riesgos de despliegue para el plazo (2026-12-30)

- La conversión a GGUF depende de que el checkpoint se exporte bien a formato
  Llama HF (nombres de tensores, RoPE, tokenizador): probar la conversión con
  un checkpoint temprano/intermedio, no esperar al final del entrenamiento.
- La imagen Docker oficial arm64 está documentada, pero no probada en esta
  máquina concreta: primer `pull` y arranque con un GGUF pequeño de prueba
  antes del día del lanzamiento; plan B, compilar nativo.
- Velocidad real desconocida hasta medir; la estimación da margen amplio
  para una experiencia usable, pero no anunciar cifras antes de medir.
- Convivencia: con límites de 2 CPU/1 GB y cola de 1, el impacto sobre
  GAMER/NEXUS debería ser pequeño; vigilar RAM disponible (16 GiB hoy) tras
  el lanzamiento.
