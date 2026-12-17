import json

from uuid import UUID

from config import (
    RESUME_DIR,
    JD_DIR,
    EXTRACTED_PROFILES_DIR,
    PROCESSED_DOCUMENTS_DIR
)

from services.document_service import DocumentService


def save_documents(documents, file_path):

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

    temporary_path = file_path.with_suffix(".tmp")

    temporary_path.write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary_path.replace(file_path)


def main():

    print("=" * 60)
    print("CANDIDATE SESSION REPAIR")
    print("=" * 60)

    session_id = str(UUID(input(
        "Enter extracted profile session ID: "
    ).strip()))

    profile_dir = EXTRACTED_PROFILES_DIR / session_id

    if not (profile_dir / "candidate_profile.json").is_file():
        raise FileNotFoundError("Candidate profile not found.")

    if not (profile_dir / "job_requirements.json").is_file():
        raise FileNotFoundError("Job requirements not found.")

    resume_path = RESUME_DIR / "sample_resume.txt"
    jd_path = JD_DIR / "sample_jd.txt"

    print("\nResume:", resume_path)
    print("Job description:", jd_path)

    print(
        "\nConfirm these are the same unchanged files "
        "used during profile extraction."
    )

    if input("Continue? (yes/no): ").strip().lower() != "yes":
        return

    output_dir = (
        PROCESSED_DOCUMENTS_DIR
        / "candidates"
        / session_id
    )

    if output_dir.exists():
        raise FileExistsError(
            "Processed session already exists. "
            "No files were overwritten."
        )

    service = DocumentService()

    print("\nProcessing candidate documents...")

    documents = service.prepare_candidate_documents(
        resume_path=resume_path,
        jd_path=jd_path,
        session_id=session_id
    )

    resume_chunks = documents["resume"]
    jd_chunks = documents["job_description"]

    save_documents(
        resume_chunks,
        output_dir / "resume_chunks.json"
    )

    save_documents(
        jd_chunks,
        output_dir / "jd_chunks.json"
    )

    print("\nSession repaired successfully.")

    print("Session ID:", session_id)
    print("Resume chunks:", len(resume_chunks))
    print("JD chunks:", len(jd_chunks))
    print("Saved directory:", output_dir)

    print("\nNext: Index this session into Qdrant.")


if __name__ == "__main__":
    main()