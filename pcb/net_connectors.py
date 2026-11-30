# -*- coding: utf-8 -*-
"""A4 – sichere Stecker-Netze: J11 Audio (S/GND, T/R -> Audio), J15 HDMI (Schirm+GND, +5V),
J3 OCuLink (Schirm -> GND). Nur unstrittige Anschluesse, keine Spekulation."""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)

for n in ("AUDIO_L", "AUDIO_R"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        print("!! fehlt", ref); return 0
    hit = 0
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))
            hit += 1
    return hit

n = 0
# J11: Sleeve -> GND, Tip/Ring -> Audio
n += setnet("J11", "S", "GND")
n += setnet("J11", "T", "AUDIO_L")
n += setnet("J11", "R", "AUDIO_R")
# J15 HDMI: Schirm und Pin 17 -> GND, 16/18 -> +5V
for sh in ("SH", "", "MP"):
    n += setnet("J15", sh, "GND")
n += setnet("J15", "17", "GND")
n += setnet("J15", "16", "+5V")
n += setnet("J15", "18", "+5V")
# J3 OCuLink: Schirm/Befestigung -> GND
for sh in ("SH", "", "MP"):
    n += setnet("J3", sh, "GND")

print("gesetzte Pads:", n)
pcbnew.SaveBoard(BOARD, board)
print("gespeichert")
