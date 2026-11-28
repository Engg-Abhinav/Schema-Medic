# SchemaMedic 🩺

A lightweight, self-healing data pipeline agent built on the **Reflexion (NeurIPS 2023)** architecture. SchemaMedic ingests messy vendor CSVs with unannounced column shifts, dirty currency strings, mixed date formats, and malformed fields, then writes, runs, critiques, and repairs its own Python/Pandas cleaning script until 100% of rows pass strict Pydantic v2 validation.

> **Live Demo:** `[Streamlit Community Cloud URL — Deploy at https://share.streamlit.io]`

---

## How It Works (Reflexion Loop)

```text
Messy CSV + Target Pydantic Schema
        │
        ▼
1. Actor (Gemini 3.8 Flash) ──► Generates `def clean_data(df)`
        │
        ▼
2. Sandbox & Evaluator      ──► Runs code in restricted scope + validates every row
        │
   [100% Pass?] ──Yes──► Output Clean CSV, Reusable Python Script & Metrics
        │
        No (Max 3–5 attempts)
        ▼
3. Reflector (Gemini)       ──► Reads exact traceback/row errors ──► Short-Term Memory
```

## Tech Stack
- **Language:** Python 3.10+
- **Data Processing:** `pandas`
- **Deterministic Validation:** `pydantic` v2 (`OrderRecord` in `schema.py`)
- **LLM (Actor & Reflector):** `google-genai` (`gemini-3.8-flash`)
- **UI & Hosting:** `streamlit` + `python-dotenv`

## Project Structure

```text
schema-medic/
├── app.py              # Streamlit UI (upload, live timeline, metrics, downloads)
├── schema.py           # Strict Target Pydantic v2 schema (OrderRecord)
├── evaluator.py        # Restricted sandbox runner & row-by-row validator
├── agent.py            # Reflexion loop: Actor, Reflector & Short-Term Memory
├── sample_data/        # 3 messy demo CSVs for 1-click testing
├── requirements.txt    # Runtime dependencies
├── .env.example        # Template for GEMINI_API_KEY
├── BLUEPRINT.md        # Architecture & build specification
└── AI_LOG.md           # Milestone verification log
```

## Local Setup

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure your Gemini API key:**
   ```bash
   cp .env.example .env
   # Edit .env and set GEMINI_API_KEY="your_actual_key"
   ```
4. **Run the Streamlit app:**
   ```bash
   streamlit run app.py
   ```

## Free Deployment (Streamlit Community Cloud)
1. Push this repository to GitHub (`.env` is git-ignored).
2. On [share.streamlit.io](https://share.streamlit.io), select the repository, `main` branch, and `app.py`.
3. Under **Advanced settings → Secrets**, add `GEMINI_API_KEY = "your_actual_key"` and click **Deploy**.
