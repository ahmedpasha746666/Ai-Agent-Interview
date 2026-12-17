"""
Ownership checks shared by the API routes.

Every interview, evaluation and report is traced back to
its candidate session, and the session must belong to the
signed-in account. Missing and foreign resources both
return 404 so IDs belonging to other accounts can't be
probed.
"""

import json

from uuid import UUID

from config import INTERVIEW_SESSIONS_DIR

from database.repository import InterviewRepository

from services import auth_service
from services.auth_service import AccessDeniedError
from services.report_data_service import ReportDataService


def _uuid(value, label: str) -> str:

    try:

        return str(UUID(str(value)))

    except ValueError as error:

        raise ValueError(f"Invalid {label}.") from error


def require_session(user: dict, session_id) -> str:

    session_id = _uuid(session_id, "session ID")

    auth_service.require_session_owner(session_id, user["user_id"])

    return session_id


def load_execution(execution_id: str) -> dict | None:

    data = InterviewRepository().get_execution(execution_id)

    if data is not None:

        return data

    for path in INTERVIEW_SESSIONS_DIR.glob(f"*/*/{execution_id}.json"):

        return json.loads(path.read_text(encoding="utf-8"))

    return None


def require_execution(user: dict, execution_id) -> dict:

    execution_id = _uuid(execution_id, "execution ID")

    data = load_execution(execution_id)

    if data is None:

        raise FileNotFoundError("Interview execution not found.")

    try:

        require_session(user, data["session_id"])

    except AccessDeniedError as error:

        raise FileNotFoundError("Interview execution not found.") from error

    return data


def require_evaluation(user: dict, evaluation_id):

    evaluation = ReportDataService.get_evaluation(
        _uuid(evaluation_id, "evaluation ID")
    )

    try:

        require_session(user, evaluation.session_id)

    except AccessDeniedError as error:

        raise FileNotFoundError("Evaluation not found.") from error

    return evaluation


def require_report(user: dict, report_service, report_id) -> dict:

    report_id = _uuid(report_id, "report ID")

    record = report_service.repository.get_report(report_id)

    if record is None:

        raise FileNotFoundError("Report not found.")

    try:

        require_session(user, record["session_id"])

    except AccessDeniedError as error:

        raise FileNotFoundError("Report not found.") from error

    return record


def owned_sessions(user: dict) -> set[str]:

    return auth_service.owned_session_ids(user["user_id"])
