"""
BOF Control Suite — Streamlit web app (enhanced).

Changes from v1:
- Auto-play transport with Play/Pause, Step, Reset, and Speed selector
- Page icons in sidebar navigation
- Colorful themed cards per page
"""
from __future__ import annotations

import sys
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st

st.set_page_config(
    page_title="BOF Control Suite — Converter Console",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

from style import inject_css  # noqa: E402
inject_css()

from engine_state import get_state  # noqa: E402

try:
    from bof_control_model import __version__ as ENGINE_VERSION
except Exception:
    ENGINE_VERSION = "?"
APP_VERSION = "1.0.0"

# ── Speed table ───────────────────────────────────────────────────────────────
SPEED_STEPS = {"20x": 1, "50x": 3, "120x": 8, "300x": 20, "Max": 40}

# ── Playback session state defaults ───────────────────────────────────────────
if "playing" not in st.session_state:
    st.session_state["playing"] = False
if "play_speed" not in st.session_state:
    st.session_state["play_speed"] = "50x"
if "scrub_slider" not in st.session_state:
    st.session_state["scrub_slider"] = 0

# ── Navigation with icons ─────────────────────────────────────────────────────
NAV = [
    ("👁️  Overview",   "overview"),
    ("⚖️  Charge",     "charge"),
    ("📈  Charts",     "charts"),
    ("🚨  Dry blow",   "dry_blow"),
    ("🔧  Model",      "model"),
    ("📂  Data",       "data"),
    ("📖  Help",       "help"),
    ("✅  Validation", "validation"),
]

with st.sidebar:
    st.markdown("<p style='padding:1rem 1rem 0.4rem;color:#5F7789;font-size:0.7rem;font-weight:700;letter-spacing:0.08em'>CONSOLE</p>", unsafe_allow_html=True)
    page = st.radio(
        label="",
        options=[n[0] for n in NAV],
        label_visibility="collapsed",
        key="nav_page",
    )
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<div style='padding:0.5rem 1rem;color:#5F7789;font-size:0.7rem;font-family:monospace'>"
        f"engine {ENGINE_VERSION}<br>app {APP_VERSION}</div>",
        unsafe_allow_html=True,
    )

# ── Shared state ──────────────────────────────────────────────────────────────
state = get_state()
heat  = state.heat
idx   = state.idx

# ── Header ────────────────────────────────────────────────────────────────────
lvl       = int(heat.lvl[idx])
lvl_name  = ("STABLE", "WATCH", "RISK")[lvl]
lvl_class = ("stable", "watch", "risk")[lvl]
lvl_dot_c = ("#33D69A", "#FFC24B", "#FF5252")[lvl]
t_sec     = float(heat.col["procMoment"][idx])
cum       = heat.cum_at(idx)
phase_si  = float(heat.col["siBath"][idx])
frac      = idx / max(1, heat.n - 1)
phase     = "Si-blow" if phase_si > 0.03 else ("End-blow" if frac > 0.88 else "Main-blow")

o2_tgt_str = ""
if state.blow_target is not None:
    o2_tgt_str = f" / {state.blow_target:,.0f} NM³"

