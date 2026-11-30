# -*- coding: utf-8 -*-
"""Abgleich: BOM-Referenzen (mit Bereichs-Expansion) vs. Board-Referenzen."""
import csv, pcbnew, os, re

ROOT = r"."
rows = list(csv.reader(open(os.path.join(ROOT, "bom", "bom.csv"), encoding="utf-8")))

def expand(tok):
    # "C100-C117" -> C100..C117 ; "TP1-TP8" -> TP1..TP8
    m = re.match(r"^([A-Z]+)(\d+)-([A-Z]*)(\d+)$", tok)
    if m:
        pre1, n1, pre2, n2 = m.group(1), int(m.group(2)), m.group(3) or m.group(1), int(m.group(4))
        if pre1 == pre2 or pre2 == "":
            return ["%s%d" % (pre1, i) for i in range(n1, n2 + 1)]
    return [tok]

bom_refs = set()
for r in rows[1:]:
    for tok in r[0].replace(",", " ").split():
        bom_refs.update(expand(tok))

board = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))
board_refs = set(fp.GetReference() for fp in board.GetFootprints())

missing = sorted(board_refs - bom_refs)
extra = sorted(bom_refs - board_refs)
print("Board-Refs:", len(board_refs), "| BOM-Refs:", len(bom_refs))
print("Im Board, aber nicht in BOM:", missing if missing else "keine")
print("In BOM, aber nicht im Board:", extra if extra else "keine")
