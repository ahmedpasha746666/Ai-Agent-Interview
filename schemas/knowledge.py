from typing import Literal

from pydantic import BaseModel, ConfigDict


class InterviewQuestion(BaseModel):

    model_config = ConfigDict(extra="forbid")

    topic: str

    difficulty: Literal[
        "beginner",
        "intermediate",
        "advanced"
    ]

    question_type: Literal[
        "conceptual",
        "practical",
        "scenario"
    ]

    question: str

    reference_answer: str

    expected_keywords: list[str]

    follow_up_questions: list[str]

    evaluation_criteria: list[str]


class KnowledgeBatch(BaseModel):

    model_config = ConfigDict(extra="forbid")

    questions: list[InterviewQuestion]


class KnowledgeRecord(InterviewQuestion):

    question_id: str

    category: str