# -*- coding: utf-8 -*-
"""Generator fuer SlabPowerInjector_V19 (Rev V25) – ruft tools/v25_repair_pwr_link_injector.py auf."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from v25_repair_pwr_link_injector import build_slab_power_injector_v19

if __name__ == "__main__":
    res = build_slab_power_injector_v19()
    assert res["erc_errors"] == 0 and res["drc_viol"] == 0 and res["drc_unc"] == 0 and res["drclite_viol"] == 0
