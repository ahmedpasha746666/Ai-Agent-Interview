from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)

from config import MAX_RAG_QUERY_CHARACTERS


RetrievalMode = Literal[
    "resume",
    "job_description",
    "technical",
    "interview",
    "evaluation"
]


class RetrievalRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        min_length=1,
        max_length=MAX_RAG_QUERY_CHARACTERS
    )

    mode: RetrievalMode

    session_id: str | None = None

    category: str | None = None

    difficulty: Literal[
        "beginner",
        "intermediate",
        "advanced"
    ] | None = None

    question_id: str | None = None

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Query cannot be empty.")

        return value

    @field_validator("session_id")
    @classmethod
    def validate_session(cls, value):

        if value is not None:
            return str(UUID(value))

        return value


class RetrievalTarget(BaseModel):

    collection_type: Literal[
        "candidates",
        "questions",
        "evaluations"
    ]

    source_type: str | None = None


class QueryRewriteResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    queries: list[str]


class RetrievedDocument(BaseModel):

    id: str

    page_content: str

    metadata: dict

    score: float

    fusion_score: float = 0.0

    rerank_score: float | None = None


class SourceCitation(BaseModel):

    citation_id: str

    document_id: str

    source: str

    source_type: str

    question_id: str | None = None

    chunk_index: int | None = None

    similarity_score: float

    rerank_score: float | None = None


class ContextResult(BaseModel):

    context: str

    sources: list[SourceCitation]

    total_characters: int


class GroundedAnswer(BaseModel):

    model_config = ConfigDict(extra="forbid")

    answer: str

    cited_source_ids: list[str]

    insufficient_context: bool


class RAGResponse(BaseModel):

    query: str

    mode: RetrievalMode

    rewritten_queries: list[str]

    answer: str

    sources: list[SourceCitation]

    retrieved_count: int

    context_document_count: int

    context_characters: int

    latency_seconds: float

    insufficient_context: bool