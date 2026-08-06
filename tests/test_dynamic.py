"""
Validation tests -- assert the Python engine reproduces the known checkpoints
of reference heat B289502 (the same numbers verified against the workbook and
the control-room GUI).

Run with::

    python -m pytest -q          # if pytest is installed
    python tests/test_validation.py   # plain-python fallback
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

# allow running this file directly (python tests/test_validation.py)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bof_control_model import load_reference, run_model, compute_risk


def _load():
    s = run_model(load_reference())
    r = compute_risk(s)
    return s, r


def test_end_state():
    s, _ = _load()
    assert len(s) == 903
    assert abs(s["cBath"].iloc[-1] - 0.0681) < 1e-3          # final carbon %
    assert abs(s["slagWt"].iloc[-1] / 1000 - 13.7) < 0.2     # final slag t
    assert abs(s["basicity"].iloc[-1] - 3.93) < 0.05         # final basicity
    assert abs(s["cumO2"].iloc[-1] - 5941) < 2               # cumulative O2 NM3


def test_peak_decarb():
    s, _ = _load()
    peak = s["dCdt"].idxmax()
    assert abs(s["dCdt"].max() - 10.16) < 0.05
    assert abs(s["cumO2"].iloc[peak] - 2969) < 5


def test_feo_at_2500():
    s, _ = _load()
    i = int(np.argmax(s["cumO2"].to_numpy() >= 2500))
    assert abs(s["feoPct"].iloc[i] - 22.95) < 0.1


def test_no_nan_leak():
    s, _ = _load()
    for col in ("feoPct", "cBath", "basicity"):
        assert np.isfinite(s[col].to_numpy()[4:]).all()


def test_dryblow_window():
    s, r = _load()
    assert r["watch_idx"] >= 0 and r["risk_idx"] >= 0
    watch_o2 = s["cumO2"].iloc[r["watch_idx"]]
    risk_o2 = s["cumO2"].iloc[r["risk_idx"]]
    assert 1900 < watch_o2 < 2300        # ~2100 NM3
    assert 2600 < risk_o2 < 3100         # ~2870 NM3, inside 2500-4000 window


if __name__ == "__main__":
    fns = [test_end_state, test_peak_decarb, test_feo_at_2500,
           test_no_nan_leak, test_dryblow_window]
    for fn in fns:
        fn()
        print(f"PASS  {fn.__name__}")
    print("All validation checks passed.")
