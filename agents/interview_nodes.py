from datetime import datetime, timezone
from uuid import uuid4

from langgraph.types import interrupt

from config import (
    ENABLE_DYNAMIC_FOLLOWUPS,
    MAX_FOLLOWUP_QUESTIONS
)

from agents.state import InterviewState

from agents.followup_agent import FollowupAgent

from schemas.interview_state import (
    CandidateResponse,
    AnswerRecord
)


def current_time() -> str:

    return datetime.now(
        timezone.utc
    ).isoformat()


# ==========================================
# Node 1: Initialize Interview
# ==========================================

def initialize_interview(
    state: InterviewState
) -> dict:

    if not state["questions"]:

        raise ValueError("No interview questions.")

    if len(state["questions"]) != state["total_questions"]:

        raise ValueError("Question count mismatch.")

    return {

        "current_question_index": 0,

        "main_question": None,

        "current_question": None,

        "followup_count": 0,

        "total_followups": 0,

        "followup_decision": None,

        "followup_sources": [],

        "analysis_history": [],

        "answers": [],

        "pending_response": None,

        "status": "in_progress",

        "started_at": current_time(),

        "completed_at": None
    }


# ==========================================
# Node 2: Ask Main Question
# ==========================================

def ask_question(
    state: InterviewState
) -> dict:

    index = state["current_question_index"]

    question = dict(
        state["questions"][index]
    )

    question["question_kind"] = "main"

    question["main_question_id"] = (
        question["question_id"]
    )

    question["followup_number"] = 0

    return {

        "main_question": question,

        "current_question": question,

        "followup_count": 0,

        "followup_decision": None,

        "followup_sources": [],

        "pending_response": None
    }


# ==========================================
# Node 3: Wait for Candidate Answer
# ==========================================

def wait_for_answer(
    state: InterviewState
) -> dict:

    question = state["current_question"]

    if question is None:

        raise ValueError("No active question.")

    response = interrupt({

        "type": "interview_question",

        "execution_id": state["execution_id"],

        "question_id": question["question_id"],

        "sequence": question["sequence"],

        "question": question["question"],

        "question_kind": question["question_kind"],

        "followup_number": question["followup_number"],

        "estimated_minutes": question["estimated_minutes"],

        "total_questions": state["total_questions"]
    })

    validated = CandidateResponse.model_validate(
        response
    )

    if validated.action == "answer" and not validated.answer:

        raise ValueError("Answer cannot be empty.")

    return {

        "pending_response": validated.model_dump(
            mode="json"
        )
    }


# ==========================================
# Node 4: Record Answer
# ==========================================

def record_answer(
    state: InterviewState
) -> dict:

    question = state["current_question"]

    response = state["pending_response"]

    if question is None or response is None:

        raise ValueError("Missing question or response.")

    if response["action"] not in ("answer", "skip"):

        raise ValueError("Invalid response action.")

    skipped = response["action"] == "skip"

    record = AnswerRecord(

        question_id=question["question_id"],

        main_question_id=question["main_question_id"],

        sequence=question["sequence"],

        question=question["question"],

        answer="" if skipped else response["answer"],

        question_kind=question["question_kind"],

        followup_number=question["followup_number"],

        status="skipped" if skipped else "answered",

        expected_keywords=question.get(
            "expected_keywords", []
        ),

        evaluation_criteria=question.get(
            "evaluation_criteria", []
        ),

        source_references=question.get(
            "source_references", []
        )
    )

    return {

        "answers": [

            *state["answers"],

            record.model_dump(mode="json")
        ],

        "pending_response": None
    }


# ==========================================
# Follow-up Limit
# ==========================================

def get_followup_limit(
    state: InterviewState
) -> int:

    main_question = state["main_question"]

    if main_question is None:

        return 0

    return max(

        0,

        min(

            main_question.get("max_followups", 0),

            MAX_FOLLOWUP_QUESTIONS
        )
    )


