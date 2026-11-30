# -*- coding: utf-8 -*-
"""K5 – VDDCR/VDDCR_SOC-Strompfad: Induktoren -> Innenlagen-Zonen.

VDDCR:   2-mm-F.Cu-Bus (y 63,8) von L1..L4, 3 Vias (0,6/0,3) bei x 121-124,
         In3-Leitung (1 mm) nach unten und in die VDDCR-Zone (x <= 118,1, y >= 85,9).
VDDCR_SOC: 1,2-mm-F.Cu-Bus (y 63,8) von L5/L6 nach links, Via bei (100, 63,8),
         In3-Leitung (1 mm) nach unten in die VDDCR_SOC-Zone (y 82,6-86,3).
"""
import pcbnew, os, sys, math

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER"); sys.exit(1)

def track(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.In3_Cu)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)
    print("  Track %-10s %-4s %.2f mm  (%.2f,%.2f)-(%.2f,%.2f)" % (net, layer, w, x1, y1, x2, y2))

def via(x, y, net, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(drill * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)
    print("  Via   %-10s (%.2f, %.2f) %.1f/%.1f" % (net, x, y, d, drill))

print("=== VDDCR ===")
# 1) Bus von L1..L4 auf y 63,8
track(90.46, 60.60, 90.46, 63.80, 2.0, "F", "VDDCR")
track(90.46, 63.80, 124.00, 63.80, 2.0, "F", "VDDCR")
for x in (99.06, 107.66, 116.26):
    track(x, 63.80, x, 60.60, 2.0, "F", "VDDCR")
# 2) Vias in die Innenlage
for x in (121.5, 123.0, 124.5):
    via(x, 63.80, "VDDCR")
# 3) In3 nach unten und in die VDDCR-Zone
track(123.0, 63.80, 123.0, 88.0, 1.0, "In3", "VDDCR")
track(123.0, 88.0, 117.5, 88.0, 1.0, "In3", "VDDCR")

print("=== VDDCR_SOC ===")
track(124.86, 60.60, 124.86, 63.80, 1.2, "F", "VDDCR_SOC")
track(133.46, 60.60, 133.46, 63.80, 1.2, "F", "VDDCR_SOC")
track(124.86, 63.80, 133.46, 63.80, 1.2, "F", "VDDCR_SOC")
track(124.86, 63.80, 100.00, 63.80, 1.2, "F", "VDDCR_SOC")
via(100.00, 63.80, "VDDCR_SOC")
track(100.00, 63.80, 100.00, 83.60, 1.0, "In3", "VDDCR_SOC")

pcbnew.SaveBoard(BOARD, board)
print("gespeichert.")
