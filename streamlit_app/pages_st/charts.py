"""Charts tab — six engineering figures in a 2-column grid."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st
from bof_gui.theme import C
from bof_gui.charts import CHART_SPECS, BlitChart


# colour → label legends for each figure
LEGENDS = {
    "c6":  [(C.t_relpcr, "Rel-PCR (sm.)"), (C.t_lance, "Lance ÷300"),
            (C.t_gas, "Waste-gas ÷1000"), (C.t_pcr, "Actual PCR ÷15")],
    "c7":  [(C.t_relpcr, "dO_slag/dt (kg/s)"), (C.t_lime, "dC/dt (kg/s)"), (C.t_pcr, "%FeO")],
    "c8":  [(C.t_cao, "%CaO"), (C.t_sio2, "%SiO₂"), (C.t_feo, "%FeO"), (C.t_slag, "Slag wt (kg)")],
    "c9":  [(C.hot, "Basicity V")],
    "c10": [(C.t_si, "Silicon %"), (C.t_c, "Carbon %")],
    "cgas":[(C.t_pcr, "CO"), (C.t_si, "CO₂"), (C.t_lime, "O₂")],
}
TITLES = {
    "c6":  ("Fig. 6 — PCR, Rel-PCR, Waste-gas & Lance height", "vs oxygen moment"),
    "c7":  ("Fig. 7 — dO_slag/dt, dC/dt & FeO level",          "left: kg/s · right: wt %"),
    "c8":  ("Fig. 8 — Slag composition & weight",               "left: wt % · right: kg"),
    "c9":  ("Fig. 9 — Basicity of slag",                        "CaO / SiO₂"),
    "c10": ("Fig. 10 — Carbon & Silicon in bath",               "wt %"),
    "cgas":("Waste-gas analysis — measured input",              "%"),
}
ORDER = ["c6", "c7", "c8", "c9", "c10", "cgas"]


def _make_fig(key: str, heat, idx: int, blow_target) -> plt.Figure:
    """Build a standalone matplotlib figure matching the desktop BlitChart."""
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    fig.patch.set_facecolor(C.panel)
    ax.set_facecolor(C.inset)

    # Use a temporary BlitChart-like container
    class _Ch:
        def __init__(self):
            self.heat = heat
            self.ax   = ax
            self.ax2  = None
            self.target_x = blow_target
        def twin(self):
            self.ax2 = ax.twinx()
            for s in self.ax2.spines.values():
                s.set_color(C.line)
            self.ax2.tick_params(colors=C.ink_faint, labelsize=8.5)
            self.ax2.grid(False)
            return self.ax2

    ch = _Ch()
    CHART_SPECS[key](ch)

    for spine in ax.spines.values():
        spine.set_color(C.line)
    ax.tick_params(colors=C.ink_faint, labelsize=8.5)
    ax.grid(True, color=C.line, linewidth=0.5, alpha=0.5)

    # blow target line
    if blow_target is not None:
        ax.axvline(blow_target, color=C.t_slag, lw=1.3, ls=(0, (5, 3)), alpha=0.9, zorder=6)

    # playback cursor
    ax.axvline(heat.cum_at(idx), color=C.hot, lw=1.5, alpha=0.95, zorder=10)

    fig.subplots_adjust(left=0.13, right=0.88 if ch.ax2 else 0.965,
                        top=0.93, bottom=0.16)
    return fig


def _legend_html(key: str) -> str:
    chips = "".join(
        f'<span class="legend-chip" style="color:{c}"><span class="legend-dot" style="background:{c}"></span>{t}</span>'
        for c, t in LEGENDS[key]
    )
    return f'<div class="legend-row">{chips}</div>'


def render(state) -> None:
    heat        = state.heat
    idx         = state.idx
    blow_target = state.blow_target

    st.markdown("""<div style="margin-bottom:0.5rem;color:var(--ink-dim);font-size:0.8rem">
    Six engineering figures. Orange cursor = current playback position.
    Dashed line = blow target (set on Charge tab).
    </div>""", unsafe_allow_html=True)

    pairs = [(ORDER[i], ORDER[i+1]) for i in range(0, len(ORDER)-1, 2)]
    for left_key, right_key in pairs:
        col_l, col_r = st.columns(2, gap="medium")
        for col, key in [(col_l, left_key), (col_r, right_key)]:
            title, note = TITLES[key]
            with col:
                st.markdown(f"""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">{title}</span>
    <span class="bof-card-note">{note}</span>
  </div>
  <div class="bof-card-body" style="padding:0.4rem 0.9rem 0.5rem">""",
                            unsafe_allow_html=True)
                try:
                    fig = _make_fig(key, heat, idx, blow_target)
                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)
                except Exception as e:
                    st.error(f"Chart error ({key}): {e}")
                st.markdown(_legend_html(key), unsafe_allow_html=True)
                st.markdown("</div></div>", unsafe_allow_html=True)
