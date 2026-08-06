"""
Core computation engine for the BOF Dynamic Control Model.

This is a faithful, cell-for-cell port of the program-sequence workbook
(sheet ``B289502``).  Column letters from the workbook are kept in the code
comments so every quantity can be traced back to the original spreadsheet.
The output reproduces the workbook's cached values to floating-point rounding.

The model consumes the continuously-measured waste-gas log and reconstructs,
second by second:

* the post-combustion ratio (actual, theoretical and relative),
* the oxygen going into the slag and the FeO / CaO / SiO2 inventory,
* the slag weight, composition and basicity, and
* the carbon and silicon remaining in the bath.

Nothing here is empirical curve-fitting; it is a set of coupled mass balances
driven by the measured gas.  Bath *temperature* is deliberately not computed
-- that belongs to the static / turndown model, not this dynamic one.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Mapping, Sequence

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# Fixed physical constants embedded in the sheet formulas
# --------------------------------------------------------------------------- #
AIR = 2 * 21 / 79      #: moles O2 carried per mole infiltrated N2  (2*21/79)
D0 = 0.0266            #: lance throat diameter, m
N_NOZZLES = 6          #: number of lance nozzles
T_O2 = 298.0           #: upstream oxygen temperature, K
K_PRESS = 1.44e5       #: pressure coefficient in the jet-momentum relation
DECARB_EFF = 0.86      #: decarburization efficiency factor in dC/dt


@dataclass
class ModelParams:
    """Tunable model parameters. Defaults reproduce the validated workbook.

    The trailing comment on each field is the originating workbook cell.
    """

    wt_steel: float = 140.2     # BX6  steel weight, tonnes
    n2_corr: float = 0.0        # BX2  N2 / air-infiltration correction
    err_n2: float = 0.0         # BX3  N2 error term
    err_flow: float = 1.33      # BX4  O2-balance flow error factor
    lime_factor: float = 0.005  # BX5  lime-dissolution factor, f(FeO)
    feo_offset: float = 0.0     # BH2  initial FeO offset added to dFeO

    feo0: float = 500.0         # BI2  initial FeO in slag, kg
    sio20: float = 360.0        # BK2  initial SiO2 in slag, kg
    cao0: float = 1140.0        # BM2  initial CaO in slag, kg
    c0: float = 4.40            # BV2  initial carbon in bath, %
    si_a: float = 0.51          # BD   silicon-decay prefactor  A in A*exp(-k t)
    si_k: float = 0.01          # BD   silicon-decay rate       k
    ore_o2: float = 2.0         # BE/BC oxygen-from-ore / fume constant (early steps)
    ore_fume_steps: int = 149   # BE/BC columns filled for the first N steps

    def as_dict(self) -> Dict[str, float]:
        return asdict(self)


# Canonical set of measured input columns the engine needs.
REQUIRED_INPUTS = ("A", "M", "N", "O", "P", "Q", "R", "T")


def _median4(a: np.ndarray) -> np.ndarray:
    """4-point trailing running median (matches the sheet's MEDIAN(n-3:n))."""
    out = np.full_like(a, np.nan, dtype=float)
    for i in range(3, len(a)):
        w = a[i - 3 : i + 1]
        w = w[np.isfinite(w)]
        if w.size:
            out[i] = float(np.median(w))
    return out


def run_model(inputs: Mapping[str, Sequence[float]] | pd.DataFrame,
              params: ModelParams | None = None) -> pd.DataFrame:
    """Run the dynamic model over a measured heat log.

    Parameters
    ----------
    inputs
        Mapping (or :class:`pandas.DataFrame`) with equal-length arrays keyed by
        workbook column letter. Required keys: ``A M N O P Q R T``
        (process moment s; waste %O2/%H2/%CO/%CO2; waste-gas flow NM3/h;
        lance O2 flow NM3/h; lance height cm).  ``F G L S V W X Y`` are accepted
        but only used for optional plotting columns.
    params
        :class:`ModelParams`; defaults reproduce the validated workbook.

    Returns
    -------
    pandas.DataFrame
        One row per input step, columns keyed by *physical name*
        (``cumO2``, ``pcrActual``, ``feoPct``, ``basicity``, ``cBath`` ...).
        The workbook cell each column corresponds to is given in the source.
    """
    p = params or ModelParams()
    df = inputs if isinstance(inputs, pd.DataFrame) else pd.DataFrame(dict(inputs))

    missing = [c for c in REQUIRED_INPUTS if c not in df.columns]
    if missing:
        raise ValueError(f"missing required input columns: {missing}")

    A = df["A"].to_numpy(float)
    M = df["M"].to_numpy(float)
    Nh = df["N"].to_numpy(float) if "N" in df else np.zeros_like(A)
    O = df["O"].to_numpy(float)
    P = df["P"].to_numpy(float)
    Q = df["Q"].to_numpy(float)
    R = df["R"].to_numpy(float)
    T = df["T"].to_numpy(float)
    F = df["F"].to_numpy(float) if "F" in df else np.full_like(A, np.nan)
    G = df["G"].to_numpy(float) if "G" in df else np.full_like(A, np.nan)
    n = len(A)

    N2c, errN2, errF = p.n2_corr, p.err_n2, p.err_flow

    # ---- vectorised (non-recursive) columns ------------------------------- #
    cumO2 = np.cumsum(R / 60.0)                              # sum of R/60, NM3

    N2pct = 100.0 - O - P - M - Nh                           # AA
    N2flow = Q * N2pct / 100.0                               # AB

    den = (O + P) * (Q - N2c)                                # shared denominator
    with np.errstate(divide="ignore", invalid="ignore"):
        coCorr = np.where(den != 0,
                          (O * (Q - N2c) + AIR * 100.0 * (N2flow - errN2)) * 100.0 / den,
                          0.0)                                # AC / AW
        co2Corr = np.where(den != 0,
                           (P * (Q - N2c) - AIR * 100.0 * (N2flow - errN2)) * 100.0 / den,
                           0.0)                               # AD / AX
    coCorr = np.clip(coCorr, None, 100.0)
    co2Corr = np.clip(co2Corr, 0.0, None)

    denom = coCorr + co2Corr
    pcrActual = np.where(denom != 0, co2Corr * 100.0 / denom, 0.0)   # AE

    p0 = (R * np.sqrt(T_O2)) / (K_PRESS * N_NOZZLES * D0 * D0)       # AF
    HcOverD0 = 4.12 * p0 - 1.86                                     # AG
    LgOverD0 = T / (100.0 * D0)                                     # AH
    hOverD0 = LgOverD0 - HcOverD0                                   # AI
    with np.errstate(invalid="ignore"):
        pcrTheo = ((0.1 * np.power(hOverD0, 0.3)) -
                   np.power(hOverD0, -0.7) + 0.01) * 100.0          # AJ
    with np.errstate(divide="ignore", invalid="ignore"):
        relPCR = np.where(np.isfinite(pcrTheo) & (pcrTheo != 0),
                          pcrActual / pcrTheo, np.nan)               # AK
    relPCRsm = _median4(relPCR)                                     # AL

    totFlowMouth = (O + P) * (Q - N2c) / 100.0                      # BA
    o2InWaste = (((totFlowMouth * coCorr / 100.0) / 2.0) +
                 (totFlowMouth * co2Corr / 100.0)) / 3600.0         # BB
    wgMouthMin = (Q - N2c) * (O + P) / (100.0 * 60.0)              # AM
    siBath = p.si_a * np.exp(-p.si_k * A)                           # BD
    dCdt = DECARB_EFF * totFlowMouth * (coCorr + co2Corr) * 12.0 / (22.4 * 3600.0 * 100.0)  # BU

    # ---- recursive (row-to-row) columns ----------------------------------- #
    o2WithSi = np.zeros(n)   # BF
    dOslag = np.full(n, np.nan)  # BG
    dFeO = np.zeros(n)       # BH
    feoWt = np.zeros(n)      # BI
    sio2Wt = np.zeros(n)     # BK
    caoDiss = np.zeros(n)    # BL
    caoWt = np.zeros(n)      # BM
    slagWt = np.zeros(n)     # BN
    caoPct = np.zeros(n)     # BO
    sio2Pct = np.zeros(n)    # BP
    feoPct = np.zeros(n)     # BQ
    basicity = np.full(n, np.nan)  # BR
    cBath = np.zeros(n)      # BV

    feoWt[0] = p.feo0
    sio2Wt[0] = p.sio20
    caoWt[0] = p.cao0
    slagWt[0] = p.cao0 + p.sio20 + p.feo0
    cBath[0] = p.c0

    def _ore_fume(i: int) -> float:
        # BE and BC are always equal, so they cancel in BG; kept for clarity.
        return p.ore_o2 if i < p.ore_fume_steps else 0.0

    for k in range(1, n):
        bf = ((siBath[k - 1] - siBath[k]) * p.wt_steel * 1000.0 / 100.0) * 22.4 / 28.0  # BF
        o2WithSi[k] = bf
        bg = (R[k - 1] / 60.0) * errF + _ore_fume(k) - o2InWaste[k] - bf - _ore_fume(k)  # BG
        dOslag[k] = bg
        dFeO[k] = bg * 72.0 / 11.2 + p.feo_offset                                        # BH
        feoWt[k] = feoWt[k - 1] + dFeO[k]                                                # BI
        sio2Wt[k] = sio2Wt[k - 1] + bf * 60.0 / 22.4                                     # BK
        caoDiss[k] = (p.lime_factor * feoPct[k - 1]) * (100.0 - feoPct[k - 1])           # BL
        caoWt[k] = caoWt[k - 1] + caoDiss[k]                                             # BM
        bn = caoWt[k] + sio2Wt[k] + feoWt[k]                                             # BN
        slagWt[k] = bn
        caoPct[k] = caoWt[k] * 100.0 / bn                                               # BO
        sio2Pct[k] = sio2Wt[k] * 100.0 / bn                                             # BP
        feoPct[k] = feoWt[k] * 100.0 / bn                                               # BQ
        basicity[k] = caoPct[k] / sio2Pct[k] if sio2Pct[k] != 0 else np.nan             # BR
        cBath[k] = cBath[k - 1] - (dCdt[k] * 100.0) / (p.wt_steel * 1000.0)             # BV

    # dOslag/dt is stored shifted by one row in the sheet (BT_n = BG_{n+1})
    dOslagShift = np.concatenate([dOslag[1:], [np.nan]])

    delTcool = np.where(np.isfinite(F) & np.isfinite(G), G - F, np.nan)   # Z (plot only)

    out = pd.DataFrame({
        "procMoment": A,           # A
        "cumO2": cumO2,            # sum R/60
        "lanceHt": T,             # T
        "o2Flow": R,              # R
        "wgFlow": Q,              # Q
        "N2pct": N2pct,           # AA
        "coCorr": coCorr,         # AC
        "co2Corr": co2Corr,       # AD
        "pcrActual": pcrActual,   # AE
        "pcrTheo": pcrTheo,       # AJ
        "relPCR": relPCR,         # AK
        "relPCRsm": relPCRsm,     # AL
        "wgMouthMin": wgMouthMin, # AM
        "totFlowMouth": totFlowMouth,  # BA
        "o2InWaste": o2InWaste,   # BB
        "siBath": siBath,         # BD
        "o2WithSi": o2WithSi,     # BF
        "dOslag": dOslag,         # BG
        "dOslagShift": dOslagShift,    # BT
        "dFeO": dFeO,             # BH
        "feoWt": feoWt,           # BI
        "sio2Wt": sio2Wt,         # BK
        "caoWt": caoWt,           # BM
        "slagWt": slagWt,         # BN
        "caoPct": caoPct,         # BO
        "sio2Pct": sio2Pct,       # BP
        "feoPct": feoPct,         # BQ
        "basicity": basicity,     # BR
        "dCdt": dCdt,             # BU
        "cBath": cBath,           # BV
        "delTcool": delTcool,     # Z
        # keep raw measured gas for the input plot
        "gasO2": M, "gasH2": Nh, "gasCO": O, "gasCO2": P,
    })
    return out
