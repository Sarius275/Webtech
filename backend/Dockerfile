FROM python:3.13-alpine

WORKDIR /backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    HEALTH_PATH="/health" \
    K8S_PROBE_TIMEOUT=2

RUN apk update && \
    apk add --no-cache curl && \
    pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./

RUN uv sync --no-cache-dir

COPY . .

# Non-root Benutzer für Kubernetes Security Context
RUN adduser -D appuser && \
    mkdir -p logs && \
    chown -R appuser:appuser /backend

USER appuser

# Readiness und Liveness Probes mit konfigurierbarem Pfad
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
    CMD curl -f "http://localhost:${PORT}${HEALTH_PATH}" -m ${K8S_PROBE_TIMEOUT} || exit 1

# Expliziter Port-Expose für Kubernetes Service-Discovery
EXPOSE ${PORT}

# Graceful Shutdown durch Signal-Handling in sh
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
