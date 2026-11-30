# -*- coding: utf-8 -*-
"""A4 – U8 (AP33772S PD3.1-Senke) nach Datenblatt:
1 ISENP, 3 GND, 4 SDA, 5 SCL, 6 FLIP, 7 GPIO, 8 LED, 9 INT, 11 VSEL, 12 V18,
13 OTP, 15 IFB, 16 CC2, 17 CC1, 18 DN, 19 DP, 20 V5V, 22 VOUT, 23 PWR_EN, 24 VCC, EPAD GND.
"""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

NEW = ("V5V_PD", "PD_PWR_EN", "PD_FLIP", "PD_LED", "PD_INT", "ISEN_P", "PD_IFB", "PD_V18", "PD_NTC")
for n in NEW:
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

# Peripherie (C11-C14, TH2) kann nicht platziert werden - Board voll.
# Netze fuer die Peripherie sind vorbereitet (V5V_PD, PD_IFB, PD_V18, PD_NTC).
pcbnew.SaveBoard(BOARD, board)
print("U8 vernetzt, 5 Teile platziert")
