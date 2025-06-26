from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Anwendungseinstellungen für Theogony, geladen aus Umgebungsvariablen"""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DEV_MODE: bool = False

    # Datenbank-Konfiguration
    DB_DATABASE: str = "theogony_db"
    DB_USER: str = "theogony_user"
    DB_PASSWORD: str = "password"  # In Produktion über Umgebungsvariable setzen
    DB_HOST: str = "localhost"
    DB_PORT: str = "3306"

    # LLM-Konfiguration
    LLM_URL: str = "https://models.mylab.th-luebeck.de/v1"
    LLM_MODEL: str = "llama-3.3-70b"
    LLM_API_KEY: str = ""

    # Wikipedia-API-Konfiguration
    WIKIPEDIA_LANGUAGE: str = "de"
    WIKIPEDIA_USER_AGENT: str = "Theogony/1.0"

    # Authentifizierungs-Konfiguration
    SECRET_KEY: str = ""  # In Produktion über Umgebungsvariable setzen
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 Tage

    # API-Basis-URL für Frontend-Aufrufe
    API_BASE_URL: str = "http://localhost:8000"

    # Kubernetes-Konfiguration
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