st.markdown(f"""
<div class="bof-header">
  <div style="display:flex;align-items:center;gap:0.75rem">
    <div class="bof-logo-box">
      <div class="bof-logo-main">EXTRACTMET</div>
      <div class="bof-logo-sub">PRIVATE  LIMITED</div>
    </div>
    <div>
      <div class="bof-title">BOF Control Suite</div>
      <div class="bof-subtitle">Integrated static + dynamic converter control</div>
    </div>
  </div>
  <div style="display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap">
    <span class="pill pill-{lvl_class}">
      <span class="pill-dot" style="background:{lvl_dot_c}"></span>
      {lvl_name} · {phase}
    </span>
    <span class="clockbox">
      <span class="t">t {int(t_sec)//60:02d}:{int(t_sec)%60:02d}</span>
      <span class="o2">O₂ {cum:,.0f}{o2_tgt_str} NM³</span>
    </span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Transport controls ────────────────────────────────────────────────────────
ctrl_col, slider_col = st.columns([3, 7])

with ctrl_col:
    btn_cols = st.columns(5)
    with btn_cols[0]:
        if st.button("⟳", key="btn_reset_transport", help="Reset to start"):
            state.idx = 0
            st.session_state["scrub_slider"] = 0
            st.session_state["playing"] = False
            st.rerun()
    with btn_cols[1]:
        if st.button("◀", key="btn_step_back", help="Step back 1 second"):
            state.idx = max(0, state.idx - 1)
            st.session_state["scrub_slider"] = state.idx
            st.session_state["playing"] = False
            st.rerun()
    with btn_cols[2]:
        play_label = "⏸" if st.session_state["playing"] else "▶"
        play_help  = "Pause auto-play" if st.session_state["playing"] else "Auto-play heat"
        if st.button(play_label, key="btn_play_pause", help=play_help, type="primary"):
            st.session_state["playing"] = not st.session_state["playing"]
            st.rerun()
    with btn_cols[3]:
        if st.button("▶", key="btn_step_fwd", help="Step forward 1 second"):
            state.idx = min(heat.n - 1, state.idx + 1)
            st.session_state["scrub_slider"] = state.idx
            st.session_state["playing"] = False
            st.rerun()
    with btn_cols[4]:
        st.session_state["play_speed"] = st.selectbox(
            "Speed",
            options=list(SPEED_STEPS.keys()),
            index=1,
            key="speed_select",
            label_visibility="collapsed",
            help="Playback speed multiplier",
        )

with slider_col:
    progress_pct = int(idx / max(1, heat.n - 1) * 100)
    
    def on_slider_change():
        state.idx = st.session_state["scrub_slider"]
        st.session_state["playing"] = False
        
    st.slider(
        f"Position — {progress_pct}% · {idx}/{heat.n-1}s",
        min_value=0,
        max_value=heat.n - 1,
        key="scrub_slider",
        on_change=on_slider_change,
        help="Drag to jump to any second in the heat",
    )

# ── Render the active panel ───────────────────────────────────────────────────
page_key = dict(NAV)[page]

if page_key == "overview":
    from pages_st.overview import render
elif page_key == "charge":
    from pages_st.charge import render
elif page_key == "charts":
    from pages_st.charts import render
elif page_key == "dry_blow":
    from pages_st.dry_blow import render
elif page_key == "model":
    from pages_st.model import render
elif page_key == "data":
    from pages_st.data import render
elif page_key == "help":
    from pages_st.help import render
elif page_key == "validation":
    from pages_st.validation import render

render(state)  # type: ignore[possibly-undefined]

# ── Status bar ────────────────────────────────────────────────────────────────
play_status = "⏵ Playing" if st.session_state["playing"] else "⏸ Paused"
st.markdown(
    f"""<div class="status-bar">
  <span>🔥 Heat {heat.name} · {heat.n} s · engine {ENGINE_VERSION} · app {APP_VERSION}</span>
  <span>{play_status} · {st.session_state['play_speed']} · pos {idx}/{heat.n-1}</span>
</div>""",
    unsafe_allow_html=True,
)

# ── Auto-play loop ────────────────────────────────────────────────────────────
# This runs AFTER the page is fully rendered, ensuring each frame is drawn
# before advancing to the next one.
if st.session_state["playing"]:
    step = SPEED_STEPS.get(st.session_state["play_speed"], 3)
    if state.idx < heat.n - 1:
        state.idx = min(heat.n - 1, state.idx + step)
        st.session_state["scrub_slider"] = state.idx
        time.sleep(0.05)   # ~20 fps; keep rerun cadence smooth
        st.rerun()
    else:
        # Reached end — stop auto-play
        st.session_state["playing"] = False
        st.rerun()
