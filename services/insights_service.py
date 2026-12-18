"""
Interview history and dashboard statistics.

Combines interview executions (SQLite), saved evaluations
(JSON) and generated reports (SQLite) for a set of owned
candidate sessions.
"""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from database.connection import get_db
from database.models import (
    CandidateSession,
    InterviewExecution,
    InterviewPlanModel
)

from services.report_data_service import ReportDataService


METRIC_NAMES = (
    "technical_correctness",
    "relevance",
    "completeness",
    "clarity",
    "practical_understanding"
)


def _parse_date(value) -> datetime | None:

    if not value:

        return None

    if isinstance(value, datetime):

        return value

    try:

        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))

    except ValueError:

        return None

    if parsed.tzinfo is None:

        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed


class InsightsService:

    def __init__(self, report_repository):

        self.report_repository = report_repository

    # ======================================
    # Interview History
    # ======================================

    def list_interviews(
        self,
        session_ids: set[str],
        status: str | None = None
    ) -> list[dict]:

        if not session_ids:

            return []

        with get_db() as db:

            statement = (
                select(
                    InterviewExecution,
                    InterviewPlanModel,
                    CandidateSession
                )
                .join(
                    InterviewPlanModel,
                    InterviewExecution.interview_id
                    == InterviewPlanModel.interview_id
                )
                .outerjoin(
                    CandidateSession,
                    InterviewPlanModel.session_id
                    == CandidateSession.session_id
                )
                .where(InterviewPlanModel.session_id.in_(session_ids))
            )

            if status:

                statement = statement.where(
                    InterviewExecution.status == status
                )

            rows = db.execute(statement).all()

            records = []

            for execution, plan, candidate in rows:

                plan_data = plan.plan_data or {}

                settings = plan_data.get("settings", {})

                session_data = execution.session_data or {}

                answers = session_data.get("answers", [])

                records.append({

                    "execution_id": execution.execution_id,

                    "interview_id": plan.interview_id,

                    "session_id": plan.session_id,

                    "candidate_name": (
                        (candidate.candidate_name if candidate else None)
                        or plan_data.get("candidate_name")
                    ),

                    "job_title": (
                        (candidate.job_title if candidate else None)
                        or plan_data.get("job_title")
                    ),

                    "difficulty": settings.get("difficulty"),

                    "total_questions": settings.get("total_questions"),

                    "duration_minutes": settings.get("duration_minutes"),

                    "status": execution.status,

                    "progress": execution.progress_percentage,

                    "answered": sum(
                        item.get("status") == "answered"
                        and item.get("question_kind") != "followup"
                        for item in answers
                    ),

                    "followups": session_data.get("total_followups", 0),

                    "started_at": execution.started_at,

                    "completed_at": execution.completed_at,

                    "updated_at": execution.updated_at
                })

        evaluations = self.latest_evaluations(session_ids)

        reports = self.latest_reports(session_ids)

        for record in records:

            evaluation = evaluations.get(record["execution_id"])

            report = reports.get(record["execution_id"])

            record["evaluation"] = (
                {
                    "evaluation_id": evaluation.evaluation_id,
                    "overall_score": evaluation.overall_score,
                    "status": evaluation.status,
                    "created_at": evaluation.created_at.isoformat()
                }
                if evaluation else None
            )

            record["report_id"] = report["report_id"] if report else None

        records.sort(
            key=lambda item: item["updated_at"] or item["started_at"] or "",
            reverse=True
        )

        return records

    # ======================================
    # Latest Evaluation and Report per Interview
    # ======================================

    @staticmethod
    def latest_evaluations(session_ids: set[str]) -> dict:

        latest = {}

        # list_evaluations is sorted newest first.

        for evaluation in ReportDataService.list_evaluations():

            if evaluation.session_id not in session_ids:

                continue

            latest.setdefault(evaluation.execution_id, evaluation)

        return latest

    def latest_reports(self, session_ids: set[str]) -> dict:

        latest = {}

        for record in self.report_repository.list_reports():

            if record["session_id"] not in session_ids:

                continue

            latest.setdefault(record["execution_id"], record)

        return latest

    # ======================================
    # Dashboard
    # ======================================

    def dashboard(self, session_ids: set[str]) -> dict:

        interviews = self.list_interviews(session_ids)

        evaluations = self.latest_evaluations(session_ids)

        by_status = defaultdict(int)

        for item in interviews:

            by_status[item["status"]] += 1

        # Scores: latest evaluation of each interview.

        scored = []

        skill_scores = defaultdict(list)

        metric_values = defaultdict(list)

        interview_lookup = {
            item["execution_id"]: item for item in interviews
        }

        for execution_id, evaluation in evaluations.items():

            interview = interview_lookup.get(execution_id, {})

            if evaluation.overall_score is not None:

                scored.append({
                    "execution_id": execution_id,
                    "evaluation_id": evaluation.evaluation_id,
                    "score": evaluation.overall_score,
                    "job_title": interview.get("job_title"),
                    "candidate_name": interview.get("candidate_name"),
                    "difficulty": interview.get("difficulty"),
                    "date": evaluation.created_at.isoformat()
                })

            for skill in evaluation.skill_evaluations:

                if skill.average_score is not None:

                    skill_scores[skill.skill].append(skill.average_score)

            for answer in evaluation.answer_evaluations:

                if answer.status != "evaluated" or answer.metrics is None:

                    continue

                for name in METRIC_NAMES:

                    value = getattr(answer.metrics, name)

                    if value is not None:

                        metric_values[name].append(value)

        scored.sort(key=lambda item: item["date"])

        average_score = (
            round(sum(item["score"] for item in scored) / len(scored), 2)
            if scored else None
        )

        best = max(scored, key=lambda item: item["score"]) if scored else None

        skills = sorted(
            (
                {
                    "skill": name,
                    "average_score": round(sum(values) / len(values), 2),
                    "samples": len(values)
                }
                for name, values in skill_scores.items()
            ),
            key=lambda item: item["average_score"],
            reverse=True
        )

        metrics = {
            name: (
                round(sum(values) / len(values), 2)
                if values else None
            )
            for name, values in (
                (name, metric_values.get(name, [])) for name in METRIC_NAMES
            )
        }

        # Interview activity for the last 14 days.

        today = datetime.now(timezone.utc).date()

        activity = {
            (today - timedelta(days=offset)).isoformat(): 0
            for offset in range(13, -1, -1)
        }

        for item in interviews:

            started = _parse_date(item["started_at"])

            if started and started.date().isoformat() in activity:

                activity[started.date().isoformat()] += 1

        resumable = [
            item for item in interviews if item["status"] == "in_progress"
        ]

        reports = [
            {
                key: value
                for key, value in record.items()
                if key not in {"pdf_path", "json_path"}
            }
            for record in self.report_repository.list_reports()
            if record["session_id"] in session_ids
        ]

        return {

            "totals": {
                "candidates": len(session_ids),
                "interviews": len(interviews),
                "completed": by_status.get("completed", 0),
                "in_progress": by_status.get("in_progress", 0),
                "cancelled": by_status.get("cancelled", 0),
                "evaluated": len(evaluations),
                "reports": len(reports)
            },

            "average_score": average_score,

            "best_performance": best,

            "score_trend": scored[-20:],

            "skill_performance": skills[:10],

            "metric_averages": metrics,

            "activity": [
                {"date": date, "interviews": count}
                for date, count in activity.items()
            ],

            "recent_interviews": interviews[:6],

            "resumable_interviews": resumable[:5],

            "recent_reports": reports[:5]
        }
