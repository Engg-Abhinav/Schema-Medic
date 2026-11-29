"""Streamlit UI for SchemaMedic: dynamic aurora/constellation UI, playground, timeline, and downloads."""

import html
from pathlib import Path

import pandas as pd
import streamlit as st

from agent import run_reflexion_pipeline
from schema import get_schema_description

st.set_page_config(page_title="SchemaMedic — Self-Healing Data Agent", page_icon="🩺", layout="wide")

CUSTOM_CSS = """
<style>
  html {
    background: #060B19 !important;
    background-image:
      radial-gradient(circle at 15% 18%, rgba(16, 185, 129, 0.16), transparent 40%),
      radial-gradient(circle at 85% 14%, rgba(6, 182, 212, 0.16), transparent 42%),
      radial-gradient(circle at 52% 86%, rgba(59, 130, 246, 0.12), transparent 46%) !important;
    background-size: 140% 140% !important;
    background-attachment: fixed !important;
    animation: auroraShift 18s ease-in-out infinite alternate;
    color: #F8FAFC;
  }
  @keyframes auroraShift {
    0% { background-position: 0% 0%, 100% 0%, 50% 100%; }
    100% { background-position: 20% 15%, 80% 25%, 40% 80%; }
  }
  body, #root, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background: transparent !important;
  }
  #root {
    position: relative !important;
    z-index: 1 !important;
  }
  #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
    visibility: hidden; height: 0; overflow: hidden;
  }
  [data-testid="stSidebar"], section[data-testid="stSidebar"] {
    position: relative !important;
    z-index: 2 !important;
    background: rgba(15, 23, 42, 0.78) !important;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-right: 1px solid rgba(34, 211, 238, 0.18);
  }
  .hero-banner {
    background: rgba(15, 23, 42, 0.62);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(16, 185, 129, 0.30);
    border-radius: 18px;
    padding: 1.5rem 1.8rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 10px 36px rgba(6, 182, 212, 0.10);
  }
  .hero-title {
    margin: 0;
    font-size: 2.2rem;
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
    border-color: rgba(16, 185, 129, 0.55);
    box-shadow: 0 12px 28px rgba(6, 182, 212, 0.14);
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
</style>
"""

PARTICLE_CANVAS_JS = """
<script>
(function() {
  try {
    const doc = window.parent.document;
    const win = window.parent;
    const STYLE_ID = "schemamedic-layer-fix";
    let layerStyle = doc.getElementById(STYLE_ID);
    if (!layerStyle) {
      layerStyle = doc.createElement("style");
      layerStyle.id = STYLE_ID;
      doc.head.appendChild(layerStyle);
    }
    layerStyle.textContent = `
      html {
        background: #060B19 !important;
        background-image:
          radial-gradient(circle at 15% 18%, rgba(16, 185, 129, 0.16), transparent 40%),
          radial-gradient(circle at 85% 14%, rgba(6, 182, 212, 0.16), transparent 42%),
          radial-gradient(circle at 52% 86%, rgba(59, 130, 246, 0.12), transparent 46%) !important;
        background-size: 140% 140% !important;
        background-attachment: fixed !important;
      }
      body, #root, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] { background: transparent !important; }
      #root { position: relative !important; z-index: 1 !important; }
      [data-testid="stSidebar"] { position: relative !important; z-index: 2 !important; }
    `;

    const CANVAS_ID = "schemamedic-constellation-canvas";
    if (doc.getElementById(CANVAS_ID)) return;

    const canvas = doc.createElement("canvas");
    canvas.id = CANVAS_ID;
    Object.assign(canvas.style, {
      position: "fixed",
      inset: "0",
      width: "100vw",
      height: "100vh",
      pointerEvents: "none",
      zIndex: "0"
    });
    doc.body.prepend(canvas);

    const ctx = canvas.getContext("2d");
    let width = canvas.width = win.innerWidth;
    let height = canvas.height = win.innerHeight;
    const mouse = { x: -9999, y: -9999, active: false };

    win.addEventListener("resize", () => {
      width = canvas.width = win.innerWidth;
      height = canvas.height = win.innerHeight;
    });
    win.addEventListener("mousemove", (e) => {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      mouse.active = true;
    });
    win.addEventListener("mouseleave", () => { mouse.active = false; });

    const particles = Array.from({ length: 65 }, (_, i) => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 0.55,
      vy: (Math.random() - 0.5) * 0.55,
      r: 1.4 + Math.random() * 1.8,
      color: i % 2 === 0 ? "16, 185, 129" : "34, 211, 238"
    }));

    function draw() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (mouse.active) {
        const grad = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, 220);
        grad.addColorStop(0, "rgba(16, 185, 129, 0.14)");
        grad.addColorStop(0.5, "rgba(34, 211, 238, 0.06)");
        grad.addColorStop(1, "rgba(6, 11, 25, 0)");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        if (mouse.active) {
          const dx = mouse.x - p.x;
          const dy = mouse.y - p.y;
          const dist = Math.hypot(dx, dy);
          if (dist < 170 && dist > 1) {
            p.x += dx * 0.012;
            p.y += dy * 0.012;
          }
        }
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < 0 || p.x > width) p.vx *= -1;
        if (p.y < 0 || p.y > height) p.vy *= -1;

        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${p.color}, 0.78)`;
        ctx.fill();

        for (let j = i + 1; j < particles.length; j++) {
          const q = particles[j];
          const d = Math.hypot(p.x - q.x, p.y - q.y);
          if (d < 125) {
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(q.x, q.y);
            ctx.strokeStyle = `rgba(34, 211, 238, ${(1 - d / 125) * 0.22})`;
            ctx.lineWidth = 0.85;
            ctx.stroke();
          }
        }
        if (mouse.active) {
          const md = Math.hypot(p.x - mouse.x, p.y - mouse.y);
          if (md < 165) {
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(mouse.x, mouse.y);
            ctx.strokeStyle = `rgba(16, 185, 129, ${(1 - md / 165) * 0.42})`;
            ctx.lineWidth = 1.0;
            ctx.stroke();
          }
        }
      }
      win.requestAnimationFrame(draw);
    }
    draw();
  } catch (err) {}
})();
</script>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
st.iframe(PARTICLE_CANVAS_JS, height=1)

st.markdown(
    """
    <div class="hero-banner">
      <h1 class="hero-title">🩺 SchemaMedic — Self-Healing Data Agent</h1>
      <p class="hero-sub">Autonomous Reflexion pipeline: writes Pandas cleaning scripts, validates every row in a sandbox, and learns from failures until 100% pass.</p>
      <div class="pill-row">
        <span class="glow-pill">Reflexion Architecture</span>
        <span class="glow-pill">Pydantic v2</span>
        <span class="glow-pill">Gemini Flash</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

