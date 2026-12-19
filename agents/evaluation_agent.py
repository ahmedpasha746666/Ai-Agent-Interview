import json
import logging
import threading

from config import (
    ENABLE_EVALUATION_RAG,
    MAX_EVALUATION_CONTEXT_CHARACTERS
)

from llm import LLMService

from rag.rag_service import RAGService

from schemas.rag import RetrievalRequest

from schemas.evaluation import (
    EvaluationResult,
    AnswerEvaluation
)

from prompts.evaluation_prompt import (
    EVALUATION_SYSTEM_PROMPT
)

from services.scoring_service import ScoringService


logger = logging.getLogger(__name__)


class EvaluationAgent:

    def __init__(
        self,
        llm: LLMService,
        rag_service: RAGService | None = None
    ):

        self.llm = llm

        self.rag_service = rag_service

        self.scoring = ScoringService()

        # Answers are evaluated in parallel; the local vector
        # database is read by one thread at a time.

        self._retrieval_lock = threading.Lock()

    @staticmethod
    def normalize_question(text: str) -> str:

        return " ".join(
            text.casefold().split()
        )

    # ======================================
    # Retrieve Verified Reference Answer
    # ======================================

    def retrieve_reference(
        self,
        answer: dict,
        main_question: dict
    ) -> tuple[str | None, str | None]:

        if (
            not ENABLE_EVALUATION_RAG
            or self.rag_service is None
        ):

            return None, None

        # Dynamic follow-ups do not have verified
        # knowledge base reference answer IDs.

        if answer["question_kind"] != "main":

            return None, None

        question_id = main_question.get(
            "related_question_id"
        )

        if not question_id:

            return None, None

        try:

            # Verify the original knowledge base
            # question before retrieving its answer.

            from services.knowledge_service import (
                KnowledgeService
            )

            knowledge = KnowledgeService()

            record = knowledge.get_question(
                question_id
            )

            if record is None:

                return None, None

            expected = self.normalize_question(
                record.question
            )

            actual = self.normalize_question(
                answer["question"]
            )

            # A related knowledge base ID alone
            # is not proof of an exact match.

            if expected != actual:

                return None, None

            request = RetrievalRequest(

                query="Retrieve verified evaluation reference",

                mode="evaluation",

                question_id=question_id
            )

            with self._retrieval_lock:

                result = self.rag_service.retrieve_context(

                    request,

                    internal_evaluation=True
                )

            if not result["context"]:

                return None, None

            records = json.loads(
                result["context"]
            )

            matches = [

                item

                for item in records

                if item.get("question_id") == question_id
            ]

            if len(matches) != 1:

                return None, None

            content = matches[0]["content"]

            if not content.strip():

                return None, None

            if (
                len(content)
                > MAX_EVALUATION_CONTEXT_CHARACTERS
            ):

                return None, None

            return content, question_id

        except Exception as error:

            logger.warning(

                "Reference retrieval unavailable: %s",

                type(error).__name__
            )

            return None, None

    # ======================================
    # Evaluate Candidate Answer
    # ======================================

    def evaluate_answer(
        self,
        answer: dict,
        main_question: dict
    ) -> AnswerEvaluation:

        base = {

            "answer_id": answer["answer_id"],

            "question_id": answer["question_id"],

            "main_question_id": answer["main_question_id"],

            "sequence": answer["sequence"],

            "question_kind": answer["question_kind"],

            "followup_number": answer["followup_number"],

            "topic": main_question["topic"],

            "question": answer["question"]
        }

        # Do not call OpenAI for skipped questions.

        if answer["status"] == "skipped":

            return AnswerEvaluation(

                **base,

                status="skipped",

                feedback="Question was skipped."
            )

        try:

            reference, reference_id = (
                self.retrieve_reference(
                    answer,
                    main_question
                )
            )

            payload = {

                "question": answer["question"],

                "main_question": main_question["question"],

                "candidate_answer": answer["answer"],

                "topic": main_question["topic"],

                "difficulty": main_question["difficulty"],

                "expected_keywords": answer.get(
                    "expected_keywords", []
                ),

                "evaluation_criteria": answer.get(
                    "evaluation_criteria", []
                ),

                "verified_reference": reference
            }

            result = self.llm.generate_structured_response(

                user_prompt=json.dumps(
                    payload,
                    ensure_ascii=False
                ),

                system_prompt=EVALUATION_SYSTEM_PROMPT,

                response_schema=EvaluationResult
            )

            weighted_score = (
                self.scoring.calculate_answer_score(
                    result.metrics
                )
            )

            return AnswerEvaluation(

                **base,

                status="evaluated",

                metrics=result.metrics,

                weighted_score=weighted_score,

                strengths=result.strengths,

                missing_concepts=result.missing_concepts,

                incorrect_concepts=result.incorrect_concepts,

                improvement_suggestions=(
                    result.improvement_suggestions
                ),

                feedback=result.feedback,

                reference_used=reference is not None,

                reference_question_id=reference_id
            )

        except Exception as error:

            logger.warning(

                "Answer evaluation failed: %s",

                type(error).__name__
            )

            return AnswerEvaluation(

                **base,

                status="failed",

                feedback="Evaluation unavailable.",

                error=type(error).__name__
            )