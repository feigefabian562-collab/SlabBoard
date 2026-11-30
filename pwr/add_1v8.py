# -*- coding: utf-8 -*-
"""PWR-Board v2: 1,8-V-Rail (TPS563201, SOT-23-6) aus +5V.
Vout = 0,768 V * (1 + R1/R2) -> R1 13,3k / R2 10k = 1,789 V.
"""
import pcbnew, os

ROOT = r"."
BOARD = os.path.join(ROOT, "pwr", "SlabPWR.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

for n in ("+1V8", "SW_18", "FB_18"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

def fp_new(ref, val, lib, name, x, y, rot=0):
    fp = plug.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    fp.SetOrientationDegrees(rot)
    fp.SetLayer(pcbnew.F_Cu)
    board.Add(fp)
    try:
        fp.Reference().SetVisible(False)
    except Exception:
        pass
    return fp

fp_new("U3", "TPS563201 1,8 V 3 A", "Package_TO_SOT_SMD", "SOT-23-6", 133.0, 124.0)
fp_new("L2", "2,2 uH 4 A", "Inductor_SMD", "L_Wuerth_HCI-5040", 139.5, 124.0)
fp_new("C7", "10 uF (VIN)", "Capacitor_SMD", "C_0805_2012Metric", 127.8, 124.5)
fp_new("C8", "10 uF (+1V8)", "Capacitor_SMD", "C_0805_2012Metric", 144.5, 121.0)
fp_new("C9", "10 uF (+1V8)", "Capacitor_SMD", "C_0805_2012Metric", 130.0, 131.0)
fp_new("C10", "100 nF (VBST)", "Capacitor_SMD", "C_0603_1608Metric", 133.5, 129.5)
fp_new("R12", "13,3 k (FB oben)", "Resistor_SMD", "R_0603_1608Metric", 137.5, 129.5)
fp_new("R13", "10 k (FB unten)", "Resistor_SMD", "R_0603_1608Metric", 140.5, 129.5)
print("Bauteile platziert")

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

# TPS563201: 1 GND, 2 SW, 3 VIN, 4 VFB, 5 EN, 6 VBST
setnet("U3", "1", "GND"); setnet("U3", "2", "SW_18"); setnet("U3", "3", "+5V")
setnet("U3", "4", "FB_18"); setnet("U3", "5", "+5V"); setnet("U3", "6", "VBST_18")
for n in ("VBST_18",):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))
setnet("U3", "6", "VBST_18")
setnet("L2", "1", "SW_18"); setnet("L2", "2", "+1V8")
setnet("C7", "1", "+5V"); setnet("C7", "2", "GND")
setnet("C8", "1", "+1V8"); setnet("C8", "2", "GND")
setnet("C9", "1", "+1V8"); setnet("C9", "2", "GND")
setnet("C10", "1", "VBST_18"); setnet("C10", "2", "SW_18")
setnet("R12", "1", "+1V8"); setnet("R12", "2", "FB_18")
setnet("R13", "1", "FB_18"); setnet("R13", "2", "GND")
print("Netze zugewiesen")
pcbnew.SaveBoard(BOARD, board)
print("gespeichert")
