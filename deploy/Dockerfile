# Modelo ROOT — aula web. Solo librería estándar de Python: imagen mínima,
# compatible con ARM64 (Oracle) y x86_64.
FROM python:3.12-slim

# Usuario sin privilegios
RUN useradd --system --no-create-home --uid 10001 root-aula

WORKDIR /app
COPY server/server.py /app/server/server.py
COPY web/ /app/web/
# Los ficheros llegan con permisos restrictivos del workspace (600):
# sin esto el usuario sin privilegios no puede leerlos (verificado en Oracle).
RUN chmod -R a+rX /app

ENV ROOT_HOST=0.0.0.0 \
    ROOT_PORT=3970 \
    ROOT_WEB_DIR=/app/web \
    ROOT_DATA_DIR=/data \
    PYTHONUNBUFFERED=1

VOLUME ["/data"]
EXPOSE 3970
USER root-aula

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:3970/api/health', timeout=4)" || exit 1

CMD ["python3", "/app/server/server.py"]
