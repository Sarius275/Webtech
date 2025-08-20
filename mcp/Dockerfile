FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /mcp

RUN apk add --no-cache gcc musl-dev pkgconfig curl

COPY pyproject.toml uv.lock ./

RUN uv venv /mcp/.venv

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY . /mcp

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM ghcr.io/astral-sh/uv:python3.13-alpine

WORKDIR /mcp

RUN apk add --no-cache curl

COPY --from=builder /mcp /mcp

RUN addgroup -S app && adduser -S app -G app \
 && mkdir -p /mcp/logs \
 && chown -R app:app /mcp

USER app

ENV PATH="/mcp/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

EXPOSE 4200

CMD ["/mcp/.venv/bin/python", "-m", "uvicorn", "main:app", "--host=0.0.0.0", "--port=4200"]
