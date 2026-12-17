"""
Shared CLI helpers for persistent interview sessions.

Used by main_voice_interview.py and main_voice_pipeline.py.
"""


# ==========================================
# Display Interview History
# ==========================================

def display_history(records: list[dict]):

    if not records:

        print("\nNo interview history found.")

        return

    print("\nINTERVIEW HISTORY")

    print("=" * 60)

    for index, record in enumerate(
        records,
        start=1
    ):

        print(
            f"\n{index}. "
            f"{record.get('candidate_name') or 'Candidate'}"
        )

        print(
            "   Role:",
            record.get("job_title") or "N/A"
        )

        print("   Status:", record.get("status"))

        print(
            "   Progress:",
            f"{record.get('progress', 0)}%"
        )

        print(
            "   Execution:",
            record.get("execution_id")
        )

        print(
            "   Started:",
            record.get("started_at") or "N/A"
        )


# ==========================================
# Select Execution
# ==========================================

def select_execution(
    records: list[dict]
) -> str | None:

    if not records:

        print("\nNo resumable interviews found.")

        return None

    display_history(records)

    while True:

        choice = input(
            "\nSelect interview number (0 to cancel): "
        ).strip()

        if choice == "0":

            return None

        if choice.isdigit():

            index = int(choice) - 1

            if 0 <= index < len(records):

                return records[index]["execution_id"]

        print("Invalid selection.")


# ==========================================
# View Evaluation History
# ==========================================

def view_evaluations(repository):

    records = repository.list_executions()

    execution_id = select_execution(records)

    if execution_id is None:

        return

    evaluations = repository.list_evaluations(
        execution_id
    )

    if not evaluations:

        print(
            "\nNo evaluations for this interview. "
            "Run main_evaluation.py first."
        )

        return

    print("\nEVALUATION HISTORY")

    print("=" * 60)

    for evaluation in evaluations:

        score = evaluation.get("overall_score")

        print(
            "\nEvaluation:",
            evaluation.get("evaluation_id")
        )

        print(
            "Score:",
            f"{score:.2f}/100"
            if score is not None
            else "N/A"
        )

        print("Status:", evaluation.get("status"))

        print(
            "Coverage:",
            f"{evaluation.get('evaluation_coverage', 0)}%"
        )

        print(
            "Created:",
            evaluation.get("created_at")
        )
