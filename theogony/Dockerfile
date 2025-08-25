FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv venv /app/.venv

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY . /app/theogony

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM ghcr.io/astral-sh/uv:python3.13-alpine

WORKDIR /app

COPY --from=builder /app /app

RUN addgroup -S app && adduser -S app -G app \
    && mkdir -p /app/theogony/logs \
    && chown -R app:app /app

USER app

ENV PATH="/app/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PYTHONPATH="/app:$PYTHONPATH"

EXPOSE 8501

CMD ["uv", "run", "streamlit", "run", "theogony/home.py", "--server.address=0.0.0.0", "--server.port=8501"]
