import logging
import shutil
import threading
import time

from uuid import UUID, uuid4

import numpy as np

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile
)
from fastapi.responses import FileResponse

from config import (
    ENABLE_TTS,
    INTERVIEW_LANGUAGES,
    ALLOWED_AUDIO_EXTENSIONS,
    MAX_AUDIO_UPLOAD_MB,
    MIN_TRANSCRIPT_CHARACTERS,
    RECORDINGS_DIR,
    SAMPLE_RATE,
    UPLOADS_DIR,
    VOICE_SAVE_RECORDINGS
)

from api.access import owned_sessions, require_execution, require_session
from api.auth import CurrentUser
from api.container import container
from api.schemas import (
    AnswerRequest,
    InterviewPlanRequest,
    ResumeInterviewRequest,
    StartInterviewRequest
)
from api.uploads import save_upload

from database.repository import InterviewRepository

from schemas.interview import InterviewPlan, InterviewSettings

from services.interview_service import InterviewService


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/interviews", tags=["Interviews"])

# Whisper inference is CPU/GPU heavy; run one at a time.

_stt_lock = threading.Lock()


# ==========================================
# Helpers
# ==========================================

def plan_summary(plan: InterviewPlan, include_rubric: bool = False) -> dict:

    questions = []

    for question in plan.questions:

        item = {
            "question_id": question.question_id,
            "sequence": question.sequence,
            "question_type": question.question_type,
            "difficulty": question.difficulty,
            "topic": question.topic,
            "question": question.question,
            "estimated_minutes": question.estimated_minutes,
            "max_followups": question.max_followups
        }

        # Rubrics are interviewer-only data.

        if include_rubric:

            item["expected_keywords"] = question.expected_keywords

            item["evaluation_criteria"] = question.evaluation_criteria

        questions.append(item)

    return {
        "interview_id": plan.interview_id,
        "session_id": plan.session_id,
        "candidate_name": plan.candidate_name,
        "job_title": plan.job_title,
        "settings": plan.settings.model_dump(mode="json"),
        "strategy": plan.strategy.model_dump(mode="json"),
        "questions": questions,
        "source_count": len(plan.sources),
        "created_at": plan.created_at.isoformat()
    }


def public_status(runner, execution_id: str) -> dict:

    """Runner status plus details the live interview UI needs."""

    result = runner.get_public_status(execution_id)

    state = runner.get_state(execution_id)

    result.update({
        "interview_id": state["interview_id"],
        "session_id": state["session_id"],
        "candidate_name": state.get("candidate_name"),
        "job_title": state.get("job_title"),
        "difficulty": state.get("difficulty"),
        "duration_minutes": state.get("duration_minutes"),
        "language": state.get("language"),
        "started_at": state.get("started_at"),
        "completed_at": state.get("completed_at"),
        "resumable": (
            state["status"] == "in_progress"
            and runner.is_waiting_for_answer(execution_id)
        )
    })

    return result


def prefetch_question_audio(runner, execution_id: str):

    """Synthesize the current and next question in the background."""

    if not ENABLE_TTS:

        return

    try:

        state = runner.get_state(execution_id)

        if state["status"] != "in_progress":

            return

        texts = []

        current = state.get("current_question")

        if current:

            texts.append(current["question"])

        questions = state.get("questions") or []

        following = state.get("current_question_index", 0) + 1

        if following < len(questions):

            texts.append(questions[following]["question"])

        if texts:

            container.get_speech().prefetch(texts)

    except Exception as error:

        logger.debug("Question audio prefetch skipped: %s", error)


def decode_compressed_audio(path) -> np.ndarray:

    """Decode webm, m4a, ogg, ... to mono float32 at SAMPLE_RATE."""

    # PyAV is used directly: faster-whisper's decode_audio passes
    # arguments that newer PyAV releases no longer accept.

    import av

    chunks = []

    with av.open(str(path)) as source:

        resampler = av.AudioResampler(
            format="flt", layout="mono", rate=SAMPLE_RATE
        )

        for frame in source.decode(audio=0):

            frame.pts = None

            for part in resampler.resample(frame):

                chunks.append(part.to_ndarray().reshape(-1))

        for part in resampler.resample(None):

            chunks.append(part.to_ndarray().reshape(-1))

    if not chunks:

        return np.zeros(0, dtype=np.float32)

    return np.concatenate(chunks).astype(np.float32)


