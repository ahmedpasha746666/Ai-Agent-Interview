from rag.processed_loader import (
    ProcessedDocumentLoader
)

from rag.vector_store import VectorStore


class IndexingService:

    def __init__(
        self,
        vector_store: VectorStore
    ):

        self.vector_store = vector_store

        self.loader = ProcessedDocumentLoader()

    # ======================================
    # Index Technical Knowledge Base
    # ======================================

    def index_knowledge_base(self) -> dict:

        documents = (
            self.loader.load_knowledge_documents()
        )

        question_count = (
            self.vector_store.upsert_documents(

                documents=documents["questions"],

                collection_type="questions"
            )
        )

        evaluation_count = (
            self.vector_store.upsert_documents(

                documents=documents["evaluations"],

                collection_type="evaluations"
            )
        )

        return {

            "question_vectors": question_count,

            "evaluation_vectors": evaluation_count,

            "total_vectors": (
                question_count + evaluation_count
            )
        }

    # ======================================
    # Index Candidate Documents
    # ======================================

    def index_candidate(
        self,
        session_id: str
    ) -> dict:

        documents = (
            self.loader.load_candidate_documents(
                session_id
            )
        )

        count = self.vector_store.upsert_documents(

            documents=documents,

            collection_type="candidates"
        )

        return {

            "session_id": session_id,

            "indexed_vectors": count
        }

    # ======================================
    # Available Candidate Sessions
    # ======================================

    def get_candidate_sessions(self) -> list[str]:

        return self.loader.get_candidate_sessions()

    # ======================================
    # Index All Required Documents
    # ======================================

    def index_all(
        self,
        session_id: str
    ) -> dict:

        knowledge_result = (
            self.index_knowledge_base()
        )

        candidate_result = (
            self.index_candidate(session_id)
        )

        return {

            "knowledge_base": knowledge_result,

            "candidate": candidate_result
        }