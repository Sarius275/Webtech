from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
import logging

from restapi.routes.auth import get_current_user
from restapi.routes.dependencies import get_user_repository
from restapi.routes.exceptions import EntityAlreadyExistsError, handle_repository_error
from restapi.routes.response_handlers import success_response, created_response
from restapi.models.user import (
    UserCreateRequestModel,
    UserResponseModel,
    TokenResponseModel
)
from restapi.models.user.user import User
from restapi.settings import settings

logger = logging.getLogger(__name__)

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
user_router = APIRouter(prefix="/users", tags=["Users"])


@auth_router.post("/register", response_model=UserResponseModel, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreateRequestModel,
    user_repo = Depends(get_user_repository)
):
    """
    Registriert einen neuen Benutzer.
    """
    if user_repo.is_username_taken(user_data.username):
        raise EntityAlreadyExistsError("Benutzer", f"Benutzername '{user_data.username}'")

    try:
        user_response = user_repo.create_user(user_data)
        if user_response is None:
            raise EntityAlreadyExistsError("Benutzer", f"Benutzername '{user_data.username}'")

        return created_response(user_response, "Benutzer", user_data.username)
    except Exception as e:
        handle_repository_error("Benutzerregistrierung", "Benutzer", e)


@auth_router.post("/login", response_model=TokenResponseModel)
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    user_repo = Depends(get_user_repository)
):
    """
    Meldet einen Benutzer an und gibt ein JWT-Token zurück.
    """
    try:
        user = user_repo.authenticate_user(form_data.username, form_data.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Ungültiger Benutzername oder Passwort",
                headers={"WWW-Authenticate": "Bearer"},
            )

        access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = user.create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )

        token_response = TokenResponseModel(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

        return success_response(token_response, f"Benutzer {user.username} erfolgreich angemeldet")
    except Exception as e:
        handle_repository_error("Benutzeranmeldung", "Login", e)


@user_router.get("/me", response_model=UserResponseModel)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Gibt die Informationen des aktuell angemeldeten Benutzers zurück.
    """
    return success_response(
        UserResponseModel.convert(current_user),
        f"Benutzerinformationen für {current_user.username} abgerufen"
    )


@user_router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_user(
    current_user: User = Depends(get_current_user),
    user_repo = Depends(get_user_repository)
):
    """
    Löscht den aktuell angemeldeten Benutzer.
    """
    try:
        success = user_repo.delete_user(current_user.id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Benutzer nicht gefunden"
            )
        logger.info(f"Benutzer {current_user.username} erfolgreich gelöscht")
    except Exception as e:
        handle_repository_error("Benutzerlöschung", "Benutzer", e)
