import json
import logging

from uuid import UUID

from config import (
    EVALUATIONS_DIR,
    INTERVIEW_SESSIONS_DIR,
    REPORT_INCLUDE_ANSWERS,
    REPORT_INCLUDE_VOICE_STATISTICS
)

from schemas.evaluation import InterviewEvaluation

from schemas.report import QuestionFeedback

from services.interview_service import InterviewService


logger = logging.getLogger(__name__)


class ReportDataService:

    """
    Collects everything a final report needs from the
    saved evaluation, interview plan, candidate profile,
    interview answers and voice statistics.
    """

    # ======================================
    # List Saved Evaluations
    # ======================================

    @staticmethod
    def list_evaluations(
        session_id: str | None = None,
        execution_id: str | None = None
    ) -> list[InterviewEvaluation]:

        if not EVALUATIONS_DIR.exists():

            return []

        evaluations = []

        for path in EVALUATIONS_DIR.glob(
            "*/*/*/*.json"
        ):

            try:

                evaluation = (
                    InterviewEvaluation.model_validate_json(
                        path.read_text(encoding="utf-8")
                    )
                )

            except Exception as error:

                logger.warning(
                    "Skipping invalid evaluation %s: %s",
                    path.name,
                    type(error).__name__
                )

                continue

            if (
                session_id
                and evaluation.session_id != session_id
            ):
                continue

            if (
                execution_id
                and evaluation.execution_id != execution_id
            ):
                continue

            evaluations.append(evaluation)

        return sorted(

            evaluations,

            key=lambda item: item.created_at,

            reverse=True
        )

    # ======================================
    # Load a Single Evaluation
    # ======================================

    @classmethod
    def get_evaluation(
        cls,
        evaluation_id: str
    ) -> InterviewEvaluation:

        evaluation_id = str(UUID(evaluation_id))

        for path in EVALUATIONS_DIR.glob(
            f"*/*/*/{evaluation_id}.json"
        ):

            evaluation = (
                InterviewEvaluation.model_validate_json(
                    path.read_text(encoding="utf-8")
                )
            )

            if evaluation.evaluation_id == evaluation_id:

                return evaluation

        raise FileNotFoundError(
            "Evaluation not found."
        )

    # ======================================
    # Load Saved Interview Answers
    # ======================================

    @staticmethod
    def load_answers(
        evaluation: InterviewEvaluation
    ) -> list[dict]:

        path = (

            INTERVIEW_SESSIONS_DIR

            / str(UUID(evaluation.session_id))

            / str(UUID(evaluation.interview_id))

            / f"{UUID(evaluation.execution_id)}.json"
        )

        if path.is_file():

            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            return data.get("answers", [])

        # Fall back to the SQLite copy.

        try:

            from database.repository import (
                InterviewRepository
            )

            data = InterviewRepository().get_execution(
                evaluation.execution_id
            )

            if data:

                return data.get("answers", [])

        except Exception as error:

            logger.warning(
                "Answer lookup failed: %s",
                type(error).__name__
            )

        return []

    # ======================================
    # Voice Statistics
    # ======================================

    @staticmethod
    def load_voice_statistics(
        execution_id: str
    ) -> dict | None:

        if not REPORT_INCLUDE_VOICE_STATISTICS:

            return None

        repository = None

        try:

            from database.voice_repository import (
                VoiceRepository
            )

            repository = VoiceRepository()

            statistics = repository.get_statistics(
                execution_id
            )

            if not statistics.get("total_turn_records"):

                return None

            return statistics

        except Exception as error:

            logger.warning(
                "Voice statistics unavailable: %s",
                type(error).__name__
            )

            return None

        finally:

            if repository is not None:

                repository.close()

    # ======================================
    # Collect Report Data
    # ======================================

    def collect(
        self,
        evaluation: InterviewEvaluation
    ) -> dict:

        candidate, job = InterviewService.load_session(
            evaluation.session_id
        )

        plan = InterviewService.load_plan(

            evaluation.session_id,

            evaluation.interview_id
        )

        answers = self.load_answers(evaluation)

        answer_map = {

            item["answer_id"]: item

            for item in answers

            if "answer_id" in item
        }

        # Question-level feedback

        question_feedback = []

        missing_concepts = []

        incorrect_concepts = []

        for item in evaluation.answer_evaluations:

            answer = answer_map.get(item.answer_id, {})

            candidate_answer = None

            if REPORT_INCLUDE_ANSWERS:

                candidate_answer = (
                    answer.get("answer") or None
                )

            question_feedback.append(

                QuestionFeedback(

                    answer_id=item.answer_id,

                    question_id=item.question_id,

                    main_question_id=item.main_question_id,

                    sequence=item.sequence,

                    question_kind=item.question_kind,

                    topic=item.topic,

                    question=item.question,

                    candidate_answer=candidate_answer,

                    status=item.status,

                    score=item.weighted_score,

                    metrics=(
                        item.metrics.model_dump()
                        if item.metrics is not None
                        else {}
                    ),

                    strengths=item.strengths,

                    missing_concepts=item.missing_concepts,

                    incorrect_concepts=(
                        item.incorrect_concepts
                    ),

                    improvement_suggestions=(
                        item.improvement_suggestions
                    ),

                    feedback=item.feedback,

                    reference_used=item.reference_used
                )
            )

            if item.status == "evaluated":

                missing_concepts.extend(
                    item.missing_concepts
                )

                incorrect_concepts.extend(
                    item.incorrect_concepts
                )

        answered_followups = sum(

            item.get("question_kind") == "followup"
            and item.get("status") == "answered"

            for item in answers
        )

        return {

            "evaluation_id": evaluation.evaluation_id,

            "execution_id": evaluation.execution_id,

            "interview_id": evaluation.interview_id,

            "session_id": evaluation.session_id,

            "candidate_name": (
                candidate.name
                or plan.candidate_name
                or "Candidate"
            ),

            "job_title": (
                job.job_title
                or plan.job_title
                or "Technical Role"
            ),

            "experience_years": candidate.experience_years,

            "difficulty": plan.settings.difficulty,

            "overall_score": evaluation.overall_score,

            "evaluation_status": evaluation.status,

            "evaluation_coverage": (
                evaluation.evaluation_coverage
            ),

            "total_main_questions": (
                evaluation.total_main_questions
            ),

            "scored_main_questions": (
                evaluation.scored_main_questions
            ),

            "evaluated_answers": (
                evaluation.evaluated_answers
            ),

            "skipped_answers": evaluation.skipped_answers,

            "failed_answers": evaluation.failed_answers,

            "answered_followups": answered_followups,

            "skill_scores": [

                item.model_dump(mode="json")

                for item in evaluation.skill_evaluations
            ],

            "question_groups": [

                item.model_dump(mode="json")

                for item in evaluation.question_groups
            ],

            "question_feedback": question_feedback,

            "required_skills": list(
                job.required_skills
            ),

            "listed_candidate_skills": list(
                candidate.technical_skills
            ),

            "missing_concepts": list(
                dict.fromkeys(missing_concepts)
            ),

            "incorrect_concepts": list(
                dict.fromkeys(incorrect_concepts)
            ),

            "evaluation_strengths": evaluation.strengths,

            "evaluation_improvements": (
                evaluation.improvement_areas
            ),

            "scoring_weights": evaluation.scoring_weights,

            "main_weight": evaluation.main_weight,

            "followup_weight": evaluation.followup_weight,

            "voice_statistics": self.load_voice_statistics(
                evaluation.execution_id
            )
        }
