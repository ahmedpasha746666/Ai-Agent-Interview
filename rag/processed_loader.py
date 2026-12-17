import json

from pathlib import Path
from uuid import UUID

from langchain_core.documents import Document

from config import PROCESSED_DOCUMENTS_DIR


class ProcessedDocumentLoader:

    def __init__(
        self,
        base_dir: Path = PROCESSED_DOCUMENTS_DIR
    ):

        self.base_dir = base_dir

    @staticmethod
    def load_file(
        file_path: Path
    ) -> list[Document]:

        if not file_path.is_file():

            raise FileNotFoundError(
                f"Document file not found: {file_path}"
            )

        data = json.loads(
            file_path.read_text(encoding="utf-8")
        )

        if not isinstance(data, list) or not data:

            raise ValueError(
                "Expected a non-empty document list."
            )

        documents = []

        seen_ids = set()

        for item in data:

            document = Document.model_validate(item)

            if not document.id:

                raise ValueError("Missing document ID.")

            document.id = str(UUID(document.id))

            if document.id in seen_ids:

                raise ValueError(
                    f"Duplicate ID: {document.id}"
                )

            if not document.page_content.strip():

                raise ValueError(
                    "Empty document content."
                )

            if document.metadata.get("chunk_id") != document.id:

                raise ValueError(
                    "Chunk ID mismatch."
                )

            seen_ids.add(document.id)

            documents.append(document)

        return documents

    # ======================================
    # Load Candidate Documents
    # ======================================

    def load_candidate_documents(
        self,
        session_id: str
    ) -> list[Document]:

        session_id = str(UUID(session_id))

        candidate_dir = (
            self.base_dir
            / "candidates"
            / session_id
        )

        documents = []

        files = {
            "resume_chunks.json": "resume",
            "jd_chunks.json": "job_description"
        }

        for filename, source_type in files.items():

            chunks = self.load_file(
                candidate_dir / filename
            )

            for chunk in chunks:

                metadata = chunk.metadata

                if (
                    metadata.get("session_id") != session_id
                    or metadata.get("scope") != "candidate"
                    or metadata.get("source_type") != source_type
                    or metadata.get("content_type") != "candidate_context"
                ):

                    raise ValueError(
                        "Invalid candidate metadata."
                    )

            documents.extend(chunks)

        return documents

    # ======================================
    # Load Technical Knowledge
    # ======================================

    def load_knowledge_documents(
        self
    ) -> dict[str, list[Document]]:

        knowledge_dir = (
            self.base_dir / "knowledge_base"
        )

        result = {}

        files = {
            "questions": (
                "question_documents.json",
                "interview_question"
            ),
            "evaluations": (
                "evaluation_documents.json",
                "answer_evaluation"
            )
        }

        for key, (filename, content_type) in files.items():

            documents = self.load_file(
                knowledge_dir / filename
            )

            for document in documents:

                metadata = document.metadata

                if (
                    metadata.get("scope") != "global"
                    or metadata.get("source_type") != "knowledge_base"
                    or metadata.get("content_type") != content_type
                    or metadata.get("session_id") is not None
                ):

                    raise ValueError(
                        "Invalid knowledge metadata."
                    )

            result[key] = documents

        return result

    # ======================================
    # List Available Candidate Sessions
    # ======================================

    def get_candidate_sessions(self) -> list[str]:

        candidate_dir = (
            self.base_dir / "candidates"
        )

        if not candidate_dir.exists():

            return []

        sessions = []

        for path in candidate_dir.iterdir():

            if not path.is_dir():

                continue

            try:

                session_id = str(UUID(path.name))

            except ValueError:

                continue

            if (
                (path / "resume_chunks.json").is_file()
                and (path / "jd_chunks.json").is_file()
            ):

                sessions.append(session_id)

        return sorted(sessions)