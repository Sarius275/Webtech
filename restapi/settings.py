from pydantic_settings import BaseSettings, SettingsConfigDict
import os


class Settings(BaseSettings):
    """Anwendungseinstellungen für Theogony, geladen aus Umgebungsvariablen"""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DEV_MODE: bool = True

    DB_DATABASE: str = "theogony_db"
    DB_USER: str = "theogony_user"
    DB_PASSWORD: str = "password"
    DB_HOST: str = "localhost"
    DB_PORT: str = "3306"

    JWT_SECRET_KEY: str = "your-secret-key-here-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    LLM_URL: str = "https://models.mylab.th-luebeck.dev/v1"
    LLM_MODEL: str = "phi-4-multimodal"
    LLM_API_KEY: str = ""

    MCP_BASE_URL: str = "https://theogony.edu.k8s.th-luebeck.dev/mcp"

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        """Generiert die Datenbank-URI basierend auf dem Entwicklungsmodus"""
        return (
            f"mariadb+mariadbconnector://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"
        )


# Logging-Konfiguration für das REST-Backend
LOGGING_CONFIG = {
    "restapi": {
        "log_file": os.getenv("RESTAPI_LOG_FILE", "logs/restapi.log"),
        "rotation": os.getenv("RESTAPI_LOG_ROTATION", "10 MB"),
        "level": os.getenv("RESTAPI_LOG_LEVEL", "INFO"),
    }
}

settings = Settings()
