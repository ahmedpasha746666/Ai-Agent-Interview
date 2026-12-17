from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Float,
    JSON,
    ForeignKey,
    UniqueConstraint
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column
)

from database.connection import Base


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


# ==========================================
# Candidate Sessions
# ==========================================

class CandidateSession(Base):

    __tablename__ = "candidate_sessions"

    session_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    candidate_name: Mapped[str | None] = (
        mapped_column(String(255))
    )

    job_title: Mapped[str | None] = (
        mapped_column(String(255))
    )

    candidate_profile: Mapped[dict] = (
        mapped_column(JSON)
    )

    job_requirements: Mapped[dict] = (
        mapped_column(JSON)
    )

    skill_match: Mapped[dict] = (
        mapped_column(JSON)
    )

    created_at: Mapped[str] = mapped_column(
        String(50),
        default=utc_now
    )


# ==========================================
# Interview Plans
# ==========================================

class InterviewPlanModel(Base):

    __tablename__ = "interview_plans"

    interview_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    session_id: Mapped[str] = mapped_column(
        ForeignKey(
            "candidate_sessions.session_id"
        ),
        index=True
    )

    plan_data: Mapped[dict] = mapped_column(JSON)

    created_at: Mapped[str] = mapped_column(
        String(50),
        default=utc_now
    )


# ==========================================
# Interview Executions
# ==========================================

class InterviewExecution(Base):

    __tablename__ = "interview_executions"

    execution_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    interview_id: Mapped[str] = mapped_column(
        ForeignKey(
            "interview_plans.interview_id"
        ),
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        index=True
    )

    progress_percentage: Mapped[float] = (
        mapped_column(Float, default=0.0)
    )

    started_at: Mapped[str | None] = (
        mapped_column(String(50))
    )

    completed_at: Mapped[str | None] = (
        mapped_column(String(50))
    )

    session_data: Mapped[dict] = (
        mapped_column(JSON)
    )

    updated_at: Mapped[str] = mapped_column(
        String(50),
        default=utc_now,
        onupdate=utc_now
    )


# ==========================================
# Interview Answers
# ==========================================

class InterviewAnswer(Base):

    __tablename__ = "interview_answers"

    __table_args__ = (

        UniqueConstraint(
            "execution_id",
            "question_id",
            name="uq_execution_question"
        ),
    )

    answer_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    execution_id: Mapped[str] = mapped_column(
        ForeignKey(
            "interview_executions.execution_id"
        ),
        index=True
    )

    question_id: Mapped[str] = mapped_column(
        String(36)
    )

    main_question_id: Mapped[str] = (
        mapped_column(String(36))
    )

    sequence: Mapped[int] = mapped_column(
        Integer
    )

    question_kind: Mapped[str] = mapped_column(
        String(20)
    )

    followup_number: Mapped[int] = (
        mapped_column(Integer, default=0)
    )

    status: Mapped[str] = mapped_column(
        String(20)
    )

    answer_data: Mapped[dict] = (
        mapped_column(JSON)
    )


# ==========================================
# Interview Evaluations
# ==========================================

class InterviewEvaluationModel(Base):

    __tablename__ = "interview_evaluations"

    evaluation_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    execution_id: Mapped[str] = mapped_column(
        ForeignKey(
            "interview_executions.execution_id"
        ),
        index=True
    )

    overall_score: Mapped[float | None] = (
        mapped_column(Float)
    )

    evaluation_coverage: Mapped[float] = (
        mapped_column(Float)
    )

    status: Mapped[str] = mapped_column(
        String(30)
    )

    evaluation_data: Mapped[dict] = (
        mapped_column(JSON)
    )

    created_at: Mapped[str] = mapped_column(
        String(50),
        default=utc_now
    )