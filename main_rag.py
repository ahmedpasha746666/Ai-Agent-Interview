import json
import logging

from config import (
    ENABLE_QUERY_REWRITING,
    ENABLE_RERANKING
)

from llm import LLMService

from schemas.rag import RetrievalRequest

from rag.embeddings import EmbeddingService
from rag.vector_store import VectorStore
from rag.rag_service import RAGService

from rag.processed_loader import (
    ProcessedDocumentLoader
)


logging.basicConfig(
    level=logging.WARNING
)


def select_session() -> str | None:

    loader = ProcessedDocumentLoader()

    sessions = loader.get_candidate_sessions()

    if not sessions:

        print("No candidate sessions found.")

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

        return None

    index = int(choice) - 1

    if not 0 <= index < len(sessions):

        return None

    return sessions[index]


def display_response(response):

    print("\n" + "=" * 60)

    print("RAG RESPONSE")

    print("=" * 60)

    print("\nOriginal Query:")

    print(response.query)

    print("\nSearch Queries:")

    for index, query in enumerate(
        response.rewritten_queries,
        start=1
    ):

        print(f"{index}. {query}")

    print("\nGenerated Answer:")

    print(response.answer)

    print("\nSource Citations:")

    for source in response.sources:

        print(
            f"[{source.citation_id}] "
            f"{source.source}"
        )

        print(
            "  Source Type:",
            source.source_type
        )

        if source.question_id:

            print(
                "  Question ID:",
                source.question_id
            )

        if source.chunk_index is not None:

            print(
                "  Chunk Index:",
                source.chunk_index
            )

        print(
            "  Similarity:",
            round(source.similarity_score, 4)
        )

        if source.rerank_score is not None:

            print(
                "  Rerank Score:",
                round(source.rerank_score, 4)
            )

    print("\nRetrieval Metrics:")

    metrics = {

        "retrieved_documents": (
            response.retrieved_count
        ),

        "context_documents": (
            response.context_document_count
        ),

        "cited_sources": len(
            response.sources
        ),

        "context_characters": (
            response.context_characters
        ),

        "latency_seconds": (
            response.latency_seconds
        ),

        "insufficient_context": (
            response.insufficient_context
        )
    }

    print(json.dumps(metrics, indent=4))


def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT - RAG")

    print("=" * 60)

    print("\nQdrant mode: Local")

    print("Docker required: No")

    print(
        "Query rewriting:",
        ENABLE_QUERY_REWRITING
    )

    print(
        "Reranking:",
        ENABLE_RERANKING
    )

    print(
        "\nThis is a developer-only application."
    )

    print(
        "Queries and retrieved context may be "
        "sent to OpenAI and incur API charges."
    )

    print(
        "Use fictional candidate documents only."
    )

    consent = input(
        "\nContinue? (yes/no): "
    ).strip().lower()

    if consent != "yes":

        return

    llm = None

    vector_store = None

    try:

        llm = LLMService()

        embeddings = EmbeddingService()

        vector_store = VectorStore(
            embeddings
        )

        vector_store.check_connection()

        vector_store.initialize_collections()

        rag_service = RAGService(

            llm=llm,

            embeddings=embeddings,

            vector_store=vector_store
        )

        modes = {

            "1": "resume",

            "2": "job_description",

            "3": "technical",

            "4": "interview",

            "5": "evaluation"
        }

        while True:

            print("\n" + "=" * 60)

            print("INTELLIGENT RAG MENU")

            print("=" * 60)

            print("1. Ask about candidate resume")

            print("2. Ask about job description")

            print("3. Search technical interview questions")

            print("4. Personalized interview preparation")

            print("5. Inspect evaluation reference (internal)")

            print("6. Collection statistics")

            print("0. Exit")

            choice = input(
                "\nSelect option: "
            ).strip()

            if choice == "0":

                break

            if choice == "6":

                print(
                    json.dumps(
                        vector_store.get_statistics(),
                        indent=4
                    )
                )

                continue

            if choice not in modes:

                print("Invalid option.")

                continue

            try:

                mode = modes[choice]

                session_id = None

                category = None

                difficulty = None

                question_id = None

                if mode in (

                    "resume",

                    "job_description",

                    "interview"
                ):

                    session_id = select_session()

                    if not session_id:

                        print("Invalid session.")

                        continue

                if mode in (
                    "technical",
                    "interview"
                ):

                    category = input(
                        "Category (Enter for all): "
                    ).strip().lower() or None

                    difficulty = input(
                        "Difficulty (Enter for all): "
                    ).strip().lower() or None

                if mode == "evaluation":

                    question_id = input(
                        "Enter question ID: "
                    ).strip().upper()

                    request = RetrievalRequest(

                        query="Retrieve evaluation reference",

                        mode="evaluation",

                        question_id=question_id
                    )

                    result = rag_service.retrieve_context(

                        request,

                        internal_evaluation=True
                    )

                    if not result["context"]:

                        print("Reference not found.")

                    else:

                        print(
                            json.dumps(

                                json.loads(
                                    result["context"]
                                ),

                                indent=4,

                                ensure_ascii=False
                            )
                        )

                    continue

                query = input(
                    "\nEnter your query: "
                ).strip()

                request = RetrievalRequest(

                    query=query,

                    mode=mode,

                    session_id=session_id,

                    category=category,

                    difficulty=difficulty
                )

                response = rag_service.answer(
                    request
                )

                display_response(response)

            except Exception as error:

                print(
                    f"Operation failed: "
                    f"{type(error).__name__}"
                )

    except (KeyboardInterrupt, EOFError):

        print("\nApplication stopped.")

    except Exception as error:

        print(
            f"Initialization failed: "
            f"{type(error).__name__}: {error}"
        )

    finally:

        if vector_store is not None:

            vector_store.close()

        if llm is not None:

            llm.close()

        print("Application closed.")


if __name__ == "__main__":

    main()