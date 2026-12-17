from config import ENABLE_FOLLOWUP_RAG

from llm import LLMService

from rag.embeddings import EmbeddingService

from rag.vector_store import VectorStore

from rag.rag_service import RAGService

from agents.followup_agent import FollowupAgent

from services.interview_service import InterviewService

from services.interview_runner import InterviewRunner


# ==========================================
# Select Item
# ==========================================

def select_item(items, label):

    if not items:

        print("No available items.")

        return None

    for index, item in enumerate(items, start=1):

        print(f"{index}. {item}")

    choice = input(
        f"\nSelect {label}: "
    ).strip()

    if not choice.isdigit():

        return None

    index = int(choice) - 1

    if not 0 <= index < len(items):

        return None

    return items[index]


# ==========================================
# Select Interview Plan
# ==========================================

def select_interview():

    sessions = InterviewService.list_candidate_sessions()

    print("\nAvailable candidate sessions:")

    session_id = select_item(
        sessions,
        "candidate session"
    )

    if session_id is None:

        return None

    candidate, job = InterviewService.load_session(
        session_id
    )

    print("\nCandidate:", candidate.name)

    print("Job Role:", job.job_title)

    plans = InterviewService.list_plans(
        session_id
    )

    print("\nAvailable interview plans:")

    interview_id = select_item(
        plans,
        "interview plan"
    )

    if interview_id is None:

        return None

    return InterviewService.load_plan(

        session_id,

        interview_id
    )


# ==========================================
# Display Progress
# ==========================================

def display_progress(result):

    progress = result["progress"]

    print("\nInterview Progress")

    print(
        "Main questions answered:",
        progress["answered_questions"]
    )

    print(
        "Main questions skipped:",
        progress["skipped_questions"]
    )

    print(
        "Main questions remaining:",
        progress["remaining_questions"]
    )

    print(
        "Follow-ups generated:",
        result["total_followups"]
    )

    print(
        "Follow-ups answered:",
        result["answered_followups"]
    )

    print(
        "Progress:",
        f'{progress["progress_percentage"]}%'
    )


# ==========================================
# Run Interview
# ==========================================

def run_interview(
    runner: InterviewRunner,
    plan
):

    result = runner.start_interview(plan)

    execution_id = result["execution_id"]

    print("\nExecution ID:", execution_id)

    try:

        runner.save_session(execution_id)

        while result["status"] == "in_progress":

            question = result["current_question"]

            progress = result["progress"]

            if question is None:

                raise RuntimeError("No active question.")

            print("\n" + "=" * 60)

            if question["question_kind"] == "followup":

                print(

                    f'QUESTION {question["sequence"]} '

                    f'- FOLLOW-UP {question["followup_number"]}'
                )

            else:

                print(

                    f'QUESTION {question["sequence"]} '

                    f'OF {progress["total_questions"]}'
                )

            print("=" * 60)

            print("\nAI Interviewer:")

            print(question["question"])

            print(

                "\nSuggested time:",

                question["estimated_minutes"],

                "minutes"
            )

            print("\nCommands: /skip or /exit")

            answer = input(
                "\nYour answer: "
            ).strip()

            if answer.lower() == "/exit":

                action = "cancel"

                answer = ""

            elif answer.lower() == "/skip":

                action = "skip"

                answer = ""

            elif not answer:

                print("Please provide an answer.")

                continue

            else:

                action = "answer"

                print("\nAnalyzing your response...")

            try:

                result = runner.submit_response(

                    execution_id=execution_id,

                    question_id=question["question_id"],

                    action=action,

                    answer=answer
                )

            except ValueError as error:

                print("Response error:", error)

                result = runner.get_public_status(
                    execution_id
                )

                continue

            runner.save_session(execution_id)

            display_progress(result)

    except (KeyboardInterrupt, EOFError):

        print("\nInterview interrupted.")

    finally:

        path = runner.save_session(execution_id)

        if path is not None:

            print("\nInterview session saved:", path)

    result = runner.get_public_status(
        execution_id
    )

    print("\n" + "=" * 60)

    print("INTERVIEW SUMMARY")

    print("=" * 60)

    print("Status:", result["status"])

    display_progress(result)

    print(
        "\nFormal answer evaluation "
        "will be added in Step 12."
    )


# ==========================================
# Main Application
# ==========================================

def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("DYNAMIC FOLLOW-UP INTERVIEW")

    print("=" * 60)

    print("\nDocker Required: No")

    print(
        "\nCandidate answers and technical context "
        "may be sent to OpenAI."
    )

    print(
        "Use fictional candidate data. "
        "API charges may apply."
    )

    consent = input(

        "\nContinue? (yes/no): "

    ).strip().lower()

    if consent != "yes":

        return

    llm = None

    vector_store = None

    rag_service = None

    try:

        llm = LLMService()

        if ENABLE_FOLLOWUP_RAG:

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

        followup_agent = FollowupAgent(

            llm=llm,

            rag_service=rag_service
        )

        runner = InterviewRunner(
            followup_agent
        )

        print("\nInterview agent initialized.")

        while True:

            print("\n" + "=" * 60)

            print("INTELLIGENT INTERVIEW MENU")

            print("=" * 60)

            print("1. Start intelligent interview")

            print("0. Exit")

            choice = input(
                "\nSelect option: "
            ).strip()

            if choice == "0":

                break

            if choice != "1":

                print("Invalid option.")

                continue

            try:

                plan = select_interview()

                if plan is not None:

                    run_interview(
                        runner,
                        plan
                    )

            except Exception as error:

                print(

                    "Interview operation failed:",

                    type(error).__name__
                )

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