# -*- coding: utf-8 -*-
"""A4 – U10 (BQ25770G) gesicherte Pins nach Datenblatt-Referenzschaltung:
6 VBUS -> VBUS_IN, 24 VSYS -> VSYS, 16/17 PGND -> GND, 36 GND -> GND,
12 SDA / 13 SCL -> SMBUS0-Netze, 11 CHRG_OK -> neues Netz CHRG_OK,
1/25 LODRV1_A/SW1_A usw. bleiben offen (Leistungsteil = Designentscheidung).
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

for n in ("CHRG_OK",):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

MAP = {
    "6": "VBUS_IN",
    "24": "VSYS",
    "16": "GND", "17": "GND", "36": "GND",
    "12": "SMBUS0_SDA__I2C2_SDA__I3C2_SDA__EGPIO114",
    "13": "SMBUS0_SCL__I2C2_SCL__I3C2_SCL__EGPIO113",
    "11": "CHRG_OK",
}
fp = board.FindFootprintByReference("U10")
n = 0
for p in fp.Pads():
    t = MAP.get(p.GetNumber())
    if t:
        p.SetNet(board.FindNet(t))
        n += 1
print("U10 Pads mit Netz:", n)
pcbnew.SaveBoard(BOARD, board)
