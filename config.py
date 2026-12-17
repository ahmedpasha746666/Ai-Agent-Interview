import os
from pathlib import Path
from dotenv import load_dotenv


# ==========================================
# Base Configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv(
    "APP_NAME", "Advanced AI Interview Agent"
)

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")


# ==========================================
# OpenAI Configuration
# ==========================================

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

LLM_MODEL = os.getenv("LLM_MODEL", "gpt-6-luna")

LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "60"))

LLM_MAX_RETRIES = int(
    os.getenv("LLM_MAX_RETRIES", "2")
)

MAX_OUTPUT_TOKENS = int(
    os.getenv("MAX_OUTPUT_TOKENS", "2000")
)

MAX_INPUT_CHARACTERS = int(
    os.getenv("MAX_INPUT_CHARACTERS", "60000")
)


# ==========================================
# Interview Configuration
# ==========================================

INTERVIEW_DURATION_MINUTES = int(
    os.getenv("INTERVIEW_DURATION_MINUTES", "30")
)

MAX_INTERVIEW_QUESTIONS = int(
    os.getenv("MAX_INTERVIEW_QUESTIONS", "10")
)

MAX_FOLLOWUP_QUESTIONS = int(
    os.getenv("MAX_FOLLOWUP_QUESTIONS", "2")
)

INTERVIEW_DIFFICULTY = os.getenv(
    "INTERVIEW_DIFFICULTY", "Intermediate"
)

INTERVIEW_LANGUAGE = os.getenv(
    "INTERVIEW_LANGUAGE", "English"
)


# ==========================================
# RAG Configuration
# ==========================================

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DEVICE = os.getenv(
    "EMBEDDING_DEVICE", "cpu"
)

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))

CHUNK_OVERLAP = int(
    os.getenv("CHUNK_OVERLAP", "150")
)

RETRIEVAL_TOP_K = int(
    os.getenv("RETRIEVAL_TOP_K", "5")
)


# ==========================================
# Qdrant Configuration
# ==========================================

QDRANT_URL = os.getenv(
    "QDRANT_URL", "http://localhost:6333"
)

QDRANT_COLLECTION = os.getenv(
    "QDRANT_COLLECTION", "interview_knowledge"
)


# ==========================================
# Speech-to-Text Configuration
# ==========================================

WHISPER_MODEL_SIZE = os.getenv(
    "WHISPER_MODEL_SIZE", "small"
)

WHISPER_DEVICE = os.getenv(
    "WHISPER_DEVICE", "cpu"
)

WHISPER_COMPUTE_TYPE = os.getenv(
    "WHISPER_COMPUTE_TYPE", "int8"
)


# ==========================================
# Text-to-Speech Configuration
# ==========================================

TTS_RATE = int(os.getenv("TTS_RATE", "170"))

TTS_VOLUME = float(os.getenv("TTS_VOLUME", "1.0"))


# ==========================================
# Audio Configuration
# ==========================================

SAMPLE_RATE = int(os.getenv("SAMPLE_RATE", "16000"))

RECORD_DURATION = int(
    os.getenv("RECORD_DURATION", "30")
)

SAVE_AUDIO = (
    os.getenv("SAVE_AUDIO", "false").lower() == "true"
)


# ==========================================
# Directory Configuration
# ==========================================

DATA_DIR = BASE_DIR / "data"

RESUME_DIR = DATA_DIR / "resumes"

JD_DIR = DATA_DIR / "job_descriptions"

KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"

STORAGE_DIR = BASE_DIR / "storage"

RECORDINGS_DIR = STORAGE_DIR / "recordings"

GENERATED_AUDIO_DIR = STORAGE_DIR / "generated_audio"

TRANSCRIPTS_DIR = STORAGE_DIR / "transcripts"

REPORTS_DIR = STORAGE_DIR / "reports"


# ==========================================
# Database Configuration
# ==========================================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./storage/interviews.db"
)

if DATABASE_URL.startswith("sqlite:///./"):
    relative_path = DATABASE_URL[len("sqlite:///./"):]
    database_path = BASE_DIR / relative_path
    DATABASE_URL = f"sqlite:///{database_path.as_posix()}"


# ==========================================
# Configuration Validation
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
    
    

# ==========================================
# Document Processing Configuration
# ==========================================

MAX_FILE_SIZE_MB = int(
    os.getenv("MAX_FILE_SIZE_MB", "10")
)