# ==========================================
# Node 5: Analyze Candidate Answer
# ==========================================

def analyze_answer(
    state: InterviewState,
    followup_agent: FollowupAgent
) -> dict:

    main_question = state["main_question"]

    current_question = state["current_question"]

    latest = state["answers"][-1]

    remaining = (

        get_followup_limit(state)

        - state["followup_count"]
    )

    if (

        not ENABLE_DYNAMIC_FOLLOWUPS

        or remaining <= 0

        or latest["status"] == "skipped"

        or main_question is None

        or current_question is None
    ):

        return {

            "followup_decision": None,

            "followup_sources": []
        }

    history = [

        item

        for item in state["answers"]

        if item["main_question_id"]
        == main_question["question_id"]
    ]

    asked_questions = [

        item["question"]

        for item in state["questions"]
    ]

    asked_questions.extend(

        item["question"]

        for item in state["answers"]
    )

    decision, sources = followup_agent.decide(

        main_question=main_question,

        current_question=current_question,

        latest_answer=latest["answer"],

        history=history[:-1],

        remaining_followups=remaining,

        language=state["language"],

        asked_questions=asked_questions
    )

    analysis_record = {

        "question_id": current_question["question_id"],

        "main_question_id": main_question["question_id"],

        "decision": decision.model_dump(mode="json"),

        "sources": sources,

        "created_at": current_time()
    }

    return {

        "followup_decision": decision.model_dump(
            mode="json"
        ),

        "followup_sources": sources,

        "analysis_history": [

            *state["analysis_history"],

            analysis_record
        ]
    }


# ==========================================
# Node 6: Prepare Follow-up Question
# ==========================================

def prepare_followup(
    state: InterviewState
) -> dict:

    main_question = state["main_question"]

    decision = state["followup_decision"]

    if main_question is None or decision is None:

        raise ValueError("Missing follow-up decision.")

    if decision["action"] != "ask_followup":

        raise ValueError("Invalid follow-up action.")

    if state["followup_count"] >= get_followup_limit(state):

        raise ValueError("Follow-up limit reached.")

    followup_number = state["followup_count"] + 1

    selected_sources = [

        source

        for source in state["followup_sources"]

        if source["citation_id"] in decision["source_ids"]
    ]

    question = {

        "question_id": str(uuid4()),

        "main_question_id": main_question["question_id"],

        "sequence": main_question["sequence"],

        "question_kind": "followup",

        "followup_number": followup_number,

        "question_type": main_question["question_type"],

        "difficulty": main_question["difficulty"],

        "topic": main_question["topic"],

        "question": decision["followup_question"],

        "expected_keywords": decision["expected_keywords"],

        "evaluation_criteria": decision["evaluation_criteria"],

        "source_references": selected_sources,

        "related_question_id": None,

        "estimated_minutes": 2
    }

    return {

        "current_question": question,

        "followup_count": followup_number,

        "total_followups": state["total_followups"] + 1,

        "followup_decision": None,

        "followup_sources": [],

        "pending_response": None
    }


# ==========================================
# Node 7: Advance Main Question
# ==========================================

def advance_question(
    state: InterviewState
) -> dict:

    return {

        "current_question_index": (
            state["current_question_index"] + 1
        ),

        "main_question": None,

        "current_question": None,

        "followup_count": 0,

        "followup_decision": None,

        "followup_sources": [],

        "pending_response": None
    }


# ==========================================
# Node 8: Complete Interview
# ==========================================

def complete_interview(
    state: InterviewState
) -> dict:

    return {

        "status": "completed",

        "completed_at": current_time(),

        "main_question": None,

        "current_question": None,

        "pending_response": None
    }


# ==========================================
# Node 9: Cancel Interview
# ==========================================

def cancel_interview(
    state: InterviewState
) -> dict:

    return {

        "status": "cancelled",

        "completed_at": current_time(),

        "main_question": None,

        "current_question": None,

        "pending_response": None
    }