import logging

from agents.evaluation_agent import EvaluationAgent
from agents.evaluation_workflow import (
    build_evaluation_workflow
)

from database.repository import InterviewRepository

from llm import LLMService

from rag.rag_service import RAGService

from schemas.evaluation import InterviewEvaluation

from services.evaluation_service import EvaluationService


logger = logging.getLogger(__name__)


class EvaluationRunner:

    """
    Runs the LangGraph evaluation workflow for one
    completed interview execution and stores the result
    as JSON and in SQLite.
    """

    def __init__(
        self,
        llm: LLMService,
        rag_service: RAGService | None = None
    ):

        self.service = EvaluationService()

        self.agent = EvaluationAgent(

            llm=llm,

            rag_service=rag_service
        )

        self.graph = build_evaluation_workflow(

            self.agent,

            self.service
        )

        self.repository = InterviewRepository()

    # ======================================
    # Evaluate Completed Interview
    # ======================================

    def evaluate(
        self,
        session_id: str,
        interview_id: str,
        execution_id: str
    ) -> tuple[InterviewEvaluation, str | None]:

        data = self.service.prepare_evaluation(

            session_id,

            interview_id,

            execution_id
        )

        initial_state = {

            **data,

            "current_index": 0,

            "evaluations": [],

            "result": None,

            "saved_path": None
        }

        result = self.graph.invoke(

            initial_state,

            config={
                "recursion_limit": (
                    len(data["answers"]) + 20
                )
            }
        )

        evaluation = InterviewEvaluation.model_validate(
            result["result"]
        )

        try:

            self.repository.save_evaluation(evaluation)

        except Exception as error:

            # The JSON copy is the source of truth for
            # reports; SQLite registration is optional.

            logger.warning(
                "Evaluation database sync failed: %s",
                error
            )

        return evaluation, result["saved_path"]
