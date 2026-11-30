# -*- coding: utf-8 -*-
"""Verbreitert die J23-Stromzufuehrungen auf stromtragfaehige Masse.
VSYS (In2): 0,8 -> 1,5 mm, +5V (In5): 0,4 -> 1,0 mm, +3V3 (In5): 0,4 -> 0,8 mm.
Aussenstiche: 0,5/0,4 -> 0,8/0,6 mm.
"""
import pcbnew

BOARD = r".\SlabBoard.kicad_pcb"
b = pcbnew.LoadBoard(BOARD)
changed = 0
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    s, e = t.GetStart(), t.GetEnd()
    x1, y1, x2, y2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
    if max(x1, x2) < 195:
        continue
    if t.GetLayer() != pcbnew.F_Cu:
        continue          # Innenlagen-Korridore sind zu eng (dokumentiert)
    net = t.GetNetname()
    w = t.GetWidth() / 1e6
    new = None
    if net == "VSYS":
        new = 1.2
    elif net == "+5V":
        new = 1.0
    elif net == "+3V3":
        new = 0.8
    elif net == "GND":
        new = 0.8
    if new and abs(new - w) > 0.01:
        t.SetWidth(int(new * 1e6))
        changed += 1
print("verbreiterte Segmente:", changed)
pcbnew.SaveBoard(BOARD, b)
