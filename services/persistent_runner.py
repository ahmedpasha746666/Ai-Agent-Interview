import logging
import threading

from pathlib import Path
from uuid import UUID

from agents.followup_agent import FollowupAgent
from agents.workflow import build_interview_workflow

from database.repository import InterviewRepository

from schemas.interview import InterviewPlan

from services.database_sync_service import (
    DatabaseSyncService
)

from services.interview_runner import InterviewRunner


logger = logging.getLogger(__name__)


class ConcurrentOperationError(RuntimeError):

    """Another request is already updating the interview."""


class PersistentInterviewRunner(InterviewRunner):

    """
    Interview runner backed by a persistent LangGraph
    checkpointer (SQLite) and the application database.

    Every state change is mirrored to the JSON session
    file and to SQLite so interviews can be resumed
    after a restart.
    """

    def __init__(
        self,
        followup_agent: FollowupAgent,
        checkpointer=None
    ):

        # Do not call the parent constructor: it builds
        # a graph with an in-memory checkpointer.

        self.checkpointer = checkpointer

        self.graph = build_interview_workflow(

            followup_agent,

            checkpointer=checkpointer
        )

        self.repository = InterviewRepository()

        self.sync_service = DatabaseSyncService()

        self._locks: dict[str, threading.Lock] = {}

        self._locks_guard = threading.Lock()

    # ======================================
    # Per-Execution Lock
    # ======================================

    def get_lock(
        self,
        execution_id: str
    ) -> threading.Lock:

        execution_id = str(UUID(execution_id))

        with self._locks_guard:

            if execution_id not in self._locks:

                self._locks[execution_id] = (
                    threading.Lock()
                )

            return self._locks[execution_id]

    # ======================================
    # Checkpoint Helpers
    # ======================================

    def has_checkpoint(
        self,
        execution_id: str
    ) -> bool:

        try:

            snapshot = self.graph.get_state(
                self.get_config(execution_id)
            )

            return bool(snapshot.values)

        except Exception:

            return False

    def is_waiting_for_answer(
        self,
        execution_id: str
    ) -> bool:

        snapshot = self.graph.get_state(
            self.get_config(execution_id)
        )

        return "wait_for_answer" in snapshot.next

    # ======================================
    # Register Candidate and Plan in SQLite
    # ======================================

    def register_plan(
        self,
        plan: InterviewPlan
    ):

        self.sync_service.sync_candidate(
            plan.session_id
        )

        self.repository.save_plan(plan)

    # ======================================
    # Start Interview
    # ======================================

    def start_interview(
        self,
        plan: InterviewPlan
    ) -> dict:

        # The plan must exist in SQLite before
        # the execution can be registered.

        self.register_plan(plan)

        result = super().start_interview(plan)

        self.save_session(
            result["execution_id"]
        )

        return result

    # ======================================
    # Submit Candidate Response
    # ======================================

    def submit_response(
        self,
        execution_id: str,
        question_id: str,
        action: str,
        answer: str = ""
    ) -> dict:

        lock = self.get_lock(execution_id)

        if not lock.acquire(blocking=False):

            raise ConcurrentOperationError(
                "A response for this interview is "
                "already being processed."
            )

        try:

            result = super().submit_response(

                execution_id=execution_id,

                question_id=question_id,

                action=action,

                answer=answer
            )

            self.save_session(execution_id)

            return result

        finally:

            lock.release()

    # ======================================
    # Save Session (JSON + SQLite)
    # ======================================

    def save_session(
        self,
        execution_id: str
    ) -> Path | None:

        path = super().save_session(execution_id)

        data = self.build_session_data(
            execution_id
        )

        try:

            self.repository.save_execution(data)

        except ValueError:

            # The plan may not be registered yet
            # (for example an older JSON-only plan).

            from services.interview_service import (
                InterviewService
            )

            plan = InterviewService.load_plan(
                data["session_id"],
                data["interview_id"]
            )

            self.register_plan(plan)

            self.repository.save_execution(data)

        return path

    # ======================================
    # Resume Interview
    # ======================================

    def resume_interview(
        self,
        execution_id: str
    ) -> dict:

        execution_id = str(UUID(execution_id))

        if not self.has_checkpoint(execution_id):

            raise ValueError(
                "No saved checkpoint for this interview. "
                "It cannot be resumed."
            )

        state = self.get_state(execution_id)

        if state["status"] != "in_progress":

            raise ValueError(
                f"Interview is {state['status']} "
                "and cannot be resumed."
            )

        if not self.is_waiting_for_answer(
            execution_id
        ):

            raise ValueError(
                "Interview is not waiting for an answer."
            )

        return self.get_public_status(
            execution_id
        )

    # ======================================
    # List Resumable Interviews
    # ======================================

    def list_resumable_interviews(self) -> list[dict]:

        records = self.repository.list_executions(
            status="in_progress"
        )

        return [

            record

            for record in records

            if self.has_checkpoint(
                record["execution_id"]
            )
        ]

    # ======================================
    # Recover Checkpoint State
    # ======================================

    def list_checkpoint_threads(self) -> list[str]:

        if self.checkpointer is None:

            return []

        thread_ids = set()

        try:

            for item in self.checkpointer.list(None):

                thread_id = (
                    item.config
                    .get("configurable", {})
                    .get("thread_id")
                )

                if not thread_id:

                    continue

                try:

                    thread_ids.add(
                        str(UUID(thread_id))
                    )

                except ValueError:

                    continue

        except Exception as error:

            logger.warning(
                "Checkpoint listing failed: %s",
                type(error).__name__
            )

        return sorted(thread_ids)

    def recover_checkpoints(self) -> int:

        """
        Mirror the latest checkpoint state of every
        interview into JSON and SQLite. This repairs
        records left behind by a crash between the
        graph update and the session save.
        """

        recovered = 0

        for execution_id in self.list_checkpoint_threads():

            try:

                self.save_session(execution_id)

                recovered += 1

            except Exception as error:

                logger.warning(
                    "Checkpoint recovery failed for %s: %s",
                    execution_id,
                    type(error).__name__
                )

        return recovered
