import json

from rag.embeddings import EmbeddingService
from rag.vector_store import VectorStore

from services.indexing_service import (
    IndexingService
)


def display_results(results: list[dict]):

    if not results:

        print("\nNo matching documents found.")

        return

    for index, result in enumerate(
        results,
        start=1
    ):

        metadata = result["metadata"]

        print("\n" + "=" * 60)

        print(f"Result {index}")

        print(
            f"Similarity Score: "
            f"{result['score']:.4f}"
        )

        print(
            "Source:",
            metadata.get("source")
        )

        print(
            "Source Type:",
            metadata.get("source_type")
        )

        print(
            "Question ID:",
            metadata.get("question_id", "N/A")
        )

        print(
            "Difficulty:",
            metadata.get("difficulty", "N/A")
        )

        print(
            "Session ID:",
            metadata.get("session_id", "Global")
        )

        print("\nContent:")

        print(result["page_content"])


def select_session(
    indexing_service: IndexingService
) -> str | None:

    sessions = (
        indexing_service.get_candidate_sessions()
    )

    if not sessions:

        print("\nNo candidate sessions found.")

        print("Run python main_chunking.py first.")

        return None

    print("\nAvailable candidate sessions:")

    for index, session in enumerate(
        sessions,
        start=1
    ):

        print(f"{index}. {session}")

    choice = input(
        "\nSelect session number: "
    ).strip()

    if not choice.isdigit():

        print("Invalid session selection.")

        return None

    index = int(choice) - 1

    if not 0 <= index < len(sessions):

        print("Invalid session selection.")

        return None

    return sessions[index]


def main():

    print("=" * 60)

    print("AI INTERVIEW AGENT - VECTOR DATABASE")

    print("=" * 60)

    print("Use fictional candidate data for development.")

    vector_store = None

    try:

        # Initialize embedding model

        embeddings = EmbeddingService()

        print(
            json.dumps(
                embeddings.get_model_info(),
                indent=4
            )
        )

        # Initialize Qdrant

        vector_store = VectorStore(embeddings)

        vector_store.check_connection()

        vector_store.initialize_collections()

        indexing_service = IndexingService(
            vector_store
        )

        while True:

            print("\n" + "=" * 60)

            print("VECTOR DATABASE MENU")

            print("=" * 60)

            print("1. Index technical knowledge base")

            print("2. Index candidate resume and JD")

            print("3. Search technical questions")

            print("4. Search evaluation references")

            print("5. Search candidate documents")

            print("6. Collection statistics")

            print("7. Embedding model information")

            print("0. Exit")

            choice = input(
                "\nSelect option: "
            ).strip()

            try:

                if choice == "1":

                    result = (
                        indexing_service.index_knowledge_base()
                    )

                    print(
                        json.dumps(result, indent=4)
                    )

                elif choice == "2":

                    session_id = select_session(
                        indexing_service
                    )

                    if session_id:

                        result = (
                            indexing_service.index_candidate(
                                session_id
                            )
                        )

                        print(
                            json.dumps(result, indent=4)
                        )

                elif choice in ("3", "4"):

                    query = input(
                        "\nEnter search query: "
                    ).strip()

                    category = input(
                        "Category (Enter for all): "
                    ).strip().lower()

                    difficulty = input(
                        "Difficulty (Enter for all): "
                    ).strip().lower()

                    collection_type = (
                        "questions"
                        if choice == "3"
                        else "evaluations"
                    )

                    results = vector_store.search(

                        query=query,

                        collection_type=collection_type,

                        category=category or None,

                        difficulty=difficulty or None
                    )

                    display_results(results)

                elif choice == "5":

                    session_id = select_session(
                        indexing_service
                    )

                    if not session_id:

                        continue

                    query = input(
                        "\nEnter search query: "
                    ).strip()

                    source_type = input(
                        "Source (resume/job_description/all): "
                    ).strip().lower()

                    results = vector_store.search(

                        query=query,

                        collection_type="candidates",

                        session_id=session_id,

                        source_type=(
                            None
                            if source_type in ("", "all")
                            else source_type
                        )
                    )

                    display_results(results)

                elif choice == "6":

                    print(

                        json.dumps(

                            vector_store.get_statistics(),

                            indent=4
                        )
                    )

                elif choice == "7":

                    print(

                        json.dumps(

                            embeddings.get_model_info(),

                            indent=4
                        )
                    )

                elif choice == "0":

                    print("Application closed.")

                    break

                else:

                    print("Invalid option.")

            except Exception as error:

                print(
                    f"Operation failed: "
                    f"{type(error).__name__}: {error}"
                )

    except (KeyboardInterrupt, EOFError):

        print("\nApplication closed.")

    except Exception as error:

        print(
            f"Initialization failed: "
            f"{type(error).__name__}: {error}"
        )

    finally:

        if vector_store is not None:

            vector_store.close()


if __name__ == "__main__":

    main()