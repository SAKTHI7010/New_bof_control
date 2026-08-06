"""Charge (static model) tab — inputs, computed outputs, turndown chemistry, charge balance."""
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


def _section(title: str) -> None:
    st.markdown(f'<div class="section-label">{title}</div>', unsafe_allow_html=True)


def _out_row(label: str, model_val: str, actual_val: str, unit: str) -> str:
    return f"""
<div class="output-row">
  <span class="output-label">{label}</span>
  <span class="output-model">{model_val}</span>
  <span class="output-actual">{actual_val}</span>
  <span class="output-unit">{unit}</span>
</div>"""


def _draw_balance(balance: dict, width: int = 600) -> plt.Figure:
    b = balance
    if not b:
        return None  # type: ignore[return-value]
    tin  = b["totals"]["in"]
    tout = b["totals"]["out"]
    mx   = max(tin, tout) or 1
    fig, ax = plt.subplots(figsize=(6, 1.0))
    fig.patch.set_facecolor(C.panel)
    ax.set_facecolor(C.panel)
    # IN bar
    in_parts  = list(b["input"].values())
    in_cols   = [C.hot, C.hot2, C.t_gas, C.t_lime, C.t_sio2, C.t_cao]
    out_parts = list(b["output"].values())
    out_cols  = [C.t_si, C.t_feo, C.t_slag]
    def stacked(y, parts, colours):
        acc = 0.0
        for val, col in zip(parts, colours):
            w = val / mx
            ax.barh(y, w, left=acc, color=col, height=0.35, linewidth=0)
            acc += w
        ax.text(acc + 0.01, y, f"{sum(parts):.1f} t",
                va="center", ha="left", color=C.ink, fontsize=7,
                fontfamily="monospace")
    stacked(0.75, in_parts,  in_cols)
    stacked(0.25, out_parts, out_cols)
    ax.text(-0.01, 0.75, "IN",  ha="right", va="center", color=C.ink_faint, fontsize=6)
    ax.text(-0.01, 0.25, "OUT", ha="right", va="center", color=C.ink_faint, fontsize=6)
    ax.set_xlim(-0.08, 1.25)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.tight_layout(pad=0.2)
    return fig


