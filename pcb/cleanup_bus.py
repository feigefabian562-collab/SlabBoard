# -*- coding: utf-8 -*-
"""Entfernt die Strom-Bus-Segmente/Vias (Breiten 1,0/1,2/2,0) der Netze VDDCR/VDDCR_SOC."""
import re, os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
txt = open(BOARD, encoding="utf-8").read()

def parse_outer(s):
    i = s.index("("); j = s.rindex(")")
    body = s[i+1:j]
    blocks = []; depth = 0; start = None; in_str = False; esc = False
    for k, ch in enumerate(body):
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True
        elif ch == "(":
            if depth == 0: start = k
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start is not None:
                blocks.append((start, k+1, body[start:k+1])); start = None
    head = body[:blocks[0][0]] if blocks else body
    tail = body[blocks[-1][1]:] if blocks else ""
    return head, [b[2] for b in blocks], tail

head0, children, tail0 = parse_outer(txt)
out = []
rem = 0
for blk in children:
    if blk.startswith("(segment"):
        mw = re.search(r"\(width ([\d.]+)\)", blk)
        mn = re.search(r'\(net "([^"]*)"\)', blk)
        if mw and mn and mn.group(1) in ("VDDCR", "VDDCR_SOC") and mw.group(1) in ("1", "1.0", "1.2", "2", "2.0"):
            rem += 1; continue
    if blk.startswith("(via"):
        ms = re.search(r"\(size ([\d.]+)\)", blk)
        mn = re.search(r'\(net "([^"]*)"\)', blk)
        if ms and mn and mn.group(1) in ("VDDCR", "VDDCR_SOC") and ms.group(1) in ("0.6",):
            rem += 1; continue
    out.append(blk)
open(BOARD, "w", encoding="utf-8", newline="\n").write("(" + head0 + "".join(out) + tail0 + ")")
print("entfernt:", rem)
