from config import RESUME_DIR, JD_DIR

from services.resume_service import ResumeService
from services.jd_service import JDService


def display_document(document):

    print("\n" + "=" * 60)

    print("DOCUMENT INFORMATION")

    print("=" * 60)

    print("Document ID:", document.document_id)

    print("Document Type:", document.document_type)

    print("File Name:", document.file_name)

    print("File Extension:", document.file_extension)

    print(
        "File Size:",
        document.file_size_bytes,
        "bytes"
    )

    print(
        "Pages:",
        document.page_count
        if document.page_count is not None
        else "N/A"
    )

    print("Characters:", document.character_count)

    print("Words:", document.word_count)

    print("\n--- Extracted Text ---\n")

    print(document.text)


def main():

    resume_service = ResumeService()

    jd_service = JDService()

    resume_path = RESUME_DIR / "sample_resume.txt"

    jd_path = JD_DIR / "sample_jd.txt"

    try:

        # Process resume

        print("\nProcessing Resume...")

        resume = resume_service.process_resume(
            resume_path
        )

        display_document(resume)

        # Process job description

        print("\nProcessing Job Description...")

        jd = jd_service.process_jd(jd_path)

        display_document(jd)

        print("\n" + "=" * 60)

        print("Both documents processed successfully.")

        print("Documents are ready for LLM extraction.")

        print("=" * 60)

    except Exception as error:

        print(
            f"Processing failed: "
            f"{type(error).__name__}: {error}"
        )


if __name__ == "__main__":

    main()