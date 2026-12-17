from typing import TypedDict, Literal

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from agents.evaluation_agent import EvaluationAgent

from services.evaluation_service import EvaluationService

from schemas.evaluation import AnswerEvaluation


class EvaluationState(TypedDict):

    session_id: str

    interview_id: str

    execution_id: str

    questions: list[dict]

    answers: list[dict]

    current_index: int

    evaluations: list[dict]

    result: dict | None

    saved_path: str | None


def build_evaluation_workflow(
    evaluation_agent: EvaluationAgent,
    evaluation_service: EvaluationService
):

    # ======================================
    # Node 1: Initialize Evaluation
    # ======================================

    def initialize(
        state: EvaluationState
    ) -> dict:

        return {

            "current_index": 0,

            "evaluations": [],

            "result": None,

            "saved_path": None
        }

    # ======================================
    # Node 2: Evaluate Current Answer
    # ======================================

    def evaluate(
        state: EvaluationState
    ) -> dict:

        index = state["current_index"]

        answer = state["answers"][index]

        main_question = next(

            item

            for item in state["questions"]

            if item["question_id"]
            == answer["main_question_id"]
        )

        print(

            f'\nEvaluating answer {index + 1} '

            f'of {len(state["answers"])}...'
        )

        result = evaluation_agent.evaluate_answer(

            answer,

            main_question
        )

        score = (

            result.weighted_score

            if result.weighted_score is not None

            else "N/A"
        )

        print("Status:", result.status)

        print("Score:", score)

        return {

            "evaluations": [

                *state["evaluations"],

                result.model_dump(mode="json")
            ],

            "current_index": index + 1
        }

    # ======================================
    # Node 3: Aggregate Results
    # ======================================

    def aggregate(
        state: EvaluationState
    ) -> dict:

        evaluations = [

            AnswerEvaluation.model_validate(item)

            for item in state["evaluations"]
        ]

        result = evaluation_service.aggregate_results(

            session_id=state["session_id"],

            interview_id=state["interview_id"],

            execution_id=state["execution_id"],

            questions=state["questions"],

            evaluations=evaluations
        )

        return {

            "result": result.model_dump(mode="json")
        }

    # ======================================
    # Node 4: Save Results
    # ======================================

    def save(
        state: EvaluationState
    ) -> dict:

        from schemas.evaluation import (
            InterviewEvaluation
        )

        result = InterviewEvaluation.model_validate(
            state["result"]
        )

        path = evaluation_service.save_evaluation(
            result
        )

        return {

            "saved_path": str(path) if path else None
        }

    # ======================================
    # Conditional Routing
    # ======================================

    def route(
        state: EvaluationState
    ) -> Literal["evaluate", "aggregate"]:

        if state["current_index"] >= len(state["answers"]):

            return "aggregate"

        return "evaluate"

    # ======================================
    # Build StateGraph
    # ======================================

    workflow = StateGraph(EvaluationState)

    workflow.add_node(
        "initialize", initialize
    )

    workflow.add_node(
        "evaluate", evaluate
    )

    workflow.add_node(
        "aggregate", aggregate
    )

    workflow.add_node(
        "save", save
    )

    workflow.add_edge(
        START, "initialize"
    )

    workflow.add_conditional_edges(

        "initialize",

        route,

        {
            "evaluate": "evaluate",
            "aggregate": "aggregate"
        }
    )

    workflow.add_conditional_edges(

        "evaluate",

        route,

        {
            "evaluate": "evaluate",
            "aggregate": "aggregate"
        }
    )

    workflow.add_edge(
        "aggregate", "save"
    )

    workflow.add_edge(
        "save", END
    )

    return workflow.compile()