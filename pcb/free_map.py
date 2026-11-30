# -*- coding: utf-8 -*-
"""Findet zusammenhaengende freie F.Cu-Flaechen (Raster 5 mm, Pads + 1,5 mm Rand)."""
import pcbnew

board = pcbnew.LoadBoard(r".\SlabBoard.kicad_pcb")
pts = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        pts.append((pos.x / 1e6, pos.y / 1e6, max(p.GetSizeX(), p.GetSizeY()) / 1e6 / 2))

def cell_free(cx, cy):
    for (px, py, r) in pts:
        if abs(px - cx) < r + 2.5 and abs(py - cy) < r + 2.5:
            return False
    return True

print("Freie Rasterzellen (5 mm) im Bereich x 78..228, y 36..150:")
free = []
for y in range(38, 150, 5):
    row = ""
    for x in range(78, 228, 5):
        if cell_free(x, y):
            row += "."
            free.append((x, y))
        else:
            row += "#"
    print("%3d %s" % (y, row))
print("\nFreie Zellen:", len(free))
