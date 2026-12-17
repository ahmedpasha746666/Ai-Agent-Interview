import json

from config import MAX_INTERVIEW_TOPICS

from llm import LLMService

from schemas.candidate import CandidateProfile

from schemas.job_description import JobRequirements

from schemas.skill_match import SkillMatchResult

from schemas.interview import (
    InterviewSettings,
    InterviewStrategy,
    QuestionSlot
)

from prompts.question_prompt import (
    INTERVIEW_PLANNING_PROMPT
)


class InterviewPlanner:

    def __init__(self, llm: LLMService):

        self.llm = llm

        if not 1 <= MAX_INTERVIEW_TOPICS <= 12:

            raise ValueError(
                "Invalid maximum interview topics."
            )

    # ======================================
    # Generate Interview Strategy
    # ======================================

    def create_strategy(
        self,
        candidate: CandidateProfile,
        job: JobRequirements,
        skill_match: SkillMatchResult,
        settings: InterviewSettings
    ) -> InterviewStrategy:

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

            "interview_settings": settings.model_dump(
                mode="json"
            ),

            "maximum_topics": MAX_INTERVIEW_TOPICS
        }

        strategy = (
            self.llm.generate_structured_response(

                user_prompt=json.dumps(
                    payload,
                    ensure_ascii=False
                ),

                system_prompt=INTERVIEW_PLANNING_PROMPT,

                response_schema=InterviewStrategy
            )
        )

        if not strategy.topics:

            raise ValueError(
                "No interview topics generated."
            )

        if len(strategy.topics) > MAX_INTERVIEW_TOPICS:

            raise ValueError(
                "Too many interview topics generated."
            )

        seen = set()

        for topic in strategy.topics:

            normalized = " ".join(
                topic.topic.casefold().split()
            )

            if not normalized:

                raise ValueError(
                    "Empty interview topic."
                )

            if normalized in seen:

                raise ValueError(
                    "Duplicate interview topic."
                )

            seen.add(normalized)

        return strategy

    # ======================================
    # Create Question Sequence
    # ======================================

    @staticmethod
    def create_question_slots(
        settings: InterviewSettings
    ) -> list[QuestionSlot]:

        total = settings.total_questions

        remaining = total - 2

        technical_count = max(
            1,
            remaining // 3
        )

        project_count = max(
            1,
            (remaining - technical_count) // 2
        )

        scenario_count = (
            remaining
            - technical_count
            - project_count
        )

        question_types = (

            ["introduction"]

            + ["technical"] * technical_count

            + ["project_based"] * project_count

            + ["scenario_based"] * scenario_count

            + ["closing"]
        )

        weights = {

            "introduction": 2,

            "technical": 2.5,

            "project_based": 3,

            "scenario_based": 4,

            "closing": 2
        }

        # Reserve at least one minute per question.

        if settings.duration_minutes < total:

            raise ValueError(
                "Duration must be at least "
                "the number of questions."
            )

        extra_minutes = (
            settings.duration_minutes - total
        )

        total_weight = sum(

            weights[question_type]

            for question_type in question_types
        )

        raw_allocations = [

            extra_minutes
            * weights[question_type]
            / total_weight

            for question_type in question_types
        ]

        allocations = [

            1 + int(value)

            for value in raw_allocations
        ]

        minutes_left = (
            settings.duration_minutes
            - sum(allocations)
        )

        ranked_indices = sorted(

            range(total),

            key=lambda index: (
                raw_allocations[index]
                - int(raw_allocations[index])
            ),

            reverse=True
        )

        for index in ranked_indices[:minutes_left]:

            allocations[index] += 1

        slots = []

        for index, question_type in enumerate(
            question_types
        ):

            difficulty = settings.difficulty

            if question_type in (
                "introduction",
                "closing"
            ):

                difficulty = "beginner"

            slot = QuestionSlot(

                sequence=index + 1,

                question_type=question_type,

                difficulty=difficulty,

                estimated_minutes=allocations[index]
            )

            slots.append(slot)

        return slots