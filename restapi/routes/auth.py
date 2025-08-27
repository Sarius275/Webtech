from venv import logger

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from loguru import logger
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.user_repository import UserRepository
from restapi.models import User
from restapi.settings import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")
db_connector = DatabaseConnector()


async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    """
    Ermittelt den aktuellen Benutzer anhand des JWT-Tokens.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Ungültige Anmeldeinformationen",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        logger.info(f"Decoding token: {token}")
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("user_id")
        logger.info(f"Token payload: {payload}, user_id: {user_id}")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        logger.error(f"Token payload error: {token}")
        raise credentials_exception

    logger.info(f"User_id: {user_id}")
    user_repo = UserRepository(database=db_connector)
    user = user_repo.get_by_id(user_id)
    logger.info(f"User: {user}")
    if user is None:
        raise credentials_exception
    return user


async def get_raw_token(request: Request) -> str:
    """
    Extrahiert den rohen JWT-Token aus dem Authorization-Header.

    Worum/Wofür:
    - Ermöglicht die Weiterleitung des ursprünglichen Tokens an MCP-Services
    - Notwendig für MCP-Tools, die den Token für Backend-API-Aufrufe benötigen

    :param request: FastAPI Request-Objekt
    :return: Roher JWT-Token als String
    :raises HTTPException: Bei fehlendem oder ungültigem Authorization-Header
    """
    authorization = request.headers.get("Authorization")
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization-Header fehlt",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        logger.info(f"Token payload: {authorization}")
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Ungültiges Authentifizierungsschema",
                headers={"WWW-Authenticate": "Bearer"},
            )
        logger.info(f"Token scheme: {scheme}")
        return token
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ungültiger Authorization-Header-Format",
            headers={"WWW-Authenticate": "Bearer"},
        )
