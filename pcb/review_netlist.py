# -*- coding: utf-8 -*-
"""A6 – Netzlisten-Review: Konsistenz der zugewiesenen Netze pruefen.

Prueft: DDR5-Gruppen (MAA/MAB/MBA/MBB) vollstaendig 2-polig, Einzelpad-Netze,
Netze mit >2 Pads bei Signalen, differentielle Paare (P/N) vollstaendig.
"""
import pcbnew, os, re
from collections import defaultdict, Counter

ROOT = r"."
board = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))

net_pads = defaultdict(list)
for fp in board.GetFootprints():
    for p in fp.Pads():
        n = p.GetNetname()
        if n:
            net_pads[n].append((fp.GetReference(), p.GetNumber()))

print("Netze mit Pads:", len(net_pads))

# 1) DDR5-Gruppen
for grp in ("MAA", "MAB", "MBA", "MBB"):
    nets = {n: v for n, v in net_pads.items() if n.startswith(grp + "_")}
    n2 = sum(1 for v in nets.values() if len(v) == 2)
    n1 = sum(1 for v in nets.values() if len(v) == 1)
    n3 = sum(1 for v in nets.values() if len(v) > 2)
    conn = Counter(v[0][0] for v in nets.values() if len(v) == 2)
    print("%s: %d Netze | 2-polig: %d | 1-polig: %d | >2: %d | Gegenstelle: %s"
          % (grp, len(nets), n2, n1, n3, dict(conn)))

# 2) Einzelpad-Netze (Netzlistenluecken)
single = sorted(n for n, v in net_pads.items() if len(v) == 1 and "GND" not in n)
print("\nEinzelpad-Netze (ohne GND):", len(single))
print("  Beispiele:", single[:12])

# 3) Differentielle Paare: _P/_N bzw. _t/_c
pairs = {}
for n in net_pads:
    m = re.fullmatch(r"(.*)(_P|_p|_t)$", n)
    if m:
        base = m.group(1)
        for alt in ("_N", "_n", "_c"):
            if base + alt in net_pads:
                pairs[base] = (len(net_pads[n]), len(net_pads[base + alt]))
incomplete = [b for b, (a, c) in pairs.items() if a != c]
print("\nDifferenzialpaare gefunden:", len(pairs), "| ungleiche Pad-Zahl:", len(incomplete))
if incomplete:
    print("  Beispiele:", incomplete[:8])

# 4) Power-Netze mit nur 1 Pad
pwr = [n for n in net_pads if len(net_pads[n]) == 1 and
       (n.startswith("+") or n.startswith("VDD") or n in ("VSYS", "VBUS_IN", "VBUS_F"))]
print("\nPower-Netze mit 1 Pad:", len(pwr), pwr[:8])