MAX_DOCUMENT_CHARACTERS = int(
    os.getenv("MAX_DOCUMENT_CHARACTERS", "50000")
)

MAX_PDF_PAGES = int(
    os.getenv("MAX_PDF_PAGES", "100")
)

ALLOWED_FILE_EXTENSIONS = (
    ".pdf",
    ".docx",
    ".txt"
)

# ==========================================
# Extraction Configuration
# ==========================================

EXTRACTION_MAX_OUTPUT_TOKENS = int(
    os.getenv("EXTRACTION_MAX_OUTPUT_TOKENS", "4000")
)

EXTRACTED_PROFILES_DIR = (
    STORAGE_DIR / "extracted_profiles"
)

# ==========================================
# Technical Knowledge Base Configuration
# ==========================================

QUESTIONS_PER_CATEGORY = int(
    os.getenv("QUESTIONS_PER_CATEGORY", "10")
)

KNOWLEDGE_BATCH_SIZE = int(
    os.getenv("KNOWLEDGE_BATCH_SIZE", "5")
)

# ==========================================
# RAG Document Processing Configuration
# ==========================================

PROCESSED_DOCUMENTS_DIR = (
    STORAGE_DIR / "processed_documents"
)
# ==========================================
# Embedding Configuration
# ==========================================

EMBEDDING_BATCH_SIZE = int(
    os.getenv("EMBEDDING_BATCH_SIZE", "32")
)

EMBEDDING_NORMALIZE = (
    os.getenv(
        "EMBEDDING_NORMALIZE", "true"
    ).lower() == "true"
)


# ==========================================
# Qdrant Configuration
# ==========================================

QDRANT_TIMEOUT = int(
    os.getenv("QDRANT_TIMEOUT", "30")
)

QDRANT_BATCH_SIZE = int(
    os.getenv("QDRANT_BATCH_SIZE", "64")
)


# ==========================================
# Qdrant Collections
# ==========================================

QDRANT_CANDIDATE_COLLECTION = (
    f"{QDRANT_COLLECTION}_candidates"
)

QDRANT_QUESTION_COLLECTION = (
    f"{QDRANT_COLLECTION}_questions"
)

QDRANT_EVALUATION_COLLECTION = (
    f"{QDRANT_COLLECTION}_evaluations"
)

# ==========================================
# Qdrant Local Storage
# ==========================================

QDRANT_DB_PATH = STORAGE_DIR / "qdrant_db"

QDRANT_DB_PATH.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# Intelligent Retrieval Configuration
# ==========================================

ENABLE_QUERY_REWRITING = (
    os.getenv(
        "ENABLE_QUERY_REWRITING", "true"
    ).lower() == "true"
)

QUERY_REWRITE_COUNT = int(
    os.getenv("QUERY_REWRITE_COUNT", "2")
)

INITIAL_RETRIEVAL_TOP_K = int(
    os.getenv("INITIAL_RETRIEVAL_TOP_K", "8")
)


# ==========================================
# Cross Encoder Reranking
# ==========================================

ENABLE_RERANKING = (
    os.getenv(
        "ENABLE_RERANKING", "true"
    ).lower() == "true"
)

