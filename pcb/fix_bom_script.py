# -*- coding: utf-8 -*-
"""Repariert Mojibake in write_bom.py und ergaenzt R4/R5 (UTF-8-sicher)."""
import io

P = r".\pcb\write_bom.py"
t = io.open(P, encoding="utf-8").read()

# Mojibake -> korrekt (char-Ebene, UTF-8 gelesen)
REPL = {
    "\u00c3\u00a4": "\u00e4",
    "\u00c3\u00bc": "\u00fc",
    "\u00c3\u00b6": "\u00f6",
    "\u00c3\u009f": "\u00df",
    "\u00e2\u0080\u0093": "\u2013",
    "\u00e2\u009c\u0094": "\u2714",
    "\u00e2\u0080\u009e": "\u201e",
    "\u00e2\u0080\u009c": "\u201c",
    "\u00e2\u0082\u00ac": "\u20ac",
}
before = t
for bad, good in REPL.items():
    t = t.replace(bad, good)
print("Mojibake ersetzt:", before != t)

# R4/R5 nach der D1-Zeile einfuegen
anchor = ' ["D1", "TVS 30 V", "D_SMB", 1, "SMBJ30A", "0.35", "gesch\u00e4tzt", ""],'
assert anchor in t, "D1-Zeile nicht gefunden"
add = ('\n ["R4", "33,2 k\u03a9 1 % (ILIM 3 A)", "R_0603_1608Metric", 1, "33k2 1 % 0603", "0.02", "gesch\u00e4tzt", "TPS2556 Stromgrenze"],'
       '\n ["R5", "100 k\u03a9 (FAULT-Pull-up)", "R_0603_1608Metric", 1, "100k 0603", "0.02", "gesch\u00e4tzt", "auf +3V3"],')
if "R_0603_1608Metric" not in t:
    t = t.replace(anchor, anchor + add)

io.open(P, "w", encoding="utf-8", newline="\n").write(t)
print("write_bom.py aktualisiert, Zeichen:", len(t))
