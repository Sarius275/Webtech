"""
Zentrale Konfigurationsmodule für das Theogony-Projekt.

Dieses Modul definiert projektweite Konfigurationswerte und Konstanten,
die im Frontend und Backend verwendet werden. Es ermöglicht eine konsistente
Verwendung von Schlüsseln, URLs und anderen Konfigurationswerten im gesamten Projekt.
"""
import os
from typing import Dict, Any

# API-Konfiguration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Session-State-Schlüssel
SESSION_KEYS = {
    "USER_TOKEN": "user_token",
    "SHOW_HOW_TO": "show_how_to",
    "SELECTED_GOD": "selected_god",
    "CREATION_MODE": "creation_mode",
    "CREATION_STEP": "creation_step",
    "CHAT_HISTORY": "chat_history"
}

# Erstellungsschritte für Götter
CREATION_STEPS = {
    1: "Zuständigkeitsbereiche und grundlegende Eigenschaften",
    2: "Symbole und heilige Tiere",
    3: "Beziehungen zu anderen Göttern",
    4: "Abschluss der Erstellung"
}

# Mythologien
MYTHOLOGIES = ["Griechisch", "Römisch", "Nordisch", "Ägyptisch", "Frei"]

# Logging-Konfiguration
LOGGING_CONFIG = {
    "frontend": {
        "log_file": "logs/frontend.log",
        "rotation": "10 MB",
        "level": "INFO"
    },
    "backend": {
        "log_file": "logs/backend.log",
        "rotation": "10 MB",
        "level": "INFO"
    }
}

# Datenbank-Konfiguration
DB_CONFIG = {
    "url": os.getenv("DATABASE_URL", "mysql+pymysql://user:password@localhost:3306/theogony"),
    "pool_size": 5,
    "max_overflow": 10,
    "pool_timeout": 30,
    "pool_recycle": 3600
}

# LLM-Konfiguration
LLM_CONFIG = {
    "model": "llama-3.3-70b",
    "max_tokens": 128000,
    "api_url": os.getenv("LLM_API_URL", "http://llm-service:8080"),
    "temperature": 0.7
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

    # Namespace aus Kubernetes-Umgebung
    namespace = os.getenv("KUBERNETES_NAMESPACE")
    if namespace:
        config["namespace"] = namespace

    # Service-Namen aus Kubernetes-Umgebung
    backend_service = os.getenv("BACKEND_SERVICE_NAME")
    if backend_service:
        config["backend_service"] = backend_service
        # Dynamische API-URL basierend auf K8s-Service
        config["api_base_url"] = f"http://{backend_service}.{namespace}.svc.cluster.local:8000"

    # LLM-Service aus Kubernetes-Umgebung
    llm_service = os.getenv("LLM_SERVICE_NAME")
    if llm_service:
        config["llm_service"] = llm_service
        # Dynamische LLM-URL basierend auf K8s-Service
        config["llm_api_url"] = f"http://{llm_service}.{namespace}.svc.cluster.local:8080"

    # Datenbank-Service aus Kubernetes-Umgebung
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT", "3306")
    db_user = os.getenv("DB_USER")
    db_pass = os.getenv("DB_PASSWORD")
    db_name = os.getenv("DB_NAME", "theogony")

    if db_host and db_user and db_pass:
        config["db_url"] = f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"

    return config
