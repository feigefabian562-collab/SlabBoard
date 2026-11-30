# -*- coding: utf-8 -*-
"""V14 – BOM mit den echten Platinen abgleichen (idempotent).

Hintergrund: Nach dem V9-Umbau (Akku-Block entfernt, 48-V-Dock-System ergaenzt)
und dem V13-OCuLink-Fix passte bom/bom.csv nicht mehr zur Wurzel-Platine
(Check "BOM vollstaendig" und "BOM-Gehaeuse" schlugen fehl).

Macht:
 1. bom/bom.csv   = BOM der WURZEL-Platine (SlabBoard.kicad_pcb):
      - Zeilen/Referenzen entfernen, die nicht mehr auf der Platine liegen
      - Referenzen ergaenzen, die auf der Platine liegen, aber keine Zeile haben
        (gruppiert nach Footprint, Preis "offen", als automatisch markiert)
 2. bom/bom_v13.csv = BOM der V13-Hauptplatine (pcb/SlabBoard_v13.kicad_pcb):
      = Wurzel-BOM + die V13-Teile (C300-C307, R300/R301).
Aufruf: <KiCad10>\\bin\\python.exe tools\\v14_bom_align.py
"""
import csv
import os
import re
import pcbnew

ROOT = r"."
BOM = os.path.join(ROOT, "bom", "bom.csv")
BOM_V13 = os.path.join(ROOT, "bom", "bom_v13.csv")
BOARD_ROOT = os.path.join(ROOT, "SlabBoard.kicad_pcb")
BOARD_V13 = os.path.join(ROOT, "pcb", "SlabBoard_v13.kicad_pcb")

V13_REFS = {"C%d" % i for i in range(300, 308)} | {"R300", "R301"}


def board_info(path):
    b = pcbnew.LoadBoard(path)
    refs = {}
    values = {}
    for f in b.GetFootprints():
        refs[f.GetReference()] = str(f.GetFPID().GetLibItemName())
        values[f.GetReference()] = f.GetValue()
    return refs, values


def parse_refs(tok):
    m = re.fullmatch(r"([A-Z]+)(\d+)-([A-Z]+)(\d+)", tok.strip())
    if m:
        pre, a, b = m.group(1), int(m.group(2)), int(m.group(4))
        return ["%s%d" % (pre, i) for i in range(a, b + 1)]
    return [tok.strip()]


rows = list(csv.reader(open(BOM, encoding="utf-8")))
hdr, body = rows[0], rows[1:]

# V13-Zeilen (C300-C307, R300/R301) herausschneiden und fuer bom_v13 aufheben
v13_rows, rest = [], []
for r in body:
    refs = [x for tok in r[0].split() for x in parse_refs(tok)]
    if refs and all(x in V13_REFS for x in refs):
        v13_rows.append(r)
    else:
        rest.append(r)

root_refs, root_vals = board_info(BOARD_ROOT)
covered = set()
out = []
for r in rest:
    kept = [x for tok in r[0].split() for x in parse_refs(tok) if x in root_refs]
    if not kept:
        continue
    covered.update(kept)
    r[0] = " ".join(kept)
    r[3] = str(len(kept))  # qty
    out.append(r)

missing = sorted(set(root_refs) - covered)
by_fp = {}
for ref in missing:
    by_fp.setdefault(root_refs[ref], []).append(ref)
added = []
for fp, refs in sorted(by_fp.items()):
    vals = sorted({(root_vals.get(r, "") or "")[:40] for r in refs})
    added.append([" ".join(refs), "auto: " + (" / ".join(vals) if vals else "?"),
                  fp, str(len(refs)), "offen", "", "offen",
                  "Automatisch ergaenzt (V14): Teil liegt auf der Platine, BOM-Zeile fehlte (V9-Umbau)"])
out.extend(added)

with open(BOM, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(hdr)
    w.writerows(out)

# bom_v13 = Wurzel-BOM + V13-Zeilen
v13_board_refs, _ = board_info(BOARD_V13)
out_v13 = [r[:] for r in out]
for r in v13_rows:
    rr = [x for tok in r[0].split() for x in parse_refs(tok)]
    if rr and all(x in v13_board_refs for x in rr):
        out_v13.append(r[:])
with open(BOM_V13, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(hdr)
    w.writerows(out_v13)

# Verifikation (gleiche Logik wie pcb/bom_reconcile.py)
def expand_all(refs_field):
    out_ = []
    for tok in refs_field.replace(",", " ").split():
        m = re.match(r"^([A-Z]+)(\d+)-([A-Z]*)(\d+)$", tok)
        if m:
            pre1, n1, pre2, n2 = m.group(1), int(m.group(2)), m.group(3) or m.group(1), int(m.group(4))
            if pre1 == pre2:
                out_ += ["%s%d" % (pre1, i) for i in range(n1, n2 + 1)]
                continue
        out_.append(tok)
    return out_


def check(csv_path, board_path, label):
    rows_c = list(csv.reader(open(csv_path, encoding="utf-8")))
    boms = {x for r in rows_c[1:] for x in expand_all(r[0])}
    b, _ = board_info(board_path)
    brs = set(b)
    print("%s: Board %d, BOM %d | fehlt %s | ueberzaehlig %s" % (
        label, len(brs), len(boms),
        sorted(brs - boms) or "keine", sorted(boms - brs) or "keine"))


check(BOM, BOARD_ROOT, "bom.csv        ")
check(BOM_V13, BOARD_V13, "bom_v13.csv    ")
print("Ergaenzte Zeilen:", len(added), "| V13-Zeilen:", len(v13_rows))