RERANKER_MODEL = os.getenv(
    "RERANKER_MODEL",
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

RERANKER_DEVICE = os.getenv(
    "RERANKER_DEVICE", "cpu"
)

RERANKER_BATCH_SIZE = int(
    os.getenv("RERANKER_BATCH_SIZE", "16")
)

RERANK_TOP_K = int(
    os.getenv("RERANK_TOP_K", "5")
)

MAX_RERANK_CANDIDATES = int(
    os.getenv("MAX_RERANK_CANDIDATES", "60")
)


# ==========================================
# Context Management
# ==========================================

MAX_CONTEXT_CHARACTERS = int(
    os.getenv("MAX_CONTEXT_CHARACTERS", "12000")
)

MAX_CONTEXT_DOCUMENTS = int(
    os.getenv("MAX_CONTEXT_DOCUMENTS", "8")
)

MAX_RAG_QUERY_CHARACTERS = int(
    os.getenv("MAX_RAG_QUERY_CHARACTERS", "1000")
)

# ==========================================
# Interview Planning Configuration
# ==========================================

MAX_INTERVIEW_TOPICS = int(
    os.getenv("MAX_INTERVIEW_TOPICS", "6")
)

MAX_QUESTION_CONTEXT_CHARACTERS = int(
    os.getenv(
        "MAX_QUESTION_CONTEXT_CHARACTERS",
        "18000"
    )
)

SAVE_INTERVIEW_PLANS = (
    os.getenv(
        "SAVE_INTERVIEW_PLANS", "true"
    ).lower() == "true"
)

INTERVIEW_PLANS_DIR = (
    STORAGE_DIR / "interview_plans"
)

INTERVIEW_PLANS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# Interview Workflow Configuration
# ==========================================

MAX_ANSWER_CHARACTERS = int(
    os.getenv("MAX_ANSWER_CHARACTERS", "10000")
)

INTERVIEW_RECURSION_LIMIT = int(
    os.getenv("INTERVIEW_RECURSION_LIMIT", "200")
)

SAVE_INTERVIEW_SESSIONS = (
    os.getenv(
        "SAVE_INTERVIEW_SESSIONS", "true"
    ).lower() == "true"
)

INTERVIEW_SESSIONS_DIR = (
    STORAGE_DIR / "interview_sessions"
)

INTERVIEW_SESSIONS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# Dynamic Follow-up Configuration
# ==========================================

ENABLE_DYNAMIC_FOLLOWUPS = (
    os.getenv(
        "ENABLE_DYNAMIC_FOLLOWUPS", "true"
    ).lower() == "true"
)

ENABLE_FOLLOWUP_RAG = (
    os.getenv(
        "ENABLE_FOLLOWUP_RAG", "true"
    ).lower() == "true"
)

MAX_FOLLOWUP_CONTEXT_CHARACTERS = int(
    os.getenv(
        "MAX_FOLLOWUP_CONTEXT_CHARACTERS", "6000"
    )
)

MAX_FOLLOWUP_QUESTION_CHARACTERS = int(
    os.getenv(
        "MAX_FOLLOWUP_QUESTION_CHARACTERS", "500"
    )
)

MAX_FOLLOWUP_HISTORY_CHARACTERS = int(
    os.getenv(
        "MAX_FOLLOWUP_HISTORY_CHARACTERS", "12000"
    )
)

# ==========================================
# Answer Evaluation Configuration
# ==========================================

def _get_weight(name: str, default: str) -> float:

    # Accept either percentages (40) or
    # fractions (0.4) from the environment.

    value = float(os.getenv(name, default))

    return value / 100 if value > 1 else value


ENABLE_ANSWER_EVALUATION = (
    os.getenv(
        "ENABLE_ANSWER_EVALUATION", "true"
    ).lower() == "true"
)

ENABLE_EVALUATION_RAG = (
    os.getenv(
        "ENABLE_EVALUATION_RAG", "true"
    ).lower() == "true"
)

SAVE_EVALUATION_RESULTS = (
    os.getenv(
        "SAVE_EVALUATION_RESULTS", "true"
    ).lower() == "true"
)

# Metric weights must total 1.0.

EVALUATION_WEIGHTS = {
    "technical_correctness": _get_weight(
        "EVALUATION_TECHNICAL_WEIGHT", "40"
    ),
    "relevance": _get_weight(
        "EVALUATION_RELEVANCE_WEIGHT", "20"
    ),
    "completeness": _get_weight(
        "EVALUATION_COMPLETENESS_WEIGHT", "20"
    ),
    "clarity": _get_weight(
        "EVALUATION_CLARITY_WEIGHT", "10"
    ),
    "practical_understanding": _get_weight(
        "EVALUATION_PRACTICAL_WEIGHT", "10"
    )
}

# Main question and follow-up weights
# must total 1.0.

EVALUATION_MAIN_WEIGHT = _get_weight(
    "EVALUATION_MAIN_QUESTION_WEIGHT", "70"
)

EVALUATION_FOLLOWUP_WEIGHT = _get_weight(
    "EVALUATION_FOLLOWUP_WEIGHT", "30"
)

MAX_EVALUATION_CONTEXT_CHARACTERS = int(
    os.getenv(
        "MAX_EVALUATION_CONTEXT_CHARACTERS",
        "6000"
    )
)

EVALUATIONS_DIR = STORAGE_DIR / "evaluations"

EVALUATIONS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# Persistent Memory Configuration
# ==========================================

ENABLE_PERSISTENT_MEMORY = (
    os.getenv(
        "ENABLE_PERSISTENT_MEMORY", "true"
    ).lower() == "true"
)

DATABASE_ECHO = (
    os.getenv(
        "DATABASE_ECHO", "false"
    ).lower() == "true"
)

SQLITE_TIMEOUT_SECONDS = int(
    os.getenv("SQLITE_TIMEOUT_SECONDS", "30")
)

CHECKPOINT_DB_PATH = (
    STORAGE_DIR / "checkpoints.db"
)

CHECKPOINT_DB_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# Voice AI Configuration - Step 14
# ==========================================

SAMPLE_RATE = int(
    os.getenv("SAMPLE_RATE", "16000")
)

AUDIO_CHANNELS = int(
    os.getenv("AUDIO_CHANNELS", "1")
)

RECORD_DURATION = int(
    os.getenv("RECORD_DURATION", "120")
)

MIN_RECORD_DURATION = float(
    os.getenv("MIN_RECORD_DURATION", "0.5")
)

MICROPHONE_DEVICE = os.getenv(
    "MICROPHONE_DEVICE", "default"
)

AUDIO_SILENCE_THRESHOLD = float(
    os.getenv(
        "AUDIO_SILENCE_THRESHOLD", "0.003"
    )
)

SAVE_AUDIO = (
    os.getenv("SAVE_AUDIO", "false").lower()
    == "true"
)

SAVE_TRANSCRIPTS = (
    os.getenv(
        "SAVE_TRANSCRIPTS", "false"
    ).lower() == "true"
)


# ==========================================
# Faster Whisper Configuration
# ==========================================

WHISPER_MODEL_SIZE = os.getenv(
    "WHISPER_MODEL_SIZE", "small"
)

WHISPER_DEVICE = os.getenv(
    "WHISPER_DEVICE", "cpu"
)

WHISPER_COMPUTE_TYPE = os.getenv(
    "WHISPER_COMPUTE_TYPE", "int8"
)

WHISPER_CPU_FALLBACK = (
    os.getenv(
        "WHISPER_CPU_FALLBACK", "true"
    ).lower() == "true"
)

WHISPER_LANGUAGE = os.getenv(
    "WHISPER_LANGUAGE", "en"
)

WHISPER_BEAM_SIZE = int(
    os.getenv("WHISPER_BEAM_SIZE", "5")
)

WHISPER_VAD_FILTER = (
    os.getenv(
        "WHISPER_VAD_FILTER", "true"
    ).lower() == "true"
)

WHISPER_MIN_SILENCE_MS = int(
    os.getenv(
        "WHISPER_MIN_SILENCE_MS", "500"
    )
)

WHISPER_CPU_THREADS = int(
    os.getenv("WHISPER_CPU_THREADS", "4")
)

WHISPER_MODEL_DIR = (
    STORAGE_DIR / "whisper_models"
)


# ==========================================
# Transcript Configuration
# ==========================================

MIN_TRANSCRIPT_CHARACTERS = int(
    os.getenv(
        "MIN_TRANSCRIPT_CHARACTERS", "2"
    )
)

ENABLE_TRANSCRIPT_CONFIRMATION = (
    os.getenv(
        "ENABLE_TRANSCRIPT_CONFIRMATION",
        "true"
    ).lower() == "true"
)

RECORDINGS_DIR = STORAGE_DIR / "recordings"

TRANSCRIPTS_DIR = STORAGE_DIR / "transcripts"


for directory in [
    WHISPER_MODEL_DIR,
    RECORDINGS_DIR,
    TRANSCRIPTS_DIR
]:

    directory.mkdir(
        parents=True,
        exist_ok=True
    )
    
# ==========================================
# Text-to-Speech Configuration - Step 15
# ==========================================

ENABLE_TTS = (
    os.getenv("ENABLE_TTS", "true").lower()
    == "true"
)

TTS_DRIVER = os.getenv(
    "TTS_DRIVER", "sapi5"
)

TTS_VOICE_ID = os.getenv(
    "TTS_VOICE_ID", "default"
)

TTS_RATE = int(
    os.getenv("TTS_RATE", "170")
)

TTS_VOLUME = float(
    os.getenv("TTS_VOLUME", "1.0")
)

TTS_MAX_CHARACTERS = int(
    os.getenv("TTS_MAX_CHARACTERS", "5000")
)

TTS_AUTO_SPEAK = (
    os.getenv("TTS_AUTO_SPEAK", "true").lower()
    == "true"
)

TTS_SPEAK_WELCOME = (
    os.getenv(
        "TTS_SPEAK_WELCOME", "true"
    ).lower() == "true"
)

TTS_SPEAK_COMPLETION = (
    os.getenv(
        "TTS_SPEAK_COMPLETION", "true"
    ).lower() == "true"
)

SAVE_GENERATED_AUDIO = (
    os.getenv(
        "SAVE_GENERATED_AUDIO", "false"
    ).lower() == "true"
)

TTS_PLAYBACK_DEVICE = os.getenv(
    "TTS_PLAYBACK_DEVICE", "default"
)

GENERATED_AUDIO_DIR = (
    STORAGE_DIR / "generated_audio"
)

GENERATED_AUDIO_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# Complete Voice Pipeline - Step 16
# ==========================================

AUTO_VOICE_MODE = (
    os.getenv("AUTO_VOICE_MODE", "true").lower()
    == "true"
)

VAD_THRESHOLD = float(
    os.getenv("VAD_THRESHOLD", "0.012")
)

VAD_FRAME_MS = int(
    os.getenv("VAD_FRAME_MS", "30")
)

VAD_START_SECONDS = float(
    os.getenv("VAD_START_SECONDS", "0.15")
)

VAD_SILENCE_SECONDS = float(
    os.getenv("VAD_SILENCE_SECONDS", "2.0")
)

VAD_MIN_SPEECH_SECONDS = float(
    os.getenv("VAD_MIN_SPEECH_SECONDS", "0.5")
)

VAD_WAIT_TIMEOUT = float(
    os.getenv("VAD_WAIT_TIMEOUT", "15")
)

VAD_MAX_RECORD_SECONDS = float(
    os.getenv("VAD_MAX_RECORD_SECONDS", "90")
)

VAD_PRE_ROLL_SECONDS = float(
    os.getenv("VAD_PRE_ROLL_SECONDS", "0.3")
)

VOICE_MAX_RETRIES = int(
    os.getenv("VOICE_MAX_RETRIES", "2")
)

VOICE_CONFIRM_TRANSCRIPT = (
    os.getenv(
        "VOICE_CONFIRM_TRANSCRIPT", "true"
    ).lower() == "true"
)

VOICE_SAVE_RECORDINGS = (
    os.getenv(
        "VOICE_SAVE_RECORDINGS", "false"
    ).lower() == "true"
)

VOICE_LANGUAGE = os.getenv(
    "VOICE_LANGUAGE", "en"
)

VOICE_PLAYBACK_SETTLE_SECONDS = float(
    os.getenv(
        "VOICE_PLAYBACK_SETTLE_SECONDS", "0.4"
    )
)

# ==========================================
# Interview Report Generation - Step 17
# ==========================================

ENABLE_AI_FEEDBACK = (
    os.getenv(
        "ENABLE_AI_FEEDBACK", "true"
    ).lower() == "true"
)

REPORT_LEARNING_WEEKS = int(
    os.getenv("REPORT_LEARNING_WEEKS", "4")
)

REPORT_MAX_CONTEXT_CHARACTERS = int(
    os.getenv(
        "REPORT_MAX_CONTEXT_CHARACTERS",
        "35000"
    )
)

REPORT_INCLUDE_ANSWERS = (
    os.getenv(
        "REPORT_INCLUDE_ANSWERS", "true"
    ).lower() == "true"
)

REPORT_INCLUDE_VOICE_STATISTICS = (
    os.getenv(
        "REPORT_INCLUDE_VOICE_STATISTICS",
        "true"
    ).lower() == "true"
)

REPORT_ORGANIZATION_NAME = os.getenv(
    "REPORT_ORGANIZATION_NAME",
    "Advanced AI Interview Agent"
)

REPORTS_DIR = STORAGE_DIR / "reports"

REPORTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# REST API Configuration
# ==========================================

API_HOST = os.getenv("API_HOST", "127.0.0.1")

API_PORT = int(os.getenv("API_PORT", "8000"))

API_CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "API_CORS_ORIGINS",
        "http://localhost:3000,http://localhost:5173,"
        "http://127.0.0.1:3000,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

UPLOADS_DIR = STORAGE_DIR / "uploads"

UPLOADS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

MAX_AUDIO_UPLOAD_MB = int(
    os.getenv("MAX_AUDIO_UPLOAD_MB", "25")
)

ALLOWED_AUDIO_EXTENSIONS = (
    ".wav",
    ".mp3",
    ".m4a",
    ".ogg",
    ".webm",
    ".flac"
)