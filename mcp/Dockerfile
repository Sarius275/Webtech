# Multi-stage build für optimale Image-Größe
FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /app

# System-Dependencies für MariaDB und andere Pakete installieren
RUN apk add --no-cache \
    gcc \
    musl-dev \
    libffi-dev \
    openssl-dev \
    curl

# Python-Dependencies mit uv installieren
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# Production Stage
FROM python:3.13-alpine

WORKDIR /app

# Runtime-Dependencies installieren
RUN apk add --no-cache \
    curl \
    ca-certificates

# Virtual Environment und Dependencies kopieren
COPY --from=builder /app/.venv /app/.venv

# Application Code kopieren
COPY . .

# Log-Verzeichnis erstellen
RUN mkdir -p logs

# Virtual Environment aktivieren
ENV PATH="/app/.venv/bin:$PATH"

# Health-Check endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:4200/health || exit 1

# Port für MCP Server
EXPOSE 4200

# MCP Server starten
CMD ["python", "main.py"]
