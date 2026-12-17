from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)

from config import MAX_ANSWER_CHARACTERS


# ==========================================
# Candidate Response Schema
# ==========================================

class CandidateResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    action: Literal[
        "answer",
        "skip",
        "cancel"
    ]

    answer: str = ""

    @field_validator("answer")
    @classmethod
    def validate_answer(cls, value: str) -> str:

        value = value.strip()

        if len(value) > MAX_ANSWER_CHARACTERS:

            raise ValueError(
                "Answer exceeds maximum length."
            )

        return value


# ==========================================
# Answer Record Schema
# Supports Main and Follow-up Questions
# ==========================================

class AnswerRecord(BaseModel):

    answer_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    question_id: str

    main_question_id: str

    sequence: int

    question: str

    answer: str

    question_kind: Literal[
        "main",
        "followup"
    ] = "main"

    followup_number: int = 0

    status: Literal[
        "answered",
        "skipped"
    ]

    expected_keywords: list[str] = Field(
        default_factory=list
    )

    evaluation_criteria: list[str] = Field(
        default_factory=list
    )

    source_references: list[dict] = Field(
        default_factory=list
    )

    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )


# ==========================================
# Interview Progress Schema
# ==========================================

class InterviewProgress(BaseModel):

    execution_id: str

    interview_id: str

    total_questions: int

    answered_questions: int

    skipped_questions: int

    remaining_questions: int

    progress_percentage: float

    status: Literal[
        "created",
        "in_progress",
        "completed",
        "cancelled"
    ]