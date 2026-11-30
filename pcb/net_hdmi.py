# -*- coding: utf-8 -*-
"""A4 – J15 HDMI (Standard-Pinout) und J11-Schirme vernetzen.

HDMI-A: 1 D2+, 2 D2-Schild, 3 D2-, 4 D1+, 5 D1-Schild, 6 D1-, 7 D0+, 8 D0-Schild,
9 D0-, 10 CLK+, 11 CLK-Schild, 12 CLK-, 13 CEC, 14 Utility, 15 SCL, 16 SDA,
17 DDC/CEC-GND, 18 +5V, 19 HPD.
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

for n in ("HDMI_D2_P", "HDMI_D2_N", "HDMI_D1_P", "HDMI_D1_N",
          "HDMI_D0_P", "HDMI_D0_N", "HDMI_CLK_P", "HDMI_CLK_N",
          "HDMI_CEC", "HDMI_SCL", "HDMI_SDA", "HDMI_HPD"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

MAP = {
    "1": "HDMI_D2_P", "2": "GND", "3": "HDMI_D2_N",
    "4": "HDMI_D1_P", "5": "GND", "6": "HDMI_D1_N",
    "7": "HDMI_D0_P", "8": "GND", "9": "HDMI_D0_N",
    "10": "HDMI_CLK_P", "11": "GND", "12": "HDMI_CLK_N",
    "13": "HDMI_CEC", "15": "HDMI_SCL", "16": "HDMI_SDA",
    "17": "GND", "18": "+5V", "19": "HDMI_HPD",
}

n = 0
fp = board.FindFootprintByReference("J15")
for p in fp.Pads():
    t = MAP.get(p.GetNumber())
    if t:
        p.SetNet(board.FindNet(t))
        n += 1
print("J15 Pads mit Netz:", n)

# J11: Schirm-/Befestigungspads ('') -> GND
fp = board.FindFootprintByReference("J11")
m = 0
for p in fp.Pads():
    if p.GetNumber() in ("", "MP", "SH"):
        p.SetNet(board.FindNet("GND"))
        m += 1
print("J11 Schirmpads -> GND:", m)

pcbnew.SaveBoard(BOARD, board)
print("gespeichert")
