from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from src.nodes import (
    generate_quiz_question,
    grade_quiz_answer,
    reset_session_state,
    search_medical_topic,
    summarize_results,
)
from src.state import HealthBotState


def route_after_evaluation(state: HealthBotState) -> str:
    """Route to state reset for another topic or end the session."""
    if state.get("continue_session") is True:
        return "reset_state"
    return "end_session"


def _end_session_node(state: HealthBotState) -> dict:
    """Terminal node when the patient chooses to exit."""
    return {"continue_session": False}


def build_research_to_summary_graph():
    """Compile workflow for searching medical sources and summarizing results."""
    builder = StateGraph(HealthBotState)
    builder.add_node("search", search_medical_topic)
    builder.add_node("summarize", summarize_results)
    builder.add_edge(START, "search")
    builder.add_edge("search", "summarize")
    builder.add_edge("summarize", END)
    return builder.compile()


def build_quiz_and_grade_graph():
    """Compile workflow for generating a quiz question and grading the response."""
    builder = StateGraph(HealthBotState)
    builder.add_node("generate_quiz", generate_quiz_question)
    builder.add_node("grade_answer", grade_quiz_answer)
    builder.add_edge(START, "generate_quiz")
    builder.add_edge("generate_quiz", "grade_answer")
    builder.add_edge("grade_answer", END)
    return builder.compile()


def build_post_grade_loop_graph():
    """Compile conditional post-grading loop with checkpointer and state reset."""
    builder = StateGraph(HealthBotState)
    builder.add_node("reset_state", reset_session_state)
    builder.add_node("end_session", _end_session_node)
    builder.add_conditional_edges(
        START,
        route_after_evaluation,
        {
            "reset_state": "reset_state",
            "end_session": "end_session",
        },
    )
    builder.add_edge("reset_state", END)
    builder.add_edge("end_session", END)
    return builder.compile(checkpointer=MemorySaver())