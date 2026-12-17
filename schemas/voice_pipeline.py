from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class VoiceState(str, Enum):

    IDLE = "idle"

    SPEAKING = "speaking"

    LISTENING = "listening"

    RECORDING = "recording"

    TRANSCRIBING = "transcribing"

    CONFIRMING = "confirming"

    PROCESSING = "processing"

    PAUSED = "paused"

    COMPLETED = "completed"

    CANCELLED = "cancelled"

    ERROR = "error"


class VADSettings(BaseModel):

    threshold: float = Field(
        default=0.012,
        gt=0,
        lt=1
    )

    frame_ms: int = Field(
        default=30,
        ge=10,
        le=100
    )

    start_seconds: float = Field(
        default=0.15,
        gt=0,
        le=2
    )

    silence_seconds: float = Field(
        default=2.0,
        gt=0,
        le=10
    )

    min_speech_seconds: float = Field(
        default=0.5,
        gt=0
    )

    wait_timeout: float = Field(
        default=15,
        gt=0
    )

    max_record_seconds: float = Field(
        default=90,
        ge=5,
        le=300
    )

    pre_roll_seconds: float = Field(
        default=0.3,
        ge=0,
        le=2
    )


class VoiceLatency(BaseModel):

    tts_seconds: float = 0.0

    recording_seconds: float = 0.0

    stt_seconds: float = 0.0

    confirmation_seconds: float = 0.0

    agent_seconds: float = 0.0

    total_seconds: float = 0.0


class VoiceTurnRecord(BaseModel):

    turn_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    execution_id: str

    question_id: str

    question_kind: str

    input_mode: str = "voice"

    status: str = "started"

    audio_path: str | None = None

    audio_duration: float = 0.0

    detected_speech_seconds: float = 0.0

    stop_reason: str | None = None

    original_transcript: str | None = None

    confirmed_transcript: str | None = None

    retry_count: int = 0

    error_message: str | None = None

    latency: VoiceLatency = Field(
        default_factory=VoiceLatency
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )