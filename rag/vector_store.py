from uuid import UUID

from qdrant_client import QdrantClient
from qdrant_client import models

from langchain_core.documents import Document

from config import (
    QDRANT_DB_PATH,
    QDRANT_BATCH_SIZE,
    QDRANT_CANDIDATE_COLLECTION,
    QDRANT_QUESTION_COLLECTION,
    QDRANT_EVALUATION_COLLECTION,
    RETRIEVAL_TOP_K
)

from rag.embeddings import EmbeddingService


class VectorStore:

    def __init__(
        self,
        embeddings: EmbeddingService
    ):

        if QDRANT_BATCH_SIZE <= 0:
            raise ValueError(
                "Qdrant batch size must be positive."
            )

        self.embeddings = embeddings

        self.client = QdrantClient(
            path=str(QDRANT_DB_PATH)
        )

        self.collections = {

            "candidates": QDRANT_CANDIDATE_COLLECTION,

            "questions": QDRANT_QUESTION_COLLECTION,

            "evaluations": QDRANT_EVALUATION_COLLECTION
        }

        print("Qdrant local database initialized.")

        print("Database path:", QDRANT_DB_PATH)

    # ======================================
    # Check Qdrant Connection
    # ======================================

    def check_connection(self):

        self.client.get_collections()

        print("Connected to Qdrant successfully.")

    # ======================================
    # Create Collections
    # ======================================

    def initialize_collections(self):

        for collection_name in self.collections.values():

            if not self.client.collection_exists(
                collection_name
            ):

                self.client.create_collection(

                    collection_name=collection_name,

                    vectors_config=models.VectorParams(

                        size=self.embeddings.dimension,

                        distance=models.Distance.COSINE
                    )
                )

                print(
                    f"Created collection: {collection_name}"
                )

            else:

                self.validate_collection(
                    collection_name
                )

                print(
                    f"Collection exists: {collection_name}"
                )

        self.create_payload_indexes()

    # ======================================
    # Validate Collection Configuration
    # ======================================

    def validate_collection(
        self,
        collection_name: str
    ):

        info = self.client.get_collection(
            collection_name
        )

        vector_config = (
            info.config.params.vectors
        )

        if not isinstance(
            vector_config,
            models.VectorParams
        ):

            raise ValueError(
                "Unexpected collection vector configuration."
            )

        if (
            vector_config.size != self.embeddings.dimension
            or vector_config.distance != models.Distance.COSINE
        ):

            raise ValueError(
                f"Incompatible collection: {collection_name}"
            )

        # Prevent mixing embeddings from different models.

        points, _ = self.client.scroll(

            collection_name=collection_name,

            limit=1,

            with_payload=["embedding_model"],

            with_vectors=False
        )

        if points:

            payload = points[0].payload or {}

            if payload.get("embedding_model") != self.embeddings.model_name:

                raise ValueError(
                    "Collection contains embeddings "
                    "from another or unknown model."
                )

    # ======================================
    # Create Metadata Indexes
    # ======================================

    def create_payload_indexes(self):

        indexes = {

            "candidates": [
                "session_id",
                "source_type",
                "document_id"
            ],

            "questions": [
                "category",
                "difficulty",
                "question_id"
            ],

            "evaluations": [
                "category",
                "difficulty",
                "question_id"
            ]
        }

        for collection_type, fields in indexes.items():

            collection_name = self.collections[
                collection_type
            ]

            info = self.client.get_collection(
                collection_name
            )

            for field in fields:

                if field in info.payload_schema:

                    continue

                self.client.create_payload_index(

                    collection_name=collection_name,

                    field_name=field,

                    field_schema=models.PayloadSchemaType.KEYWORD,

                    wait=True
                )

    # ======================================
    # Validate Document Routing
    # ======================================

    @staticmethod
    def validate_document(
        document: Document,
        collection_type: str
    ):

        metadata = document.metadata

        expected_content = {

            "candidates": "candidate_context",

            "questions": "interview_question",

            "evaluations": "answer_evaluation"
        }

        if metadata.get("content_type") != expected_content[collection_type]:

            raise ValueError(
                "Document belongs to a different collection."
            )

        if not document.id:

            raise ValueError("Missing document ID.")

        UUID(document.id)

        if metadata.get("chunk_id") != document.id:

            raise ValueError("Chunk ID mismatch.")

        if collection_type == "candidates":

            if metadata.get("scope") != "candidate":

                raise ValueError("Invalid candidate scope.")

            UUID(metadata["session_id"])

            if metadata.get("source_type") not in (
                "resume",
                "job_description"
            ):

                raise ValueError("Invalid candidate source.")

        else:

            if (
                metadata.get("scope") != "global"
                or metadata.get("source_type") != "knowledge_base"
                or metadata.get("session_id") is not None
            ):

                raise ValueError("Invalid global document.")

    # ======================================
    # Insert Documents
    # ======================================

    def upsert_documents(
        self,
        documents: list[Document],
        collection_type: str
    ) -> int:

        collection_name = self.collections[
            collection_type
        ]

        self.validate_collection(collection_name)

        seen_ids = set()

        for document in documents:

            self.validate_document(
                document,
                collection_type
            )

            if document.id in seen_ids:

                raise ValueError(
                    "Duplicate document ID."
                )

            seen_ids.add(document.id)

        total = 0

        for start in range(
            0,
            len(documents),
            QDRANT_BATCH_SIZE
        ):

            batch = documents[
                start:start + QDRANT_BATCH_SIZE
            ]

            texts = [
                document.page_content
                for document in batch
            ]

            vectors = self.embeddings.embed_documents(
                texts
            )

            points = []

            for document, vector in zip(batch, vectors):

                token_count = (
                    self.embeddings.count_tokens(
                        document.page_content
                    )
                )

                payload = {

                    **document.metadata,

                    "page_content": document.page_content,

                    "embedding_model": (
                        self.embeddings.model_name
                    ),

                    "original_token_count": token_count,

                    "embedding_truncated": (
                        token_count
                        > self.embeddings.max_tokens
                    )
                }

                points.append(

                    models.PointStruct(

                        id=document.id,

                        vector=vector,

                        payload=payload
                    )
                )

            self.client.upsert(

                collection_name=collection_name,

                points=points,

                wait=True
            )

            total += len(points)

            print(
                f"{collection_type}: "
                f"{total}/{len(documents)} indexed"
            )

        return total

    # ======================================
    # Semantic Search
    # ======================================

    def search(
        self,
        query: str,
        collection_type: str,
        session_id: str | None = None,
        category: str | None = None,
        difficulty: str | None = None,
        source_type: str | None = None,
        top_k: int = RETRIEVAL_TOP_K
    ) -> list[dict]:

        if not 1 <= top_k <= 100:

            raise ValueError("Invalid top_k value.")

        collection_name = self.collections[
            collection_type
        ]

        conditions = []

        def add_filter(key: str, value: str):

            conditions.append(

                models.FieldCondition(

                    key=key,

                    match=models.MatchValue(
                        value=value
                    )
                )
            )

        add_filter(
            "embedding_model",
            self.embeddings.model_name
        )

        # Mandatory session filtering.

        if collection_type == "candidates":

            if not session_id:

                raise ValueError(
                    "Session ID is required."
                )

            session_id = str(UUID(session_id))

            add_filter("session_id", session_id)

            add_filter("scope", "candidate")

            add_filter(
                "content_type",
                "candidate_context"
            )

            if source_type:

                if source_type not in (
                    "resume",
                    "job_description"
                ):

                    raise ValueError(
                        "Invalid source type."
                    )

                add_filter("source_type", source_type)

        else:

            add_filter("scope", "global")

            add_filter(
                "content_type",
                "interview_question"
                if collection_type == "questions"
                else "answer_evaluation"
            )

            if category:

                add_filter("category", category)

            if difficulty:

                add_filter("difficulty", difficulty)

        query_vector = self.embeddings.embed_query(
            query
        )

        response = self.client.query_points(

            collection_name=collection_name,

            query=query_vector,

            query_filter=models.Filter(
                must=conditions
            ),

            limit=top_k,

            with_payload=True,

            with_vectors=False
        )

        results = []

        for point in response.points:

            payload = dict(point.payload or {})

            page_content = payload.pop(
                "page_content", ""
            )

            results.append({

                "id": str(point.id),

                "score": float(point.score),

                "page_content": page_content,

                "metadata": payload
            })

        return results

    # ======================================
    # Collection Statistics
    # ======================================

    def get_statistics(self) -> dict:

        statistics = {}

        for key, collection_name in self.collections.items():

            count = self.client.count(

                collection_name=collection_name,

                exact=True
            )

            statistics[key] = {

                "collection": collection_name,

                "total_vectors": count.count
            }

        return statistics

    # ======================================
    # Retrieve Exact Evaluation Reference
    # ======================================

    def get_evaluation_reference(
        self,
        question_id: str
    ) -> list[dict]:

        question_id = question_id.strip().upper()

        if not question_id:

            raise ValueError(
                "Question ID cannot be empty."
            )

        query_filter = models.Filter(

            must=[

                models.FieldCondition(
                    key="question_id",
                    match=models.MatchValue(
                        value=question_id
                    )
                ),

                models.FieldCondition(
                    key="scope",
                    match=models.MatchValue(
                        value="global"
                    )
                ),

                models.FieldCondition(
                    key="content_type",
                    match=models.MatchValue(
                        value="answer_evaluation"
                    )
                ),

                models.FieldCondition(
                    key="embedding_model",
                    match=models.MatchValue(
                        value=self.embeddings.model_name
                    )
                )
            ]
        )

        points, _ = self.client.scroll(

            collection_name=self.collections[
                "evaluations"
            ],

            scroll_filter=query_filter,

            limit=2,

            with_payload=True,

            with_vectors=False
        )

        if len(points) > 1:

            raise ValueError(
                "Multiple evaluation records "
                "found for the same question ID."
            )

        results = []

        for point in points:

            payload = dict(point.payload or {})

            page_content = payload.pop(
                "page_content", ""
            )

            results.append({

                "id": str(point.id),

                # Exact ID match, not cosine similarity.
                "score": 1.0,

                "page_content": page_content,

                "metadata": {

                    **payload,

                    "retrieval_method": "exact_id"
                }
            })

        return results

    def close(self):

        self.client.close()