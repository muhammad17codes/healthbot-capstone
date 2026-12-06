import os
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_tavily import TavilySearch

from src.prompts import (
    GRADING_SYSTEM_PROMPT,
    QUIZ_SYSTEM_PROMPT,
    SUMMARY_SYSTEM_PROMPT,
    QuizGradingResult,
    QuizItem,
)
from src.state import HealthBotState, create_initial_state

load_dotenv("config.env")

TRUSTED_HEALTH_DOMAINS = [
    "mayoclinic.org",
    "cdc.gov",
    "nih.gov",
    "medlineplus.gov",
    "heart.org",
    "diabetes.org",
]


def _extract_text_content(content: object) -> str:
    """Normalize string or list-block LLM responses into plain text."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
        return "\n".join(parts).strip()
    return str(content).strip()


def _normalize_citations(raw_citations: object) -> list[str]:
    """Ensure citations is always a clean list of non-empty strings."""
    if isinstance(raw_citations, str):
        cleaned = raw_citations.strip()
        return [cleaned] if cleaned else []
    if isinstance(raw_citations, list):
        result: list[str] = []
        for item in raw_citations:
            if item is None:
                continue
            text = _extract_text_content(item)
            if text:
                result.append(text)
        return result
    return []


def get_llm(temperature: float = 0.2) -> ChatGoogleGenerativeAI:
    """Initialize Gemini chat model from environment variables."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    assert api_key, "Missing GEMINI_API_KEY or GOOGLE_API_KEY in .env"
    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        api_key=api_key,
        temperature=temperature,
    )


def search_medical_topic(state: HealthBotState) -> dict:
    """Search reputable health sources via Tavily for the requested topic."""
    assert os.getenv("TAVILY_API_KEY"), "Missing TAVILY_API_KEY in .env"
    topic = (state.get("topic") or "").strip()
    assert topic, "Health topic is required before searching."

    search_tool = TavilySearch(
        max_results=5,
        search_depth="basic",
        include_domains=TRUSTED_HEALTH_DOMAINS,
    )
    query = f"{topic} patient overview symptoms treatment care"
    raw = search_tool.invoke({"query": query})

    results_list = raw.get("results", []) if isinstance(raw, dict) else raw
    formatted_chunks: list[str] = []
    if isinstance(results_list, list):
        for idx, item in enumerate(results_list, start=1):
            if isinstance(item, dict):
                title = item.get("title", "Medical Source")
                url = item.get("url", "")
                content = item.get("content", "")
                formatted_chunks.append(f"[Source {idx}: {title} ({url})]\n{content}")
            else:
                formatted_chunks.append(f"[Source {idx}]\n{item}")

    combined_text = "\n\n".join(formatted_chunks) if formatted_chunks else str(raw)
    return {
        "search_results": combined_text,
        "messages": [
            HumanMessage(content=f"Learn about health topic: {topic}"),
            AIMessage(content=f"Retrieved Tavily search results for '{topic}'."),
        ],
    }


def summarize_results(state: HealthBotState) -> dict:
    """Generate a 3-4 paragraph patient-friendly summary strictly from search_results."""
    llm = get_llm(temperature=0.2)
    topic = state.get("topic") or ""
    search_text = state.get("search_results") or ""

    prompt = (
        f"Topic: {topic}\n\n"
        f"<search_results>\n{search_text}\n</search_results>\n\n"
        "Write a clear 3-4 paragraph patient-friendly summary using ONLY <search_results>."
    )
    response = llm.invoke(
        [
            SystemMessage(content=SUMMARY_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]
    )
    summary_text = _extract_text_content(response.content)
    return {
        "summary": summary_text,
        "messages": [AIMessage(content=summary_text)],
    }


def generate_quiz_question(state: HealthBotState) -> dict:
    """Generate a single comprehension question grounded strictly in the summary."""
    llm = get_llm(temperature=0.2)
    structured_llm = llm.with_structured_output(QuizItem)
    summary_text = state.get("summary") or ""

    result: QuizItem = structured_llm.invoke(
        [
            SystemMessage(content=QUIZ_SYSTEM_PROMPT),
            HumanMessage(
                content=f"<patient_summary>\n{summary_text}\n</patient_summary>"
            ),
        ]
    )
    question_text = result.question.strip()
    return {
        "quiz_question": question_text,
        "messages": [AIMessage(content=f"Quiz Question: {question_text}")],
    }


def grade_quiz_answer(state: HealthBotState) -> dict:
    """Grade the patient's answer strictly against the summary with citations."""
    llm = get_llm(temperature=0.1)
    structured_llm = llm.with_structured_output(QuizGradingResult)

    summary_text = state.get("summary") or ""
    question = state.get("quiz_question") or ""
    answer = state.get("user_answer") or ""

    prompt = (
        f"<patient_summary>\n{summary_text}\n</patient_summary>\n\n"
        f"Quiz Question: {question}\n"
        f"Patient Answer: {answer}"
    )
    graded: QuizGradingResult = structured_llm.invoke(
        [
            SystemMessage(content=GRADING_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]
    )
    grade_clean = (graded.grade or "N/A").strip()
    justification_clean = (graded.justification or "").strip()
    citations_clean = _normalize_citations(graded.citations)

    feedback_text = (
        f"Grade: {grade_clean}\n"
        f"Justification: {justification_clean}\n"
        f"Citations: {' | '.join(citations_clean)}"
    )
    return {
        "grade": grade_clean,
        "justification": justification_clean,
        "citations": citations_clean,
        "messages": [
            HumanMessage(content=f"Patient Quiz Answer: {answer}"),
            AIMessage(content=feedback_text),
        ],
    }


def reset_session_state(state: HealthBotState) -> dict:
    """Reset prior health state when starting a new topic to protect patient privacy."""
    return create_initial_state(topic=None)