"""
Streamlit UI for the Reel Reach Simulator.

Run with:
    streamlit run app.py

Drag in a demo video, configure the run, and watch the simulation cascade
through audience waves live, then read the prediction.
"""

import os
import tempfile

import streamlit as st

import config
from llm_client import LLMClient
from personas import build_population, SEGMENTS
from algorithm import run_simulation, PROMOTION_THRESHOLD
from report import build_report
from main import VIDEO_SUMMARY_PROMPT


st.set_page_config(page_title="Reel Reach Simulator", page_icon="📈", layout="wide")

# ---------- styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;500;600&display=swap');

:root {
  --indigo: #2d2a6e;
  --indigo-soft: #5b57b0;
  --coral: #ff6b5e;
  --ink: #1a1a2e;
  --mist: #f5f4fb;
  --line: #e3e1f0;
}
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.block-container { padding-top: 2.2rem; max-width: 1200px; }

.rr-title {
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 700; font-size: 2.6rem; line-height: 1.05;
  color: var(--indigo); letter-spacing: -0.02em; margin-bottom: .2rem;
}
.rr-sub { color: #6b6a85; font-size: 1.02rem; margin-bottom: 1.5rem; }

.metric-num {
  font-family: 'IBM Plex Mono', monospace; font-weight: 600;
  font-size: 1.9rem; color: var(--indigo);
}
.metric-label { color:#8482a0; font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; }

.wave-card {
  border: 1px solid var(--line); border-left: 4px solid var(--indigo-soft);
  border-radius: 10px; padding: .9rem 1.1rem; margin-bottom: .6rem;
  background: #fff;
}
.wave-card.promoted { border-left-color: var(--coral); }
.wave-card.stalled { border-left-color: #c9c7da; opacity:.85; }
.wave-head { font-family:'Space Grotesk'; font-weight:600; color:var(--ink); }
.wave-segs { color:#6b6a85; font-size:.9rem; }
.tag {
  display:inline-block; font-family:'IBM Plex Mono',monospace; font-size:.72rem;
  padding:.12rem .5rem; border-radius:20px; margin:.1rem .2rem 0 0;
}
.tag-promo { background:#fff0ee; color:var(--coral); }
.tag-stall { background:#efeef6; color:#8482a0; }
.verdict-box {
  border-radius:12px; padding:1.1rem 1.3rem; margin:.4rem 0 1.2rem;
  background: linear-gradient(135deg, var(--indigo) 0%, var(--indigo-soft) 100%);
  color:#fff; font-family:'Space Grotesk'; font-weight:500; font-size:1.15rem;
}
.persona-line { font-family:'IBM Plex Mono',monospace; font-size:.82rem; color:#4a4960; }
.stButton>button {
  background: var(--indigo); color:#fff; border:none; border-radius:8px;
  font-weight:600; padding:.55rem 1.4rem;
}
.stButton>button:hover { background: var(--indigo-soft); color:#fff; }
</style>
""", unsafe_allow_html=True)

# ---------- header ----------
st.markdown('<div class="rr-title">Reel Reach Simulator</div>', unsafe_allow_html=True)
st.markdown('<div class="rr-sub">Show your product demo to a synthetic audience and '
            'watch a simulated feed algorithm decide how far it spreads.</div>',
            unsafe_allow_html=True)

# ---------- sidebar config ----------
with st.sidebar:
    st.header("Run setup")

    key_present = bool(config.GEMINI_API_KEY)
    if key_present:
        st.success("Gemini API key loaded")
    else:
        st.warning("No key in .env — paste one below")
    manual_key = st.text_input("Gemini API key", type="password",
                               help="Free key from aistudio.google.com",
                               value="")

    per_segment = st.slider("Personas per segment", 2, 8, 4,
                            help="More personas = more API calls (watch free-tier limits)")

    seg_names = [s.name for s in SEGMENTS]
    in_target_default = [s.name for s in SEGMENTS if s.in_target][:1]
    seed = st.multiselect("Seed audience (initial reach)", seg_names,
                          default=in_target_default,
                          help="Where the algorithm first shows the video")

    st.caption(f"Promotion threshold: {PROMOTION_THRESHOLD} avg score per wave")

# ---------- main: upload ----------
uploaded = st.file_uploader("Upload your product demo video",
                            type=["mp4", "mov", "m4v", "webm"])

col_a, col_b = st.columns([1, 2])
if uploaded:
    with col_a:
        st.video(uploaded)

run = st.button("Run simulation", disabled=not uploaded)

# ---------- run ----------
if run and uploaded:
    api_key = manual_key.strip() or config.GEMINI_API_KEY
    if not api_key:
        st.error("Add a Gemini API key in the sidebar to run.")
        st.stop()
    config.GEMINI_API_KEY = api_key  # let LLMClient pick it up

    if not seed:
        st.error("Pick at least one seed audience segment in the sidebar.")
        st.stop()

    # save upload to a temp file Gemini can read
    suffix = os.path.splitext(uploaded.name)[1] or ".mp4"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.getbuffer())
        video_path = tmp.name

    try:
        llm = LLMClient()
    except RuntimeError as e:
        st.error(str(e))
        st.stop()

    # 1. analyze video
    with st.status("Watching the video with Gemini…", expanded=True) as status:
        try:
            summary = llm.analyze_video(video_path, VIDEO_SUMMARY_PROMPT)
        except Exception as e:
            status.update(label="Video analysis failed", state="error")
            st.error(f"Could not analyze the video: {e}")
            st.stop()
        status.update(label="Video analyzed", state="complete")
    with st.expander("What the model saw", expanded=False):
        st.write(summary)

    # 2. population
    population = build_population(per_segment=per_segment)
    st.caption(f"{len(population)} personas across {len(SEGMENTS)} segments")

    # 3. run with live updates
    st.subheader("Propagation")
    wave_area = st.container()
    wave_blocks = {}

    def on_event(kind, payload):
        if kind == "wave_start":
            w = payload["wave"]
            block = wave_area.empty()
            wave_blocks[w] = block
            segs = ", ".join(payload["segments"])
            block.markdown(
                f'<div class="wave-card"><div class="wave-head">Wave {w}</div>'
                f'<div class="wave-segs">Showing to: {segs}</div>'
                f'<div class="persona-line">…simulating reactions…</div></div>',
                unsafe_allow_html=True)
        elif kind == "wave_end":
            w = payload["wave"]
            promoted = payload["promoted"]
            cls = "promoted" if promoted else "stalled"
            tag = ('<span class="tag tag-promo">PROMOTED →</span>' if promoted
                   else '<span class="tag tag-stall">STALLED</span>')
            wave_blocks[w].markdown(
                f'<div class="wave-card {cls}"><div class="wave-head">Wave {w} '
                f'&nbsp;·&nbsp; avg score {payload["avg"]:.2f}</div>{tag}</div>',
                unsafe_allow_html=True)

    with st.spinner("Running waves… this calls the API once per persona"):
        waves = run_simulation(llm, population, summary,
                               seed_segments=seed, on_event=on_event)

    # 4. report
    all_eng = [e for w in waves for e in w.engagements]
    reached = len(all_eng)
    likes = sum(e.liked for e in all_eng)
    comments = sum(e.commented for e in all_eng)
    shares = sum(e.shared for e in all_eng)
    follows = sum(e.followed for e in all_eng)
    promoted_waves = sum(1 for w in waves if w.promoted)

    verdicts = {
        0: "LOW — stalls quickly; unlikely to be pushed by the algorithm.",
        1: "LOW–MODERATE — engages the core but struggles to break out.",
        2: "MODERATE — gets traction, reaches adjacent audiences.",
    }
    verdict = verdicts.get(promoted_waves, "HIGH — likely to spread well beyond the seed audience.")
    st.markdown(f'<div class="verdict-box">{verdict}</div>', unsafe_allow_html=True)

    cols = st.columns(5)
    for c, (label, val) in zip(cols, [
        ("Reached", f"{reached}/{len(population)}"), ("Likes", likes),
        ("Comments", comments), ("Shares", shares), ("Follows", follows)]):
        c.markdown(f'<div class="metric-num">{val}</div>'
                   f'<div class="metric-label">{label}</div>', unsafe_allow_html=True)

    # per-segment chart
    st.subheader("Engagement by segment")
    from collections import defaultdict
    seg_scores = defaultdict(list)
    for e in all_eng:
        seg_scores[e.segment].append(e.score())
    chart_data = {seg: sum(v) / len(v) for seg, v in seg_scores.items()}
    st.bar_chart(chart_data)

    # sample comments
    sample = [e.comment for e in all_eng if e.commented and e.comment][:6]
    if sample:
        st.subheader("What personas commented")
        for c in sample:
            st.markdown(f"> {c}")

    # downloadable report
    report_text = build_report(waves, len(population))
    st.download_button("Download full report (.txt)",
                       data=summary + "\n\n" + report_text,
                       file_name="prediction_report.txt")

    os.unlink(video_path)
