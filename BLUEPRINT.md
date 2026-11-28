# SchemaMedic: Self-Healing Data Pipeline Agent

## 1. Overview
SchemaMedic is a lightweight, self-reflective AI coding agent built on the Reflexion architecture. It automatically fixes messy vendor CSV/JSON files (shifted column names, mixed dates, currency symbols, missing values) in a bounded loop.

## 2. Agentic Loop (Max 3–5 Attempts)
1. **Actor (LLM Coder):** Reads the first 5 rows of the messy file + the Target Pydantic Schema + any lessons in memory. Returns a Python function: `def clean_data(df): ...`
2. **Evaluator (Deterministic Sandbox):** Runs `clean_data(df)` on the full DataFrame and validates every row against Pydantic. Returns `passed` (True/False), `pass_rate`, and the top 3–5 exact error messages.
3. **Reflector (LLM Critic):** If validation fails or crashes, reads the failed code + exact errors, writes a 1–2 sentence plain-English rule to Short-Term Memory, and sends the Actor back to retry until 100% pass or max attempts reached.

## 3. Tech Stack (100% Free)
- Python 3.10+
- `pandas` (data handling)
- `pydantic` (v2 row-by-row validation)
- `google-genai` (using `gemini-2.5-flash`)
- `streamlit` (UI + free hosting on Streamlit Community Cloud)

## 4. Strict File Structure (Keep total codebase under ~350 lines)
schema-medic/
├── app.py              # Streamlit UI (upload, live attempt timeline, metrics, downloads)
├── schema.py           # Target Pydantic schema (E-Commerce Orders: order_id, customer_email, order_date, amount_usd, status)
├── evaluator.py        # Safe script runner + row-by-row Pydantic validator
├── agent.py            # Actor (code generator) + Reflector (error analyzer) + loop control
├── sample_data/        # 3-5 deliberately messy CSVs for 1-click testing
└── requirements.txt    # streamlit, pandas, pydantic, google-genai

## 5. Build Phases
- **Phase 1:** Minimal project setup (`requirements.txt`, folder structure, `.gitignore` with `.env`).
- **Phase 2:** `schema.py` + 3–5 messy CSVs in `sample_data/`.
- **Phase 3:** `evaluator.py` (safe execution + Pydantic validation + structured error report).
- **Phase 4:** `agent.py` (Actor prompt, Reflector prompt, short-term memory loop).
- **Phase 5:** `app.py` (Streamlit UI with sample selector, live attempt timeline, metrics cards, and CSV/script download buttons).

## 6. Deployment & Secrets
- Never hardcode API keys. Read from `st.secrets["GEMINI_API_KEY"]` with fallback to `os.getenv("GEMINI_API_KEY")`.