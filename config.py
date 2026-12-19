"""
Application configuration.

Values come from environment variables (loaded from .env).
See .env.example for every supported setting.
"""

import os
import secrets

from pathlib import Path

from dotenv import load_dotenv


def _bool(name: str, default: str) -> bool:

    return os.getenv(name, default).strip().lower() == "true"


def _int(name: str, default: str) -> int:

    return int(os.getenv(name, default))


def _float(name: str, default: str) -> float:

    return float(os.getenv(name, default))


def _weight(name: str, default: str) -> float:

    # Accept percentages (40) or fractions (0.4).

    value = float(os.getenv(name, default))

    return value / 100 if value > 1 else value


# ==========================================
# Base
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "Advanced AI Interview Agent")

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")


# ==========================================
# Directories
# ==========================================

DATA_DIR = BASE_DIR / "data"

RESUME_DIR = DATA_DIR / "resumes"

JD_DIR = DATA_DIR / "job_descriptions"

KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"

STORAGE_DIR = BASE_DIR / "storage"

EXTRACTED_PROFILES_DIR = STORAGE_DIR / "extracted_profiles"

PROCESSED_DOCUMENTS_DIR = STORAGE_DIR / "processed_documents"

INTERVIEW_PLANS_DIR = STORAGE_DIR / "interview_plans"

INTERVIEW_SESSIONS_DIR = STORAGE_DIR / "interview_sessions"

EVALUATIONS_DIR = STORAGE_DIR / "evaluations"

REPORTS_DIR = STORAGE_DIR / "reports"

RECORDINGS_DIR = STORAGE_DIR / "recordings"

GENERATED_AUDIO_DIR = STORAGE_DIR / "generated_audio"

UPLOADS_DIR = STORAGE_DIR / "uploads"

QDRANT_DB_PATH = STORAGE_DIR / "qdrant_db"

WHISPER_MODEL_DIR = STORAGE_DIR / "whisper_models"

CHECKPOINT_DB_PATH = STORAGE_DIR / "checkpoints.db"

for _directory in (
    STORAGE_DIR,
    EXTRACTED_PROFILES_DIR,
    PROCESSED_DOCUMENTS_DIR,
    INTERVIEW_PLANS_DIR,
    INTERVIEW_SESSIONS_DIR,
    EVALUATIONS_DIR,
    REPORTS_DIR,
    RECORDINGS_DIR,
    GENERATED_AUDIO_DIR,
    UPLOADS_DIR,
    QDRANT_DB_PATH,
    WHISPER_MODEL_DIR
):
    _directory.mkdir(parents=True, exist_ok=True)


# ==========================================
# OpenAI
# ==========================================

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

LLM_MODEL = os.getenv("LLM_MODEL", "gpt-6-luna")

LLM_TIMEOUT = _int("LLM_TIMEOUT", "60")

LLM_MAX_RETRIES = _int("LLM_MAX_RETRIES", "2")

MAX_OUTPUT_TOKENS = _int("MAX_OUTPUT_TOKENS", "2000")

MAX_INPUT_CHARACTERS = _int("MAX_INPUT_CHARACTERS", "60000")

EXTRACTION_MAX_OUTPUT_TOKENS = _int("EXTRACTION_MAX_OUTPUT_TOKENS", "4000")

# How much hidden reasoning the model does before answering.
# "low" keeps answers fast; empty sends no reasoning setting.

LLM_REASONING_EFFORT = os.getenv("LLM_REASONING_EFFORT", "low").strip()


# ==========================================
# Document Processing
# ==========================================

MAX_FILE_SIZE_MB = _int("MAX_FILE_SIZE_MB", "10")

MAX_DOCUMENT_CHARACTERS = _int("MAX_DOCUMENT_CHARACTERS", "50000")

MAX_PDF_PAGES = _int("MAX_PDF_PAGES", "100")

ALLOWED_FILE_EXTENSIONS = (".pdf", ".docx", ".txt")


# ==========================================
# Technical Knowledge Base
# ==========================================

QUESTIONS_PER_CATEGORY = _int("QUESTIONS_PER_CATEGORY", "10")

KNOWLEDGE_BATCH_SIZE = _int("KNOWLEDGE_BATCH_SIZE", "5")


