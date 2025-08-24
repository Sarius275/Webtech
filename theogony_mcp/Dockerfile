FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /app

RUN apk add --no-cache gcc musl-dev pkgconfig curl

COPY pyproject.toml uv.lock ./

RUN uv venv /app/.venv

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY . /app/theogony_mcp

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM ghcr.io/astral-sh/uv:python3.13-alpine

WORKDIR /app

COPY --from=builder /app /app

RUN addgroup -S app && adduser -S app -G app \
 && mkdir -p /app/logs \
 && chown -R app:app /app

USER app

ENV PATH="/app/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PYTHONPATH="/app:$PYTHONPATH"

EXPOSE 4200

CMD ["uv", "run", "uvicorn", "theogony_mcp.main:app", "--host=0.0.0.0", "--port=4200"]
