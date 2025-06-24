FROM python:3.13-alpine

WORKDIR /frontend

# Optimierung der Umgebungsvariablen
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_ENABLE_STATIC_SERVING=true

RUN apk update && \
    pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./

RUN uv pip install --no-cache-dir --system

COPY . .

# Erstellen eines nicht-root Benutzers
RUN adduser -D appuser && \
    mkdir -p logs && \
    chown -R appuser:appuser /frontend

USER appuser

# Health Check definieren
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q --spider http://localhost:8501/_stcore/health || exit 1

# Starte Streamlit
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