def load_audio(path) -> tuple[np.ndarray, int]:

    import soundfile as sf

    try:

        audio, rate = sf.read(str(path), dtype="float32", always_2d=False)

        return audio, int(rate)

    except sf.SoundFileError:

        pass

    try:

        audio = decode_compressed_audio(path)

    except Exception as error:

        logger.warning("Audio decoding failed: %s", error)

        raise ValueError(
            "The audio could not be read. Please record again."
        ) from error

    if audio.size == 0:

        raise ValueError("The recording is empty. Please record again.")

    return audio, SAMPLE_RATE


def voice_context(runner, execution_id: str, question_id: str) -> tuple[dict, str | None]:

    state = runner.get_state(execution_id)

    if state["status"] != "in_progress":

        raise ValueError("Interview is not active.")

    question = state["current_question"]

    if question is None:

        raise ValueError("Interview has no current question.")

    if question["question_id"] != question_id:
        raise ValueError("Response does not match current question.")

    language = INTERVIEW_LANGUAGES.get(str(state.get("language", "")).title())
    return question, language


def save_voice_turn(record):

    repository = None

    try:

        from database.voice_repository import VoiceRepository

        repository = VoiceRepository()

        repository.save_turn(record)

    except Exception as error:

        logger.warning("Voice turn not saved: %s", type(error).__name__)

    finally:

        if repository is not None:

            repository.close()


def find_voice_turn(
    execution_id: str,
    question_id: str,
    turn_id: str
) -> dict | None:

    repository = None

    try:

        from database.voice_repository import VoiceRepository

        repository = VoiceRepository()

        for turn in repository.get_history(execution_id):

            if (
                turn["turn_id"] == turn_id
                and turn["question_id"] == question_id
                and turn["input_mode"] == "voice"
            ):
                return turn

    except Exception as error:

        logger.warning("Voice turn lookup failed: %s", type(error).__name__)

    finally:

        if repository is not None:

            repository.close()

    return None


def find_question_text(runner, execution: dict, question_id: str) -> str:

    execution_id = execution["execution_id"]

    if runner.has_checkpoint(execution_id):

        state = runner.get_state(execution_id)

        question = state.get("current_question")

        if question and question["question_id"] == question_id:

            return question["question"]

        answers = state.get("answers", [])

    else:

        answers = execution.get("answers", [])

    for answer in answers:

        if answer.get("question_id") == question_id:

            return answer["question"]

    plan = InterviewService.load_plan(
        execution["session_id"], execution["interview_id"]
    )

    for question in plan.questions:

        if question.question_id == question_id:

            return question.question

    raise FileNotFoundError("Question not found.")


# ==========================================
# Generate Interview Plan
# ==========================================

@router.post(
    "/plan",
    status_code=201,
    summary="Generate personalized interview questions"
)
def create_plan(
    request: InterviewPlanRequest,
    include_rubric: bool = Query(
        default=False, description="Include expected keywords and criteria"
    ),
    user: dict = CurrentUser
):

    session_id = require_session(user, request.session_id)

    settings = InterviewSettings(
        difficulty=request.difficulty,
        duration_minutes=request.duration_minutes,
        total_questions=request.total_questions,
        max_followups=request.max_followups,
        language=request.language
    )

    service = container.get_interview_service()

    started = time.perf_counter()

    plan = service.create_interview(session_id, settings)

    # Always keep the plan on disk for start/evaluation.

    InterviewService.save_plan(plan)

    try:

        from services.database_sync_service import DatabaseSyncService

        DatabaseSyncService().sync_candidate(plan.session_id)

        InterviewRepository().save_plan(plan)

    except Exception as error:

        logger.warning("Plan database sync failed: %s", error)

    result = plan_summary(plan, include_rubric)

    result["processing_seconds"] = round(time.perf_counter() - started, 2)

    return result


