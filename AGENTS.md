# Project Rules & Skills for SchemaMedic

## Always-On Continuity Rule
- At the start of every chat, ALWAYS read `blueprint.md` and `AI_LOG.md` first.
- Follow Section 8 of `blueprint.md` strictly (Step 1 to Step 5). Stop after each step so I can verify it, then mark it `FINALIZED` in `AI_LOG.md`.
- Keep total Python code across `app.py`, `schema.py`, `evaluator.py`, and `agent.py` under ~350 lines. Do NOT add extra files or frameworks.

## Required Technical Skills
1. **Python & Pandas Simplicity:** Clean Python 3.10+ and `pandas` code without unnecessary abstractions.
2. **Pydantic v2 Validation:** Use strict Pydantic v2 models. Validate `customer_email` with a `@field_validator` regex (do not require `email-validator`).
3. **Correct Gemini SDK:** Strictly use `google-genai` with `gemini-3.8-flash`. NEVER use the deprecated `google-generativeai` library.
4. **Streamlit & Safe Secrets:** Load `GEMINI_API_KEY` via `st.secrets["GEMINI_API_KEY"]` with an `os.getenv("GEMINI_API_KEY")` fallback (using `python-dotenv` locally). Never hardcode keys.