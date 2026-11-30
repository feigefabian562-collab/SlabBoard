# -*- coding: utf-8 -*-
"""Verbindet die PWR-Testpunkte der Hauptplatine:
- TP9 (VSYS):  F-Stub -> Via -> B.Cu -> Via -> C1.1
- TP6 (+5V):   F-Stub -> Via -> In5  -> Via -> F-Stub -> J17.2
"""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER"); sys.exit(1)

LAY = {"F": pcbnew.F_Cu, "In5": pcbnew.In5_Cu, "B": pcbnew.B_Cu}

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(LAY[layer])
    tr.SetNet(board.FindNet(net))
    board.Add(tr)
    print("  %-8s %-4s %.1f  (%.2f,%.2f)-(%.2f,%.2f)" % (net, layer, w, x1, y1, x2, y2))

def V(x, y, net, d=0.4, dr=0.2):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(dr * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)
    print("  Via %-8s (%.2f, %.2f)" % (net, x, y))

print("=== TP9 -> VSYS ===")
T(74.30, 54.24, 76.60, 55.10, 0.4, "F", "VSYS")
V(76.60, 55.10, "VSYS")
T(76.60, 55.10, 138.20, 58.10, 0.4, "B", "VSYS")
V(138.20, 58.10, "VSYS")
T(138.20, 58.10, 140.50, 60.38, 0.4, "F", "VSYS")

print("=== TP6 -> +5V (J17) ===")
T(76.86, 49.12, 79.00, 52.00, 0.4, "F", "+5V")
V(79.00, 52.00, "+5V")
T(79.00, 52.00, 225.50, 76.50, 0.4, "In5", "+5V")
V(225.50, 76.50, "+5V")
T(225.50, 76.50, 223.00, 76.50, 0.4, "F", "+5V")

pcbnew.SaveBoard(BOARD, board)
print("gespeichert.")

