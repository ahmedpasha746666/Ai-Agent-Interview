from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


class VoiceInfo(BaseModel):

    voice_id: str

    name: str

    languages: list[str] = Field(
        default_factory=list
    )

    gender: str | None = None

    age: str | None = None

    is_default: bool = False


class TTSSettings(BaseModel):

    voice_id: str = "default"

    rate: int = Field(
        default=170,
        ge=80,
        le=300
    )

    volume: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0
    )


class TTSResult(BaseModel):

    speech_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    text: str

    voice_id: str

    rate: int

    volume: float

    audio_path: str | None = None

    duration_seconds: float | None = None

    processing_seconds: float

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )