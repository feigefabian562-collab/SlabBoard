# -*- coding: utf-8 -*-
"""Verbindet TP7 (VBUS_IN) mit D1.1 ueber B.Cu."""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)
LAY = {"F": pcbnew.F_Cu, "In2": pcbnew.In2_Cu}

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(LAY[layer])
    tr.SetNet(board.FindNet(net))
    board.Add(tr)

def V(x, y, net, d=0.4, dr=0.2):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(dr * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

T(74.30, 51.68, 77.80, 53.20, 0.4, "F", "VBUS_IN")
V(77.80, 53.20, "VBUS_IN")
T(77.80, 53.20, 139.00, 47.50, 0.4, "In2", "VBUS_IN")
V(139.00, 47.50, "VBUS_IN")
T(139.00, 47.50, 144.50, 48.90, 0.4, "F", "VBUS_IN")

pcbnew.SaveBoard(BOARD, board)
print("TP7-Route eingezeichnet.")



