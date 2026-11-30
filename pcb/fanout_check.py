# -*- coding: utf-8 -*-
"""Analyse: Haben die Signal-Pads des Sockels noch freie Via-Plaetze (Fanout-Konflikt)?"""
import pcbnew, math
from collections import Counter

board = pcbnew.LoadBoard(r".\SlabBoard.kicad_pcb")

pads = []
vias = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        pads.append((pos.x / 1e6, pos.y / 1e6, max(p.GetSizeX(), p.GetSizeY()) / 2e6, p.GetNetname(), fp.GetReference()))
for t in board.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        pos = t.GetPosition()
        vias.append((pos.x / 1e6, pos.y / 1e6))

def free_spot(x, y, r=0.4, rad=1.1, empty=None):
    """gibt True zurueck, wenn es einen freien Via-Platz im Umkreis gibt."""
    for k in range(16):
        a = math.radians(22.5 * k)
        cx, cy = x + rad * math.cos(a), y + rad * math.sin(a)
        if cx < 74 or cx > 229 or cy < 34 or cy > 151:
            continue
        ok = True
        for (px, py, pr, net, ref) in pads:
            if math.hypot(px - cx, py - cy) < pr + r / 2 + 0.15:
                ok = False
                break
        if not ok:
            continue
        for (vx, vy) in vias:
            if math.hypot(vx - cx, vy - cy) < 0.25 + r / 2 + 0.15:
                ok = False
                break
        if ok:
            if empty is not None:
                empty.append((round(cx, 2), round(cy, 2)))
            return True
    return False

sig, no = 0, 0
sig_nets = 0
for (x, y, pr, net, ref) in pads:
    if ref != "U1" or not net:
        continue
    if net in ("GND",) or net.startswith("VDD") or net in ("+3V3", "+5V", "VSYS"):
        continue
    sig += 1
    if not free_spot(x, y, empty=None):
        no += 1

print("Signal-Pads am Sockel:", sig)
print("davon OHNE freien Via-Platz (1,1 mm Umkreis):", no, "(%.0f%%)" % (100.0 * no / max(sig, 1)))
print("mit freiem Platz:", sig - no)
print("Fanout-Vias gesamt:", len(vias))
