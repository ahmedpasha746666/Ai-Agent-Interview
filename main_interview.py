from collections import Counter

from config import (
    INTERVIEW_DIFFICULTY,
    INTERVIEW_DURATION_MINUTES,
    MAX_INTERVIEW_QUESTIONS,
    MAX_FOLLOWUP_QUESTIONS,
    INTERVIEW_LANGUAGE
)

from llm import LLMService

from rag.embeddings import EmbeddingService

from rag.vector_store import VectorStore

from rag.rag_service import RAGService

from rag.processed_loader import (
    ProcessedDocumentLoader
)

from schemas.interview import (
    InterviewSettings
)

from services.interview_service import (
    InterviewService
)


# ==========================================
# Select Candidate Session
# ==========================================

def select_session(
    service: InterviewService,
    require_indexed: bool = False
) -> str | None:

    sessions = service.list_candidate_sessions()

    if require_indexed:

        loader = ProcessedDocumentLoader()

        processed_sessions = set(
            loader.get_candidate_sessions()
        )

        sessions = [

            session

            for session in sessions

            if session in processed_sessions
        ]

    if not sessions:

        print(
            "\nNo matching candidate sessions found."
        )

        print(
            "Check extracted profiles and "
            "processed document session IDs."
        )

        return None

    print("\nAvailable candidate sessions:")

    for index, session_id in enumerate(
        sessions,
        start=1
    ):

        candidate, job = service.load_session(
            session_id
        )

        print(

            f"{index}. "

            f"{candidate.name or 'Unknown candidate'}"

            f" - {job.job_title or 'Unknown role'}"

        )

        print(f"   Session: {session_id}")

    choice = input(
        "\nSelect candidate: "
    ).strip()

    if not choice.isdigit():

        return None

    index = int(choice) - 1

    if not 0 <= index < len(sessions):

        return None

    return sessions[index]


# ==========================================
# Configure Interview
# ==========================================

def configure_interview() -> InterviewSettings:

    print("\nINTERVIEW CONFIGURATION")

    print("1. Beginner")
    print("2. Intermediate")
    print("3. Advanced")

    difficulty_map = {

        "1": "beginner",

        "2": "intermediate",

        "3": "advanced"
    }

    choice = input(

        f"Select difficulty "
        f"[{INTERVIEW_DIFFICULTY}]: "

    ).strip()

    if choice and choice not in difficulty_map:

        raise ValueError(
            "Invalid difficulty selection."
        )

    difficulty = difficulty_map.get(

        choice,

        INTERVIEW_DIFFICULTY.lower()
    )

    total_questions = int(

        input(

            f"Number of questions "
            f"[{MAX_INTERVIEW_QUESTIONS}]: "

        ).strip()

        or MAX_INTERVIEW_QUESTIONS
    )

    duration = int(

        input(

            f"Interview duration "
            f"[{INTERVIEW_DURATION_MINUTES}]: "

        ).strip()

        or INTERVIEW_DURATION_MINUTES
    )

    return InterviewSettings(

        difficulty=difficulty,

        duration_minutes=duration,

        total_questions=total_questions,

        max_followups=MAX_FOLLOWUP_QUESTIONS,

        language=INTERVIEW_LANGUAGE
    )


# ==========================================
# Display Interview Plan
# ==========================================

