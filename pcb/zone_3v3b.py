# -*- coding: utf-8 -*-
"""K5 - +3V3: Zone auf In5 (M.2-Bereich) + Zuleitung von TP5."""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(layer)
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

T(74.30, 49.12, 75.80, 50.40, 0.4, pcbnew.F_Cu, "+3V3")
V(75.80, 50.40, "+3V3")
T(75.80, 50.40, 75.80, 135.00, 0.3, pcbnew.In5_Cu, "+3V3")
T(75.80, 135.00, 148.00, 135.00, 0.3, pcbnew.In5_Cu, "+3V3")

z = pcbnew.ZONE(board)
z.SetLayer(pcbnew.In5_Cu)
z.SetNet(board.FindNet("+3V3"))
z.SetLocalClearance(int(0.2 * 1e6))
z.SetMinThickness(int(0.15 * 1e6))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
try:
    z.SetIslandRemovalMode(0)
    z.SetMinIslandArea(0)
except Exception:
    pass
out = z.Outline()
out.NewOutline()
for (px, py) in ((144.0, 84.0), (172.0, 84.0), (172.0, 151.5), (144.0, 151.5)):
    out.Append(int(px * 1e6), int(py * 1e6))
board.Add(z)

pcbnew.SaveBoard(BOARD, board)
print("+3V3-Zone + Zuleitung gesetzt.")
