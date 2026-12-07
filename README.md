# HealthBot: AI-Powered Patient Education System

Prototype built for **MediTech Solutions** using **LangGraph**, **Google Gemini**, **Tavily** search, an interactive **Python CLI (`cli.py`)**, and a **Streamlit** web interface (`app.py`).

## Overview

HealthBot is an interactive patient education assistant designed to improve patient comprehension of medical conditions. Given a health topic, the system retrieves information exclusively from reputable clinical domains, synthesizes the findings into a plain-language summary, administers a single comprehension check question, and evaluates the patient's response with direct citations from the summary. When a user chooses to explore a new topic, the application resets all prior session state to protect patient privacy and prevent context bleed.

## Project Structure

```text
healthbot-capstone/
├── config.env.example           # Template environment file for sharing
├── .gitignore                   # Ignored files and folders
├── requirements.txt             # Dependencies installed via uv
├── pyproject.toml               # Project metadata and Python version constraint
├── README.md                    # Documentation
├── cli.py                       # Interactive CLI workflow (input() / print())
├── app.py                       # Streamlit UI application
└── src/
    ├── __init__.py              # Package exports
    ├── state.py                 # TypedDict state schema & reset helper
    ├── prompts.py               # Grounded prompts & Pydantic output models
    ├── nodes.py                 # Single-responsibility LangGraph nodes
    └── graph.py                 # StateGraph builders, edges & conditional routing
```

## Setup and Installation

### 1. Prerequisites
* Python 3.14 (or the version specified in `pyproject.toml`)
* `uv` package manager
* Active API keys for **Google Gemini** (`gemini-3.5-flash-lite`) and **Tavily Search**

### 2. Create and Activate Virtual Environment
Run the following commands from the project root directory:

```bash
pip install uv
uv venv --python 3.14
```

Activate the virtual environment:
* **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate
  ```
* **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 3. Install Dependencies
```bash
uv add -r requirements.txt
```

### 4. Configure Environment Variables
Copy `config.env.example` to `config.env` in the root directory and add your API keys:

```bash
# Windows (PowerShell)
Copy-Item config.env.example config.env

# macOS / Linux
cp config.env.example config.env
```

Update `config.env` with your credentials:

```env
GEMINI_API_KEY="your-gemini-api-key"
TAVILY_API_KEY="your-tavily-api-key"
```

## Running the Application

### Streamlit Web Interface
```bash
streamlit run app.py
```
Opens an interactive portal featuring a step-by-step progress tracker, preset and custom topic selection, reading time and Flesch-Kincaid readability metrics, comprehension testing with summary citations, downloadable Markdown study sheets, and a one-click privacy state reset.

### Interactive CLI Workflow
```bash
python cli.py
```
Runs the end-to-end educational loop directly in the terminal using standard `input()` and `print()` prompts.

## Application Workflow

HealthBot executes a human-in-the-loop educational cycle across five stages:

1. **Topic Selection:** The user selects a suggested condition or enters any health topic.
2. **Medical Search and Summarization:** The system queries Tavily across trusted clinical domains (`mayoclinic.org`, `cdc.gov`, `nih.gov`, `medlineplus.gov`, `heart.org`, `diabetes.org`) and generates a 3–4 paragraph patient-friendly summary grounded strictly in the retrieved excerpts.
3. **Readiness Check and Quiz Generation:** Once the patient confirms they have read the summary, the system generates one comprehension question answerable solely from the summary text.
4. **Answer Submission and Grounded Grading:** The patient submits their response, and the model evaluates it strictly against the summary—returning a letter grade (A–F), a plain-language justification, and verbatim citations from the summary.
5. **Continue or Exit (Privacy Reset):** The user chooses either to learn about another topic or end the session. Selecting a new topic triggers a full state reset so previous health data is wiped from memory.

```mermaid
flowchart TD
    S1["1. Ask Topic (User Input)"] --> S2["2. Search Node (Tavily Medical Lookup)"]
    S2 --> S3["3. Summarize Node (3-4 Paragraph Grounded Summary)"]
    S3 --> S4{"4. Ready for Quiz?"}
    S4 -- "Yes" --> S5["5. Generate Quiz Node (Single Grounded Question)"]
    S5 --> S6["6. Collect User Answer"]
    S6 --> S7["7. Grade Answer Node (Grade + Justification + Citations)"]
    S4 -- "No" --> S8
    S7 --> S8{"8. Learn Another Topic or Exit?"}
    S8 -- "New Topic" --> S9A["9a. Reset State Node (Privacy Wipe)"]
    S9A --> S1
    S8 -- "Exit" --> S9B["9b. End Session Node"]
    S9B --> DONE([Session Terminated])
```

## Internal Architecture and Workings

The backend inside `src/` separates state management, prompt grounding, node execution, and graph routing into modular components:

### 1. State Management (`src/state.py`)
* `HealthBotState` is a `TypedDict` shared across all graph nodes, tracking `messages` (via LangGraph's `add_messages` reducer), `topic`, `search_results`, `summary`, `ready_for_quiz`, `quiz_question`, `user_answer`, `grade`, `justification`, `citations`, and `continue_session`.
* `create_initial_state()` acts as a clean factory function that initializes or resets every field to `None`, `False`, or an empty list.

### 2. Grounded Prompts and Structured Schemas (`src/prompts.py`)
* **Strict Grounding Boundaries:** System prompts wrap context in explicit XML tags (`<search_results>` and `<patient_summary>`) and prohibit the model from introducing external medical knowledge or assumptions.
* **Deterministic Structured Outputs:** Pydantic models (`QuizItem` and `QuizGradingResult`) are bound to Gemini via `.with_structured_output(...)` to guarantee structured JSON responses containing a single question, a letter grade, a justification, and exact supporting quotes.

### 3. Single-Responsibility Nodes (`src/nodes.py`)
* `search_medical_topic`: Executes `TavilySearch` restricted to reputable healthcare domains (`include_domains`) and formats source titles, URLs, and excerpts into `search_results`.
* `summarize_results`: Invokes Gemini with `SUMMARY_SYSTEM_PROMPT` to produce a 3–4 paragraph layperson summary stored in `summary`.
* `generate_quiz_question`: Generates one summary-grounded question and updates `quiz_question`.
* `grade_quiz_answer`: Evaluates `user_answer` solely against `summary`, normalizing and storing `grade`, `justification`, and `citations`.
* `reset_session_state`: Calls `create_initial_state(topic=None)` to clear all prior topic, summary, quiz, and grading records.

### 4. Compiled Graphs and Routing (`src/graph.py`)
Three modular `StateGraph` workflows manage execution and human-in-the-loop pauses across both `app.py` and `cli.py`:
* `build_research_to_summary_graph()`: Sequential pipeline (`START -> search -> summarize -> END`).
* `build_quiz_and_grade_graph()`: Sequential pipeline (`START -> generate_quiz -> grade_answer -> END`) that pauses after `generate_quiz` in the UI/CLI to collect the user's answer before invoking `grade_answer`.
* `build_post_grade_loop_graph()`: Compiled with a `MemorySaver()` checkpointer; uses conditional routing (`route_after_evaluation`) from `START` to branch either to `reset_state` (when `continue_session` is `True`) or `end_session` (when `continue_session` is `False`).

## Links and Deployment

* **GitHub Repository:** https://github.com/muhammad17codes/healthbot-capstone
* **Live Streamlit Deployment:** https://healthbott.streamlit.app/