FROM python:3.13-alpine

WORKDIR /frontend


RUN apk update && \
    apk add --no-cache build-base gcc musl-dev bash git openssh && \
    rm -rf /var/cache/apk/*

# Nur Abhängigkeitsdateien kopieren
COPY pyproject.toml uv.lock ./

RUN pip3 install --no-cache-dir --upgrade pip && \
    pip3 install --no-cache-dir uv && \
    uv venv .venv && \
    uv pip install --no-cache-dir -e . && \
    rm -rf /root/.cache && \
    rm -rf /tmp/*

# Nur die notwendigen Anwendungsdateien kopieren
COPY app.py ./
COPY *.py ./

# Erstelle logs-Verzeichnis, falls nicht vorhanden
RUN mkdir -p /frontend/logs

EXPOSE 8501

ENTRYPOINT [".venv/bin/streamlit", "run", "app.py", "--server.address=0.0.0.0"]
