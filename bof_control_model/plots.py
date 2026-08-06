"""
Matplotlib figures for the BOF Dynamic Control Model.

Reproduces the process figures (post-combustion, oxygen-to-slag, slag
composition, basicity, bath C/Si, measured gas) plus the dry-blow risk
trajectory, in a dark control-room style matching the GUI.  Use
:func:`figure_deck` for a single multi-panel sheet or the individual
``fig_*`` helpers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")  # headless-safe
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

# ---- palette (mirrors the GUI trace colours) ------------------------------ #
BG = "#0E1620"; PANEL = "#16202C"; GRID = "#243342"; INK = "#E9F1F8"; DIM = "#93A8BA"
HOT = "#FF7A18"; HOT2 = "#FFB020"; OK = "#33D69A"; WARN = "#FFC24B"; ALARM = "#FF5252"
C = dict(relpcr="#5B8CFF", lance="#E85CE8", gas="#33D3E3", pcr="#FF6B6B",
         lime="#A6E24B", cao="#FF7A4A", sio2="#A6D95A", feo="#8C6BFF",
         slag="#33C6E3", cbath="#FF6B6B", sibath="#5B9BFF")


def _style_ax(ax):
    ax.set_facecolor(PANEL)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors=DIM, labelsize=8)
    ax.grid(True, color=GRID, lw=0.6, alpha=0.7)
    ax.xaxis.label.set_color(DIM); ax.yaxis.label.set_color(DIM)
    ax.title.set_color(INK)


def _dryband(ax, series, risk):
    """Shade the predicted dry-blow window."""
    if risk["risk_idx"] < 0:
        return
    cum = series["cumO2"].to_numpy(float)
    start = risk["risk_idx"]
    end = len(cum) - 1
    sm = risk["score_sm"]; watch = risk["params"].watch
    for i in range(risk["max_idx"], len(cum)):
        if sm[i] < watch:
            end = i
            break
    ax.axvspan(cum[start], cum[end], color=ALARM, alpha=0.07, lw=0)


def _raise_marker(ax, series, risk):
    if risk["watch_idx"] >= 0:
        x = series["cumO2"].to_numpy(float)[risk["watch_idx"]]
        ax.axvline(x, color=WARN, lw=1.2, ls="--")
        ax.annotate("raise lance", (x, ax.get_ylim()[1]), color=WARN,
                    fontsize=7.5, va="top", ha="left", xytext=(3, -2),
                    textcoords="offset points")


def fig_pcr(ax, s, risk):
    x = s["cumO2"]
    ax.plot(x, s["wgMouthMin"] / 1000, color=C["gas"], lw=1.2, label="Waste-gas /1000")
    ax.plot(x, s["lanceHt"] / 300, color=C["lance"], lw=1.2, label="Lance ht /300")
    ax.plot(x, s["pcrActual"] / 15, color=C["pcr"], lw=1.1, label="Actual PCR /15")
    ax.plot(x, s["relPCRsm"], color=C["relpcr"], lw=2.0, label="Relative PCR")
    ax.set_ylim(0, 2); ax.set_title("PCR, Rel-PCR, waste-gas & lance", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")


def fig_oslag(ax, s, risk):
    x = s["cumO2"]
    ax.axhline(0, color="#3a4b59", lw=1.0)
    ax.plot(x, s["dOslagShift"], color=C["relpcr"], lw=1.3, label="dOslag/dt (kg/s)")
    ax.plot(x, s["dCdt"], color=C["lime"], lw=1.3, label="dC/dt (kg/s)")
    ax.set_ylabel("kg/s")
    ax2 = ax.twinx(); _style_ax(ax2); ax2.grid(False)
    ax2.plot(x, s["feoPct"], color=C["pcr"], lw=1.5, label="%FeO")
    ax2.set_ylim(0, 100); ax2.set_ylabel("wt %")
    ax.set_title("dOslag/dt, dC/dt & FeO", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")
    return ax2


def fig_slag(ax, s, risk):
    x = s["cumO2"]
    ax.plot(x, s["caoPct"], color=C["cao"], lw=1.4, label="%CaO")
    ax.plot(x, s["sio2Pct"], color=C["sio2"], lw=1.4, label="%SiO2")
    ax.plot(x, s["feoPct"], color=C["feo"], lw=1.4, label="%FeO")
    ax.set_ylim(0, 100); ax.set_ylabel("wt %")
    ax2 = ax.twinx(); _style_ax(ax2); ax2.grid(False)
    ax2.plot(x, s["slagWt"], color=C["slag"], lw=1.4, label="Slag wt (kg)")
    ax2.set_ylabel("kg")
    ax.set_title("Slag composition & weight", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")
    return ax2


def fig_basicity(ax, s, risk):
    x = s["cumO2"]
    ax.plot(x, s["basicity"], color=HOT2, lw=2.0, label="Basicity")
    ax.set_ylim(0, None); ax.set_ylabel("CaO / SiO2")
    ax.set_title("Basicity of slag", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")


def fig_bath(ax, s, risk):
    x = s["cumO2"]
    ax.plot(x, s["siBath"], color=C["sibath"], lw=1.8, label="Silicon %")
    ax.plot(x, s["cBath"], color=C["cbath"], lw=1.8, label="Carbon %")
    ax.set_ylim(0, 5); ax.set_ylabel("wt %")
    ax.set_title("Carbon & silicon in bath", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")


def fig_gas(ax, s, risk):
    x = s["cumO2"]
    ax.plot(x, s["gasCO"], color=C["pcr"], lw=1.3, label="CO")
    ax.plot(x, s["gasCO2"], color=C["sibath"], lw=1.3, label="CO2")
    ax.plot(x, s["gasO2"], color=C["lime"], lw=1.3, label="O2")
    ax.set_ylim(0, None); ax.set_ylabel("%")
    ax.set_title("Waste-gas analysis (measured)", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")


def fig_risk(ax, s, risk):
    x = s["cumO2"]; rp = risk["params"]
    _dryband(ax, s, risk)
    ax.plot(x, risk["score_sm"], color=HOT2, lw=2.0, label="Risk score")
    ax.axhline(rp.watch, color=WARN, ls="--", lw=1.0)
    ax.axhline(rp.risk, color=ALARM, ls="--", lw=1.0)
    if risk["watch_idx"] >= 0:
        ax.axvline(x.to_numpy()[risk["watch_idx"]], color=WARN, lw=1.2, ls="--")
    ax.set_ylim(0, 100); ax.set_ylabel("risk score")
    ax.set_title("Dry-blow risk trajectory", fontsize=9.5, loc="left")
    ax.set_xlabel("Oxygen moment (NM3)")


def figure_deck(series: pd.DataFrame, risk: Dict[str, object],
                path: str | Path | None = None) -> Figure:
    """Build the full 4x2 figure sheet and optionally save it as PNG."""
    fig, axes = plt.subplots(4, 2, figsize=(13.5, 15.5), facecolor=BG)
    fig.subplots_adjust(hspace=0.42, wspace=0.26, left=0.06, right=0.94,
                        top=0.95, bottom=0.05)
    panels = [
        (fig_pcr, True), (fig_oslag, False), (fig_slag, False),
        (fig_basicity, True), (fig_bath, True), (fig_gas, True),
        (fig_risk, False),
    ]
    flat = axes.flatten()
    for ax, (fn, band) in zip(flat, panels):
        _style_ax(ax)
        if band:
            _dryband(ax, series, risk)
        ax2 = fn(ax, series, risk)
        if band and fn not in (fig_risk,):
            _raise_marker(ax, series, risk)
        # legend
        handles, labels = ax.get_legend_handles_labels()
        if ax2 is not None:
            h2, l2 = ax2.get_legend_handles_labels()
            handles += h2; labels += l2
        if labels:
            leg = ax.legend(handles, labels, fontsize=7, loc="upper right",
                            facecolor=PANEL, edgecolor=GRID, framealpha=0.9)
            for t in leg.get_texts():
                t.set_color(DIM)
    # hide the unused 8th panel
    flat[-1].axis("off")
    fig.suptitle("BOF Dynamic Control Model  ·  Heat B289502", color=INK,
                 fontsize=13, fontweight="bold", x=0.06, ha="left", y=0.985)
    if path:
        fig.savefig(path, dpi=130, facecolor=BG)
    return fig


# --------------------------------------------------------------------------- #
# Static model: charge balance figure
# --------------------------------------------------------------------------- #
def charge_figure(v, r, bal, path=None):
    """Horizontal input-vs-output mass bar for the calculated charge.

    Parameters
    ----------
    v    : StaticInputs used for the calculation
    r    : dict returned by ``run_static``
    bal  : dict returned by ``charge_balance``
    path : optional PNG path to save to
    """
    COL = {"Hot metal": HOT, "Scrap": "#8FA3B4", "Oxygen": "#33D3E3", "Lime": "#A6E24B",
           "Dolomite": "#FF7A4A", "Mill scale": "#8C6BFF", "Ore": "#E85CE8",
           "DRI": "#5B8CFF", "Raw dolo": HOT2, "Steel": HOT, "Slag": "#A6E24B",
           "Off-gas": "#33D3E3"}
    fig, ax = plt.subplots(figsize=(11, 3.4), facecolor=BG)
    _style_ax(ax); ax.grid(False)
    ax.set_facecolor(PANEL)

    for row, (key, y) in enumerate([("input", 1.0), ("output", 0.0)]):
        left = 0.0
        for name, val in bal[key].items():
            ax.barh(y, val, left=left, height=0.52, color=COL.get(name, DIM),
                    edgecolor=GRID, linewidth=0.6)
            if val > bal["totals"]["in"] * 0.045:
                ax.text(left + val / 2, y, f"{val:.1f}", ha="center", va="center",
                        fontsize=8, fontweight="bold", color="#0A111A")
            left += val
        ax.text(left + bal["totals"]["in"] * 0.012, y, f"{left:.1f} t",
                va="center", ha="left", color=INK, fontsize=10, fontweight="bold")

    ax.set_yticks([0.0, 1.0]); ax.set_yticklabels(["OUTPUT", "INPUT"], fontweight="bold")
    ax.set_xlabel("mass (t)")
    ax.set_xlim(0, bal["totals"]["in"] * 1.14)
    ax.set_ylim(-0.55, 1.55)
    c = bal["totals"]
    ax.set_title(f"Charge balance  ·  closure {c['closure']:+.2f} t "
                 f"({c['closure_pct']:+.2f} % of input)", fontsize=10, loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=COL.get(n, DIM))
               for n in list(bal["input"]) + [o for o in bal["output"] if o not in bal["input"]]]
    labels = list(bal["input"]) + [o for o in bal["output"] if o not in bal["input"]]
    leg = ax.legend(handles, labels, fontsize=7.5, ncol=6, loc="lower center",
                    bbox_to_anchor=(0.5, -0.42), facecolor=PANEL, edgecolor=GRID)
    for t in leg.get_texts():
        t.set_color(DIM)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.86, bottom=0.30)
    if path:
        fig.savefig(path, dpi=130, facecolor=BG)
    return fig
