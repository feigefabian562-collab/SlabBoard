# -*- coding: utf-8 -*-
"""A5 – Vollstaendige Stueckliste aus der Platine erzeugen (Review + bom-Daten).

Liest alle Footprints, gruppiert nach Value+Footprint, prueft Referenzen auf
Duplikate, sammelt Netze/Anschluesse und schreibt bom/bom_board.csv (Rohdaten).
"""
import pcbnew, os, csv
from collections import defaultdict, Counter

ROOT = r"."
board = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))

fps = list(board.GetFootprints())
print("Footprints gesamt:", len(fps))

refs = Counter()
groups = defaultdict(list)
missing_value = []
no_3d = []
for fp in fps:
    ref = fp.GetReference()
    refs[ref] += 1
    val = fp.GetValue()
    if not val:
        missing_value.append(ref)
    models = list(fp.Models())
    if not models:
        no_3d.append(ref)
    groups[(val, fp.GetFPID().GetUniStringLibId())].append(ref)

dups = [r for r, c in refs.items() if c > 1]
print("Duplikate:", dups if dups else "keine")
print("Ohne Value:", missing_value if missing_value else "keine")
print("Ohne 3D-Modell:", len(no_3d), "->", ", ".join(no_3d[:15]))

# Board-Netze mit nur einem Pad (unbenutzte Netze)
net_pads = defaultdict(int)
for fp in fps:
    for p in fp.Pads():
        n = p.GetNetname()
        if n:
            net_pads[n] += 1
single = sorted(n for n, c in net_pads.items() if c == 1)
print("Netze:", len(net_pads), "| mit nur 1 Pad:", len(single))

rows = []
for (val, libid), rs in sorted(groups.items(), key=lambda kv: kv[0][0]):
    rows.append({
        "value": val,
        "footprint": libid.split(":")[-1],
        "qty": len(rs),
        "refs": " ".join(sorted(rs, key=lambda r: (len(r), r))),
    })

out = os.path.join(ROOT, "bom", "bom_board.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["value", "footprint", "qty", "refs"])
    w.writeheader()
    w.writerows(rows)
print("geschrieben:", out, "| Gruppen:", len(rows))
print("Summe Bauteile:", sum(r["qty"] for r in rows))
