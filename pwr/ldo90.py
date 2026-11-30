# -*- coding: utf-8 -*-
"""1,8-V-LDO in der erweiterten PWR-Flaeche (x 158-170) platzieren und verdrahten."""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "pwr", "SlabPWR.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)
F, B = pcbnew.F_Cu, pcbnew.B_Cu

if board.FindNet("+1V8") is None:
    board.Add(pcbnew.NETINFO_ITEM(board, "+1V8"))

def fp_new(ref, val, lib, name, x, y, rot=0):
    fp = plug.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    fp.SetOrientationDegrees(rot)
    fp.SetLayer(F)
    board.Add(fp)
    try:
        fp.Reference().SetVisible(False)
    except Exception:
        pass

fp_new("U3", "AMS1117-1.8 1 A", "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", 164.0, 126.0, rot=0)
fp_new("C11", "10 uF (+3V3)", "Capacitor_SMD", "C_0805_2012Metric", 160.5, 120.0, rot=0)
fp_new("C12", "10 uF (+1V8)", "Capacitor_SMD", "C_0805_2012Metric", 167.0, 120.0, rot=0)

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

for pad, n in (("1", "GND"), ("2", "+1V8"), ("3", "+3V3"), ("4", "+1V8")):
    setnet("U3", pad, n)
setnet("C11", "1", "+3V3"); setnet("C11", "2", "GND")
setnet("C12", "1", "+1V8"); setnet("C12", "2", "GND")

pos = {ref: {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in board.FindFootprintByReference(ref).Pads()}
       for ref in ("U3", "C11", "C12")}
for r, d in pos.items():
    print(r, d)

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

# +3V3: C11.1 -> vertikal -> U3.3, plus Anschluss an bestehende +3V3 (157,15/126,5)
c11 = pos["C11"]["1"]; u33 = pos["U3"]["3"]
T(c11[0], c11[1], c11[0], u33[1], 0.6, F, "+3V3")
T(c11[0], u33[1], u33[0], u33[1], 0.6, F, "+3V3")
T(c11[0], 126.5, 157.15, 126.5, 0.6, F, "+3V3")
# +1V8: Tab/Pin2 -> C12.1
u32 = pos["U3"]["2"]; c12 = pos["C12"]["1"]
T(c12[0], c12[1], c12[0], 121.0, 0.8, F, "+1V8")
T(c12[0], 121.0, u32[0], 121.0, 0.8, F, "+1V8")
T(u32[0], 121.0, u32[0], u32[1], 0.8, F, "+1V8")
# GND
V(161.9, 122.6, "GND")
T(pos["U3"]["1"][0], pos["U3"]["1"][1], 161.9, 122.6, 0.4, F, "GND")
for ref in ("C11", "C12"):
    x, y = pos[ref]["2"]
    V(x, 118.4, "GND")
    T(x, y, x, 118.4, 0.4, F, "GND")

pcbnew.SaveBoard(BOARD, board)
print("LDO in erweiterter Flaeche platziert+verdrahtet")
