import logging

from functools import lru_cache

from fastapi import APIRouter

from config import (
    ALLOWED_AUDIO_EXTENSIONS,
    ALLOWED_FILE_EXTENSIONS,
    APP_NAME,
    APP_VERSION,
    ENABLE_DYNAMIC_FOLLOWUPS,
    ENABLE_TTS,
    EVALUATION_FOLLOWUP_WEIGHT,
    EVALUATION_MAIN_WEIGHT,
    EVALUATION_WEIGHTS,
    INTERVIEW_DURATION_MINUTES,
    INTERVIEW_LANGUAGE,
    INTERVIEW_LANGUAGES,
    MAX_ANSWER_CHARACTERS,
    MAX_AUDIO_UPLOAD_MB,
    MAX_FILE_SIZE_MB,
    MAX_FOLLOWUP_QUESTIONS,
    MAX_INTERVIEW_QUESTIONS,
    REPORT_LEARNING_WEEKS,
    TTS_RATE,
    VAD_MAX_RECORD_SECONDS,
    VAD_MIN_SPEECH_SECONDS,
    VAD_SILENCE_SECONDS,
    VAD_THRESHOLD,
    WHISPER_MODEL_SIZE
)

from api.access import owned_sessions
from api.auth import CurrentUser
from api.container import container


logger = logging.getLogger(__name__)

router = APIRouter(tags=["System"])


@lru_cache(maxsize=1)
def knowledge_statistics() -> dict:

    try:

        from services.knowledge_service import KnowledgeService

        statistics = KnowledgeService().get_statistics()

        return {
            "questions": statistics["total_questions"],
            "categories": statistics["total_categories"],
            "category_names": sorted(statistics["categories"])
        }

    except Exception as error:

        logger.warning("Knowledge base statistics unavailable: %s", error)

        return {"questions": 0, "categories": 0, "category_names": []}


@router.get("/api/system/info", summary="Public application information")
def system_info():

    """Non-sensitive configuration used by the frontend."""

    from database.connection import get_db
    from database.models import InterviewExecution
    from sqlalchemy import func, select

    try:

        with get_db() as db:

            completed = db.scalar(
                select(func.count())
                .select_from(InterviewExecution)
                .where(InterviewExecution.status == "completed")
            ) or 0

    except Exception:

        completed = 0

    return {
        "name": APP_NAME,
        "version": APP_VERSION,
        "knowledge_base": knowledge_statistics(),
        "interviews_completed": completed,
        "speech_to_text_model": f"faster-whisper {WHISPER_MODEL_SIZE}",
        "text_to_speech_enabled": ENABLE_TTS,
        "dynamic_followups": ENABLE_DYNAMIC_FOLLOWUPS,
        "evaluation_weights": EVALUATION_WEIGHTS,
        "main_weight": EVALUATION_MAIN_WEIGHT,
        "followup_weight": EVALUATION_FOLLOWUP_WEIGHT,
        "learning_weeks": REPORT_LEARNING_WEEKS,
        "limits": {
            "document_extensions": list(ALLOWED_FILE_EXTENSIONS),
            "max_document_mb": MAX_FILE_SIZE_MB,
            "audio_extensions": list(ALLOWED_AUDIO_EXTENSIONS),
            "max_audio_mb": MAX_AUDIO_UPLOAD_MB,
            "max_answer_characters": MAX_ANSWER_CHARACTERS
        },
        "interview_defaults": {
            "duration_minutes": INTERVIEW_DURATION_MINUTES,
            "total_questions": min(max(MAX_INTERVIEW_QUESTIONS, 5), 20),
            "max_followups": min(max(MAX_FOLLOWUP_QUESTIONS, 0), 5),
            "language": INTERVIEW_LANGUAGE
        },
        "interview_languages": sorted(
            {INTERVIEW_LANGUAGE, *INTERVIEW_LANGUAGES}
        ),
        "voice": {
            "vad_threshold": VAD_THRESHOLD,
            "silence_seconds": VAD_SILENCE_SECONDS,
            "min_speech_seconds": VAD_MIN_SPEECH_SECONDS,
            "max_record_seconds": VAD_MAX_RECORD_SECONDS,
            "default_tts_rate": TTS_RATE
        }
    }


@router.get("/api/system/voices", summary="Installed text-to-speech voices")
def list_voices(user: dict = CurrentUser):

    return {"voices": container.get_speech().list_voices()}


@router.get("/api/dashboard", summary="Dashboard statistics for your account")
def dashboard(user: dict = CurrentUser):

    return container.get_insights().dashboard(owned_sessions(user))
