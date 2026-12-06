# HealthBot: AI-Powered Patient Education System

Prototype built for **MediTech Solutions** using **LangGraph**, **Google Gemini** (`gemini-2.5-flash`), **Tavily** search, an interactive **Python CLI (`cli.py`)**, and a **Streamlit** web interface (`app.py`).

## Project Structure

```text
healthbot-capstone/
├── .env                         # Local API keys (do not include in shared zip)
├── .env.example                 # Template environment file for sharing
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