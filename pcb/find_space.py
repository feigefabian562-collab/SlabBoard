# -*- coding: utf-8 -*-
"""Findet freie Bloecke auf F.Cu fuer Kleinteile (nahe einem Anker-Bauteil)."""
import pcbnew, math

BOARD = r".\SlabBoard.kicad_pcb"
b = pcbnew.LoadBoard(BOARD)

pads = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        pads.append((pos.x / 1e6, pos.y / 1e6, max(p.GetSizeX(), p.GetSizeY()) / 2e6))
vias = []
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        pos = t.GetPosition()
        vias.append((pos.x / 1e6, pos.y / 1e6))

def free(cx, cy, r=2.2):
    """freie Zelle: kein Pad/Via im Umkreis r (konservativ)."""
    for (px, py, pr) in pads:
        if math.hypot(px - cx, py - cy) < pr + r:
            return False
    for (vx, vy) in vias:
        if math.hypot(vx - cx, vy - cy) < 0.25 + r:
            return False
    return True

anchor = b.FindFootprintByReference("U8").GetPosition()
ax, ay = anchor.x / 1e6, anchor.y / 1e6
print("Anker U8: (%.1f, %.1f)" % (ax, ay))

best = None
for gx in [x * 1.0 for x in range(int(ax) - 22, int(ax) + 23)]:
    for gy in [y * 1.0 for y in range(int(ay) - 22, int(ay) + 23)]:
        if math.hypot(gx - ax, gy - ay) < 5:
            continue
        # 3x2-Raster im 1,2-mm-Raster pruefen (ergibt ~4x3 mm Block)
        ok = all(free(gx + dx, gy + dy) for dx in (0, 1.4, 2.8, 4.2) for dy in (0, 1.6))
        if not ok:
            continue
        d = math.hypot(gx - ax, gy - ay)
        if best is None or d < best[0]:
            best = (d, gx, gy)
print("bester Block:", best)
if best:
    d, gx, gy = best
    xs = [round(gx + i * 1.4, 1) for i in range(8)]
    print("Platzierungsvorschlag (2 Reihen):", xs, "y:", gy, "und", round(gy + 1.6, 1))
