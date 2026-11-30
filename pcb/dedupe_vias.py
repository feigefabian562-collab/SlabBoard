# -*- coding: utf-8 -*-
"""Entfernt doppelte Vias (gleiche Position + gleiches Netz)."""
import re, os

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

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
seen = set()
out = []
removed = 0
for blk in children:
    if blk.startswith("(via"):
        m_at = re.search(r"\(at (-?[\d.]+) (-?[\d.]+)\)", blk)
        m_net = re.search(r'\(net "([^"]*)"\)', blk)
        if m_at and m_net:
            key = (round(float(m_at.group(1)), 3), round(float(m_at.group(2)), 3), m_net.group(1))
            if key in seen:
                removed += 1
                continue
            seen.add(key)
    out.append(blk)
open(BOARD, "w", encoding="utf-8", newline="\n").write("(" + head0 + "".join(out) + tail0 + ")")
print("doppelte Vias entfernt:", removed)
