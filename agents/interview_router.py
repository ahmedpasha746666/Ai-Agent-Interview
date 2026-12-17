from typing import Literal

from config import ENABLE_DYNAMIC_FOLLOWUPS

from agents.state import InterviewState

from agents.interview_nodes import get_followup_limit


# ==========================================
# Route Candidate Response
# ==========================================

def route_after_response(
    state: InterviewState
) -> Literal[
    "record_answer",
    "cancel_interview"
]:

    response = state["pending_response"]

    if response is None:

        raise ValueError("Missing response.")

    if response["action"] == "cancel":

        return "cancel_interview"

    return "record_answer"


# ==========================================
# Route After Recording Answer
# ==========================================

def route_after_answer(
    state: InterviewState
) -> Literal[
    "analyze_answer",
    "advance_question"
]:

    latest = state["answers"][-1]

    if not ENABLE_DYNAMIC_FOLLOWUPS:

        return "advance_question"

    if latest["status"] == "skipped":

        return "advance_question"

    if state["followup_count"] >= get_followup_limit(state):

        return "advance_question"

    return "analyze_answer"


# ==========================================
# Route After LLM Analysis
# ==========================================

def route_after_analysis(
    state: InterviewState
) -> Literal[
    "prepare_followup",
    "advance_question"
]:

    decision = state["followup_decision"]

    if decision is None:

        return "advance_question"

    if state["followup_count"] >= get_followup_limit(state):

        return "advance_question"

    if (

        decision["action"] == "ask_followup"

        and decision["followup_question"]
    ):

        return "prepare_followup"

    return "advance_question"


# ==========================================
# Route After Main Question
# ==========================================

def route_after_advance(
    state: InterviewState
) -> Literal[
    "ask_question",
    "complete_interview"
]:

    if (

        state["current_question_index"]

        >= state["total_questions"]
    ):

        return "complete_interview"

    return "ask_question"