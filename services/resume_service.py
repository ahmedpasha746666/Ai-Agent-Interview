from pathlib import Path
from llm import LLMService
from rag.document_loader import DocumentLoader
from schemas.document import ProcessedDocument
from schemas.candidate import CandidateProfile
from prompts.extraction_prompt import RESUME_EXTRACTION_PROMPT


class ResumeService:
    def __init__(self, llm: LLMService | None = None):
        self.loader = DocumentLoader()
        self.llm = llm

    def process_resume(self, file_path: str | Path) -> ProcessedDocument:
        return self.loader.load(file_path=file_path, document_type="resume")

    def extract_profile(self, document: ProcessedDocument) -> CandidateProfile:
        if document.document_type != "resume":
            raise ValueError("Expected a resume document.")
        if self.llm is None:
            raise RuntimeError("LLM service is required.")
        return self.llm.generate_structured_response(
            user_prompt=document.text,
            system_prompt=RESUME_EXTRACTION_PROMPT,
            response_schema=CandidateProfile
        )
