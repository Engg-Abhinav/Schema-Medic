# SchemaMedic — Self-Healing Data Pipeline Agent

## 1. Problem Statement
Every organization ingests data files (CSVs or JSONs) from external vendors, clients, or partners. Automated ETL pipelines frequently break because upstream providers introduce small, unannounced formatting changes:
* **Column Name Shifts:** A column named `order_date` changes to `Date_of_Order` or `OrderDt`.
* **Inconsistent Date Formats:** Dates switch unpredictably between `2026-11-26`, `26/11/2026`, and `Nov 26, 2026`.
* **Dirty Numeric Values:** Monetary fields arrive with currency symbols or commas (e.g., `$1,200.50`, `INR 500`) instead of clean floats.
* **Missing or Messy Fields:** Required fields contain leading/trailing whitespace, inconsistent casing, or null values.

**The Manual Bottleneck:** When these shifts occur, standard pipelines crash and a data engineer must manually inspect the file, diagnose the failure, patch the cleaning script, and rerun the job.

---

## 2. Solution Overview
**SchemaMedic** is an automated data-cleaning agent built on the **Reflexion (NeurIPS 2023)** framework. Rather than crashing on malformed inputs, it writes, tests, critiques, and repairs its own transformation code in a closed loop:

1. **Actor (LLM Coder):** Inspects the first 5 rows of the messy file alongside the strict **Target Pydantic Schema** and generates a Python/Pandas cleaning function (`def clean_data(df)`).
2. **Sandbox & Evaluator (Deterministic Tester):** Executes the generated function on the *entire* dataset inside a controlled execution scope and validates every single row against the Pydantic schema.
3. **Reflector (LLM Critic):** If the script crashes or any rows fail validation, the Reflector analyzes the exact traceback or row-level validation errors and writes a concise, plain-English rule into **Short-Term Memory** (e.g., *"Strip '$' and commas before casting `amount_usd` to float"*).
4. **Iterative Repair:** The Actor retries with the updated memory log injected into its prompt. The loop repeats (capped at **3–5 attempts**) until **100% of rows pass validation**, outputting the cleaned CSV, the reusable Python script, and full attempt/accuracy metrics.

---

## 3. Why SchemaMedic Is an AI Agent
SchemaMedic is a **bounded, self-reflective coding agent** (specifically, a bounded agentic workflow). Unlike a standard one-way LLM app (`prompt → code → human debugs`), it exhibits three core agentic properties:

* **Acts on an Environment:** Executes its own generated Python code against real data in a sandbox and observes actual runtime results.
* **Deterministic Feedback Loop:** Uses a strict external validator (`pydantic`) to score its own output row-by-row without relying on LLM guesswork.
* **Memory & Adaptation:** Critiques its own failure logs, persists lessons in short-term memory, and alters its transformation strategy autonomously across retries.

> **Production Design Choice (Bounded vs. Open-Ended):** Production engineering teams prefer *bounded* agents like SchemaMedic—featuring a deterministic validator, a fixed feedback loop, and a hard retry cap (3–5 attempts)—over open-ended autonomous agents that can drift off-task, waste API tokens, or run unpredictable actions.

---

## 4. High-Level Architecture

```text
                [ Messy CSV / JSON File ] + [ Target Pydantic Schema ]
                                          │
                                          ▼
                             ┌─────────────────────────┐
                             │   1. ACTOR (LLM Coder)  │◄───────────────────────────┐
                             │ Writes Python / Pandas  │                            │
                             │ cleaning & mapping code │                            │
                             └────────────┬────────────┘                            │
                                          │                                         │
                                          ▼                                         │
                             ┌─────────────────────────┐                            │
                             │ 2. SANDBOX & EVALUATOR  │                            │
                             │ Executes code on full   │                            │
                             │ data & validates every  │                            │
                             │    row via Pydantic     │                            │
                             └────────────┬────────────┘                            │
                                          │                                         │
                                 ┌────────┴────────┐                                │
                                 ▼                 ▼                                │
                          [ 100% Valid ]    [ Errors / Crash ]                      │
                                 │                 │                                │
                                 ▼                 ▼                                │
                       ┌──────────────────┐  ┌─────────────────────────┐            │
                       │ 100% PASS OUTPUT │  │ 3. REFLECTOR (Critic)   │            │
                       │ • Clean CSV      │  │ Reads exact traceback / │            │
                       │ • Python Script  │  │ row errors, writes rule │            │
                       │ • Metrics Log    │  └────────────┬────────────┘            │
                       └──────────────────┘               │                         │
                                                          ▼                         │
                                             ┌─────────────────────────┐            │
                                             │  Short-Term Memory Log  │────────────┘
                                             │  Stores failure lessons │  Inject Lessons
                                             │    (Max 3–5 retries)    │     & Retry
                                             └─────────────────────────┘
```

