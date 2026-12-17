from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class EvidenceFeedback(BaseModel):

    model_config = ConfigDict(extra="forbid")

    title: str

    description: str

    evidence_answer_ids: list[str]


class LearningWeek(BaseModel):

    model_config = ConfigDict(extra="forbid")

    week: int

    focus_area: str

    topics: list[str]

    practical_tasks: list[str]

    expected_outcome: str


class PersonalizedFeedback(BaseModel):

    model_config = ConfigDict(extra="forbid")

    executive_summary: str

    strengths: list[EvidenceFeedback]

    improvement_areas: list[EvidenceFeedback]

    learning_roadmap: list[LearningWeek]

    final_recommendations: list[str]


class QuestionFeedback(BaseModel):

    answer_id: str

    question_id: str

    main_question_id: str

    sequence: int

    question_kind: str

    topic: str

    question: str

    candidate_answer: str | None = None

    status: str

    score: float | None = None

    metrics: dict = Field(default_factory=dict)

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


class InterviewReport(BaseModel):

    report_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    evaluation_id: str

    execution_id: str

    interview_id: str

    session_id: str

    candidate_name: str

    job_title: str

    experience_years: float | None = None

    difficulty: str

    overall_score: float | None = None

    evaluation_status: str

    evaluation_coverage: float

    total_main_questions: int

    scored_main_questions: int

    evaluated_answers: int

    skipped_answers: int

    failed_answers: int

    answered_followups: int

    skill_scores: list[dict]

    question_groups: list[dict]

    question_feedback: list[QuestionFeedback]

    required_skills: list[str]

    listed_candidate_skills: list[str]

    missing_concepts: list[str]

    incorrect_concepts: list[str]

    evaluation_strengths: list[str]

    evaluation_improvements: list[str]

    scoring_weights: dict[str, float]

    main_weight: float

    followup_weight: float

    voice_statistics: dict | None = None

    personalized_feedback: PersonalizedFeedback

    feedback_source: Literal[
        "openai",
        "rule_based"
    ]

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    disclaimer: str = (
        "AI-generated technical coaching assessment. "
        "Scores are estimates based on evaluated answers "
        "and are not a hiring decision."
    )