"""Streamlit UI for SchemaMedic: upload, live Reflexion timeline, metrics, and downloads."""

from pathlib import Path
import pandas as pd
import streamlit as st

from agent import run_reflexion_pipeline
from schema import get_schema_description

st.set_page_config(page_title="SchemaMedic", page_icon="🩺", layout="wide")
st.title("🩺 SchemaMedic — Self-Healing Data Pipeline Agent")
st.caption("Reflexion-powered CSV cleaner: Actor (Gemini) → Sandbox & Pydantic Evaluator → Reflector Memory.")

sample_files = sorted(Path("sample_data").glob("*.csv"))
col_src1, col_src2 = st.columns(2)
with col_src1:
    selected_sample = st.selectbox("Select a messy sample CSV (1-click demo)", sample_files, format_func=lambda p: p.name)
with col_src2:
    uploaded_file = st.file_uploader("Or upload your own messy CSV", type=["csv"])

try:
    raw_df = pd.read_csv(uploaded_file if uploaded_file is not None else selected_sample)
except Exception as exc:
    st.error(f"Failed to read CSV: {exc}")
    st.stop()

st.subheader("Raw Input Preview (First 5 Rows)")
st.dataframe(raw_df.head(5), width="stretch")
with st.expander("Target Schema Viewer (OrderRecord)"):
    st.code(get_schema_description(), language="text")

col_ctrl1, col_ctrl2 = st.columns([2, 1])
with col_ctrl1:
    max_retries = st.slider("Max Reflexion Attempts", min_value=3, max_value=5, value=5)
with col_ctrl2:
    st.write("")
    run_clicked = st.button("Run SchemaMedic Agent", type="primary", width="stretch")

if run_clicked:
    with st.spinner("Running Actor → Evaluator → Reflector loop..."):
        try:
            st.session_state["medic_result"] = run_reflexion_pipeline(raw_df, max_retries=max_retries)
        except Exception as exc:
            st.error(f"Agent execution failed: {exc}")

res = st.session_state.get("medic_result")
if res:
    st.divider()
    st.subheader("Pipeline Metrics")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("First-Attempt Pass Rate", f"{res['first_attempt_pass_rate']:.1f}%")
    m2.metric("Final Pass Rate", f"{res['final_pass_rate']:.1f}%")
    m3.metric("Retries Used", max(res["attempts_used"] - 1, 0))
    m4.metric("Rows Cleaned", len(res["cleaned_df"]) if res["cleaned_df"] is not None else 0)

    st.subheader("Live Attempt Timeline")
    for item in res["history"]:
        badge = f"✅ PASS ({item['pass_rate']:.1f}%)" if item["passed"] else f"⚠️ {item['pass_rate']:.1f}% ({item['valid_rows']}/{item['total_rows']} valid)"
        with st.container(border=True):
            st.markdown(f"**Attempt {item['attempt']}** — `{badge}`")
            if item["errors"]:
                st.error("\n".join(item["errors"]))
            if item["reflection"]:
                st.info(f"**Self-Reflection Lesson Added to Memory:** {item['reflection']}")
            with st.expander(f"Generated Python Code (Attempt {item['attempt']})"):
                st.code(item["code"], language="python")

    if res["cleaned_df"] is not None:
        st.subheader("Cleaned Output Preview")
        if res["success"]:
            st.success("100% of output rows passed strict OrderRecord Pydantic validation.")
        else:
            st.warning("Max attempts reached before 100% pass rate; showing best output.")
        st.dataframe(res["cleaned_df"], width="stretch")
        d1, d2 = st.columns(2)
        d1.download_button("Download Clean CSV", res["cleaned_df"].to_csv(index=False), "cleaned_orders.csv", "text/csv", width="stretch")
        d2.download_button("Download clean_data.py", res["final_code"], "clean_data.py", "text/x-python", width="stretch")
