# -*- coding: utf-8 -*-
"""K5 – +5V-Verteilung erweitern: In5-Abzweige zur U22 (USB-A-Schalter), U24 (HDMI-CC) und J15."""
import pcbnew, os, sys, math

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)

def T(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer(layer)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)

def V(x, y, net, d=0.4, dr=0.2):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6))))
    v.SetDrill(int(dr * 1e6))
    v.SetWidth(int(d * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

# vorhandene +5V-In5-Leitung: (79.00,52.00) -> (225.50,76.50); y(x) = 52 + (x-79)*(24.5/146.5)
def y_on(x):
    return 52.0 + (x - 79.0) * (24.5 / 146.5)

# --- U22 (USB-A-Schalter) bei (128.1, 129.2/129.8): Abzweig bei x=128
T(128.1, round(y_on(128.1), 2), 128.1, 126.2, 0.25, pcbnew.In5_Cu, "+5V")
V(126.5, 129.5, "+5V")
T(128.1, 126.2, 126.5, 126.2, 0.25, pcbnew.F_Cu, "+5V")
T(126.5, 126.2, 126.5, 129.5, 0.25, pcbnew.F_Cu, "+5V")
T(126.5, 129.5, 128.1, 129.5, 0.20, pcbnew.F_Cu, "+5V")
T(128.1, 129.5, 128.1, 129.18, 0.20, pcbnew.F_Cu, "+5V")

# U24/J15: spaeter (In5 durch X32K/VDDCR_SOC belegt)
pcbnew.SaveBoard(BOARD, board)
print("+5V-Abzweige gesetzt")
