# -*- coding: utf-8 -*-
"""A4 – U13 TPS65994AD: nur gesicherte Pins (Datenblatt):
3 VSYS->VSYS, 32 VIN_3V3->+3V3, 36 GND->GND, 49 Thermal->GND,
ungenutzte GPIOs (2,8,9,10,27,28,29,46) laut Datenblatt "tie to ground when unused" -> GND.
VBUS/GATE/CC/I2C bleiben offen (Port-Topologie ist eine Designentscheidung).
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)
fp = board.FindFootprintByReference("U13")
MAP = {
    "3": "VSYS", "32": "+3V3", "36": "GND", "49": "GND",
    "2": "GND", "8": "GND", "9": "GND", "10": "GND",
    "27": "GND", "28": "GND", "29": "GND", "46": "GND",
}
n = 0
for p in fp.Pads():
    t = MAP.get(p.GetNumber())
    if t:
        p.SetNet(board.FindNet(t))
        n += 1
print("U13 Pads mit Netz:", n, "von", len(list(fp.Pads())))
pcbnew.SaveBoard(BOARD, board)
