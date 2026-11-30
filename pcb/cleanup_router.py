# -*- coding: utf-8 -*-
"""Entfernt die Router-Tracks/Vias der drei Netze (0,3-mm-Segmente + Vias)."""
import os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
NETS = ("VSYS", "CHG_ACN", "+5V_USBA_R")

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
rem_seg = rem_via = 0
for blk in children:
    if blk.startswith("(segment") and "(width 0.3)" in blk and any('(net "%s")' % n in blk for n in NETS):
        rem_seg += 1
        continue
    if blk.startswith("(via") and any('(net "%s")' % n in blk for n in NETS):
        rem_via += 1
        continue
    out.append(blk)
open(BOARD, "w", encoding="utf-8", newline="\n").write("(" + head0 + "".join(out) + tail0 + ")")
print("entfernt: %d Segmente, %d Vias" % (rem_seg, rem_via))
