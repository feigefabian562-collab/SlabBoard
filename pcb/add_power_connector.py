# -*- coding: utf-8 -*-
"""Stromanschluss nachruesten: 2x5-SMD-Header auf freier Flaeche (204,85),
Netze wie PWR-Board-J1: 1/2 VSYS, 3/4/9/10 GND, 5/6 +5V, 7/8 +3V3.
Anbindung ueber Vias + Innenlagen: VSYS->In2-Bus (172.5,74),
+5V->In5-Route (200,72.2), +3V3->In5-Zone (172,85), GND->Zonen.
"""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

# 1) Stecker
fp = plug.FootprintLoad(os.path.join(LIB, "Connector_PinHeader_2.54mm.pretty"),
                        "PinHeader_2x05_P2.54mm_Vertical")
fp.SetReference("J23")
fp.SetValue("Power-Eingang 2x5 (vom PWR-Board)")
fp.SetPosition(pcbnew.VECTOR2I(int(204.0 * 1e6), int(82.0 * 1e6)))
fp.SetLayer(pcbnew.F_Cu)
board.Add(fp)
try:
    fp.Reference().SetVisible(False)
except Exception:
    pass

MAP = {"1": "VSYS", "2": "VSYS", "3": "GND", "4": "GND", "5": "+5V", "6": "+5V",
       "7": "+3V3", "8": "+3V3", "9": "GND", "10": "GND"}
pads = {}
for p in fp.Pads():
    n = MAP.get(p.GetNumber())
    if n:
        p.SetNet(board.FindNet(n))
        pads[p.GetNumber()] = p.GetPosition()

print("Pads:", {k: (v.x / 1e6, v.y / 1e6) for k, v in pads.items()})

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

# 2) Anbindung aus tatsaechlichen Pad-Positionen
pos = {k: (v.x / 1e6, v.y / 1e6) for k, v in pads.items()}
print("Pad-Positionen:", pos)

def stub_to_via(pad_nums, via_xy, net, w=0.4):
    for pn in pad_nums:
        px, py = pos[pn]
        T(px, py, via_xy[0], via_xy[1], w, pcbnew.F_Cu, net)
    V(via_xy[0], via_xy[1], net, d=0.6, dr=0.3)

# VSYS (1,2) -> Via links -> In2-Bus
stub_to_via(["1", "2"], (199.0, 82.0), "VSYS", w=0.5)
T(199.0, 82.0, 190.0, 74.0, 0.8, pcbnew.In2_Cu, "VSYS")
T(190.0, 74.0, 172.5, 74.0, 0.8, pcbnew.In2_Cu, "VSYS")
# +5V (5,6) -> Via rechts -> In5 -> +5V-Route
stub_to_via(["5", "6"], (214.0, 87.08), "+5V", w=0.4)
T(214.0, 87.08, 214.0, 72.2, 0.4, pcbnew.In5_Cu, "+5V")
T(214.0, 72.2, 200.0, 72.2, 0.4, pcbnew.In5_Cu, "+5V")
# +3V3 (7,8) -> Via rechts -> In5 -> Zone
stub_to_via(["7", "8"], (212.5, 89.62), "+3V3", w=0.4)
T(212.5, 89.62, 212.5, 76.5, 0.4, pcbnew.In5_Cu, "+3V3")
T(212.5, 76.5, 172.0, 76.5, 0.4, pcbnew.In5_Cu, "+3V3")
T(172.0, 76.5, 172.0, 88.0, 0.4, pcbnew.In5_Cu, "+3V3")
# GND (3,4 und 9,10)
stub_to_via(["3", "4"], (209.0, 84.54), "GND", w=0.4)
stub_to_via(["9", "10"], (209.0, 92.16), "GND", w=0.4)

pcbnew.SaveBoard(BOARD, board)
print("J23 platziert + angebunden")
