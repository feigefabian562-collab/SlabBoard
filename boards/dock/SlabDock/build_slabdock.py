# -*- coding: utf-8 -*-
"""Reproduzierbarer Build-Wrapper fuer SlabDock V25 (ruft tools/v25_repair_dock_display_mini.py auf)."""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
import v25_repair_dock_display_mini as v25  # noqa: E402

if __name__ == "__main__":
    v25.main("dock")
