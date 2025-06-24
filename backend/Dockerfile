FROM python:3.13-alpine

WORKDIR /backend

# Optimierung der Umgebungsvariablen
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

RUN apk update && \
    pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./

RUN uv pip install --no-cache-dir --system

COPY . .

# Erstellen eines nicht-root Benutzers
RUN adduser -D appuser && \
    mkdir -p logs && \
    chown -R appuser:appuser /backend

# Als nicht-root Benutzer ausführen
USER appuser

# Health Check definieren
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f "http://localhost:${PORT}/health" || exit 1

# Starte Uvicorn
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $PORT"]
