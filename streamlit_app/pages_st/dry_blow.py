"""Dry-blow / slopping tab — risk gauge, five signal meters, risk trajectory."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import streamlit as st
from bof_gui.theme import C


def _level_colour(lvl: int) -> str:
    return (C.ok, C.warn, C.alarm)[lvl]


def _sig_colour(v: float) -> str:
    return C.alarm if v >= 0.66 else C.warn if v >= 0.33 else C.ink_faint


def _risk_gauge(score: float, watch: float, risk: float, lvl: int) -> plt.Figure:
    """Draw a semi-circular arc gauge matching the Tkinter RiskGauge."""
    fig, ax = plt.subplots(figsize=(2.5, 1.6), subplot_kw={"aspect": "equal"})
    fig.patch.set_facecolor(C.panel)
    ax.set_facecolor(C.panel)

    cx, cy, r_out, r_in = 0, 0, 1.0, 0.62
    # Angle convention: 180° (left) = 0, 0° (right) = 100
    def score_to_angle(s):
        return 180 - (s / 100.0) * 180

    def arc_band(start_score, end_score, colour, alpha=0.85):
        a1 = math.radians(score_to_angle(end_score))
        a2 = math.radians(score_to_angle(start_score))
        thetas = np.linspace(a1, a2, 80)
        xs = np.concatenate([r_out * np.cos(thetas),
                             r_in  * np.cos(thetas[::-1])])
        ys = np.concatenate([r_out * np.sin(thetas),
                             r_in  * np.sin(thetas[::-1])])
        ax.fill(xs, ys, color=colour, alpha=alpha, linewidth=0)

    arc_band(0,     watch, C.ok_soft,   1.0)
    arc_band(watch, risk,  C.warn_soft, 1.0)
    arc_band(risk,  100,   C.alarm_soft,1.0)
    arc_band(0,     watch, C.ok,        0.5)
    arc_band(watch, risk,  C.warn,      0.4)
    arc_band(risk,  100,   C.alarm,     0.35)

    # Needle
    needle_angle = math.radians(score_to_angle(min(100, max(0, score))))
    needle_col = _level_colour(lvl)
    nx = 0.88 * math.cos(needle_angle)
    ny = 0.88 * math.sin(needle_angle)
    ax.annotate("", xy=(nx, ny), xytext=(0, 0),
                arrowprops=dict(arrowstyle="->,head_width=0.12,head_length=0.1",
                                color=needle_col, lw=2))
    ax.plot(0, 0, "o", color=needle_col, markersize=6, zorder=5)

    # Tick marks
    for s, label in [(0, "0"), (25, "25"), (50, "50"), (75, "75"), (100, "100")]:
        ang = math.radians(score_to_angle(s))
        x1, y1 = 1.02 * math.cos(ang), 1.02 * math.sin(ang)
        x2, y2 = 1.14 * math.cos(ang), 1.14 * math.sin(ang)
        ax.plot([x1, x2], [y1, y2], color=C.ink_faint, lw=0.8)
        ax.text(1.22 * math.cos(ang), 1.22 * math.sin(ang), label,
                ha="center", va="center", color=C.ink_faint, fontsize=6)

    # Watch/Risk threshold marks
    for thr, col in [(watch, C.warn), (risk, C.alarm)]:
        ang = math.radians(score_to_angle(thr))
        x1, y1 = r_in  * math.cos(ang), r_in  * math.sin(ang)
        x2, y2 = r_out * math.cos(ang), r_out * math.sin(ang)
        ax.plot([x1, x2], [y1, y2], color=col, lw=1.5)

    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-0.15, 1.35)
    ax.axis("off")
    fig.tight_layout(pad=0.1)
    return fig


def _risk_trajectory(heat, idx: int) -> plt.Figure:
    x   = heat.cumO2
    rp  = heat.risk_params
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    fig.patch.set_facecolor(C.panel)
    ax.set_facecolor(C.inset)
    ax.plot(x, heat.score, color=C.hot2, lw=1.8, label="Risk score")
    ax.axhline(rp["watch"], color=C.warn,  lw=1.1, ls="--", label="Watch")
    ax.axhline(rp["risk"],  color=C.alarm, lw=1.1, ls="--", label="Risk")
    rc = heat.risk_cum()
    if rc is not None:
        ax.axvspan(rc, float(x[-1]), color=C.alarm, alpha=0.16, lw=0,
                   label="Predicted window")
    wc = heat.watch_cum()
    if wc is not None:
        ax.axvline(wc, color=C.warn, lw=1.0, alpha=0.5)
    ax.axvline(heat.cum_at(idx), color=C.hot, lw=1.5, alpha=0.95, zorder=10)
    ax.set_ylim(0, 100)
    ax.set_ylabel("risk score", color=C.ink_dim, fontsize=9)
    ax.set_xlabel("oxygen blown, NM³", color=C.ink_faint, fontsize=9)
    ax.tick_params(colors=C.ink_faint, labelsize=8.5)
    for spine in ax.spines.values():
        spine.set_color(C.line)
    ax.grid(True, color=C.line, linewidth=0.5, alpha=0.5)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.95, bottom=0.16)
    return fig


def _signal_meter_html(name: str, sub: str, val_txt: str, frac: float, colour: str) -> str:
    frac = max(0.0, min(1.0, frac))
    return f"""
