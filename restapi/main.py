from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import os

from restapi.repositories import DatabaseConnector
from restapi.routes.user_routes import auth_router, user_router
from restapi.routes.god_routes import router as god_router
from restapi.routes.chat_routes import router as chat_router, god_router as god_chat_router
from restapi.routes.llm_routes import llm_router
from restapi.settings import LOGGING_CONFIG

# Zentrale Log-Konfiguration für das REST-API
# Warum: Einheitliche, rotierende Logfiles für Diagnose/Monitoring über alle Module hinweg
restapi_logging = LOGGING_CONFIG.get("restapi", {})
log_file = restapi_logging.get("log_file", "logs/restapi.log")
rotation = restapi_logging.get("rotation", "10 MB")
level = restapi_logging.get("level", "INFO")
# Sicherstellen, dass das Zielverzeichnis existiert
os.makedirs(os.path.dirname(log_file), exist_ok=True)
logger.add(log_file, rotation=rotation, level=level, enqueue=True, backtrace=True, diagnose=False)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    logger.info("Starte Theogony API...")
    db_connector = DatabaseConnector()
    db_connector.create_tables()
    logger.info("Datenbanktabellen initialisiert.")

    yield  # hier startet FastAPI die Request-Verarbeitung

    # --- Shutdown ---
    logger.info("Theogony API wird heruntergefahren.")
    if db_connector._engine is not None:
        db_connector._engine.dispose()
        logger.info("Datenbankverbindung geschlossen.")

app = FastAPI(
    title="Theogony API",
    description="Backend API für die Theogony-Anwendung zur Erstellung und Interaktion mit mythologischen Göttern",
    version="1.0.0",
    root_path="/restapi",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routen registrieren
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(god_router)
app.include_router(chat_router)
app.include_router(god_chat_router)
app.include_router(llm_router)

@app.get("/health")
async def health_check():
    """
    Leichter Healthcheck-Endpunkt.

    Wofür: Externe Probes/Load-Balancer können den Service-Zustand prüfen,
    ohne teure DB- oder Geschäftslogik auszulösen.
    """
    return {"status": "healthy", "message": "Theogony API läuft"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("restapi.main:app", reload=True, host="0.0.0.0", port=8000)
