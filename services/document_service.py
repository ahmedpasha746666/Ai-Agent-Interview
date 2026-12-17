from pathlib import Path
from uuid import UUID

from langchain_core.documents import Document

from schemas.document import ProcessedDocument

from services.resume_service import ResumeService
from services.jd_service import JDService
from services.knowledge_service import KnowledgeService

from rag.document_converter import DocumentConverter
from rag.chunking import DocumentChunker


class DocumentService:

    def __init__(self):

        self.resume_service = ResumeService()

        self.jd_service = JDService()

        self.converter = DocumentConverter()

        self.chunker = DocumentChunker()

    # ======================================
    # Validate Session ID
    # ======================================

    @staticmethod
    def validate_session_id(
        session_id: str
    ) -> str:

        return str(UUID(session_id))

    # ======================================
    # Process Existing Document
    # ======================================

    def process_document(
        self,
        document: ProcessedDocument,
        session_id: str
    ) -> list[Document]:

        session_id = self.validate_session_id(
            session_id
        )

        converted = (
            self.converter.convert_candidate_document(

                document=document,

                session_id=session_id
            )
        )

        return self.chunker.split_document(
            converted
        )

    # ======================================
    # Process Resume
    # ======================================

    def process_resume(
        self,
        file_path: str | Path,
        session_id: str
    ) -> list[Document]:

        resume = self.resume_service.process_resume(
            file_path
        )

        return self.process_document(
            document=resume,
            session_id=session_id
        )

    # ======================================
    # Process Job Description
    # ======================================

    def process_jd(
        self,
        file_path: str | Path,
        session_id: str
    ) -> list[Document]:

        jd = self.jd_service.process_jd(
            file_path
        )

        return self.process_document(
            document=jd,
            session_id=session_id
        )

    # ======================================
    # Process Manually Pasted JD
    # ======================================

    def process_jd_text(
        self,
        jd_text: str,
        session_id: str
    ) -> list[Document]:

        jd = self.jd_service.process_text(
            jd_text
        )

        return self.process_document(
            document=jd,
            session_id=session_id
        )

    # ======================================
    # Process Technical Knowledge Base
    # ======================================

    def process_knowledge_base(
        self
    ) -> list[Document]:

        knowledge_service = KnowledgeService()

        records = (
            knowledge_service.get_all_questions()
        )

        documents = (
            self.converter.convert_knowledge_base(
                records
            )
        )

        return documents

    # ======================================
    # Prepare Candidate Documents
    # ======================================

    def prepare_candidate_documents(
        self,
        resume_path: str | Path,
        jd_path: str | Path,
        session_id: str
    ) -> dict[str, list[Document]]:

        resume_chunks = self.process_resume(
            file_path=resume_path,
            session_id=session_id
        )

        jd_chunks = self.process_jd(
            file_path=jd_path,
            session_id=session_id
        )

        return {

            "resume": resume_chunks,

            "job_description": jd_chunks
        }