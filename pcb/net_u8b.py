# -*- coding: utf-8 -*-
"""A4 – U8 (AP33772S) Netze nach Datenblatt (nur Netze, Peripherie-Platz offen)."""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

for n in ("V5V_PD", "PD_PWR_EN", "PD_FLIP", "PD_LED", "PD_INT", "ISEN_P",
          "PD_IFB", "PD_V18", "PD_NTC"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

fp = board.FindFootprintByReference("U8")
MAP = {
    "1": "ISEN_P", "3": "GND", "4": "USBC_I2C_SDA", "5": "USBC_I2C_SCL",
    "6": "PD_FLIP", "8": "PD_LED", "9": "PD_INT", "12": "PD_V18",
    "13": "PD_NTC", "15": "PD_IFB", "16": "PDIN_CC2", "17": "PDIN_CC1",
    "20": "V5V_PD", "22": "VBUS_IN", "23": "PD_PWR_EN", "24": "VBUS_IN",
    "25": "GND",
}
done = 0
for p in fp.Pads():
    n = MAP.get(p.GetNumber())
    if n:
        p.SetNet(board.FindNet(n))
        done += 1
print("U8-Pads mit Netz:", done, "von", len(list(fp.Pads())))
pcbnew.SaveBoard(BOARD, board)
