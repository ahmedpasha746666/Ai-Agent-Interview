from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


# ==========================================
# Microphone Device
# ==========================================

class MicrophoneDevice(BaseModel):

    device_id: int

    name: str

    host_api: str

    max_input_channels: int

    default_sample_rate: float

    is_default: bool = False


# ==========================================
# Audio Information
# ==========================================

class AudioMetadata(BaseModel):

    recording_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    device_id: int

    original_sample_rate: int

    processed_sample_rate: int

    channels: int = 1

    duration_seconds: float

    rms: float

    peak_amplitude: float

    is_silent: bool

    audio_path: str | None = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )


# ==========================================
# Transcription Segment
# ==========================================

class TranscriptSegment(BaseModel):

    start: float

    end: float

    text: str

    average_log_probability: float | None = None

    no_speech_probability: float | None = None


# ==========================================
# Complete Transcription Result
# ==========================================

class TranscriptionResult(BaseModel):

    transcript_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    recording_id: str

    text: str

    language: str

    language_probability: float | None = None

    duration_seconds: float

    processing_seconds: float

    model_name: str

    device: str

    compute_type: str

    segments: list[TranscriptSegment] = Field(
        default_factory=list
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )