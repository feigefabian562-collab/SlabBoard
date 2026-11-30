# -*- coding: utf-8 -*-
"""Parst die JEDEC-Pinbelegung koordinatenbasiert (Spalten!) aus dem PDF."""
import pymupdf, json, re
from collections import defaultdict

PDF = r".\research\datasheets\ddr5_sodimm_pinout.pdf"
doc = pymupdf.open(PDF)

pairs = {}
rows_total = 0
for pno in range(6, 12):
    page = doc[pno]
    words = page.get_text("words")   # (x0,y0,x1,y1,text,block,line,word)
    # Zeilen gruppieren (y-Toleranz 3)
    lines = defaultdict(list)
    for w in words:
        x0, y0, x1, y1, txt = w[0], w[1], w[2], w[3], w[4]
        key = round(y0 / 3.0)
        lines[key].append((x0, txt))
    for key in sorted(lines):
        toks = [t for (x, t) in sorted(lines[key])]
        rows_total += 1
        # Paare: Zahl, Symbol, Zahl, Symbol ...
        k = 0
        while k < len(toks) - 1:
            if re.fullmatch(r"\d{1,3}", toks[k]) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,19}", toks[k + 1]):
                pin = int(toks[k])
                sym = toks[k + 1]
                if 1 <= pin <= 262 and pin not in pairs:
                    pairs[pin] = sym
                k += 2
            else:
                k += 1

print("Zeilen geprüft:", rows_total, "| Pins:", len(pairs))
missing = [p for p in range(1, 263) if p not in pairs]
print("fehlend:", missing)
dups = len(set(pairs.values()))
print("eindeutige Symbole:", dups, "von", len(pairs))
json.dump({str(k): v for k, v in sorted(pairs.items())},
          open(r".\data\ddr5_sodimm_pins.json", "w"), indent=1)
print("neu gespeichert")
