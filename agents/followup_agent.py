import json
import logging
import re

from config import (
    ENABLE_FOLLOWUP_RAG,
    MAX_FOLLOWUP_CONTEXT_CHARACTERS,
    MAX_FOLLOWUP_QUESTION_CHARACTERS,
    MAX_FOLLOWUP_HISTORY_CHARACTERS,
    MAX_RAG_QUERY_CHARACTERS
)

from llm import LLMService

from rag.rag_service import RAGService

from schemas.rag import RetrievalRequest

from schemas.followup import (
    AnswerAnalysis,
    FollowupDecision
)

from prompts.followup_prompt import (
    FOLLOWUP_SYSTEM_PROMPT
)


logger = logging.getLogger(__name__)


class FollowupAgent:

    def __init__(
        self,
        llm: LLMService,
        rag_service: RAGService | None = None
    ):

        self.llm = llm
        self.rag_service = rag_service

    # ======================================
    # Normalize Questions
    # ======================================

    @staticmethod
    def normalize_question(question: str) -> str:

        question = question.casefold()

        question = re.sub(
            r"[^\w\s]",
            "",
            question
        )

        return " ".join(question.split())

    # ======================================
    # Safe Fallback
    # ======================================

    @staticmethod
    def fallback(reason: str) -> FollowupDecision:

        return FollowupDecision(

            analysis=AnswerAnalysis(

                understanding="unclear",

                strengths=[],

                missing_concepts=[],

                reason=reason
            ),

            action="next_question",

            followup_question=None,

            expected_keywords=[],

            evaluation_criteria=[],

            source_ids=[]
        )

    # ======================================
    # Retrieve Technical Knowledge
    # ======================================

    def retrieve_context(
        self,
        main_question: dict,
        current_question: dict
    ) -> tuple[list[dict], list[dict]]:

        if (
            not ENABLE_FOLLOWUP_RAG
            or self.rag_service is None
        ):

            return [], []

        query = (

            f'{main_question["topic"]}. '

            f'{main_question["question"]} '

            f'{current_question["question"]}'
        )

        query = query[:MAX_RAG_QUERY_CHARACTERS]

        # Keep the query within the embedding
        # model's token limit.

        query = (
            self.rag_service.embeddings.prepare_text(
                query
            )
        )

        request = RetrievalRequest(

            query=query,

            mode="technical",

            difficulty=main_question["difficulty"]
        )

        try:

            # This runs after every answer while the candidate
            # waits, so the slow ranking steps are skipped.

            result = (
                self.rag_service.retrieve_context(
                    request,
                    rewrite=False,
                    rerank=False
                )
            )

            if not result["context"]:

                return [], []

            records = json.loads(
                result["context"]
            )

            source_map = {

                source.citation_id: source

                for source in result["sources"]
            }

            selected_records = []

            selected_sources = []

            for record in records:

                source_id = record["citation_id"]

                if source_id not in source_map:

                    continue

                proposed = json.dumps(

                    selected_records + [record],

                    ensure_ascii=False
                )

                if (
                    len(proposed)
                    > MAX_FOLLOWUP_CONTEXT_CHARACTERS
                ):

                    continue

                selected_records.append(record)

                selected_sources.append(

                    source_map[source_id].model_dump(
                        mode="json"
                    )
                )

            return selected_records, selected_sources

        except Exception as error:

            logger.warning(

                "Follow-up retrieval failed: %s",

                type(error).__name__
            )

            return [], []

    # ======================================
    # Prepare Conversation History
    # ======================================

    @staticmethod
    def prepare_history(
        history: list[dict]
    ) -> list[dict]:

        records = [

            {

                "question": item["question"],

                "answer": item["answer"],

                "status": item["status"]

            }

            for item in history
        ]

        selected = []

        for record in reversed(records):

            proposed = [record] + selected

            if len(json.dumps(
                proposed,
                ensure_ascii=False
            )) > MAX_FOLLOWUP_HISTORY_CHARACTERS:

                break

            selected = proposed

        return selected

    # ======================================
    # Analyze Answer and Generate Follow-up
    # ======================================

    def decide(
        self,
        main_question: dict,
        current_question: dict,
        latest_answer: str,
        history: list[dict],
        remaining_followups: int,
        language: str,
        asked_questions: list[str]
    ) -> tuple[FollowupDecision, list[dict]]:

        if remaining_followups <= 0:

            return self.fallback(
                "Follow-up limit reached."
            ), []

        try:

            context, sources = self.retrieve_context(

                main_question,

                current_question
            )

            payload = {

                "main_question": (
                    main_question["question"]
                ),

                "current_question": (
                    current_question["question"]
                ),

                "latest_answer": latest_answer,

                "previous_answers": (
                    self.prepare_history(history)
                ),

                "expected_keywords": (
                    current_question.get(
                        "expected_keywords", []
                    )
                ),

                "evaluation_criteria": (
                    current_question.get(
                        "evaluation_criteria", []
                    )
                ),

                "difficulty": (
                    main_question["difficulty"]
                ),

                "language": language,

                "remaining_followups": (
                    remaining_followups
                ),

                "previously_asked_questions": (
                    asked_questions
                ),

                "technical_context": context
            }

            decision = (
                self.llm.generate_structured_response(

                    user_prompt=json.dumps(
                        payload,
                        ensure_ascii=False
                    ),

                    system_prompt=FOLLOWUP_SYSTEM_PROMPT,

                    response_schema=FollowupDecision
                )
            )

            decision = self.validate_decision(

                decision=decision,

                asked_questions=asked_questions,

                sources=sources
            )

            return decision, sources

        except Exception as error:

            logger.warning(

                "Follow-up generation failed: %s",

                type(error).__name__
            )

            return self.fallback(

                "Follow-up analysis unavailable."

            ), []

    # ======================================
    # Validate LLM Decision
    # ======================================

    def validate_decision(
        self,
        decision: FollowupDecision,
        asked_questions: list[str],
        sources: list[dict]
    ) -> FollowupDecision:

        if decision.action == "next_question":

            return decision.model_copy(

                update={

                    "followup_question": None,

                    "expected_keywords": [],

                    "evaluation_criteria": [],

                    "source_ids": []
                }
            )

        question = (
            decision.followup_question or ""
        ).strip()

        if not question:

            return self.fallback(
                "Empty follow-up question."
            )

        if (
            len(question)
            > MAX_FOLLOWUP_QUESTION_CHARACTERS
        ):

            return self.fallback(
                "Follow-up question is too long."
            )

        normalized = self.normalize_question(
            question
        )

        previous = {

            self.normalize_question(item)

            for item in asked_questions
        }

        if not normalized or normalized in previous:

            return self.fallback(
                "Duplicate follow-up question."
            )

        valid_sources = {

            source["citation_id"]

            for source in sources
        }

        if set(decision.source_ids) - valid_sources:

            return self.fallback(
                "Invalid follow-up citations."
            )

        if not decision.expected_keywords:

            return self.fallback(
                "Missing expected keywords."
            )

        if not 2 <= len(
            decision.evaluation_criteria
        ) <= 4:

            return self.fallback(
                "Invalid evaluation criteria."
            )

        return decision.model_copy(

            update={

                "followup_question": question
            }
        )