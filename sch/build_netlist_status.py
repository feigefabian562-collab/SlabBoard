# -*- coding: utf-8 -*-
"""A4 – Netzlisten-Inventar: alle Pads mit Netzen je Bauteil (CSV + Markdown-Übersicht)."""
import pcbnew, os, csv
from collections import defaultdict

ROOT = r"."
SCH = os.path.join(ROOT, "sch")
os.makedirs(SCH, exist_ok=True)
board = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))

rows = []
per_fp = defaultdict(lambda: [0, 0])
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        net = p.GetNetname() or ""
        per_fp[ref][1] += 1
        if net:
            per_fp[ref][0] += 1
        pos = p.GetPosition()
        rows.append((ref, fp.GetValue(), p.GetNumber(), net, round(pos.x / 1e6, 3), round(pos.y / 1e6, 3),
                     fp.GetLayerName()))

path = os.path.join(SCH, "netlist_board.csv")
with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["ref", "value", "pad", "net", "x_mm", "y_mm", "layer"])
    w.writerows(rows)

# Markdown-Uebersicht je Bauteil
md = os.path.join(SCH, "netlist_status.md")
with open(md, "w", encoding="utf-8") as f:
    f.write("# A4 – Netzlisten-Inventar (aus dem Board, %d Pads)\n\n" % len(rows))
    f.write("| Ref | Wert | Pads mit Netz | Pads gesamt | Status |\n|---|---|---|---|---|\n")
    for ref in sorted(per_fp, key=lambda r: (len(r), r)):
        with_net, total = per_fp[ref]
        if total == 0:
            status = "keine Pads (3D-Karte)"
        elif ref.startswith(("H", "MP")) and with_net == 0:
            status = "mechanisch (kein Netz nötig)"
        elif with_net == 0:
            status = "**offen** (kein Netz)"
        elif with_net < total:
            status = "teilweise"
        else:
            status = "vollständig"
        val = (board.FindFootprintByReference(ref).GetValue() or "")[:44]
        f.write("| %s | %s | %d | %d | %s |\n" % (ref, val, with_net, total, status))

    open_fp = [r for r in per_fp if per_fp[r][0] == 0 and per_fp[r][1] > 0]
    f.write("\n## Bauteile ohne jedes Netz (%d)\n\n" % len(open_fp))
    for r in sorted(open_fp):
        f.write("- %s (%s)\n" % (r, (board.FindFootprintByReference(r).GetValue() or "")[:50]))

print("geschrieben:", path, "|", md)
print("Pads:", len(rows), "| Bauteile ohne Netz:", len(open_fp))
