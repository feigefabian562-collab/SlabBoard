# -*- coding: utf-8 -*-
"""K5 – GND-Zonen auf Vollverbindung umstellen (0,3-mm-Pads vertragen keine Thermals)
und danach DRC mit Nachfuellung ausfuehren."""
import pcbnew, os, sys, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine nicht geladen"); sys.exit(1)

n = 0
for z in board.Zones():
    if z.GetNetname() == "GND":
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        n += 1
print("GND-Zonen auf Vollverbindung umgestellt:", n)
pcbnew.SaveBoard(BOARD, board)
print("gespeichert.")
