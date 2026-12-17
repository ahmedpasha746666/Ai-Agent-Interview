from config import ENABLE_EVALUATION_RAG

from llm import LLMService

from rag.embeddings import EmbeddingService

from rag.vector_store import VectorStore

from rag.rag_service import RAGService

from agents.evaluation_agent import EvaluationAgent

from agents.evaluation_workflow import (
    build_evaluation_workflow
)

from services.interview_service import InterviewService

from services.evaluation_service import EvaluationService

from schemas.evaluation import InterviewEvaluation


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
# Select Saved Interview
# ==========================================

def select_execution(service):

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

    executions = service.list_executions(

        session_id,

        interview_id
    )

    completed = []

    for execution_id in executions:

        try:

            service.load_session(

                session_id,

                interview_id,

                execution_id
            )

            completed.append(execution_id)

        except (ValueError, FileNotFoundError, KeyError):

            continue

    print("\nCompleted interview executions:")

    execution_id = select_item(
        completed,
        "interview execution"
    )

    if execution_id is None:

        return None

    return service.prepare_evaluation(

        session_id,

        interview_id,

        execution_id
    )


# ==========================================
# Display Evaluation
# ==========================================

def display_evaluation(
    result: InterviewEvaluation
):

    print("\n" + "=" * 60)

    print("INTERVIEW EVALUATION RESULT")

    print("=" * 60)

    print("Evaluation ID:", result.evaluation_id)

    print("Status:", result.status)

    score = (

        f"{result.overall_score:.2f}/100"

        if result.overall_score is not None

        else "Unavailable"
    )

    print("\nOverall score:", score)

    print(

        "Evaluation coverage:",

        f"{result.evaluation_coverage}%"
    )

    print(

        "Scored main questions:",

        f"{result.scored_main_questions}/"
        f"{result.total_main_questions}"
    )

    print("Evaluated answers:", result.evaluated_answers)

    print("Skipped answers:", result.skipped_answers)

    print("Failed evaluations:", result.failed_answers)

    # ======================================
    # Individual Question Results
    # ======================================

    print("\nQUESTION-WISE EVALUATION")

    print("-" * 60)

    for item in result.answer_evaluations:

        label = f"Question {item.sequence}"

        if item.question_kind == "followup":

            label += f" - Follow-up {item.followup_number}"

        print(f"\n{label}")

        print("Question:", item.question)

        print("Status:", item.status)

        print("Score:", item.weighted_score)

        print("Reference used:", item.reference_used)

        if item.metrics is not None:

            for name, value in item.metrics.model_dump().items():

                print(

                    f"  {name.replace('_', ' ').title()}:"

                    f" {value}/100"
                )

        print("Feedback:", item.feedback)

    # ======================================
    # Skill-wise Results
    # ======================================

    print("\nSKILL-WISE PERFORMANCE")

    print("-" * 60)

    for skill in result.skill_evaluations:

        score = (

            f"{skill.average_score:.2f}/100"

            if skill.average_score is not None

            else "Unavailable"
        )

        print(

            f"{skill.skill}: {score} "

            f"({skill.scored_questions}/"

            f"{skill.total_questions} scored)"
        )

    # ======================================
    # Strengths
    # ======================================

    print("\nSTRENGTHS")

    print("-" * 60)

    for item in result.strengths:

        print("-", item)

    # ======================================
    # Improvement Areas
    # ======================================

    print("\nIMPROVEMENT AREAS")

    print("-" * 60)

    for item in result.improvement_areas:

        print("-", item)

    print(

        "\nThese scores are AI-generated "

        "technical coaching estimates."
    )

    if result.status != "completed":

        print(

            "Some answers were skipped or could not "

            "be evaluated. Interpret scores with coverage."
        )


# ==========================================
# Main Application
# ==========================================

def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("ANSWER EVALUATION AND SCORING")

    print("=" * 60)

    print("\nDocker Required: No")

    print(

        "\nCandidate answers and technical rubrics "

        "may be sent to OpenAI."
    )

    print("Use fictional data. API charges may apply.")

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

        if ENABLE_EVALUATION_RAG:

            try:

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

            except Exception as error:

                print(

                    "RAG initialization unavailable:",

                    type(error).__name__
                )

                print(

                    "Continuing with question-specific "

                    "evaluation criteria."
                )

                if vector_store is not None:

                    vector_store.close()

                    vector_store = None

        agent = EvaluationAgent(

            llm=llm,

            rag_service=rag_service
        )

        service = EvaluationService()

        graph = build_evaluation_workflow(

            agent,

            service
        )

        print("\nEvaluation agent initialized.")

        while True:

            print("\n" + "=" * 60)

            print("EVALUATION MENU")

            print("=" * 60)

            print("1. Evaluate completed interview")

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

                data = select_execution(service)

                if data is None:

                    continue

                print(

                    "\nTotal answer records:",

                    len(data["answers"])
                )

                initial_state = {

                    **data,

                    "current_index": 0,

                    "evaluations": [],

                    "result": None,

                    "saved_path": None
                }

                result = graph.invoke(

                    initial_state,

                    config={

                        "recursion_limit": (
                            len(data["answers"]) + 20
                        )
                    }
                )

                evaluation = (
                    InterviewEvaluation.model_validate(
                        result["result"]
                    )
                )

                display_evaluation(evaluation)

                if result["saved_path"]:

                    print(

                        "\nEvaluation saved:",

                        result["saved_path"]
                    )

            except Exception as error:

                print(

                    "Evaluation operation failed:",

                    type(error).__name__,

                    str(error)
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