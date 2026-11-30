# -*- coding: utf-8 -*-
"""Verdrahtet den 1,8-V-Buck auf dem PWR-Board."""
import pcbnew, os

BOARD = r".\pwr\SlabPWR.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(layer)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)

def V(x, y, net, d=0.6, dr=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(dr * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

F, B, I1 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu

# --- Eingang: +5V (U3.3, U3.5, C7.1) an die +5V-In2-Schiene (y 120.8)
T(131.86, 124.95, 131.86, 121.6, 0.6, F, "+5V")
T(134.14, 124.95, 134.14, 121.6, 0.6, F, "+5V")
T(126.85, 124.5, 131.86, 121.6, 0.6, F, "+5V")
T(131.86, 121.6, 134.14, 121.6, 0.6, F, "+5V")
T(133.0, 121.6, 133.0, 120.8, 0.6, F, "+5V")
V(133.0, 120.8, "+5V")

# --- SW: U3.2 -> L2.1, C10.2
T(131.86, 124.0, 137.45, 124.0, 0.8, F, "SW_18")
T(134.28, 129.5, 134.28, 125.5, 0.6, F, "SW_18")
T(134.28, 125.5, 135.5, 124.0, 0.6, F, "SW_18")

# --- VBST: U3.6 -> C10.1
T(134.14, 123.05, 135.2, 123.7, 0.4, F, "VBST_18")
T(135.2, 123.7, 135.2, 128.2, 0.4, F, "VBST_18")
T(135.2, 128.2, 132.72, 129.5, 0.4, F, "VBST_18")

# --- Ausgang +1V8: L2.2 -> C8.1, R12.1, C9.1
T(141.55, 124.0, 143.55, 121.0, 0.8, F, "+1V8")
T(143.55, 121.0, 145.0, 121.0, 0.8, F, "+1V8")
T(141.55, 124.0, 141.55, 128.0, 0.8, F, "+1V8")
T(141.55, 128.0, 136.68, 129.5, 0.8, F, "+1V8")
T(136.68, 129.5, 131.0, 129.5, 0.8, F, "+1V8")
T(131.0, 129.5, 129.05, 131.0, 0.8, F, "+1V8")

# --- FB: U3.4 -> R12.2/R13.1
T(134.14, 124.95, 135.6, 126.5, 0.4, F, "FB_18")
T(135.6, 126.5, 135.6, 128.6, 0.4, F, "FB_18")
T(135.6, 128.6, 138.32, 129.5, 0.4, F, "FB_18")
T(138.32, 129.5, 139.68, 129.5, 0.4, F, "FB_18")

# --- GND: U3.1, C7.2, C8.2, C9.2, R13.2 -> In1
for (x, y) in ((131.86, 123.05), (128.75, 124.5), (145.45, 121.0), (130.95, 131.0), (141.32, 129.5)):
    V(x, y, "GND")

pcbnew.SaveBoard(BOARD, board)
print("1,8-V-Buck verdrahtet")
