# -*- coding: utf-8 -*-
"""K5 - VSYS/CHG_ACN auf In2: Vias + Stiche + In2-Sammelleitung (keine Zonen-Ueberlappung)."""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)

def V(x, y, net, d=0.4, dr=0.2):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(dr * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(layer)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)

# --- VSYS: linke Saeule (C1-C3), rechte Saeule (C74-C76), Sammelleitung y=74
for y in (60.4, 65.2, 70.0):
    V(138.30, y, "VSYS")
    T(138.30, y, 140.50, y, 0.25, pcbnew.F_Cu, "VSYS")
    T(138.30, y, 138.30, 74.00, 0.30, pcbnew.In2_Cu, "VSYS")
for y in (63.4, 68.8, 73.0):
    V(172.50, y, "VSYS")
    T(172.50, y, 170.30, 68.2 if y == 68.8 else y, 0.25, pcbnew.F_Cu, "VSYS")
    T(172.50, y, 172.50, 74.00, 0.30, pcbnew.In2_Cu, "VSYS")
T(138.30, 74.00, 172.50, 74.00, 0.40, pcbnew.In2_Cu, "VSYS")

# --- CHG_ACN: Vias links der Pads + In2-Sammelleitung
for y in (59.9, 64.7, 69.5):
    V(143.30, y, "CHG_ACN")
    T(143.30, y, 145.50, y, 0.25, pcbnew.F_Cu, "CHG_ACN")
    T(143.30, y, 143.30, 57.00, 0.30, pcbnew.In2_Cu, "CHG_ACN")
T(143.30, 57.00, 143.30, 69.50, 0.30, pcbnew.In2_Cu, "CHG_ACN")

pcbnew.SaveBoard(BOARD, board)
print("VSYS/CHG_ACN In2-Verteilung gesetzt.")