<div class="sig-meter">
  <div style="display:flex;justify-content:space-between">
    <span class="sig-name">{name}</span>
    <span style="font-size:0.65rem;color:{colour}">●</span>
  </div>
  <div class="sig-val" style="color:{colour}">{val_txt}</div>
  <div class="sig-bar-track">
    <div class="sig-bar-fill" style="width:{frac*100:.1f}%;background:{colour}"></div>
  </div>
  <div class="sig-sub">{sub}</div>
</div>"""


def render(state) -> None:
    heat = state.heat
    idx  = state.idx

    col    = heat.col
    score  = float(heat.score[idx])
    lvl    = int(heat.lvl[idx])
    sig    = heat.risk["signals"]
    rp     = heat.risk_params
    c      = _level_colour(lvl)

    def gv(name, d=0.0):
        v = float(col[name][idx])
        return d if v != v else v

    left, right = st.columns([4, 6], gap="medium")

    # ── LEFT: gauge + signal breakdown ────────────────────────────────────
    with left:
        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Dry-Blow / Slopping Risk</span>
    <span class="bof-card-note">live</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)

        g_col, r_col = st.columns([1, 1])
        with g_col:
            fig_g = _risk_gauge(score, rp["watch"], rp["risk"], lvl)
            st.pyplot(fig_g, use_container_width=True)
            plt.close(fig_g)
            st.markdown(
                f'<div style="text-align:center;font-family:monospace;font-size:2rem;'
                f'font-weight:700;color:{c};line-height:1">{score:.0f}</div>'
                f'<div style="text-align:center;font-size:0.85rem;font-weight:600;color:{c}">'
                f'{("Stable","Watch","Risk")[lvl]}</div>',
                unsafe_allow_html=True,
            )
        with r_col:
            if lvl == 0:
                adv_txt = ("On track", "Continue blow at current lance height.")
            elif lvl == 1:
                adv_txt = ("Stage correction", "Foam thinning — prepare to raise the lance.")
            else:
                adv_txt = ("Raise lance now", "Dry / slopping imminent — lift the lance; trim O₂ if needed.")

            st.markdown(
                f'<div style="color:var(--ink-dim);font-size:0.75rem;line-height:1.5;'
                f'margin-bottom:0.75rem">Composite score from five waste-gas signals.</div>'
                f'<div style="font-weight:600;color:{c};font-size:0.85rem">{adv_txt[0]}</div>'
                f'<div style="color:var(--ink-dim);font-size:0.78rem;margin-top:0.3rem">{adv_txt[1]}</div>',
                unsafe_allow_html=True,
            )

        st.markdown("</div></div>", unsafe_allow_html=True)

        # Signal breakdown
        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Signal breakdown</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)

        sigspec = [
            ("rel", "Rel-PCR drop",  "fall in αm/αc",    f"{gv('relPCRsm'):.2f}"),
            ("feo", "Low FeO",       "FeO consumed",      f"{gv('feoPct'):.1f}%"),
            ("dos", "−dO_slag/dt",   "slag O₂ falling",   f"{gv('dOslag'):.2f}"),
            ("dc",  "High dC/dt",    "fast decarb",        f"{gv('dCdt'):.2f}"),
            ("wg",  "Gas-flow rise", "@ mouth",            f"{gv('wgMouthMin'):.0f}"),
        ]
        meter_cols = st.columns(5)
        for ci, (key, name, sub, val_txt) in enumerate(sigspec):
            frac   = float(sig[key][idx])
            colour = _sig_colour(frac)
            with meter_cols[ci]:
                st.markdown(_signal_meter_html(name, sub, val_txt, frac, colour),
                            unsafe_allow_html=True)

        st.markdown("</div></div>", unsafe_allow_html=True)

    # ── RIGHT: trajectory ─────────────────────────────────────────────────
    with right:
        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Risk trajectory & predicted dry-blow window</span>
    <span class="bof-card-note">score vs oxygen moment</span>
  </div>
  <div class="bof-card-body" style="padding:0.4rem 0.9rem 0.5rem">""",
                    unsafe_allow_html=True)

        fig_r = _risk_trajectory(heat, idx)
        st.pyplot(fig_r, use_container_width=True)
        plt.close(fig_r)

        leg_items = [(C.hot2, "Risk score"), (C.warn, "Watch level"),
                     (C.alarm, "Risk level"), (C.alarm, "Predicted window")]
        chips = "".join(
            f'<span class="legend-chip" style="color:{c2}"><span class="legend-dot" style="background:{c2}"></span>{t}</span>'
            for c2, t in leg_items
        )
        st.markdown(f'<div class="legend-row">{chips}</div>', unsafe_allow_html=True)

        # Summary text
        wc = heat.watch_cum()
        rc = heat.risk_cum()
        if wc is None:
            summary = "Risk stays below the Watch level for the whole heat under the current thresholds."
        else:
            summary = f"Earliest advisory to raise the lance at ~{wc:.0f} NM³ O₂."
            if rc is not None:
                summary += f"  Full dry-blow risk predicted from ~{rc:.0f} NM³."
            summary += "  Acting at the advisory point pre-empts the collapse."

        st.markdown(
            f'<div style="background:var(--inset);border:1px solid var(--line);border-radius:4px;'
            f'padding:0.6rem 0.9rem;margin-top:0.75rem;color:var(--ink-dim);font-size:0.8rem;'
            f'line-height:1.6">{summary}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div></div>", unsafe_allow_html=True)
