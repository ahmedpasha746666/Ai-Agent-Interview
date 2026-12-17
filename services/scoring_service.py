import math

from collections import defaultdict

from config import (
    EVALUATION_WEIGHTS,
    EVALUATION_MAIN_WEIGHT,
    EVALUATION_FOLLOWUP_WEIGHT
)

from schemas.evaluation import (
    EvaluationMetrics,
    AnswerEvaluation,
    QuestionGroupEvaluation,
    SkillEvaluation
)


class ScoringService:

    def __init__(self):

        self.weights = dict(EVALUATION_WEIGHTS)

        self.main_weight = EVALUATION_MAIN_WEIGHT

        self.followup_weight = EVALUATION_FOLLOWUP_WEIGHT

        self.validate_weights()

    def validate_weights(self):

        values = list(self.weights.values())

        if any(
            not math.isfinite(value) or value < 0
            for value in values
        ):
            raise ValueError("Invalid evaluation weights.")

        if not math.isclose(
            sum(values), 1.0, abs_tol=1e-6
        ):
            raise ValueError(
                "Evaluation weights must total 1.0."
            )

        group_weights = [
            self.main_weight,
            self.followup_weight
        ]

        if any(
            not math.isfinite(value) or value < 0
            for value in group_weights
        ):
            raise ValueError("Invalid group weights.")

        if not math.isclose(
            sum(group_weights), 1.0, abs_tol=1e-6
        ):
            raise ValueError(
                "Main and follow-up weights must total 1.0."
            )

    # ======================================
    # Calculate Individual Answer Score
    # ======================================

    def calculate_answer_score(
        self,
        metrics: EvaluationMetrics
    ) -> float:

        scores = metrics.model_dump()

        # Metrics marked not applicable (None) are
        # excluded and the remaining weights are
        # renormalized so the score stays on 0-100.

        applicable = {
            key: weight
            for key, weight in self.weights.items()
            if scores.get(key) is not None
        }

        total_weight = sum(applicable.values())

        if total_weight <= 0:

            raise ValueError(
                "No applicable evaluation metrics."
            )

        result = sum(
            scores[key] * weight
            for key, weight in applicable.items()
        ) / total_weight

        return round(min(max(result, 0.0), 100.0), 2)

    # ======================================
    # Calculate Main Question Group Scores
    # ======================================

    def calculate_question_groups(
        self,
        questions: list[dict],
        evaluations: list[AnswerEvaluation]
    ) -> list[QuestionGroupEvaluation]:

        grouped = defaultdict(list)

        for item in evaluations:

            grouped[item.main_question_id].append(item)

        results = []

        for question in questions:

            question_id = question["question_id"]

            records = grouped[question_id]

            main = next(
                (
                    item for item in records
                    if item.question_kind == "main"
                ),
                None
            )

            followups = [
                item for item in records
                if item.question_kind == "followup"
            ]

            valid_followups = [
                item.weighted_score
                for item in followups
                if item.weighted_score is not None
            ]

            main_score = (
                main.weighted_score
                if main is not None
                else None
            )

            followup_average = (
                sum(valid_followups) / len(valid_followups)
                if valid_followups
                else None
            )

            group_score = None

            if main_score is not None:

                if followup_average is None:

                    group_score = main_score

                else:

                    group_score = (
                        main_score * self.main_weight
                        + followup_average * self.followup_weight
                    )

            results.append(

                QuestionGroupEvaluation(

                    main_question_id=question_id,

                    sequence=question["sequence"],

                    topic=question["topic"],

                    main_score=main_score,

                    followup_average=(
                        round(followup_average, 2)
                        if followup_average is not None
                        else None
                    ),

                    group_score=(
                        round(group_score, 2)
                        if group_score is not None
                        else None
                    ),

                    evaluated_followups=sum(
                        item.status == "evaluated"
                        for item in followups
                    ),

                    skipped_followups=sum(
                        item.status == "skipped"
                        for item in followups
                    ),

                    failed_followups=sum(
                        item.status == "failed"
                        for item in followups
                    )
                )
            )

        return results

    # ======================================
    # Skill-wise Evaluation
    # ======================================

    @staticmethod
    def calculate_skill_scores(
        groups: list[QuestionGroupEvaluation]
    ) -> list[SkillEvaluation]:

        skills = defaultdict(list)

        for group in groups:

            skills[group.topic].append(group)

        results = []

        for topic, records in skills.items():

            valid_scores = [
                item.group_score
                for item in records
                if item.group_score is not None
            ]

            results.append(

                SkillEvaluation(

                    skill=topic,

                    total_questions=len(records),

                    scored_questions=len(valid_scores),

                    average_score=(
                        round(
                            sum(valid_scores)
                            / len(valid_scores),
                            2
                        )
                        if valid_scores
                        else None
                    )
                )
            )

        return results

    # ======================================
    # Overall Interview Score
    # ======================================

    @staticmethod
    def calculate_overall_score(
        groups: list[QuestionGroupEvaluation]
    ) -> float | None:

        scores = [
            item.group_score
            for item in groups
            if item.group_score is not None
        ]

        if not scores:

            return None

        return round(
            sum(scores) / len(scores),
            2
        )