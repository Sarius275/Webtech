from pydantic_settings import BaseSettings, SettingsConfigDict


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

    LLM_URL: str = "https://models.mylab.th-luebeck.de/v1"
    LLM_MODEL: str = "llama-3.3-70b"
    LLM_API_KEY: str = ""

    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    WIKIPEDIA_LANGUAGE: str = "de"
    WIKIPEDIA_USER_AGENT: str = "Theogony/1.0"


    API_BASE_URL: str = "http://localhost:8000"

    KUBERNETES_NAMESPACE: str = ""
    HOST: str = ""

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        """Generiert die Datenbank-URI basierend auf dem Entwicklungsmodus"""
        if self.DEV_MODE:
            return "sqlite:///development.db"
        else:
            return (
                f"mariadb+mariadbconnector://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"
            )

    @property
    def LLM_HEADERS(self) -> dict:
        """Generiert die Headers für API-Anfragen an das LLM"""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.LLM_API_KEY}" if self.LLM_API_KEY else ""
        }


settings = Settings()
