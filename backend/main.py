"""
Hauptanwendung für das Theogony-Backend.

Diese Datei definiert die FastAPI-Anwendung und alle Routen für die API.
"""
from fastapi import FastAPI, Depends, HTTPException, status, Security
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from jose import JWTError, jwt
from typing import List, Optional
from datetime import datetime, timedelta
import sys
import os

# Hauptverzeichnis zum Pfad hinzufügen, um den Import aus dem Hauptverzeichnis zu ermöglichen
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import get_db, engine, Base
from backend.models.user import (
    User, UserCreate, UserResponse, Token, TokenData,
    get_password_hash, verify_password, create_access_token,
    SECRET_KEY, ALGORITHM
)

# Datenbanktabellen erstellen, falls sie nicht existieren
Base.metadata.create_all(bind=engine)

# FastAPI-Anwendung initialisieren
app = FastAPI(
    title="Theogony API",
    description="Backend API für die Theogony-Anwendung zur Erstellung und Interaktion mit mythologischen Göttern",
    version="0.1.0"
)

# CORS-Middleware für Frontend-Zugriff konfigurieren
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In Produktion auf die tatsächliche Frontend-URL einschränken
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# OAuth2-Schema für Token-basierte Authentifizierung
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


# Hilfsfunktionen für die Authentifizierung
def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """
    Gibt einen Benutzer anhand des Benutzernamens zurück.

    Args:
        db: Die Datenbankverbindung
        username: Der gesuchte Benutzername

    Returns:
        Optional[User]: Der gefundene Benutzer oder None
    """
    return db.query(User).filter(User.username == username).first()


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """
    Authentifiziert einen Benutzer mit Benutzername und Passwort.

    Args:
        db: Die Datenbankverbindung
        username: Der Benutzername
        password: Das eingegebene Passwort

    Returns:
        Optional[User]: Der authentifizierte Benutzer oder None
    """
    user = get_user_by_username(db, username)
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


async def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> User:
    """
    Ermittelt den aktuellen Benutzer anhand des JWT-Tokens.

    Args:
        db: Die Datenbankverbindung
        token: Das JWT-Token aus dem Authorization-Header

    Returns:
        User: Der aktuelle Benutzer

    Raises:
        HTTPException: Wenn das Token ungültig ist oder der Benutzer nicht gefunden wird
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Ungültige Anmeldeinformationen",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception

    user = get_user_by_username(db, username=token_data.username)
    if user is None:
        raise credentials_exception

    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """
    Überprüft, ob der aktuelle Benutzer aktiv ist.

    Args:
        current_user: Der aktuelle Benutzer

    Returns:
        User: Der aktuelle aktive Benutzer

    Raises:
        HTTPException: Wenn der Benutzer deaktiviert ist
    """
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inaktiver Benutzer")
    return current_user


# Auth-Endpunkte
@app.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["auth"])
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Registriert einen neuen Benutzer.

    Args:
        user_data: Die Daten für die Registrierung (Benutzername und Passwort)
        db: Die Datenbankverbindung

    Returns:
        UserResponse: Die Daten des erstellten Benutzers

    Raises:
        HTTPException: Wenn der Benutzername bereits vergeben ist
    """
    # Überprüfen, ob der Benutzername bereits existiert
    existing_user = get_user_by_username(db, user_data.username)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Benutzername bereits vergeben"
        )

    # Benutzer erstellen
    hashed_password = get_password_hash(user_data.password)
    db_user = User(username=user_data.username, password_hash=hashed_password)

    try:
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Benutzername bereits vergeben"
        )


@app.post("/auth/login", response_model=Token, tags=["auth"])
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """
    Authentifiziert einen Benutzer und gibt ein JWT-Token zurück.

    Args:
        form_data: Die Formular-Daten für die Anmeldung (Benutzername und Passwort)
        db: Die Datenbankverbindung

    Returns:
        Token: Das generierte JWT-Token

    Raises:
        HTTPException: Wenn die Anmeldeinformationen ungültig sind
    """
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ungültige Anmeldeinformationen",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/users/me", response_model=UserResponse, tags=["users"])
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """
    Gibt Informationen über den aktuell angemeldeten Benutzer zurück.

    Args:
        current_user: Der aktuelle Benutzer (aus dem JWT-Token)

    Returns:
        UserResponse: Die Daten des aktuellen Benutzers
    """
    return current_user


