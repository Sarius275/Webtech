import os
from typing import Dict, Any

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

SESSION_KEYS = {
    "USER_TOKEN": "user_token",
    "SHOW_HOW_TO": "show_how_to",
    "SELECTED_GOD": "selected_god",
    "CREATION_MODE": "creation_mode",
    "CREATION_STEP": "creation_step",
    "CHAT_HISTORY": "chat_history"
}

CREATION_STEPS = {
    1: "Zuständigkeitsbereiche und grundlegende Eigenschaften",
    2: "Symbole und heilige Tiere",
    3: "Beziehungen zu anderen Göttern",
    4: "Abschluss der Erstellung"
}

MYTHOLOGIES = ["Griechisch", "Römisch", "Nordisch", "Ägyptisch", "Frei"]

LOGGING_CONFIG = {
    "theogony": {
        "log_file": "logs/theogony.log",
        "rotation": "10 MB",
        "level": "INFO"
    },
    "restapi": {
        "log_file": "logs/restapi.log",
        "rotation": "10 MB",
        "level": "INFO"
    }
}

db_host = os.getenv("DB_HOST", "localhost")
db_port = os.getenv("DB_PORT", "3306")
db_user = os.getenv("DB_USER", "theogony_user")
db_password = os.getenv("DB_PASSWORD", "password")
db_name = os.getenv("DB_NAME", "theogony_db")

DB_CONFIG = {
    "url": f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}",
    "pool_size": 5,
    "max_overflow": 10,
    "pool_timeout": 30,
    "pool_recycle": 3600
}

LLM_CONFIG = {
    "model": "chat-mts",
    "api_key": "Simsala",
    "base_url": os.getenv("LLM_URL", "https://models.mylab.th-luebeck.de/v1"),
    "temperature": 1.0,
}

def get_kubernetes_config() -> Dict[str, Any]:
    """
    Lädt Kubernetes-spezifische Konfigurationswerte aus Umgebungsvariablen.

    Diese Funktion ermöglicht es, in der Kubernetes-Umgebung bestimmte
    Konfigurationswerte zu überschreiben.

    Returns:
        Dict[str, Any]: Ein Dictionary mit Konfigurationswerten aus Kubernetes
    """
    config = {}

    namespace = os.getenv("KUBERNETES_NAMESPACE", "webtech-ss2025-simon-elstner")
    if namespace:
        config["namespace"] = namespace

    api_base_url = os.getenv("API_BASE_URL")
    if api_base_url:
        config["api_base_url"] = api_base_url

    llm_url = os.getenv("LLM_URL")
    if llm_url:
        config["llm_url"] = llm_url

    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT", "3306")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_name = os.getenv("DB_NAME")

    if db_host and db_user and db_password and db_name:
        db_url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        config["db_url"] = db_url

    return config
