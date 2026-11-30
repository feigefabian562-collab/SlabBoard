# -*- coding: utf-8 -*-
"""PWR-Board auf 70x40 mm erweitern (rechte Kante 160 -> 170) und H4 versetzen."""
import pcbnew

BOARD = r".\pwr\SlabPWR.kicad_pcb"
b = pcbnew.LoadBoard(BOARD)

# Kanten: rechte Kante und die beiden waagerechten Kanten bis x 170 verlaengern
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    s, e = d.GetStart(), d.GetEnd()
    if abs(s.x / 1e6 - 160.0) < 0.01 and abs(e.x / 1e6 - 160.0) < 0.01:
        # rechte Kante
        d.SetStart(pcbnew.VECTOR2I(int(170.0e6), s.y))
        d.SetEnd(pcbnew.VECTOR2I(int(170.0e6), e.y))
    elif abs(s.y / 1e6 - 100.0) < 0.01 and abs(e.y / 1e6 - 100.0) < 0.01:
        # obere Kante: Endpunkt auf 170
        if abs(s.x / 1e6 - 160.0) < 0.01:
            d.SetStart(pcbnew.VECTOR2I(int(170.0e6), s.y))
        if abs(e.x / 1e6 - 160.0) < 0.01:
            d.SetEnd(pcbnew.VECTOR2I(int(170.0e6), e.y))
    elif abs(s.y / 1e6 - 135.0) < 0.01 and abs(e.y / 1e6 - 135.0) < 0.01:
        if abs(s.x / 1e6 - 160.0) < 0.01:
            d.SetStart(pcbnew.VECTOR2I(int(170.0e6), s.y))
        if abs(e.x / 1e6 - 160.0) < 0.01:
            d.SetEnd(pcbnew.VECTOR2I(int(170.0e6), e.y))

# H4 in die neue Ecke
h4 = b.FindFootprintByReference("H4")
h4.SetPosition(pcbnew.VECTOR2I(int(167.0e6), int(132.5e6)))

pcbnew.SaveBoard(BOARD, b)
bb = b.GetBoardEdgesBoundingBox()
print("Neue Ma\u00dfe: %.1f x %.1f mm" % ((bb.GetRight() - bb.GetLeft()) / 1e6, (bb.GetBottom() - bb.GetTop()) / 1e6))
