"""Fix DRC copper_edge_clearance: central pad of M2.5 GND vias H1/H2.
Board edge at x=73 mm; via centre at x=76 mm -> clearance 3 mm.
Pad diameter must be <= 5.0 mm to keep 0.5 mm edge clearance.
"""
import pcbnew

PCB = "SlabBoard.kicad_pcb"
board = pcbnew.LoadBoard(PCB)
changed = 0
for fp in board.GetFootprints():
    if fp.GetReference() not in ("H1", "H2"):
        continue
    for pad in fp.Pads():
        sx, sy = pad.GetSize()
        # central pad is 5.4 mm; outer thermal pads are 0.8 mm
        if sx > 5000000:
            pad.SetSize(pcbnew.VECTOR2I(5000000, 5000000))
            pad.SetSizeX(5000000)
            pad.SetSizeY(5000000)
            changed += 1
board.Save(PCB)
print("Pads angepasst:", changed)