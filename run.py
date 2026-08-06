#!/usr/bin/env python3
"""Launcher for the BOF Control Suite desktop console.

    python run.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bof_gui.app import main

if __name__ == "__main__":
    main()
