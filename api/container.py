"""
Application service container.

Heavy resources (LLM client, embedding model, local
Qdrant database, Whisper model, LangGraph checkpointer)
are created lazily, once, and shared by all requests.

Local Qdrant storage allows only one client per
process, so the vector store must be a singleton.
"""

import logging
import threading

from contextlib import ExitStack

from config import (
    ENABLE_AI_FEEDBACK,
    ENABLE_EVALUATION_RAG,
    ENABLE_FOLLOWUP_RAG,
    ENABLE_TTS,
    WARM_UP_MODELS
)


logger = logging.getLogger(__name__)


class ServiceUnavailableError(RuntimeError):

    """A required backend service could not start."""


class AppContainer:

    def __init__(self):

        self._lock = threading.RLock()

        self._exit_stack = ExitStack()

        # Serializes vector index writes.

        self.index_lock = threading.Lock()

        self._llm = None
        self._embeddings = None
        self._vector_store = None
        self._rag_service = None
        self._rag_failed = False
        self._runner = None
        self._candidate_service = None
        self._interview_service = None
        self._evaluation_runner = None
        self._report_service = None
        self._whisper = None
        self._speech = None
        self._insights = None

    # ======================================
    # Lifecycle
    # ======================================

    def startup(self):

        from database.connection import (
            initialize_database
        )

        initialize_database()

        if WARM_UP_MODELS:

            threading.Thread(
                target=self.warm_up,
                name="warm-up",
                daemon=True
            ).start()

    def warm_up(self):

        """Load the heavy models now instead of during the first interview."""

        import time

        steps = [
            ("interview runner and retrieval", self.get_runner),
            ("speech recognition", self.get_whisper),
        ]

        if ENABLE_TTS:

            steps.append(
                ("text-to-speech", lambda: self.get_speech().list_voices())
            )

        for name, step in steps:

            started = time.perf_counter()

            try:

                step()

                logger.info(
                    "Warm-up: %s ready in %.1f s.",
                    name,
                    time.perf_counter() - started
                )

            except ServiceUnavailableError as error:

                logger.warning("Warm-up skipped %s: %s", name, error)

            except Exception as error:

                logger.warning(
                    "Warm-up of %s failed: %s: %s",
                    name,
                    type(error).__name__,
                    error
                )

    def shutdown(self):

        with self._lock:

            for name, resource in (
                ("speech", self._speech),
                ("report service", self._report_service),
                ("whisper", self._whisper),
                ("vector store", self._vector_store),
                ("llm", self._llm)
            ):

                if resource is None:

                    continue

                try:

                    resource.close()

                except Exception as error:

                    logger.warning(
                        "Failed to close %s: %s",
                        name,
                        error
                    )

            # Closes the checkpoint database.

            self._exit_stack.close()

            self._exit_stack = ExitStack()

            # Allow a clean restart in the same process.

            self._llm = None
            self._embeddings = None
            self._vector_store = None
            self._rag_service = None
            self._rag_failed = False
            self._runner = None
            self._candidate_service = None
            self._interview_service = None
            self._evaluation_runner = None
            self._report_service = None
            self._whisper = None
            self._speech = None
            self._insights = None

    # ======================================
    # LLM
    # ======================================

    def get_llm(self):

        with self._lock:

            if self._llm is None:

                from llm import LLMService

                try:

                    self._llm = LLMService()

                except ValueError as error:

                    raise ServiceUnavailableError(
                        f"LLM unavailable: {error} "
                        "Set OPENAI_API_KEY in .env."
                    ) from error

            return self._llm

    def llm_available(self) -> bool:

        try:

            self.get_llm()

            return True

        except ServiceUnavailableError:

            return False

    # ======================================
    # Vector Store and RAG
    # ======================================

    def get_vector_store(self):

        with self._lock:

            if self._vector_store is None:

                from rag.embeddings import EmbeddingService
                from rag.vector_store import VectorStore

                try:

                    if self._embeddings is None:

                        self._embeddings = EmbeddingService()

                    store = VectorStore(self._embeddings)

                    try:

                        store.check_connection()

                        store.initialize_collections()

                    except Exception:

                        store.close()

                        raise

                    self._vector_store = store

                except Exception as error:

                    raise ServiceUnavailableError(
                        "Vector database unavailable: "
                        f"{type(error).__name__}: {error}"
                    ) from error

            return self._vector_store

    def get_rag_service(self, required: bool = False):

        with self._lock:

            if self._rag_service is None:

                if self._rag_failed and not required:

                    return None

                try:

                    from rag.rag_service import RAGService

                    store = self.get_vector_store()

                    self._rag_service = RAGService(

                        llm=self.get_llm(),

                        embeddings=self._embeddings,

                        vector_store=store
                    )

                    self._rag_failed = False

                except ServiceUnavailableError:

                    self._rag_failed = True

                    if required:

                        raise

                    logger.warning(
                        "RAG unavailable; continuing "
                        "without retrieval."
                    )

                    return None

            return self._rag_service

    # ======================================
    # Candidate Sessions
    # ======================================

    def get_candidate_service(self):

        with self._lock:

            if self._candidate_service is None:

                from services.candidate_session_service import (
                    CandidateSessionService
                )

                self._candidate_service = (
                    CandidateSessionService(

                        llm=self.get_llm(),

                        vector_store=self.get_vector_store()
                    )
                )

            return self._candidate_service

    # ======================================
    # Interview Planning
    # ======================================

    def get_interview_service(self):

        with self._lock:

            if self._interview_service is None:

                from services.interview_service import (
                    InterviewService
                )

                # Question generation depends on RAG.

                self._interview_service = InterviewService(

                    llm=self.get_llm(),

                    rag_service=self.get_rag_service(
                        required=True
                    )
                )

            return self._interview_service

    # ======================================
    # Interview Execution
    # ======================================

    def get_runner(self):

        with self._lock:

            if self._runner is None:

                from agents.followup_agent import FollowupAgent
                from memory.checkpoint_manager import (
                    create_checkpointer
                )
                from services.persistent_runner import (
                    PersistentInterviewRunner
                )

                llm = self.get_llm()

                rag_service = (
                    self.get_rag_service()
                    if ENABLE_FOLLOWUP_RAG
                    else None
                )

                followup_agent = FollowupAgent(

                    llm=llm,

                    rag_service=rag_service
                )

                checkpointer = self._exit_stack.enter_context(
                    create_checkpointer()
                )

                runner = PersistentInterviewRunner(

                    followup_agent,

                    checkpointer
                )

                try:

                    recovered = runner.recover_checkpoints()

                    logger.info(
                        "Recovered %s interview checkpoints.",
                        recovered
                    )

                except Exception as error:

                    logger.warning(
                        "Checkpoint recovery failed: %s",
                        error
                    )

                self._runner = runner

            return self._runner

    # ======================================
    # Evaluation
    # ======================================

    def get_evaluation_runner(self):

        with self._lock:

            if self._evaluation_runner is None:

                from services.evaluation_runner import (
                    EvaluationRunner
                )

                rag_service = (
                    self.get_rag_service()
                    if ENABLE_EVALUATION_RAG
                    else None
                )

                self._evaluation_runner = EvaluationRunner(

                    llm=self.get_llm(),

                    rag_service=rag_service
                )

            return self._evaluation_runner

    # ======================================
    # Reports
    # ======================================

    def get_report_service(self):

        with self._lock:

            if self._report_service is None:

                from services.report_service import (
                    ReportService
                )

                llm = None

                # Reports still work without OpenAI
                # using rule-based feedback.

                if ENABLE_AI_FEEDBACK:

                    try:

                        llm = self.get_llm()

                    except ServiceUnavailableError:

                        logger.warning(
                            "AI feedback unavailable; "
                            "using rule-based feedback."
                        )

                self._report_service = ReportService(llm)

            return self._report_service

    # ======================================
    # Speech-to-Text
    # ======================================

    def get_whisper(self):

        with self._lock:

            if self._whisper is None:

                from stt.whisper_service import WhisperService

                whisper = WhisperService()

                try:

                    whisper.load_model()

                except Exception as error:

                    logger.exception(
                        "Whisper model failed to load."
                    )

                    raise ServiceUnavailableError(
                        "Speech-to-text unavailable: "
                        f"{type(error).__name__}: {error}"
                    ) from error

                self._whisper = whisper

            return self._whisper

    # ======================================
    # Text-to-Speech
    # ======================================

    def get_speech(self):

        from config import ENABLE_TTS

        if not ENABLE_TTS:

            raise ServiceUnavailableError(
                "Text-to-speech is disabled (ENABLE_TTS=false)."
            )

        with self._lock:

            if self._speech is None:

                from services.speech_service import (
                    SpeechSynthesisService
                )

                self._speech = SpeechSynthesisService()

            return self._speech

    # ======================================
    # History and Dashboard
    # ======================================

    def get_insights(self):

        with self._lock:

            if self._insights is None:

                from database.report_repository import (
                    ReportRepository
                )
                from services.insights_service import InsightsService

                self._insights = InsightsService(ReportRepository())

            return self._insights


container = AppContainer()
