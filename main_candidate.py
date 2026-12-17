from config import RESUME_DIR, JD_DIR

from llm import LLMService

from rag.embeddings import EmbeddingService

from rag.vector_store import VectorStore

from database.connection import initialize_database

from services.candidate_session_service import (
    CandidateSessionService
)


def main():

    print("=" * 60)

    print("UNIFIED CANDIDATE SESSION PREPARATION")

    print("=" * 60)

    print(
        "\nResume and JD text may be sent to OpenAI."
    )

    print("Use fictional data. API charges may apply.")

    consent = input(
        "\nContinue? (yes/no): "
    ).strip().lower()

    if consent != "yes":

        return

    llm = None

    vector_store = None

    try:

        initialize_database()

        llm = LLMService()

        embeddings = EmbeddingService()

        vector_store = VectorStore(embeddings)

        vector_store.check_connection()

        vector_store.initialize_collections()

        service = CandidateSessionService(

            llm,

            vector_store
        )

        resume_path = input(

            "\nResume file path "

            "(Enter for sample resume): "

        ).strip().strip('"')

        jd_path = input(

            "JD file path "

            "(Enter for sample JD): "

        ).strip().strip('"')

        if not resume_path:

            resume_path = (
                RESUME_DIR / "sample_resume.txt"
            )

        if not jd_path:

            jd_path = (
                JD_DIR / "sample_jd.txt"
            )

        result = service.create_session(

            resume_path,

            jd_path
        )

        print("\nCandidate preparation completed.")

        for key, value in result.items():

            print(f"{key}: {value}")

        print(

            "\nUse this session ID in "

            "main_interview.py to generate a plan."
        )

    except Exception as error:

        print(

            "Candidate preparation failed:",

            type(error).__name__,

            str(error)
        )

    finally:

        if vector_store is not None:

            vector_store.close()

        if llm is not None:

            llm.close()


if __name__ == "__main__":

    main()