# ==========================================
# Embeddings and Qdrant (local storage)
# ==========================================

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")

EMBEDDING_BATCH_SIZE = _int("EMBEDDING_BATCH_SIZE", "32")

EMBEDDING_NORMALIZE = _bool("EMBEDDING_NORMALIZE", "true")

CHUNK_SIZE = _int("CHUNK_SIZE", "800")

CHUNK_OVERLAP = _int("CHUNK_OVERLAP", "150")

QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "interview_knowledge")

QDRANT_BATCH_SIZE = _int("QDRANT_BATCH_SIZE", "64")

QDRANT_CANDIDATE_COLLECTION = f"{QDRANT_COLLECTION}_candidates"

QDRANT_QUESTION_COLLECTION = f"{QDRANT_COLLECTION}_questions"

QDRANT_EVALUATION_COLLECTION = f"{QDRANT_COLLECTION}_evaluations"


# ==========================================
# Retrieval, Rewriting and Reranking
# ==========================================

RETRIEVAL_TOP_K = _int("RETRIEVAL_TOP_K", "5")

ENABLE_QUERY_REWRITING = _bool("ENABLE_QUERY_REWRITING", "true")

QUERY_REWRITE_COUNT = _int("QUERY_REWRITE_COUNT", "2")

INITIAL_RETRIEVAL_TOP_K = _int("INITIAL_RETRIEVAL_TOP_K", "8")

ENABLE_RERANKING = _bool("ENABLE_RERANKING", "true")

