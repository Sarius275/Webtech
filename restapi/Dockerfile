FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /app

RUN apk add --no-cache \
    mariadb-connector-c-dev \
    gcc \
    musl-dev \
    pkgconfig

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY . /app

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM python:3.13-alpine

WORKDIR /app

RUN apk add --no-cache mariadb-connector-c

COPY --from=builder /app /app

RUN addgroup -S app && adduser -S app -G app
USER app

ENV PATH="/app/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host=0.0.0.0", "--port=8000"]
