import json

from config import (
    MAX_QUESTION_CONTEXT_CHARACTERS,
    MAX_RAG_QUERY_CHARACTERS
)

from llm import LLMService

from rag.rag_service import RAGService

from schemas.rag import RetrievalRequest

from schemas.candidate import CandidateProfile

from schemas.job_description import JobRequirements

from schemas.skill_match import SkillMatchResult

from schemas.interview import (
    InterviewSettings,
    InterviewStrategy,
    QuestionSlot,
    InterviewQuestion,
    InterviewSource,
    QuestionGenerationResult
)

from prompts.question_prompt import (
    QUESTION_GENERATION_PROMPT
)


class QuestionAgent:

    def __init__(
        self,
        llm: LLMService,
        rag_service: RAGService
    ):

        self.llm = llm

        self.rag_service = rag_service

    # ======================================
    # Retrieve Relevant Knowledge
    # ======================================

    def retrieve_knowledge(
        self,
        session_id: str,
        strategy: InterviewStrategy,
        settings: InterviewSettings
    ) -> tuple[list[dict], list[InterviewSource]]:

        topics = [

            item.topic

            for item in strategy.topics
        ]

        topic_text = ", ".join(topics)

        queries = [

            (
                "Technical interview preparation "
                f"covering {topic_text}"
            ),

            (
                "Candidate projects and job requirements "
                f"related to {topic_text}"
            ),

            (
                "Practical technical interview scenarios "
                f"covering {topic_text}"
            )
        ]

        context_records = []

        sources = []

        seen_documents = set()

        for query in queries:

            request = RetrievalRequest(

                query=query[:MAX_RAG_QUERY_CHARACTERS],

                mode="interview",

                session_id=session_id,

                difficulty=settings.difficulty
            )

            result = self.rag_service.retrieve_context(
                request
            )

            if not result["context"]:

                continue

            records = json.loads(
                result["context"]
            )

            source_map = {

                source.citation_id: source

                for source in result["sources"]
            }

            for record in records:

                original_id = record["citation_id"]

                source = source_map.get(
                    original_id
                )

                if source is None:

                    continue

                if source.document_id in seen_documents:

                    continue

                new_id = f"K{len(sources) + 1}"

                context_record = {

                    **record,

                    "citation_id": new_id
                }

                proposed_context = json.dumps(

                    context_records + [context_record],

                    ensure_ascii=False
                )

                if (
                    len(proposed_context)
                    > MAX_QUESTION_CONTEXT_CHARACTERS
                ):

                    continue

                context_records.append(
                    context_record
                )

                sources.append(

                    InterviewSource(

                        source_id=new_id,

                        document_id=source.document_id,

                        source=source.source,

                        source_type=source.source_type,

                        knowledge_question_id=(
                            source.question_id
                        ),

                        chunk_index=source.chunk_index
                    )
                )

                seen_documents.add(
                    source.document_id
                )

        return context_records, sources

    # ======================================
    # Generate Interview Questions
    # ======================================

    def generate_questions(
        self,
        session_id: str,
        candidate: CandidateProfile,
        job: JobRequirements,
        skill_match: SkillMatchResult,
        strategy: InterviewStrategy,
        settings: InterviewSettings,
        slots: list[QuestionSlot]
    ) -> tuple[
        list[InterviewQuestion],
        list[InterviewSource]
    ]:

        context, sources = self.retrieve_knowledge(

            session_id=session_id,

            strategy=strategy,

            settings=settings
        )

        if not context:

            raise RuntimeError(
                "No RAG context found. "
                "Check indexed candidate documents "
                "and technical knowledge."
            )

        candidate_data = candidate.model_dump(
            mode="json",
            exclude={
                "name",
                "education",
                "certifications"
            }
        )

        payload = {

            "candidate_profile": candidate_data,

            "job_requirements": job.model_dump(
                mode="json"
            ),

            "skill_match": skill_match.model_dump(
                mode="json"
            ),

            "interview_strategy": strategy.model_dump(
                mode="json"
            ),

            "interview_settings": settings.model_dump(
                mode="json"
            ),

            "question_slots": [

                slot.model_dump(mode="json")

                for slot in slots
            ],

            "retrieved_knowledge": context
        }

        result = (
            self.llm.generate_structured_response(

                user_prompt=json.dumps(
                    payload,
                    ensure_ascii=False
                ),

                system_prompt=QUESTION_GENERATION_PROMPT,

                response_schema=QuestionGenerationResult
            )
        )

        return self.validate_questions(

            result=result,

            slots=slots,

            sources=sources,

            settings=settings

        ), sources

    # ======================================
    # Validate Generated Questions
    # ======================================

    @staticmethod
    def validate_questions(
        result: QuestionGenerationResult,
        slots: list[QuestionSlot],
        sources: list[InterviewSource],
        settings: InterviewSettings
    ) -> list[InterviewQuestion]:

        if len(result.questions) != len(slots):

            raise ValueError(
                "Incorrect number of generated questions."
            )

        source_map = {

            source.source_id: source

            for source in sources
        }

        questions = sorted(

            result.questions,

            key=lambda question: question.sequence
        )

        final_questions = []

        seen_questions = set()

        for question, slot in zip(
            questions,
            slots
        ):

            if question.sequence != slot.sequence:

                raise ValueError(
                    "Invalid question sequence."
                )

            if question.question_type != slot.question_type:

                raise ValueError(
                    "Incorrect question type."
                )

            if question.difficulty != slot.difficulty:

                raise ValueError(
                    "Incorrect question difficulty."
                )

            normalized = " ".join(

                question.question.casefold().split()

            ).rstrip("?.")

            if not normalized:

                raise ValueError(
                    "Empty interview question."
                )

            if normalized in seen_questions:

                raise ValueError(
                    "Duplicate interview question."
                )

            if not question.topic.strip():

                raise ValueError(
                    "Question topic cannot be empty."
                )

            seen_questions.add(normalized)

            if not question.expected_keywords:

                raise ValueError(
                    "Expected keywords are missing."
                )

            if not 2 <= len(
                question.evaluation_criteria
            ) <= 4:

                raise ValueError(
                    "Invalid evaluation criteria."
                )

            invalid_sources = (

                set(question.source_ids)
                - set(source_map)
            )

            if invalid_sources:

                raise ValueError(
                    "Invalid question source IDs."
                )

            if question.related_question_id:

                valid_related_ids = {

                    source_map[source_id]
                    .knowledge_question_id

                    for source_id in question.source_ids

                    if source_map[source_id]
                    .knowledge_question_id is not None
                }

                if (
                    question.related_question_id
                    not in valid_related_ids
                ):

                    raise ValueError(
                        "Invalid related question ID."
                    )

            max_followups = settings.max_followups

            if slot.question_type in (
                "introduction",
                "closing"
            ):

                max_followups = 0

            final_question = InterviewQuestion(

                **question.model_dump(),

                estimated_minutes=(
                    slot.estimated_minutes
                ),

                max_followups=max_followups
            )

            final_questions.append(
                final_question
            )

        return final_questions