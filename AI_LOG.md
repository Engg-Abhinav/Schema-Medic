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

---

## v2 Phase 1: Blueprint + Dynamic Schema & Evaluator — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Updated `BLUEPRINT.md` and `AGENTS.md` to document the v2 3-page Streamlit wizard architecture, pure-CSS drifting starfield constraint (banning JS `<canvas>`, `st.components.v1.html`, and `st.iframe`), and relaxed UI line budget for `app.py` while keeping backend modules lean. Upgraded `schema.py` with `get_default_schema_rows`, `infer_schema_from_df`, `build_dynamic_model` (`create_model` with `ConfigDict(extra="forbid", allow_inf_nan=False)` and strict email/ISO date/`positive_only`/`allowed_values` validators), and `build_schema_description`, preserving `OrderRecord` and `get_schema_description()` 100% backward-compatibly. Updated `evaluator.py` `evaluate_script(..., model_cls=OrderRecord)` to validate against any dynamic Pydantic model. Did not touch `agent.py` or `app.py`.
- **Files Created/Updated:**
  - `BLUEPRINT.md`
  - `AGENTS.md`
  - `schema.py`
  - `evaluator.py`
  - `AI_LOG.md`
- **Verification:**
  - Ran `.venv\Scripts\python.exe -m py_compile schema.py evaluator.py agent.py app.py` (exit 0).
  - Ran automated verification script: `CHECK A (Backward Compat): PASS -> 12 / 12`, `CHECK B (Dynamic Inference): PASS`, `CHECK C1 (Dynamic Bad Rows Caught): PASS`, `CHECK C2 (Unexpected Column Caught): PASS`, `CHECK C3 (Valid Dynamic Cleaning 100%): PASS` (`ALL_PHASE1_CHECKS_PASSED`).
  - Ran `streamlit.testing.v1.AppTest` on `app.py` (`APPTEST_PASS`, zero exceptions).
- **Next Step:** v2 Phase 2 — Streaming Agent & Dynamic Schema Support (`agent.py`) after user review.

---

## v2 Phase 2: Streaming Agent & Dynamic Schema Support — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Updated `agent.py` to support dynamic Target Schemas and live step-by-step progress callbacks (`on_event`) while keeping `OrderRecord` and `get_schema_description()` 100% backward-compatible. Added `_emit(on_event, stage, message)` emitting `actor`, `evaluator`, `reflector`, and `done` events in real time; updated `generate_cleaning_code(client, raw_df, memory, schema_desc=None)` and `run_reflexion_pipeline(raw_df, max_retries=5, model_cls=OrderRecord, schema_desc=None, on_event=None)` preserving returned keys, `_get_api_key()`, and transient fallback handling (extended to `503`/`504`/`429`/timeout with `HttpOptions(timeout=90000, retry_options=HttpRetryOptions(attempts=1))` so transient 503s fail over cleanly). Did not touch `schema.py`, `evaluator.py`, or `app.py`.
- **Files Created/Updated:**
  - `agent.py`
  - `AI_LOG.md`
- **Verification:**
  - Ran `.venv\Scripts\python.exe -m py_compile schema.py evaluator.py agent.py app.py` (exit 0).
  - Ran unbuffered live CLI verification (`task-110`):
    - **Case A (Default `OrderRecord` + Live Events on `sample_data/vendor_a_dates_currency.csv`):** `success=True`, `final_pass_rate=100.0`, `attempts=1`, `rows=5`, `stages=['actor', 'evaluator', 'done']`.
    - **Case B (Custom Inferred 4-Column Schema + Pipeline Notes):** `success=True`, `final_pass_rate=100.0`, `attempts=1`, `rows=4/4`, `stages=['actor', 'evaluator', 'done']`, `ALL_PHASE2_CHECKS_PASSED`.
  - Ran `streamlit.testing.v1.AppTest` on `app.py` (`APPTEST_PASS`, zero exceptions).
- **Next Step:** v2 Phase 3 — 3-Page Streamlit Wizard & Pure-CSS Starfield (`app.py`) after user review.

---

