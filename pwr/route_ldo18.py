# -*- coding: utf-8 -*-
"""Verdrahtet den 1,8-V-LDO (AMS1117-1.8) auf dem PWR-Board."""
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

pos = {ref: {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
             for p in board.FindFootprintByReference(ref).Pads()}
       for ref in ("U3", "C11", "C12")}

# +3V3-Anbindung an die In2-Zone
V(pos["C11"]["1"][0], 122.4, "+3V3")
T(pos["C11"]["1"][0], pos["C11"]["1"][1], pos["C11"]["1"][0], 122.4, 0.6, F, "+3V3")
# +3V3: C11.1 -> U3.3 (VIN)
a, b = pos["C11"]["1"], pos["U3"]["3"]
T(a[0], a[1], a[0], b[1], 0.6, F, "+3V3")
T(a[0], b[1], b[0], b[1], 0.6, F, "+3V3")
# +1V8: U3.2 -> C12.1
a, b = pos["U3"]["2"], pos["C12"]["1"]
T(a[0], a[1], b[0], a[1], 0.8, F, "+1V8")
T(b[0], a[1], b[0], b[1], 0.8, F, "+1V8")
# GND-Vias
V(131.6, 122.6, "GND")
T(pos["U3"]["1"][0], pos["U3"]["1"][1], 131.6, 122.6, 0.4, F, "GND")
V(pos["C11"]["2"][0], 121.4, "GND")
T(pos["C11"]["2"][0], pos["C11"]["2"][1], pos["C11"]["2"][0], 121.4, 0.4, F, "GND")
V(pos["C12"]["2"][0], 121.4, "GND")
T(pos["C12"]["2"][0], pos["C12"]["2"][1], pos["C12"]["2"][0], 121.4, 0.4, F, "GND")
# Tab-Pin 2 mit Pin 2 verbinden (gleiche Netzinstanz)
p2 = [p for p in board.FindFootprintByReference("U3").Pads() if p.GetNumber() == "2"]
if len(p2) == 2:
    a, b2 = p2[0].GetPosition(), p2[1].GetPosition()
    T(a.x/1e6, a.y/1e6, b2.x/1e6, b2.y/1e6, 0.8, F, "+1V8")

pcbnew.SaveBoard(BOARD, board)
print("LDO verdrahtet")
