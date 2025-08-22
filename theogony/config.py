"""
Zentrale Konfigurationsmodule für das Theogony-Projekt.

Dieses Modul definiert projektweite Konfigurationswerte und Konstanten,
die im Frontend und Backend verwendet werden. Es ermöglicht eine konsistente
Verwendung von Schlüsseln, URLs und anderen Konfigurationswerten im gesamten Projekt.
"""
import os
from typing import Dict, Any

# API-Konfiguration (Frontend -> Backend)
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

# Mythologien für das Frontend (wie in app.py erwartet: Dict mit Flag/Name/Beschreibung)
MYTHOLOGIES: Dict[str, Dict[str, str]] = {
    "griechisch": {
        "flag": "🇬🇷",
        "name": "Griechisch",
        "description": "Olympische Götter, Epen und Heldensagen (Zeus, Athena, Apollo)."
    },
    "nordisch": {
        "flag": "🇳🇴",
        "name": "Nordisch",
        "description": "Asen und Wanen, Weltenbaum Yggdrasil (Odin, Thor, Freya)."
    },
    "aegyptisch": {
        "flag": "🇪🇬",
        "name": "Ägyptisch",
        "description": "Sonnengott Ra, Götter mit Tierköpfen (Isis, Anubis, Thoth)."
    },
    "keltisch": {
        "flag": "🏴",
        "name": "Keltisch",
        "description": "Naturverbundene Gottheiten und Sagen (Brigid, Cernunnos, Morrígan)."
    },
    "hindu": {
        "flag": "🇮🇳",
        "name": "Hinduistisch",
        "description": "Trimurti und vielfältige Aspekte (Brahma, Vishnu, Shiva, Ganesha)."
    },
    "aztekisch": {
        "flag": "🇲🇽",
        "name": "Aztekisch",
        "description": "Kosmologie Mesoamerikas (Quetzalcoatl, Tlaloc, Tezcatlipoca)."
    }
}

# Logging-Konfiguration
LOGGING_CONFIG = {
    "theogony": {
        "log_file": "logs/theogony.log",
        "rotation": "10 MB",
        "level": "INFO"
    }
}

def get_kubernetes_config() -> Dict[str, Any]:
    """
    Lädt Kubernetes-spezifische Konfigurationswerte aus Umgebungsvariablen.

    Diese Funktion ermöglicht es, in der Kubernetes-Umgebung bestimmte
    Konfigurationswerte zu überschreiben.

    Returns:
        Dict[str, Any]: Ein Dictionary mit Konfigurationswerten aus Kubernetes
    """
    config: Dict[str, Any] = {}

    # Namespace aus Kubernetes-Umgebung
    namespace = os.getenv("KUBERNETES_NAMESPACE", "webtech-ss2025-simon-elstner")
    if namespace:
        config["namespace"] = namespace

    # API-URL direkt aus der Umgebungsvariable, falls vorhanden
    api_base_url = os.getenv("API_BASE_URL")
    if api_base_url:
        config["api_base_url"] = api_base_url

    return config
