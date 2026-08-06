"""Overview tab — Converter synoptic + 9 KPI tiles + Advisory + Live Trend chart."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import io
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st
from PIL import Image

from bof_gui.theme import C


def _kpi(label: str, value: str, unit: str, frac: float,
         colour: str = C.hot, accent: bool = True) -> str:
    bar_bg = colour
    if not accent:
        colour = C.ink
        bar_bg = C.ink_faint
    frac = max(0.0, min(1.0, frac))
    return f"""
<div class="kpi-tile">
  <div class="kpi-label">{label}</div>
  <div style="display:flex;align-items:baseline;gap:0.2rem">
    <span class="kpi-value {'normal' if not accent else ''}" style="color:{colour}">{value}</span>
    <span class="kpi-unit">{unit}</span>
  </div>
  <div class="kpi-bar-track">
    <div class="kpi-bar-fill" style="width:{frac*100:.1f}%;background:{bar_bg}"></div>
  </div>
</div>"""


def _advice_html(lvl: int, heading: str, para: str, rec: str = "") -> str:
    col   = (C.ok, C.warn, C.alarm)[lvl]
    soft  = (C.ok_soft, C.warn_soft, C.alarm_soft)[lvl]
    glyph = ("✓", "⚠", "⚠")[lvl]
    rec_html = f'<div class="advice-rec" style="color:{C.hot2}">{rec}</div>' if rec else ""
    return f"""
<div class="advice-box" style="border-color:{col}">
  <div class="advice-icon" style="color:{col};background:{soft};border-radius:4px;padding:0.2rem 0.5rem">{glyph}</div>
  <div>
    <div class="advice-heading" style="color:{col if lvl else C.ink}">{heading}</div>
    <div class="advice-para">{para}</div>
    {rec_html}
  </div>
