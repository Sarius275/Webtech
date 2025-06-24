FROM python:3.13-alpine

WORKDIR /frontend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_ENABLE_STATIC_SERVING=true \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    K8S_PROBE_TIMEOUT=2

RUN apk update && \
    apk add --no-cache wget && \
    pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./

RUN uv sync --no-cache-dir

COPY . .

# Non-root Benutzer für Kubernetes Security Context
RUN adduser -D appuser && \
    mkdir -p logs && \
    chown -R appuser:appuser /frontend

USER appuser

# Readiness und Liveness Probes angepasst an Streamlit
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
    CMD wget -q --spider --timeout=${K8S_PROBE_TIMEOUT} http://localhost:${STREAMLIT_SERVER_PORT}/_stcore/health || exit 1

# Expliziter Port-Expose für Kubernetes Service-Discovery
EXPOSE ${STREAMLIT_SERVER_PORT}

# Streamlit mit konfigurierbaren Optionen
CMD ["sh", "-c", "streamlit run app.py --server.port=${STREAMLIT_SERVER_PORT} --server.address=0.0.0.0 --server.headless=true"]
