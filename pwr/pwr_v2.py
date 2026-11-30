# -*- coding: utf-8 -*-
"""PWR-Board v2: 70x40 mm + 1,8-V-LDO (AMS1117-1.8) fuer VDD_18/VDDIO_AUDIO/+1V8_S5 (BIOS-Flash).
Enthaelt: Kontur erweitern, H4 versetzen, LDO + 2 Kondensatoren, Verdrahtung.
"""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "pwr", "SlabPWR.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
b = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)
F, B = pcbnew.F_Cu, pcbnew.B_Cu

# ---------- 1) Kontur 60x35 -> 70x40 (rechts +10, unten +5)
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    s, e = d.GetStart(), d.GetEnd()
    sx, sy, ex, ey = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
    # rechte Kante x=160 -> 170
    if abs(sx - 160.0) < 0.01 and abs(ex - 160.0) < 0.01:
        d.SetStart(pcbnew.VECTOR2I(int(170e6), s.y))
        d.SetEnd(pcbnew.VECTOR2I(int(170e6), e.y))
    # obere Kante y=100: Endpunkt bei x=160 -> 170
    elif abs(sy - 100.0) < 0.01 and abs(ey - 100.0) < 0.01:
        if abs(sx - 160.0) < 0.01:
            d.SetStart(pcbnew.VECTOR2I(int(170e6), s.y))
        if abs(ex - 160.0) < 0.01:
            d.SetEnd(pcbnew.VECTOR2I(int(170e6), e.y))
    # untere Kante y=135 -> y=140
    elif abs(sy - 135.0) < 0.01 and abs(ey - 135.0) < 0.01:
        d.SetStart(pcbnew.VECTOR2I(s.x, int(140e6)))
        d.SetEnd(pcbnew.VECTOR2I(e.x, int(140e6)))
    # linke Kante x=100: bis y=140
    elif abs(sx - 100.0) < 0.01 and abs(ex - 100.0) < 0.01:
        if abs(sy - 100.0) < 0.01:
            d.SetStart(pcbnew.VECTOR2I(s.x, int(100e6)))
        if abs(ey - 135.0) < 0.01:
            d.SetEnd(pcbnew.VECTOR2I(e.x, int(140e6)))
        if abs(sy - 135.0) < 0.01:
            d.SetStart(pcbnew.VECTOR2I(s.x, int(140e6)))
        if abs(ey - 100.0) < 0.01:
            d.SetEnd(pcbnew.VECTOR2I(e.x, int(100e6)))

h4 = b.FindFootprintByReference("H4")
if h4:
    h4.SetPosition(pcbnew.VECTOR2I(int(166e6), int(137e6)))
bb = b.GetBoardEdgesBoundingBox()
print("Kontur: %.1f x %.1f mm" % ((bb.GetRight() - bb.GetLeft()) / 1e6, (bb.GetBottom() - bb.GetTop()) / 1e6))

# ---------- 2) 1,8-V-LDO
if b.FindNet("+1V8") is None:
    b.Add(pcbnew.NETINFO_ITEM(b, "+1V8"))

def fp_new(ref, val, lib, name, x, y, rot=0):
    fp = plug.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    fp.SetOrientationDegrees(rot)
    fp.SetLayer(F)
    b.Add(fp)
    try:
        fp.Reference().SetVisible(False)
    except Exception:
        pass
    return fp

fp_new("U3", "AMS1117-1.8 1 A", "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", 163.0, 124.0, rot=0)
fp_new("C11", "10 uF (+3V3)", "Capacitor_SMD", "C_0805_2012Metric", 158.5, 119.0, rot=0)
fp_new("C12", "10 uF (+1V8)", "Capacitor_SMD", "C_0805_2012Metric", 168.0, 119.0, rot=0)

def setnet(ref, pad, net):
    fp = b.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(b.FindNet(net))

for pad, n in (("1", "GND"), ("2", "+1V8"), ("3", "+3V3"), ("4", "+1V8")):
    setnet("U3", pad, n)
setnet("C11", "1", "+3V3"); setnet("C11", "2", "GND")
setnet("C12", "1", "+1V8"); setnet("C12", "2", "GND")

pcbnew.SaveBoard(BOARD, b)
print("Kontur + LDO platziert")
for ref in ("U3", "C11", "C12"):
    fp = b.FindFootprintByReference(ref)
    print(ref, {p.GetNumber(): (round(p.GetPosition().x / 1e6, 2), round(p.GetPosition().y / 1e6, 2)) for p in fp.Pads()})
