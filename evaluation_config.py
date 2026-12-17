"""
Backward-compatible access to evaluation settings.

All evaluation settings now live in config.py so every
module reads the same values. Weights are fractions
that total 1.0 (environment values such as 40 are
converted to 0.4 automatically).
"""

import math

from config import (
    ENABLE_ANSWER_EVALUATION,
    ENABLE_EVALUATION_RAG,
    SAVE_EVALUATION_RESULTS,
    EVALUATION_WEIGHTS,
    EVALUATION_MAIN_WEIGHT,
    EVALUATION_FOLLOWUP_WEIGHT,
    MAX_EVALUATION_CONTEXT_CHARACTERS,
    EVALUATIONS_DIR
)


# Legacy names

MAIN_QUESTION_WEIGHT = EVALUATION_MAIN_WEIGHT

FOLLOWUP_WEIGHT = EVALUATION_FOLLOWUP_WEIGHT


def validate_evaluation_config():

    if any(
        weight <= 0
        for weight in EVALUATION_WEIGHTS.values()
    ):
        raise ValueError(
            "Evaluation weights must be positive."
        )

    if not math.isclose(
        sum(EVALUATION_WEIGHTS.values()),
        1.0,
        abs_tol=1e-6
    ):
        raise ValueError(
            "Evaluation weights must total 100%."
        )

    if (
        EVALUATION_MAIN_WEIGHT <= 0
        or EVALUATION_FOLLOWUP_WEIGHT < 0
        or not math.isclose(
            EVALUATION_MAIN_WEIGHT
            + EVALUATION_FOLLOWUP_WEIGHT,
            1.0,
            abs_tol=1e-6
        )
    ):
        raise ValueError(
            "Invalid main and follow-up weights."
        )

    if MAX_EVALUATION_CONTEXT_CHARACTERS <= 0:
        raise ValueError(
            "Invalid evaluation context limit."
        )


validate_evaluation_config()