@app.delete("/users/me", status_code=status.HTTP_204_NO_CONTENT, tags=["users"])
async def delete_user(
    current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)
):
    """
    Löscht den aktuell angemeldeten Benutzer.

    Args:
        current_user: Der aktuelle Benutzer (aus dem JWT-Token)
        db: Die Datenbankverbindung

    Returns:
        None: 204 No Content bei Erfolg
    """
    db.delete(current_user)
    db.commit()
    return None


# Root-Endpunkt für API-Gesundheitscheck
@app.get("/", tags=["health"])
async def root():
    """
    Einfacher Health-Check-Endpunkt.

    Returns:
        dict: Status der API
    """
    return {"status": "online", "message": "Theogony API ist betriebsbereit"}


# Gods-Endpunkte (Stub-Implementierungen für Frontend-Tests)
@app.get("/gods", tags=["gods"])
async def get_gods(current_user: User = Depends(get_current_active_user)):
    """
    Gibt die Liste aller Götter des Benutzers zurück.

    Args:
        current_user: Der aktuelle Benutzer (aus dem JWT-Token)

    Returns:
        list: Eine Liste von Göttern (aktuell nur Dummy-Daten)
    """
    # Dummy-Daten für Frontend-Tests
    return [
        {"id": 1, "name": "Zeus", "mythology": "Griechisch"},
        {"id": 2, "name": "Odin", "mythology": "Nordisch"}
    ]


@app.post("/gods", status_code=status.HTTP_201_CREATED, tags=["gods"])
async def create_god(
    god_data: dict, current_user: User = Depends(get_current_active_user)
):
    """
    Erstellt einen neuen Gott für den Benutzer.

    Args:
        god_data: Die Daten für den neuen Gott (Name und Mythologie)
        current_user: Der aktuelle Benutzer (aus dem JWT-Token)

    Returns:
        dict: Die Daten des erstellten Gottes (aktuell nur Dummy-Daten)
    """
    # Dummy-Implementierung für Frontend-Tests
    return {
        "id": 3,
        "name": god_data.get("name", "Unbenannt"),
        "mythology": god_data.get("mythology", "Unbekannt")
    }


@app.get("/gods/{god_id}/chat", tags=["gods"])
async def get_god_chat(
    god_id: int, current_user: User = Depends(get_current_active_user)
):
    """
    Gibt den Chat-Verlauf eines Gottes zurück.

    Args:
        god_id: Die ID des Gottes
        current_user: Der aktuelle Benutzer (aus dem JWT-Token)

    Returns:
        list: Eine Liste von Chat-Einträgen (aktuell nur Dummy-Daten)
    """
    # Dummy-Implementierung für Frontend-Tests
    return [
        {"user_message": "Wer bist du?", "bot_reply": "Ich bin ein mächtiger Gott!"}
    ]


@app.post("/gods/{god_id}/chat", tags=["gods"])
async def create_god_chat(
    god_id: int, message: dict, current_user: User = Depends(get_current_active_user)
):
    """
    Sendet eine Nachricht an einen Gott und erhält eine Antwort.

    Args:
        god_id: Die ID des Gottes
        message: Die Nachricht an den Gott
        current_user: Der aktuelle Benutzer (aus dem JWT-Token)

    Returns:
        dict: Die Antwort des Gottes (aktuell nur Dummy-Daten)
    """
    # Dummy-Implementierung für Frontend-Tests
    user_message = message.get("message", "")
    return {"reply": f"Du hast gesagt: {user_message}. Ich bin noch nicht implementiert."}


# Server starten mit: uvicorn backend.main:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
