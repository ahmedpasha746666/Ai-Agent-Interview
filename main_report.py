import os

from config import ENABLE_AI_FEEDBACK

from llm import LLMService

from services.interview_service import (
    InterviewService
)

from services.report_data_service import (
    ReportDataService
)

from services.report_service import (
    ReportService
)


# ==========================================
# Select Item
# ==========================================

def select_item(items):

    if not items:

        print("No records available.")

        return None

    while True:

        choice = input(
            "\nSelect number (0 to cancel): "
        ).strip()

        if choice == "0":

            return None

        if choice.isdigit():

            index = int(choice) - 1

            if 0 <= index < len(items):

                return items[index]

        print("Invalid selection.")


# ==========================================
# Select Saved Evaluation
# ==========================================

def select_evaluation():

    evaluations = (
        ReportDataService.list_evaluations()
    )

    if not evaluations:

        print(
            "\nNo saved evaluations found."
        )

        print(
            "Complete an interview and run "
            "main_evaluation.py first."
        )

        return None

    print("\nAVAILABLE INTERVIEW EVALUATIONS")

    print("=" * 60)

    for index, evaluation in enumerate(
        evaluations,
        start=1
    ):

        try:

            candidate, job = (
                InterviewService.load_session(
                    evaluation.session_id
                )
            )

            candidate_name = (
                candidate.name or "Candidate"
            )

            job_title = (
                job.job_title or "Technical Role"
            )

        except Exception:

            candidate_name = "Unavailable"

            job_title = "Unavailable"

        score = (
            f"{evaluation.overall_score:.2f}/100"
            if evaluation.overall_score is not None
            else "N/A"
        )

        print(f"\n{index}. {candidate_name}")

        print("   Role:", job_title)

        print("   Score:", score)

        print(
            "   Status:",
            evaluation.status
        )

        print(
            "   Execution:",
            evaluation.execution_id
        )

        print(
            "   Evaluation:",
            evaluation.evaluation_id
        )

        print(
            "   Date:",
            evaluation.created_at
        )

    return select_item(evaluations)


# ==========================================
# Display Report Summary
# ==========================================

def display_report(report):

    print("\n" + "=" * 60)

    print("FINAL INTERVIEW REPORT")

    print("=" * 60)

    print("Candidate:", report.candidate_name)

    print("Job title:", report.job_title)

    print("Report ID:", report.report_id)

    print(
        "Overall score:",
        report.overall_score
        if report.overall_score is not None
        else "N/A"
    )

    print(
        "Evaluation status:",
        report.evaluation_status
    )

    print(
        "Scored main questions:",
        f"{report.scored_main_questions}/"
        f"{report.total_main_questions}"
    )

    print(
        "Evaluated answers:",
        report.evaluated_answers
    )

    print(
        "Skipped answers:",
        report.skipped_answers
    )

    print(
        "Failed evaluations:",
        report.failed_answers
    )

    print(
        "Feedback source:",
        report.feedback_source
    )

    feedback = report.personalized_feedback

    print("\nEXECUTIVE SUMMARY")

    print(feedback.executive_summary)

    print("\nSKILL-WISE SCORES")

    for skill in report.skill_scores:

        score = skill.get(
            "average_score"
        )

        score_text = (
            f"{score:.2f}/100"
            if score is not None
            else "N/A"
        )

        print(
            f"- {skill['skill']}: {score_text}"
        )

    print("\nSTRENGTHS")

    for item in feedback.strengths:

        print(
            f"- {item.title}: "
            f"{item.description}"
        )

    print("\nIMPROVEMENT AREAS")

    for item in feedback.improvement_areas:

        print(
            f"- {item.title}: "
            f"{item.description}"
        )

    print("\nMISSING CONCEPTS")

    for concept in report.missing_concepts:

        print("-", concept)

    print("\nPERSONALIZED LEARNING ROADMAP")

    for week in feedback.learning_roadmap:

        print(
            f"\nWeek {week.week}: "
            f"{week.focus_area}"
        )

        for task in week.practical_tasks:

            print("  -", task)

        print(
            "  Outcome:",
            week.expected_outcome
        )

    if report.voice_statistics:

        print("\nVOICE PERFORMANCE")

        for key, value in (
            report.voice_statistics.items()
        ):

            print(

                key.replace(
                    "_",
                    " "
                ).title(),

                ":",

                value
            )

    print("\n", report.disclaimer)


# ==========================================
# Generate New Report
# ==========================================

