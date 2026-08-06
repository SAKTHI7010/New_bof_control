"""
BOF Integrated Control Model -- static charge calculation + dynamic blow control.

Two models, one package:

**Static model** (:mod:`bof_control_model.static`) -- decides the charge *before*
the heat. Solves a simultaneous mass and enthalpy balance to give the oxygen,
lime and calcined dolomite to charge, the steel and slag that result, the
turndown temperature and the expected Mn/P/S. Ported from the plant's MATLAB
program ``modelbofannga.m``.

**Dynamic model** (:mod:`bof_control_model.dynamic`) -- follows the blow *during*
the heat from the measured waste gas, reconstructing post-combustion, slag
chemistry and bath composition second by second, and flags a dry blow in time to
raise the lance (:mod:`bof_control_model.detector`).

The two meet at the oxygen setpoint: the static model says how much oxygen the
heat needs, and the dynamic model tracks the blow against it.

Typical use
-----------
>>> from bof_control_model import (static_defaults, run_static, summarize_static,
...                                load_reference, run_model, compute_risk, summarize)
>>> # 1. static: what charge does this heat need?
>>> v = static_defaults()
>>> charge = run_static(v)
>>> print(summarize_static(v, charge))
>>> # 2. dynamic: follow the blow against that oxygen setpoint
>>> series = run_model(load_reference())
>>> print(summarize(series, compute_risk(series)))
"""

from .dynamic import ModelParams, run_model, REQUIRED_INPUTS
from .detector import RiskParams, compute_risk, summarize
from .static import (StaticInputs, Materials, MATERIALS, ACTUAL_B289502,
                     run_static, static_defaults, charge_balance, summarize_static)
from .dataio import load_csv, load_excel, load_reference, export_results
from .plots import figure_deck, charge_figure

__version__ = "2.0.0"
__all__ = [
    # dynamic
    "ModelParams", "run_model", "REQUIRED_INPUTS",
    "RiskParams", "compute_risk", "summarize",
    # static
    "StaticInputs", "Materials", "MATERIALS", "ACTUAL_B289502",
    "run_static", "static_defaults", "charge_balance", "summarize_static",
    # io / plots
    "load_csv", "load_excel", "load_reference", "export_results",
    "figure_deck", "charge_figure",
]
