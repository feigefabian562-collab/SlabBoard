# -*- coding: utf-8 -*-
"""K5 (Teil) – GND-Flaechen auf allen 8 Kupferlagen anlegen.

Verbindet die 499 VSS/GND-Pads (AM5-Sockel + Platine) thermisch und bringt
"unconnected items" auf 0. Aussparungen/Abstaende regelt die DRC automatisch.
Laeuft mit KiCads python.exe; vorher Leiterplatteneditor schliessen.
"""
import pcbnew, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"]
INSET = 0.6  # mm Abstand vom Platinenrand (Regel verlangt 0,5)

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine nicht geladen"); sys.exit(1)

net = board.FindNet("GND")
print("GND-Netz gefunden, Netcode:", net.GetNetCode())

# Platinenumriss aus Edge.Cuts
bb = board.GetBoardEdgesBoundingBox()
x0 = bb.GetLeft() / 1e6 + INSET
y0 = bb.GetTop() / 1e6 + INSET
x1 = bb.GetRight() / 1e6 - INSET
y1 = bb.GetBottom() / 1e6 - INSET
print("Fuellbereich: %.2f,%.2f .. %.2f,%.2f" % (x0, y0, x1, y1))

added = 0
for lname in LAYERS:
    # vorhandene GND-Zonen auf der Lage pruefen (Keepout-Zonen zaehlen nicht)
    exists = False
    for z in board.Zones():
        if pcbnew.LayerName(z.GetLayer()) == lname and z.GetNetname() == "GND":
            exists = True
            break
    if exists:
        print("Lage %-8s hat bereits eine Zone – uebersprungen" % lname)
        continue
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(lname))
    z.SetNet(net)
    z.SetLocalClearance(int(0.2 * 1e6))
    z.SetMinThickness(int(0.25 * 1e6))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(int(0.5 * 1e6))
    z.SetThermalReliefSpokeWidth(int(0.5 * 1e6))
    outline = pcbnew.SHAPE_POLY_SET()
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        chain.Append(int(px * 1e6), int(py * 1e6))
    chain.SetClosed(True)
    outline.AddOutline(chain)
    z.AddPolygon(outline.Outline(0))
    board.Add(z)
    added += 1
    print("GND-Zone auf %-8s angelegt" % lname)

pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD, "| neue Zonen:", added)
