import json

from uuid import uuid4
from pathlib import Path
from collections import Counter

from langchain_core.documents import Document

from config import (
    RESUME_DIR,
    JD_DIR,
    PROCESSED_DOCUMENTS_DIR
)

from services.document_service import (
    DocumentService
)


# ==========================================
# Save Documents as JSON
# ==========================================

def save_documents(
    documents: list[Document],
    file_path: Path
):

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    data = [

        {
            "id": document.id,

            "page_content": document.page_content,

            "metadata": document.metadata
        }

        for document in documents
    ]

    temp_path = file_path.with_suffix(".tmp")

    temp_path.write_text(

        json.dumps(
            data,
            indent=4,
            ensure_ascii=False
        ),

        encoding="utf-8"
    )

    temp_path.replace(file_path)


# ==========================================
# Display Chunk Information
# ==========================================

def display_chunks(
    title: str,
    chunks: list[Document],
    preview_count: int = 2
):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)

    print("Total documents:", len(chunks))

    for index, chunk in enumerate(
        chunks[:preview_count],
        start=1
    ):

        print(f"\n--- Document {index} ---")

        print("ID:", chunk.id)

        print("\nMetadata:")

        print(
            json.dumps(
                chunk.metadata,
                indent=4
            )
        )

        print("\nContent Preview:")

        print(chunk.page_content[:500])


# ==========================================
# Display Statistics
# ==========================================

def display_statistics(
    documents: list[Document]
):

    source_counts = Counter(

        document.metadata["source_type"]

        for document in documents
    )

    content_counts = Counter(

        document.metadata["content_type"]

        for document in documents
    )

    total_characters = sum(

        len(document.page_content)

        for document in documents
    )

    statistics = {

        "total_documents": len(documents),

        "source_distribution": dict(
            source_counts
        ),

        "content_distribution": dict(
            content_counts
        ),

        "total_characters": total_characters
    }

    print("\n" + "=" * 60)

    print("DOCUMENT PROCESSING STATISTICS")

    print("=" * 60)

    print(
        json.dumps(
            statistics,
            indent=4
        )
    )


# ==========================================
# Main Application
# ==========================================

def main():

    print("=" * 60)

    print("AI INTERVIEW AGENT - RAG DOCUMENT PROCESSING")

    print("=" * 60)

    print("\nUse fictional candidate data for development.")

    session_id = str(uuid4())

    print("\nSession ID:", session_id)

    service = DocumentService()

    resume_path = RESUME_DIR / "sample_resume.txt"

    jd_path = JD_DIR / "sample_jd.txt"

    try:

        # Process candidate documents

        print("\nProcessing resume and JD...")

        candidate_documents = (
            service.prepare_candidate_documents(

                resume_path=resume_path,

                jd_path=jd_path,

                session_id=session_id
            )
        )

        resume_chunks = candidate_documents[
            "resume"
        ]

        jd_chunks = candidate_documents[
            "job_description"
        ]

        # Process technical knowledge

        print("Processing technical knowledge base...")

        knowledge_documents = (
            service.process_knowledge_base()
        )

        question_documents = [

            document

            for document in knowledge_documents

            if document.metadata["content_type"]
            == "interview_question"
        ]

        evaluation_documents = [

            document

            for document in knowledge_documents

            if document.metadata["content_type"]
            == "answer_evaluation"
        ]

        # Combine documents for statistics

        all_documents = (

            resume_chunks

            + jd_chunks

            + knowledge_documents
        )

        document_ids = [

            document.id

            for document in all_documents
        ]

        if len(document_ids) != len(set(document_ids)):

            raise ValueError(
                "Duplicate chunk IDs detected."
            )

        # Display previews

        display_chunks(
            "RESUME CHUNKS",
            resume_chunks
        )

        display_chunks(
            "JOB DESCRIPTION CHUNKS",
            jd_chunks
        )

        display_chunks(
            "TECHNICAL QUESTION DOCUMENTS",
            question_documents,
            preview_count=1
        )

        # Candidate-specific output directory

        candidate_dir = (

            PROCESSED_DOCUMENTS_DIR

            / "candidates"

            / session_id
        )

        # Shared technical knowledge directory

        knowledge_dir = (

            PROCESSED_DOCUMENTS_DIR

            / "knowledge_base"
        )

        # Save candidate chunks

        save_documents(

            resume_chunks,

            candidate_dir / "resume_chunks.json"
        )

        save_documents(

            jd_chunks,

            candidate_dir / "jd_chunks.json"
        )

        # Save technical knowledge separately

        save_documents(

            question_documents,

            knowledge_dir / "question_documents.json"
        )

        save_documents(

            evaluation_documents,

            knowledge_dir / "evaluation_documents.json"
        )

        display_statistics(all_documents)

        print("\nProcessing completed successfully!")

        print("Candidate documents:", candidate_dir)

        print("Knowledge documents:", knowledge_dir)

        print("Documents are ready for embeddings.")

    except Exception as error:

        print(
            f"Processing failed: "
            f"{type(error).__name__}: {error}"
        )


if __name__ == "__main__":

    main()