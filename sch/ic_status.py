# -*- coding: utf-8 -*-
"""Status aller ICs: Footprint, Pads, verbundene Netze. Zeigt echte Bauteile vs. Platzhalter."""
import pcbnew, io, collections

PCB = r".\SlabBoard.kicad_pcb"
OUT = r".\sch\ic_status.md"

b = pcbnew.LoadBoard(PCB)
rows = []
for fp in b.GetFootprints():
    pads = list(fp.Pads())
    if len(pads) < 8:
        continue
    nets = {p.GetNetname() for p in pads if p.GetNetname()}
    unconnected = sum(1 for p in pads if not p.GetNetname())
    rows.append((fp.GetReference(), str(fp.GetFPID().GetLibItemName()), len(pads), len(nets), unconnected))

rows.sort(key=lambda r: (r[3] == 0, r[0]))
with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("# IC-Status SlabBoard (R126)\n\n")
    f.write("Footprints mit mindestens 8 Pads, automatisch ausgewertet.\n\n")
    f.write("**Legende:** `Nets` = verbundene Netze, `offen` = Pads ohne Netz.\n\n")
    f.write("| Ref | Footprint | Pads | Nets | offen | Bewertung |\n|---|---|---|---|---|---|\n")
    for ref, fpname, npads, nnets, unconn in rows:
        if nnets == 0:
            verdict = "**Platzhalter, keine Verbindung**"
        elif unconn > npads // 2:
            verdict = "teilweise verbunden"
        else:
            verdict = "verbunden"
        f.write("| **%s** | %s | %d | %d | %d | %s |\n" % (ref, fpname[:44], npads, nnets, unconn, verdict))

print("ICs erfasst:", len(rows))
for r in rows:
    print("%-5s %-42s Pads %3d  Nets %2d  offen %3d %s" % (
        r[0], r[1][:40], r[2], r[3], r[4], "" if r[3] else "  <-- PLATZHALTER"))
print("geschrieben:", OUT)
