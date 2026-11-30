# -*- coding: utf-8 -*-
"""Erzeugt eine vollstaendige Verbindungsliste (Net -> Pads) aus der Platine.
Das ist der Schaltplan in Tabellenform, solange kein gezeichneter Schaltplan existiert.
"""
import pcbnew, csv, io, collections, os

PCB = r".\SlabBoard.kicad_pcb"
OUT_CSV = r".\sch\verbindungen.csv"
OUT_MD = r".\sch\verbindungen.md"

b = pcbnew.LoadBoard(PCB)
nets = collections.defaultdict(list)
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        n = p.GetNetname()
        if not n:
            continue
        nets[n].append("%s.%s" % (ref, p.GetNumber()))

rows = []
for n in sorted(nets):
    pins = sorted(nets[n])
    rows.append((n, len(pins), " ".join(pins)))

with io.open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["net", "anzahl", "pins"])
    w.writerows(rows)

with io.open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
    f.write("# Verbindungsliste SlabBoard (Net \u2192 Pads)\n\n")
    f.write("Automatisch aus `SlabBoard.kicad_pcb` erzeugt (R125). "
            "Ersatz fuer den noch nicht gezeichneten Schaltplan.\n\n")
    f.write("**%d Netze, %d Verbindungen**\n\n" % (len(rows), sum(r[1] for r in rows)))
    f.write("| Netz | Pins | Anschl\u00fcsse |\n|---|---|---|\n")
    for n, c, pins in rows:
        f.write("| `%s` | %d | %s |\n" % (n, c, pins))

print("Netze:", len(rows), "| Verbindungen:", sum(r[1] for r in rows))
print("geschrieben:", OUT_CSV, "und", OUT_MD)
