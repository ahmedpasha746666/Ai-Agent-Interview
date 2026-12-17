from pathlib import Path

from pypdf import PdfReader
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from config import MAX_PDF_PAGES

from schemas.document import ProcessedDocument

from utils.file_utils import validate_file

from utils.text_utils import (
    clean_text,
    validate_text
)


class DocumentLoader:

    # ======================================
    # PDF Loader
    # ======================================

    @staticmethod
    def load_pdf(file_path: Path):

        reader = PdfReader(str(file_path))

        if reader.is_encrypted:
            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        page_count = len(reader.pages)

        if page_count > MAX_PDF_PAGES:
            raise ValueError(
                "PDF exceeds the maximum page limit."
            )

        pages = []

        for page in reader.pages:

            page_text = page.extract_text() or ""

            pages.append(page_text)

        text = "\n\n".join(pages)

        return text, page_count

    # ======================================
    # DOCX Loader
    # ======================================

    @staticmethod
    def load_docx(file_path: Path):

        document = Document(str(file_path))

        content = []

        # Extract paragraphs and tables
        # in their original document order

        for element in document.element.body:

            if element.tag.endswith("}p"):

                paragraph = Paragraph(
                    element,
                    document
                )

                if paragraph.text.strip():
                    content.append(paragraph.text)

            elif element.tag.endswith("}tbl"):

                table = Table(element, document)

                for row in table.rows:

                    cells = [
                        cell.text.strip()
                        for cell in row.cells
                    ]

                    content.append(
                        " | ".join(cells)
                    )

        text = "\n\n".join(content)

        return text, None

    # ======================================
    # TXT Loader
    # ======================================

    @staticmethod
    def load_txt(file_path: Path):

        text = file_path.read_text(
            encoding="utf-8-sig"
        )

        return text, None

    # ======================================
    # Main Document Loader
    # ======================================

    def load(
        self,
        file_path: str | Path,
        document_type: str
    ) -> ProcessedDocument:

        path = validate_file(file_path)

        extension = path.suffix.lower()

        if extension == ".pdf":

            text, page_count = self.load_pdf(path)

        elif extension == ".docx":

            text, page_count = self.load_docx(path)

        elif extension == ".txt":

            text, page_count = self.load_txt(path)

        else:

            raise ValueError(
                "Unsupported document format."
            )

        text = clean_text(text)

        text = validate_text(text)

        return ProcessedDocument(
            document_type=document_type,
            file_name=path.name,
            file_extension=extension,
            file_size_bytes=path.stat().st_size,
            text=text,
            page_count=page_count,
            character_count=len(text),
            word_count=len(text.split())
        )