import json

from config import (
    MAX_CONTEXT_CHARACTERS,
    MAX_CONTEXT_DOCUMENTS
)

from schemas.rag import (
    RetrievedDocument,
    SourceCitation,
    ContextResult
)


class ContextBuilder:

    def __init__(self):

        if MAX_CONTEXT_CHARACTERS <= 0:

            raise ValueError(
                "Invalid context character limit."
            )

        if MAX_CONTEXT_DOCUMENTS <= 0:

            raise ValueError(
                "Invalid context document limit."
            )

    def build(
        self,
        documents: list[RetrievedDocument]
    ) -> ContextResult:

        context_records = []

        sources = []

        for document in documents:

            if len(sources) >= MAX_CONTEXT_DOCUMENTS:

                break

            metadata = document.metadata

            citation_id = f"S{len(sources) + 1}"

            record = {

                "citation_id": citation_id,

                "source": metadata.get(
                    "source", "unknown"
                ),

                "source_type": metadata.get(
                    "source_type", "unknown"
                ),

                "question_id": metadata.get(
                    "question_id"
                ),

                "content": document.page_content
            }

            proposed_context = json.dumps(

                context_records + [record],

                ensure_ascii=False
            )

            # Preserve complete documents.
            # Skip documents that exceed the budget.

            if (
                len(proposed_context)
                > MAX_CONTEXT_CHARACTERS
            ):

                continue

            context_records.append(record)

            source = SourceCitation(

                citation_id=citation_id,

                document_id=document.id,

                source=metadata.get(
                    "source", "unknown"
                ),

                source_type=metadata.get(
                    "source_type", "unknown"
                ),

                question_id=metadata.get(
                    "question_id"
                ),

                chunk_index=metadata.get(
                    "chunk_index"
                ),

                similarity_score=document.score,

                rerank_score=document.rerank_score
            )

            sources.append(source)

        context = (

            json.dumps(
                context_records,
                ensure_ascii=False
            )

            if context_records
            else ""
        )

        return ContextResult(

            context=context,

            sources=sources,

            total_characters=len(context)
        )