RERANKER_MODEL = os.getenv(
    "RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

RERANKER_DEVICE = os.getenv("RERANKER_DEVICE", "cpu")

RERANKER_BATCH_SIZE = _int("RERANKER_BATCH_SIZE", "16")

RERANK_TOP_K = _int("RERANK_TOP_K", "5")

MAX_RERANK_CANDIDATES = _int("MAX_RERANK_CANDIDATES", "60")

MAX_CONTEXT_CHARACTERS = _int("MAX_CONTEXT_CHARACTERS", "12000")

MAX_CONTEXT_DOCUMENTS = _int("MAX_CONTEXT_DOCUMENTS", "8")

MAX_RAG_QUERY_CHARACTERS = _int("MAX_RAG_QUERY_CHARACTERS", "1000")


# ==========================================
# Interview Planning
# ==========================================

INTERVIEW_DURATION_MINUTES = _int("INTERVIEW_DURATION_MINUTES", "30")

MAX_INTERVIEW_QUESTIONS = _int("MAX_INTERVIEW_QUESTIONS", "10")

MAX_FOLLOWUP_QUESTIONS = _int("MAX_FOLLOWUP_QUESTIONS", "2")

INTERVIEW_LANGUAGE = os.getenv("INTERVIEW_LANGUAGE", "English")

# Interview languages offered by the API, with their Whisper codes.
INTERVIEW_LANGUAGES = {
    "English": "en",
    "Arabic": "ar",
    "French": "fr",
    "German": "de",
    "Hindi": "hi",
    "Portuguese": "pt",
    "Spanish": "es",
    "Urdu": "ur"
}

MAX_INTERVIEW_TOPICS = _int("MAX_INTERVIEW_TOPICS", "6")

MAX_QUESTION_CONTEXT_CHARACTERS = _int(
    "MAX_QUESTION_CONTEXT_CHARACTERS", "18000"
)

SAVE_INTERVIEW_PLANS = _bool("SAVE_INTERVIEW_PLANS", "true")


# ==========================================
# Interview Workflow and Follow-ups
# ==========================================

MAX_ANSWER_CHARACTERS = _int("MAX_ANSWER_CHARACTERS", "10000")

INTERVIEW_RECURSION_LIMIT = _int("INTERVIEW_RECURSION_LIMIT", "200")

SAVE_INTERVIEW_SESSIONS = _bool("SAVE_INTERVIEW_SESSIONS", "true")

ENABLE_DYNAMIC_FOLLOWUPS = _bool("ENABLE_DYNAMIC_FOLLOWUPS", "true")

ENABLE_FOLLOWUP_RAG = _bool("ENABLE_FOLLOWUP_RAG", "true")

MAX_FOLLOWUP_CONTEXT_CHARACTERS = _int(
    "MAX_FOLLOWUP_CONTEXT_CHARACTERS", "6000"
)

MAX_FOLLOWUP_QUESTION_CHARACTERS = _int(
    "MAX_FOLLOWUP_QUESTION_CHARACTERS", "500"
)

MAX_FOLLOWUP_HISTORY_CHARACTERS = _int(
    "MAX_FOLLOWUP_HISTORY_CHARACTERS", "12000"
)


# ==========================================
# Answer Evaluation
# ==========================================

ENABLE_EVALUATION_RAG = _bool("ENABLE_EVALUATION_RAG", "true")

SAVE_EVALUATION_RESULTS = _bool("SAVE_EVALUATION_RESULTS", "true")

# Metric weights must total 1.0.

EVALUATION_WEIGHTS = {
    "technical_correctness": _weight("EVALUATION_TECHNICAL_WEIGHT", "40"),
    "relevance": _weight("EVALUATION_RELEVANCE_WEIGHT", "20"),
    "completeness": _weight("EVALUATION_COMPLETENESS_WEIGHT", "20"),
    "clarity": _weight("EVALUATION_CLARITY_WEIGHT", "10"),
    "practical_understanding": _weight("EVALUATION_PRACTICAL_WEIGHT", "10")
}

# Main question and follow-up weights must total 1.0.

EVALUATION_MAIN_WEIGHT = _weight("EVALUATION_MAIN_QUESTION_WEIGHT", "70")

EVALUATION_FOLLOWUP_WEIGHT = _weight("EVALUATION_FOLLOWUP_WEIGHT", "30")

MAX_EVALUATION_CONTEXT_CHARACTERS = _int(
    "MAX_EVALUATION_CONTEXT_CHARACTERS", "6000"
)


# ==========================================
# Persistence (SQLite + LangGraph checkpoints)
# ==========================================

DATABASE_URL = os.getenv(
    "DATABASE_URL", "sqlite:///./storage/interviews.db"
)

if DATABASE_URL.startswith("sqlite:///./"):

    DATABASE_URL = (
        "sqlite:///"
        + (BASE_DIR / DATABASE_URL[len("sqlite:///./"):]).as_posix()
    )

DATABASE_ECHO = _bool("DATABASE_ECHO", "false")

SQLITE_TIMEOUT_SECONDS = _int("SQLITE_TIMEOUT_SECONDS", "30")

ENABLE_PERSISTENT_MEMORY = _bool("ENABLE_PERSISTENT_MEMORY", "true")


# ==========================================
# Speech-to-Text (Faster Whisper)
# ==========================================

SAMPLE_RATE = _int("SAMPLE_RATE", "16000")

MIN_RECORD_DURATION = _float("MIN_RECORD_DURATION", "0.5")

AUDIO_SILENCE_THRESHOLD = _float("AUDIO_SILENCE_THRESHOLD", "0.003")

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base")

WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")

WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

WHISPER_CPU_FALLBACK = _bool("WHISPER_CPU_FALLBACK", "true")

WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "en")

WHISPER_BEAM_SIZE = _int("WHISPER_BEAM_SIZE", "1")

WHISPER_VAD_FILTER = _bool("WHISPER_VAD_FILTER", "true")

WHISPER_MIN_SILENCE_MS = _int("WHISPER_MIN_SILENCE_MS", "500")

WHISPER_CPU_THREADS = _int("WHISPER_CPU_THREADS", "4")

MIN_TRANSCRIPT_CHARACTERS = _int("MIN_TRANSCRIPT_CHARACTERS", "2")

VOICE_SAVE_RECORDINGS = _bool("VOICE_SAVE_RECORDINGS", "false")


# ==========================================
# Browser Voice Activity Detection
# (sent to the frontend recorder)
# ==========================================

VAD_THRESHOLD = _float("VAD_THRESHOLD", "0.012")

VAD_SILENCE_SECONDS = _float("VAD_SILENCE_SECONDS", "2.0")

VAD_MIN_SPEECH_SECONDS = _float("VAD_MIN_SPEECH_SECONDS", "0.5")

VAD_MAX_RECORD_SECONDS = _float("VAD_MAX_RECORD_SECONDS", "90")


# ==========================================
# Text-to-Speech (pyttsx3)
# ==========================================

