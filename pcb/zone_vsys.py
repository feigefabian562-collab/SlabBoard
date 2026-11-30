# -*- coding: utf-8 -*-
"""K5 - VSYS und CHG_ACN als In2-Zonen mit Via/Stich-Anbindung (bewaehrtes Muster)."""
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

def zone(net, x0, y0, x1, y1, layer=pcbnew.In2_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(board.FindNet(net))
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
    for (px, py) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        out.Append(int(px * 1e6), int(py * 1e6))
    board.Add(z)

# --- VSYS: zone In2 ueber den Batteriekondensatoren, Vias links/rechts der Pads
zone("VSYS", 136.0, 56.0, 176.0, 76.0)
for (x, y) in ((139.6, 60.4), (139.6, 65.2), (139.6, 70.0)):
    V(x - 0.0, y, "VSYS")            # Via auf der Pad-Kante
    T(x - 0.0, y, x + 0.9, y, 0.2, pcbnew.F_Cu, "VSYS")
for (x, y) in ((171.2, 63.4), (171.2, 68.2), (171.2, 73.0)):
    V(x, y, "VSYS")
    T(x, y, x - 0.9, y, 0.2, pcbnew.F_Cu, "VSYS")

# --- CHG_ACN: zone In2 + Vias
zone("CHG_ACN", 142.0, 56.0, 152.0, 72.0)
for (x, y) in ((144.6, 59.9), (144.6, 64.7), (144.6, 69.5)):
    V(x, y, "CHG_ACN")
    T(x, y, x + 0.9, y, 0.2, pcbnew.F_Cu, "CHG_ACN")

pcbnew.SaveBoard(BOARD, board)
print("VSYS/CHG_ACN-Zonen + Vias gesetzt.")
