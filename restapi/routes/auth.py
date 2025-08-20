from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.user_repository import UserRepository
from restapi.models.user.user import User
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
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user_repo = UserRepository(database=db_connector)
    user = user_repo.get_by_username(username)
    if user is None:
        raise credentials_exception
    return user