</div>"""


def _synoptic_png(heat, idx: int) -> bytes:
    """Render the Pillow synoptic for frame idx and return PNG bytes."""
    # Build a small off-screen Tk-style canvas — we use SynopticCanvas's
    # internal render method which only needs heat + idx.  We create a dummy
    # Tk root just once per session.
    key = "_syn_root"
    if key not in st.session_state:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        st.session_state[key] = root
    root = st.session_state[key]

    # Create a SynopticCanvas off-screen
    import tkinter as tk
    syn_key = "_syn_canvas"
    if syn_key not in st.session_state:
        import tkinter as tk
        from bof_gui.synoptic import SynopticCanvas
        frame = tk.Frame(root)
        sc = SynopticCanvas(frame, width=500, height=340)
        st.session_state[syn_key] = sc
    sc = st.session_state[syn_key]
    sc.render(heat, idx)
    # Get the Pillow image that SynopticCanvas stores
    img: Image.Image = sc._img  # type: ignore[attr-defined]
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _draw_strip(heat, idx: int) -> plt.Figure:
    x = heat.cumO2
    fig, ax = plt.subplots(figsize=(6, 2.4))
    fig.patch.set_facecolor(C.panel)
    ax.set_facecolor(C.inset)
    ax.plot(x, heat.col["relPCRsm"],            color=C.t_relpcr, lw=1.5, label="Rel-PCR (sm.)")
    ax.plot(x, heat.col["pcrActual"] / 15.0,    color=C.t_pcr,    lw=1.3, label="PCR ÷15")
    ax.plot(x, heat.col["wgMouthMin"] / 1000.0, color=C.t_gas,    lw=1.3, label="Gas ÷1000")
    ax.plot(x, heat.col["lanceHt"] / 300.0,     color=C.t_lance,  lw=1.3, label="Lance ÷300")
    ax.plot(x, heat.col["feoPct"] / 40.0,       color=C.t_feo,    lw=1.3, label="%FeO ÷40")
    ax.axvline(heat.cum_at(idx), color=C.hot, lw=1.5, alpha=0.95)
    ax.set_ylim(0, 1.35)
    ax.set_xlabel("oxygen blown, NM³", color=C.ink_faint, fontsize=8)
    ax.tick_params(colors=C.ink_faint, labelsize=8)
    for spine in ax.spines.values():
        spine.set_color(C.line)
    ax.grid(True, color=C.line, linewidth=0.5, alpha=0.5)
    fig.tight_layout(pad=0.5)
    return fig


def render(state) -> None:
    heat = state.heat
    idx  = state.idx

    col = heat.col

    def g(name, d=0.0):
        v = float(col[name][idx])
        return d if v != v else v

    lvl = int(heat.lvl[idx])

    # ── two-column layout ──────────────────────────────────────────────────
    left, right = st.columns([1, 1], gap="medium")

    # ── LEFT: synoptic + advisory ─────────────────────────────────────────
    with left:
        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Converter Synoptic</span>
    <span class="bof-card-note">Live</span>
  </div>
  <div class="bof-card-body" style="padding:0.5rem">""", unsafe_allow_html=True)

        # Try rendering the PIL synoptic; fall back to a matplotlib cross-section
        try:
            png = _synoptic_png(heat, idx)
            st.image(png, use_container_width=True)
        except Exception:
            # Lightweight matplotlib fallback cross-section
            fig2, ax2 = plt.subplots(figsize=(4, 3.4))
            fig2.patch.set_facecolor(C.panel)
            ax2.set_facecolor(C.inset)
            # Vessel outline
            vessel_x = [-0.3, -0.5, -0.5, 0.5, 0.5, 0.3]
            vessel_y = [1.0,   0.8, -0.9, -0.9,  0.8, 1.0]
            ax2.fill(vessel_x, vessel_y, color=C.syn_vessel, linewidth=0)
            ax2.plot(vessel_x, vessel_y, color=C.syn_shell, lw=2)
            # Bath
            bath_lvl = -0.5
            ax2.fill([-0.48, 0.48, 0.48, -0.48],
                     [bath_lvl - 0.25, bath_lvl - 0.25, bath_lvl, bath_lvl],
                     color="#7a4a1a")
            # Slag
            foam = g("relPCRsm") * 0.15
            ax2.fill([-0.48, 0.48, 0.48, -0.48],
                     [bath_lvl, bath_lvl, bath_lvl + foam, bath_lvl + foam],
                     color=C.syn_foam if foam > 0.05 else C.syn_dry, alpha=0.8)
            # Lance
            lance_norm = g("lanceHt") / 3500.0
            lance_tip = 0.9 - lance_norm * 1.0
            ax2.fill([-0.04, 0.04, 0.04, -0.04],
                     [1.0, 1.0, lance_tip, lance_tip],
                     color=C.syn_lance)
            # Fire
            ax2.scatter([0], [lance_tip - 0.05], s=400,
                        color=C.syn_fire, alpha=0.85, marker="*", zorder=5)
            ax2.set_xlim(-0.6, 0.6)
            ax2.set_ylim(-1.0, 1.15)
            ax2.axis("off")
            ax2.set_title("Converter Synoptic", color=C.ink, fontsize=9, pad=4)
            fig2.tight_layout(pad=0.3)
            st.pyplot(fig2, use_container_width=True)
            plt.close(fig2)

        st.markdown("</div></div>", unsafe_allow_html=True)

        # Legend
        legend_items = [
            (C.syn_fire,  "O₂ jet / fire spot"),
            (C.syn_foam,  "Foamy slag"),
            (C.syn_dry,   "Dry / crusted slag"),
            (C.syn_glow,  "Post-combustion glow"),
        ]
        chips = "".join(
            f'<span class="legend-chip"><span class="legend-dot" style="background:{c}"></span>{t}</span>'
            for c, t in legend_items
        )
        st.markdown(f'<div class="legend-row">{chips}</div>', unsafe_allow_html=True)

        # Advisory
        st.markdown("<br>", unsafe_allow_html=True)
        wc = heat.watch_cum()
        wtxt = f"Advised: raise lance at ~{wc:.0f} NM³ O₂" if wc else ""
        if lvl == 0:
            adv_html = _advice_html(0, "Slag foaming normally",
                "Post-combustion and FeO are in the healthy band. No corrective action required.")
        elif lvl == 1:
            adv_html = _advice_html(1, "Foam thinning — stage the correction",
                "Relative PCR is falling and FeO is dropping. Prepare to raise the lance.", wtxt)
        else:
            adv_html = _advice_html(2, "Dry / slopping risk",
                "Slag is losing FeO and the foam is collapsing. Raise the lance now; "
                "trim oxygen flow if spitting continues.", wtxt)

        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Operator Advisory</span>
  </div>
  <div class="bof-card-body">""", unsafe_allow_html=True)
        st.markdown(adv_html, unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)

    # ── RIGHT: KPIs + strip ────────────────────────────────────────────────
    with right:
        feo = g("feoPct")
        feo_c = C.alarm if feo < 8 else C.warn if feo < 14 else C.ink

        kpi_specs = [
            ("Carbon in bath",       f"{g('cBath'):.2f}",        "%",         g("cBath")/4.4,          True,  C.hot),
            ("Silicon in bath",      f"{g('siBath'):.3f}",       "%",         g("siBath")/0.51,        False, C.ink),
            ("Decarb rate dC/dt",    f"{g('dCdt'):.2f}",         "kg/s",      g("dCdt")/12.0,          False, C.ink),
            ("FeO in slag",          f"{feo:.1f}",               "%",         feo/40.0,                False, feo_c),
            ("Basicity (V)",         f"{g('basicity'):.2f}",     "",          g("basicity")/4.0,       False, C.ink),
            ("Slag weight",          f"{g('slagWt')/1000:.1f}",  "t",         (g("slagWt")-2000)/12000,False, C.ink),
            ("Actual PCR",           f"{g('pcrActual'):.1f}",    "%",         g("pcrActual")/8.0,      True,  C.hot),
            ("Relative PCR",         f"{g('relPCRsm'):.2f}",     "",          g("relPCRsm")/0.6,       False, C.ink),
            ("Waste-gas @ mouth",    f"{g('wgMouthMin'):.0f}",   "NM³/min",  g("wgMouthMin")/1300.0,  False, C.ink),
        ]

        rows = [kpi_specs[i:i+3] for i in range(0, len(kpi_specs), 3)]
        for row in rows:
            cols = st.columns(3)
            for ci, (lab, val, unit, frac, accent, col_) in enumerate(row):
                with cols[ci]:
                    st.markdown(_kpi(lab, val, unit, frac, col_, accent),
                                unsafe_allow_html=True)

        # Live-trend strip
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""<div class="bof-card">
  <div class="bof-card-header">
    <span class="bof-card-title">Live Trend — Post-Combustion & Slag Signals</span>
    <span class="bof-card-note">x: oxygen blown (NM³)</span>
  </div>
  <div class="bof-card-body" style="padding:0.5rem 0.9rem">""", unsafe_allow_html=True)

        fig_strip = _draw_strip(heat, idx)
        st.pyplot(fig_strip, use_container_width=True)
        plt.close(fig_strip)

        leg_items = [
            (C.t_relpcr, "Rel-PCR (sm.)"), (C.t_pcr, "PCR ÷15"),
            (C.t_gas, "Gas ÷1000"), (C.t_lance, "Lance ÷300"), (C.t_feo, "%FeO ÷40"),
        ]
        chips2 = "".join(
            f'<span class="legend-chip" style="color:{c}"><span class="legend-dot" style="background:{c}"></span>{t}</span>'
            for c, t in leg_items
        )
        st.markdown(f'<div class="legend-row" style="margin-top:0.3rem">{chips2}</div>',
                    unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)
