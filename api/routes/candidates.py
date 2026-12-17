import json
import shutil
import time

from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, UploadFile

from config import (
    ALLOWED_FILE_EXTENSIONS,
    EXTRACTED_PROFILES_DIR,
    MAX_DOCUMENT_CHARACTERS,
    MAX_FILE_SIZE_MB,
    UPLOADS_DIR
)

from api.access import owned_sessions, require_session
from api.auth import CurrentUser
from api.container import container
from api.uploads import save_upload

from services import auth_service
from services.interview_service import InterviewService


router = APIRouter(prefix="/api/candidates", tags=["Candidates"])


def read_json(path):

    try:

        return json.loads(path.read_text(encoding="utf-8"))

    except (OSError, ValueError):

        return None


def session_summary(session_id: str) -> dict:

    directory = EXTRACTED_PROFILES_DIR / session_id

    metadata = read_json(directory / "metadata.json") or {}

    candidate = read_json(directory / "candidate_profile.json") or {}

    job = read_json(directory / "job_requirements.json") or {}

    skill_match = read_json(directory / "skill_match.json") or {}

    return {

        "session_id": session_id,

        "candidate_name": candidate.get("name"),

        "candidate_title": candidate.get("job_title"),

        "job_title": job.get("job_title"),

        "company": job.get("company"),

        "experience_years": candidate.get("experience_years"),

        "technical_skills": candidate.get("technical_skills", [])[:12],

        "required_skill_coverage": skill_match.get("required_skill_coverage"),

        "status": metadata.get(
            "status", "ready" if candidate and job else "incomplete"
        ),

        "resume_file_name": metadata.get("resume_file_name"),

        "jd_file_name": metadata.get("jd_file_name"),

        "created_at": metadata.get("created_at"),

        "interview_plans": InterviewService.list_plans(session_id)
    }


# ==========================================
# Upload Resume and Job Description
# ==========================================

@router.post(
    "/upload",
    status_code=201,
    summary="Upload resume and JD to create a candidate session"
)
def upload_candidate(
    resume: UploadFile = File(..., description="Resume (.pdf, .docx or .txt)"),
    job_description: UploadFile | None = File(
        default=None, description="Job description file"
    ),
    job_description_text: str | None = Form(
        default=None, description="Job description as plain text"
    ),
    user: dict = CurrentUser
):

    has_jd_file = (
        job_description is not None and bool(job_description.filename)
    )

    jd_text = (job_description_text or "").strip()

    if has_jd_file == bool(jd_text):

        raise ValueError(
            "Provide exactly one of job_description "
            "(file) or job_description_text."
        )

    if len(jd_text) > MAX_DOCUMENT_CHARACTERS:

        raise ValueError("Job description text is too long.")

    upload_dir = UPLOADS_DIR / str(uuid4())

    try:

        resume_path = save_upload(
            resume,
            upload_dir / "resume",
            ALLOWED_FILE_EXTENSIONS,
            MAX_FILE_SIZE_MB,
            "resume.txt"
        )

        if has_jd_file:

            jd_path = save_upload(
                job_description,
                upload_dir / "job_description",
                ALLOWED_FILE_EXTENSIONS,
                MAX_FILE_SIZE_MB,
                "job_description.txt"
            )

        else:

            jd_path = upload_dir / "job_description" / "job_description.txt"

            jd_path.parent.mkdir(parents=True, exist_ok=True)

            jd_path.write_text(jd_text, encoding="utf-8")

        service = container.get_candidate_service()

        started = time.perf_counter()

        # Vector index writes are serialized.

        with container.index_lock:

            result = service.create_session(resume_path, jd_path)

        auth_service.assign_session(result["session_id"], user["user_id"])

    except Exception:

        shutil.rmtree(upload_dir, ignore_errors=True)

        raise

    result["processing_seconds"] = round(time.perf_counter() - started, 2)

    result["candidate"] = session_summary(result["session_id"])

    return result


# ==========================================
# List Candidate Sessions
# ==========================================

@router.get("", summary="List your candidate sessions")
def list_candidates(status: str | None = None, user: dict = CurrentUser):

    sessions = []

    for session_id in owned_sessions(user):

        if not (EXTRACTED_PROFILES_DIR / session_id).is_dir():

            continue

        summary = session_summary(session_id)

        if status and summary["status"] != status:

            continue

        sessions.append(summary)

    sessions.sort(key=lambda item: item["created_at"] or "", reverse=True)

    return {"total": len(sessions), "candidates": sessions}


# ==========================================
# Candidate Session Details
# ==========================================

@router.get(
    "/{session_id}",
    summary="Candidate profile, JD requirements and skill match"
)
def get_candidate(session_id: UUID, user: dict = CurrentUser):

    session_id = require_session(user, session_id)

    candidate, job = InterviewService.load_session(session_id)

    directory = EXTRACTED_PROFILES_DIR / session_id

    return {

        "session_id": session_id,

        "metadata": read_json(directory / "metadata.json"),

        "candidate_profile": candidate.model_dump(mode="json"),

        "job_requirements": job.model_dump(mode="json"),

        "skill_match": read_json(directory / "skill_match.json"),

        "interview_plans": InterviewService.list_plans(session_id)
    }
