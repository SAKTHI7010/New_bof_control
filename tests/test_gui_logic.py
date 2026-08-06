"""Headless checks of the GUI's model wiring (no Tk display required)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bof_control_model import (static_defaults, run_static, charge_balance,
                               load_reference, run_model, compute_risk, ACTUAL_B289502)

def test_charge_matches_actual():
    r = run_static(static_defaults())
    assert abs(r["wt_lime_t"] - ACTUAL_B289502["wt_lime_t"]) < 0.05
    assert abs(r["vol_oxygen"] - ACTUAL_B289502["vol_oxygen"]) < 30
    print("PASS charge reproduces B289502")

def test_charge_balance_shape():
    v = static_defaults(); r = run_static(v); cb = charge_balance(v, r)
    assert set(cb) == {"input", "output", "totals"}
    assert cb["input"] and cb["output"]
    print("PASS charge-balance structure")

def test_blow_and_risk():
    s = run_model(load_reference()); rk = compute_risk(s)
    assert len(s) == 903
    assert 3.5 < s["basicity"].iloc[-1] < 4.5
    assert rk["watch_idx"] >= 0 and rk["risk_idx"] > rk["watch_idx"]
    print("PASS blow trajectory + dry-blow crossings")

def test_cross_validation():
    v = static_defaults(); s = run_model(load_reference())
    assert abs(v.slag_B - s["basicity"].iloc[-1]) < 0.05
    print("PASS cross-model basicity agreement")

if __name__ == "__main__":
    for fn in [test_charge_matches_actual, test_charge_balance_shape,
               test_blow_and_risk, test_cross_validation]:
        fn()
    print("all GUI-logic checks passed")
