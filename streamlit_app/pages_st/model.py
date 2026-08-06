"""Model tab — balance constants, initial values, detector thresholds."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st
from bof_gui.theme import C
from bof_gui.engine_bridge import default_model_params, default_risk_params


def _field(label: str, sub: str, key: str, value: float,
           disabled: bool = False, fmt: str = "%.6g") -> float:
    """Labelled numeric field matching the Tkinter Field widget."""
    st.markdown(
        f'<div style="font-size:0.8rem;font-weight:600;color:var(--ink);margin-bottom:0.1rem">'
        f'{label} <span style="font-family:monospace;font-size:0.68rem;color:var(--ink-faint)">{sub}</span></div>',
        unsafe_allow_html=True,
    )
    return st.number_input(
        label="",
        value=float(value),
        key=key,
        format=fmt,
        disabled=disabled,
        label_visibility="collapsed",
    )


def _pair_field(label: str, sub: str, key: str, hi: float, lo: float) -> tuple[float, float]:
    """Pair field (hi / lo) for threshold inputs."""
    st.markdown(
        f'<div style="font-size:0.8rem;font-weight:600;color:var(--ink);margin-bottom:0.1rem">'
        f'{label} <span style="font-family:monospace;font-size:0.68rem;color:var(--ink-faint)">{sub}</span></div>',
        unsafe_allow_html=True,
    )
    val_str = st.text_input(
        label="",
        value=f"{hi:g} / {lo:g}",
        key=key,
        label_visibility="collapsed",
    )
    try:
        parts = val_str.replace("/", " ").split()
        return float(parts[0]), float(parts[1])
    except (ValueError, IndexError):
        return hi, lo


def render(state) -> None:
    heat = state.heat
    mp   = heat.model_params
    rp   = heat.risk_params

    # ── Card 1: model parameters ──────────────────────────────────────────
    st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Model parameters &amp; charge</span>
    <span class="bof-card-note">edits recompute the whole heat</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)

    col_l, col_r = st.columns(2, gap="large")
    with col_l:
        st.markdown('<div class="section-label">BALANCE CONSTANTS</div>', unsafe_allow_html=True)
        new_mp = {}
        new_mp["wt_steel"]    = _field("Steel weight",           "BX6 · tonnes",           "mp_wt_steel",    mp["wt_steel"])
        new_mp["lime_factor"] = _field("Lime-dissolution factor","BX5 · f(FeO)",           "mp_lime_factor", mp["lime_factor"])
        new_mp["err_flow"]    = _field("Flow error factor",      "BX4 · O₂ balance",       "mp_err_flow",    mp["err_flow"])
        new_mp["n2_corr"]     = _field("N₂ correction",         "BX2 · infiltration",     "mp_n2_corr",     mp["n2_corr"])
        new_mp["err_n2"]      = _field("N₂ error term",         "BX3",                    "mp_err_n2",      mp["err_n2"])
        _field("Decarb. efficiency", "dC/dt · fixed 0.86", "mp_dec_eff", 0.86, disabled=True)

    with col_r:
        st.markdown('<div class="section-label">INITIAL SLAG & BATH</div>', unsafe_allow_html=True)
        new_mp["feo0"]  = _field("Initial FeO",             "BI2 · kg",          "mp_feo0",  mp["feo0"])
        new_mp["sio20"] = _field("Initial SiO₂",            "BK2 · kg",          "mp_sio20", mp["sio20"])
        new_mp["cao0"]  = _field("Initial CaO",             "BM2 · kg",          "mp_cao0",  mp["cao0"])
        new_mp["c0"]    = _field("Initial carbon",          "BV2 · %",           "mp_c0",    mp["c0"])
        new_mp["si_a"]  = _field("Silicon model A·e^(−k·t)","BD · A",            "mp_si_a",  mp["si_a"])
        new_mp["si_k"]  = _field("Silicon decay k",         "BD · k",            "mp_si_k",  mp["si_k"])

    st.markdown("</div></div>", unsafe_allow_html=True)

    bc1, bc2, _ = st.columns([2, 2, 5])
    with bc1:
        do_apply = st.button("✓  Apply & recompute", type="primary", key="btn_apply_model")
    with bc2:
        do_restore = st.button("↩  Restore defaults", key="btn_restore_model")

    if "model_status" not in st.session_state:
        st.session_state["model_status"] = ""

    if do_apply:
        heat.apply_model_params(new_mp)
        st.session_state["model_status"] = "✓  Recomputed — whole heat updated from new parameters."
        st.rerun()
    if do_restore:
        heat.reset_model_defaults()
        st.session_state["model_status"] = "✓  Model parameters restored to validated defaults."
        st.rerun()

    if st.session_state["model_status"]:
        st.markdown(
            f'<div style="color:var(--ok);font-size:0.82rem;margin:0.4rem 0">'
            f'{st.session_state["model_status"]}</div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div style="color:var(--ink-faint);font-size:0.78rem;line-height:1.5;margin:0.5rem 0 1rem">'
        'Defaults reproduce the validated workbook exactly '
        '(final C 0.068 %, slag 13.7 t, basicity 3.9). Every cell reference (BX6, BI2, …) '
        'maps to the source spreadsheet — see the Help tab for the full formula index.</div>',
        unsafe_allow_html=True,
    )

    # ── Card 2: detector thresholds ───────────────────────────────────────
    st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Detector thresholds</span>
    <span class="bof-card-note">tune sensitivity</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)

    t_col_l, t_col_r = st.columns(2, gap="large")
    new_rp = {}
    with t_col_l:
        feo_hi, feo_lo = _pair_field("%FeO band (hi / lo)", "low-FeO signal",
                                     "rp_feo", rp["feo_hi"], rp["feo_lo"])
        new_rp["feo_hi"] = feo_hi; new_rp["feo_lo"] = feo_lo

        new_rp["dos_floor"] = _field("dO_slag/dt floor", "kg/s", "rp_dos", rp["dos_floor"])

        dc_lo, dc_hi = _pair_field("dC/dt band (lo / hi)", "kg/s",
                                   "rp_dc", rp["dc_lo"], rp["dc_hi"])
        new_rp["dc_lo"] = dc_lo; new_rp["dc_hi"] = dc_hi

    with t_col_r:
        rel_hi, rel_lo = _pair_field("Rel-PCR band (hi / lo)", "fall signal",
                                     "rp_rel", rp["rel_hi"], rp["rel_lo"])
        new_rp["rel_hi"] = rel_hi; new_rp["rel_lo"] = rel_lo

        watch, risk_ = _pair_field("Watch / Risk level", "score 0–100",
                                   "rp_lvl", rp["watch"], rp["risk"])
        new_rp["watch"] = watch; new_rp["risk"] = risk_

        wg_lo, wg_hi = _pair_field("Waste-gas band (lo / hi)", "NM³/min",
                                   "rp_wg", rp["wg_lo"], rp["wg_hi"])
        new_rp["wg_lo"] = wg_lo; new_rp["wg_hi"] = wg_hi

    st.markdown("</div></div>", unsafe_allow_html=True)

    tc1, tc2, _ = st.columns([2, 2, 5])
    with tc1:
        do_apply_risk = st.button("✓  Apply thresholds", type="primary", key="btn_apply_risk")
    with tc2:
        do_restore_risk = st.button("↩  Restore", key="btn_restore_risk")

    if "risk_status" not in st.session_state:
        st.session_state["risk_status"] = ""

    if do_apply_risk:
        heat.apply_risk_params(new_rp)
        st.session_state["risk_status"] = "✓  Detector thresholds applied — risk re-scored."
        st.rerun()
    if do_restore_risk:
        heat.reset_risk_defaults()
        st.session_state["risk_status"] = "✓  Detector thresholds restored to defaults."
        st.rerun()

    if st.session_state["risk_status"]:
        st.markdown(
            f'<div style="color:var(--ok);font-size:0.82rem;margin:0.4rem 0">'
            f'{st.session_state["risk_status"]}</div>',
            unsafe_allow_html=True,
        )
