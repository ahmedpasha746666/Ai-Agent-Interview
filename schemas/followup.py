from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict
)


class AnswerAnalysis(BaseModel):

    model_config = ConfigDict(extra="forbid")

    understanding: Literal[
        "sufficient",
        "partial",
        "unclear",
        "incorrect"
    ]

    strengths: list[str]

    missing_concepts: list[str]

    reason: str


class FollowupDecision(BaseModel):

    model_config = ConfigDict(extra="forbid")

    analysis: AnswerAnalysis

    action: Literal[
        "ask_followup",
        "next_question"
    ]

    followup_question: str | None

    expected_keywords: list[str]

    evaluation_criteria: list[str]

    source_ids: list[str]