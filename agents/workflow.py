from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.checkpoint.memory import InMemorySaver

from agents.state import InterviewState

from agents.followup_agent import FollowupAgent

from agents.interview_nodes import (
    initialize_interview,
    ask_question,
    wait_for_answer,
    record_answer,
    analyze_answer,
    prepare_followup,
    advance_question,
    complete_interview,
    cancel_interview
)

from agents.interview_router import (
    route_after_response,
    route_after_answer,
    route_after_analysis,
    route_after_advance
)


def build_interview_workflow(
    followup_agent: FollowupAgent,
    checkpointer=None
):

    workflow = StateGraph(InterviewState)

    def analysis_node(state: InterviewState):

        return analyze_answer(
            state,
            followup_agent
        )

    nodes = {

        "initialize_interview": initialize_interview,

        "ask_question": ask_question,

        "wait_for_answer": wait_for_answer,

        "record_answer": record_answer,

        "analyze_answer": analysis_node,

        "prepare_followup": prepare_followup,

        "advance_question": advance_question,

        "complete_interview": complete_interview,

        "cancel_interview": cancel_interview
    }

    for name, node in nodes.items():

        workflow.add_node(name, node)

    # Normal edges

    workflow.add_edge(
        START,
        "initialize_interview"
    )

    workflow.add_edge(
        "initialize_interview",
        "ask_question"
    )

    workflow.add_edge(
        "ask_question",
        "wait_for_answer"
    )

    workflow.add_edge(
        "prepare_followup",
        "wait_for_answer"
    )

    # Conditional routing

    workflow.add_conditional_edges(

        "wait_for_answer",

        route_after_response,

        {

            "record_answer": "record_answer",

            "cancel_interview": "cancel_interview"
        }
    )

    workflow.add_conditional_edges(

        "record_answer",

        route_after_answer,

        {

            "analyze_answer": "analyze_answer",

            "advance_question": "advance_question"
        }
    )

    workflow.add_conditional_edges(

        "analyze_answer",

        route_after_analysis,

        {

            "prepare_followup": "prepare_followup",

            "advance_question": "advance_question"
        }
    )

    workflow.add_conditional_edges(

        "advance_question",

        route_after_advance,

        {

            "ask_question": "ask_question",

            "complete_interview": "complete_interview"
        }
    )

    workflow.add_edge(
        "complete_interview",
        END
    )

    workflow.add_edge(
        "cancel_interview",
        END
    )

    if checkpointer is None:

        checkpointer = InMemorySaver()

    return workflow.compile(
        checkpointer=checkpointer
    )