@router.get("/plans", summary="List interview plans for a candidate session")
def list_plans(session_id: UUID, user: dict = CurrentUser):

    session_id = require_session(user, session_id)

    plans = []

    for interview_id in InterviewService.list_plans(session_id):

        try:

            plan = InterviewService.load_plan(session_id, interview_id)

        except Exception:

            continue

        plans.append({
            "interview_id": plan.interview_id,
            "job_title": plan.job_title,
            "difficulty": plan.settings.difficulty,
            "total_questions": plan.settings.total_questions,
            "duration_minutes": plan.settings.duration_minutes,
            "max_followups": plan.settings.max_followups,
            "language": plan.settings.language,
            "created_at": plan.created_at.isoformat()
        })

    plans.sort(key=lambda item: item["created_at"], reverse=True)

    return {"session_id": session_id, "plans": plans}


@router.get(
    "/plans/{session_id}/{interview_id}",
    summary="Get an interview plan"
)
def get_plan(
    session_id: UUID,
    interview_id: UUID,
    include_rubric: bool = False,
    user: dict = CurrentUser
):

    session_id = require_session(user, session_id)

    plan = InterviewService.load_plan(session_id, str(interview_id))

    return plan_summary(plan, include_rubric)


# ==========================================
# Start Interview
# ==========================================

@router.post("/start", status_code=201, summary="Start an interview from a plan")
def start_interview(request: StartInterviewRequest, user: dict = CurrentUser):

    session_id = require_session(user, request.session_id)

    plan = InterviewService.load_plan(session_id, request.interview_id)

    runner = container.get_runner()

    result = runner.start_interview(plan)

    prefetch_question_audio(runner, result["execution_id"])

    return public_status(runner, result["execution_id"])


# ==========================================
# Submit Text Answer
# ==========================================

@router.post("/answer", summary="Submit a text answer, skip or cancel")
def submit_answer(request: AnswerRequest, user: dict = CurrentUser):

    from schemas.voice_pipeline import VoiceLatency, VoiceTurnRecord

    execution_id = require_execution(user, request.execution_id)["execution_id"]

    runner = container.get_runner()

    try:

        question_kind = (
            runner.get_state(execution_id)["current_question"] or {}
        ).get("question_kind", "main")

    except Exception:

        question_kind = "main"

    started = time.perf_counter()

    runner.submit_response(
        execution_id=execution_id,
        question_id=request.question_id,
        action=request.action,
        answer=request.answer
    )

    if request.action != "cancel":

        elapsed = round(time.perf_counter() - started, 3)

        voice_turn = (
            find_voice_turn(
                execution_id, request.question_id, request.voice_turn_id
            )
            if request.voice_turn_id and request.action == "answer"
            else None
        )

        if voice_turn is not None:

            # Reviewed voice transcript: complete the original turn.

            latency = dict(voice_turn["latency"])

            latency["agent_seconds"] = elapsed

            latency["total_seconds"] = round(
                latency.get("total_seconds", 0) + elapsed, 3
            )

            save_voice_turn(
                VoiceTurnRecord(
                    turn_id=voice_turn["turn_id"],
                    execution_id=execution_id,
                    question_id=request.question_id,
                    question_kind=question_kind,
                    input_mode="voice",
                    status="submitted",
                    audio_path=voice_turn["audio_path"],
                    audio_duration=voice_turn["audio_duration"],
                    original_transcript=voice_turn.get("original_transcript"),
                    confirmed_transcript=request.answer,
                    latency=VoiceLatency(**latency)
                )
            )

        else:

            save_voice_turn(
                VoiceTurnRecord(
                    execution_id=execution_id,
                    question_id=request.question_id,
                    question_kind=question_kind,
                    input_mode="text",
                    status="submitted",
                    latency=VoiceLatency(
                        agent_seconds=elapsed,
                        total_seconds=elapsed
                    )
                )
            )

    prefetch_question_audio(runner, execution_id)

    return public_status(runner, execution_id)


# ==========================================
# Submit Voice Answer
# ==========================================

