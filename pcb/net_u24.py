# -*- coding: utf-8 -*-
"""A4 – U24 (HD3SS3220, USB-C vorn) Stromversorgung/Steuerung nach Datenblatt:
1 CC2, 2 CC1, 3 CURRENT_MODE, 4 PORT, 5 VBUS_DET, 8 VCC33, 11 DIR, 12 ENn_MUX,
13/22 GND, 23 ENn_CC, 24 VDD5, 25 ID, 26 SCL, 27 SDA, 28 VCONN_FAULT_N, 29 INT_N, 30 ADDR.
"""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

for n in ("DIR_L", "VBUS_DET_F"):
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

fp_new("C9", "100nF (VCC33)", "Capacitor_SMD", "C_0603_1608Metric", 85.4, 143.0)
fp_new("C10", "100nF (VDD5)", "Capacitor_SMD", "C_0603_1608Metric", 88.6, 143.0)
fp_new("R10", "200k (DIR-Pull-up)", "Resistor_SMD", "R_0603_1608Metric", 85.4, 146.2)
fp_new("R11", "900k (VBUS_DET)", "Resistor_SMD", "R_0603_1608Metric", 88.6, 146.2)

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

for pad, n in (("1", "F_CC2"), ("2", "F_CC1"), ("3", "GND"), ("4", "GND"),
               ("5", "VBUS_DET_F"), ("8", "+3V3"), ("11", "DIR_L"),
               ("12", "GND"), ("13", "GND"), ("22", "GND"), ("23", "GND"),
               ("24", "+5V"), ("30", "GND"), ("31", "GND")):
    setnet("U24", pad, n)

setnet("C9", "1", "+3V3"); setnet("C9", "2", "GND")
setnet("C10", "1", "+5V"); setnet("C10", "2", "GND")
setnet("R10", "1", "DIR_L"); setnet("R10", "2", "+3V3")
setnet("R11", "1", "VBUS_DET_F"); setnet("R11", "2", "VBUS_F")

pcbnew.SaveBoard(BOARD, board)
print("U24 Stromversorgung/Steuerung vernetzt, 4 Teile platziert")
