# -*- coding: utf-8 -*-
"""Y1 (48 MHz) an den SoC versetzen + 4 Lastkondensatoren (Fehler Nr. 18).
Y2 bleibt (25 mm, geroutet) - Last-Cs werden dort ergaenzt.
"""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)
F = pcbnew.F_Cu

# Y1 versetzen (Netze X48M sind unrouted -> keine alten Trassen)
y1 = board.FindFootprintByReference("Y1")
y1.SetPosition(pcbnew.VECTOR2I(int(85.4e6), int(105.0e6)))
y1.SetOrientationDegrees(0)

def fp_new(ref, val, x, y, rot=0):
    fp = plug.FootprintLoad(os.path.join(LIB, "Capacitor_SMD.pretty"), "C_0402_1005Metric")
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

fp_new("C20", "18 pF (X48M_X1)", 88.0, 102.0)
fp_new("C21", "18 pF (X48M_X2)", 88.0, 100.5)
fp_new("C22", "12 pF (X32K_X1)", 113.5, 121.0)
fp_new("C23", "12 pF (X32K_X2)", 113.5, 119.5)

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

setnet("C20", "1", "X48M_X1"); setnet("C20", "2", "GND")
setnet("C21", "1", "X48M_X2"); setnet("C21", "2", "GND")
setnet("C22", "1", "X32K_X1"); setnet("C22", "2", "GND")
setnet("C23", "1", "X32K_X2"); setnet("C23", "2", "GND")

for ref in ("Y1", "Y2", "C20", "C21", "C22", "C23"):
    fp = board.FindFootprintByReference(ref)
    print(ref, {p.GetNumber(): (round(p.GetPosition().x / 1e6, 1), round(p.GetPosition().y / 1e6, 1)) for p in fp.Pads()})

pcbnew.SaveBoard(BOARD, board)
print("Y1 versetzt, 4 Last-Cs ergaenzt")
