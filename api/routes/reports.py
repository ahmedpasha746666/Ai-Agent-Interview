import threading
import time

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from api.access import (
    owned_sessions,
    require_evaluation,
    require_execution,
    require_report
)
from api.auth import CurrentUser
from api.container import container
from api.schemas import ReportRequest

from services.report_data_service import ReportDataService


router = APIRouter(prefix="/api/reports", tags=["Reports"])

# Generate one report at a time.

_generate_lock = threading.Lock()


def public_record(record: dict) -> dict:

    # Never expose server file system paths.

    return {
        key: value
        for key, value in record.items()
        if key not in {"pdf_path", "json_path"}
    }


# ==========================================
# Generate Final Report
# ==========================================

@router.post(
    "/generate",
    status_code=201,
    summary="Generate the final PDF and JSON report"
)
def generate_report(request: ReportRequest, user: dict = CurrentUser):

    if request.evaluation_id:

        evaluation = require_evaluation(user, request.evaluation_id)

    else:

        execution_id = require_execution(user, request.execution_id)[
            "execution_id"
        ]

        evaluations = ReportDataService.list_evaluations(
            execution_id=execution_id
        )

        if not evaluations:

            raise FileNotFoundError(
                "No evaluation found for this interview. "
                "Generate the evaluation first."
            )

        evaluation = evaluations[0]

    service = container.get_report_service()

    started = time.perf_counter()

    with _generate_lock:

        result = service.generate_report(evaluation)

    return {
        "report_id": result["report_id"],
        "evaluation_id": evaluation.evaluation_id,
        "execution_id": evaluation.execution_id,
        "feedback_source": result["feedback_source"],
        "report": result["report"].model_dump(mode="json"),
        "processing_seconds": round(time.perf_counter() - started, 2)
    }


# ==========================================
# Report History
# ==========================================

@router.get("", summary="Your report history")
def list_reports(
    session_id: UUID | None = None,
    execution_id: UUID | None = None,
    user: dict = CurrentUser
):

    sessions = owned_sessions(user)

    records = container.get_report_service().list_reports(
        execution_id=str(execution_id) if execution_id else None,
        session_id=str(session_id) if session_id else None
    )

    reports = [
        public_record(record)
        for record in records
        if record["session_id"] in sessions
    ]

    return {"total": len(reports), "reports": reports}


# ==========================================
# Download Report (authenticated)
# ==========================================

@router.get(
    "/download",
    summary="Download a report as PDF or JSON",
    response_class=FileResponse
)
def download_report(
    report_id: UUID,
    format: Literal["pdf", "json"] = Query(default="pdf"),
    user: dict = CurrentUser
):

    service = container.get_report_service()

    record = require_report(user, service, report_id)

    paths = service.get_report_paths(record["report_id"])

    if format == "pdf":

        return FileResponse(
            paths["pdf_path"],
            media_type="application/pdf",
            filename=f"interview_report_{record['report_id']}.pdf"
        )

    return FileResponse(
        paths["json_path"],
        media_type="application/json",
        filename=f"interview_report_{record['report_id']}.json"
    )


@router.get("/{report_id}", summary="Get a saved report")
def get_report(report_id: UUID, user: dict = CurrentUser):

    service = container.get_report_service()

    record = require_report(user, service, report_id)

    report = service.load_report(record["report_id"])

    return report.model_dump(mode="json")
