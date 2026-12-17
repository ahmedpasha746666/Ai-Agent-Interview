import json

from pathlib import Path
from uuid import UUID

from config import (
    INTERVIEW_SESSIONS_DIR,
    EVALUATIONS_DIR,
    SAVE_EVALUATION_RESULTS
)

from schemas.interview_state import AnswerRecord

from schemas.evaluation import (
    AnswerEvaluation,
    InterviewEvaluation
)

from services.interview_service import InterviewService

from services.scoring_service import ScoringService


class EvaluationService:

    def __init__(self):

        self.scoring = ScoringService()

    # ======================================
    # List Saved Interview Executions
    # ======================================

    @staticmethod
    def list_executions(
        session_id: str,
        interview_id: str
    ) -> list[str]:

        session_id = str(UUID(session_id))

        interview_id = str(UUID(interview_id))

        directory = (

            INTERVIEW_SESSIONS_DIR

            / session_id

            / interview_id
        )

        if not directory.exists():

            return []

        executions = []

        for path in directory.glob("*.json"):

            try:

                executions.append(
                    str(UUID(path.stem))
                )

            except ValueError:

                continue

        return sorted(executions)

    # ======================================
    # Load Interview Session
    # ======================================

    @staticmethod
    def load_session(
        session_id: str,
        interview_id: str,
        execution_id: str
    ) -> dict:

        session_id = str(UUID(session_id))

        interview_id = str(UUID(interview_id))

        execution_id = str(UUID(execution_id))

        path = (

            INTERVIEW_SESSIONS_DIR

            / session_id

            / interview_id

            / f"{execution_id}.json"
        )

        if not path.is_file():

            raise FileNotFoundError(
                "Interview execution not found."
            )

        session = json.loads(
            path.read_text(encoding="utf-8")
        )

        if (
            session["session_id"] != session_id
            or session["interview_id"] != interview_id
            or session["execution_id"] != execution_id
        ):

            raise ValueError(
                "Interview identity mismatch."
            )

        if session["status"] != "completed":

            raise ValueError(
                "Select a completed interview."
            )

        return session

    # ======================================
    # Prepare Evaluation Input
    # ======================================

    def prepare_evaluation(
        self,
        session_id: str,
        interview_id: str,
        execution_id: str
    ) -> dict:

        session = self.load_session(

            session_id,

            interview_id,

            execution_id
        )

        plan = InterviewService.load_plan(

            session_id,

            interview_id
        )

        questions = [

            item.model_dump(mode="json")

            for item in plan.questions
        ]

        question_map = {

            item["question_id"]: item

            for item in questions
        }

        answers = []

        seen_questions = set()

        seen_answers = set()

        seen_main = set()

        followup_counts = {}

        for raw in session["answers"]:

            if "main_question_id" not in raw:

                raise ValueError(
                    "Old session format. "
                    "Use a Step 11 interview execution."
                )

            answer = AnswerRecord.model_validate(
                raw
            ).model_dump(mode="json")

            main_id = answer["main_question_id"]

            if main_id not in question_map:

                raise ValueError(
                    "Unknown main question."
                )

            if answer["question_id"] in seen_questions:

                raise ValueError(
                    "Duplicate question response."
                )

            if answer["answer_id"] in seen_answers:

                raise ValueError(
                    "Duplicate answer ID."
                )

            seen_questions.add(
                answer["question_id"]
            )

            seen_answers.add(
                answer["answer_id"]
            )

            main = question_map[main_id]

            if answer["sequence"] != main["sequence"]:

                raise ValueError(
                    "Question sequence mismatch."
                )

            if (
                answer["status"] == "answered"
                and not answer["answer"].strip()
            ):

                raise ValueError(
                    "Empty recorded answer."
                )

            if answer["question_kind"] == "main":

                if (
                    answer["question_id"] != main_id
                    or answer["question"] != main["question"]
                    or answer["followup_number"] != 0
                ):

                    raise ValueError(
                        "Main question mismatch."
                    )

                # Use the original plan's rubric.

                answer["expected_keywords"] = (
                    main["expected_keywords"]
                )

                answer["evaluation_criteria"] = (
                    main["evaluation_criteria"]
                )

                seen_main.add(main_id)

            else:

                if main_id not in seen_main:

                    raise ValueError(
                        "Follow-up appears before main answer."
                    )

                count = followup_counts.get(main_id, 0) + 1

                if (
                    count > main["max_followups"]
                    or answer["followup_number"] != count
                    or answer["question_id"] in question_map
                ):

                    raise ValueError(
                        "Invalid follow-up sequence."
                    )

                followup_counts[main_id] = count

                if not answer["evaluation_criteria"]:

                    raise ValueError(
                        "Missing follow-up evaluation criteria."
                    )

            answers.append(answer)

        if seen_main != set(question_map):

            raise ValueError(
                "Completed session is missing main answers."
            )

        return {

            "session_id": session_id,

            "interview_id": interview_id,

            "execution_id": execution_id,

            "questions": questions,

            "answers": answers
        }

    # ======================================
    # Aggregate Evaluation Results
    # ======================================

    def aggregate_results(
        self,
        session_id: str,
        interview_id: str,
        execution_id: str,
        questions: list[dict],
        evaluations: list[AnswerEvaluation]
    ) -> InterviewEvaluation:

        groups = self.scoring.calculate_question_groups(

            questions,

            evaluations
        )

        skill_scores = self.scoring.calculate_skill_scores(
            groups
        )

        overall_score = self.scoring.calculate_overall_score(
            groups
        )

        scored_groups = sum(

            item.group_score is not None

            for item in groups
        )

        strengths = []

        improvements = []

        for item in evaluations:

            if item.status != "evaluated":

                continue

            strengths.extend(item.strengths)

            improvements.extend(
                item.improvement_suggestions
            )

        strengths = list(
            dict.fromkeys(strengths)
        )

        improvements = list(
            dict.fromkeys(improvements)
        )

        failed = sum(
            item.status == "failed"
            for item in evaluations
        )

        skipped = sum(
            item.status == "skipped"
            for item in evaluations
        )

        evaluated = sum(
            item.status == "evaluated"
            for item in evaluations
        )

        if overall_score is None:

            status = "unavailable"

        elif (
            failed
            or skipped
            or scored_groups < len(questions)
        ):

            status = "partial"

        else:

            status = "completed"

        return InterviewEvaluation(

            execution_id=execution_id,

            interview_id=interview_id,

            session_id=session_id,

            overall_score=overall_score,

            total_main_questions=len(questions),

            scored_main_questions=scored_groups,

            evaluation_coverage=round(
                scored_groups / len(questions) * 100,
                2
            ) if questions else 0,

            evaluated_answers=evaluated,

            skipped_answers=skipped,

            failed_answers=failed,

            status=status,

            answer_evaluations=evaluations,

            question_groups=groups,

            skill_evaluations=skill_scores,

            strengths=strengths,

            improvement_areas=improvements,

            scoring_weights=self.scoring.weights,

            main_weight=self.scoring.main_weight,

            followup_weight=self.scoring.followup_weight
        )

    # ======================================
    # Save Evaluation Result
    # ======================================

    @staticmethod
    def save_evaluation(
        evaluation: InterviewEvaluation
    ) -> Path | None:

        if not SAVE_EVALUATION_RESULTS:

            return None

        directory = (

            EVALUATIONS_DIR

            / str(UUID(evaluation.session_id))

            / str(UUID(evaluation.interview_id))

            / str(UUID(evaluation.execution_id))
        )

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

        path = (

            directory

            / f"{evaluation.evaluation_id}.json"
        )

        temporary_path = path.with_suffix(".tmp")

        temporary_path.write_text(

            json.dumps(

                evaluation.model_dump(mode="json"),

                indent=4,

                ensure_ascii=False,

                allow_nan=False
            ),

            encoding="utf-8"
        )

        temporary_path.replace(path)

        return path