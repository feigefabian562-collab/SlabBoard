# -*- coding: utf-8 -*-
"""VBUS_IN-Leistungszone auf F.Cu (140-W-Eingangspfad, >= 1,5 mm Ersatz).
Bereich x 138-161, y 39-61. Die Zone respektiert Clearances automatisch.
"""
import pcbnew, os

BOARD = r".\SlabBoard.kicad_pcb"
b = pcbnew.LoadBoard(BOARD)

for z in b.Zones():
    if z.GetNetname() == "VBUS_IN":
        print("Zone existiert bereits - Abbruch")
        raise SystemExit(0)

z = pcbnew.ZONE(b)
z.SetLayer(pcbnew.F_Cu)
z.SetNet(b.FindNet("VBUS_IN"))
z.SetZoneName("VBUS_IN_Power")
z.SetLocalClearance(int(0.2e6))
z.SetMinThickness(int(0.15e6))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)

outline = [
    (138.0, 39.0), (161.0, 39.0), (161.0, 61.0), (138.0, 61.0), (138.0, 39.0),
]
poly = z.Outline()
poly.NewOutline()
for (x, y) in outline:
    poly.Append(int(x * 1e6), int(y * 1e6))
b.Add(z)

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
print("VBUS_IN-Zone angelegt (138-161 / 39-61)")
