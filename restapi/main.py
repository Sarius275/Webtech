from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from restapi.routes.user_routes import auth_router, user_router
from restapi.routes.god_routes import router as god_router
from restapi.routes.chat_routes import router as chat_router, god_router as god_chat_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Theogony API",
    description="Backend API für die Theogony-Anwendung zur Erstellung und Interaktion mit mythologischen Göttern",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(god_router)
app.include_router(chat_router)
app.include_router(god_chat_router)

@app.get("/health")
async def health_check():
    """
    Einfacher Gesundheitscheck für die API.
    """
    return {"status": "healthy", "message": "Theogony API läuft"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", reload=True, host="0.0.0.0", port=8000)
