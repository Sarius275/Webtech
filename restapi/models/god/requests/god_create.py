from pydantic import BaseModel, Field
from typing import Optional


class GodCreateRequestModel(BaseModel):
    """Request-Model für die Erstellung eines neuen Gottes"""

    name: str = Field(..., min_length=1, max_length=100, description="Name des Gottes")
    mythology: str = Field(..., min_length=1, max_length=50, description="Mythologie (griechisch, nordisch, etc.)")
    domain: str = Field(..., min_length=1, max_length=200, description="Zuständigkeitsbereich des Gottes")
    description: Optional[str] = Field(None, max_length=2000, description="Beschreibung des Gottes")
    personality: Optional[str] = Field(None, max_length=2000, description="Persönlichkeit und Eigenschaften")
    appearance: Optional[str] = Field(None, max_length=2000, description="Aussehen und Attribute")
    powers: Optional[str] = Field(None, max_length=2000, description="Kräfte und Fähigkeiten")
    background_story: Optional[str] = Field(None, max_length=5000, description="Hintergrundgeschichte")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Thorius",
                "mythology": "nordisch",
                "domain": "Donner und Kampf",
                "description": "Ein mächtiger Gott des Donners",
                "personality": "Tapfer, aber manchmal jähzornig",
                "appearance": "Groß gewachsen mit einem mächtigen Hammer",
                "powers": "Kontrolle über Blitze und Donner",
                "background_story": "Geboren als Sohn von Odin..."
            }
        }
