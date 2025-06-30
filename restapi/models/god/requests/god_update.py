from pydantic import BaseModel, Field
from typing import Optional


class GodUpdateRequestModel(BaseModel):
    """Request-Model für die Aktualisierung eines bestehenden Gottes"""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Name des Gottes")
    mythology: Optional[str] = Field(None, min_length=1, max_length=50, description="Mythologie")
    domain: Optional[str] = Field(None, min_length=1, max_length=200, description="Zuständigkeitsbereich")
    description: Optional[str] = Field(None, max_length=2000, description="Beschreibung des Gottes")
    personality: Optional[str] = Field(None, max_length=2000, description="Persönlichkeit")
    appearance: Optional[str] = Field(None, max_length=2000, description="Aussehen")
    powers: Optional[str] = Field(None, max_length=2000, description="Kräfte und Fähigkeiten")
    background_story: Optional[str] = Field(None, max_length=5000, description="Hintergrundgeschichte")
