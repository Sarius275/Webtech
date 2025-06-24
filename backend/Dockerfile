FROM python:3.13-alpine

WORKDIR /backend

RUN apk update && \
    apk add --no-cache build-base gcc musl-dev bash git openssh && \
    rm -rf /var/cache/apk/*

COPY pyproject.toml uv.lock ./

RUN pip3 install --no-cache-dir --upgrade pip && \
    pip3 install --no-cache-dir uv && \
    uv venv .venv && \
    uv pip install --no-cache-dir -e . && \
    rm -rf /root/.cache && \
    rm -rf /tmp/*

COPY main.py database.py ./
COPY models/ ./models/

# Port freigeben
EXPOSE 8000

# Anwendung starten
ENTRYPOINT [".venv/bin/uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
