import json

from concurrent.futures import ThreadPoolExecutor

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
from hashlib import sha256

from config import (
    EXTRACTED_PROFILES_DIR,
    PROCESSED_DOCUMENTS_DIR
)

from llm import LLMService

from services.resume_service import ResumeService

from services.jd_service import JDService

from services.skill_match_service import SkillMatchService

from services.document_service import DocumentService

from services.indexing_service import IndexingService

from database.repository import InterviewRepository

from rag.vector_store import VectorStore


class CandidateSessionService:

    def __init__(
        self,
        llm: LLMService,
        vector_store: VectorStore
    ):

        self.resume_service = ResumeService(llm)

        self.jd_service = JDService(llm)

        self.skill_service = SkillMatchService()

        self.document_service = DocumentService()

        self.indexing_service = IndexingService(
            vector_store
        )

        self.repository = InterviewRepository()

    # ======================================
    # Save JSON
    # ======================================

    @staticmethod
    def save_json(
        data,
        path: Path
    ):

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = path.with_suffix(".tmp")

        temporary_path.write_text(

            json.dumps(

                data,

                indent=4,

                ensure_ascii=False,

                allow_nan=False
            ),

            encoding="utf-8"
        )

        temporary_path.replace(path)

    # ======================================
    # Save Document Chunks
    # ======================================

    def save_documents(
        self,
        documents,
        path: Path
    ):

        records = [

            {

                "id": document.id,

                "page_content": document.page_content,

                "metadata": document.metadata
            }

            for document in documents
        ]

        self.save_json(records, path)

    # ======================================
    # Create Unified Candidate Session
    # ======================================

    def create_session(
        self,
        resume_path: str | Path,
        jd_path: str | Path
    ) -> dict:

        session_id = str(uuid4())

        print("\nCandidate session:", session_id)

        # 1. Load documents once.

        print("\nLoading resume and JD...")

        resume = self.resume_service.process_resume(
            resume_path
        )

        jd = self.jd_service.process_jd(
            jd_path
        )

        # 2. Extract structured information.

        print("Extracting candidate profile and job requirements...")

        # Two independent OpenAI calls: run them together.

        with ThreadPoolExecutor(max_workers=2) as pool:

            candidate_future = pool.submit(
                self.resume_service.extract_profile,
                resume
            )

            job_future = pool.submit(
                self.jd_service.extract_requirements,
                jd
            )

            candidate = candidate_future.result()

            job = job_future.result()

        # 3. Compare skills.

        print("Comparing candidate skills...")

        skill_match = self.skill_service.compare(
            candidate,
            job
        )

        profile_directory = (

            EXTRACTED_PROFILES_DIR / session_id
        )

        chunk_directory = (

            PROCESSED_DOCUMENTS_DIR

            / "candidates"

            / session_id
        )

        metadata = {

            "session_id": session_id,

            "resume_document_id": resume.document_id,

            "resume_file_name": resume.file_name,

            "resume_text_sha256": sha256(
                resume.text.encode("utf-8")
            ).hexdigest(),

            "jd_document_id": jd.document_id,

            "jd_file_name": jd.file_name,

            "jd_text_sha256": sha256(
                jd.text.encode("utf-8")
            ).hexdigest(),

            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "status": "preparing"
        }

        metadata_path = (
            profile_directory / "metadata.json"
        )

        self.save_json(
            metadata,
            metadata_path
        )

        try:

            # 4. Save extracted profiles.

            self.save_json(

                candidate.model_dump(mode="json"),

                profile_directory / "candidate_profile.json"
            )

            self.save_json(

                job.model_dump(mode="json"),

                profile_directory / "job_requirements.json"
            )

            self.save_json(

                skill_match.model_dump(mode="json"),

                profile_directory / "skill_match.json"
            )

            # 5. Chunk the same loaded documents.

            print("Creating document chunks...")

            resume_chunks = (
                self.document_service.process_document(

                    resume,

                    session_id
                )
            )

            jd_chunks = (
                self.document_service.process_document(

                    jd,

                    session_id
                )
            )

            self.save_documents(

                resume_chunks,

                chunk_directory / "resume_chunks.json"
            )

            self.save_documents(

                jd_chunks,

                chunk_directory / "jd_chunks.json"
            )

            # 6. Index candidate vectors.

            print("Indexing candidate documents...")

            indexing_result = (
                self.indexing_service.index_candidate(
                    session_id
                )
            )

            # 7. Register candidate in SQLite.

            self.repository.save_candidate(

                session_id=session_id,

                candidate_profile=candidate.model_dump(
                    mode="json"
                ),

                job_requirements=job.model_dump(
                    mode="json"
                ),

                skill_match=skill_match.model_dump(
                    mode="json"
                )
            )

            metadata["status"] = "ready"

            self.save_json(
                metadata,
                metadata_path
            )

        except Exception as error:

            metadata["status"] = "failed"

            metadata["error"] = type(error).__name__

            self.save_json(
                metadata,
                metadata_path
            )

            raise

        return {

            "session_id": session_id,

            "candidate_name": candidate.name,

            "job_title": job.job_title,

            "resume_chunks": len(resume_chunks),

            "jd_chunks": len(jd_chunks),

            "indexing": indexing_result,

            "status": "ready"
        }