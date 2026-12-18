from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)

from config import (
    INTERVIEW_DURATION_MINUTES,
    MAX_FOLLOWUP_QUESTIONS,
    MAX_INTERVIEW_QUESTIONS,
    INTERVIEW_LANGUAGE
)


def _uuid_field(description: str):

    return Field(
        description=description,
        pattern=(
            r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{12}$"
        )
    )


class StrictModel(BaseModel):

    model_config = ConfigDict(extra="forbid")


# ==========================================
# Interviews
# ==========================================

class InterviewPlanRequest(StrictModel):

    session_id: str = _uuid_field(
        "Candidate session ID returned by upload."
    )

    difficulty: Literal[
        "beginner",
        "intermediate",
        "advanced"
    ] = "intermediate"

    duration_minutes: int = Field(
        default=INTERVIEW_DURATION_MINUTES,
        ge=10,
        le=120
    )

    total_questions: int = Field(
        default=min(max(MAX_INTERVIEW_QUESTIONS, 5), 20),
        ge=5,
        le=20
    )

    max_followups: int = Field(
        default=min(max(MAX_FOLLOWUP_QUESTIONS, 0), 5),
        ge=0,
        le=5
    )

    language: str = Field(
        default=INTERVIEW_LANGUAGE,
        min_length=2,
        max_length=40
    )


class StartInterviewRequest(StrictModel):

    session_id: str = _uuid_field(
        "Candidate session ID."
    )

    interview_id: str = _uuid_field(
        "Interview plan ID."
    )


class AnswerRequest(StrictModel):

    execution_id: str = _uuid_field(
        "Interview execution ID."
    )

    question_id: str = Field(min_length=1)

    action: Literal[
        "answer",
        "skip",
        "cancel"
    ] = "answer"

    answer: str = ""

    # Set when the answer is a reviewed voice transcript, so
    # the original recording's statistics are kept.

    voice_turn_id: str | None = Field(default=None, max_length=64)

    @field_validator("answer")
    @classmethod
    def strip_answer(cls, value: str) -> str:

        return value.strip()


class ResumeInterviewRequest(StrictModel):

    execution_id: str = _uuid_field(
        "Interview execution ID."
    )


# ==========================================
# Evaluations and Reports
# ==========================================

class EvaluationRequest(StrictModel):

    execution_id: str = _uuid_field(
        "Completed interview execution ID."
    )


class ReportRequest(StrictModel):

    evaluation_id: str | None = Field(
        default=None,
        description=(
            "Evaluation to report on. If omitted, the "
            "latest evaluation of execution_id is used."
        )
    )

    execution_id: str | None = None

    @model_validator(mode="after")
    def require_identifier(self):

        if not self.evaluation_id and not self.execution_id:

            raise ValueError(
                "Provide evaluation_id or execution_id."
            )

        return self


# ==========================================
# Generic Responses
# ==========================================

class ErrorResponse(BaseModel):

    detail: str

    error_type: str | None = None
