# -*- coding: utf-8 -*-
"""Design-Review-Fix: Bauteilwerte korrigieren (J22, J2, U13, C40-C53)."""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

FIX = {
    "J22": "Display-Dock 25-pol (Pogo + 4 Magnete, Gehaeuse)",
    "J2": "DDR5 SO-DIMM Kanal B (8,0 mm)",
    "U13": "TPS65994AD USB4-PD (Dock J22 + hinten)",
    "C40": "220nF 0201 USB4-TX Dock",
    "C41": "220nF 0201 USB4-TX Dock",
    "C42": "220nF 0201 USB4-TX Dock",
    "C43": "220nF 0201 USB4-TX Dock",
    "C50": "220nF 0201 USB4-TX hinten",
    "C51": "220nF 0201 USB4-TX hinten",
    "C52": "220nF 0201 USB4-TX hinten",
    "C53": "220nF 0201 USB4-TX hinten",
}

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine nicht geladen"); sys.exit(1)

for ref, val in FIX.items():
    fp = board.FindFootprintByReference(ref)
    if not fp:
        print(ref, "nicht gefunden")
        continue
    fp.SetValue(val)
    print("%-4s -> %s" % (ref, val))

pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD)
