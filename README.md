# SchemaMedic 🩺

A self-healing data pipeline agent built on the **Reflexion (NeurIPS 2023)** architecture. SchemaMedic ingests messy vendor CSVs with unannounced column shifts, dirty currency strings, mixed date formats, and malformed fields, then writes, runs, critiques, and repairs its own Python/Pandas cleaning script until 100% of rows pass strict Pydantic v2 validation.

> **Live Demo:** [https://schema-medic.streamlit.app/](https://schema-medic.streamlit.app/)

---

## v2 Workflow — 3-Page Interactive Wizard

1. **Page 1 — Overview & Messy Data Upload:** Load built-in messy vendor CSVs from `sample_data/` or drag-and-drop your own file, then inspect or deliberately dirty rows inside an interactive data playground.
2. **Page 2 — Target Schema & Pipeline Rules:** Choose the default E-Commerce contract (`OrderRecord`), **upload a previously working CSV** to auto-infer column types and constraints (`infer_schema_from_df`), or add/edit columns (`str`, `int`, `float`, `date`, `email`, `category`), `required`, `positive_only`, `allowed_values`, and plain-English pipeline notes.
3. **Page 3 — Live Healing & Results:** Watch the Actor, Evaluator, and Reflector stream live progress events in real time (`st.status`), inspect telemetry cards, review the Reflexion timeline and Before vs. After tables, and download the cleaned CSV and reusable `clean_data.py`.

---

## How It Works (Reflexion Loop)

```text
Messy CSV + Dynamic Target Pydantic Schema (+ Pipeline Notes)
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
- **Deterministic Validation:** `pydantic` v2 (`OrderRecord` + dynamic `create_model` contracts in `schema.py`)
- **LLM (Actor & Reflector):** `google-genai` (`gemini-3.8-flash` → `gemini-3.6-flash` → `gemini-3.5-flash`) with automatic cross-provider failover to **Groq** (`llama-3.3-70b-versatile` / `llama-3.1-8b-instant` via stdlib `urllib.request`) and transparent live failover telemetry
- **UI & Hosting:** `streamlit` (3-page wizard + pure-CSS drifting starfield) + `python-dotenv`

## Project Structure

```text
schema-medic/
├── app.py              # 3-page Streamlit wizard, pure-CSS starfield, live feed & downloads
├── schema.py           # OrderRecord + dynamic schema inference & Pydantic v2 model builder
├── evaluator.py        # Restricted sandbox runner & row-by-row Pydantic validator
├── agent.py            # Reflexion loop with custom schema support & on_event live streaming
├── sample_data/        # 3 messy demo CSVs for 1-click testing
├── requirements.txt    # Runtime dependencies
├── .env.example        # Template for GEMINI_API_KEY
├── BLUEPRINT.md        # Architecture & v2 build specification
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
3. **Configure your API keys:**
   ```bash
   cp .env.example .env
   # Edit .env and set GEMINI_API_KEY="your_actual_key"
   # Optionally set GROQ_API_KEY="your_groq_key" for automatic Gemini -> Groq failover
   ```
4. **Run the Streamlit app:**
   ```bash
   streamlit run app.py
   ```

## Free Deployment (Streamlit Community Cloud)
1. Push this repository to GitHub (`.env` is git-ignored).
2. On [share.streamlit.io](https://share.streamlit.io), select the repository, `main` branch, and `app.py`.
3. Under **Advanced settings → Secrets**, add `GEMINI_API_KEY = "your_actual_key"` (and optionally `GROQ_API_KEY = "your_groq_key"`) and click **Deploy**.
