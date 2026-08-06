"""Validation tab — live self-test of reference heat B289502."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st
import bof_control_model as m
from bof_gui.theme import C


def _run_checks(heat) -> list[tuple]:
    st_ = m.run_static(m.static_defaults())
    se  = heat.series
    rk  = heat.risk
    a   = m.ACTUAL_B289502
    end = -1
    checks = [
        ("Static oxygen requirement",   st_["vol_oxygen"],                a["vol_oxygen"],                  "NM³", 1.0),
        ("Static lime",                 st_["wt_lime_t"],                  a["wt_lime_t"],                   "t",   0.02),
        ("Static calcined dolomite",    st_["wt_dolo_t"],                  a["wt_dolo_t"],                   "t",   0.02),
        ("Static steel tapped",         st_["wt_steeltapped_t"],           a["wt_steeltapped_t"],            "t",   0.5),
        ("Static turndown C",           st_["C"],                          0.068,                            "%",   0.01),
        ("Dynamic rows computed",       float(heat.n),                     903.0,                            "",    0.5),
        ("Dynamic final basicity",      float(se["basicity"].iloc[end]),   3.93,                             "",    0.05),
        ("Dynamic final %FeO",          float(se["feoPct"].iloc[end]),     31.85,                            "%",   1.0),
        ("Dynamic final %C",            float(se["cBath"].iloc[end]),      0.068,                            "%",   0.01),
        ("Detector Watch at",           heat.watch_cum() or 0,            2097.0,                            "NM³", 30.0),
        ("Detector Risk at",            heat.risk_cum()  or 0,            2870.0,                            "NM³", 40.0),
    ]
    results = []
    for name, got, exp, unit, tol in checks:
        ok = abs(got - exp) <= tol
        results.append((ok, name, got, exp, unit))
    return results


def render(state) -> None:
    heat = state.heat

    head_l, head_r = st.columns([4, 1])
    with head_l:
        st.markdown('<h2 style="margin:0">Model validation — reference heat B289502</h2>',
                    unsafe_allow_html=True)

    st.markdown('<div style="color:var(--ink-dim);font-size:0.8rem;margin:0.4rem 0 0.75rem">'
                'Runs both models live against the bundled reference heat and reports pass/fail '
                'at eleven known-good checkpoints.</div>', unsafe_allow_html=True)

    col1, _ = st.columns([2, 5])
    with col1:
        do_run = st.button("▶  Run self-test", type="primary", key="btn_run_validation")

    if "val_results" not in st.session_state or do_run:
        with st.spinner("Running self-test…"):
            st.session_state["val_results"] = _run_checks(heat)

    results = st.session_state.get("val_results", [])
    if not results:
        return

    npass = sum(1 for ok, *_ in results if ok)
    ntotal = len(results)
    badge_col = C.ok if npass == ntotal else C.warn
    with head_r:
        st.markdown(
            f'<div style="text-align:right;font-weight:700;font-size:1.0rem;'
            f'color:{badge_col};padding-top:0.3rem">{npass}/{ntotal} PASSED</div>',
            unsafe_allow_html=True,
        )

    # Table of results
    rows_html = ""
    for ok, name, got, exp, unit in results:
        check_c = C.ok    if ok else C.alarm
        check_g = "✓"     if ok else "✗"
        rows_html += f"""
<div class="val-row">
  <span class="val-check" style="color:{check_c}">{check_g}</span>
  <span class="val-name">{name}</span>
  <span class="val-got" style="color:{C.hot2}">{got:.3g} {unit}</span>
  <span class="val-exp">vs {exp:.3g}</span>
</div>"""

    st.markdown(f"""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Self-test results</span>
    <span class="bof-card-note" style="color:{'var(--ok)' if npass==ntotal else 'var(--warn)'}">{npass}/{ntotal} PASSED</span>
  </div>
  <div class="bof-card-body">
    {rows_html}
  </div>
</div>""", unsafe_allow_html=True)

    if npass == ntotal:
        st.success("All checks passed. The engine faithfully reproduces reference heat B289502.")
    else:
        st.warning(f"{ntotal - npass} check(s) failed. Review parameters on the Model tab.")
