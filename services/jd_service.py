from pathlib import Path
from llm import LLMService
from rag.document_loader import DocumentLoader
from schemas.document import ProcessedDocument
from schemas.job_description import JobRequirements
from prompts.extraction_prompt import JD_EXTRACTION_PROMPT
from utils.text_utils import clean_text, validate_text


class JDService:
    def __init__(self, llm: LLMService | None = None):
        self.loader = DocumentLoader()
        self.llm = llm

    def process_jd(self, file_path: str | Path) -> ProcessedDocument:
        return self.loader.load(file_path=file_path, document_type="job_description")

    def process_text(self, jd_text: str) -> ProcessedDocument:
        text = validate_text(clean_text(jd_text))
        return ProcessedDocument(
            document_type="job_description",
            file_name="manual_job_description",
            file_extension=".txt",
            file_size_bytes=len(jd_text.encode("utf-8")),
            text=text,
            page_count=None,
            character_count=len(text),
            word_count=len(text.split())
        )

    def extract_requirements(self, document: ProcessedDocument) -> JobRequirements:
        if document.document_type != "job_description":
            raise ValueError("Expected a job description document.")
        if self.llm is None:
            raise RuntimeError("LLM service is required.")
        return self.llm.generate_structured_response(
            user_prompt=document.text,
            system_prompt=JD_EXTRACTION_PROMPT,
            response_schema=JobRequirements
        )