ENABLE_TTS = _bool("ENABLE_TTS", "true")

TTS_DRIVER = os.getenv("TTS_DRIVER", "sapi5")

TTS_VOICE_ID = os.getenv("TTS_VOICE_ID", "default")

TTS_RATE = _int("TTS_RATE", "170")

TTS_VOLUME = _float("TTS_VOLUME", "1.0")

TTS_MAX_CHARACTERS = _int("TTS_MAX_CHARACTERS", "5000")


# ==========================================
# Reports
# ==========================================

ENABLE_AI_FEEDBACK = _bool("ENABLE_AI_FEEDBACK", "true")

REPORT_LEARNING_WEEKS = _int("REPORT_LEARNING_WEEKS", "4")

REPORT_MAX_CONTEXT_CHARACTERS = _int(
    "REPORT_MAX_CONTEXT_CHARACTERS", "35000"
)

REPORT_INCLUDE_ANSWERS = _bool("REPORT_INCLUDE_ANSWERS", "true")

REPORT_INCLUDE_VOICE_STATISTICS = _bool(
    "REPORT_INCLUDE_VOICE_STATISTICS", "true"
)

REPORT_ORGANIZATION_NAME = os.getenv(
    "REPORT_ORGANIZATION_NAME", "Advanced AI Interview Agent"
)


# ==========================================
# Performance
# ==========================================

# Answers evaluated at the same time (each is one OpenAI call).

EVALUATION_WORKERS = _int("EVALUATION_WORKERS", "4")

# Load the speech and retrieval models in the background when the
# API starts, so the first interview does not wait for them.

WARM_UP_MODELS = _bool("WARM_UP_MODELS", "true")


# ==========================================
# REST API
# ==========================================

API_HOST = os.getenv("API_HOST", "127.0.0.1")

API_PORT = _int("API_PORT", "8000")

API_CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "API_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173"
    ).split(",")
    if origin.strip()
]

MAX_AUDIO_UPLOAD_MB = _int("MAX_AUDIO_UPLOAD_MB", "25")

ALLOWED_AUDIO_EXTENSIONS = (
    ".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"
)


# ==========================================
# Authentication (local accounts)
# ==========================================

def _load_auth_secret() -> str:

    # Prefer AUTH_SECRET_KEY from .env. Otherwise create a
    # random key once and keep it in storage/ so tokens
    # survive restarts. Never commit this file.

    configured = os.getenv("AUTH_SECRET_KEY", "").strip()

    if configured:

        return configured

    path = STORAGE_DIR / ".auth_secret"

    if path.is_file():

        value = path.read_text(encoding="utf-8").strip()

        if value:

            return value

    value = secrets.token_urlsafe(48)

    path.write_text(value, encoding="utf-8")

    return value


AUTH_SECRET_KEY = _load_auth_secret()

ACCESS_TOKEN_EXPIRE_MINUTES = _int("ACCESS_TOKEN_EXPIRE_MINUTES", "720")

ALLOW_REGISTRATION = _bool("ALLOW_REGISTRATION", "true")


# ==========================================
# Validation
# ==========================================

def validate_config():

    if (
        not OPENAI_API_KEY.strip()
        or OPENAI_API_KEY == "your_openai_api_key"
    ):
        raise ValueError("OpenAI API key is missing.")

    if not LLM_MODEL.strip():
        raise ValueError("LLM model is missing.")

    if LLM_TIMEOUT <= 0:
        raise ValueError("LLM timeout must be positive.")

    if LLM_MAX_RETRIES < 0:
        raise ValueError("Invalid retry limit.")

    if MAX_OUTPUT_TOKENS <= 0:
        raise ValueError("Invalid output token limit.")

    if MAX_INPUT_CHARACTERS <= 0:
        raise ValueError("Invalid input character limit.")

    if not 0 <= CHUNK_OVERLAP < CHUNK_SIZE:
        raise ValueError("Invalid RAG chunk configuration.")

    if RETRIEVAL_TOP_K <= 0:
        raise ValueError("Invalid retrieval top K.")

    if MAX_INTERVIEW_QUESTIONS <= 0:
        raise ValueError("Invalid interview question limit.")

    if MAX_FOLLOWUP_QUESTIONS < 0:
        raise ValueError("Invalid follow-up question limit.")