---

## 5. Tech Stack & Engineering Constraints

| Component | Technology | Role in SchemaMedic |
| :--- | :--- | :--- |
| **Language** | Python 3.10+ | Core language for the agent, sandbox, and UI |
| **Data Processing** | `pandas` | DataFrame ingestion, transformation, and CSV export |
| **Deterministic Validator** | `pydantic` | Strict row-by-row schema, type, and constraint validation |
| **LLM (Actor & Reflector)** | `google-genai` (`gemini-3.8-flash`) + Groq backup (`llama-3.3-70b-versatile`) | Gemini-first code/reflection generation with automatic Groq cross-provider failover via stdlib `urllib` |
| **UI & Cloud Hosting** | `streamlit` + Streamlit Community Cloud | Interactive web dashboard and 100% free public hosting |

**Core Constraints:**
* **Lean Backend:** Keep core backend modules (`schema.py`, `evaluator.py`, `agent.py`) clean, modular, and readable. The ~350-line budget no longer restricts the v2 multi-page `app.py` UI/CSS.
* **Zero Over-Engineering:** No external databases, message queues, or heavy agent frameworks.
* **Pure-CSS Visuals (No JS/Iframe Overlays):** In `app.py`, implement the space/starfield aesthetic using a pure-CSS drifting starfield background. JS `<canvas>` overlays, `st.components.v1.html`, and `st.iframe` are explicitly banned.
* **Secrets Hygiene:** Never hardcode API keys. Read `GEMINI_API_KEY` (required primary) and optional `GROQ_API_KEY` (cross-provider failover) from `st.secrets` with a fallback to `os.getenv(...)` via `python-dotenv` for local runs.

---

## 6. Repository Structure

```text
schema-medic/
├── AI_LOG.md           # Persistent log of finalized build steps for agent continuity
├── blueprint.md        # Single source of truth for architecture and build specs
├── app.py              # Streamlit UI (upload, attempt timeline, metrics, downloads)
├── schema.py           # Strict Target Pydantic schema (E-Commerce Orders)
├── evaluator.py        # Safe script runner + row-by-row Pydantic validator
├── agent.py            # Reflexion loop: Actor, Reflector, Short-Term Memory
├── sample_data/        # 3–5 deliberately messy CSV files for one-click testing
├── requirements.txt    # Dependencies: streamlit, pandas, pydantic, google-genai
├── .env.example        # Template: GEMINI_API_KEY="your_api_key_here"
├── .gitignore          # Ignores .env, .venv/, __pycache__/, *.pyc, .streamlit/secrets.toml
├── LICENSE             # Project license
└── README.md           # Project overview, live demo link, and usage instructions
```

---

## 7. Detailed Module Specifications

### 7.1 `schema.py` — Target Schema (Static Default + Dynamic Contracts)
Defines strict output contracts using Pydantic v2 (`BaseModel` and `create_model`).
* **Default Domain (`OrderRecord`, backward-compatible):**
  * `order_id: str` — Non-empty, trimmed string identifier.
  * `customer_email: str` — Valid, lowercase email format (trimmed).
  * `order_date: datetime.date` — Standardized ISO date (`YYYY-MM-DD`).
  * `amount_usd: float` — Positive numeric value (`> 0`).
  * `status: Literal["pending", "completed", "cancelled", "refunded"]` — Strictly normalized lowercase status.
  * `get_schema_description()` returns the `OrderRecord` rules and JSON schema for Actor prompts.
* **Dynamic Schema Engine (v2):**
  * `get_default_schema_rows() -> list[dict]` — Returns `OrderRecord` fields as editable schema row dicts (`column`, `type`, `required`, `positive_only`, `allowed_values`).
  * `infer_schema_from_df(df: pd.DataFrame) -> list[dict]` — Inspects a previously working CSV and infers each column's `type` (`str`, `int`, `float`, `date`, `email`, `category`), `required`, `positive_only` (numeric columns with all values `> 0`), and `allowed_values` (comma-separated values for low-cardinality category columns).
  * `build_dynamic_model(schema_rows: list[dict]) -> type[BaseModel]` — Builds a strict Pydantic v2 model via `create_model` with `ConfigDict(extra="forbid", allow_inf_nan=False)` and strict validators for email, ISO date, `positive_only`, and `allowed_values`.
  * `build_schema_description(schema_rows: list[dict], pipeline_notes: str = "") -> str` — Generates a clear Target Schema contract string (plus optional pipeline notes) for the LLM Actor.

