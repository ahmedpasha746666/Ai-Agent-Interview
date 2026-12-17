from typing import TypedDict, Literal


class InterviewState(TypedDict):

    # Interview identity

    execution_id: str

    interview_id: str

    session_id: str

    # Candidate details

    candidate_name: str | None

    job_title: str | None

    # Interview configuration

    total_questions: int

    duration_minutes: int

    difficulty: str

    language: str

    # Main question management

    questions: list[dict]

    current_question_index: int

    main_question: dict | None

    current_question: dict | None

    # Follow-up management

    followup_count: int

    total_followups: int

    followup_decision: dict | None

    followup_sources: list[dict]

    analysis_history: list[dict]

    # Answer management

    answers: list[dict]

    pending_response: dict | None

    # Interview status

    status: Literal[
        "created",
        "in_progress",
        "completed",
        "cancelled"
    ]

    # Timestamps

    started_at: str | None

    completed_at: str | None