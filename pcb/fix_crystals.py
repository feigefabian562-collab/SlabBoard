# -*- coding: utf-8 -*-
"""Quarze an den SoC versetzen + Lastkondensatoren ergaenzen (Fehler Nr. 18).
X48M (Y1) -> neben U1.AV1/AW2 (90,7/106,0 und 91,1/106,8)
X32K (Y2) -> neben U1.BA2/BB1 (91,1/108,4 und 90,7/109,2)
"""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)
F = pcbnew.F_Cu

# 1) alte X32K-Tracks entfernen (laufen zum alten Quarzplatz)
removed = 0
for t in list(board.GetTracks()):
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    if t.GetNetname() in ("X32K_X1", "X32K_X2", "X48M_X1", "X48M_X2"):
        board.Remove(t)
        removed += 1
print("alte Quarz-Tracks entfernt:", removed)

# 2) Quarze versetzen
y1 = board.FindFootprintByReference("Y1")
y1.SetPosition(pcbnew.VECTOR2I(int(85.4e6), int(105.0e6)))
y1.SetOrientationDegrees(0)
y2 = board.FindFootprintByReference("Y2")
y2.SetPosition(pcbnew.VECTOR2I(int(84.6e6), int(110.0e6)))
y2.SetOrientationDegrees(0)

# 3) Lastkondensatoren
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

fp_new("C20", "18 pF (X48M_X1)", "Capacitor_SMD", "C_0402_1005Metric", 89.0, 103.0)
fp_new("C21", "18 pF (X48M_X2)", "Capacitor_SMD", "C_0402_1005Metric", 89.0, 101.5)
fp_new("C22", "12 pF (X32K_X1)", "Capacitor_SMD", "C_0402_1005Metric", 88.6, 112.5)
fp_new("C23", "12 pF (X32K_X2)", "Capacitor_SMD", "C_0402_1005Metric", 88.6, 114.0)

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

setnet("C20", "1", "X48M_X1"); setnet("C20", "2", "GND")
setnet("C21", "1", "X48M_X2"); setnet("C21", "2", "GND")
setnet("C22", "1", "X32K_X1"); setnet("C22", "2", "GND")
setnet("C23", "1", "X32K_X2"); setnet("C23", "2", "GND")

pos = {}
for ref in ("Y1", "Y2", "C20", "C21", "C22", "C23"):
    fp = board.FindFootprintByReference(ref)
    pos[ref] = {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in fp.Pads()}
for r, d in pos.items():
    print(r, d)

pcbnew.SaveBoard(BOARD, board)
print("Quarze versetzt + Last-Cs ergaenzt")
