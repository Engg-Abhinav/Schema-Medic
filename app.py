"""SchemaMedic v2 — 3-page Streamlit wizard with pure-CSS drifting starfield & live Reflexion streaming."""

import html
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from agent import run_reflexion_pipeline
from schema import (
    SUPPORTED_TYPES,
    build_dynamic_model,
    build_schema_description,
    get_default_schema_rows,
    infer_schema_from_df,
)

st.set_page_config(page_title="SchemaMedic — Self-Healing Data Agent", page_icon="🩺", layout="wide")

CUSTOM_CSS = """
<style>
  [data-testid="stAppViewContainer"] {
    background-color: #050914;
    background-image:
      radial-gradient(1.6px 1.6px at 24px 36px, rgba(255, 255, 255, 0.92) 50%, transparent 100%),
      radial-gradient(1.4px 1.4px at 96px 142px, rgba(103, 232, 249, 0.88) 50%, transparent 100%),
      radial-gradient(1.8px 1.8px at 168px 74px, rgba(110, 231, 183, 0.85) 50%, transparent 100%),
      radial-gradient(1.2px 1.2px at 42px 210px, rgba(255, 255, 255, 0.78) 50%, transparent 100%),
      radial-gradient(2.0px 2.0px at 212px 195px, rgba(34, 211, 238, 0.90) 50%, transparent 100%),
      radial-gradient(1.4px 1.4px at 134px 298px, rgba(248, 250, 252, 0.85) 50%, transparent 100%),
      radial-gradient(1.6px 1.6px at 310px 118px, rgba(52, 211, 153, 0.80) 50%, transparent 100%),
      radial-gradient(1.2px 1.2px at 275px 320px, rgba(255, 255, 255, 0.72) 50%, transparent 100%),
      radial-gradient(circle at 14% 18%, rgba(16, 185, 129, 0.20), transparent 38%),
      radial-gradient(circle at 86% 14%, rgba(6, 182, 212, 0.18), transparent 40%),
      radial-gradient(circle at 52% 88%, rgba(59, 130, 246, 0.15), transparent 45%);
    background-size:
      200px 200px,
      200px 200px,
      260px 260px,
      260px 260px,
      340px 340px,
      340px 340px,
      360px 360px,
      360px 360px,
      100% 100%,
      100% 100%,
      100% 100%;
    background-attachment: fixed;
    animation: starDrift 48s linear infinite;
  }
  @keyframes starDrift {
    0% {
      background-position:
        0px 0px, 0px 0px,
        0px 0px, 0px 0px,
        0px 0px, 0px 0px,
        0px 0px, 0px 0px,
        0% 0%, 100% 0%, 50% 100%;
    }
    100% {
      background-position:
        200px 400px, -200px 200px,
        260px 520px, 520px 260px,
        -340px 340px, 340px -340px,
        360px 360px, -360px 720px,
        0% 0%, 100% 0%, 50% 100%;
    }
  }
  [data-testid="stHeader"] { background: transparent; }
  footer { visibility: hidden; }

  .stepper-wrap {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.75rem;
    margin-bottom: 1.2rem;
  }
  .step-pill {
    background: rgba(15, 23, 42, 0.62);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 14px;
    padding: 0.7rem 1rem;
    color: #94A3B8;
    font-size: 0.9rem;
    font-weight: 600;
    text-align: center;
    transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
  }
  .step-active {
    color: #F8FAFC;
    border-color: rgba(34, 211, 238, 0.78);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.20), rgba(6, 182, 212, 0.20));
    box-shadow: 0 0 22px rgba(34, 211, 238, 0.24);
  }
  .step-done {
    color: #A7F3D0;
    border-color: rgba(16, 185, 129, 0.45);
    background: rgba(16, 185, 129, 0.12);
  }

  .hero-banner {
    background: rgba(15, 23, 42, 0.64);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(16, 185, 129, 0.32);
    border-radius: 18px;
    padding: 1.45rem 1.75rem;
    margin-bottom: 1.15rem;
    box-shadow: 0 10px 36px rgba(6, 182, 212, 0.10);
    transition: transform 0.24s ease, border-color 0.24s ease, box-shadow 0.24s ease;
  }
  .hero-banner:hover {
    transform: translateY(-2px);
    border-color: rgba(34, 211, 238, 0.58);
    box-shadow: 0 14px 38px rgba(16, 185, 129, 0.18);
  }
  .hero-title {
    margin: 0;
    font-size: 2.15rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(120deg, #F8FAFC 0%, #34D399 48%, #22D3EE 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .hero-sub { color: #CBD5E1; margin: 0.45rem 0 0.9rem 0; font-size: 1rem; }
  .pill-row { display: flex; flex-wrap: wrap; gap: 0.55rem; }
  .glow-pill {
    display: inline-block;
    padding: 0.28rem 0.78rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    color: #A7F3D0;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(34, 211, 238, 0.38);
    box-shadow: 0 0 14px rgba(16, 185, 129, 0.22);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }
  .glow-pill:hover {
    transform: translateY(-2px);
    box-shadow: 0 0 20px rgba(34, 211, 238, 0.42);
  }

  .glass-card, .metric-card, .attempt-card {
    background: rgba(15, 23, 42, 0.62);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(34, 211, 238, 0.22);
    border-radius: 14px;
    padding: 1rem 1.15rem;
    margin-bottom: 0.75rem;
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
  }
  .glass-card:hover, .metric-card:hover, .attempt-card:hover {
    transform: translateY(-3px);
    border-color: rgba(16, 185, 129, 0.58);
    box-shadow: 0 12px 28px rgba(6, 182, 212, 0.18);
  }
  .card-title { font-size: 0.98rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem; }
  .card-body { font-size: 0.86rem; color: #CBD5E1; line-height: 1.45; }

  [data-testid="stButton"] button, [data-testid="stDownloadButton"] button {
    border-radius: 12px;
    border: 1px solid rgba(16, 185, 129, 0.45);
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  }
  [data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover {
    transform: translateY(-2px);
    border-color: rgba(34, 211, 238, 0.85);
    box-shadow: 0 8px 24px rgba(16, 185, 129, 0.28);
  }
  [data-testid="stTabs"] button[role="tab"] {
    border-radius: 10px 10px 0 0;
    transition: color 0.2s ease, background-color 0.2s ease, transform 0.2s ease;
  }
  [data-testid="stTabs"] button[role="tab"]:hover {
    background: rgba(34, 211, 238, 0.10);
    color: #34D399;
    transform: translateY(-1px);
  }
  .metric-label { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: #94A3B8; }
  .metric-value { font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-top: 0.2rem; }
  .metric-accent { color: #34D399; }
  .badge-pass {
    background: rgba(16, 185, 129, 0.18); color: #6EE7B7;
    border: 1px solid rgba(16, 185, 129, 0.45); padding: 0.2rem 0.65rem; border-radius: 999px; font-size: 0.8rem; font-weight: 600;
  }
  .badge-fail {
    background: rgba(244, 63, 94, 0.16); color: #FDA4AF;
    border: 1px solid rgba(244, 63, 94, 0.45); padding: 0.2rem 0.65rem; border-radius: 999px; font-size: 0.8rem; font-weight: 600;
  }
  .err-pill {
    background: rgba(244, 63, 94, 0.12); border: 1px solid rgba(244, 63, 94, 0.35);
    color: #FECDD3; border-radius: 8px; padding: 0.45rem 0.7rem; margin-top: 0.45rem;
    font-family: ui-monospace, monospace; font-size: 0.82rem; white-space: pre-wrap;
  }
  .memory-box {
    background: rgba(6, 182, 212, 0.12); border-left: 3px solid #22D3EE;
    color: #E0F2FE; border-radius: 8px; padding: 0.65rem 0.85rem; margin-top: 0.65rem; font-size: 0.9rem;
  }
  .amber-callout {
    background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.42);
    border-left: 4px solid #F59E0B; color: #FDE68A;
    border-radius: 12px; padding: 0.75rem 1rem; margin-bottom: 1rem; font-size: 0.88rem; line-height: 1.45;
  }
  .telemetry-head {
    display: flex; align-items: center; justify-content: space-between;
    flex-wrap: wrap; gap: 0.6rem; margin: 0.25rem 0 0.75rem 0;
  }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

STAGE_ICONS = {"actor": "🧠", "evaluator": "🧪", "reflector": "🪞", "failover": "🔄", "done": "🏁"}


def _init_state() -> None:
    """Initialize wizard session state defaults once."""
    sample_files = sorted(Path("sample_data").glob("*.csv"))
    default_sample = sample_files[0] if sample_files else None
    defaults: dict[str, Any] = {
        "step": 1,
        "selected_sample_name": default_sample.name if default_sample else "",
        "loaded_source_key": "",
        "source_name": default_sample.name if default_sample else "uploaded.csv",
        "raw_df": pd.read_csv(default_sample) if default_sample else pd.DataFrame(),
        "schema_source": "Default E-Commerce Schema (OrderRecord)",
        "schema_rows": get_default_schema_rows(),
        "schema_editor_ver": 0,
        "working_csv_sig": "",
        "working_csv_name": "",
        "pipeline_notes": "",
        "max_retries": 5,
        "trigger_run": False,
        "result": None,
        "run_input_df": None,
        "run_error": "",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val
    if not st.session_state["loaded_source_key"] and default_sample is not None:
        st.session_state["loaded_source_key"] = f"sample:{default_sample.name}"


def _render_stepper(current_step: int) -> None:
    """Render the glassmorphic 3-step progress bar across all wizard pages."""
    labels = [
        (1, "1. Upload Messy Data"),
        (2, "2. Target Schema & Rules"),
        (3, "3. Live Healing & Results"),
    ]
    pills = []
    for num, label in labels:
        if num == current_step:
            cls, prefix = "step-pill step-active", "● "
        elif num < current_step:
            cls, prefix = "step-pill step-done", "✓ "
        else:
            cls, prefix = "step-pill", ""
        pills.append(f'<div class="{cls}">{prefix}{html.escape(label)}</div>')
    st.markdown(f'<div class="stepper-wrap">{"".join(pills)}</div>', unsafe_allow_html=True)


def _schema_rows_to_df(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Normalize schema row dicts into a typed DataFrame for st.data_editor."""
    df = pd.DataFrame(rows or get_default_schema_rows())
    for col, default in [("column", ""), ("type", "str"), ("required", True), ("positive_only", False), ("allowed_values", "")]:
        if col not in df.columns:
            df[col] = default
    df["column"] = df["column"].fillna("").astype(str)
    df["type"] = df["type"].fillna("str").astype(str)
    df["required"] = df["required"].fillna(True).astype(bool)
    df["positive_only"] = df["positive_only"].fillna(False).astype(bool)
    df["allowed_values"] = df["allowed_values"].fillna("").astype(str)
    return df[["column", "type", "required", "positive_only", "allowed_values"]]


