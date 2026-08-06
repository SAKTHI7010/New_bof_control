"""
Loading measured heats and exporting computed results.

Two input formats are supported:

* **CSV** -- the same contract used by the control-room GUI: a header row and
  one row per second.  Column names are matched flexibly.
* **Excel** -- the original program-sequence workbook; the measured columns are
  read straight from the named sheet (default ``B289502``).

The bundled reference heat lives at ``data/heat_B289502.csv`` and lets the whole
package run with no external files.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

# Map workbook column letter -> list of accepted CSV header aliases.
_CSV_ALIASES: Dict[str, tuple] = {
    "A": ("proc", "proc_s", "process", "time", "t"),
    "R": ("lo2flow", "o2flow", "lance_o2", "o2_flow", "loflow"),
    "S": ("ro2flow", "o2flow_right"),
    "M": ("waste_o2", "o2", "o2_pct"),
    "N": ("waste_h2", "h2", "h2_pct"),
    "O": ("waste_co", "co", "co_pct"),
    "P": ("waste_co2", "co2", "co2_pct"),
    "Q": ("waste_flow", "flow", "wg_flow", "wastegas_flow"),
    "T": ("lance_height", "lance", "lance_cm", "height"),
}

_REQUIRED = ("A", "R", "M", "O", "P", "Q", "T")


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a heat log from CSV into the letter-keyed frame the engine expects."""
    df = pd.read_csv(path)
    lower = {c.lower().strip(): c for c in df.columns}
    cols: Dict[str, np.ndarray] = {}
    for letter, aliases in _CSV_ALIASES.items():
        for a in aliases:
            if a in lower:
                cols[letter] = pd.to_numeric(df[lower[a]], errors="coerce").to_numpy(float)
                break
    missing = [c for c in _REQUIRED if c not in cols]
    if missing:
        raise ValueError(
            f"CSV missing required columns for {missing}. "
            f"Expected header like: proc,LO2flow,waste_O2,waste_H2,"
            f"waste_CO,waste_CO2,waste_flow,lance_height"
        )
    cols.setdefault("N", np.zeros_like(cols["A"]))
    out = pd.DataFrame(cols).dropna(subset=["A"]).reset_index(drop=True)
    return out


def load_excel(path: str | Path, sheet: str = "B289502",
               first_row: int = 2, last_row: int = 904) -> pd.DataFrame:
    """Read the measured columns from the original program-sequence workbook.

    Only the measured input columns are read (A, F, G, L, M, N, O, P, Q, R, S, T);
    everything else is recomputed by the engine.  Rows below ``last_row`` in the
    source contain junk-filled constants and are ignored.
    """
    import openpyxl  # local import; optional dependency

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet]
    letters = ["A", "F", "G", "L", "M", "N", "O", "P", "Q", "R", "S", "T"]
    data: Dict[str, list] = {c: [] for c in letters}
    for row in ws.iter_rows(min_row=first_row, max_row=last_row,
                            min_col=1, max_col=20, values_only=True):
        # openpyxl gives a tuple indexed A=0, B=1, ...
        idx = {ch: ord(ch) - ord("A") for ch in letters}
        if row[0] is None:
            continue
        for c in letters:
            v = row[idx[c]]
            data[c].append(float(v) if isinstance(v, (int, float)) else np.nan)
    wb.close()
    return pd.DataFrame(data)


def load_reference() -> pd.DataFrame:
    """Load the bundled reference heat B289502."""
    here = Path(__file__).resolve().parent.parent
    return load_csv(here / "data" / "heat_B289502.csv")


# Column order for the exported results file.
_EXPORT_COLS = [
    ("procMoment", "proc_s"), ("cumO2", "cumO2_NM3"), ("o2Flow", "O2flow"),
    ("lanceHt", "lance_cm"), ("gasO2", "waste_O2"), ("gasH2", "waste_H2"),
    ("gasCO", "waste_CO"), ("gasCO2", "waste_CO2"), ("wgFlow", "waste_flow"),
    ("coCorr", "CO_corr"), ("co2Corr", "CO2_corr"), ("pcrActual", "PCR_actual"),
    ("pcrTheo", "PCR_theo"), ("relPCR", "RelPCR"), ("relPCRsm", "RelPCR_sm"),
    ("cBath", "C_pct"), ("siBath", "Si_pct"), ("feoPct", "FeO_pct"),
    ("caoPct", "CaO_pct"), ("sio2Pct", "SiO2_pct"), ("basicity", "basicity"),
    ("slagWt", "slag_kg"), ("dCdt", "dCdt"), ("dOslag", "dOslag"),
]


def export_results(series: pd.DataFrame, risk: Dict[str, object],
                   path: str | Path) -> Path:
    """Write a full audit-trail CSV (inputs + all derived columns + risk)."""
    out = pd.DataFrame({dst: series[src] for src, dst in _EXPORT_COLS})
    out["risk_score"] = risk["score_sm"]
    lvl = risk["level"]
    out["risk_level"] = np.where(lvl == 2, "RISK", np.where(lvl == 1, "WATCH", "OK"))
    path = Path(path)
    out.to_csv(path, index=False, float_format="%.4f")
    return path