## v2 Phase 3: 3-Page Interactive Wizard, Pure-CSS Starfield & Live Streaming — [STATUS: FINALIZED]
- **Date:** 2026-11-29
- **Summary:** Upgraded `app.py` to the SchemaMedic v2 3-page interactive wizard (`st.session_state["step"] = 1, 2, 3`) with a glassmorphic 3-step progress bar and a pure-CSS drifting starfield background inside `[data-testid="stAppViewContainer"]` (no JS `<canvas>`, `st.components.v1.html`, `st.iframe`, or `#root` overlays). Page 1 provides overview cards, sample selector, messy CSV uploader, and editable raw data playground; Page 2 provides Default `OrderRecord` preset, Upload Previously Working CSV auto-inference (`infer_schema_from_df`), interactive schema `st.data_editor`, pipeline notes, and retries slider; Page 3 streams live `on_event` Actor/Evaluator/Reflector/Done progress into `st.status`, renders 4 telemetry metric cards, 3 result tabs (`Reflexion Timeline`, `Before vs. After`, `Reusable Script`), and CSV/Python downloads. Updated `README.md` for v2 and live demo URL (`https://schema-medic.streamlit.app/`). Did not modify `schema.py`, `evaluator.py`, or `agent.py`.
- **Files Created/Updated:**
  - `app.py`
  - `README.md`
  - `AI_LOG.md`
- **Verification:**
  - Ran `.venv\Scripts\python.exe -m py_compile schema.py evaluator.py agent.py app.py` (exit 0).
  - Ran `streamlit.testing.v1.AppTest` across Page 1 → Page 2 → schema/notes editing → Page 3 results → Page 2 navigation (`APPTEST_V2_3PAGE_PASS`, zero exceptions, zero deprecation warnings in `app.py`).
  - Ran local Streamlit server (`http://localhost:8501`) and verified all 3 pages and live Gemini healing run visually in browser (`Page 1 → Page 2 → Page 3` converged `100.0%` in 1 attempt, starfield clearly visible behind glass cards, zero overlapping or hidden elements).
- **Next Step:** None — SchemaMedic v2 Phases 1–3 finalized, committed, and pushed to `main`.

---

## v2.1: Gemini → Groq Cross-Provider Failover & Live Failover UX — [STATUS: FINALIZED]
- **Date:** 2026-11-30
- **Summary:** Added automatic Gemini-first (`gemini-3.8-flash` → `gemini-3.6-flash` → `gemini-3.5-flash`, 25s timeout, 1 attempt) → Groq cross-provider failover (`llama-3.3-70b-versatile` primary with `llama-3.1-8b-instant` / `openai/gpt-oss-120b` / `qwen/qwen3.8-27b` / `openai/gpt-oss-20b` fallback via stdlib `urllib.request`, zero new dependencies) in `agent.py`. Added `_get_groq_api_key()`, `_format_short_error()`, `_call_groq()`, per-run sticky Groq selection in `meta`, and `model_used` / `failover_events` telemetry. Upgraded `app.py` Page 3 to stream live `🔄 FAILOVER` events into `st.status`, show the `Model:` badge and amber cross-provider failover callout, persist fatal errors in `st.session_state["run_error"]` (suppressing the misleading `"No healing run has been executed yet"` message), and surface a `"🔄 Retry Healing Run"` button. Updated `.env.example`, `BLUEPRINT.md`, and `README.md`. Did not modify `schema.py` or `evaluator.py`.
- **Files Created/Updated:**
  - `agent.py`
  - `app.py`
  - `.env.example`
  - `BLUEPRINT.md`
  - `README.md`
  - `AI_LOG.md`
- **Verification:**
  - Ran `.venv\Scripts\python.exe -m py_compile schema.py evaluator.py agent.py app.py` (exit 0).
  - Ran simulated failover unit tests: `TEST A` (simulated Gemini 503 → Groq failover emitting exact 503 reason + `"switching to Groq backup"`, hitting 100.0% pass, `model_used` starting with `"Groq"`, `failover_events` populated) and `TEST B` (both providers fail when `GROQ_API_KEY` missing -> clean `RuntimeError`).
  - Ran live unbuffered CLI test (`task-224`) on `sample_data/vendor_a_dates_currency.csv`: live Gemini models hit `503`/`429`, automatically failed over to `Groq Failover (openai/gpt-oss-120b)`, and healed `12/12` rows (`100.0%` pass, 1 attempt).
  - Ran Streamlit `AppTest` verifying failover badge + amber callout (`APPTEST A`) and error recovery + `"🔄 Retry Healing Run"` button (`APPTEST B`).
  - Visually verified Page 3 live failover (`🔄 FAILOVER` events inside `st.status`), `Model: Groq Failover (openai/gpt-oss-120b)` badge, amber failover callout, `12/12` rows cleaned, and all 3 tabs at `http://localhost:8501`.
- **Next Step:** None — pushed to `main` for Streamlit Community Cloud auto-redeploy.
