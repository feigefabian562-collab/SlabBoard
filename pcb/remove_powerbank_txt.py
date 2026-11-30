# -*- coding: utf-8 -*-
"""Powerbank-Block per Text-Manipulation entfernen + J22 als Display-Dock auf B.Cu spiegeln.

Grund: pcbnew.Board.Remove() crasht in diesem KiCad-Build (SWIG-'thisown'-Fehler).
Quotenbewusster s-Expression-Parser, der Header/Whitespace erhaelt.
J22 (25-pol) wird in Y gespiegelt (Pads/Grafik/Texte auf B-Lagen), auf (100,146)
gesetzt und zum Display-Dock umbenannt.
"""
import re, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

REMOVE = ["BT1", "J19", "U9", "U10", "Q7", "Q8", "Q9", "Q10", "Q11", "Q12", "Q13",
          "L8", "R1", "R2", "R3", "J20", "J21A", "J21B", "D2", "Q14", "Q15", "SW2",
          "C1", "C2", "C3", "C30", "C31", "C74", "C75", "C76"]

txt = open(BOARD, encoding="utf-8").read()

def parse_outer(s):
    """Zerlegt einen s-Ausdruck in (head, [Kinder], tail); head enthaelt den Namen."""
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

def neg(v):
    s = "%.6f" % -v
    return s.rstrip("0").rstrip(".") if "." in s else s

def negate_y(s):
    return re.sub(r"\((at|start|end|center|mid) (-?[\d.]+) (-?[\d.]+)((?: -?[\d.]+)?)\)",
                  lambda m: "(%s %s %s%s)" % (m.group(1), m.group(2), neg(float(m.group(3))), m.group(4) or ""),
                  s)

def swap_layers(s):
    for f, b in [("F.Cu", "B.Cu"), ("F.Mask", "B.Mask"), ("F.Paste", "B.Paste"),
                 ("F.SilkS", "B.SilkS"), ("F.Fab", "B.Fab"), ("F.CrtYd", "B.CrtYd"),
                 ("F.Adhes", "B.Adhes"), ("F.SolderMask", "B.SolderMask")]:
        s = s.replace('"%s"' % f, '"%s"' % b)
    return s

def find_close(s, start):
    depth = 0
    in_str = False
    esc = False
    for k in range(start, len(s)):
        ch = s[k]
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
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return k
    return -1

def mirror_text_child(ch):
    """Text auf B-Seite: Lagen tauschen, y spiegeln, Rotation 180-rot, (justify mirror)."""
    ch = swap_layers(ch)
    ch = negate_y(ch)
    m = re.search(r"\(at (-?[\d.]+) (-?[\d.]+)((?: -?[\d.]+)?)\)", ch)
    if m:
        if m.group(3):
            rot = float(m.group(3))
            new_rot = (180 - rot) % 360
            ch = ch[:m.start(3)] + " " + ("%.6f" % new_rot).rstrip("0").rstrip(".") + ch[m.end(3):]
        else:
            ch = ch[:m.end(2)] + " 180" + ch[m.end(2):]
    if "(justify mirror)" not in ch:
        e = ch.find("(effects")
        if e >= 0:
            close = find_close(ch, e)
            if close >= 0:
                ch = ch[:close] + "\n\t\t\t\t\t(justify mirror)" + ch[close:]
    return ch

def mirror_j22(blk):
    head, children, tail = parse_outer(blk)
    out = []
    for ch in children:
        if ch.startswith("(layer "):
            out.append(swap_layers(ch))
        elif ch.startswith("(at "):
            out.append("(at 106 37.5)")
        elif ch.startswith("(fp_text ") or ch.startswith("(property "):
            out.append(mirror_text_child(ch))
        else:
            out.append(swap_layers(negate_y(ch)))
    return "(" + head + "".join(out) + tail + ")"

head0, children, tail0 = parse_outer(txt)
print("Kinder der Platine:", len(children))

out_children = []
removed = []
j22_done = False
for blk in children:
    if blk.startswith("(footprint "):
        m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        ref = m.group(1) if m else None
        if ref in REMOVE:
            removed.append(ref)
            continue
        if ref == "J22":
            blk = mirror_j22(blk)
            blk = blk.replace("SlabLink oben 25-pol. (Platzhalter fuer I-PEX",
                              "Display-Dock 25-pol (Pogo + 4 Magnete, Gehaeuse)")
            j22_done = True
    out_children.append(blk)

missing = [r for r in REMOVE if r not in removed]
print("Entfernt (%d): %s" % (len(removed), " ".join(removed)))
print("Fehlend: %s" % missing)
print("J22 umgestellt:", j22_done)

new_txt = "(" + head0 + "".join(out_children) + tail0 + ")"
open(BOARD, "w", encoding="utf-8", newline="\n").write(new_txt)
print("geschrieben:", BOARD, len(new_txt), "Zeichen")
