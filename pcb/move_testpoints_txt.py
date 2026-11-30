# -*- coding: utf-8 -*-
"""Testpunkte TP1-TP8 per Text-Manipulation an die freie linke Kante versetzen.

Ziel: 2 Spalten x 4 Zeilen bei x=75/77, y=43..49 (frei: zwischen H2 oben, H5 rechts,
U2 unten). Die Silk-Beschriftungen werden ENTFERNT – der Netzmame steht als Value
im Footprint (im Editor/3D sichtbar), damit es keine Silk-Kollisionen gibt.
"""
import re, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

# TP1..TP8 -> (x, y)
POS = {
    "TP1": (74.3, 44.0),  "TP2": (76.86, 44.0),
    "TP3": (74.3, 46.56), "TP4": (76.86, 46.56),
    "TP5": (74.3, 49.12), "TP6": (76.86, 49.12),
    "TP7": (74.3, 51.68), "TP8": (76.86, 51.68),
}
LABELS = {"VDDCR", "VDDCR_SOC", "VDDIO_MEM_S3", "VDD_MISC", "+3V3", "+5V", "VBUS_IN", "GND"}

txt = open(BOARD, encoding="utf-8").read()

def parse_outer(s):
    i = s.index("(")
    j = s.rindex(")")
    body = s[i + 1:j]
    blocks = []
    depth = 0
    start = None
    in_str = False
    esc = False
    for k, ch in enumerate(body):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "(":
            if depth == 0:
                start = k
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start is not None:
                blocks.append((start, k + 1, body[start:k + 1]))
                start = None
    head = body[:blocks[0][0]] if blocks else body
    tail = body[blocks[-1][1]:] if blocks else ""
    return head, [b[2] for b in blocks], tail

head0, children, tail0 = parse_outer(txt)
out = []
moved = 0
dropped = 0
for blk in children:
    if blk.startswith("(footprint "):
        m = re.search(r'\(property "Reference" "(TP[1-8])"', blk)
        if m:
            ref = m.group(1)
            x, y = POS[ref]
            m2 = re.search(r"\(at (-?[\d.]+) (-?[\d.]+)((?: -?[\d.]+)?)\)", blk)
            if m2:
                new_at = "(at %g %g%s)" % (x, y, m2.group(3) or "")
                blk = blk[:m2.start()] + new_at + blk[m2.end():]
                moved += 1
            # Reference-Text auf Silk verstecken (Value traegt den Netznamen)
            m3 = re.search(r'\(property "Reference" "' + ref + r'".*?\(layer "F\.SilkS"\)', blk, re.S)
            if m3 and "(hide yes)" not in m3.group(0):
                blk = blk[:m3.end()] + " (hide yes)" + blk[m3.end():]
    elif blk.startswith("(gr_text ") and any(blk.startswith('(gr_text "%s"' % n) for n in LABELS):
        dropped += 1
        continue  # Beschriftung entfernen
    out.append(blk)

new_txt = "(" + head0 + "".join(out) + tail0 + ")"
open(BOARD, "w", encoding="utf-8", newline="\n").write(new_txt)
print("TP verschoben:", moved, "| Beschriftungen entfernt:", dropped, "| geschrieben:", BOARD)
