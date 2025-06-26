"""
Datenbank-Konfiguration für das Theogony-Backend.

Dieses Modul stellt Verbindungsfunktionen, Engine und Base für SQLAlchemy bereit.
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import sys
import os

# Hauptverzeichnis zum Pfad hinzufügen, um den Import aus dem Hauptverzeichnis zu ermöglichen
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import der zentralen Konfiguration
from config import DB_CONFIG


# Direkte Verbindungsparameter aus Umgebungsvariablen, falls in CI-Umgebung
db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT", "3306")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")
db_name = os.getenv("DB_NAME")

if db_host and db_user and db_password and db_name:
    DATABASE_URL = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
else:
    DATABASE_URL = DB_CONFIG["url"]

engine = create_engine(
    DATABASE_URL,
    pool_size=DB_CONFIG["pool_size"],
    max_overflow=DB_CONFIG["max_overflow"],
    pool_timeout=DB_CONFIG["pool_timeout"],
    pool_recycle=DB_CONFIG["pool_recycle"]
)

# Session-Klasse für Datenbankoperationen
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Basisklasse für alle SQLAlchemy-Modelle
Base = declarative_base()


def get_db():
    """
    Datenbankverbindung als Dependency bereitstellen.

    Yields:
        db (Session): Eine aktive Datenbankverbindung
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
