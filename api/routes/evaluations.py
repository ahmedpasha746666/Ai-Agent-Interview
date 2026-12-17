import threading
import time

from uuid import UUID

from fastapi import APIRouter

from api.access import owned_sessions, require_evaluation, require_execution
from api.auth import CurrentUser
from api.container import container
from api.schemas import EvaluationRequest

from services.persistent_runner import ConcurrentOperationError
from services.report_data_service import ReportDataService


router = APIRouter(prefix="/api/evaluations", tags=["Evaluations"])

_active: set[str] = set()

_active_guard = threading.Lock()


def evaluation_summary(evaluation) -> dict:

    return {
        "evaluation_id": evaluation.evaluation_id,
        "execution_id": evaluation.execution_id,
        "interview_id": evaluation.interview_id,
        "session_id": evaluation.session_id,
        "overall_score": evaluation.overall_score,
        "status": evaluation.status,
        "evaluation_coverage": evaluation.evaluation_coverage,
        "scored_main_questions": evaluation.scored_main_questions,
        "total_main_questions": evaluation.total_main_questions,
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
def generate_evaluation(request: EvaluationRequest, user: dict = CurrentUser):

    data = require_execution(user, request.execution_id)

    execution_id = data["execution_id"]

    if data.get("status") != "completed":

        raise ValueError(
            "Only completed interviews can be evaluated. "
            f"Current status: {data.get('status')}."
        )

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
        "processing_seconds": round(time.perf_counter() - started, 2)
    }


# ==========================================
# Evaluation History
# ==========================================

@router.get("", summary="List your saved evaluations")
def list_evaluations(
    execution_id: UUID | None = None,
    session_id: UUID | None = None,
    user: dict = CurrentUser
):

    sessions = owned_sessions(user)

    evaluations = [
        item
        for item in ReportDataService.list_evaluations(
            session_id=str(session_id) if session_id else None,
            execution_id=str(execution_id) if execution_id else None
        )
        if item.session_id in sessions
    ]

    return {
        "total": len(evaluations),
        "evaluations": [evaluation_summary(item) for item in evaluations]
    }


@router.get("/{evaluation_id}", summary="Get a full evaluation")
def get_evaluation(evaluation_id: UUID, user: dict = CurrentUser):

    evaluation = require_evaluation(user, evaluation_id)

    result = evaluation.model_dump(mode="json")

    # Voice statistics for the evaluation page.

    result["voice_statistics"] = ReportDataService.load_voice_statistics(
        evaluation.execution_id
    )

    return result
