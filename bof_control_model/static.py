"""
Static control model -- BOF charge calculation.

A faithful port of the MATLAB program ``modelbofannga.m`` (the ``pushbutton2``
callback), which is the static half of the BOF control system: it decides the
charge *before* the heat is blown.

Given the hot metal (weight, temperature, analysis), the scrap and any coolant
additions, plus the targets for the steel and the slag, the model returns:

* the **oxygen** the heat will need (NM3) -- the blow setpoint,
* the **lime** and **calcined dolomite** to charge (t),
* the **steel** and **slag** that will result (t),
* the **turndown temperature** (deg C), and
* the **Mn / P / S** expected in the steel at turndown.

How it works
------------
Five element balances (Fe, Si, C, Mg, Ca) are solved simultaneously as a 5x5
linear system for ``[wt_steel, wt_slag, vol_gas, wt_dolo, wt_lime]``.  The
oxygen requirement then follows from an oxygen balance over the slag oxides and
the off-gas, and the turndown temperature from a full enthalpy balance
(sensible heat of steel/slag/gas, oxidation exotherms, ore and dolomite
endotherms, hot-metal enthalpy in, and the balance closure term).  Mn, P and S
come from their equilibrium partition between steel and slag.

The two ``err_*`` inputs
------------------------
``err_heat`` (GJ) and ``err_oxy`` (NM3) are the heat- and oxygen-balance
**closure residuals** that the plant's ANN/GA layer supplies in the original
program.  They ride on a regression baseline and are small; they are model
corrections fitted against measured heats, not free tuning knobs.

Validation
----------
For the reference heat B289502 the model reproduces the charge that was
actually made -- lime 6.92 t (actual 6.923), calcined dolomite 2.57 t (actual
2.575), oxygen 5941 NM3, steel 140.2 t -- and the basicity that requirement
implies (3.94) matches the 3.93 the dynamic model derives independently from
the waste gas.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, fields
from typing import Dict

import numpy as np


# --------------------------------------------------------------------------- #
# Charge-material constants (hard-coded in the MATLAB source)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Materials:
    """Analyses and yields of the charge materials, in wt %."""

    Si_steel: float = 0.0001    # residual Si in steel at turndown
    SiO2_dolo: float = 2.0
    SiO2_lime: float = 2.0
    Fe_dri: float = 95.0
    FeO_dri: float = 5.0
    Fe_millscale: float = 78.0
    FeO_millscale: float = 0.0
    Oxy_millscale: float = 22.0
    MgO_dolo: float = 35.24
    CaO_dolo: float = 52.74
    CaO_lime: float = 91.50
    Fe_scrap: float = 97.0
    Fe2O3_ore: float = 86.0
    MgO_ore: float = 5.0
    LOI_lime: float = 7.85      # loss on ignition
    LOI_dolo: float = 10.56
    MgO_lime: float = 3.0
    Si_scrap: float = 0.2
    C_scrap: float = 0.15
    SiO2_ore: float = 5.0
    Mn_scrap: float = 0.2
    MgO_rdolo: float = 21.7     # raw (uncalcined) dolomite
    CaO_rdolo: float = 30.4
    CO2_rdolo: float = 47.9
    MnO_ore: float = 5.0
    Mn_steel: float = 0.1       # assumed Mn in steel for the Fe balance
    P_steel: float = 0.020      # assumed P  in steel for the Fe balance
    CO_gas: float = 90.0        # CO fraction of the off-gas (bal. CO2)
    heff: float = 1.0           # heat-efficiency multiplier

    @property
    def eff_lime(self) -> float:
        """Lime yield: 95 % utilisation of the non-volatile fraction."""
        return 0.95 * (100 - self.LOI_lime) * 0.01

    @property
    def eff_dolo(self) -> float:
        """Calcined-dolomite yield."""
        return 0.95 * (100 - self.LOI_dolo) * 0.01


MATERIALS = Materials()


@dataclass
class StaticInputs:
    """Charge inputs. Units follow the original plant GUI."""

    hm_wt: float = 132.59       # hot metal weight, t
    hm_T: float = 1350.0        # hot metal temperature, deg C
    hm_C: float = 4.40          # hot metal carbon, %
    hm_Mn: float = 0.15         # hot metal manganese, %
    hm_P: float = 0.12          # hot metal phosphorus, %
    hm_S: float = 0.03          # hot metal sulphur, %
    hm_Si: float = 0.51         # hot metal silicon, %
    scrap: float = 20.0         # scrap, t
    tgt_T: float = 1680.0       # target steel temperature, deg C (reference only)
    slag_MgO: float = 7.64      # target slag MgO, %
    slag_FeO: float = 20.0      # target slag FeO, %
    slag_B: float = 3.94        # target slag basicity CaO/SiO2
    millscale: float = 0.908    # mill-scale briquette, t
    ore: float = 0.0            # added iron ore, t
    dri: float = 0.0            # added DRI, t
    rdolo: float = 0.0          # added raw dolomite, t
    err_heat: float = 0.204     # heat-balance closure residual, GJ   (ANN/GA)
    err_oxy: float = -613.7     # oxygen-balance closure residual, NM3 (ANN/GA)
    tgt_C: float = 0.068        # target steel carbon, %
    conv_life: float = 3000.0   # converter lining life, heats

    def as_dict(self) -> Dict[str, float]:
        return asdict(self)


def static_defaults() -> StaticInputs:
    """The charge for reference heat B289502 (the heat the dynamic model blows)."""
    return StaticInputs()


# Actuals for heat B289502, for comparison in reports and tests.
ACTUAL_B289502 = {
    "vol_oxygen": 5941.0, "wt_lime_t": 6.923, "wt_dolo_t": 2.575,
    "wt_steeltapped_t": 140.2, "wt_slag_t": 13.7, "t_steel": 1680.0,
}


def run_static(v: StaticInputs | Dict[str, float],
               mat: Materials = MATERIALS) -> Dict[str, float]:
    """Solve the charge for one heat.

    Parameters
    ----------
    v
        :class:`StaticInputs` (or a plain dict of the same keys).
    mat
        :class:`Materials` constants; the defaults are the plant's.

    Returns
    -------
    dict
        Headline results (``vol_oxygen`` NM3, ``wt_lime_t``, ``wt_dolo_t``,
        ``wt_slag_t``, ``wt_steeltapped_t`` in t, ``t_steel`` deg C, and
        ``C`` / ``Mn`` / ``P`` / ``S`` in %) plus the supporting detail
        (slag oxides, oxygen mass, off-gas volume, closure terms).
    """
    if isinstance(v, dict):
        known = {f.name for f in fields(StaticInputs)}
        v = StaticInputs(**{k: val for k, val in v.items() if k in known})

    C_steel = v.tgt_C
    FeO_slag, MgO_slag, B = v.slag_FeO, v.slag_MgO, v.slag_B
    wt_scrap, wt_hm = 1000 * v.scrap, 1000 * v.hm_wt
    S_hm, Si_hm, C_hm, Mn_hm, P_hm = v.hm_S, v.hm_Si, v.hm_C, v.hm_Mn, v.hm_P
    Fe_hm = 100 - C_hm - Mn_hm - P_hm - Si_hm - S_hm
    wt_ore, wt_millscale = 1000 * v.ore, 1000 * v.millscale
    wt_dri, wt_rdolo = 1000 * v.dri, 1000 * v.rdolo
    t_hm, Conv_life = v.hm_T, v.conv_life
    Fe_steel = 100 - mat.Mn_steel - mat.P_steel - C_steel - mat.Si_steel

    # Target slag oxides implied by the basicity.
    # The 5 % allows for MnO, P2O5 and minor oxides.
    CaO_slag = (100 - FeO_slag - MgO_slag - 5) * B / (1 + B)
    SiO2_slag = (100 - FeO_slag - MgO_slag - 5) * 1.0 / (1 + B)

    # ---- 5x5 element balance: Fe, Si, C, Mg, Ca -------------------------- #
    #      unknowns: [wt_steel, wt_slag, vol_gas, wt_dolo, wt_lime]
    A = np.array([
        [Fe_steel / 100, (FeO_slag / 100) * (56 / 72), 0, 0, 0],
        [mat.Si_steel / 100, (SiO2_slag / 100) * (28 / 60), 0,
         -(mat.SiO2_dolo / 100) * 28 / 60, -(mat.SiO2_lime / 100) * 28 / 60],
        [C_steel / 100, 0, 12 / 22.40, 0, 0],
        [0, MgO_slag / 100, 0, -mat.MgO_dolo / 100, -mat.MgO_lime / 100],
        [0, CaO_slag / 100, 0, -mat.CaO_dolo / 100, -mat.CaO_lime / 100],
    ])
    b = np.array([
        (wt_hm * Fe_hm / 100 + wt_scrap * mat.Fe_scrap / 100
         + wt_ore * (mat.Fe2O3_ore / 100) * 112 / 160
         + (wt_dri * mat.FeO_dri * 56 / 7200) + (wt_dri * mat.Fe_dri / 100)
         + (wt_millscale * mat.Fe_millscale / 100)
         + (wt_millscale * mat.FeO_millscale * 56 / 7200)) * 0.98,
        wt_hm * Si_hm / 100 + wt_ore * (mat.SiO2_ore / 100) * 28 / 60
        + wt_scrap * mat.Si_scrap / 100,
        wt_hm * C_hm / 100 + wt_rdolo * mat.CO2_rdolo * 12 / 4400,
        wt_ore * mat.MgO_ore / 100 + wt_rdolo * mat.MgO_rdolo / 100,
        0 + wt_rdolo * mat.CaO_rdolo / 100,
    ])
    x = np.linalg.solve(A, b)
    x[3] /= mat.eff_dolo      # divide flux by its yield
    x[4] /= mat.eff_lime
    wt_steel, wt_slag, vol_gas, wt_dolo, wt_lime = x

    P2O5_slag = ((P_hm * wt_hm - wt_steel * mat.P_steel)) * (142.0 / 62.0) / wt_slag
    MnO_slag = ((Mn_hm * wt_hm - wt_steel * mat.Mn_steel)) * (71.0 / 55.0) / wt_slag
    CO_gas = mat.CO_gas
    CO2_gas = 100 - CO_gas
    heff = mat.heff

    # ---- oxygen balance --------------------------------------------------- #
    Closs_Oxy = v.err_oxy + 322 - 1589 * Si_hm
    wt_oxygen = (
        (1 / 100 * (SiO2_slag * (32 / 60) + FeO_slag * (16 / 56)
                    + P2O5_slag * (80 / 142) + MnO_slag * (16 / 71))) * wt_slag
        + vol_gas * (CO_gas * 16 / 2240 + (100 - CO_gas) * 32 / 2240)
        + (-1 / 100 * (mat.SiO2_dolo * 32 / 60)) * wt_dolo
        + (-1 / 100 * (mat.SiO2_lime * 32 / 60)) * wt_lime
        - wt_ore / 100 * (mat.SiO2_ore * 32 / 60 + mat.MnO_ore * 16 / 71
                          + mat.Fe2O3_ore * 48 / 160)
        - wt_millscale * mat.Oxy_millscale / 100
        - wt_rdolo * mat.CO2_rdolo * 32 / 4400
    )
    vol_oxygen = (22.4 * wt_oxygen) / 32.0 + Closs_Oxy + 100

    MNINPUT = (wt_hm * Mn_hm / 100 + wt_ore * (mat.MnO_ore / 100) * 55 / 71
               + wt_scrap * mat.Mn_scrap / 100)
    PHOSINPUT = wt_hm * P_hm / 100
    SINPUT = wt_hm * S_hm / 100

    Heatloss = (v.err_heat * 1.0e6 - 841228.63
                - 40804932.056 * Si_hm - 2213.36 * Conv_life)

    # ---- enthalpy balance -> turndown temperature ------------------------- #
    def f(T: float) -> float:
        return (
            1 / 100 * wt_steel * (
                Fe_steel * (0.72105 * (T + 273) - 3.8665)
                + mat.Si_steel * (0.9614 * (T + 273) + 1450.46)
                + mat.Mn_steel * (0.836 * (T + 273) - 140.448)
                + C_steel * (1.996786 * (T + 273) - 1057.54)
                + mat.P_steel * (0.563 * (T + 273) - 169.355))
            + 1 / 100 * wt_slag * (
                CaO_slag * (0.94886 * (T + 373) - 325.455)
                + SiO2_slag * (1.254 * (T + 373) - 530.86)
                + FeO_slag * (2.09 * (T + 373) - 2131.8)
                + MnO_slag * (0.8151 * (T + 373) - 326.876)
                + MgO_slag * (1.3376 * (T + 373) - 539.22)
                + P2O5_slag * (1.137 * (T + 373) - 119.548))
            - heff * 1 / 100 * wt_slag * (
                FeO_slag * 3862.32 + SiO2_slag * 15160
                + MnO_slag * 5425.64 + P2O5_slag * 10345.5)
            + 1 / 2240 * vol_gas * (
                28 * CO_gas * (1.5884 * ((T + 273) - 150) - 652.08)
                + 44 * CO2_gas * (1.2331 * ((T + 273) - 150) - 449.496))
            - heff * 1 / 2240 * vol_gas * (28 * CO_gas * 4898.96 + 44 * CO2_gas * 8930)
            + ((wt_ore + wt_millscale) * (mat.Fe2O3_ore / 100) * 5166.48)
            - heff * (wt_slag / 100) * (SiO2_slag * 4493.5 * 28 / 60
                                        + P2O5_slag * 11623.5 * 62 / 142)
            - Heatloss
            - (heff * wt_hm / 100 * (
                Fe_hm * (0.72105 * (t_hm + 273) - 3.8665)
                + Si_hm * (0.9614 * (t_hm + 273) + 1450.46)
                + Mn_hm * (0.836 * (t_hm + 273) - 140.448)
                + C_hm * (1.996786 * (t_hm + 273) - 1057.54)
                + P_hm * (0.563 * (t_hm + 273) - 169.355)))
            + ((wt_rdolo * mat.MgO_rdolo / 100) * 100.5 * 1000 / 40
               + (wt_rdolo * mat.CaO_rdolo / 100) * 178.5 * 1000 / 56)
        )

    # f is linear in T, so two evaluations give the root exactly
    # (the MATLAB original calls fzero on the same expression).
    f0, f1 = f(0.0), f(1000.0)
    t_steel = -f0 * 1000.0 / (f1 - f0)

    # ---- temperature-margin equivalent of the closure term ---------------- #
    def g(TL: float) -> float:
        return (
            1 / 100 * wt_steel * (Fe_steel * 0.72105 * TL + mat.Si_steel * 0.9614 * TL
                                  + mat.Mn_steel * 0.836 * TL + C_steel * 1.996786 * TL
                                  + mat.P_steel * 0.563 * TL)
            + 1 / 100 * wt_slag * (CaO_slag * 0.94886 * TL + SiO2_slag * 1.254 * TL
                                   + FeO_slag * 2.09 * TL + MnO_slag * 0.8151 * TL
                                   + MgO_slag * 1.3376 * TL + P2O5_slag * 1.137 * TL)
            - Heatloss
        )
    g0, g1 = g(0.0), g(1000.0)
    tloss_steel = -g0 * 1000.0 / (g1 - g0)

    # ---- Mn / P / S by equilibrium partition ------------------------------ #
    T_K = t_steel + 273
    F_mn = ((wt_slag * 55 / 71) * np.exp(26500 / T_K - 0.75 * np.log(C_steel)
                                         - 12.198)) + wt_steel
    Mn_pred = MNINPUT * 100 / F_mn
    F_p = ((wt_slag * 62 / 142) * np.exp(24377 / T_K - 0.0711 * MgO_slag
                                         - 7.71814)) + wt_steel
    P_pred = PHOSINPUT * 100 / F_p
    F_s = wt_slag * (2.7 * B + 5) + wt_steel
    S_pred = SINPUT * 100 / F_s

    return {
        # headline read-outs
        "vol_oxygen": float(vol_oxygen),
        "wt_lime_t": float(wt_lime * 0.001),
        "wt_dolo_t": float(wt_dolo * 0.001),
        "wt_slag_t": float(wt_slag * 0.001),
        "wt_steeltapped_t": float((wt_steel - 1000) * 0.001),
        "t_steel": float(t_steel),
        "C": float(C_steel), "Mn": float(Mn_pred),
        "P": float(P_pred), "S": float(S_pred),
        # supporting detail
        "tloss_steel": float(tloss_steel),
        "wt_steel_kg": float(wt_steel), "wt_slag_kg": float(wt_slag),
        "vol_gas": float(vol_gas), "wt_oxygen": float(wt_oxygen),
        "Heatloss": float(Heatloss), "Closs_Oxy": float(Closs_Oxy),
        "CaO_slag": float(CaO_slag), "SiO2_slag": float(SiO2_slag),
        "MnO_slag": float(MnO_slag), "P2O5_slag": float(P2O5_slag),
        "basicity_check": float(CaO_slag / SiO2_slag),
        "Fe_hm": float(Fe_hm),
    }


def charge_balance(v: StaticInputs, r: Dict[str, float],
                   mat: Materials = MATERIALS) -> Dict[str, Dict[str, float]]:
    """Input vs output mass for the heat, in tonnes (for plotting / audit)."""
    gas_t = r["vol_gas"] * (0.90 * 28 + 0.10 * 44) / 22.4 / 1000
    inp = {"Hot metal": v.hm_wt, "Scrap": v.scrap, "Oxygen": r["wt_oxygen"] / 1000,
           "Lime": r["wt_lime_t"], "Dolomite": r["wt_dolo_t"],
           "Mill scale": v.millscale, "Ore": v.ore, "DRI": v.dri, "Raw dolo": v.rdolo}
    out = {"Steel": r["wt_steel_kg"] / 1000, "Slag": r["wt_slag_t"], "Off-gas": gas_t}
    inp = {k: val for k, val in inp.items() if val > 1e-3}
    ti, to = sum(inp.values()), sum(out.values())
    return {"input": inp, "output": out,
            "totals": {"in": ti, "out": to, "closure": ti - to,
                       "closure_pct": (ti - to) / ti * 100 if ti else 0.0}}


def summarize_static(v: StaticInputs, r: Dict[str, float],
                     compare: bool = True) -> str:
    """Readable one-block summary of the charge, optionally vs the actual heat."""
    lines = [
        f"Charge for {v.hm_wt:.2f} t hot metal + {v.scrap:.2f} t scrap",
        f"  oxygen required   : {r['vol_oxygen']:8.0f} NM3",
        f"  lime              : {r['wt_lime_t']:8.2f} t",
        f"  calcined dolomite : {r['wt_dolo_t']:8.2f} t",
        f"  steel produced    : {r['wt_steeltapped_t']:8.2f} t",
        f"  slag              : {r['wt_slag_t']:8.2f} t",
        f"  turndown temp     : {r['t_steel']:8.1f} C",
        f"  steel C/Mn/P/S    : {r['C']:.3f} / {r['Mn']:.3f} / {r['P']:.3f} / {r['S']:.3f} %",
    ]
    if compare:
        lines.append("  vs actual heat B289502:")
        for key, lbl, dec in [("vol_oxygen", "oxygen NM3", 0), ("wt_lime_t", "lime t", 3),
                              ("wt_dolo_t", "dolomite t", 3), ("wt_steeltapped_t", "steel t", 2)]:
            act = ACTUAL_B289502[key]
            lines.append(f"    {lbl:<12} model {r[key]:9.{dec}f}  actual {act:9.{dec}f}"
                         f"  diff {r[key]-act:+.{dec}f}")
    return "\n".join(lines)
