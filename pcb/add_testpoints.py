# -*- coding: utf-8 -*-
"""K3 – Mess-/Testpunkte fuer den Service-Zugriff.

8 SMD-Testpunkte (D1,5 mm) auf F.Cu im freigewordenen Powerbank-Bereich
(x 78-95, y 34-41), beschriftet: VDDCR, VDDCR_SOC, VDDIO_MEM_S3, VDD_MISC,
+3V3, +5V, VBUS_IN, GND. Damit ist das Board nach dem Oeffnen messbar,
ohne Bauteile anzutasten (Anforderung Fabian: "man kommt noch dran").
Laeuft mit KiCads python.exe; Editor vorher schliessen.
"""
import pcbnew, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
KICAD_FP = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"

TPS = [
    ("TP1", "VDDCR", 79.5),
    ("TP2", "VDDCR_SOC", 81.5),
    ("TP3", "VDDIO_MEM_S3", 83.5),
    ("TP4", "VDD_MISC", 85.5),
    ("TP5", "+3V3", 87.5),
    ("TP6", "+5V", 89.5),
    ("TP7", "VBUS_IN", 91.5),
    ("TP8", "GND", 93.5),
]

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine nicht geladen"); sys.exit(1)

# vorhandene Testpunkte entfernen (idempotenter Lauf)
for ref in ("TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7", "TP8"):
    fp = board.FindFootprintByReference(ref)
    if fp:
        board.Remove(fp)
# vorhandene Beschriftungen (PCB_TEXT auf F.SilkS bei y~48) entfernen
for t in list(board.GetDrawings()):
    if t.Type() == pcbnew.PCB_TEXT_T and t.GetLayerName() == "F.SilkS" and t.GetPosition().y > 47.5 * 1e6 and t.GetPosition().y < 49.5 * 1e6:
        board.Remove(t)

io = pcbnew.PCB_IO_MGR()
plugin = io.FindPlugin(io.KICAD_SEXP)

for ref, netname, x in TPS:
    fp = plugin.FootprintLoad(KICAD_FP + r"\TestPoint.pretty", "TestPoint_Pad_D1.5mm")
    if fp is None:
        print("FEHLER: Footprint TestPoint_Pad_D1.5mm nicht geladen"); sys.exit(1)
    net = board.FindNet(netname)
    if net is None:
        print("WARNUNG: Netz %s fehlt" % netname)
        net = board.FindNet("GND")
    fp.SetReference(ref)
    fp.SetValue(netname)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(46.0 * 1e6)))
    for p in fp.Pads():
        p.SetNet(net)
    board.Add(fp)
    print("TP gesetzt: %s = %s bei (%.1f, 46)" % (ref, netname, x))

# Beschriftung auf F.SilkS oberhalb der Punkte
for ref, netname, x in TPS:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(netname)
    t.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(48.4 * 1e6)))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(int(0.7 * 1e6), int(0.7 * 1e6)))
    t.SetTextThickness(int(0.1 * 1e6))
    board.Add(t)

pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD)
