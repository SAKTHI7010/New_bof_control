"""
Bridge between the validated bof_control_model engine and the GUI.

Holds the current heat (measured inputs, computed series, risk state) and
recomputes when Model-tab parameters change.  Also wraps the static charge
calculation.  The GUI never touches the engine directly - it goes through here.
"""
from __future__ import annotations
import numpy as np

import bof_control_model as m
from bof_control_model.dynamic import ModelParams
from bof_control_model.detector import RiskParams


# ------- default parameter dictionaries exposed on the Model tab -------
# (values reproduce the validated workbook; see engine dataclasses)
def default_model_params() -> dict:
    p = ModelParams()
    return dict(wt_steel=p.wt_steel, lime_factor=p.lime_factor, err_flow=p.err_flow,
                n2_corr=p.n2_corr, err_n2=p.err_n2,
                feo0=p.feo0, sio20=p.sio20, cao0=p.cao0, c0=p.c0,
                si_a=p.si_a, si_k=p.si_k)


def default_risk_params() -> dict:
    r = RiskParams()
    return dict(feo_hi=r.feo_hi, feo_lo=r.feo_lo, dos_floor=r.dos_floor,
                dc_lo=r.dc_lo, dc_hi=r.dc_hi, rel_hi=r.rel_hi, rel_lo=r.rel_lo,
                watch=r.watch, risk=r.risk, wg_lo=r.wg_lo, wg_hi=r.wg_hi)


class Heat:
    """The currently loaded heat and its computed state."""

    def __init__(self):
        self.name = "B289502"
        self.model_params = default_model_params()
        self.risk_params = default_risk_params()
        self.inputs = m.load_reference()
        self._recompute()

    # -- computation --------------------------------------------------
    def _recompute(self):
        mp = ModelParams(**self.model_params)
        self.series = m.run_model(self.inputs, mp)
        rp = RiskParams(**self.risk_params)
        self.risk = m.compute_risk(self.series, rp)
        self.n = len(self.series)
        # cache numpy columns for fast per-frame access
        s = self.series
        self.col = {c: np.asarray(s[c].values, dtype=float) for c in s.columns}
        self.score = np.asarray(self.risk["score_sm"], dtype=float)
        self.lvl = np.asarray(self.risk["level"], dtype=int)
        self.advisory = m.summarize(self.series, self.risk)

    def apply_model_params(self, d: dict):
        self.model_params.update(d)
        self._recompute()

    def apply_risk_params(self, d: dict):
        self.risk_params.update(d)
        rp = RiskParams(**self.risk_params)
        self.risk = m.compute_risk(self.series, rp)
        self.score = np.asarray(self.risk["score_sm"], dtype=float)
        self.lvl = np.asarray(self.risk["level"], dtype=int)
        self.advisory = m.summarize(self.series, self.risk)

    def reset_model_defaults(self):
        self.model_params = default_model_params()
        self._recompute()

    def reset_risk_defaults(self):
        self.risk_params = default_risk_params()
        self.apply_risk_params({})

    def load_inputs(self, df, name="IMPORTED"):
        self.name = name
        self.inputs = df
        self._recompute()

    # -- convenience --------------------------------------------------
    @property
    def cumO2(self):
        return self.col["cumO2"]

    def cum_at(self, idx: int) -> float:
        return float(self.col["cumO2"][idx])

    def watch_cum(self):
        i = self.risk["watch_idx"]
        return None if i is None else float(self.col["cumO2"][i])

    def risk_cum(self):
        i = self.risk["risk_idx"]
        return None if i is None else float(self.col["cumO2"][i])


# ------- static charge model -----------------------------------------
class Charge:
    """Wraps the static charge-calculation model."""

    def __init__(self):
        self.inp = m.static_defaults()
        self.result = None
        self.balance = None
        self.actual = m.ACTUAL_B289502
        self.compute()

    def compute(self):
        self.result = m.run_static(self.inp)
        self.balance = m.charge_balance(self.inp, self.result)
        return self.result

    def set_field(self, name, value):
        setattr(self.inp, name, value)

    def reset(self):
        self.inp = m.static_defaults()
        self.compute()
