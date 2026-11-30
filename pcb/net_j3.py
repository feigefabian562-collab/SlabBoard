# -*- coding: utf-8 -*-
"""A4 – J3 (OCuLink 4i) nach SFF-8612-Pinout + Designvorgabe "Lanes 8-11":
A3/A4 TX0 -> PCIE_TXP8/N8, A6/A7 TX1 -> 9, A15/A16 TX2 -> 10, A18/A19 TX3 -> 11,
B3/B4 RX0 -> PCIE_RXP8/N8, B6/B7 RX1 -> 9, B15/B16 RX2 -> 10, B18/B19 RX3 -> 11.
A12 RST -> PCIE_RST0_L__EGPIO26, A9/A10 -> GPU_SMB_CLK/DAT, GND-Pins -> GND.
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

for n in ("GPU_SMB_CLK", "GPU_SMB_DAT"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

LANES = {0: 8, 1: 9, 2: 10, 3: 11}
MAP = {}
# TX-Seite (A)
tx_pins = {0: ("A3", "A4"), 1: ("A6", "A7"), 2: ("A15", "A16"), 3: ("A18", "A19")}
rx_pins = {0: ("B3", "B4"), 1: ("B6", "B7"), 2: ("B15", "B16"), 3: ("B18", "B19")}
for lane, (pp, pn) in tx_pins.items():
    n = LANES[lane]
    MAP[pp] = "PCIE_TXP%d" % n
    MAP[pn] = "PCIE_TXN%d" % n
for lane, (pp, pn) in rx_pins.items():
    n = LANES[lane]
    MAP[pp] = "PCIE_RXP%d" % n
    MAP[pn] = "PCIE_RXN%d" % n
# GND
for a in ("A2", "A5", "A8", "A11", "A13", "A14", "A17", "A20",
          "B2", "B5", "B8", "B11", "B14", "B17", "B20"):
    MAP[a] = "GND"
MAP["A12"] = "PCIE_RST0_L__EGPIO26"
MAP["A9"] = "GPU_SMB_CLK"
MAP["A10"] = "GPU_SMB_DAT"

fp = board.FindFootprintByReference("J3")
n = 0
missing = []
for p in fp.Pads():
    t = MAP.get(p.GetNumber())
    if t:
        p.SetNet(board.FindNet(t))
        n += 1
print("J3 Pads mit Netz:", n, "von", len(list(fp.Pads())))
pcbnew.SaveBoard(BOARD, board)
