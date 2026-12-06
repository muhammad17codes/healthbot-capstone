import os
from dotenv import load_dotenv

from src.graph import (
    build_post_grade_loop_graph,
    build_quiz_and_grade_graph,
    build_research_to_summary_graph,
)
from src.state import create_initial_state


def verify_env() -> None:
    load_dotenv("config.env")
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    tavily_key = os.getenv("TAVILY_API_KEY")
    assert gemini_key, "Missing GEMINI_API_KEY or GOOGLE_API_KEY in .env"
    assert tavily_key, "Missing TAVILY_API_KEY in .env"


def run_cli() -> None:
    verify_env()

    research_graph = build_research_to_summary_graph()
    quiz_graph = build_quiz_and_grade_graph()
    loop_graph = build_post_grade_loop_graph()
    thread_id = "healthbot-cli-session"

    print("=== HealthBot: AI-Powered Patient Education System (CLI) ===")

    while True:
        topic = input(
            "\nWhat health topic or medical condition would you like to learn about? "
        ).strip()
        if not topic:
            print("Please enter a non-empty health topic.")
            continue

        state = dict(create_initial_state(topic=topic))
        print("\nSearching reputable medical sources and preparing your summary...")
        state = dict(research_graph.invoke(state))

        print("\n--- Patient-Friendly Summary ---")
        print(state.get("summary") or "")

        ready = input(
            "\nAre you ready for a comprehension check quiz? (yes/no): "
        ).strip().lower()
        if ready in {"y", "yes", "ready"}:
            state["ready_for_quiz"] = True
            state = dict(quiz_graph.invoke(state))

            print("\n--- Comprehension Check Question ---")
            print(state.get("quiz_question") or "")

            answer = input("\nEnter your answer: ").strip()
            state["user_answer"] = answer
            graded_update = quiz_graph.nodes["grade_answer"].invoke(state)
            state.update(graded_update)

            print("\n--- Grade & Justification ---")
            print(f"Grade: {state.get('grade')}")
            print(f"Justification: {state.get('justification')}")
            print("Citations from Summary:")
            for quote in state.get("citations") or []:
                print(f'  - "{quote}"')
        else:
            print("\nSkipping quiz.")

        next_choice = input(
            "\nWould you like to learn about another health topic or exit? (new/exit): "
        ).strip().lower()
        state["continue_session"] = next_choice in {"new", "y", "yes", "continue", "restart"}

        post_state = dict(
            loop_graph.invoke(state, config={"configurable": {"thread_id": thread_id}})
        )

        if not state["continue_session"]:
            print("\nExiting HealthBot session. Take care and stay well!")
            break

        state = post_state
        print("\nPrevious health topic state reset for privacy.")


if __name__ == "__main__":
    run_cli()