### 7.2 `sample_data/` — Messy Test Suite
Provide 3–5 small, realistic messy CSV files (10–25 rows each) so visitors can test the live app in one click:
1. `vendor_a_dates_currency.csv` — Shifted headers (`Order_ID`, `Price ($)`, `Date`), currency symbols (`$1,250.50`, `USD 99.00`), mixed date formats (`26/11/2026`, `Nov 26, 2026`).
2. `vendor_b_whitespace_status.csv` — Extra spaces around emails, inconsistent status casing (`COMPLETED`, `Cancelled `, `refund`), missing/malformed rows.
3. `vendor_c_combined_chaos.csv` — Combines renamed columns, mixed date formats, stringified numbers with commas, and dirty text fields to reliably trigger 1–2 self-reflection cycles.

### 7.3 `evaluator.py` — Deterministic Sandbox & Validator
* **Input:** Raw `pd.DataFrame` (passed as a `.copy()` so the original stays untouched), generated Python code string defining `clean_data(df)`, and `model_cls: type[BaseModel] = OrderRecord`.
* **Safe Execution:**
  * Strip markdown code fences if present.
  * Execute the code in a restricted namespace containing only safe standard modules (`pd`, `re`, `datetime`, `math`, safe built-ins) and invoke `clean_data(df_copy)`.
  * Catch any syntax or runtime exceptions and return the exact traceback.
* **Row-by-Row Validation:**
  * Verify the returned object is a non-empty `pd.DataFrame` with expected columns matching `model_cls.model_fields`.
  * Validate every row against `model_cls` (`OrderRecord` by default, or any dynamic model from `build_dynamic_model`).
* **Structured Output (`EvaluationResult`):**
  * `passed: bool` (`True` only if runtime succeeded AND `pass_rate == 100.0`)
  * `pass_rate: float` (`valid_rows / total_rows * 100`)
  * `total_rows: int` & `valid_rows: int`
  * `errors: list[str]` (exact runtime exception or top 3–5 formatted row validation errors, e.g., `Row 4: amount_usd='$1,200' is not a valid float`)
  * `cleaned_df: pd.DataFrame | None`

### 7.4 `agent.py` — Reflexion Loop (Actor + Reflector + Cross-Provider Failover)
* **Primary + Failover Providers:**
  * Primary: `gemini-3.8-flash` via `google-genai` (`FALLBACK_MODELS`: `gemini-3.8-flash` → `gemini-3.6-flash` → `gemini-3.5-flash`) with a snappy 25s HTTP timeout (`attempts=1`) so stalled endpoints never freeze the UI.
  * Cross-Provider Backup: Automatic failover to Groq (`llama-3.3-70b-versatile`, secondary `llama-3.1-8b-instant`) using stdlib `urllib.request` (zero new dependencies) when all Gemini models fail or `GEMINI_API_KEY` is missing.
  * Transparent `failover` live events via `_emit(on_event, "failover", ...)` reporting exact short failure reasons.
* **Actor (`generate_cleaning_code`):**
  * Inputs: Target schema description (default or dynamic `build_schema_description`), column list + first 5 rows of messy CSV, and accumulated `memory` lessons.
  * Output constraint: Return *only* valid Python code defining `def clean_data(df: pd.DataFrame) -> pd.DataFrame:`.
* **Reflector (`generate_reflection`):**
  * Triggered only when `evaluator.py` reports `passed == False`.
  * Inputs: The failed `clean_data(df)` code + exact `errors` from the Evaluator.
  * Output constraint: Return a concise **1–2 sentence actionable rule** describing the root cause and how to fix it on the next attempt.
* **Loop Controller (`run_reflexion_pipeline`):**
  * Maintains `memory: list[str]` and `history: list[dict]` (storing attempt number, code, pass rate, errors, and reflection lesson).
  * Runs up to `max_retries` (default `5`, configurable `3–5`), stopping immediately once `pass_rate == 100.0`.
  * Supports streaming/callback updates (`actor`, `evaluator`, `reflector`, `failover`, `done`) and custom `model_cls` / `schema_desc`.
  * Returns the full run trace, final cleaned DataFrame, final script, summary metrics, `model_used`, and `failover_events`.

### 7.5 `app.py` — v2 3-Page Streamlit Wizard & Pure-CSS Starfield UI
* **Visual Layer:** Pure-CSS drifting starfield background and frosted glass cards. JS `<canvas>` overlays, `st.components.v1.html`, and `st.iframe` are explicitly banned.
* **Page 1 — Overview & Messy CSV Upload:**
  * Project overview, Reflexion loop explanation, sample dataset selector (`sample_data/`), messy CSV uploader, and interactive raw data preview/editor.
