# SchemaMedic — AI Development Log

> **Mandatory State-Tracking Rules**
> 1. **Read First:** At the start of every new task or session, read `AI_LOG.md` first to know exactly what is completed and what comes next.
> 2. **Finalized Only:** Log an entry here ONLY after a step is completely finished and verified (no syntax/import errors). Never log half-finished or untested work.

---

## Step 1: Project Scaffolding & AI Log Setup — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Created the target repository folder structure, dependency manifest (`requirements.txt` with `streamlit`, `pandas`, `pydantic`, `google-genai`, and `python-dotenv`), environment template (`.env.example`), module stubs with docstrings, and verified `.gitignore` coverage.
- **Files Created/Updated:**
  - `AI_LOG.md`
  - `app.py`
  - `schema.py`
  - `evaluator.py`
  - `agent.py`
  - `requirements.txt`
  - `.env.example`
  - `sample_data/` (directory)
- **Verification:** Ran `python -m py_compile schema.py evaluator.py agent.py app.py` and verified directory listing — all files present, syntax compilation exited with code 0, and `.gitignore` verified to ignore `.env`, `.venv`, `__pycache__/`, `*.py[codz]`, and `.streamlit/secrets.toml`.
- **Next Step:** Step 2 — Target Schema & Sample Test Suite (`schema.py` and `sample_data/`).

---

## Step 2: Target Schema & Sample Test Suite — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Created the Python 3.11 `.venv` virtual environment and installed all `requirements.txt` packages, implemented `OrderRecord` and `get_schema_description()` in `schema.py` (49 lines) using Pydantic v2 with `@field_validator` regex email validation, and added three 12-row messy vendor CSVs in `sample_data/`.
- **Files Created/Updated:**
  - `schema.py`
  - `sample_data/vendor_a_dates_currency.csv`
  - `sample_data/vendor_b_whitespace_status.csv`
  - `sample_data/vendor_c_combined_chaos.csv`
  - `AI_LOG.md`
- **Verification:** Ran `.venv\Scripts\python.exe` verification script — `OrderRecord` positive/negative unit checks passed and all 3 CSVs loaded cleanly in Pandas with `0/12` raw rows passing `OrderRecord` validation (`ALL_STEP2_CHECKS_PASSED`).
- **Next Step:** Step 3 — Deterministic Evaluator (`evaluator.py`).

---

## Step 3: Deterministic Evaluator — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Implemented `evaluator.py` (79 lines) with markdown code-fence stripping, a restricted execution sandbox (`pd`, `re`, `datetime`, `math`, safe built-ins, and import allowlisting), row-by-row `OrderRecord` validation, pass-rate calculation, and top-5 error formatting.
- **Files Created/Updated:**
  - `evaluator.py`
  - `AI_LOG.md`
- **Verification:** Ran `.venv\Scripts\python.exe` against `sample_data/vendor_a_dates_currency.csv` across 3 cases — (a) crash (`KeyError`) and blocked `os` import (`ImportError`) both failed safely at `0.0%`, (b) dirty uncleaned values failed at `0/12` with row-level errors, and (c) fenced working `clean_data(df)` achieved `100.0%` (`12/12`) without mutating `raw_df` (`ALL_STEP3_CHECKS_PASSED`).
- **Next Step:** Step 4 — Reflexion Agent Loop (`agent.py`).

---

## Step 4: Reflexion Agent Loop — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Moved the real `GEMINI_API_KEY` from `.env.example` into `.env`, reset `.env.example` to `GEMINI_API_KEY="your_api_key_here"`, confirmed `.env` is ignored by `.gitignore`, and implemented `agent.py` (121 lines) using `google-genai` (`gemini-3.8-flash` primary with `503`/`429` transient fallback) for Actor, Reflector, short-term memory, and `run_reflexion_pipeline`. Updated `AGENTS.md` and `BLUEPRINT.md` to `gemini-3.8-flash` after Google AI Studio retired `gemini-2.5-flash` for new users.
- **Files Created/Updated:**
  - `.env` (git-ignored)
  - `.env.example`
  - `agent.py`
  - `AGENTS.md`
  - `BLUEPRINT.md`
  - `AI_LOG.md`
- **Verification:** Ran `git check-ignore -v .env` (`.gitignore:153:.env`) and `.venv\Scripts\python.exe` end-to-end CLI tests — `vendor_a_dates_currency.csv` converged to `100.0%` (`12/12`, 1 attempt), `vendor_c_combined_chaos.csv` converged to `100.0%` (`10/10`, 1 attempt, dropping 2 unrecoverable invalid/missing-email rows), and `generate_reflection` returned a concise actionable rule (`ALL_STEP4_CHECKS_PASSED`).
- **Next Step:** Step 5 — Streamlit UI, Metrics & Polish (`app.py` and `README.md`).

---

## Step 5: Streamlit UI, Metrics & Polish — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Implemented `app.py` (77 lines) with sample CSV selector, file uploader, raw 5-row preview, expandable `OrderRecord` schema viewer, max-retries slider (3–5), live Reflexion attempt timeline, 4 `st.metric` cards, cleaned DataFrame preview, and CSV/Python script download buttons. Updated `README.md` with architecture, setup, and Streamlit Community Cloud deployment instructions.
- **Files Created/Updated:**
  - `app.py`
  - `README.md`
  - `AI_LOG.md`
- **Verification:** Ran `.venv\Scripts\python.exe -m py_compile schema.py evaluator.py agent.py app.py` (exit 0), verified total codebase size (`schema.py`: 49, `evaluator.py`: 79, `agent.py`: 121, `app.py`: 77; **Total: 326 lines** <= 350), and ran `streamlit.testing.v1.AppTest` verifying UI load and full results/metrics/timeline rendering (`PASS | metrics: 4 | dataframes: 2`, zero exceptions or deprecation warnings).
- **Next Step:** None — all 5 milestones finalized. Ready for `streamlit run app.py` and Streamlit Community Cloud deployment.