def display_plan(plan):

    print("\n" + "=" * 60)

    print("GENERATED INTERVIEW PLAN")

    print("=" * 60)

    print("Interview ID:", plan.interview_id)

    print("Candidate:", plan.candidate_name)

    print("Job Role:", plan.job_title)

    print(
        "Difficulty:",
        plan.settings.difficulty
    )

    print(
        "Duration:",
        plan.settings.duration_minutes,
        "minutes"
    )

    print(
        "Total Questions:",
        len(plan.questions)
    )

    print("\nINTERVIEW OBJECTIVE")

    print(plan.strategy.interview_objective)

    print("\nINTERVIEW TOPICS")

    for topic in plan.strategy.topics:

        print(

            f"- {topic.topic} "

            f"({topic.priority.upper()})"

        )

        print(f"  Reason: {topic.reason}")

    print("\nINTERVIEW QUESTIONS")

    for question in plan.questions:

        print("\n" + "-" * 50)

        print(

            f"Question {question.sequence}: "

            f"{question.question_type}"

        )

        print(
            "Difficulty:",
            question.difficulty
        )

        print("Topic:", question.topic)

        print(
            "Estimated time:",
            question.estimated_minutes,
            "minutes"
        )

        print("\n", question.question)

        print(
            "Sources:",
            ", ".join(question.source_ids)
            or "No direct RAG citation"
        )

    print("\nQUESTION DISTRIBUTION")

    distribution = Counter(

        question.question_type

        for question in plan.questions
    )

    for question_type, count in distribution.items():

        print(f"{question_type}: {count}")

    print("\nRAG SOURCES")

    for source in plan.sources:

        print(

            f"[{source.source_id}] "

            f"{source.source} "

            f"({source.source_type})"

        )


# ==========================================
# Select Existing Interview Plan
# ==========================================

def select_plan(
    service: InterviewService
):

    session_id = select_session(service)

    if not session_id:

        return None

    plans = service.list_plans(
        session_id
    )

    if not plans:

        print("No saved interview plans.")

        return None

    for index, interview_id in enumerate(
        plans,
        start=1
    ):

        print(f"{index}. {interview_id}")

    choice = input(
        "\nSelect interview: "
    ).strip()

    if not choice.isdigit():

        return None

    index = int(choice) - 1

    if not 0 <= index < len(plans):

        return None

    return service.load_plan(

        session_id,

        plans[index]
    )


# ==========================================
# Main Application
# ==========================================

def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("INTERVIEW PLANNING AND QUESTION GENERATION")

    print("=" * 60)

    print("\nQdrant Mode: Local")

    print("Docker Required: No")

    print(
        "\nDeveloper-only application. "
        "Candidate profile and retrieved context "
        "may be sent to OpenAI."
    )

    print(
        "API charges may apply. "
        "Use fictional candidate data."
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

        interview_service = InterviewService(

            llm=llm,

            rag_service=rag_service
        )

        while True:

            print("\n" + "=" * 60)

            print("INTERVIEW AGENT MENU")

            print("=" * 60)

            print("1. Create new interview")

            print("2. View saved interview")

            print("3. Preview candidate-facing question")

            print("4. List candidate sessions")

            print("0. Exit")

            choice = input(

                "\nSelect option: "

            ).strip()

            if choice == "0":

                break

            try:

                if choice == "1":

                    session_id = select_session(

                        interview_service,

                        require_indexed=True
                    )

                    if not session_id:

                        continue

                    settings = configure_interview()

                    plan = interview_service.create_interview(

                        session_id=session_id,

                        settings=settings
                    )

                    display_plan(plan)

                elif choice == "2":

                    plan = select_plan(
                        interview_service
                    )

                    if plan:

                        display_plan(plan)

                elif choice == "3":

                    plan = select_plan(
                        interview_service
                    )

                    if not plan:

                        continue

                    sequence = int(

                        input(
                            "Question number: "
                        ).strip()
                    )

                    question = (
                        interview_service.get_public_question(

                            plan,

                            sequence
                        )
                    )

                    print("\nINTERVIEW QUESTION")

                    print(question["question"])

                    print(

                        "Estimated minutes:",

                        question["estimated_minutes"]
                    )

                elif choice == "4":

                    sessions = (
                        interview_service
                        .list_candidate_sessions()
                    )

                    for session_id in sessions:

                        print(session_id)

                else:

                    print("Invalid option.")

            except Exception as error:

                print(

                    "Operation failed:",

                    type(error).__name__
                )

                if isinstance(
                    error,
                    (ValueError, FileNotFoundError)
                ):

                    print(str(error))

    except (KeyboardInterrupt, EOFError):

        print("\nApplication stopped.")

    except Exception as error:

        print(

            "Initialization failed:",

            type(error).__name__,

            str(error)
        )

    finally:

        if vector_store is not None:

            vector_store.close()

        if llm is not None:

            llm.close()

        print("\nApplication closed.")


if __name__ == "__main__":

    main()