def _df_to_schema_rows(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert edited schema DataFrame back into clean schema row dicts."""
    rows: list[dict[str, Any]] = []
    for rec in df.to_dict(orient="records"):
        col = str(rec.get("column") or "").strip()
        if not col:
            continue
        col_type = str(rec.get("type") or "str").strip().lower()
        rows.append({
            "column": col,
            "type": col_type if col_type in SUPPORTED_TYPES else "str",
            "required": bool(rec.get("required", True)),
            "positive_only": bool(rec.get("positive_only", False)),
            "allowed_values": str(rec.get("allowed_values") or "").strip(),
        })
    return rows


def _render_page_1() -> None:
    """Page 1: Overview cards, messy CSV upload / sample selection, and editable playground."""
    st.markdown(
        """
        <div class="hero-banner">
          <h1 class="hero-title">🩺 SchemaMedic — Self-Healing Data Agent</h1>
          <p class="hero-sub">Autonomous Reflexion pipeline: writes Pandas cleaning scripts, validates every row against your target Pydantic contract, and heals itself from errors until 100% pass.</p>
          <div class="pill-row">
            <span class="glow-pill">Reflexion Architecture</span>
            <span class="glow-pill">Pydantic v2 Dynamic Contracts</span>
            <span class="glow-pill">Gemini Flash</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    loop_cards = [
        (c1, "1. Actor Writes Code", "Inspects the messy CSV sample and your target Pydantic contract to generate a clean Pandas function."),
        (c2, "2. Evaluator Checks Every Row", "Runs the script in a restricted Python sandbox and validates 100% of rows with strict Pydantic v2 rules."),
        (c3, "3. Reflector Learns & Retries", "Reads exact tracebacks and row errors, distills an actionable memory rule, and iterates until 100% pass."),
    ]
    for col, title, desc in loop_cards:
        col.markdown(
            f'<div class="glass-card"><div class="card-title">{title}</div>'
            f'<div class="card-body">{desc}</div></div>',
            unsafe_allow_html=True,
        )

    st.subheader("Step 1 — Select or Upload Messy CSV")
    sample_files = sorted(Path("sample_data").glob("*.csv"))
    sample_names = [p.name for p in sample_files]

    left, right = st.columns(2)
    with left:
        curr_idx = sample_names.index(st.session_state["selected_sample_name"]) if st.session_state["selected_sample_name"] in sample_names else 0
        chosen_name = st.selectbox("Sample Vendor CSV", sample_names, index=curr_idx) if sample_names else ""
        if chosen_name and chosen_name != st.session_state["selected_sample_name"]:
            st.session_state["selected_sample_name"] = chosen_name
            sample_path = next(p for p in sample_files if p.name == chosen_name)
            st.session_state["raw_df"] = pd.read_csv(sample_path)
            st.session_state["source_name"] = chosen_name
            st.session_state["loaded_source_key"] = f"sample:{chosen_name}"

    with right:
        uploaded_file = st.file_uploader("Upload Messy CSV (drag & drop)", type=["csv"], key="messy_csv_uploader")
        if uploaded_file is not None:
            file_sig = f"upload:{uploaded_file.name}:{uploaded_file.size}"
            if st.session_state["loaded_source_key"] != file_sig:
                try:
                    st.session_state["raw_df"] = pd.read_csv(uploaded_file)
                    st.session_state["source_name"] = uploaded_file.name
                    st.session_state["loaded_source_key"] = file_sig
                except Exception as exc:
                    st.error(f"Failed to read `{uploaded_file.name}`: {exc}")

    st.subheader(f"Raw Data Playground — `{st.session_state['source_name']}`")
    st.caption("Inspect your messy input, edit cells, or add/remove rows before defining the target schema.")
    edited_df = st.data_editor(
        st.session_state["raw_df"],
        width="stretch",
        num_rows="dynamic",
        key=f"messy_editor_{st.session_state['loaded_source_key']}",
    )

    _, btn_col = st.columns([3, 2])
    with btn_col:
        if st.button("Next: Configure Target Schema →", type="primary", width="stretch"):
            if edited_df.dropna(how="all").empty:
                st.warning("Please provide at least one non-empty row before proceeding.")
            else:
                st.session_state["raw_df"] = edited_df.copy()
                st.session_state["step"] = 2
                st.rerun()


def _render_page_2() -> None:
    """Page 2: Target Schema preset / working CSV inference / interactive editor + pipeline notes."""
    st.markdown(
        """
        <div class="glass-card">
          <div class="card-title">Step 2 — Define Your Target Schema &amp; Pipeline Rules</div>
          <div class="card-body">Start from the default E-Commerce contract, auto-infer a schema from a previously working CSV, or customize every column and constraint below.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    mode_options = ["Default E-Commerce Schema (OrderRecord)", "Upload Previously Working CSV"]
    mode_idx = mode_options.index(st.session_state["schema_source"]) if st.session_state["schema_source"] in mode_options else 0
    selected_mode = st.radio("Target Schema Source", mode_options, index=mode_idx, horizontal=True)

    if selected_mode != st.session_state["schema_source"]:
        st.session_state["schema_source"] = selected_mode
        if selected_mode == mode_options[0]:
            st.session_state["schema_rows"] = get_default_schema_rows()
            st.session_state["working_csv_name"] = ""
            st.session_state["working_csv_sig"] = ""
            st.session_state["schema_editor_ver"] += 1
            st.rerun()

    if selected_mode == mode_options[0]:
        if st.button("Reset to Default OrderRecord Fields"):
            st.session_state["schema_rows"] = get_default_schema_rows()
            st.session_state["schema_editor_ver"] += 1
            st.rerun()
    else:
        working_file = st.file_uploader(
            "Upload Previously Working CSV (SchemaMedic infers types & constraints automatically)",
            type=["csv"],
            key="working_csv_uploader",
        )
        if working_file is not None:
            sig = f"{working_file.name}:{working_file.size}"
            if st.session_state["working_csv_sig"] != sig:
                try:
                    working_df = pd.read_csv(working_file)
                    st.session_state["schema_rows"] = infer_schema_from_df(working_df)
                    st.session_state["working_csv_sig"] = sig
                    st.session_state["working_csv_name"] = working_file.name
                    st.session_state["schema_editor_ver"] += 1
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not inspect `{working_file.name}`: {exc}")
        if st.session_state["working_csv_name"]:
            st.success(
                f"Inferred {len(st.session_state['schema_rows'])} column(s) from previously working CSV "
                f"`{st.session_state['working_csv_name']}`. Review or tweak any constraint below."
            )

    st.subheader("Interactive Target Schema Editor")
    schema_df = _schema_rows_to_df(st.session_state["schema_rows"])
    edited_schema_df = st.data_editor(
        schema_df,
        width="stretch",
        num_rows="dynamic",
        key=f"schema_editor_{st.session_state['schema_editor_ver']}",
        column_config={
            "column": st.column_config.TextColumn("Column Name", required=True),
            "type": st.column_config.SelectboxColumn("Type", options=list(SUPPORTED_TYPES), required=True),
            "required": st.column_config.CheckboxColumn("Required", default=True),
            "positive_only": st.column_config.CheckboxColumn("Positive (> 0)", default=False),
            "allowed_values": st.column_config.TextColumn("Allowed Values (comma-separated)"),
        },
    )

    col_notes, col_slider = st.columns([2, 1])
    with col_notes:
        pipeline_notes = st.text_area(
            "Pipeline Notes / Custom Rules (optional)",
            value=st.session_state["pipeline_notes"],
            placeholder='e.g., "Normalize all currency values to plain floats, drop rows missing required IDs"',
            height=105,
        )
    with col_slider:
        max_retries = st.slider("Max Reflexion Attempts", min_value=3, max_value=5, value=int(st.session_state["max_retries"]))
        st.caption(f"Input file: `{st.session_state['source_name']}` ({len(st.session_state['raw_df'])} raw rows)")

    back_col, _, run_col = st.columns([1.2, 1.3, 1.5])
    with back_col:
        if st.button("← Back to Upload", width="stretch"):
            st.session_state["schema_rows"] = _df_to_schema_rows(edited_schema_df) or st.session_state["schema_rows"]
            st.session_state["pipeline_notes"] = pipeline_notes
            st.session_state["max_retries"] = max_retries
            st.session_state["step"] = 1
            st.rerun()

    with run_col:
        if st.button("Proceed & Run SchemaMedic →", type="primary", width="stretch"):
            cleaned_rows = _df_to_schema_rows(edited_schema_df)
            try:
                build_dynamic_model(cleaned_rows)
            except ValueError as exc:
                st.error(f"Invalid target schema: {exc}")
                return
            st.session_state["schema_rows"] = cleaned_rows
            st.session_state["pipeline_notes"] = pipeline_notes
            st.session_state["max_retries"] = max_retries
            st.session_state["run_error"] = ""
            st.session_state["result"] = None
            st.session_state["trigger_run"] = True
            st.session_state["step"] = 3
            st.rerun()


def _reset_wizard() -> None:
    """Reset workflow state to Page 1 for a fresh file."""
    st.session_state["step"] = 1
    st.session_state["result"] = None
    st.session_state["run_input_df"] = None
    st.session_state["run_error"] = ""
    st.session_state["trigger_run"] = False
    st.session_state["schema_source"] = "Default E-Commerce Schema (OrderRecord)"
    st.session_state["schema_rows"] = get_default_schema_rows()
    st.session_state["working_csv_name"] = ""
    st.session_state["working_csv_sig"] = ""
    st.session_state["pipeline_notes"] = ""
    st.session_state["schema_editor_ver"] += 1


def _render_page_3() -> None:
    """Page 3: Live streaming progress feed, telemetry metrics, timeline, diff, and downloads."""
    schema_rows = st.session_state["schema_rows"]
    pipeline_notes = st.session_state["pipeline_notes"]

    if st.session_state.get("trigger_run"):
        st.session_state["trigger_run"] = False
        st.session_state["run_error"] = ""
        input_df = st.session_state["raw_df"].copy()
        model_cls = build_dynamic_model(schema_rows)
        schema_desc = build_schema_description(schema_rows, pipeline_notes)

        with st.status("SchemaMedic is healing your data...", expanded=True) as status_box:
            def on_event(stage: str, message: str) -> None:
                icon = STAGE_ICONS.get(stage, "•")
                status_box.write(f"{icon} **{stage.upper()}** — {message}")

            try:
                result = run_reflexion_pipeline(
                    input_df,
                    max_retries=int(st.session_state["max_retries"]),
                    model_cls=model_cls,
                    schema_desc=schema_desc,
                    on_event=on_event,
                )
                st.session_state["result"] = result
                st.session_state["run_input_df"] = input_df
                if result["success"]:
                    status_box.update(
                        label=f"Converged to 100.0% pass in {result['attempts_used']} attempt(s)!",
                        state="complete",
                        expanded=False,
                    )
                else:
                    status_box.update(
                        label=f"Completed {result['attempts_used']} attempt(s) at {result['final_pass_rate']:.1f}% pass rate.",
                        state="error",
                        expanded=True,
                    )
            except Exception as exc:
                st.session_state["result"] = None
                st.session_state["run_error"] = str(exc)
                status_box.update(label="Agent execution failed.", state="error", expanded=True)

    res = st.session_state.get("result")
    run_error = st.session_state.get("run_error", "")
    if res:
        retries_used = max(res["attempts_used"] - 1, 0)
        rows_cleaned = len(res["cleaned_df"]) if res["cleaned_df"] is not None else 0
        model_used = str(res.get("model_used") or "Gemini (gemini-3.8-flash)")
        failover_events = res.get("failover_events") or []

        st.markdown(
            f'<div class="telemetry-head"><h3 style="margin:0;">Pipeline Telemetry</h3>'
            f'<span class="glow-pill">Model: {html.escape(model_used)}</span></div>',
            unsafe_allow_html=True,
        )
        if failover_events:
            reasons_html = "; ".join(html.escape(evt) for evt in failover_events)
            st.markdown(
                f'<div class="amber-callout"><strong>Automatic Cross-Provider Failover:</strong> '
                f'Gemini was skipped ({reasons_html}). Healing run completed via <strong>{html.escape(model_used)}</strong>.</div>',
                unsafe_allow_html=True,
            )

        c1, c2, c3, c4 = st.columns(4)
        cards = [
            (c1, "First-Attempt Pass Rate", f"{res['first_attempt_pass_rate']:.1f}%"),
            (c2, "Final Pass Rate", f"{res['final_pass_rate']:.1f}%"),
            (c3, "Retries Used", str(retries_used)),
            (c4, "Rows Cleaned", str(rows_cleaned)),
        ]
        for col, label, val in cards:
            col.markdown(
                f'<div class="metric-card"><div class="metric-label">{label}</div>'
                f'<div class="metric-value metric-accent">{val}</div></div>',
                unsafe_allow_html=True,
            )

        tab1, tab2, tab3 = st.tabs(["🧠 Reflexion Timeline", "⚖️ Before vs. After", "🐍 Reusable Script"])

        with tab1:
            for item in res["history"]:
                badge_cls = "badge-pass" if item["passed"] else "badge-fail"
                badge_txt = f"✅ PASS • {item['pass_rate']:.1f}%" if item["passed"] else f"⚠️ {item['pass_rate']:.1f}% ({item['valid_rows']}/{item['total_rows']})"
                err_html = "".join(f'<div class="err-pill">{html.escape(err)}</div>' for err in item["errors"])
                mem_html = f'<div class="memory-box"><strong>Memory Lesson:</strong> {html.escape(item["reflection"])}</div>' if item["reflection"] else ""
                st.markdown(
                    f'<div class="attempt-card"><strong>Attempt {item["attempt"]}</strong> &nbsp;<span class="{badge_cls}">{badge_txt}</span>'
                    f"{err_html}{mem_html}</div>",
                    unsafe_allow_html=True,
                )
                with st.expander(f"Generated Python Code — Attempt {item['attempt']}"):
                    st.code(item["code"], language="python")

        with tab2:
            col_before, col_after = st.columns(2)
            with col_before:
                st.markdown("**Before (Messy Input)**")
                st.dataframe(st.session_state["run_input_df"], width="stretch")
            with col_after:
                st.markdown("**After (Validated Output)**")
                if res["cleaned_df"] is not None:
                    st.dataframe(res["cleaned_df"], width="stretch")
                else:
                    st.warning("No valid output DataFrame was produced.")
            if res["cleaned_df"] is not None:
                st.download_button(
                    "Download Clean CSV",
                    data=res["cleaned_df"].to_csv(index=False),
                    file_name=f"cleaned_{st.session_state['source_name']}",
                    mime="text/csv",
                    width="stretch",
                )

        with tab3:
            st.code(res["final_code"], language="python")
            st.download_button(
                "Download clean_data.py",
                data=res["final_code"],
                file_name="clean_data.py",
                mime="text/x-python",
                width="stretch",
            )
            with st.expander("Target Schema Contract Used"):
                st.code(build_schema_description(schema_rows, pipeline_notes), language="text")
    elif run_error:
        st.error(f"Execution failed: {run_error}")
        if st.button("🔄 Retry Healing Run", type="primary", width="stretch"):
            st.session_state["run_error"] = ""
            st.session_state["trigger_run"] = True
            st.rerun()
    else:
        st.info("No healing run has been executed yet. Configure your target schema on Step 2 and run SchemaMedic.")

    st.markdown("---")
    nav_left, _, nav_right = st.columns([1.4, 1.2, 1.4])
    with nav_left:
        if st.button("← Edit Schema & Rerun", width="stretch"):
            st.session_state["run_error"] = ""
            st.session_state["step"] = 2
            st.rerun()
    with nav_right:
        if st.button("Start New File", type="primary", width="stretch"):
            _reset_wizard()
            st.rerun()


_init_state()
_render_stepper(int(st.session_state["step"]))

if st.session_state["step"] == 1:
    _render_page_1()
elif st.session_state["step"] == 2:
    _render_page_2()
else:
    _render_page_3()
