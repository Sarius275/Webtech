"""
Konfiguration für die REST-API (Backend).

Wofür: Zentrale Stelle für Logging-, OpenAI- und MCP-Einstellungen.
"""
import os

# Logging-Konfiguration für das REST-Backend
LOGGING_CONFIG = {
    "restapi": {
        "log_file": os.getenv("RESTAPI_LOG_FILE", "logs/restapi.log"),  # Pfad zur Logdatei
        "rotation": os.getenv("RESTAPI_LOG_ROTATION", "10 MB"),         # Rotationsgröße
        "level": os.getenv("RESTAPI_LOG_LEVEL", "INFO"),                 # Log-Level
    }
}