"""Reflexion agent loop: Actor (coder), Reflector (critic), and Short-Term Memory."""

import os
import re
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from google import genai

from evaluator import evaluate_script
from schema import get_schema_description

MODEL_NAME = "gemini-3.8-flash"
FALLBACK_MODELS = (MODEL_NAME, "gemini-3.6-flash", "gemini-3.5-flash")


def _generate(client: genai.Client, prompt: str) -> str:
    """Call primary Gemini model, falling back only on transient 503/429 errors."""
    for idx, model in enumerate(FALLBACK_MODELS):
        try:
            return client.models.generate_content(model=model, contents=prompt).text or ""
        except Exception as exc:
            if idx == len(FALLBACK_MODELS) - 1 or ("503" not in str(exc) and "429" not in str(exc)):
                raise
    return ""


def _get_api_key() -> str:
    """Load GEMINI_API_KEY from Streamlit secrets with .env/environment fallback."""
    try:
        import streamlit as st
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"]).strip().strip('"').strip("'")
    except Exception:
        pass
    load_dotenv(Path(__file__).resolve().parent / ".env")
    key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    if not key or key == "your_api_key_here":
        raise ValueError("GEMINI_API_KEY not found in st.secrets or environment/.env.")
    return key


def _strip_markdown(text: str) -> str:
    cleaned = text.strip()
    match = re.match(r"^```(?:[a-zA-Z0-9_+-]+)?\s*\n(.*?)\n?```$", cleaned, re.DOTALL)
    return match.group(1).strip() if match else cleaned


def generate_cleaning_code(client: genai.Client, raw_df: pd.DataFrame, memory: list[str]) -> str:
    """Actor: generate def clean_data(df) -> pd.DataFrame from schema, sample rows, and memory."""
    lessons = "\n".join(f"- {rule}" for rule in memory) if memory else "None yet."
    prompt = (
        "You are an expert Python data engineer.\n"
        "Write ONLY valid Python code (no prose) defining `def clean_data(df: pd.DataFrame) -> pd.DataFrame:`.\n"
        "Constraints:\n"
        "1. Allowed imports ONLY: pandas (pd), re, datetime, math. Do NOT import any other module.\n"
        "2. Return a DataFrame containing ONLY the exact target schema columns with clean types and values.\n"
        "3. Drop rows only if critical required fields (like email or amount) are missing or unrecoverable.\n"
        f"\n{get_schema_description()}\n"
        f"\nInput Columns: {list(raw_df.columns)}\n"
        f"First 5 Raw Rows (CSV):\n{raw_df.head(5).to_csv(index=False)}"
        f"\nShort-Term Memory Lessons (MUST follow):\n{lessons}\n"
    )
    return _strip_markdown(_generate(client, prompt))


def generate_reflection(client: genai.Client, failed_code: str, errors: list[str]) -> str:
    """Reflector: diagnose failure causes and return a 1-2 sentence actionable rule."""
    error_text = "\n".join(errors) if errors else "Unknown failure."
    prompt = (
        "You are a senior Python debugging critic.\n"
        "Analyze the failed `clean_data(df)` code and exact evaluator errors below.\n"
        "Write a concise 1-2 sentence actionable rule explaining the root cause and exact fix for the next attempt.\n"
        f"\nFailed Code:\n```python\n{failed_code}\n```\n"
        f"\nEvaluator Errors:\n{error_text}\n"
    )
    return _generate(client, prompt).strip()


def run_reflexion_pipeline(raw_df: pd.DataFrame, max_retries: int = 5) -> dict[str, Any]:
    """Run Actor -> Evaluator -> Reflector loop until 100% pass or max_retries reached."""
    client = genai.Client(api_key=_get_api_key())
    memory: list[str] = []
    history: list[dict[str, Any]] = []
    final_result: dict[str, Any] = {"passed": False, "pass_rate": 0.0, "cleaned_df": None}
    final_code = ""

    for attempt in range(1, max_retries + 1):
        code = generate_cleaning_code(client, raw_df, memory)
        result = evaluate_script(code, raw_df)
        reflection = ""
        if not result["passed"]:
            reflection = generate_reflection(client, code, result["errors"])
            if reflection:
                memory.append(f"Attempt {attempt}: {reflection}")

        history.append({
            "attempt": attempt,
            "code": code,
            "passed": result["passed"],
            "pass_rate": result["pass_rate"],
            "valid_rows": result["valid_rows"],
            "total_rows": result["total_rows"],
            "errors": result["errors"],
            "reflection": reflection,
        })
        final_result, final_code = result, code
        if result["passed"]:
            break

    return {
        "success": bool(final_result["passed"]),
        "attempts_used": len(history),
        "first_attempt_pass_rate": history[0]["pass_rate"] if history else 0.0,
        "final_pass_rate": final_result["pass_rate"],
        "final_code": final_code,
        "cleaned_df": final_result["cleaned_df"],
        "history": history,
    }
