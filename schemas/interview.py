from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


Difficulty = Literal[
    "beginner",
    "intermediate",
    "advanced"
]


QuestionType = Literal[
    "introduction",
    "technical",
    "project_based",
    "scenario_based",
    "closing"
]


class InterviewSettings(BaseModel):

    difficulty: Difficulty

    duration_minutes: int = Field(
        ge=10,
        le=120
    )

    total_questions: int = Field(
        ge=5,
        le=20
    )

    max_followups: int = Field(
        ge=0,
        le=5
    )

    language: str = "English"


class InterviewTopic(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    topic: str

    priority: Literal[
        "high",
        "medium",
        "low"
    ]

    reason: str


class InterviewStrategy(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    interview_title: str

    interview_objective: str

    topics: list[InterviewTopic]

    focus_areas: list[str]


class QuestionSlot(BaseModel):

    sequence: int

    question_type: QuestionType

    difficulty: Difficulty

    estimated_minutes: int


class GeneratedQuestion(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    sequence: int

    question_type: QuestionType

    difficulty: Difficulty

    topic: str

    question: str

    expected_keywords: list[str]

    evaluation_criteria: list[str]

    source_ids: list[str]

    related_question_id: str | None


class QuestionGenerationResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    questions: list[GeneratedQuestion]


class InterviewQuestion(GeneratedQuestion):

    question_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    estimated_minutes: int

    max_followups: int


class InterviewSource(BaseModel):

    source_id: str

    document_id: str

    source: str

    source_type: str

    knowledge_question_id: str | None = None

    chunk_index: int | None = None


class InterviewPlan(BaseModel):

    interview_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    session_id: str

    candidate_name: str | None

    job_title: str | None

    settings: InterviewSettings

    strategy: InterviewStrategy

    questions: list[InterviewQuestion]

    sources: list[InterviewSource]

    status: Literal[
        "created",
        "in_progress",
        "completed",
        "cancelled"
    ] = "created"

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )