"""
Request-Model für das Senden einer Chat-Nachricht.
Wofür: Validierte Eingabestruktur für neue Nachrichten (Benutzer oder Gott).
"""
from pydantic import BaseModel, Field
from typing import Literal


class ChatMessageCreateRequestModel(BaseModel):
    """Request-Model für das Senden einer neuen Chat-Nachricht."""

    # Inhalt der Nachricht
    content: str = Field(..., description="Textinhalt der Nachricht")

    # Absender der Nachricht (user oder god)
    sender_type: Literal["user", "god"] = Field(
        default="user", description="Absender-Typ der Nachricht (user oder god)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "content": "Hallo Thor, kannst du mir etwas über deine Kräfte erzählen?",
                "sender_type": "user",
            }
        }
    }
