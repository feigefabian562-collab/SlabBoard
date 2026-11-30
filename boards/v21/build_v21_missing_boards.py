# -*- coding: utf-8 -*-
"""Reproduzierbarer Build-Wrapper fuer SlabDisplay_2K_Bridge & SlabMini_ASRock_Carrier V25."""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
import v25_repair_dock_display_mini as v25  # noqa: E402

if __name__ == "__main__":
    v25.main("v21")
