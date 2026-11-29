"""Reflexion agent loop: Actor (coder), Reflector (critic), and Gemini -> Groq failover."""

import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

from evaluator import evaluate_script
from schema import OrderRecord, get_schema_description

MODEL_NAME = "gemini-3.8-flash"
FALLBACK_MODELS = (MODEL_NAME, "gemini-3.6-flash", "gemini-3.5-flash")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_PRIMARY_MODEL = "llama-3.3-70b-versatile"
GROQ_FALLBACK_MODELS = (
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
)


def _read_secret_or_env(name: str, placeholders: tuple[str, ...] = ()) -> str:
    """Load a secret from st.secrets first, falling back to .env / environment variables."""
    try:
        import streamlit as st
        if name in st.secrets:
            val = str(st.secrets[name]).strip().strip('"').strip("'")
            if val and val not in placeholders:
                return val
    except Exception:
        pass
    load_dotenv(Path(__file__).resolve().parent / ".env")
    val = os.getenv(name, "").strip().strip('"').strip("'")
    if not val or val in placeholders:
        return ""
    return val


def _get_api_key() -> str:
    """Load GEMINI_API_KEY from Streamlit secrets with .env/environment fallback."""
    key = _read_secret_or_env("GEMINI_API_KEY", ("your_api_key_here",))
    if not key:
        raise ValueError("GEMINI_API_KEY not found in st.secrets or environment/.env.")
    return key


def _get_groq_api_key() -> str:
    """Load GROQ_API_KEY from Streamlit secrets with .env/environment fallback."""
    key = _read_secret_or_env("GROQ_API_KEY", ("optional_free_groq_api_key", "your_api_key_here"))
    if not key:
        raise ValueError("GROQ_API_KEY not found in st.secrets or environment/.env.")
    return key


def _format_short_error(exc: Exception) -> str:
    """Extract a concise, human-readable failure reason from a provider exception."""
    text = f"{type(exc).__name__}: {exc}"
    upper = text.upper()
    if "503" in upper or "UNAVAILABLE" in upper:
        return "503 UNAVAILABLE (model experiencing high demand)"
    if "429" in upper or "RESOURCE_EXHAUSTED" in upper or "RATE LIMIT" in upper:
        return "429 RESOURCE_EXHAUSTED (rate limit reached)"
    if "504" in upper or "DEADLINE_EXCEEDED" in upper or "TIMEOUT" in upper or "TIMED OUT" in upper:
        return "504 DEADLINE_EXCEEDED / request timeout"
    if "404" in upper or "MODEL_NOT_FOUND" in upper:
        return "404 model not found / no access"
    if "GEMINI_API_KEY" in upper or "API KEY" in upper or "API_KEY_INVALID" in upper:
        return "API key missing" if "NOT FOUND" in upper else "API key invalid"
    first_line = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
    return f"{type(exc).__name__}: {first_line[:110]}"


def _emit(on_event: Callable[[str, str], None] | None, stage: str, message: str) -> None:
    """Safely emit a live progress event when an on_event callback is provided."""
    if on_event is not None:
        on_event(stage, message)


