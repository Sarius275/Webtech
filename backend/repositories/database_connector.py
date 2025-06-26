from backend.repositories.base import Base
from backend.settings import settings
import sqlalchemy as alc
from loguru import logger


class DatabaseConnector:
    """
    Singleton-Klasse für die Verwaltung der Datenbankverbindung.
    """
    _instance = None
    _engine = None

    def __new__(cls):
        """Stellt sicher, dass nur eine Instanz des DatabaseConnector existiert."""
        if cls._instance is None:
            cls._instance = super(DatabaseConnector, cls).__new__(cls)
            cls._instance.__init__()
        return cls._instance

    def __init__(self):
        """Leere Initialisierung, da die echte Initialisierung in connect() erfolgt."""
        pass

    @property
    def engine(self):
        """
        Getter für die SQLAlchemy-Engine, initiiert die Verbindung falls nötig.

        Returns:
            Engine: Die SQLAlchemy-Engine
        """
        if self._engine is None:
            self.connect()
        return self._engine

    def connect(self):
        """
        Stellt eine Verbindung zur Datenbank her, basierend auf den Einstellungen.
        """
        try:
            engine_url = settings.SQLALCHEMY_DATABASE_URI
            self._engine = alc.create_engine(engine_url)
            with self._engine.connect():
                logger.info(
                    f"Verbindung zur Datenbank hergestellt: {self._engine.url.drivername}"
                )
                if settings.DEV_MODE:
                    logger.info(
                        f"Läuft im Entwicklungsmodus mit SQLite: {engine_url}"
                    )
                    Base.metadata.create_all(self._engine)
                    logger.info("Tabellen für SQLite erstellt.")
                else:
                    logger.info("Läuft im Produktionsmodus mit MariaDB.")

        except Exception as exception:
            logger.error(
                "Verbindung zur Datenbank fehlgeschlagen. Bitte überprüfe deine .env-Konfiguration und stelle sicher, dass die Datenbank läuft."
                f"\n\n{exception}"
            )
            self._engine = None

    def create_tables(self):
        """
        Erstellt alle Tabellen in der Datenbank, falls sie noch nicht existieren.
        """
        try:
            if self._engine is None:
                logger.info("Stelle Verbindung zur Datenbank her...")
                Base.metadata.create_all(self._engine)
                logger.info("Tabellen erfolgreich erstellt.")
        except Exception as exception:
            logger.error(
                f"Fehler beim Erstellen der Tabellen! {exception} "
            )
