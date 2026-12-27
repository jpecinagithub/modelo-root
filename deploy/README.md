# Modelo ROOT — despliegue del aula en el Oracle

**Estado: EJECUTADO el 2026-12-27** con OK expreso de Jon. Aula viva en
https://jpecina.duckdns.org/root/ verificada desde fuera (200, health,
status `training:"pending"` + `tokenizer_available:true`, tokenizador
200 de 2.336.601 bytes, chat 503 honesto). Lecciones del despliegue:
`/opt/modelo-root` necesita `sudo mkdir` + chown; los ficheros del
workspace llegan 600 y el contenedor (uid 10001) no los lee — el
Dockerfile hace `chmod -R a+rX /app` y `data/tokenizer.json` va 644;
una location regex no admite `proxy_pass` con URI (nginx -t lo cazó y
se revirtió sin recargar; ahora locations exactas para sw.js/index.html);
`proxy_buffering off` para el streaming SSE del chat. Backup nginx:
`mi-gps.bak-20261227-modelo-root`.

## Qué se despliega

- Contenedor `modelo-root-aula` (Python 3.12 slim, solo librería estándar),
  escuchando en `127.0.0.1:3970`, con `restart: unless-stopped`,
  límite de 256 MB RAM / 0,5 CPU y filesystem de solo lectura.
- Volumen de datos de solo lectura `/opt/modelo-root/data` → `/data`:
  ahí el proceso de entrenamiento dejará `status.json`, `metrics.jsonl`,
  `checkpoints.json` y `tokenizer.json`. Sin esos ficheros el aula muestra
  el estado honesto «entrenamiento pendiente» (así sale el primer día).
- Ruta pública `/root/` en el nginx existente (snippet
  `nginx-root.conf`), sin tocar GAMER, NEXUS ni ningún otro servicio.
- El modelo llama.cpp **no** forma parte de este despliegue: cuando exista
  checkpoint, se servirá como servicio aparte (presupuesto 2-3 GB RAM,
  cola de 1 ya en el aula) y se conectará con `ROOT_LLAMA_URL`.

## La única operación SSH (cuando Jon dé el OK)

Desde esta VM, un solo bloque: rsync del proyecto + compose up + nginx +
verificación. Avisar a Jon antes de lanzarlo (puede pedir autorización).

```bash
cd ~/workspace/modelo-root

# 1) Subir web/, server/ y deploy/ (nunca datos ni secretos)
rsync -az -e "ssh -F /home/hatch/.ssh/config" --delete \
  --exclude node_modules --exclude .git --exclude .env \
  --exclude 'data/' --exclude 'backups/' \
  ./web ./server ./deploy \
  appforge-oracle:/opt/modelo-root/
# 1b) Tokenizador real ya entrenado (activa el probador del aula)
scp -F /home/hatch/.ssh/config server/data/tokenizer.json \
  appforge-oracle:/opt/modelo-root/data/tokenizer.json

# 2) Construir y arrancar el aula + preparar el dir de datos
ssh -F /home/hatch/.ssh/config appforge-oracle '
  mkdir -p /opt/modelo-root/data &&
  cd /opt/modelo-root/deploy &&
  docker compose up -d --build &&
  docker compose ps'

# 3) Publicar /root/ en nginx (revisar antes dónde incluye el server
#    de jpecina.duckdns.org sus snippets; copiar el fichero y recargar)
ssh -F /home/hatch/.ssh/config appforge-oracle '
  sudo cp /opt/modelo-root/deploy/nginx-root.conf \
          /etc/nginx/snippets/modelo-root.conf &&
  sudo nginx -t && sudo systemctl reload nginx'
#    ⚠ Falta un paso manual único la primera vez: añadir
#    `include snippets/modelo-root.conf;` dentro del bloque server
#    de jpecina.duckdns.org. Hacerlo en la misma sesión SSH tras
#    localizar el fichero con: grep -rl duckdns /etc/nginx/sites-enabled/

# 4) Verificación desde el propio servidor y desde fuera
ssh -F /home/hatch/.ssh/config appforge-oracle '
  curl -s http://127.0.0.1:3970/api/health && echo &&
  curl -s http://127.0.0.1:3970/api/status | head -c 400 && echo'
curl -s https://jpecina.duckdns.org/root/api/health
curl -s -o /dev/null -w "%{http_code}\n" https://jpecina.duckdns.org/root/
```

## Cuando llegue el modelo (fase posterior, otro OK)

1. Exportar el checkpoint elegido a GGUF Q8 (y Q4 para comparar).
2. Servir con llama.cpp en el host, solo localhost:
   `llama-server -m root-q8.gguf --host 127.0.0.1 --port 3971 -c 1024 -t 2`
   con límite de RAM 2-3 GB (systemd `MemoryMax=` o contenedor aparte).
3. Descomentar `ROOT_LLAMA_URL` en `docker-compose.yml` y
   `docker compose up -d aula` (recrear, no `restart`: el entorno nuevo
   solo entra recreando el contenedor).
4. Medir tokens/s reales y anotarlos en el diario; decidir Q8 vs Q4
   con esos números.

## Datos que alimentan el aula (`/opt/modelo-root/data/`)

| Fichero | Formato | Quién lo escribe |
|---|---|---|
| `status.json` | `{phase, training, tokens_seen, message, diary, updated_at}` | entrenamiento/coordinador |
| `metrics.jsonl` | una línea JSON por punto: `{step, tokens_seen, loss_es, loss_en}` | entrenamiento |
| `checkpoints.json` | lista de `{id, step, tokens_seen, loss_es, loss_en, note, samples:[{prompt,text}]}` | entrenamiento |
| `tokenizer.json` | formato estándar HF `tokenizers` (BPE byte-level) | fase de datos |

Fases válidas en `status.json`: `preparation`, `smoke`, `data_tokenizer`,
`training`, `tuning`, `deployment`, `evaluation`.
`training`: `pending` | `running` | `finished`.

## Seguridad y convivencia

- El aula escucha solo en localhost; lo público es nginx → `/root/`.
- Generación: cola de 1 (429 si está ocupado), límites por IP
  (30/hora y 120/día por defecto, configurables), máx. 300 tokens.
- `ROOT_API_KEY` opcional por cabecera `X-API-Key`, solo desde el
  entorno del servidor; nunca en el repo ni en el chat.
- Contenedor sin privilegios, `read_only`, `no-new-privileges`.
