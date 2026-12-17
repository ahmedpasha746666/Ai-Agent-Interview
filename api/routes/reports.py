import threading
import time

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from api.container import container
from api.schemas import ReportRequest

from services.report_data_service import ReportDataService


router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"]
)

# ReportService shares one SQLite engine and the
# report folder layout; generate one report at a time.

_generate_lock = threading.Lock()


def download_links(report_id: str) -> dict:

    base = f"/api/reports/download?report_id={report_id}"

    return {

        "pdf": f"{base}&format=pdf",

        "json": f"{base}&format=json"
    }


# ==========================================
# Generate Final Report
# ==========================================

@router.post(
    "/generate",
    status_code=201,
    summary="Generate the final PDF and JSON report"
)
def generate_report(request: ReportRequest):

    if request.evaluation_id:

        evaluation = ReportDataService.get_evaluation(
            request.evaluation_id
        )

    else:

        evaluations = ReportDataService.list_evaluations(
            execution_id=str(UUID(request.execution_id))
        )

        if not evaluations:

            raise FileNotFoundError(
                "No evaluation found for this interview. "
                "Call /api/evaluations/generate first."
            )

        evaluation = evaluations[0]

    service = container.get_report_service()

    started = time.perf_counter()

    with _generate_lock:

        result = service.generate_report(evaluation)

    report_id = result["report_id"]

    return {

        "report_id": report_id,

        "evaluation_id": evaluation.evaluation_id,

        "feedback_source": result["feedback_source"],

        "downloads": download_links(report_id),

        "report": result["report"].model_dump(mode="json"),

        "processing_seconds": round(
            time.perf_counter() - started, 2
        )
    }


# ==========================================
# Report History
# ==========================================

@router.get(
    "",
    summary="View report history"
)
def list_reports(
    session_id: UUID | None = None,
    execution_id: UUID | None = None
):

    service = container.get_report_service()

    records = service.list_reports(

        execution_id=(
            str(execution_id) if execution_id else None
        ),

        session_id=str(session_id) if session_id else None
    )

    reports = []

    for record in records:

        # Do not expose server file system paths.

        record = {
            key: value
            for key, value in record.items()
            if key not in {"pdf_path", "json_path"}
        }

        record["downloads"] = download_links(
            record["report_id"]
        )

        reports.append(record)

    return {

        "total": len(reports),

        "reports": reports
    }


# ==========================================
# Download Report
# ==========================================

@router.get(
    "/download",
    summary="Download a report as PDF or JSON",
    response_class=FileResponse
)
def download_report(
    report_id: UUID,
    format: Literal["pdf", "json"] = Query(default="pdf")
):

    service = container.get_report_service()

    paths = service.get_report_paths(str(report_id))

    if format == "pdf":

        return FileResponse(

            paths["pdf_path"],

            media_type="application/pdf",

            filename=f"interview_report_{report_id}.pdf"
        )

    return FileResponse(

        paths["json_path"],

        media_type="application/json",

        filename=f"interview_report_{report_id}.json"
    )


@router.get(
    "/{report_id}",
    summary="Get a saved report as JSON"
)
def get_report(report_id: UUID):

    service = container.get_report_service()

    report = service.load_report(str(report_id))

    result = report.model_dump(mode="json")

    result["downloads"] = download_links(str(report_id))

    return result
