# Project Rules & Skills for SchemaMedic

## Always-On Continuity Rule
- At the start of every chat, ALWAYS read `BLUEPRINT.md` and `AI_LOG.md` first.
- Follow the v2 upgrade phases in `BLUEPRINT.md` strictly (Phase 1 → Phase 2 → Phase 3). Stop after each phase so the user can verify it, then mark it `FINALIZED` in `AI_LOG.md`.
- Keep core backend files (`schema.py`, `evaluator.py`, `agent.py`) lean and readable. The ~350-line budget no longer restricts the v2 multi-page `app.py` UI/CSS. Do NOT add extra files or frameworks.

## Required Technical Skills
1. **Python & Pandas Simplicity:** Clean Python 3.10+ and `pandas` code without unnecessary abstractions.
2. **Pydantic v2 Validation:** Use strict Pydantic v2 models (`OrderRecord` and `create_model` dynamic models with `ConfigDict(extra="forbid", allow_inf_nan=False)`). Validate emails with a `@field_validator` regex (do not require `email-validator`).
3. **Correct Gemini SDK:** Strictly use `google-genai` with `gemini-3.8-flash`. NEVER use the deprecated `google-generativeai` library.
4. **Streamlit & Safe Secrets:** Load `GEMINI_API_KEY` via `st.secrets["GEMINI_API_KEY"]` with an `os.getenv("GEMINI_API_KEY")` fallback (using `python-dotenv` locally). Never hardcode keys.
5. **Pure-CSS Visuals Only:** Use a pure-CSS drifting starfield background and Streamlit-native layout in `app.py`. Explicitly ban JS `<canvas>` overlays, `st.components.v1.html`, and `st.iframe`.