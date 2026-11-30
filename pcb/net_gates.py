# -*- coding: utf-8 -*-
"""A4 – Ladertreiber-Gates nach BQ25770G-Datenblatt + Rollen aus den Footprint-Werten:
HIDRV1_A (4) -> Q7 (HS1), LODRV1_A (1) -> Q8 (LS1),
HIDRV1_B (35) -> Q9 (HS2), LODRV1_B (33) -> Q10 (LS2),
BATDRV (26) -> Q13 (BATFET), Q16-Gate -> PD_PWR_EN (AP33772S PWR_EN).
FET-Pads: 1-3 Source, 4 Gate, 5 Drain (PowerPAK 1212-8).
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

for n in ("HIDRV1_A", "LODRV1_A", "HIDRV1_B", "LODRV1_B", "BATDRV"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

PAIRS = [
    ("U10", "4", "Q7", "4", "HIDRV1_A"),
    ("U10", "1", "Q8", "4", "LODRV1_A"),
    ("U10", "35", "Q9", "4", "HIDRV1_B"),
    ("U10", "33", "Q10", "4", "LODRV1_B"),
    ("U10", "26", "Q13", "4", "BATDRV"),
    ("Q16", "4", None, None, "PD_PWR_EN"),
]
n = 0
for ref, pad, ref2, pad2, net in PAIRS:
    netobj = board.FindNet(net)
    for r, pp in ((ref, pad), (ref2, pad2)):
        if r is None:
            continue
        fp = board.FindFootprintByReference(r)
        for p in fp.Pads():
            if p.GetNumber() == pp:
                p.SetNet(netobj)
                n += 1
print("gesetzte Gate-Pads:", n)
pcbnew.SaveBoard(BOARD, board)
