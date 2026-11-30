# -*- coding: utf-8 -*-
"""K5 - +3V3: Vias (in die In5-Zone) + F.Cu-Stiche zu den J4/J5/J6-Plus-Pads."""
import pcbnew, os
from collections import defaultdict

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

pads = defaultdict(list)
for fp in board.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "+3V3" and fp.GetReference() in ("J4", "J5", "J6"):
            pos = p.GetPosition()
            pads[fp.GetReference()].append((pos.y / 1e6, pos.x / 1e6))

groups = []
for ref in ("J5", "J4", "J6"):
    ys = sorted(y for y, x in pads[ref])
    cur = [ys[0]]
    for y in ys[1:]:
        if y - cur[-1] <= 0.6:
            cur.append(y)
        else:
            groups.append((ref, cur))
            cur = [y]
    groups.append((ref, cur))

n_v = 0
for ref, ys in groups:
    x = pads[ref][0][1]
    vx = x - 1.30
    mid = (ys[0] + ys[-1]) / 2
    V(vx, mid, "+3V3"); n_v += 1
    lay = pcbnew.B_Cu if ref in ("J4", "J5") else pcbnew.F_Cu
    for y in ys:
        T(vx, mid, x, y, 0.2, lay, "+3V3")
    print("%-3s y %s -> Via (%.2f,%.2f)" % (ref, ys, vx, mid))

pcbnew.SaveBoard(BOARD, board)
print("Vias:", n_v)


