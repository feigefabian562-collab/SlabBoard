# -*- coding: utf-8 -*-
"""A4 – U4 TDP2004 (HDMI-2.1-Redriver) nach Datenblatt:
1 GND, 6 PD, 7 DONEn, 9 TX2N, 10 TX2P, 12 TX3N, 13 TX3P, 14/15 VCC,
16 TX1N, 17 TX1P, 19 TX0N, 20 TX0P, 22 READ_EN_N, 23 EQ0/ADDR0, 24 EQ1/ADDR1,
25 MODE, 26 TEST/SCL, 27 GAIN/SDA, 29 RX0P, 30 RX0N, 32 RX1P, 33 RX1N,
36 RX3P, 37 RX3N, 39 RX2P, 40 RX2N.
TX-Seite -> HDMI-Netze (J15), RX-Seite -> SoC-DP-Lanes (offen, Designentscheidung).
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

for n in ("HDMI_PD",):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

MAP = {
    "1": "GND", "8": "GND", "11": "GND", "18": "GND", "21": "GND", "28": "GND", "31": "GND", "38": "GND",
    "6": "HDMI_PD",
    "9": "HDMI_D2_N", "10": "HDMI_D2_P",
    "12": "HDMI_CLK_N", "13": "HDMI_CLK_P",
    "16": "HDMI_D1_N", "17": "HDMI_D1_P",
    "19": "HDMI_D0_N", "20": "HDMI_D0_P",
    "14": "+3V3", "15": "+3V3", "34": "+3V3", "35": "+3V3",
    "22": "GND", "23": "GND", "24": "GND", "25": "GND",
    "26": "HDMI_SCL", "27": "HDMI_SDA",
}
fp = board.FindFootprintByReference("U4")
n = 0
for p in fp.Pads():
    t = MAP.get(p.GetNumber())
    if t:
        p.SetNet(board.FindNet(t))
        n += 1
print("U4 Pads mit Netz:", n, "von", len(list(fp.Pads())))
pcbnew.SaveBoard(BOARD, board)
