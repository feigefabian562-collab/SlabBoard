# -*- coding: utf-8 -*-
"""Verdrahtung 1,8-V-LDO, Version 2: +3V3 links, +1V8 rechts herum, Tab-Bruecke."""
import pcbnew

BOARD = r".\pwr\SlabPWR.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)
F = pcbnew.F_Cu

def T(x1, y1, x2, y2, w, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(F)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)

def V(x, y, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(0.3e6))
    v.SetWidth(int(0.6e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(F, pcbnew.B_Cu)
    board.Add(v)

pos = {}
for ref in ("U3", "C11", "C12"):
    fp = board.FindFootprintByReference(ref)
    pos[ref] = {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in fp.Pads()}

# +3V3: C11.1 -> links herum -> U3.3 (VIN); plus Anschluss an bestehende +3V3-Leitung
c11 = pos["C11"]["1"]; u33 = pos["U3"]["3"]
T(c11[0], c11[1], 159.5, c11[1], 0.6, "+3V3")
T(159.5, c11[1], 159.5, u33[1], 0.6, "+3V3")
T(159.5, u33[1], u33[0], u33[1], 0.6, "+3V3")
T(159.5, 126.5, 157.15, 126.5, 0.6, "+3V3")
# +1V8: Tab (U3.4) mit Pin 2 verbinden
pads2 = [p2 for p2 in board.FindFootprintByReference("U3").Pads() if p2.GetNumber() == "2"]
u32 = pos["U3"]["2"]
if len(pads2) == 2:
    a2 = pads2[0].GetPosition(); b2 = pads2[1].GetPosition()
    T(a2.x/1e6, a2.y/1e6, b2.x/1e6, b2.y/1e6, 0.8, "+1V8")
    u32 = (b2.x/1e6, b2.y/1e6)
# +1V8: von U3.2 rechts herum zu C12.1
c12 = pos["C12"]["1"]
T(u32[0], u32[1], u32[0], 129.5, 0.8, "+1V8")
T(u32[0], 129.5, 164.0, 129.5, 0.8, "+1V8")
T(164.0, 129.5, 164.0, 119.5, 0.8, "+1V8")
T(164.0, 119.5, c12[0], 119.5, 0.8, "+1V8")
T(c12[0], 119.5, c12[0], c12[1], 0.8, "+1V8")
# GND
V(pos["U3"]["1"][0] - 1.3, pos["U3"]["1"][1], "GND")
T(pos["U3"]["1"][0], pos["U3"]["1"][1], pos["U3"]["1"][0] - 1.3, pos["U3"]["1"][1], 0.4, "GND")
for ref in ("C11", "C12"):
    x, y = pos[ref]["2"]
    V(x, y - 1.4, "GND")
    T(x, y, x, y - 1.4, 0.4, "GND")

pcbnew.SaveBoard(BOARD, board)
print("LDO verdrahtet (v2)")
