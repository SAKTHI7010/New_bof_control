"""BOF Control Suite -- desktop (Tkinter) application.

A shop-floor console for the basic-oxygen converter: static charge calculation,
dynamic blow monitoring, dry-blow detection and live model validation, built on
the validated :mod:`bof_control_model` engine.

Run with::

    python run.py
"""
from .app import BOFApp, main

__version__ = "1.0.0"
__all__ = ["BOFApp", "main"]
