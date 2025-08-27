from restapi.repositories.base import Base
from restapi.settings import settings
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
            tmp_engine_url = settings.SQLALCHEMY_DATABASE_URI
            tmp_engine = alc.create_engine(tmp_engine_url)
            db_name = settings.DB_DATABASE
            user_name = settings.DB_USER
            user_password = settings.DB_PASSWORD

            with tmp_engine.connect() as connection:
                connection.execute(alc.text(f"CREATE DATABASE IF NOT EXISTS {db_name}"))
                logger.info(f"Datenbank '{db_name}' existiert oder wurde erstellt.")

                connection.execute(
                    alc.text(
                        f"CREATE USER IF NOT EXISTS '{user_name}'@'%' IDENTIFIED BY '{user_password}'"
                    )
                )
                connection.execute(
                    alc.text(
                        f"GRANT ALL PRIVILEGES ON {db_name}.* TO '{user_name}'@'%'"
                    )
                )
                connection.execute(alc.text("FLUSH PRIVILEGES;"))
                logger.info(f"User '{user_name}' hat jetzt volle Rechte auf '{db_name}'.")
                connection.commit()

            self._engine = alc.create_engine(settings.SQLALCHEMY_DATABASE_URI)
            with self._engine.connect():
                logger.info(
                    f"Verbindung zur Datenbank hergestellt: {self._engine.url.drivername}"
                )
                logger.info("Läuft mit MariaDB.")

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
            logger.info("Erstelle Tabellen in der Datenbank...")
            Base.metadata.create_all(self.engine)
            logger.info("Tabellen erfolgreich erstellt.")
        except Exception as exception:
            logger.error(
                f"Fehler beim Erstellen der Tabellen! {exception} "
            )
