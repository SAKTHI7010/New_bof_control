"""
Validation tests for the static charge model.

The reference heat B289502 is the anchor: the model must reproduce the charge
that was actually made for that heat, and must agree with the dynamic model on
the slag basicity -- two independent balances arriving at the same number.

Run with::

    python -m pytest -q
    python tests/test_static.py        # plain-python fallback
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bof_control_model import (static_defaults, run_static, charge_balance,
                              ACTUAL_B289502, StaticInputs, load_reference,
                              run_model)


def test_reference_charge_matches_actual():
    """The charge the model asks for is the charge that was actually made."""
    r = run_static(static_defaults())
    assert abs(r["vol_oxygen"] - ACTUAL_B289502["vol_oxygen"]) < 1.0
    assert abs(r["wt_lime_t"] - ACTUAL_B289502["wt_lime_t"]) < 0.02
    assert abs(r["wt_dolo_t"] - ACTUAL_B289502["wt_dolo_t"]) < 0.02
    assert abs(r["wt_steeltapped_t"] - ACTUAL_B289502["wt_steeltapped_t"]) < 0.05
    assert abs(r["t_steel"] - ACTUAL_B289502["t_steel"]) < 1.0


def test_basicity_agrees_with_dynamic_model():
    """Static charge basicity == dynamic waste-gas basicity, independently derived."""
    r = run_static(static_defaults())
    static_v = r["basicity_check"]
    dyn = run_model(load_reference())
    dynamic_v = float(dyn["basicity"].iloc[-1])
    assert abs(static_v - 3.94) < 0.02
    assert abs(dynamic_v - 3.93) < 0.02
    assert abs(static_v - dynamic_v) < 0.05


def test_slag_oxides_sum_correctly():
    v = static_defaults()
    r = run_static(v)
    # CaO + SiO2 + FeO + MgO + the 5 % minors allowance = 100
    total = r["CaO_slag"] + r["SiO2_slag"] + v.slag_FeO + v.slag_MgO + 5.0
    assert abs(total - 100.0) < 1e-9
    assert abs(r["CaO_slag"] / r["SiO2_slag"] - v.slag_B) < 1e-9


def test_turndown_chemistry_plausible():
    r = run_static(static_defaults())
    assert abs(r["C"] - 0.068) < 1e-9        # target carbon is passed through
    assert 0.0 < r["Mn"] < 0.30
    assert 0.0 < r["P"] < 0.06
    assert 0.0 < r["S"] < 0.05


def test_charge_balance_closes():
    v = static_defaults()
    r = run_static(v)
    bal = charge_balance(v, r)
    # input and output mass should agree to a few percent
    assert abs(bal["totals"]["closure_pct"]) < 6.0
    assert bal["totals"]["in"] > 150.0


def test_more_hot_metal_gives_more_steel():
    base = run_static(StaticInputs(hm_wt=132.59))
    more = run_static(StaticInputs(hm_wt=138.0))
    assert more["wt_steeltapped_t"] > base["wt_steeltapped_t"]
    assert more["vol_oxygen"] > base["vol_oxygen"]     # more carbon to burn


def test_higher_basicity_needs_more_lime():
    lo = run_static(StaticInputs(slag_B=3.0))
    hi = run_static(StaticInputs(slag_B=4.5))
    assert hi["wt_lime_t"] > lo["wt_lime_t"]


def test_dict_input_accepted():
    r1 = run_static(static_defaults())
    r2 = run_static(static_defaults().as_dict())
    assert abs(r1["vol_oxygen"] - r2["vol_oxygen"]) < 1e-9


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"All {len(fns)} static-model checks passed.")
