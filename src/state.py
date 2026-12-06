from typing import Annotated, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class HealthBotState(TypedDict):
    """Shared state across HealthBot LangGraph nodes."""

    messages: Annotated[list, add_messages]  # List of messages exchanged between the user and the bot
    topic: Optional[str]  # The current topic of discussion
    search_results: Optional[str]  # Search results from the research node
    summary: Optional[str]  # Summary generated from the research results
    ready_for_quiz: Optional[bool]  # Flag indicating if the user is ready for a quiz
    quiz_question: Optional[str]  # Quiz questions generated based on the summary
    user_answer: Optional[str]  # User's answer to the quiz question
    grade: Optional[str]  # Grade or feedback on the user's answer
    justification: Optional[str]  # Justification for the grade or feedback
    citations: Optional[str]  # Citations or references for the information provided
    continue_session: Optional[bool]  # Flag indicating if the user wants to continue the session

def create_initial_state(topic: Optional[str] = None) -> HealthBotState:
    """Return a clean initial state dictionary for a patient session"""
    return {
        "messages": [],
        "topic": topic,
        "search_results": None,
        "summary": None,
        "ready_for_quiz": False,
        "quiz_question": None,
        "user_answer": None,
        "grade": None,
        "justification": None,
        "citations": [],
        "continue_session": None,
    }