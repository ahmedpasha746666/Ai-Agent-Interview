from config import (
    INITIAL_RETRIEVAL_TOP_K,
    MAX_RERANK_CANDIDATES
)

from schemas.rag import (
    RetrievalRequest,
    RetrievedDocument
)

from rag.vector_store import VectorStore
from rag.retrieval_router import RetrievalRouter


class IntelligentRetriever:

    def __init__(
        self,
        vector_store: VectorStore
    ):

        self.vector_store = vector_store

        self.router = RetrievalRouter()

        if not 1 <= INITIAL_RETRIEVAL_TOP_K <= 100:

            raise ValueError(
                "Invalid initial retrieval top K."
            )

        if MAX_RERANK_CANDIDATES < 3:

            raise ValueError(
                "Rerank candidate limit must be at least 3."
            )

    @staticmethod
    def source_group(
        document: RetrievedDocument
    ) -> str:

        return document.metadata.get(
            "source_type", "unknown"
        )

    def retrieve(
        self,
        request: RetrievalRequest,
        queries: list[str]
    ) -> list[RetrievedDocument]:

        targets = self.router.route(request)

        # Evaluation uses exact question ID lookup.

        if request.mode == "evaluation":

            results = (
                self.vector_store.get_evaluation_reference(
                    request.question_id
                )
            )

            return [

                RetrievedDocument(**result)

                for result in results
            ]

        unique_documents = {}

        # Search each requested source.

        for target in targets:

            for query in queries:

                is_candidate = (
                    target.collection_type == "candidates"
                )

                results = self.vector_store.search(

                    query=query,

                    collection_type=target.collection_type,

                    session_id=(
                        request.session_id
                        if is_candidate
                        else None
                    ),

                    source_type=target.source_type,

                    category=(
                        None
                        if is_candidate
                        else request.category
                    ),

                    difficulty=(
                        None
                        if is_candidate
                        else request.difficulty
                    ),

                    top_k=INITIAL_RETRIEVAL_TOP_K
                )

                for rank, result in enumerate(
                    results,
                    start=1
                ):

                    document_id = result["id"]

                    # Reciprocal Rank Fusion

                    contribution = 1 / (60 + rank)

                    if document_id not in unique_documents:

                        document = RetrievedDocument(
                            **result,
                            fusion_score=contribution
                        )

                        unique_documents[
                            document_id
                        ] = document

                    else:

                        existing = unique_documents[
                            document_id
                        ]

                        existing.fusion_score += (
                            contribution
                        )

                        existing.score = max(
                            existing.score,
                            result["score"]
                        )

        ranked = sorted(

            unique_documents.values(),

            key=lambda document: (
                document.fusion_score
            ),

            reverse=True
        )

        # Preserve at least one document from
        # each available source group.

        selected = []

        seen_groups = set()

        for document in ranked:

            group = self.source_group(document)

            if group not in seen_groups:

                selected.append(document)

                seen_groups.add(group)

        selected_ids = {
            document.id
            for document in selected
        }

        for document in ranked:

            if len(selected) >= MAX_RERANK_CANDIDATES:

                break

            if document.id not in selected_ids:

                selected.append(document)

                selected_ids.add(document.id)

        return selected