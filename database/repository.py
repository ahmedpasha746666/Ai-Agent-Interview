from uuid import UUID

from sqlalchemy import select, func

from database.connection import get_db

from database.models import (
    CandidateSession,
    InterviewPlanModel,
    InterviewExecution,
    InterviewAnswer,
    InterviewEvaluationModel
)

from schemas.interview import InterviewPlan

from schemas.evaluation import InterviewEvaluation


class InterviewRepository:

    # ======================================
    # Save Candidate
    # ======================================

    def save_candidate(
        self,
        session_id: str,
        candidate_profile: dict,
        job_requirements: dict,
        skill_match: dict
    ):

        session_id = str(UUID(session_id))

        with get_db() as db:

            db.merge(

                CandidateSession(

                    session_id=session_id,

                    candidate_name=(
                        candidate_profile.get("name")
                    ),

                    job_title=(
                        job_requirements.get("job_title")
                    ),

                    candidate_profile=candidate_profile,

                    job_requirements=job_requirements,

                    skill_match=skill_match
                )
            )

    # ======================================
    # Save Interview Plan
    # ======================================

    def save_plan(
        self,
        plan: InterviewPlan
    ):

        with get_db() as db:

            db.merge(

                InterviewPlanModel(

                    interview_id=plan.interview_id,

                    session_id=plan.session_id,

                    plan_data=plan.model_dump(
                        mode="json"
                    ),

                    created_at=(
                        plan.created_at.isoformat()
                    )
                )
            )

    # ======================================
    # Save Execution and Answers
    # ======================================

    def save_execution(
        self,
        data: dict
    ):

        execution_id = str(
            UUID(data["execution_id"])
        )

        with get_db() as db:

            plan = db.get(
                InterviewPlanModel,
                data["interview_id"]
            )

            if plan is None:

                raise ValueError(
                    "Interview plan is not registered."
                )

            if plan.session_id != data["session_id"]:

                raise ValueError(
                    "Candidate session mismatch."
                )

            db.merge(

                InterviewExecution(

                    execution_id=execution_id,

                    interview_id=data["interview_id"],

                    status=data["status"],

                    progress_percentage=(
                        data["progress"][
                            "progress_percentage"
                        ]
                    ),

                    started_at=data.get("started_at"),

                    completed_at=data.get("completed_at"),

                    session_data=data
                )
            )

            db.flush()

            for answer in data.get("answers", []):

                existing = db.get(
                    InterviewAnswer,
                    answer["answer_id"]
                )

                if (
                    existing is not None
                    and existing.execution_id
                    != execution_id
                ):

                    raise ValueError(
                        "Answer identity mismatch."
                    )

                db.merge(

                    InterviewAnswer(

                        answer_id=answer["answer_id"],

                        execution_id=execution_id,

                        question_id=answer["question_id"],

                        main_question_id=answer.get(
                            "main_question_id",
                            answer["question_id"]
                        ),

                        sequence=answer["sequence"],

                        question_kind=answer.get(
                            "question_kind", "main"
                        ),

                        followup_number=answer.get(
                            "followup_number", 0
                        ),

                        status=answer["status"],

                        answer_data=answer
                    )
                )

    # ======================================
    # Save Evaluation
    # ======================================

    def save_evaluation(
        self,
        evaluation: InterviewEvaluation
    ):

        with get_db() as db:

            execution = db.get(
                InterviewExecution,
                evaluation.execution_id
            )

            if execution is None:

                raise ValueError(
                    "Interview execution not registered."
                )

            if (
                execution.interview_id
                != evaluation.interview_id
            ):

                raise ValueError(
                    "Evaluation interview mismatch."
                )

            plan = db.get(
                InterviewPlanModel,
                execution.interview_id
            )

            if plan.session_id != evaluation.session_id:

                raise ValueError(
                    "Evaluation session mismatch."
                )

            db.merge(

                InterviewEvaluationModel(

                    evaluation_id=(
                        evaluation.evaluation_id
                    ),

                    execution_id=(
                        evaluation.execution_id
                    ),

                    overall_score=(
                        evaluation.overall_score
                    ),

                    evaluation_coverage=(
                        evaluation.evaluation_coverage
                    ),

                    status=evaluation.status,

                    evaluation_data=(
                        evaluation.model_dump(
                            mode="json"
                        )
                    ),

                    created_at=(
                        evaluation.created_at.isoformat()
                    )
                )
            )

    # ======================================
    # Interview History
    # ======================================

    def list_executions(
        self,
        status: str | None = None
    ) -> list[dict]:

        with get_db() as db:

            statement = select(
                InterviewExecution,
                InterviewPlanModel,
                CandidateSession
            ).join(

                InterviewPlanModel,

                InterviewExecution.interview_id
                == InterviewPlanModel.interview_id

            ).join(

                CandidateSession,

                InterviewPlanModel.session_id
                == CandidateSession.session_id
            )

            if status is not None:

                statement = statement.where(
                    InterviewExecution.status == status
                )

            statement = statement.order_by(
                InterviewExecution.updated_at.desc()
            )

            rows = db.execute(statement).all()

            return [

                {

                    "execution_id": execution.execution_id,

                    "interview_id": plan.interview_id,

                    "session_id": candidate.session_id,

                    "candidate_name": candidate.candidate_name,

                    "job_title": candidate.job_title,

                    "status": execution.status,

                    "progress": execution.progress_percentage,

                    "started_at": execution.started_at
                }

                for execution, plan, candidate in rows
            ]

    # ======================================
    # Get Saved Execution
    # ======================================

    def get_execution(
        self,
        execution_id: str
    ) -> dict | None:

        execution_id = str(UUID(execution_id))

        with get_db() as db:

            record = db.get(
                InterviewExecution,
                execution_id
            )

            if record is None:

                return None

            return dict(record.session_data)

    # ======================================
    # Get Evaluation History
    # ======================================

    def list_evaluations(
        self,
        execution_id: str
    ) -> list[dict]:

        execution_id = str(UUID(execution_id))

        with get_db() as db:

            statement = select(
                InterviewEvaluationModel
            ).where(

                InterviewEvaluationModel.execution_id
                == execution_id

            ).order_by(

                InterviewEvaluationModel.created_at.desc()
            )

            records = db.scalars(statement).all()

            return [

                dict(item.evaluation_data)

                for item in records
            ]

    # ======================================
    # Database Statistics
    # ======================================

    def get_statistics(self) -> dict:

        models = {

            "candidate_sessions": CandidateSession,

            "interview_plans": InterviewPlanModel,

            "interview_executions": InterviewExecution,

            "interview_answers": InterviewAnswer,

            "interview_evaluations": (
                InterviewEvaluationModel
            )
        }

        with get_db() as db:

            return {

                name: db.scalar(
                    select(func.count()).select_from(model)
                )

                for name, model in models.items()
            }