# -*- coding: utf-8 -*-
"""A4 – U22 (TPS2556) vernetzen: Pins laut Datenblatt (1 GND, 2/3 IN, 4 EN, 5 ILIM, 6/7 OUT, 8 FAULT).
R4 = 33,2 kOhm (ILIM, 3-A-Grenze), R5 = 100 kOhm (FAULT-Pull-up auf +3V3).
"""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER"); sys.exit(1)

io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

# Netze anlegen
for n in ("ILIM", "FAULT_L"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        print("!! Footprint fehlt:", ref); return
    found = False
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))
            found = True
    if not found:
        print("!! Pad %s.%s fehlt" % (ref, pad))

# U22 nach Datenblatt
setnet("U22", "1", "GND")
setnet("U22", "2", "+5V")
setnet("U22", "3", "+5V")
setnet("U22", "4", "GND")          # EN active low -> dauerhaft an
setnet("U22", "5", "ILIM")
setnet("U22", "6", "+5V_USBA_R")
setnet("U22", "7", "+5V_USBA_R")
setnet("U22", "8", "FAULT_L")
setnet("U22", "9", "GND")          # Thermal-Pad

# Widerstaende R4/R5 anlegen
for ref, val, x in (("R4", "33k2 1% (ILIM 3 A)", 130.6), ("R5", "100k (FAULT-Pull-up)", 133.6)):
    if board.FindFootprintByReference(ref):
        continue
    fp = plug.FootprintLoad(os.path.join(LIB, "Resistor_SMD.pretty"), "R_0603_1608Metric")
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(133.2 * 1e6)))
    fp.SetLayer(pcbnew.F_Cu)
    board.Add(fp)
    print("platziert", ref, val, "at", x, 133.2)

setnet("R4", "1", "ILIM")
setnet("R4", "2", "GND")
setnet("R5", "1", "FAULT_L")
setnet("R5", "2", "+3V3")

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(layer)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)

# kurze Verbindungen U22 -> Widerstaende (Pads: R4/R5 bei x +/-0.8, y 133.2)
T(130.90, 130.47, 130.90, 131.70, 0.2, pcbnew.F_Cu, "ILIM")     # U22.5 -> R4.1
T(130.90, 131.70, 129.80, 132.50, 0.2, pcbnew.F_Cu, "ILIM")
T(129.80, 132.50, 129.80, 133.20, 0.2, pcbnew.F_Cu, "ILIM")
T(130.90, 128.53, 132.10, 128.53, 0.2, pcbnew.F_Cu, "FAULT_L")  # U22.8 -> R5.1
T(132.10, 128.53, 132.10, 132.40, 0.2, pcbnew.F_Cu, "FAULT_L")
T(132.10, 132.40, 132.80, 133.20, 0.2, pcbnew.F_Cu, "FAULT_L")
for _r in ("R4", "R5"):
    _fp = board.FindFootprintByReference(_r)
    if _fp:
        try:
            _fp.Reference().SetVisible(False)
        except Exception:
            pass

pcbnew.SaveBoard(BOARD, board)
print("U22 vernetzt, R4/R5 ergänzt")
