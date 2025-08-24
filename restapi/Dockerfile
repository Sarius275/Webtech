FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /app

RUN apk add --no-cache mariadb-connector-c-dev gcc musl-dev pkgconfig

COPY pyproject.toml uv.lock ./

RUN uv venv /app/.venv

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# Quellcode als Paket unter /app/restapi
COPY . /app/restapi

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM ghcr.io/astral-sh/uv:python3.13-alpine

WORKDIR /app

RUN apk add --no-cache mariadb-connector-c

COPY --from=builder /app /app

RUN addgroup -S app && adduser -S app -G app \
 && mkdir -p /app/logs \
 && chown -R app:app /app

USER app

ENV PATH="/app/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PYTHONPATH="/app:$PYTHONPATH"

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "restapi.main:app", "--host=0.0.0.0", "--port=8000", "--workers=4"]
