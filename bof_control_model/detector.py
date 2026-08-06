"""
Dry-blow / slopping early-warning detector.

Combines five waste-gas-derived signals into a single 0-100 risk score,
mirroring the logic in the control-room GUI:

* Rel-PCR fall      -- foam thinning / weaker post-combustion
* Low FeO           -- slag being stripped of iron oxide
* -dO_slag/dt       -- slag losing oxygen (FeO consumed)
* High dC/dt        -- very fast decarburization
* Waste-gas rise    -- surging gas at the mouth

Each signal is scored 0..1 across an operator-set band, weighted and summed.
The score is gated during the early silicon-blow to reject start-up noise,
smoothed with a short median, and must persist for several steps before a
state latches (WATCH / RISK).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

import numpy as np
import pandas as pd


@dataclass
class RiskParams:
    """Detector thresholds. Defaults are calibrated on heat B289502."""

    weights: Dict[str, float] = field(default_factory=lambda: {
        "feo": 0.25, "dos": 0.25, "dc": 0.20, "rel": 0.20, "wg": 0.10})
    feo_hi: float = 20.0     # %FeO band (score 0 at hi -> 1 at lo)
    feo_lo: float = 8.0
    dos_floor: float = -1.5  # dO_slag/dt moving-average floor, kg/s
    dos_win: int = 15
    dc_lo: float = 7.0       # dC/dt band, kg/s
    dc_hi: float = 10.0
    rel_hi: float = 0.50     # Rel-PCR band
    rel_lo: float = 0.15
    wg_lo: float = 1000.0    # waste-gas at mouth band, NM3/min
    wg_hi: float = 1300.0
    gate_start: float = 600.0   # early-blow suppression on cumulative O2, NM3
    gate_full: float = 1200.0
    smooth_win: int = 5
    sustain: int = 8
    watch: float = 45.0
    risk: float = 62.0


def _clip01(x: np.ndarray | float) -> np.ndarray | float:
    return np.clip(x, 0.0, 1.0)


def _trailing_mean(a: np.ndarray, win: int) -> np.ndarray:
    """Trailing mean over ``win`` samples, ignoring NaNs (like the GUI)."""
    out = np.zeros_like(a, dtype=float)
    for i in range(len(a)):
        lo = max(0, i - win)
        w = a[lo : i + 1]
        w = w[np.isfinite(w)]
        out[i] = float(w.mean()) if w.size else 0.0
    return out


def _trailing_median(a: np.ndarray, win: int) -> np.ndarray:
    out = np.zeros_like(a, dtype=float)
    for i in range(len(a)):
        lo = max(0, i - win)
        out[i] = float(np.median(a[lo : i + 1]))
    return out


def compute_risk(series: pd.DataFrame, params: RiskParams | None = None) -> Dict[str, object]:
    """Score dry-blow / slopping risk over a computed heat.

    Parameters
    ----------
    series
        Output of :func:`bof_control_model.dynamic.run_model`.
    params
        :class:`RiskParams`; defaults calibrated on the reference heat.

    Returns
    -------
    dict
        Keys: ``score`` and ``score_sm`` (numpy arrays), ``signals``
        (DataFrame of the five 0..1 contributions), ``watch_idx`` /
        ``risk_idx`` (first sustained crossing, or -1), ``max_idx``,
        ``level`` (0/1/2 per step) and ``params``.
    """
    rp = params or RiskParams()
    cum = series["cumO2"].to_numpy(float)
    feo = series["feoPct"].to_numpy(float)
    dos = series["dOslag"].to_numpy(float)
    dc = series["dCdt"].to_numpy(float)
    rel = series["relPCRsm"].to_numpy(float)
    wg = series["wgMouthMin"].to_numpy(float)
    n = len(cum)

    s_feo = _clip01((rp.feo_hi - feo) / (rp.feo_hi - rp.feo_lo))
    dos_avg = _trailing_mean(dos, rp.dos_win)
    s_dos = _clip01((0.0 - dos_avg) / (0.0 - rp.dos_floor))
    s_dc = _clip01((dc - rp.dc_lo) / (rp.dc_hi - rp.dc_lo))
    rel_filled = np.where(np.isfinite(rel), rel, rp.rel_hi)
    s_rel = _clip01((rp.rel_hi - rel_filled) / (rp.rel_hi - rp.rel_lo))
    s_wg = _clip01((wg - rp.wg_lo) / (rp.wg_hi - rp.wg_lo))

    W = rp.weights
    raw = 100.0 * (W["feo"] * s_feo + W["dos"] * s_dos + W["dc"] * s_dc +
                   W["rel"] * s_rel + W["wg"] * s_wg)

    # early-blow gate
    gate = _clip01((cum - rp.gate_start) / (rp.gate_full - rp.gate_start))
    raw = np.where(cum < rp.gate_full, raw * gate, raw)

    score_sm = _trailing_median(raw, rp.smooth_win)

    def _first_cross(th: float) -> int:
        run = 0
        for i in range(n):
            if score_sm[i] >= th:
                run += 1
                if run >= rp.sustain:
                    return i - rp.sustain + 1
            else:
                run = 0
        return -1

    watch_idx = _first_cross(rp.watch)
    risk_idx = _first_cross(rp.risk)
    max_idx = int(np.argmax(score_sm))

    level = np.where(score_sm >= rp.risk, 2, np.where(score_sm >= rp.watch, 1, 0))

    signals = pd.DataFrame({"rel": s_rel, "feo": s_feo, "dos": s_dos,
                            "dc": s_dc, "wg": s_wg})

    return {
        "score": raw,
        "score_sm": score_sm,
        "signals": signals,
        "watch_idx": int(watch_idx),
        "risk_idx": int(risk_idx),
        "max_idx": max_idx,
        "level": level.astype(int),
        "params": rp,
    }


def summarize(series: pd.DataFrame, risk: Dict[str, object]) -> str:
    """Human-readable one-paragraph prediction, as shown in the GUI."""
    wi = risk["watch_idx"]
    if wi < 0:
        return "No sustained dry-blow condition detected at the current thresholds."
    cum = series["cumO2"].to_numpy(float)
    A = series["procMoment"].to_numpy(float)
    parts = [
        f"Earliest advisory to raise the lance at ~{cum[wi]:.0f} NM3 O2 "
        f"(t~{A[wi]:.0f} s)."
    ]
    if risk["risk_idx"] >= 0:
        parts.append(f"Full dry-blow risk at ~{cum[risk['risk_idx']]:.0f} NM3, "
                     f"peaking near {cum[risk['max_idx']]:.0f} NM3.")
    return " ".join(parts)
