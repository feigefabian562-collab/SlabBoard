# -*- coding: utf-8 -*-
"""Verdrahtet den 1,8-V-LDO auf dem PWR-Board (70x40)."""
import pcbnew

BOARD = r".\pwr\SlabPWR.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)
F, B = pcbnew.F_Cu, pcbnew.B_Cu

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
    v.SetLayerPair(F, B)
    board.Add(v)

pos = {}
for ref in ("U3", "C11", "C12"):
    fp = board.FindFootprintByReference(ref)
    pos[ref] = {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in fp.Pads()}

# +3V3: C11.1 -> U3.3 (VIN), und Anschluss an die bestehende +3V3-Leitung
c11 = pos["C11"]["1"]; u33 = pos["U3"]["3"]
T(c11[0] + 0.6, c11[1], c11[0] + 0.6, u33[1], 0.6, F, "+3V3")
T(c11[0] + 0.6, u33[1], u33[0], u33[1], 0.6, F, "+3V3")
T(c11[0] + 0.6, 126.5, 157.15, 126.5, 0.6, F, "+3V3")
# +1V8: U3.2 -> C12.1
u32 = pos["U3"]["2"]; c12 = pos["C12"]["1"]
T(u32[0], u32[1], c12[0] + 1.1, u32[1], 0.8, F, "+1V8")
T(c12[0] + 1.1, u32[1], c12[0] + 1.1, c12[1], 0.8, F, "+1V8")
T(c12[0] + 1.1, c12[1], c12[0], c12[1], 0.8, F, "+1V8")
# GND-Vias
V(pos["U3"]["1"][0] - 1.2, pos["U3"]["1"][1], "GND")
T(pos["U3"]["1"][0], pos["U3"]["1"][1], pos["U3"]["1"][0] - 1.2, pos["U3"]["1"][1], 0.4, F, "GND")
for ref in ("C11", "C12"):
    x, y = pos[ref]["2"]
    V(x, y + 1.4, "GND")
    T(x, y, x, y + 1.4, 0.4, F, "GND")

pcbnew.SaveBoard(BOARD, board)
print("LDO verdrahtet")
