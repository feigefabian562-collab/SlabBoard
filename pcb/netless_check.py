# -*- coding: utf-8 -*-
"""Findet alle Footprints ohne zugewiesene Netze (Schematic-Luecken)."""
import pcbnew
from collections import Counter

board = pcbnew.LoadBoard(r".\SlabBoard.kicad_pcb")

netless = []
partly = []
netted = 0
for fp in board.GetFootprints():
    pads = list(fp.Pads())
    if not pads:
        continue
    with_net = [p for p in pads if p.GetNetname()]
    if not with_net:
        netless.append((fp.GetReference(), fp.GetValue()[:40], len(pads)))
    elif len(with_net) < len(pads):
        partly.append((fp.GetReference(), len(with_net), len(pads)))
    else:
        netted += 1

print("Footprints ohne jedes Netz (%d):" % len(netless))
for ref, val, n in sorted(netless):
    print("  %-6s %-45s %d Pads" % (ref, val, n))
print("\nTeilweise vernetzt (%d):" % len(partly))
for ref, a, b in sorted(partly)[:20]:
    print("  %-6s %d/%d Pads mit Netz" % (ref, a, b))
print("\nVollständig vernetzt:", netted)
