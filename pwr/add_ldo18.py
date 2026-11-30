# -*- coding: utf-8 -*-
"""1,8-V-Rail als LDO auf dem PWR-Board: AMS1117-1.8 aus +3,3 V.
Last: VDD_18 + VDD_18_S5 + VDDIO_AUDIO (SoC-Hilfsrail) ~0,3-0,5 A.
Vorteil: 3 Bauteile statt 8, einfach zu routen. Verlust (3,3-1,8)*0,5 = 0,75 W -> Kupferflaeche.
"""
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
    return fp

fp_new("U3", "AMS1117-1.8 1 A", "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", 133.0, 126.5, rot=0)
fp_new("C11", "10 uF (+3V3)", "Capacitor_SMD", "C_0805_2012Metric", 125.0, 123.5, rot=0)
fp_new("C12", "10 uF (+1V8)", "Capacitor_SMD", "C_0805_2012Metric", 141.0, 123.5, rot=0)

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

# AMS1117 SOT-223: 1 GND, 2 VOUT, 3 VIN, 4 TAB (=VOUT)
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

pcbnew.SaveBoard(BOARD, board)
print("LDO platziert")
