"""Data tab — heat table, CSV upload, export."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import io
import pandas as pd
import streamlit as st
from bof_gui.theme import C

COLS = [
    ("procMoment",  "t s"),
    ("cumO2",       "O₂ NM³"),
    ("lanceHt",     "lance"),
    ("pcrActual",   "PCR"),
    ("relPCRsm",    "relPCR"),
    ("dCdt",        "dC/dt"),
    ("cBath",       "%C"),
    ("feoPct",      "%FeO"),
    ("basicity",    "V"),
    ("slagWt",      "slag kg"),
]


def render(state) -> None:
    heat = state.heat
    idx  = state.idx

    # ── toolbar ───────────────────────────────────────────────────────────
    bar_l, bar_r1, bar_r2 = st.columns([4, 1, 1])
    with bar_l:
        st.markdown(
            '<h2 style="margin:0;line-height:2.2rem">Heat log &amp; computed results</h2>',
            unsafe_allow_html=True,
        )

    # ── Load CSV ──────────────────────────────────────────────────────────
    with st.expander("📂  Load heat CSV", expanded=False):
        uploaded = st.file_uploader(
            "Drop a measured heat CSV (same format as the plant data-collection template)",
            type=["csv"],
            key="heat_csv_uploader",
        )
        if uploaded is not None:
            try:
                import bof_control_model as m
                df = m.load_csv(uploaded)
                heat.load_inputs(df, name=uploaded.name)
                state.idx = 0
                st.success(f"Loaded {uploaded.name} — {heat.n} rows computed.")
                st.rerun()
            except Exception as e:
                st.error(f"Load failed: {e}")

    # ── Build display dataframe ───────────────────────────────────────────
    step = max(1, heat.n // 260)
    rows = []
    highlight_row = None
    nearest = (idx // step) * step

    for i in range(0, heat.n, step):
        row = {}
        for key, lab in COLS:
            v = float(heat.col[key][i])
            row[lab] = f"{v:.3g}" if abs(v) < 1000 else f"{v:.0f}"
        rows.append(row)
        if i == nearest:
            highlight_row = len(rows) - 1

    df_display = pd.DataFrame(rows)

    st.markdown(
        f'<div style="color:var(--ink-faint);font-size:0.78rem;margin:0.4rem 0 0.6rem">'
        f'{heat.name}: {heat.n} rows · showing every {step} s · '
        f'highlighted row = current playback position (row {highlight_row})</div>',
        unsafe_allow_html=True,
    )

    # Style the dataframe — highlight cursor row
    def _style(df):
        styles = [[""] * len(df.columns)] * len(df)
        styles_list = [[""] * len(df.columns) for _ in range(len(df))]
        if highlight_row is not None and highlight_row < len(df):
            styles_list[highlight_row] = [
                f"background-color:{C.hot_soft};color:{C.ink}"
            ] * len(df.columns)
        return pd.DataFrame(styles_list, index=df.index, columns=df.columns)

    st.dataframe(
        df_display.style.apply(_style, axis=None),
        use_container_width=True,
        height=480,
    )

    # ── Export ────────────────────────────────────────────────────────────
    try:
        import bof_control_model as m
        buf = io.StringIO()
        m.export_results(heat.series, heat.risk, buf)
        csv_bytes = buf.getvalue().encode()
        st.download_button(
            label="⬇  Export full results CSV",
            data=csv_bytes,
            file_name=f"bof_results_{heat.name}.csv",
            mime="text/csv",
            key="btn_export",
        )
    except Exception as e:
        st.warning(f"Export not available: {e}")
