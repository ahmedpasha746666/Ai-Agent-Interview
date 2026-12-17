from typing import Literal, Optional
from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


class ProcessedDocument(BaseModel):

    document_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    document_type: Literal[
        "resume",
        "job_description",
        "knowledge_base"
    ]

    file_name: str

    file_extension: str

    file_size_bytes: int = Field(ge=0)

    text: str = Field(min_length=1)

    page_count: Optional[int] = None

    character_count: int = Field(ge=0)

    word_count: int = Field(ge=0)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )