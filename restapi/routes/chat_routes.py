from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from uuid import UUID
from loguru import logger

from restapi.models.chat import (
    ChatCreateRequestModel,
    ChatMessageCreateRequestModel,
    ChatResponseModel,
    ChatMessageResponseModel
)
from restapi.models.user.user import User
from restapi.routes.auth import get_current_user
from restapi.routes.dependencies import get_chat_service
from restapi.routes.exceptions import EntityNotFoundError, handle_repository_error
from restapi.routes.response_handlers import success_response, created_response, list_response
from restapi.routes.versioning import get_chat_router

router = get_chat_router()


@router.post("", response_model=ChatResponseModel, status_code=status.HTTP_201_CREATED)
async def create_chat(
    chat_data: ChatCreateRequestModel,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Erstellt einen neuen Chat zwischen dem angemeldeten Benutzer und einem Gott.

    Warum: Verhindert Chaterstellung mit fremden Göttern (Ownership-Check) und liefert klare Fehler.
    """
    try:
        chat_response = chat_service.create_chat(chat_data, current_user.id)
        logger.info(f"Neuer Chat erstellt: {chat_data.title} für Benutzer {current_user.username}")
        return created_response(chat_response, "Chat", chat_data.title)
    except EntityNotFoundError as not_found_exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(not_found_exception)
        )
    except Exception as chat_creation_exception:
        handle_repository_error("Chat-Erstellung", "Chat", chat_creation_exception)


@router.get("", response_model=List[ChatResponseModel])
async def get_user_chats(
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Holt alle Chats des angemeldeten Benutzers.

    Warum: Verschafft eine schnelle Übersicht ohne Client-seitige Filter.
    """
    try:
        chats = chat_service.get_user_chats(current_user.id)
        return list_response(chats, f"Chats für Benutzer {current_user.username}")
    except Exception as chats_retrieval_exception:
        handle_repository_error("Abrufen der Chats", "Chats", chats_retrieval_exception)


@router.get("/{chat_id}", response_model=ChatResponseModel)
async def get_chat(
    chat_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Holt einen spezifischen Chat des angemeldeten Benutzers mit allen Nachrichten.

    Warum: Stellt sicher, dass nur der Besitzer Nachrichten einsehen kann.
    """
    try:
        chat = chat_service.get_chat_by_id(chat_id, current_user.id, include_messages=True)
        return success_response(chat, f"Chat {chat.title} abgerufen")
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat nicht gefunden"
        )
    except Exception as chat_retrieval_exception:
        handle_repository_error("Abrufen des Chats", "Chat", chat_retrieval_exception)


@router.post("/{chat_id}/messages", response_model=ChatMessageResponseModel, status_code=status.HTTP_201_CREATED)
async def send_message(
    chat_id: UUID,
    message_data: ChatMessageCreateRequestModel,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Sendet eine neue Nachricht in einem Chat.

    Warum: Erzeugt Chatverlauf serverseitig und prüft Berechtigung.
    """
    try:
        sender = message_data.sender_type if hasattr(message_data, "sender_type") else "user"
        message_response = chat_service.add_message(chat_id, message_data, current_user.id, sender)
        logger.info(f"Nachricht gesendet in Chat {chat_id} von Benutzer {current_user.username}")
        return created_response(message_response, "Nachricht", f"in Chat {chat_id}")
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat nicht gefunden oder keine Berechtigung"
        )
    except Exception as message_sending_exception:
        handle_repository_error("Senden der Nachricht", "Nachricht", message_sending_exception)


@router.get("/{chat_id}/messages", response_model=List[ChatMessageResponseModel])
async def get_chat_messages(
    chat_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Holt alle Nachrichten eines Chats.

    Warum: Liefert den vollständigen Verlauf für UI-Rendering.
    """
    try:
        messages = chat_service.get_chat_messages(chat_id, current_user.id)
        return list_response(messages, f"Nachrichten für Chat {chat_id}")
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat nicht gefunden"
        )
    except Exception as messages_retrieval_exception:
        handle_repository_error("Abrufen der Nachrichten", "Nachrichten", messages_retrieval_exception)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    chat_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Löscht einen Chat des angemeldeten Benutzers.

    Warum: Endgültige Entfernung inkl. Ownership-Check; Log für Nachvollziehbarkeit.
    """
    try:
        chat_service.delete_chat(chat_id, current_user.id)
        logger.info(f"Chat gelöscht: {chat_id} für Benutzer {current_user.username}")
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat nicht gefunden oder keine Berechtigung"
        )
    except Exception as chat_deletion_exception:
        handle_repository_error("Löschen des Chats", "Chat", chat_deletion_exception)


god_router = APIRouter(prefix="/gods", tags=["God Chats"])


@god_router.get("/{god_id}/chats", response_model=List[ChatResponseModel])
async def get_chats_with_god(
    god_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service)
):
    """
    Holt alle Chats zwischen dem angemeldeten Benutzer und einem spezifischen Gott.

    Warum: Serverseitige Filterung und Ownership-Prüfung vermeiden unnötige Daten und schützen Privatsphäre.
    """
    try:
        chats = chat_service.get_chats_with_god(god_id, current_user.id)
        return list_response(chats, f"Chats mit Gott {god_id}")
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gott nicht gefunden oder keine Berechtigung"
        )
    except Exception as god_chats_retrieval_exception:
        handle_repository_error("Abrufen der Gott-Chats", "Chats", god_chats_retrieval_exception)
