FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

WORKDIR /theogony

COPY pyproject.toml uv.lock ./

RUN uv venv /theogony/.venv

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY . /theogony

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM ghcr.io/astral-sh/uv:python3.13-alpine

WORKDIR /theogony

COPY --from=builder /theogony /theogony

RUN addgroup -S app && adduser -S app -G app \
    && mkdir -p /theogony/logs \
    && chown -R app:app /theogony

USER app

ENV PATH="/theogony/.venv/bin:$PATH"
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

EXPOSE 8501

CMD ["/theogony/.venv/bin/python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]