@router.post("/voice-segment", summary="Transcribe live microphone samples without saving a turn")
def transcribe_segment(
    execution_id: UUID = Form(...),
    question_id: str = Form(..., min_length=1),
    rate: int = Form(...),
    audio: UploadFile = File(...),
    user: dict = CurrentUser,
):
    from audio.preprocessing import AudioPreprocessor

    execution_id = require_execution(user, execution_id)["execution_id"]
    runner = container.get_runner()
    question, language = voice_context(runner, execution_id, question_id)
    if rate not in (8000, 16000, 22050, 24000, 32000, 44100, 48000, 88200, 96000, 192000):
        raise ValueError("Unsupported microphone rate.")

    # Allow a continuous phrase to fit in one Whisper window.
    limit = 25 * rate * 4
    data = audio.file.read(limit + 1)
    if not data or len(data) > limit or len(data) % 4:
        raise ValueError("Invalid microphone segment.")
    samples = np.frombuffer(data, dtype="<f4")
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) > 4:
        raise ValueError("Invalid microphone samples.")
    processed, metadata = AudioPreprocessor().process(samples, rate, device_id=-1)
    if metadata.is_silent:
        return {"transcript": ""}

    with _stt_lock:
        result = container.get_whisper().transcribe(
            processed, metadata, language=language, question=question["question"]
        )
    return {"transcript": result.text.strip()}


@router.post(
    "/voice-answer",
    summary="Transcribe an audio answer and optionally submit it"
)
def submit_voice_answer(
    execution_id: UUID = Form(...),
    question_id: str = Form(..., min_length=1),
    audio: UploadFile = File(
        ..., description="Audio answer (.wav, .mp3, .m4a, .ogg, .webm, .flac)"
    ),
    submit: bool = Form(
        default=True,
        description=(
            "False returns the transcript only so the candidate can "
            "review or edit it, then send it to /answer."
        )
    ),
    user: dict = CurrentUser
):

    from audio.preprocessing import AudioPreprocessor
    from schemas.voice_pipeline import VoiceLatency, VoiceTurnRecord

    execution_id = require_execution(user, execution_id)["execution_id"]

    runner = container.get_runner()

    # Fail fast before expensive transcription.

    question, language = voice_context(runner, execution_id, question_id)

    total_started = time.perf_counter()

    upload_dir = UPLOADS_DIR / "audio" / str(uuid4())

    audio_path = save_upload(
        audio,
        upload_dir,
        ALLOWED_AUDIO_EXTENSIONS,
        MAX_AUDIO_UPLOAD_MB,
        "answer.webm"
    )

    saved_audio = None

    try:

        samples, rate = load_audio(audio_path)

        processed, metadata = AudioPreprocessor().process(
            samples, rate, device_id=-1
        )

        if metadata.is_silent:

            raise ValueError(
                "The recording is too quiet. Check your microphone "
                "and record again."
            )

        whisper = container.get_whisper()

        with _stt_lock:

            transcription = whisper.transcribe(
                processed, metadata, language=language, question=question["question"]
            )

        transcript = transcription.text.strip()

        if len(transcript) < MIN_TRANSCRIPT_CHARACTERS:

            raise ValueError("No speech detected. Please record again.")

        if VOICE_SAVE_RECORDINGS:

            target = (
                RECORDINGS_DIR
                / execution_id
                / f"{metadata.recording_id}{audio_path.suffix}"
            )

            target.parent.mkdir(parents=True, exist_ok=True)

            shutil.move(str(audio_path), target)

            saved_audio = str(target)

    finally:

        shutil.rmtree(upload_dir, ignore_errors=True)

    response = {
        "execution_id": execution_id,
        "question_id": question_id,
        "transcript": transcript,
        "transcription": {
            "language": transcription.language,
            "language_probability": transcription.language_probability,
            "duration_seconds": transcription.duration_seconds,
            "processing_seconds": transcription.processing_seconds,
            "model": transcription.model_name
        },
        "submitted": False,
        "interview": None
    }

    agent_seconds = 0.0

    if submit:

        agent_started = time.perf_counter()

        runner.submit_response(
            execution_id=execution_id,
            question_id=question_id,
            action="answer",
            answer=transcript
        )

        agent_seconds = time.perf_counter() - agent_started

        response["submitted"] = True

        prefetch_question_audio(runner, execution_id)

        response["interview"] = public_status(runner, execution_id)

    turn = VoiceTurnRecord(
            execution_id=execution_id,
            question_id=question_id,
            question_kind=question.get("question_kind", "main"),
            input_mode="voice",
            status="submitted" if submit else "transcribed",
            audio_path=saved_audio,
            audio_duration=metadata.duration_seconds,
            original_transcript=transcript,
            confirmed_transcript=transcript if submit else None,
            latency=VoiceLatency(
                stt_seconds=transcription.processing_seconds,
                agent_seconds=round(agent_seconds, 3),
                total_seconds=round(time.perf_counter() - total_started, 3)
            )
        )

    save_voice_turn(turn)

    response["turn_id"] = turn.turn_id

    return response


