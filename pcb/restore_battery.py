# -*- coding: utf-8 -*-
"""V8-Fix – interne Batterie-Baugruppe wieder in die Platine integrieren.

Quelle: Git-Stand bbafe07 (Zustand VOR der Powerbank-Entfernung; Namensnetze).
SlabLink-/Powerbank-Teile (J20, J21A/B, D2, Q14, Q15) bleiben draussen.
KiCad 10: Netze sind implizit (Namensnetze), keine Net-Sektion noetig.
"""
import os, subprocess

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

RESTORE = ["BT1", "J19", "U9", "U10", "Q7", "Q8", "Q9", "Q10", "Q11", "Q12", "Q13",
           "L8", "R1", "R2", "R3", "C1", "C2", "C3", "C30", "C31", "C74", "C75", "C76",
           "SW2"]

old_txt = subprocess.run(["git", "-C", ROOT, "show", "bbafe07:SlabBoard.kicad_pcb"],
                         capture_output=True, text=True, encoding="utf-8").stdout
if len(old_txt) < 1000:
    print("FEHLER: git show leer"); raise SystemExit(1)
cur_txt = open(BOARD, encoding="utf-8").read()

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

def re_search(blk):
    import re
    m = re.search(r'\(property "Reference" "([^"]+)"', blk)
    return m.group(1) if m else None

_, old_children, _ = parse_outer(old_txt)
old_fps = {}
for blk in old_children:
    if blk.startswith("(footprint "):
        m2 = re_search(blk)
        if m2 and m2 in RESTORE:
            old_fps[m2] = blk

print("Batterie-Footprints im Altstand gefunden:", len(old_fps), "/", len(RESTORE))

cur_head, cur_children, cur_tail = parse_outer(cur_txt)
fp_positions = [i for i, b in enumerate(cur_children) if b.startswith("(footprint ")]
fp_insert_at = (max(fp_positions) + 1) if fp_positions else len(cur_children)

insert_blocks = [old_fps[r] for r in RESTORE if r in old_fps]
out_children = list(cur_children)
for i, fb in enumerate(insert_blocks):
    out_children.insert(fp_insert_at + i, fb)

new_txt = "(" + cur_head + "".join(out_children) + cur_tail + ")"
open(BOARD, "w", encoding="utf-8", newline="\n").write(new_txt)
print("geschrieben:", BOARD, "| wiederhergestellt:", len(insert_blocks))
