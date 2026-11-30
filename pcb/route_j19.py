# -*- coding: utf-8 -*-
"""K5 – zwei sichere Verbindungen: J19-Pads 1-2 (BAT_P) und 5-6 (BAT_N)."""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine nicht geladen"); sys.exit(1)

segs = [
    ("BAT_P", 145.00, 72.14, 147.00, 72.14),
    ("BAT_N", 153.00, 72.14, 155.00, 72.14),
]
n = 0
for netname, x1, y1, x2, y2 in segs:
    net = board.FindNet(netname)
    if net is None:
        print("Netz fehlt:", netname); continue
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(0.3 * 1e6))
    tr.SetLayer(pcbnew.F_Cu)
    tr.SetNet(net)
    board.Add(tr)
    n += 1
    print("Segment %s: (%.2f,%.2f)-(%.2f,%.2f)" % (netname, x1, y1, x2, y2))
pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD, "| Segmente:", n)
