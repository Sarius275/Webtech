# Build-Stage für Dependencies
FROM python:3.13-alpine AS builder

WORKDIR /build

# Benötigte Build-Dependencies nur in der Builder-Stage installieren
RUN apk add --no-cache gcc musl-dev python3-dev libffi-dev

COPY pyproject.toml uv.lock ./

# Dependencies installieren
RUN pip install --no-cache-dir uv && \
    uv sync --no-cache

# Zweite Stage für die eigentliche Anwendung
FROM python:3.13-alpine

WORKDIR /backend

# Umgebungsvariablen
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    HEALTH_PATH="/health"

# Nur minimale Runtime-Dependencies installieren
RUN apk add --no-cache libffi curl

# Kopieren der installierten Python-Pakete vom Builder
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Nur die notwendigen Anwendungsdateien kopieren
COPY ./main.py ./database.py ./
COPY ./models/ ./models/

# Benutzer erstellen und Berechtigungen setzen
RUN adduser -D appuser && \
    mkdir -p logs && \
    chown -R appuser:appuser /backend

USER appuser

# Port freigeben und Health Check definieren
EXPOSE ${PORT}
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f "http://localhost:${PORT}${HEALTH_PATH}" || exit 1

# Anwendung starten
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