sample_files = sorted(Path("sample_data").glob("*.csv"))
with st.sidebar:
    st.header("Pipeline Controls")
    selected_sample = st.selectbox("Sample Vendor CSV", sample_files, format_func=lambda p: p.name)
    uploaded_file = st.file_uploader("Upload Messy CSV (drag & drop)", type=["csv"])
    max_retries = st.slider("Max Reflexion Attempts", min_value=3, max_value=5, value=5)
    with st.expander("Target Schema (OrderRecord)"):
        st.code(get_schema_description(), language="text")

source_name = uploaded_file.name if uploaded_file is not None else selected_sample.name
try:
    raw_df = pd.read_csv(uploaded_file if uploaded_file is not None else selected_sample)
except Exception as exc:
    st.error(f"Failed to read CSV `{source_name}`: {exc}")
    st.stop()

st.subheader(f"Interactive Raw Data Playground — `{source_name}`")
st.caption("Edit cells, add/remove rows, or intentionally inject dirty values below before running the agent.")
edited_df = st.data_editor(raw_df, width="stretch", num_rows="dynamic", key=f"editor_{source_name}")

run_clicked = st.button("Run SchemaMedic Agent", type="primary", width="stretch")

if run_clicked:
    with st.status("Running Reflexion Self-Healing Loop...", expanded=True) as status_box:
        st.write("Inspecting input rows and generating `clean_data(df)` via Actor...")
        try:
            result = run_reflexion_pipeline(edited_df.copy(), max_retries=max_retries)
            for item in result["history"]:
                icon = "✅" if item["passed"] else "🛠️"
                st.write(f"{icon} **Attempt {item['attempt']}** — `{item['pass_rate']:.1f}%` ({item['valid_rows']}/{item['total_rows']} valid)")
            st.session_state["medic_run"] = {"result": result, "input_df": edited_df.copy()}
            if result["success"]:
                status_box.update(label=f"Converged to 100% pass in {result['attempts_used']} attempt(s)!", state="complete", expanded=False)
            else:
                status_box.update(label=f"Completed {result['attempts_used']} attempt(s) at {result['final_pass_rate']:.1f}% pass rate.", state="error", expanded=True)
        except Exception as exc:
            status_box.update(label="Agent execution failed.", state="error", expanded=True)
            st.error(f"Error: {exc}")

run_state = st.session_state.get("medic_run")
if run_state:
    res = run_state["result"]
    retries_used = max(res["attempts_used"] - 1, 0)
    rows_cleaned = len(res["cleaned_df"]) if res["cleaned_df"] is not None else 0

    st.markdown("### Pipeline Telemetry")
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
            st.dataframe(run_state["input_df"], width="stretch")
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
                file_name="cleaned_orders.csv",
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
