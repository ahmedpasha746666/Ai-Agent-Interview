import json
import shutil
import time

from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    File,
    Form,
    UploadFile
)

from config import (
    ALLOWED_FILE_EXTENSIONS,
    EXTRACTED_PROFILES_DIR,
    MAX_DOCUMENT_CHARACTERS,
    MAX_FILE_SIZE_MB,
    UPLOADS_DIR
)

from api.container import container
from api.uploads import save_upload

from services.interview_service import InterviewService


router = APIRouter(
    prefix="/api/candidates",
    tags=["Candidates"]
)


def read_json(path):

    try:

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    except (OSError, ValueError):

        return None


# ==========================================
# Upload Resume and Job Description
# ==========================================

@router.post(
    "/upload",
    status_code=201,
    summary="Upload resume and JD to create a candidate session"
)
def upload_candidate(
    resume: UploadFile = File(
        ...,
        description="Resume (.pdf, .docx or .txt)"
    ),
    job_description: UploadFile | None = File(
        default=None,
        description="Job description file"
    ),
    job_description_text: str | None = Form(
        default=None,
        description="Job description as plain text"
    )
):

    has_jd_file = (
        job_description is not None
        and bool(job_description.filename)
    )

    jd_text = (job_description_text or "").strip()

    if has_jd_file == bool(jd_text):

        raise ValueError(
            "Provide exactly one of job_description "
            "(file) or job_description_text."
        )

    if len(jd_text) > MAX_DOCUMENT_CHARACTERS:

        raise ValueError(
            "Job description text is too long."
        )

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

            jd_path = (
                upload_dir
                / "job_description"
                / "job_description.txt"
            )

            jd_path.parent.mkdir(parents=True, exist_ok=True)

            jd_path.write_text(jd_text, encoding="utf-8")

        service = container.get_candidate_service()

        started = time.perf_counter()

        # Vector index writes are serialized.

        with container.index_lock:

            result = service.create_session(
                resume_path,
                jd_path
            )

    except Exception:

        shutil.rmtree(upload_dir, ignore_errors=True)

        raise

    result["processing_seconds"] = round(
        time.perf_counter() - started, 2
    )

    return result


# ==========================================
# List Candidate Sessions
# ==========================================

@router.get(
    "",
    summary="List candidate sessions"
)
def list_candidates(
    status: str | None = None
):

    sessions = []

    if not EXTRACTED_PROFILES_DIR.exists():

        return {"total": 0, "candidates": []}

    for directory in EXTRACTED_PROFILES_DIR.iterdir():

        if not directory.is_dir():

            continue

        try:

            session_id = str(UUID(directory.name))

        except ValueError:

            continue

        metadata = read_json(
            directory / "metadata.json"
        ) or {}

        candidate = read_json(
            directory / "candidate_profile.json"
        ) or {}

        job = read_json(
            directory / "job_requirements.json"
        ) or {}

        skill_match = read_json(
            directory / "skill_match.json"
        ) or {}

        session_status = metadata.get(
            "status",
            "ready" if candidate and job else "incomplete"
        )

        if status and session_status != status:

            continue

        sessions.append({

            "session_id": session_id,

            "candidate_name": candidate.get("name"),

            "job_title": job.get("job_title"),

            "experience_years": candidate.get(
                "experience_years"
            ),

            "required_skill_coverage": skill_match.get(
                "required_skill_coverage"
            ),

            "status": session_status,

            "created_at": metadata.get("created_at"),

            "interview_plans": (
                InterviewService.list_plans(session_id)
            )
        })

    sessions.sort(
        key=lambda item: item["created_at"] or "",
        reverse=True
    )

    return {

        "total": len(sessions),

        "candidates": sessions
    }


# ==========================================
# Candidate Session Details
# ==========================================

@router.get(
    "/{session_id}",
    summary="Get candidate profile, JD requirements and skill match"
)
def get_candidate(session_id: UUID):

    session_id = str(session_id)

    candidate, job = InterviewService.load_session(
        session_id
    )

    directory = EXTRACTED_PROFILES_DIR / session_id

    return {

        "session_id": session_id,

        "metadata": read_json(
            directory / "metadata.json"
        ),

        "candidate_profile": candidate.model_dump(
            mode="json"
        ),

        "job_requirements": job.model_dump(mode="json"),

        "skill_match": read_json(
            directory / "skill_match.json"
        ),

        "interview_plans": InterviewService.list_plans(
            session_id
        )
    }
