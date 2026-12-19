import numpy as np

from sentence_transformers import CrossEncoder

from utils.model_loading import load_cached_first

from config import (
    ENABLE_RERANKING,
    RERANKER_MODEL,
    RERANKER_DEVICE,
    RERANKER_BATCH_SIZE,
    RERANK_TOP_K
)

from schemas.rag import RetrievedDocument


class DocumentReranker:

    def __init__(self):

        self.model = None

        if RERANK_TOP_K < 3:

            raise ValueError(
                "Rerank top K must be at least 3."
            )

        if RERANKER_BATCH_SIZE <= 0:

            raise ValueError(
                "Invalid reranker batch size."
            )

        if ENABLE_RERANKING:

            print("Loading cross-encoder reranker...")

            self.model = load_cached_first(
                lambda **options: CrossEncoder(
                    RERANKER_MODEL,
                    device=RERANKER_DEVICE,
                    max_length=512,
                    **options
                ),
                RERANKER_MODEL
            )

            print("Reranker loaded successfully.")

    @staticmethod
    def select_balanced(
        documents: list[RetrievedDocument],
        top_k: int
    ) -> list[RetrievedDocument]:

        selected = []

        seen_groups = set()

        # Preserve the best document from
        # each available source type.

        for document in documents:

            group = document.metadata.get(
                "source_type", "unknown"
            )

            if group not in seen_groups:

                selected.append(document)

                seen_groups.add(group)

            if len(selected) >= top_k:

                return selected

        selected_ids = {
            document.id
            for document in selected
        }

        for document in documents:

            if len(selected) >= top_k:

                break

            if document.id not in selected_ids:

                selected.append(document)

                selected_ids.add(document.id)

        return selected

    def rerank(
        self,
        query: str,
        documents: list[RetrievedDocument]
    ) -> list[RetrievedDocument]:

        if not documents:

            return []

        if self.model is None:

            ranked = sorted(

                documents,

                key=lambda document: (
                    document.fusion_score
                ),

                reverse=True
            )

            return self.select_balanced(
                ranked,
                RERANK_TOP_K
            )

        pairs = [

            (query, document.page_content)

            for document in documents
        ]

        scores = self.model.predict(

            pairs,

            batch_size=RERANKER_BATCH_SIZE,

            show_progress_bar=False
        )

        scores = np.asarray(scores).reshape(-1)

        if len(scores) != len(documents):

            raise RuntimeError(
                "Unexpected reranker output."
            )

        if not np.isfinite(scores).all():

            raise RuntimeError(
                "Invalid reranking scores."
            )

        for document, score in zip(
            documents,
            scores
        ):

            document.rerank_score = float(score)

        ranked = sorted(

            documents,

            key=lambda document: (
                document.rerank_score
            ),

            reverse=True
        )

        return self.select_balanced(
            ranked,
            RERANK_TOP_K
        )