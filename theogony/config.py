"""
Zentrale Konfigurationsmodule für das Theogony-Projekt.

Dieses Modul definiert projektweite Konfigurationswerte und Konstanten,
die im Frontend verwendet werden.
"""
import os
from typing import Dict

# API-Konfiguration (Frontend -> Backend)
API_BASE_URL = os.getenv("API_BASE_URL", "https://theogony.edu.k8s.th-luebeck.dev/restapi")

# Session-State-Schlüssel
SESSION_KEYS = {
    "USER_TOKEN": "user_token",
    "SELECTED_GOD": "selected_god",
    "CREATION_MODE": "creation_mode",
    "CREATION_STEP": "creation_step"
}

# Mythologien für das Frontend
MYTHOLOGIES: Dict[str, Dict[str, str]] = {
    "griechisch": {
        "flag": "🇬🇷",
        "name": "Griechisch",
        "description": "Olympische Götter, Epen und Heldensagen (Zeus, Athena, Apollo)."
    },
    "nordisch": {
        "flag": "🇳🇴",
        "name": "Nordisch",
        "description": "Asen und Wanen, Ragnarök (Odin, Thor, Freya)."
    },
    "aegyptisch": {
        "flag": "🇪🇬",
        "name": "Ägyptisch",
        "description": "Pharaonen-Götter, Afterlife-Konzepte (Ra, Isis, Anubis)."
    },
    "keltisch": {
        "flag": "🍀",
        "name": "Keltisch",
        "description": "Druiden-Traditionen, Naturgeister (Brigid, Cernunnos, Morrigan)."
    },
    "hindu": {
        "flag": "🇮🇳",
        "name": "Hindu",
        "description": "Brahma-Vishnu-Shiva-Trinität, Karma und Reinkarnation."
    },
    "aztekisch": {
        "flag": "🇲🇽",
        "name": "Aztekisch",
        "description": "Mesoamerikanische Sonnengötter, Opferrituale (Quetzalcoatl, Tlaloc)."
    }
}

LOGGING_CONFIG = {
    "theogony": {
        "log_file": "logs/theogony.log",
        "rotation": "10 MB",
        "level": "INFO"
    }
}