* **Page 2 — Target Schema & Pipeline Notes:**
  * Choose target schema via:
    1. Default `OrderRecord` preset,
    2. Uploading a previously working CSV (`infer_schema_from_df`), or
    3. Interactive schema editor (`column`, `type`, `required`, `positive_only`, `allowed_values`) + custom `pipeline_notes` text area.
* **Page 3 — Live Streaming Progress & Results:**
  * Execution controls (run button, max retries `3–5`) and live streaming attempt timeline (`Attempt N` → Pass Rate badge → Generated Code → Exact Errors → **Memory Lesson**).
  * Telemetry cards (`First-Attempt Pass Rate`, `Final Pass Rate`, `Retries Used`, `Rows Cleaned`), Before vs. After DataFrames, and download buttons for Clean CSV + `clean_data.py`.

---

## 8. Sequential Build Plan & `AI_LOG.md` Protocol

Development follows 5 strict sequential milestones. After each milestone is completed and verified (zero syntax/import errors), record it in `AI_LOG.md` as `FINALIZED` before starting the next step:

1. **Step 1 — Project Scaffolding & AI Log Setup:** Create directory layout, `requirements.txt`, `.env.example`, `.gitignore`, module docstrings, and `AI_LOG.md`.
2. **Step 2 — Target Schema & Sample Test Suite:** Implement `schema.py` and create 3–4 messy CSVs in `sample_data/`. Verify all CSVs load cleanly via Pandas and fail raw Pydantic validation as expected.
3. **Step 3 — Deterministic Evaluator:** Implement `evaluator.py` with sandboxed execution, row-by-row Pydantic validation, and structured error reporting. Verify with both a broken script and a working script.
4. **Step 4 — Reflexion Agent Loop:** Implement `agent.py` (Actor, Reflector, Memory, and retry loop using `google-genai`). Test end-to-end against `sample_data/` via CLI to confirm self-healing convergence.
5. **Step 5 — Streamlit UI, Metrics & Polish:** Implement `app.py` with the live attempt timeline, metrics cards, and download buttons. Update `README.md` with setup instructions and live demo link.

---

## 9. Free Cloud Deployment (Streamlit Community Cloud)

Deploying to a permanent public URL costs **$0** and takes ~5 minutes:

1. **Verify `requirements.txt`:** Ensure it contains only `streamlit`, `pandas`, `pydantic`, and `google-genai`.
2. **Verify API Key Handling:** Confirm `GEMINI_API_KEY` is read via `st.secrets["GEMINI_API_KEY"]` with `os.getenv("GEMINI_API_KEY")` fallback, and that `.env` is listed in `.gitignore`.
3. **Push to GitHub:** Commit and push all finalized files to your public GitHub repository (`main` branch).
4. **Deploy on Streamlit Cloud:**
   * Sign in to [share.streamlit.io](https://share.streamlit.io) with GitHub.
   * Click **Create app** → select your repository, branch (`main`), and main file path (`app.py`).
   * Open **Advanced settings** → under **Secrets**, add:
     ```toml
     GEMINI_API_KEY = "your_actual_gemini_api_key"
     ```
   * Click **Deploy**.
5. **Live URL & Sleep Behavior:** Within ~2 minutes, your app goes live at `https://<app-name>.streamlit.app`. Note that free-tier apps sleep after 12 hours of inactivity; any visitor can wake the app in 30–60 seconds by clicking the **"Yes, get this app back up!"** prompt without needing an account.

---

## 10. v2 Upgrade Plan (3 Strict Phases)

After completing Steps 1–5 (v1 baseline), SchemaMedic is upgraded to v2 across 3 strict, sequentially verified phases logged in `AI_LOG.md`:

1. **Phase 1 — Blueprint + Dynamic Schema & Evaluator:** Update `BLUEPRINT.md` and `AGENTS.md` for v2; add `get_default_schema_rows`, `infer_schema_from_df`, `build_dynamic_model`, and `build_schema_description` in `schema.py` (preserving `OrderRecord` and `get_schema_description()`); update `evaluate_script(..., model_cls=OrderRecord)` in `evaluator.py`.
2. **Phase 2 — Streaming Agent & Dynamic Schema Support:** Update `agent.py` to accept dynamic schema contracts (`schema_rows`, `pipeline_notes`) and emit live streaming progress updates to the UI.
3. **Phase 3 — 3-Page Streamlit Wizard & Pure-CSS Starfield:** Upgrade `app.py` to the 3-page wizard (Page 1: Overview & Messy CSV Upload → Page 2: Target Schema via default `OrderRecord`, working CSV upload, or interactive schema editor + pipeline notes → Page 3: Live streaming progress & results) with a pure-CSS drifting starfield background (no JS `<canvas>`, `st.components.v1.html`, or `st.iframe`).