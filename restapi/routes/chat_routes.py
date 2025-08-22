from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from uuid import UUID
from loguru import logger

from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.chat_repository import ChatRepository
from restapi.repositories.god_repository import GodRepository
from restapi.models.chat import (
    ChatCreateRequestModel,
    ChatMessageCreateRequestModel,
    ChatResponseModel,
    ChatMessageResponseModel
)
from restapi.models.user.user import User
from restapi.routes.auth import get_current_user, oauth2_scheme
from restapi.routes.dependencies import get_chat_repository, get_god_repository
from restapi.services.chat_service import ChatService

# Gemeinsamer DB-Connector (leichtgewichtige Factory);
# Warum: reduziert Boilerplate beim Erstellen von Repositories an den Routen
db_connector = DatabaseConnector()

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.post("", response_model=ChatResponseModel, status_code=status.HTTP_201_CREATED)
async def create_chat(chat_data: ChatCreateRequestModel, current_user: User = Depends(get_current_user)):
    """
    Erstellt einen neuen Chat zwischen dem angemeldeten Benutzer und einem Gott.

    Warum: Verhindert Chaterstellung mit fremden Göttern (Ownership-Check) und liefert klare Fehler.
    """
    chat_repo = ChatRepository(database=db_connector)
    god_repo = GodRepository(database=db_connector)

    god = god_repo.get_by_id(chat_data.god_id)
    if not god or god.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gott nicht gefunden oder keine Berechtigung"
        )

    try:
        chat_response = chat_repo.create_chat(chat_data, current_user.id)
        if chat_response is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Chat konnte nicht erstellt werden"
            )

        logger.info(f"Neuer Chat erstellt: {chat_data.title} für Benutzer {current_user.username}")
        return chat_response
    except Exception as chat_creation_exception:
        logger.error(f"Fehler bei der Chat-Erstellung: {chat_creation_exception}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Fehler bei der Chat-Erstellung"
        )


@router.get("", response_model=List[ChatResponseModel])
async def get_user_chats(current_user: User = Depends(get_current_user)):
    """
    Holt alle Chats des angemeldeten Benutzers.

    Warum: Verschafft eine schnelle Übersicht ohne Client-seitige Filter.
    """
    chat_repo = ChatRepository(database=db_connector)
    chats = chat_repo.get_by_user_id(current_user.id)
    return [ChatResponseModel.convert(chat) for chat in chats]


@router.get("/{chat_id}", response_model=ChatResponseModel)
async def get_chat(chat_id: UUID, current_user: User = Depends(get_current_user)):
    """
    Holt einen spezifischen Chat des angemeldeten Benutzers mit allen Nachrichten.

    Warum: Stellt sicher, dass nur der Besitzer Nachrichten einsehen kann.
    """
    chat_repo = ChatRepository(database=db_connector)
    chat = chat_repo.get_by_id(chat_id)

    if not chat or chat.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat nicht gefunden"
        )

    return ChatResponseModel.convert(chat, include_messages=True)


@router.post("/{chat_id}/messages", response_model=ChatMessageResponseModel, status_code=status.HTTP_201_CREATED)
async def send_message(chat_id: UUID, message_data: ChatMessageCreateRequestModel, current_user: User = Depends(get_current_user)):
    """
    Sendet eine neue Nachricht in einem Chat.

    Warum: Erzeugt Chatverlauf serverseitig und prüft Berechtigung.
    """
    chat_repo = ChatRepository(database=db_connector)

    try:
        sender = message_data.sender_type if hasattr(message_data, "sender_type") else "user"
        message_response = chat_repo.add_message(chat_id, message_data, current_user.id, sender)
        if message_response is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat nicht gefunden oder keine Berechtigung"
            )

        logger.info(f"Nachricht gesendet in Chat {chat_id} von Benutzer {current_user.username}")
        return message_response
    except Exception as message_sending_exception:
        logger.error(f"Fehler beim Senden der Nachricht: {message_sending_exception}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Fehler beim Senden der Nachricht"
        )


@router.post("/{chat_id}/reply", response_model=ChatMessageResponseModel, status_code=status.HTTP_201_CREATED)
async def generate_god_reply(
    chat_id: UUID,
    current_user: User = Depends(get_current_user),
    raw_token: str = Depends(oauth2_scheme),  # Token könnte im LLM genutzt werden
    chat_repo: ChatRepository = Depends(get_chat_repository),
    god_repo: GodRepository = Depends(get_god_repository),
):
    """
    Generiert eine Antwort des Gottes via LLM und speichert sie im Chat.

    Wofür: Zentralisiert die LLM-Logik im Backend inkl. MCP-Kontext.
    """
    try:
        chat_service = ChatService(chat_repository=chat_repo, god_repository=god_repo)
        result = await chat_service.generate_god_reply(user_id=current_user.id, chat_id=chat_id)
        return result
    except ValueError as not_found_or_forbidden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(not_found_or_forbidden)
        )
    except Exception as llm_error:
        logger.error(f"Fehler bei LLM-Antwort: {llm_error}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Fehler bei der Generierung der Gott-Antwort"
        )


@router.get("/{chat_id}/messages", response_model=List[ChatMessageResponseModel])
async def get_chat_messages(chat_id: UUID, current_user: User = Depends(get_current_user)):
    """
    Holt alle Nachrichten eines Chats.

    Warum: Liefert den vollständigen Verlauf für UI-Rendering.
    """
    chat_repo = ChatRepository(database=db_connector)
    messages = chat_repo.get_messages(chat_id, current_user.id)
    return [ChatMessageResponseModel.convert(message) for message in messages]


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(chat_id: UUID, current_user: User = Depends(get_current_user)):
    """
    Löscht einen Chat des angemeldeten Benutzers.

    Warum: Endgültige Entfernung inkl. Ownership-Check; Log für Nachvollziehbarkeit.
    """
    chat_repo = ChatRepository(database=db_connector)

    try:
        success = chat_repo.delete_chat(chat_id, current_user.id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat nicht gefunden oder keine Berechtigung"
            )

        logger.info(f"Chat gelöscht: {chat_id} für Benutzer {current_user.username}")
    except Exception as chat_deletion_exception:
        logger.error(f"Fehler beim Löschen des Chats: {chat_deletion_exception}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Fehler beim Löschen des Chats"
        )


god_router = APIRouter(prefix="/gods", tags=["God Chats"])


@god_router.get("/{god_id}/chats", response_model=List[ChatResponseModel])
async def get_chats_with_god(god_id: UUID, current_user: User = Depends(get_current_user)):
    """
    Holt alle Chats zwischen dem angemeldeten Benutzer und einem spezifischen Gott.

    Warum: Serverseitige Filterung und Ownership-Prüfung vermeiden unnötige Daten und schützen Privatsphäre.
    """
    chat_repo = ChatRepository(database=db_connector)
    god_repo = GodRepository(database=db_connector)

    god = god_repo.get_by_id(god_id)
    if not god or god.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gott nicht gefunden oder keine Berechtigung"
        )

    chats = chat_repo.get_by_god_id(god_id, current_user.id)
    return [ChatResponseModel.convert(chat) for chat in chats]
