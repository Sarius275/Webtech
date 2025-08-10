FROM ghcr.io/astral-sh/uv:python3.12-alpine AS base

FROM base AS builder

WORKDIR /theogony

COPY simon-elstner/theogony/pyproject.toml simon-elstner/theogony/uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv /theogony/.venv \
 && uv sync --frozen --no-install-project --no-dev

COPY simon-elstner/theogony/ ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM base

WORKDIR /theogony

COPY --from=builder --chown=app:app /theogony /theogony

ENV PATH="/theogony/.venv/bin:$PATH"

RUN addgroup -S app && adduser -S app -G app \
    && mkdir -p /theogony/logs \
    && chown -R app:app /theogony

USER app

EXPOSE 8501

CMD ["/theogony/.venv/bin/python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0"]