def generate_report(service):

    evaluation = select_evaluation()

    if evaluation is None:

        return

    if evaluation.status != "completed":

        print(
            "\nWarning: Evaluation is incomplete "
            "or unavailable."
        )

        print(
            "The report will preserve its actual "
            "coverage and status."
        )

        choice = input(
            "Continue? (yes/no): "
        ).strip().lower()

        if choice != "yes":

            return

    result = service.generate_report(
        evaluation
    )

    display_report(
        result["report"]
    )

    print("\nREPORT GENERATED SUCCESSFULLY")

    print("PDF:", result["pdf_path"])

    print("JSON:", result["json_path"])

    print("Report ID:", result["report_id"])

    open_pdf = input(
        "\nOpen PDF report? (yes/no): "
    ).strip().lower()

    if open_pdf == "yes":

        if os.name == "nt":

            os.startfile(
                result["pdf_path"]
            )

        else:

            print(
                "Open the PDF using the displayed path."
            )


# ==========================================
# Select Existing Report
# ==========================================

def select_report(service):

    records = service.list_reports()

    if not records:

        print("No reports generated yet.")

        return None

    print("\nREPORT HISTORY")

    print("=" * 60)

    for index, record in enumerate(
        records,
        start=1
    ):

        print(
            f"\n{index}. "
            f"{record['candidate_name']}"
        )

        print(
            "   Role:",
            record["job_title"]
        )

        print(
            "   Score:",
            record["overall_score"]
        )

        print(
            "   Report ID:",
            record["report_id"]
        )

        print(
            "   Created:",
            record["created_at"]
        )

    return select_item(records)


# ==========================================
# Main Menu
# ==========================================

def run_menu(service):

    while True:

        print("\n" + "=" * 60)

        print("INTERVIEW REPORT GENERATION")

        print("=" * 60)

        print("1. Generate new interview report")

        print("2. View report history")

        print("3. View saved report summary")

        print("4. Open saved PDF report")

        print("5. Show saved report file paths")

        print("6. List available evaluations")

        print("0. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                generate_report(service)

            elif choice == "2":

                records = service.list_reports()

                if not records:

                    print("No report history.")

                for record in records:

                    print("\n", record)

            elif choice == "3":

                record = select_report(service)

                if record:

                    report = service.load_report(
                        record["report_id"]
                    )

                    display_report(report)

            elif choice == "4":

                record = select_report(service)

                if record:

                    paths = service.get_report_paths(
                        record["report_id"]
                    )

                    if os.name == "nt":

                        os.startfile(
                            paths["pdf_path"]
                        )

                    else:

                        print(paths["pdf_path"])

            elif choice == "5":

                record = select_report(service)

                if record:

                    paths = service.get_report_paths(
                        record["report_id"]
                    )

                    print(
                        "PDF:",
                        paths["pdf_path"]
                    )

                    print(
                        "JSON:",
                        paths["json_path"]
                    )

            elif choice == "6":

                for item in (
                    ReportDataService
                    .list_evaluations()
                ):

                    print(
                        item.evaluation_id,
                        item.execution_id,
                        item.overall_score,
                        item.status
                    )

            elif choice == "0":

                break

            else:

                print("Invalid option.")

        except Exception as error:

            print(

                "\nOperation failed:",

                type(error).__name__,

                str(error)
            )


# ==========================================
# Initialize Application
# ==========================================

def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("FINAL FEEDBACK AND REPORT GENERATION")

    print("=" * 60)

    print("PDF Generator: ReportLab")

    print("Structured Report: Pydantic")

    print("Database: SQLite")

    print("Docker Required: No")

    print(
        "\nReports may contain private candidate "
        "information and interview answers."
    )

    print(
        "When AI feedback is enabled, technical "
        "evaluation evidence is sent to OpenAI."
    )

    print("Use fictional candidate data.")

    consent = input(
        "\nContinue? (yes/no): "
    ).strip().lower()

    if consent != "yes":

        return

    llm = None

    service = None

    try:

        if ENABLE_AI_FEEDBACK:

            try:

                llm = LLMService()

            except Exception as error:

                print(
                    "LLM initialization failed:",
                    type(error).__name__
                )

                print(
                    "Using rule-based feedback."
                )

        service = ReportService(llm)

        run_menu(service)

    except (KeyboardInterrupt, EOFError):

        print("\nApplication stopped.")

    finally:

        if service is not None:

            service.close()

        if llm is not None:

            llm.close()

        print("\nApplication closed.")


if __name__ == "__main__":

    main()