def render(state) -> None:
    charge = state.charge
    inp    = charge.inp

    left, right = st.columns([1, 1], gap="medium")

    # ── LEFT: inputs ──────────────────────────────────────────────────────
    with left:
        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Charge inputs</span>
    <span class="bof-card-note">per heat</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)

        _section("HOT METAL")
        c1, c2 = st.columns(2)
        with c1:
            inp.hm_wt  = st.number_input("Weight (t)",  value=float(inp.hm_wt),  key="hm_wt",  format="%.2f")
            inp.hm_C   = st.number_input("C (%)",       value=float(inp.hm_C),   key="hm_C",   format="%.3f")
            inp.hm_Mn  = st.number_input("Mn (%)",      value=float(inp.hm_Mn),  key="hm_Mn",  format="%.3f")
            inp.hm_S   = st.number_input("S (%)",       value=float(inp.hm_S),   key="hm_S",   format="%.4f")
        with c2:
            inp.hm_T   = st.number_input("Temp (°C)",   value=float(inp.hm_T),   key="hm_T",   format="%.0f")
            inp.hm_Si  = st.number_input("Si (%)",      value=float(inp.hm_Si),  key="hm_Si",  format="%.3f")
            inp.hm_P   = st.number_input("P (%)",       value=float(inp.hm_P),   key="hm_P",   format="%.4f")

        _section("ADDITIONS")
        c3, c4 = st.columns(2)
        with c3:
            inp.scrap     = st.number_input("Scrap (t)",       value=float(inp.scrap),     key="scrap",     format="%.2f")
            inp.ore       = st.number_input("Ore (t)",         value=float(inp.ore),        key="ore",       format="%.2f")
            inp.rdolo     = st.number_input("Raw dolomite (t)",value=float(inp.rdolo),      key="rdolo",     format="%.2f")
        with c4:
            inp.dri       = st.number_input("DRI (t)",         value=float(inp.dri),        key="dri",       format="%.2f")
            inp.millscale = st.number_input("Mill scale (t)",  value=float(inp.millscale),  key="millscale", format="%.2f")

        _section("TARGETS")
        c5, c6 = st.columns(2)
        with c5:
            inp.tgt_C    = st.number_input("Steel C (%)",    value=float(inp.tgt_C),    key="tgt_C",    format="%.4f")
            inp.slag_B   = st.number_input("Basicity V",     value=float(inp.slag_B),   key="slag_B",   format="%.2f")
            inp.slag_MgO = st.number_input("Slag MgO (%)",  value=float(inp.slag_MgO),  key="slag_MgO", format="%.1f")
        with c6:
            inp.tgt_T    = st.number_input("Turndown T (°C)", value=float(inp.tgt_T),   key="tgt_T",    format="%.0f")
            inp.slag_FeO = st.number_input("Slag FeO (%)",  value=float(inp.slag_FeO),  key="slag_FeO", format="%.1f")
            inp.conv_life= st.number_input("Converter life (heats)", value=float(inp.conv_life), key="conv_life", format="%.0f")

        st.markdown("</div></div>", unsafe_allow_html=True)

        bc1, bc2, _ = st.columns([2, 2, 3])
        with bc1:
            do_calc = st.button("✓  Calculate charge", type="primary", key="btn_calc")
        with bc2:
            do_reset = st.button("↩  Reference heat", key="btn_reset_charge")

        if do_reset:
            import bof_control_model as m
            charge.reset()
            inp = charge.inp
            st.rerun()
        if do_calc:
            charge.compute()
            st.rerun()

    # ── RIGHT: outputs ────────────────────────────────────────────────────
    with right:
        r = charge.result or {}
        a = charge.actual or {}

        fmt = {
            "vol_oxygen":       ("{:.0f}",  "NM³"),
            "wt_lime_t":        ("{:.2f}",  "t"),
            "wt_dolo_t":        ("{:.2f}",  "t"),
            "wt_steeltapped_t": ("{:.1f}",  "t"),
            "wt_slag_t":        ("{:.1f}",  "t"),
            "t_steel":          ("{:.0f}",  "°C"),
        }
        labels = {
            "vol_oxygen":       "Oxygen",
            "wt_lime_t":        "Lime",
            "wt_dolo_t":        "Dolomite",
            "wt_steeltapped_t": "Steel",
            "wt_slag_t":        "Slag",
            "t_steel":          "Turndown T",
        }

        rows_html = ""
        for key, (f, unit) in fmt.items():
            mv = f.format(r[key]) if r else "—"
            av = f.format(a[key]) if key in a else "—"
            rows_html += _out_row(labels[key], mv, av, unit)

        st.markdown(f"""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Charge requirement</span>
    <span class="bof-card-note">reference heat B289502</span>
  </div>
  <div class="bof-card-body">
    <div style="display:flex;gap:1rem;margin-bottom:0.3rem">
      <span style="flex:1;color:var(--ink-faint);font-size:0.72rem"></span>
      <span style="min-width:6rem;text-align:right;color:var(--ink-faint);font-size:0.72rem">model</span>
      <span style="min-width:5rem;text-align:right;color:var(--ink-faint);font-size:0.72rem">actual</span>
      <span style="min-width:3rem;font-size:0.72rem"></span>
    </div>
    {rows_html}
  </div>
</div>""", unsafe_allow_html=True)

        # Set blow target
        tgt_col1, tgt_col2 = st.columns([2, 3])
        with tgt_col1:
            if st.button("→  Set blow target", key="btn_set_target"):
                if r:
                    state.blow_target = r["vol_oxygen"]
                    st.success(f"Blow target set: {r['vol_oxygen']:.0f} NM³ — shown on charts")
        with tgt_col2:
            if state.blow_target is not None:
                st.markdown(
                    f'<div style="color:var(--ink-faint);font-size:0.8rem;padding-top:0.5rem">'
                    f'set: {state.blow_target:.0f} NM³ shown on charts</div>',
                    unsafe_allow_html=True,
                )

        # Predicted turndown chemistry
        st.markdown("""<div class="bof-card" style="margin-top:0.75rem">
  <div class="bof-card-header">
    <span class="bof-card-title">Predicted steel at turndown</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)
        td_cols = st.columns(4)
        for ci, (key, label) in enumerate([("C","C %"),("Mn","Mn %"),("P","P %"),("S","S %")]):
            with td_cols[ci]:
                val = f"{r[key]:.3f}" if r else "—"
                st.markdown(f"""<div class="turndown-cell">
  <div class="turndown-label">{label}</div>
  <div class="turndown-value">{val}</div>
</div>""", unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)

        # Charge balance bar
        st.markdown("""<div class="bof-card" style="margin-top:0.75rem">
  <div class="bof-card-header">
    <span class="bof-card-title">Charge balance</span>
    <span class="bof-card-note">input mass vs output mass (t)</span>
  </div>
  <div class="bof-card-body" style="padding:0.5rem 0.9rem">""", unsafe_allow_html=True)

        if charge.balance:
            fig_bal = _draw_balance(charge.balance)
            if fig_bal:
                st.pyplot(fig_bal, use_container_width=True)
                plt.close(fig_bal)
            cl = charge.balance["totals"]["closure"]
            cp = charge.balance["totals"]["closure_pct"]
            st.markdown(
                f'<div style="color:var(--ink-faint);font-size:0.78rem;margin-top:0.3rem">'
                f'closure {cl:+.2f} t  ({cp:+.2f} %)</div>',
                unsafe_allow_html=True,
            )
        st.markdown("</div></div>", unsafe_allow_html=True)
