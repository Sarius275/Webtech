FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /restapi

RUN apk add --no-cache \
    mariadb-connector-c-dev \
    gcc \
    musl-dev \
    pkgconfig

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY . /restapi

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM ghcr.io/astral-sh/uv:python3.13-alpine

WORKDIR /restapi

RUN apk add --no-cache mariadb-connector-c

COPY --from=builder /restapi/.venv /restapi/.venv
COPY --from=builder /restapi /restapi

RUN addgroup -S app && adduser -S app -G app \
    && chown -R app:app /restapi

USER app

ENV PATH="/restapi/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host=0.0.0.0", "--port=8000"]