# -*- coding: utf-8 -*-
"""K5 (2. Fassung) – VDDCR/VDDCR_SOC-Strompfad UNTER den Induktoren (y 66,5 / 68,5)."""
import pcbnew, os, sys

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

def via(x, y, net, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(drill * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

# VDDCR: Bus y = 66,5 (unter den 7-mm-Induktoren), Vias x 119,5/120,5, In3 nach unten
track(90.46, 60.60, 90.46, 66.50, 2.0, "F", "VDDCR")
track(90.46, 66.50, 120.50, 66.50, 2.0, "F", "VDDCR")
for x in (99.06, 107.66, 116.26):
    track(x, 66.50, x, 60.60, 2.0, "F", "VDDCR")
for x in (119.5, 120.5):
    via(x, 66.50, "VDDCR")
track(119.5, 66.50, 120.5, 66.50, 1.0, "In3", "VDDCR")
track(120.5, 66.50, 120.5, 88.0, 1.0, "In3", "VDDCR")
track(120.5, 88.0, 117.5, 88.0, 1.0, "In3", "VDDCR")

# VDDCR_SOC: Bus y = 68,5
track(124.86, 60.60, 124.86, 68.50, 1.2, "F", "VDDCR_SOC")
track(133.46, 60.60, 133.46, 68.50, 1.2, "F", "VDDCR_SOC")
track(124.86, 68.50, 133.46, 68.50, 1.2, "F", "VDDCR_SOC")
track(124.86, 68.50, 100.00, 68.50, 1.2, "F", "VDDCR_SOC")
via(100.00, 68.50, "VDDCR_SOC")
track(100.00, 68.50, 100.00, 83.60, 1.0, "In3", "VDDCR_SOC")

pcbnew.SaveBoard(BOARD, board)
print("Bus gebaut.")
