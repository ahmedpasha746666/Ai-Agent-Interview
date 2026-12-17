import json
import threading
import time

from uuid import UUID

from fastapi import APIRouter

from config import INTERVIEW_SESSIONS_DIR

from api.container import container
from api.schemas import EvaluationRequest

from database.repository import InterviewRepository

from services.persistent_runner import ConcurrentOperationError
from services.report_data_service import ReportDataService


router = APIRouter(
    prefix="/api/evaluations",
    tags=["Evaluations"]
)

_active: set[str] = set()

_active_guard = threading.Lock()


# ==========================================
# Helpers
# ==========================================

def resolve_execution(execution_id: str) -> dict:

    """Find the session and interview of an execution."""

    data = InterviewRepository().get_execution(
        execution_id
    )

    if data is None:

        for path in INTERVIEW_SESSIONS_DIR.glob(
            f"*/*/{execution_id}.json"
        ):

            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            break

    if data is None:

        raise FileNotFoundError(
            "Interview execution not found."
        )

    if data.get("status") != "completed":

        raise ValueError(
            "Only completed interviews can be evaluated. "
            f"Current status: {data.get('status')}."
        )

    return data


def evaluation_summary(evaluation) -> dict:

    return {

        "evaluation_id": evaluation.evaluation_id,

        "execution_id": evaluation.execution_id,

        "interview_id": evaluation.interview_id,

        "session_id": evaluation.session_id,

        "overall_score": evaluation.overall_score,

        "status": evaluation.status,

        "evaluation_coverage": evaluation.evaluation_coverage,

        "scored_main_questions": (
            evaluation.scored_main_questions
        ),

        "total_main_questions": (
            evaluation.total_main_questions
        ),

        "created_at": evaluation.created_at.isoformat()
    }


# ==========================================
# Generate Evaluation
# ==========================================

@router.post(
    "/generate",
    status_code=201,
    summary="Evaluate all answers of a completed interview"
)
def generate_evaluation(request: EvaluationRequest):

    execution_id = str(UUID(request.execution_id))

    data = resolve_execution(execution_id)

    with _active_guard:

        if execution_id in _active:

            raise ConcurrentOperationError(
                "This interview is already being evaluated."
            )

        _active.add(execution_id)

    try:

        runner = container.get_evaluation_runner()

        started = time.perf_counter()

        evaluation, saved_path = runner.evaluate(

            data["session_id"],

            data["interview_id"],

            execution_id
        )

    finally:

        with _active_guard:

            _active.discard(execution_id)

    return {

        "evaluation": evaluation.model_dump(mode="json"),

        "saved": saved_path is not None,

        "processing_seconds": round(
            time.perf_counter() - started, 2
        )
    }


# ==========================================
# Evaluation History
# ==========================================

@router.get(
    "",
    summary="List saved evaluations"
)
def list_evaluations(
    execution_id: UUID | None = None,
    session_id: UUID | None = None
):

    evaluations = ReportDataService.list_evaluations(

        session_id=str(session_id) if session_id else None,

        execution_id=(
            str(execution_id) if execution_id else None
        )
    )

    return {

        "total": len(evaluations),

        "evaluations": [
            evaluation_summary(item)
            for item in evaluations
        ]
    }


@router.get(
    "/{evaluation_id}",
    summary="Get a full evaluation"
)
def get_evaluation(evaluation_id: UUID):

    evaluation = ReportDataService.get_evaluation(
        str(evaluation_id)
    )

    return evaluation.model_dump(mode="json")
