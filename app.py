import html
import re
import time
import streamlit as st
from dotenv import load_dotenv

from src.graph import (
    build_post_grade_loop_graph,
    build_quiz_and_grade_graph,
    build_research_to_summary_graph,
)
from src.state import create_initial_state

load_dotenv(".env")

st.set_page_config(
    page_title="HealthBot | Interactive Patient Education",
    page_icon="🩺",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Custom CSS & Animated Talking HealthBot SVG Component
# ---------------------------------------------------------------------------
def inject_custom_css():
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 3rem;
            max-width: 1120px;
        }
        .hb-stage-card {
            background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 50%, #f8fafc 100%);
            border: 1px solid #bae6fd;
            border-radius: 20px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 24px rgba(2, 132, 199, 0.08);
            display: flex;
            align-items: center;
            gap: 1.25rem;
        }
        @keyframes hb-float {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-5px); }
        }
        @keyframes hb-pulse-ring {
            0% { transform: scale(0.95); opacity: 0.75; }
            70% { transform: scale(1.12); opacity: 0; }
            100% { transform: scale(1.12); opacity: 0; }
        }
        @keyframes hb-talk-mouth {
            0%, 100% { ry: 2px; rx: 8px; }
            20% { ry: 6px; rx: 10px; }
            45% { ry: 3px; rx: 7px; }
            70% { ry: 7px; rx: 9px; }
        }
        @keyframes hb-blink {
            0%, 92%, 100% { transform: scaleY(1); }
            95% { transform: scaleY(0.1); }
        }
        @keyframes hb-wave {
            0%, 100% { height: 6px; }
            50% { height: 22px; }
        }
        .hb-avatar-wrapper {
            position: relative;
            width: 88px;
            height: 88px;
            flex-shrink: 0;
            animation: hb-float 3.4s ease-in-out infinite;
        }
        .hb-pulse {
            position: absolute;
            inset: -4px;
            border-radius: 50%;
            border: 3px solid #0ea5e9;
            animation: hb-pulse-ring 2s cubic-bezier(0.24, 0, 0.38, 1) infinite;
        }
        .hb-eye {
            transform-origin: center;
            animation: hb-blink 4.5s infinite;
        }
        .hb-mouth-speaking {
            animation: hb-talk-mouth 0.32s ease-in-out infinite;
        }
        .hb-wave-bars {
            display: inline-flex;
            align-items: center;
            gap: 3px;
            height: 24px;
            margin-left: 10px;
            vertical-align: middle;
        }
        .hb-wave-bars span {
            display: inline-block;
            width: 3.5px;
            border-radius: 999px;
            background: #0284c7;
            animation: hb-wave 0.65s ease-in-out infinite;
        }
        .hb-wave-bars span:nth-child(2) { animation-delay: 0.15s; }
        .hb-wave-bars span:nth-child(3) { animation-delay: 0.30s; }
        .hb-wave-bars span:nth-child(4) { animation-delay: 0.12s; }
        .hb-wave-bars span:nth-child(5) { animation-delay: 0.25s; }
        .hb-status-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 0.78rem;
            font-weight: 600;
            color: #0369a1;
            background: #e0f2fe;
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 0.35rem;
        }
        .hb-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10b981;
            display: inline-block;
        }
        .hb-speech-bubble {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-left: 5px solid #0284c7;
            border-radius: 16px;
            padding: 1.15rem 1.35rem;
            margin: 0.65rem 0 1rem 0;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
            color: #0f172a;
            line-height: 1.65;
            font-size: 1.02rem;
            animation: hb-fade-slide 0.35s ease-out;
        }
        .hb-user-bubble {
            background: #f1f5f9;
            border: 1px solid #cbd5e1;
            border-right: 5px solid #0d9488;
            border-radius: 16px;
            padding: 0.95rem 1.25rem;
            margin: 0.65rem 0 1rem auto;
            max-width: 85%;
            color: #1e293b;
            line-height: 1.55;
            animation: hb-fade-slide 0.3s ease-out;
        }
        @keyframes hb-fade-slide {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .hb-cursor {
            display: inline-block;
            width: 8px;
            height: 1.05em;
            background: #0284c7;
            margin-left: 3px;
            vertical-align: text-bottom;
            animation: hb-cursor-blink 0.7s steps(2) infinite;
        }
        @keyframes hb-cursor-blink {
            0%, 100% { opacity: 1; }
            50% { opacity: 0; }
        }
        .hb-grade-badge {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.75rem;
            font-weight: 800;
            color: #065f46;
            background: #d1fae5;
            border: 2px solid #10b981;
            border-radius: 16px;
            padding: 0.5rem 1.25rem;
            margin-bottom: 0.5rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_healthbot_header(status_text: str, is_speaking: bool = False):
    """Render the animated HealthBot avatar card without 4-space Markdown code-block issues."""
    mouth_svg = (
        '<ellipse class="hb-mouth-speaking" cx="50" cy="64" rx="8" ry="4" fill="#38bdf8" />'
        if is_speaking
        else '<path d="M 41 63 Q 50 70 59 63" stroke="#38bdf8" stroke-width="3.2" fill="none" stroke-linecap="round" />'
    )
    wave_html = (
        '<span class="hb-wave-bars" title="HealthBot Speaking">'
        "<span></span><span></span><span></span><span></span><span></span>"
        "</span>"
        if is_speaking
        else ""
    )

    card_html = (
        '<div class="hb-stage-card">'
        '<div class="hb-avatar-wrapper">'
        '<div class="hb-pulse"></div>'
        '<svg viewBox="0 0 100 100" width="88" height="88" xmlns="http://www.w3.org/2000/svg">'
        "<defs>"
        '<linearGradient id="hbHeadGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#0284c7"/>'
        '<stop offset="100%" stop-color="#0369a1"/>'
        "</linearGradient>"
        "</defs>"
        '<line x1="50" y1="8" x2="50" y2="19" stroke="#0284c7" stroke-width="4" stroke-linecap="round"/>'
        '<circle cx="50" cy="7" r="4.5" fill="#10b981"/>'
        '<rect x="16" y="19" width="68" height="62" rx="20" fill="url(#hbHeadGrad)" stroke="#e0f2fe" stroke-width="2.5"/>'
        '<rect x="46" y="23" width="8" height="3" rx="1" fill="#bae6fd"/>'
        '<rect x="48.5" y="20.5" width="3" height="8" rx="1" fill="#bae6fd"/>'
        '<rect x="24" y="33" width="52" height="40" rx="13" fill="#0f172a"/>'
        '<g class="hb-eye">'
        '<circle cx="38" cy="48" r="5" fill="#38bdf8"/>'
        '<circle cx="39.5" cy="46.5" r="1.6" fill="#ffffff"/>'
        "</g>"
        '<g class="hb-eye">'
        '<circle cx="62" cy="48" r="5" fill="#38bdf8"/>'
        '<circle cx="63.5" cy="46.5" r="1.6" fill="#ffffff"/>'
        "</g>"
        '<ellipse cx="31" cy="57" rx="3.5" ry="2" fill="#0284c7" opacity="0.55"/>'
        '<ellipse cx="69" cy="57" rx="3.5" ry="2" fill="#0284c7" opacity="0.55"/>'
        f"{mouth_svg}"
        '<rect x="10" y="42" width="6" height="16" rx="3" fill="#0ea5e9"/>'
        '<rect x="84" y="42" width="6" height="16" rx="3" fill="#0ea5e9"/>'
        "</svg>"
        "</div>"
        '<div style="flex:1; min-width:0;">'
        '<div class="hb-status-badge">'
        '<span class="hb-dot"></span>'
        "<span>MediTech Solutions • AI Patient Educator</span>"
        f"{wave_html}"
        "</div>"
        '<h2 style="margin:0; font-size:1.45rem; color:#0f172a;">HealthBot Interactive Assistant</h2>'
        f'<p style="margin:0.25rem 0 0 0; color:#475569; font-size:0.95rem;">{html.escape(status_text)}</p>'
        "</div>"
        "</div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)


def format_bubble_html(text: str, cursor: bool = False) -> str:
    """Safely convert newlines/paragraphs into single-line HTML inside HealthBot's speech bubble."""
    escaped = html.escape(text)
    paragraphs = [p.strip().replace("\n", "<br>") for p in escaped.split("\n\n") if p.strip()]
    body = "<br><br>".join(paragraphs) if paragraphs else escaped.replace("\n", "<br>")
    cursor_span = '<span class="hb-cursor"></span>' if cursor else ""
    return f'<div class="hb-speech-bubble"><strong>🩺 HealthBot:</strong><br>{body}{cursor_span}</div>'


def speak_message(
    message_key: str,
    text: str,
    header_placeholder,
    status_text: str,
    animate_speed: bool = True,
):
    """Animate HealthBot speaking a message word-by-word once per message_key."""
    spoken_keys: set = st.session_state.spoken_keys
    bubble_slot = st.empty()

    if message_key not in spoken_keys and text.strip():
        with header_placeholder.container():
            render_healthbot_header(status_text=status_text, is_speaking=True)

        words = text.split(" ")
        chunk_size = 1 if len(words) <= 45 else max(2, len(words) // 55)
        delay = 0.035 if len(words) <= 45 else 0.025

        accumulated: list[str] = []
        for idx in range(0, len(words), chunk_size):
            accumulated.extend(words[idx : idx + chunk_size])
            partial = " ".join(accumulated)
            bubble_slot.markdown(format_bubble_html(partial, cursor=True), unsafe_allow_html=True)
            if animate_speed:
                time.sleep(delay)

        spoken_keys.add(message_key)
        with header_placeholder.container():
            render_healthbot_header(status_text=status_text, is_speaking=False)

    bubble_slot.markdown(format_bubble_html(text, cursor=False), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# LangGraph Setup & State Helpers
# ---------------------------------------------------------------------------
@st.cache_resource
def get_compiled_graphs():
    return (
        build_research_to_summary_graph(),
        build_quiz_and_grade_graph(),
        build_post_grade_loop_graph(),
    )


def init_ui_state():
    if "stage" not in st.session_state:
        st.session_state.stage = "topic"  # topic -> summary -> quiz -> feedback -> ended
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = "healthbot-streamlit-session"
    if "hb_state" not in st.session_state:
        st.session_state.hb_state = dict(create_initial_state())
    if "privacy_banner" not in st.session_state:
        st.session_state.privacy_banner = None
    if "spoken_keys" not in st.session_state:
        st.session_state.spoken_keys = set()
    if "turn_counter" not in st.session_state:
        st.session_state.turn_counter = 0
    if "topic_draft" not in st.session_state:
        st.session_state.topic_draft = ""
    if "topic_input_box" not in st.session_state:
        st.session_state.topic_input_box = ""


def estimate_reading_info(text: str) -> tuple[int, str]:
    words = re.findall(r"\b\w+\b", text)
    word_count = len(words)
    if word_count == 0:
        return 0, "N/A"
    minutes = max(1, round(word_count / 180))
    sentences = max(1, len(re.findall(r"[.!?]+", text)))
    syllables = sum(max(1, len(re.findall(r"[aeiouyAEIOUY]{1,2}", w))) for w in words)
    fk_grade = 0.39 * (word_count / sentences) + 11.8 * (syllables / word_count) - 15.59
    level = "Patient-Friendly" if fk_grade <= 8.5 else "Moderate"
    return minutes, level


def normalize_citations_for_ui(raw_citations: object) -> list[str]:
    if isinstance(raw_citations, str):
        cleaned = raw_citations.strip()
        return [cleaned] if cleaned else []
    if isinstance(raw_citations, list):
        return [str(c).strip() for c in raw_citations if c is not None and str(c).strip()]
    return []


def trigger_state_reset(loop_graph):
    st.session_state.hb_state["continue_session"] = True
    reset_state = loop_graph.invoke(
        st.session_state.hb_state,
        config={"configurable": {"thread_id": st.session_state.thread_id}},
    )
    st.session_state.hb_state = dict(reset_state)
    st.session_state.stage = "topic"
    st.session_state.turn_counter += 1
    st.session_state.topic_draft = " "
    st.session_state.privacy_banner = (
        "Previous health topic and quiz state cleared for patient privacy."
    )


# ---------------------------------------------------------------------------
# Main Application Execution
# ---------------------------------------------------------------------------
inject_custom_css()
init_ui_state()
research_graph, quiz_graph, loop_graph = get_compiled_graphs()

with st.sidebar:
    st.title("🩺 HealthBot")
    st.caption("MediTech Solutions • Patient Education")

    steps = ["1. Choose Topic", "2. Read Summary", "3. Comprehension Quiz", "4. Grade & Citations"]
    step_idx_map = {"topic": 0, "summary": 1, "quiz": 2, "feedback": 3, "ended": 3}
    idx = step_idx_map.get(st.session_state.stage, 0)
    st.progress((idx + 1) / len(steps))
    for i, label in enumerate(steps):
        icon = "✅" if i < idx else ("▶️" if i == idx else "⚪")
        st.write(f"{icon} {label}")

    st.divider()
    st.caption("🔒 **Privacy Protection**")
    st.write("Starting a new topic wipes all prior medical context from memory.")
    if st.button("🔄 Reset State & New Topic", use_container_width=True):
        trigger_state_reset(loop_graph)
        st.rerun()

header_slot = st.empty()
stage_status_map = {
    "topic": "Listening — Tell me which health topic or medical condition you'd like to explore.",
    "summary": "Explaining — Here is your grounded summary from trusted medical sources.",
    "quiz": "Checking Understanding — Answer the comprehension question below.",
    "feedback": "Reviewing — Here is your evaluation with exact citations from the summary.",
    "ended": "Session Complete — Wishing you good health!",
}
with header_slot.container():
    render_healthbot_header(
        status_text=stage_status_map.get(st.session_state.stage, "Ready to help."),
        is_speaking=False,
    )

if st.session_state.privacy_banner:
    st.success(f"🔒 {st.session_state.privacy_banner}")
    st.session_state.privacy_banner = None

turn = st.session_state.turn_counter

# ---------------------------------------------------------------------------
# STAGE 1: Topic Selection
# ---------------------------------------------------------------------------
if st.session_state.stage == "topic":
    greeting_text = (
        "Hello! I'm HealthBot, your personal patient education guide. "
        "What health topic or medical condition would you like to learn about today? "
        "You can pick a common topic below or type any condition in your own words."
    )
    speak_message(
        message_key=f"greeting_{turn}",
        text=greeting_text,
        header_placeholder=header_slot,
        status_text=stage_status_map["topic"],
    )

    # Sync any pending preset or reset value BEFORE instantiating the widget
    if st.session_state.topic_draft != "":
        st.session_state.topic_input_box = st.session_state.topic_draft.strip()
        st.session_state.topic_draft = ""

    presets = [
        "Type 2 Diabetes",
        "Hypertension",
        "Asthma Care",
        "Iron Deficiency Anemia",
    ]
    cols = st.columns(len(presets))
    for col, preset in zip(cols, presets):
        if col.button(f"💊 {preset}", use_container_width=True, key=f"preset_{preset}"):
            st.session_state.topic_draft = preset
            st.rerun()

    with st.form("topic_input_form"):
        typed_topic = st.text_input(
            "Or enter any health topic / medical condition:",
            key="topic_input_box",
            placeholder="e.g., Seasonal allergies, High cholesterol, Migraine care...",
        )
        submitted = st.form_submit_button("Ask HealthBot", type="primary")

    selected_topic = typed_topic.strip()
    if submitted and selected_topic:
        with header_slot.container():
            render_healthbot_header(
                status_text=f"Researching reputable medical sources for '{selected_topic}'...",
                is_speaking=True,
            )
        with st.spinner(f"Searching reputable health sources for '{selected_topic}'..."):
            st.session_state.hb_state = dict(create_initial_state(topic=selected_topic))
            st.session_state.hb_state = dict(research_graph.invoke(st.session_state.hb_state))
            st.session_state.stage = "summary"
        st.rerun()

# ---------------------------------------------------------------------------
# STAGE 2: Patient Summary & Readiness Check
# ---------------------------------------------------------------------------
elif st.session_state.stage == "summary":
    topic = st.session_state.hb_state.get("topic") or ""
    summary = st.session_state.hb_state.get("summary") or ""
    mins, readability = estimate_reading_info(summary)

    st.markdown(
        f'<div class="hb-user-bubble"><strong>🧑 You:</strong> I\'d like to learn about <b>{html.escape(topic)}</b>.</div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    c1.metric("⏱️ Estimated Reading Time", f"~{mins} min")
    c2.metric("📖 Readability Level", readability)

    speak_message(
        message_key=f"summary_{turn}_{topic}",
        text=summary,
        header_placeholder=header_slot,
        status_text=stage_status_map["summary"],
    )

    col_dl, col_quiz = st.columns([1, 1.3])
    with col_dl:
        st.download_button(
            "📥 Download Summary (.md)",
            data=f"# HealthBot Summary: {topic}\n\n{summary}\n",
            file_name=f"{re.sub(r'[^a-z0-9]+', '_', topic.lower()).strip('_')}_summary.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col_quiz:
        if st.button("✅ I'm Ready for the Comprehension Check", type="primary", use_container_width=True):
            with header_slot.container():
                render_healthbot_header(
                    status_text="Preparing a comprehension question from your summary...",
                    is_speaking=True,
                )
            with st.spinner("Generating a grounded comprehension question..."):
                st.session_state.hb_state["ready_for_quiz"] = True
                st.session_state.hb_state = dict(quiz_graph.invoke(st.session_state.hb_state))
                st.session_state.stage = "quiz"
            st.rerun()

# ---------------------------------------------------------------------------
# STAGE 3: Comprehension Quiz
# ---------------------------------------------------------------------------
elif st.session_state.stage == "quiz":
    topic = st.session_state.hb_state.get("topic") or ""
    summary = st.session_state.hb_state.get("summary") or ""
    question = st.session_state.hb_state.get("quiz_question") or ""

    with st.expander("📄 Review Patient Summary", expanded=False):
        st.markdown(summary)

    quiz_prompt_speech = (
        f"Great! Let's do a quick comprehension check on {topic}. "
        f"Based strictly on the summary we just went over:\n\n{question}"
    )
    speak_message(
        message_key=f"quiz_{turn}_{topic}",
        text=quiz_prompt_speech,
        header_placeholder=header_slot,
        status_text=stage_status_map["quiz"],
    )

    with st.form("quiz_answer_form"):
        answer = st.text_area(
            "Your answer (relying on the summary above):",
            height=130,
            placeholder="Type your answer here...",
        )
        submit_answer = st.form_submit_button("Submit Answer to HealthBot 📤", type="primary")

    if submit_answer and answer.strip():
        with header_slot.container():
            render_healthbot_header(
                status_text="Evaluating your answer strictly against the summary...",
                is_speaking=True,
            )
        with st.spinner("Grading your response and finding supporting citations..."):
            st.session_state.hb_state["user_answer"] = answer.strip()
            graded = quiz_graph.nodes["grade_answer"].invoke(st.session_state.hb_state)
            st.session_state.hb_state.update(graded)
            st.session_state.stage = "feedback"
        st.rerun()

# ---------------------------------------------------------------------------
# STAGE 4: Grade, Justification, Citations & Loop/Exit
# ---------------------------------------------------------------------------
elif st.session_state.stage == "feedback":
    topic = st.session_state.hb_state.get("topic") or ""
    summary = st.session_state.hb_state.get("summary") or ""
    question = st.session_state.hb_state.get("quiz_question") or ""
    user_answer = st.session_state.hb_state.get("user_answer") or ""
    grade = st.session_state.hb_state.get("grade") or "N/A"
    justification = st.session_state.hb_state.get("justification") or ""
    citations = normalize_citations_for_ui(st.session_state.hb_state.get("citations"))

    st.markdown(
        f'<div class="hb-user-bubble"><strong>🧑 Your Answer:</strong><br>{html.escape(user_answer)}</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="hb-grade-badge">Grade: {html.escape(grade)}</div>',
        unsafe_allow_html=True,
    )

    feedback_speech = (
        f"Here is your evaluation! You earned a grade of {grade}.\n\n"
        f"{justification}\n\n"
        "Would you like to learn about another health topic, or end our session?"
    )
    speak_message(
        message_key=f"feedback_{turn}_{topic}",
        text=feedback_speech,
        header_placeholder=header_slot,
        status_text=stage_status_map["feedback"],
    )

    if citations:
        with st.expander("🔎 Exact Citations from Patient Summary", expanded=True):
            for cite in citations:
                st.markdown(f"> “{cite}”")

    with st.expander("📄 Full Patient Summary"):
        st.markdown(summary)

    report = (
        f"# HealthBot Study Sheet: {topic}\n\n"
        f"## Summary\n{summary}\n\n"
        f"## Comprehension Question\n{question}\n\n"
        f"## Your Answer\n{user_answer}\n\n"
        f"## Evaluation\n- **Grade:** {grade}\n- **Justification:** {justification}\n"
    )
    st.download_button(
        "📥 Download Full Study Sheet (.md)",
        data=report,
        file_name=f"{re.sub(r'[^a-z0-9]+', '_', topic.lower()).strip('_')}_study_sheet.md",
        mime="text/markdown",
    )

    st.divider()
    col_new, col_exit = st.columns(2)
    if col_new.button("🔄 Learn Another Health Topic", type="primary", use_container_width=True):
        trigger_state_reset(loop_graph)
        st.rerun()

    if col_exit.button("👋 Exit Session", use_container_width=True):
        st.session_state.hb_state["continue_session"] = False
        loop_graph.invoke(
            st.session_state.hb_state,
            config={"configurable": {"thread_id": st.session_state.thread_id}},
        )
        st.session_state.stage = "ended"
        st.rerun()

# ---------------------------------------------------------------------------
# STAGE 5: Ended State
# ---------------------------------------------------------------------------
elif st.session_state.stage == "ended":
    goodbye_text = (
        "Thank you for learning with HealthBot today! "
        "Your session data has been closed. Take care, and always consult your healthcare provider for personal medical advice."
    )
    speak_message(
        message_key=f"goodbye_{turn}",
        text=goodbye_text,
        header_placeholder=header_slot,
        status_text=stage_status_map["ended"],
    )
    if st.button("🩺 Start New HealthBot Session", type="primary"):
        st.session_state.clear()
        st.rerun()