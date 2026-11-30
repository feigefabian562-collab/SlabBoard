# -*- coding: utf-8 -*-
"""Fuegt TP9 (VSYS) an die Testpunkt-Reihe der Hauptplatine an."""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER"); sys.exit(1)

# bereits vorhanden?
if board.FindFootprintByReference("TP9"):
    print("TP9 existiert schon"); sys.exit(0)

io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)
fp = plug.FootprintLoad(os.path.join(LIB, "TestPoint.pretty"), "TestPoint_Pad_D1.5mm")
if fp is None:
    print("Footprint fehlt"); sys.exit(1)

fp.SetReference("TP9")
fp.SetValue("VSYS")
fp.SetPosition(pcbnew.VECTOR2I(int(74.3 * 1e6), int(54.24 * 1e6)))
fp.SetLayer(pcbnew.F_Cu)
board.Add(fp)

# Netz VSYS zuweisen (existiert bereits)
net = board.FindNet("VSYS")
if net is None:
    board.Add(pcbnew.NETINFO_ITEM(board, "VSYS"))
    net = board.FindNet("VSYS")
for p in fp.Pads():
    p.SetNet(net)
try:
    fp.Reference().SetVisible(False)
except Exception:
    pass

pcbnew.SaveBoard(BOARD, board)
print("TP9 (VSYS) bei (74.3, 54.24) hinzugefuegt")