def _call_groq(prompt: str, model: str = GROQ_PRIMARY_MODEL) -> str:
    """Call Groq OpenAI-compatible chat completions endpoint via stdlib urllib."""
    groq_key = _get_groq_api_key()
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
    }).encode("utf-8")
    req = urllib.request.Request(
        GROQ_API_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {groq_key}",
            "Content-Type": "application/json",
            "User-Agent": "SchemaMedic/2.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return str(body["choices"][0]["message"]["content"] or "")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:200]
        raise RuntimeError(f"HTTP {exc.code}: {detail or exc.reason}") from exc


def _generate_with_meta(
    prompt: str,
    on_event: Callable[[str, str], None] | None = None,
    client: genai.Client | None = None,
    preferred_groq_model: str | None = None,
) -> tuple[str, str, list[str]]:
    """Try Gemini models in order, then fail over transparently to Groq."""
    events: list[str] = []
    last_reason = "unknown error"

    if preferred_groq_model:
        try:
            text = _call_groq(prompt, model=preferred_groq_model)
            return text, f"Groq Failover ({preferred_groq_model})", events
        except Exception as exc:
            events.append(f"Groq ({preferred_groq_model}): {_format_short_error(exc)}")

    if client is None:
        try:
            client = genai.Client(
                api_key=_get_api_key(),
                http_options=types.HttpOptions(
                    timeout=25000,
                    retry_options=types.HttpRetryOptions(attempts=1),
                ),
            )
        except Exception as exc:
            last_reason = _format_short_error(exc)
            events.append(f"Gemini skipped ({last_reason})")
            client = None

    if client is not None:
        for model in FALLBACK_MODELS:
            try:
                text = client.models.generate_content(model=model, contents=prompt).text or ""
                return text, f"Gemini ({model})", events
            except Exception as exc:
                last_reason = _format_short_error(exc)
                events.append(f"Gemini ({model}): {last_reason}")
                _emit(on_event, "failover", f"Gemini ({model}) failed: {last_reason} — trying next backup...")

    _emit(
        on_event,
        "failover",
        f"Gemini unavailable ({last_reason}) — switching to Groq backup ({GROQ_PRIMARY_MODEL})...",
    )
    try:
        text = _call_groq(prompt)
        return text, f"Groq Failover ({GROQ_PRIMARY_MODEL})", events
    except Exception as exc:
        if "GROQ_API_KEY" in str(exc):
            raise RuntimeError(
                f"Gemini failed ({last_reason}), and Groq backup is unavailable because GROQ_API_KEY is not set."
            ) from exc
        last_groq_err = exc
        for backup_model in GROQ_FALLBACK_MODELS:
            err_str = str(last_groq_err)
            if not any(code in err_str for code in ("429", "503", "404", "model_not_found")):
                break
            groq_reason = _format_short_error(last_groq_err)
            events.append(f"Groq backup fallback: {groq_reason}")
            _emit(
                on_event,
                "failover",
                f"Groq model unavailable ({groq_reason}) — trying Groq backup ({backup_model})...",
            )
            try:
                text = _call_groq(prompt, model=backup_model)
                return text, f"Groq Failover ({backup_model})", events
            except Exception as backup_exc:
                last_groq_err = backup_exc
        raise RuntimeError(
            f"Gemini failed ({last_reason}) and Groq backup failed ({_format_short_error(last_groq_err)})."
        ) from last_groq_err


def _generate(
    prompt: str,
    on_event: Callable[[str, str], None] | None = None,
    client: genai.Client | None = None,
) -> str:
    """Generate completion text using Gemini-first with automatic Groq failover."""
    text, _, _ = _generate_with_meta(prompt, on_event=on_event, client=client)
    return text


def _strip_markdown(text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    match = re.match(r"^```(?:[a-zA-Z0-9_+-]+)?\s*\n(.*?)\n?```$", cleaned, re.DOTALL)
    return match.group(1).strip() if match else cleaned


def generate_cleaning_code(
    client: genai.Client | None,
    raw_df: pd.DataFrame,
    memory: list[str],
    schema_desc: str | None = None,
    on_event: Callable[[str, str], None] | None = None,
    meta: dict[str, Any] | None = None,
) -> str:
    """Actor: generate def clean_data(df) -> pd.DataFrame from schema, sample rows, and memory."""
    target_schema = schema_desc if schema_desc else get_schema_description()
    lessons = "\n".join(f"- {rule}" for rule in memory) if memory else "None yet."
    prompt = (
        "You are an expert Python data engineer.\n"
        "Write ONLY valid Python code (no prose) defining `def clean_data(df: pd.DataFrame) -> pd.DataFrame:`.\n"
        "Constraints:\n"
        "1. Allowed imports ONLY: pandas (pd), re, datetime, math. Do NOT import any other module.\n"
        "2. Return a DataFrame containing ONLY the exact target schema columns with clean types and values.\n"
        "3. Parse dates with `pd.to_datetime(..., format='mixed', dayfirst=True, errors='coerce').dt.date` (do NOT call `datetime.strptime`).\n"
        "4. Drop rows only if critical required fields are missing or unrecoverable.\n"
        f"\n{target_schema}\n"
        f"\nInput Columns: {list(raw_df.columns)}\n"
        f"First 5 Raw Rows (CSV):\n{raw_df.head(5).to_csv(index=False)}"
        f"\nShort-Term Memory Lessons (MUST follow):\n{lessons}\n"
    )
    preferred = meta.get("groq_model") if meta else None
    text, model_used, events = _generate_with_meta(prompt, on_event=on_event, client=client, preferred_groq_model=preferred)
    if meta is not None:
        meta["model_used"] = model_used
        if model_used.startswith("Groq Failover (") and model_used.endswith(")"):
            meta["groq_model"] = model_used[len("Groq Failover ("):-1]
        meta.setdefault("failover_events", []).extend(events)
    return _strip_markdown(text)


def generate_reflection(
    client: genai.Client | None,
    failed_code: str,
    errors: list[str],
    on_event: Callable[[str, str], None] | None = None,
    meta: dict[str, Any] | None = None,
) -> str:
    """Reflector: diagnose failure causes and return a 1-2 sentence actionable rule."""
    error_text = "\n".join(errors) if errors else "Unknown failure."
    prompt = (
        "You are a senior Python debugging critic.\n"
        "Analyze the failed `clean_data(df)` code and exact evaluator errors below.\n"
        "Write a concise 1-2 sentence actionable rule explaining the root cause and exact fix for the next attempt.\n"
        f"\nFailed Code:\n```python\n{failed_code}\n```\n"
        f"\nEvaluator Errors:\n{error_text}\n"
    )
    preferred = meta.get("groq_model") if meta else None
    text, model_used, events = _generate_with_meta(prompt, on_event=on_event, client=client, preferred_groq_model=preferred)
    if meta is not None:
        meta["model_used"] = model_used
        if model_used.startswith("Groq Failover (") and model_used.endswith(")"):
            meta["groq_model"] = model_used[len("Groq Failover ("):-1]
        meta.setdefault("failover_events", []).extend(events)
    return text.strip()


def run_reflexion_pipeline(
    raw_df: pd.DataFrame,
    max_retries: int = 5,
    model_cls: type[BaseModel] = OrderRecord,
    schema_desc: str | None = None,
    on_event: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    """Run Actor -> Evaluator -> Reflector loop until 100% pass or max_retries reached."""
    target_schema = schema_desc if schema_desc else get_schema_description()
    memory: list[str] = []
    history: list[dict[str, Any]] = []
    meta: dict[str, Any] = {"model_used": f"Gemini ({MODEL_NAME})", "failover_events": []}
    final_result: dict[str, Any] = {"passed": False, "pass_rate": 0.0, "cleaned_df": None}
    final_code = ""

    for attempt in range(1, max_retries + 1):
        _emit(on_event, "actor", f"Attempt {attempt}/{max_retries} — Actor is writing clean_data(df)...")
        code = generate_cleaning_code(None, raw_df, memory, schema_desc=target_schema, on_event=on_event, meta=meta)

        _emit(on_event, "evaluator", f"Attempt {attempt}/{max_retries} — Evaluator is validating all rows against target schema...")
        result = evaluate_script(code, raw_df, model_cls=model_cls)

        reflection = ""
        if not result["passed"]:
            _emit(
                on_event,
                "reflector",
                f"Attempt {attempt}/{max_retries} — Pass rate {result['pass_rate']:.1f}%. Reflector is analyzing errors and updating memory...",
            )
            reflection = generate_reflection(None, code, result["errors"], on_event=on_event, meta=meta)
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

    if final_result["passed"]:
        _emit(on_event, "done", f"Converged to 100.0% pass in {len(history)} attempt(s).")
    else:
        _emit(on_event, "done", f"Completed {len(history)} attempt(s) at {final_result['pass_rate']:.1f}% pass rate.")

    unique_events = list(dict.fromkeys(meta["failover_events"]))
    return {
        "success": bool(final_result["passed"]),
        "attempts_used": len(history),
        "first_attempt_pass_rate": history[0]["pass_rate"] if history else 0.0,
        "final_pass_rate": final_result["pass_rate"],
        "final_code": final_code,
        "cleaned_df": final_result["cleaned_df"],
        "history": history,
        "model_used": meta["model_used"],
        "failover_events": unique_events,
    }