# ==========================================
# Question Audio (Text-to-Speech)
# ==========================================

@router.get(
    "/question-audio",
    summary="Spoken audio (WAV) of an interview question",
    response_class=FileResponse
)
def question_audio(
    execution_id: UUID,
    question_id: str = Query(..., min_length=1),
    voice_id: str | None = Query(default=None, max_length=300),
    rate: int | None = Query(default=None, ge=80, le=300),
    user: dict = CurrentUser
):

    execution = require_execution(user, execution_id)

    runner = container.get_runner()

    text = find_question_text(runner, execution, question_id)

    try:

        path = container.get_speech().synthesize(text, voice_id, rate)

    except TimeoutError:

        raise HTTPException(
            status_code=503,
            detail="Question audio is not available right now."
        )

    return FileResponse(
        path,
        media_type="audio/wav",
        headers={"Cache-Control": "private, max-age=3600"}
    )


# ==========================================
# Interview Status
# ==========================================

@router.get("/status", summary="Interview state and progress")
def get_status(execution_id: UUID, user: dict = CurrentUser):

    data = require_execution(user, execution_id)

    execution_id = data["execution_id"]

    runner = container.get_runner()

    if runner.has_checkpoint(execution_id):

        return public_status(runner, execution_id)

    # No live checkpoint: fall back to the saved record.

    return {
        "execution_id": execution_id,
        "interview_id": data["interview_id"],
        "session_id": data["session_id"],
        "status": data["status"],
        "current_question": None,
        "progress": data.get("progress"),
        "total_followups": data.get("total_followups", 0),
        "started_at": data.get("started_at"),
        "completed_at": data.get("completed_at"),
        "resumable": False
    }


# ==========================================
# Resume Interview
# ==========================================

@router.post("/resume", summary="Resume an unfinished interview")
def resume_interview(request: ResumeInterviewRequest, user: dict = CurrentUser):

    execution_id = require_execution(user, request.execution_id)["execution_id"]

    runner = container.get_runner()

    runner.resume_interview(execution_id)

    prefetch_question_audio(runner, execution_id)

    return public_status(runner, execution_id)


# ==========================================
# Interview History
# ==========================================

@router.get("", summary="List your interviews")
def list_interviews(
    status: str | None = Query(
        default=None, description="created, in_progress, completed or cancelled"
    ),
    resumable_only: bool = False,
    user: dict = CurrentUser
):

    records = container.get_insights().list_interviews(
        owned_sessions(user),
        status="in_progress" if resumable_only else status
    )

    if resumable_only:

        runner = container.get_runner()

        records = [
            item for item in records
            if runner.has_checkpoint(item["execution_id"])
        ]

    return {"total": len(records), "interviews": records}


@router.get(
    "/{execution_id}/transcript",
    summary="Question and answer transcript"
)
def get_transcript(execution_id: UUID, user: dict = CurrentUser):

    data = require_execution(user, execution_id)

    execution_id = data["execution_id"]

    runner = container.get_runner()

    if runner.has_checkpoint(execution_id):

        data = runner.build_session_data(execution_id)

    return {
        "execution_id": execution_id,
        "status": data["status"],
        "answers": [
            {
                "answer_id": item.get("answer_id"),
                "question_id": item.get("question_id"),
                "main_question_id": item.get("main_question_id"),
                "sequence": item.get("sequence"),
                "question_kind": item.get("question_kind"),
                "followup_number": item.get("followup_number", 0),
                "question": item.get("question"),
                "answer": item.get("answer"),
                "status": item.get("status"),
                "recorded_at": item.get("recorded_at")
            }
            for item in data.get("answers", [])
        ]
    }
