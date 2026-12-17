from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


# ==========================================
# Individual Evaluation Metrics
# ==========================================

class EvaluationMetrics(BaseModel):

    model_config = ConfigDict(extra="forbid")

    technical_correctness: int = Field(
        ge=0, le=100
    )

    relevance: int = Field(
        ge=0, le=100
    )

    completeness: int = Field(
        ge=0, le=100
    )

    clarity: int = Field(
        ge=0, le=100
    )

    # None when practical understanding is not
    # applicable to the question.

    practical_understanding: int | None = Field(
        ge=0, le=100
    )


# ==========================================
# Structured LLM Evaluation Output
# ==========================================

class EvaluationResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    metrics: EvaluationMetrics

    strengths: list[str]

    missing_concepts: list[str]

    incorrect_concepts: list[str]

    improvement_suggestions: list[str]

    evidence: list[str]

    feedback: str


# ==========================================
# Final Answer Evaluation Record
# ==========================================

class AnswerEvaluation(BaseModel):

    evaluation_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    answer_id: str

    question_id: str

    main_question_id: str

    sequence: int

    question_kind: Literal[
        "main",
        "followup"
    ]

    followup_number: int = 0

    topic: str

    question: str

    status: Literal[
        "evaluated",
        "skipped",
        "failed"
    ]

    metrics: EvaluationMetrics | None = None

    weighted_score: float | None = Field(
        default=None,
        ge=0,
        le=100
    )

    strengths: list[str] = Field(
        default_factory=list
    )

    missing_concepts: list[str] = Field(
        default_factory=list
    )

    incorrect_concepts: list[str] = Field(
        default_factory=list
    )

    improvement_suggestions: list[str] = Field(
        default_factory=list
    )

    feedback: str = ""

    reference_used: bool = False

    reference_question_id: str | None = None

    error: str | None = None

    evaluated_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )


# ==========================================
# Main Question Group Evaluation
# ==========================================

class QuestionGroupEvaluation(BaseModel):

    main_question_id: str

    sequence: int

    topic: str

    main_score: float | None = None

    followup_average: float | None = None

    group_score: float | None = None

    evaluated_followups: int = 0

    skipped_followups: int = 0

    failed_followups: int = 0


# ==========================================
# Skill / Topic Evaluation
# ==========================================

class SkillEvaluation(BaseModel):

    skill: str

    total_questions: int

    scored_questions: int

    average_score: float | None = None


# ==========================================
# Complete Interview Evaluation
# ==========================================

class InterviewEvaluation(BaseModel):

    evaluation_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    execution_id: str

    interview_id: str

    session_id: str

    overall_score: float | None = None

    total_main_questions: int

    scored_main_questions: int

    evaluation_coverage: float

    evaluated_answers: int

    skipped_answers: int

    failed_answers: int

    status: Literal[
        "completed",
        "partial",
        "unavailable"
    ]

    answer_evaluations: list[AnswerEvaluation]

    question_groups: list[QuestionGroupEvaluation]

    skill_evaluations: list[SkillEvaluation]

    strengths: list[str] = Field(
        default_factory=list
    )

    improvement_areas: list[str] = Field(
        default_factory=list
    )

    scoring_weights: dict[str, float]

    main_weight: float

    followup_weight: float

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )
