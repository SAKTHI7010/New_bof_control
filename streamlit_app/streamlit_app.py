"""
BOF Control Suite — Streamlit web app.

Layout mirrors the Tkinter desktop console exactly:
  header  |  sidebar nav  |  content panel
  status bar (bottom)

The bof_control_model engine is reused unchanged.
Session state holds Heat + Charge objects and the current index (idx).
"""
from __future__ import annotations

import sys
import os

# Make the parent of this file's parent importable (bof_control_model lives there)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st

# ── page config must be FIRST Streamlit call ──────────────────────────────────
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

# ── navigation ────────────────────────────────────────────────────────────────
NAV = [
    ("Overview",   "overview"),
    ("Charge",     "charge"),
    ("Charts",     "charts"),
    ("Dry blow",   "dry_blow"),
    ("Model",      "model"),
    ("Data",       "data"),
    ("Help",       "help"),
    ("Validation", "validation"),
]

with st.sidebar:
    st.markdown("<p>CONSOLE</p>", unsafe_allow_html=True)
    page = st.radio(
        label="",
        options=[n[0] for n in NAV],
        label_visibility="collapsed",
        key="nav_page",
    )
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<div style='padding:0.5rem 1rem;color:var(--ink-faint);font-size:0.7rem;"
        f"font-family:monospace'>engine {ENGINE_VERSION}<br>app {APP_VERSION}</div>",
        unsafe_allow_html=True,
    )

# ── shared state ──────────────────────────────────────────────────────────────
state = get_state()
heat  = state.heat
idx   = state.idx

# ── header ────────────────────────────────────────────────────────────────────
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

# ── scrubber (transport) ──────────────────────────────────────────────────────
scol1, scol2 = st.columns([6, 1])
with scol1:
    new_idx = st.slider(
        "▶  Playback position",
        min_value=0,
        max_value=heat.n - 1,
        value=state.idx,
        key="scrub_slider",
        help="Drag to scrub through the heat. Arrow keys step one second.",
        label_visibility="visible",
    )
    if new_idx != state.idx:
        state.idx = new_idx
        st.rerun()
with scol2:
    if st.button("⟳  Reset", key="btn_reset"):
        state.idx = 0
        st.rerun()

# ── render the active panel ───────────────────────────────────────────────────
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

# ── status bar ───────────────────────────────────────────────────────────────
st.markdown(
    f"""<div class="status-bar">
  <span>Heat {heat.name} · {heat.n} s · engine {ENGINE_VERSION} · app {APP_VERSION}</span>
  <span>Drag slider → scrub &nbsp;·&nbsp; Reset button → restart</span>
</div>""",
    unsafe_allow_html=True,
)
