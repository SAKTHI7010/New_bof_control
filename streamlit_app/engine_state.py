"""
Shared session state for the BOF Streamlit app.

Wraps Heat + Charge in a single object stored in st.session_state so every
page sees the same engine state without re-constructing it each rerun.
"""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st
from bof_gui.engine_bridge import Heat, Charge


class AppState:
    def __init__(self):
        self.heat: Heat = Heat()
        self.charge: Charge = Charge()
        self.idx: int = 0
        self.blow_target: float | None = None


def get_state() -> AppState:
    if "bof_state" not in st.session_state:
        st.session_state["bof_state"] = AppState()
    return st.session_state["bof_state"]
