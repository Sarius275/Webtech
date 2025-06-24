# Build-Stage für Dependencies
FROM python:3.13-alpine AS builder

WORKDIR /build

# Benötigte Build-Dependencies nur in der Builder-Stage installieren
RUN apk add --no-cache gcc musl-dev python3-dev libffi-dev

# Nur Dependency-Dateien kopieren für besseres Caching
COPY pyproject.toml uv.lock ./

# Dependencies installieren
RUN pip install --no-cache-dir uv && \
    uv sync --no-cache

# Zweite Stage für die eigentliche Anwendung
FROM python:3.13-alpine

WORKDIR /frontend

# Umgebungsvariablen
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ENABLE_STATIC_SERVING=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Nur minimale Runtime-Dependencies installieren
RUN apk add --no-cache libffi wget

# Kopieren der installierten Python-Pakete vom Builder
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Nur die notwendigen Anwendungsdateien kopieren
COPY ./app.py ./config.py* ./

# Benutzer erstellen und Berechtigungen setzen
RUN adduser -D appuser && \
    mkdir -p logs && \
    chown -R appuser:appuser /frontend

USER appuser

# Port freigeben und Health Check definieren
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q --spider http://localhost:8501/_stcore/health || exit 1

# Anwendung starten
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
