import json

from uuid import uuid4, UUID
from pathlib import Path

from langgraph.types import Command

from config import (
    INTERVIEW_RECURSION_LIMIT,
    INTERVIEW_SESSIONS_DIR,
    SAVE_INTERVIEW_SESSIONS
)

from agents.workflow import build_interview_workflow
from agents.state import InterviewState
from agents.followup_agent import FollowupAgent

from schemas.interview import InterviewPlan

from schemas.interview_state import (
    CandidateResponse,
    InterviewProgress
)


class InterviewRunner:

    def __init__(
        self,
        followup_agent: FollowupAgent
    ):

        self.graph = build_interview_workflow(
            followup_agent
        )

    # ==========================================
    # LangGraph Configuration
    # ==========================================

    @staticmethod
    def get_config(
        execution_id: str
    ) -> dict:

        execution_id = str(UUID(execution_id))

        return {
            "configurable": {
                "thread_id": execution_id
            },
            "recursion_limit": INTERVIEW_RECURSION_LIMIT
        }

    # ==========================================
    # Start Interview
    # ==========================================

    def start_interview(
        self,
        plan: InterviewPlan
    ) -> dict:

        execution_id = str(uuid4())

        questions = [
            question.model_dump(mode="json")
            for question in plan.questions
        ]

        # Validate question count

        if not questions:

            raise ValueError(
                "Interview has no questions."
            )

        if len(questions) != plan.settings.total_questions:

            raise ValueError(
                "Interview question count mismatch."
            )

        # Preserve main question source references

        source_map = {
            source.source_id: source.model_dump(
                mode="json"
            )
            for source in plan.sources
        }

        for question in questions:

            question["source_references"] = [
                source_map[source_id]
                for source_id in question.get(
                    "source_ids", []
                )
                if source_id in source_map
            ]

        # Validate question sequences

        expected_sequences = list(
            range(1, len(questions) + 1)
        )

        actual_sequences = [
            question["sequence"]
            for question in questions
        ]

        if actual_sequences != expected_sequences:

            raise ValueError(
                "Invalid interview question sequence."
            )

        # Validate unique question IDs

        question_ids = {
            question["question_id"]
            for question in questions
        }

        if len(question_ids) != len(questions):

            raise ValueError(
                "Duplicate interview question IDs."
            )

        # Initialize LangGraph state

        initial_state: InterviewState = {

            # Interview identity

            "execution_id": execution_id,

            "interview_id": plan.interview_id,

            "session_id": plan.session_id,

            # Candidate information

            "candidate_name": plan.candidate_name,

            "job_title": plan.job_title,

            # Interview configuration

            "total_questions": (
                plan.settings.total_questions
            ),

            "duration_minutes": (
                plan.settings.duration_minutes
            ),

            "difficulty": plan.settings.difficulty,

            "language": plan.settings.language,

            # Main question management

            "questions": questions,

            "current_question_index": 0,

            "main_question": None,

            "current_question": None,

            # Follow-up management

            "followup_count": 0,

            "total_followups": 0,

            "followup_decision": None,

            "followup_sources": [],

            "analysis_history": [],

            # Answer management

            "answers": [],

            "pending_response": None,

            # Interview status

            "status": "created",

            # Timestamps

            "started_at": None,

            "completed_at": None
        }

        # Start LangGraph workflow

        self.graph.invoke(
            initial_state,
            config=self.get_config(execution_id)
        )

        return self.get_public_status(
            execution_id
        )

    # ==========================================
    # Get Current Graph State
    # ==========================================

    def get_state(
        self,
        execution_id: str
    ) -> dict:

        config = self.get_config(
            execution_id
        )

        snapshot = self.graph.get_state(
            config
        )

        if not snapshot.values:

            raise ValueError(
                "Interview execution not found."
            )

        return dict(snapshot.values)

    # ==========================================
    # Submit Candidate Response
    # ==========================================

    def submit_response(
        self,
        execution_id: str,
        question_id: str,
        action: str,
        answer: str = ""
    ) -> dict:

        config = self.get_config(
            execution_id
        )

        snapshot = self.graph.get_state(
            config
        )

        if not snapshot.values:

            raise ValueError(
                "Interview execution not found."
            )

        state = dict(snapshot.values)

        # Validate interview status

        if state["status"] != "in_progress":

            raise ValueError(
                "Interview is not active."
            )

        # Validate workflow status

        if "wait_for_answer" not in snapshot.next:

            raise ValueError(
                "Interview is not waiting for an answer."
            )

        # Validate current question

        question = state["current_question"]

        if (
            question is None
            or question["question_id"] != question_id
        ):

            raise ValueError(
                "Response does not match current question."
            )

        # Validate candidate response

        response = CandidateResponse(
            action=action,
            answer=answer
        )

        if (
            response.action == "answer"
            and not response.answer
        ):

            raise ValueError(
                "Please provide an answer."
            )

        # Resume LangGraph workflow

        self.graph.invoke(

            Command(
                resume=response.model_dump(
                    mode="json"
                )
            ),

            config=config
        )

        return self.get_public_status(
            execution_id
        )

    # ==========================================
    # Calculate Interview Progress
    # ==========================================

    def get_progress(
        self,
        execution_id: str
    ) -> InterviewProgress:

        state = self.get_state(
            execution_id
        )

        processed = state[
            "current_question_index"
        ]

        total = state["total_questions"]

        # Count only completed main question groups.
        # Follow-up answers must not increase
        # main interview progress.

        main_answers = [

            record

            for record in state["answers"]

            if record["question_kind"] == "main"

            and record["sequence"] <= processed
        ]

        answered = sum(
            record["status"] == "answered"
            for record in main_answers
        )

        skipped = sum(
            record["status"] == "skipped"
            for record in main_answers
        )

        remaining = total - processed

        progress_percentage = (
            round(processed / total * 100, 2)
            if total > 0
            else 0.0
        )

        return InterviewProgress(

            execution_id=execution_id,

            interview_id=state["interview_id"],

            total_questions=total,

            answered_questions=answered,

            skipped_questions=skipped,

            remaining_questions=remaining,

            progress_percentage=progress_percentage,

            status=state["status"]
        )

    # ==========================================
    # Candidate-Facing Interview Status
    # ==========================================

    def get_public_status(
        self,
        execution_id: str
    ) -> dict:

        state = self.get_state(
            execution_id
        )

        progress = self.get_progress(
            execution_id
        )

        question = state["current_question"]

        public_question = None

        # Expose only candidate-facing information.
        # Do not expose expected keywords,
        # evaluation criteria or internal analysis.

        if question is not None:

            public_question = {

                "question_id": (
                    question["question_id"]
                ),

                "sequence": (
                    question["sequence"]
                ),

                "question": (
                    question["question"]
                ),

                "question_kind": (
                    question["question_kind"]
                ),

                "followup_number": (
                    question["followup_number"]
                ),

                "estimated_minutes": (
                    question["estimated_minutes"]
                )
            }

        # Collect follow-up answer statistics

        followup_answers = [

            record

            for record in state["answers"]

            if record["question_kind"] == "followup"
        ]

        answered_followups = sum(

            record["status"] == "answered"

            for record in followup_answers
        )

        skipped_followups = sum(

            record["status"] == "skipped"

            for record in followup_answers
        )

        return {

            "execution_id": execution_id,

            "status": state["status"],

            "current_question": public_question,

            "progress": progress.model_dump(
                mode="json"
            ),

            "total_followups": (
                state["total_followups"]
            ),

            "answered_followups": (
                answered_followups
            ),

            "skipped_followups": (
                skipped_followups
            )
        }

    # ==========================================
    # Build Serializable Session Data
    # ==========================================

    def build_session_data(
        self,
        execution_id: str
    ) -> dict:

        state = self.get_state(
            execution_id
        )

        execution_id = str(
            UUID(execution_id)
        )

        return {

            "execution_id": execution_id,

            "interview_id": str(
                UUID(state["interview_id"])
            ),

            "session_id": str(
                UUID(state["session_id"])
            ),

            "status": state["status"],

            "started_at": state["started_at"],

            "completed_at": state["completed_at"],

            "total_followups": (
                state["total_followups"]
            ),

            "answers": state["answers"],

            "analysis_history": (
                state["analysis_history"]
            ),

            "progress": self.get_progress(
                execution_id
            ).model_dump(mode="json")
        }

    # ==========================================
    # Save Interview Session
    # ==========================================

    def save_session(
        self,
        execution_id: str
    ) -> Path | None:

        if not SAVE_INTERVIEW_SESSIONS:

            return None

        state = self.get_state(
            execution_id
        )

        # Validate session identifiers

        session_id = str(
            UUID(state["session_id"])
        )

        interview_id = str(
            UUID(state["interview_id"])
        )

        execution_id = str(
            UUID(execution_id)
        )

        # Create storage directory

        directory = (

            INTERVIEW_SESSIONS_DIR

            / session_id

            / interview_id
        )

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

        # Create session file path

        file_path = (

            directory

            / f"{execution_id}.json"
        )

        # Prepare interview session data

        data = {

            "execution_id": execution_id,

            "interview_id": interview_id,

            "session_id": session_id,

            "status": state["status"],

            "started_at": state["started_at"],

            "completed_at": state["completed_at"],

            "total_followups": (
                state["total_followups"]
            ),

            "answers": state["answers"],

            "analysis_history": (
                state["analysis_history"]
            ),

            "progress": self.get_progress(
                execution_id
            ).model_dump(mode="json")
        }

        # Save using a temporary file to reduce
        # the risk of incomplete JSON writes.

        temporary_path = file_path.with_suffix(
            ".tmp"
        )

        temporary_path.write_text(

            json.dumps(
                data,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            ),

            encoding="utf-8"
        )

        temporary_path.replace(
            file_path
        )

        return file_path