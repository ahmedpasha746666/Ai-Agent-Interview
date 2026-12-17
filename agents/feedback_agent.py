import json

from config import (
    ENABLE_AI_FEEDBACK,
    REPORT_LEARNING_WEEKS,
    REPORT_MAX_CONTEXT_CHARACTERS
)

from llm import LLMService

from prompts.feedback_prompt import (
    FEEDBACK_SYSTEM_PROMPT
)

from schemas.report import (
    PersonalizedFeedback,
    EvidenceFeedback,
    LearningWeek
)


class FeedbackAgent:

    def __init__(
        self,
        llm: LLMService | None = None
    ):

        self.llm = llm

        self.weeks = REPORT_LEARNING_WEEKS

        if not 1 <= self.weeks <= 12:

            raise ValueError(
                "Learning weeks must be between 1 and 12."
            )

    # ======================================
    # Prepare Feedback Context
    # ======================================

    def prepare_context(self, data):

        evidence = []

        for item in data["question_feedback"]:

            if item.status != "evaluated":

                continue

            evidence.append({

                "answer_id": item.answer_id,

                "topic": item.topic,

                "question": item.question,

                "score": item.score,

                "strengths": item.strengths,

                "missing_concepts": (
                    item.missing_concepts
                ),

                "incorrect_concepts": (
                    item.incorrect_concepts
                ),

                "improvement_suggestions": (
                    item.improvement_suggestions
                ),

                "feedback": item.feedback
            })

        return {

            "job_title": data["job_title"],

            "required_skills": (
                data["required_skills"]
            ),

            "candidate_skills": (
                data["listed_candidate_skills"]
            ),

            "overall_score": data["overall_score"],

            "evaluation_status": (
                data["evaluation_status"]
            ),

            "evaluation_coverage": (
                data["evaluation_coverage"]
            ),

            "scored_main_questions": (
                data["scored_main_questions"]
            ),

            "total_main_questions": (
                data["total_main_questions"]
            ),

            "skill_scores": data["skill_scores"],

            "missing_concepts": (
                data["missing_concepts"]
            ),

            "incorrect_concepts": (
                data["incorrect_concepts"]
            ),

            "learning_weeks": self.weeks,

            "evaluated_answers": evidence
        }

    # ======================================
    # Validate Generated Feedback
    # ======================================

    def validate_feedback(
        self,
        feedback,
        data
    ):

        valid_ids = {
            item.answer_id
            for item in data["question_feedback"]
            if item.status == "evaluated"
        }

        for item in (
            feedback.strengths
            + feedback.improvement_areas
        ):

            if not item.evidence_answer_ids:

                raise ValueError(
                    "Feedback has no evidence."
                )

            if not set(
                item.evidence_answer_ids
            ).issubset(valid_ids):

                raise ValueError(
                    "Invalid feedback evidence."
                )

        actual_weeks = [
            week.week
            for week in feedback.learning_roadmap
        ]

        expected_weeks = list(
            range(1, self.weeks + 1)
        )

        if actual_weeks != expected_weeks:

            raise ValueError(
                "Invalid learning roadmap sequence."
            )

        return feedback

    # ======================================
    # Rule-Based Feedback Fallback
    # ======================================

    def fallback_feedback(self, data):

        strengths = []

        improvements = []

        evaluated = [
            item
            for item in data["question_feedback"]
            if item.status == "evaluated"
        ]

        for item in evaluated:

            if item.strengths:

                strengths.append(
                    EvidenceFeedback(
                        title=item.topic,
                        description="; ".join(
                            item.strengths
                        ),
                        evidence_answer_ids=[
                            item.answer_id
                        ]
                    )
                )

            gaps = (
                item.missing_concepts
                + item.incorrect_concepts
                + item.improvement_suggestions
            )

            if gaps:

                improvements.append(
                    EvidenceFeedback(
                        title=item.topic,
                        description="; ".join(gaps),
                        evidence_answer_ids=[
                            item.answer_id
                        ]
                    )
                )

        weak_skills = sorted(
            [
                skill
                for skill in data["skill_scores"]
                if skill.get("average_score")
                is not None
            ],
            key=lambda skill: skill["average_score"]
        )

        topics = list(dict.fromkeys(
            data["missing_concepts"]
            + data["incorrect_concepts"]
            + [
                skill["skill"]
                for skill in weak_skills
            ]
            + data["required_skills"]
        ))

        if not topics:

            topics = [
                "Technical interview practice"
            ]

        roadmap = []

        for index in range(self.weeks):

            topic = topics[index % len(topics)]

            roadmap.append(
                LearningWeek(

                    week=index + 1,

                    focus_area=topic,

                    topics=[topic],

                    practical_tasks=[
                        f"Review core concepts of {topic}.",
                        f"Build a small example using {topic}.",
                        "Explain the implementation "
                        "and its trade-offs.",
                        "Practice related interview questions."
                    ],

                    expected_outcome=(
                        f"Demonstrate improved practical "
                        f"understanding of {topic}."
                    )
                )
            )

        score = data["overall_score"]

        score_text = (
            f"{score:.2f}/100"
            if score is not None
            else "Not available"
        )

        summary = (
            f"Recorded interview score: {score_text}. "
            f"{data['scored_main_questions']} of "
            f"{data['total_main_questions']} main "
            "question groups were scored. "
            "Recommendations are based on available "
            "evaluation evidence and job requirements."
        )

        return PersonalizedFeedback(

            executive_summary=summary,

            strengths=strengths[:10],

            improvement_areas=improvements[:10],

            learning_roadmap=roadmap,

            final_recommendations=[
                "Review question-level feedback.",
                "Practice missing technical concepts.",
                "Complete the suggested practical tasks.",
                "Repeat the interview after preparation."
            ]
        )

    # ======================================
    # Generate Personalized Feedback
    # ======================================

    def generate_feedback(self, data):

        if (
            not ENABLE_AI_FEEDBACK
            or self.llm is None
            or data["evaluated_answers"] == 0
        ):

            return (
                self.fallback_feedback(data),
                "rule_based"
            )

        try:

            context = self.prepare_context(data)

            payload = json.dumps(
                context,
                ensure_ascii=False,
                allow_nan=False
            )

            if len(payload) > (
                REPORT_MAX_CONTEXT_CHARACTERS
            ):

                raise ValueError(
                    "Feedback context exceeds budget."
                )

            feedback = (
                self.llm.generate_structured_response(

                    user_prompt=payload,

                    system_prompt=(
                        FEEDBACK_SYSTEM_PROMPT
                    ),

                    response_schema=(
                        PersonalizedFeedback
                    )
                )
            )

            feedback = self.validate_feedback(
                feedback,
                data
            )

            return feedback, "openai"

        except Exception as error:

            print(
                "AI feedback unavailable:",
                type(error).__name__
            )

            print(
                "Using rule-based feedback."
            )

            return (
                self.fallback_feedback(data),
                "rule_based"
            )