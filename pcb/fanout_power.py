# -*- coding: utf-8 -*-
"""K5 – Stromversorgung des Sockels: Fanout-Vias + Power-Zonen.

Fuer jeden Power-Pad des AM5-Sockels (VDDCR, VDDCR_SOC, VDDIO_MEM_S3, VDD_MISC,
VDD_18, VDD_MISC_S5, VDD_18_S5) wird ein 0,4/0,2-mm-Via im Zwischenraum des
Hex-Rasters gesetzt (Abstand 0,54 mm zu den drei umliegenden Pads, 0,1 mm Rest) und
mit einem 0,2-mm-Stub angebunden. Die Vias werden ueber Power-Zonen auf den
Innenlagen verbunden (In3: VDDCR/VDDCR_SOC/VDDIO_MEM_S3, In5: VDD_MISC/VDD_18,
In2: VDD_MISC_S5/VDD_18_S5). GND-Zonen auf In2/In3/In5 werden dafuer entfernt.
Geometrie-Basis: research/fab.md (Via 0,40/0,20, Klasse 8), research/risk.md.
Vorher: Leiterplatteneditor geschlossen. Laeuft mit KiCads python.exe.
"""
import pcbnew, os, sys, math

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")

POWER = {"VDDCR", "VDDCR_SOC", "VDDIO_MEM_S3", "VDD_MISC", "VDD_18", "VDD_MISC_S5", "VDD_18_S5"}
OFFSETS = [(0.47, 0.27), (-0.47, 0.27), (0.47, -0.27), (-0.47, -0.27), (0.0, 0.54), (0.0, -0.54)]
PAD_CLEAR = 0.54 - 0.002   # 0,24 (Pad r) + 0,20 (Via r) + 0,10 (Regel) = 0,54
VIA_CLEAR = 0.50 - 0.002   # 0,20 + 0,20 + 0,10

ZONES = {
    # net: (layer, x0, y0, x1, y1)
    "VDDCR":        ("In3.Cu", 94.9, 85.9, 118.1, 102.4),
    "VDDCR_SOC":    ("In3.Cu", 95.9, 82.6, 107.3, 86.3),
    "VDDIO_MEM_S3": ("In3.Cu", 107.7, 82.6, 117.7, 86.3),
    "VDD_MISC":     ("In5.Cu", 95.3, 101.3, 104.9, 104.9),
    "VDD_18":       ("In5.Cu", 106.2, 102.2, 109.1, 104.9),
    "VDD_MISC_S5":  ("In2.Cu", 104.2, 102.2, 106.2, 104.9),
    "VDD_18_S5":    ("In2.Cu", 107.9, 103.0, 109.1, 104.9),
}

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine nicht geladen"); sys.exit(1)

u1 = board.FindFootprintByReference("U1")
pads = []
power_pads = []
for p in u1.Pads():
    pos = p.GetPosition()
    x, y = pos.x / 1e6, pos.y / 1e6
    net = p.GetNetname()
    pads.append((x, y))
    if net in POWER:
        power_pads.append((p, x, y, net))
print("U1-Pads gesamt: %d, Power-Pads: %d" % (len(pads), len(power_pads)))

def pad_ok(cx, cy):
    for (px, py) in pads:
        dx, dy = cx - px, cy - py
        if dx * dx + dy * dy < PAD_CLEAR * PAD_CLEAR:
            return False
    return True

def via_ok(cx, cy):
    for (vx, vy) in used_vias:
        dx, dy = cx - vx, cy - vy
        if dx * dx + dy * dy < VIA_CLEAR * VIA_CLEAR:
            return False
    return True

used_vias = []
added = 0
stuck = 0
F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu

for p, x, y, net in power_pads:
    netobj = p.GetNet()
    placed = None
    for ox, oy in OFFSETS:
        cx, cy = round(x + ox, 3), round(y + oy, 3)
        if pad_ok(cx, cy) and via_ok(cx, cy):
            placed = (cx, cy)
            break
    if placed is None:
        stuck += 1
        continue
    cx, cy = placed
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pcbnew.VECTOR2I(int(round(cx * 1e6)), int(round(cy * 1e6))))
    via.SetDrill(int(0.2 * 1e6))
    via.SetWidth(int(0.4 * 1e6))
    via.SetNet(netobj)
    via.SetLayerPair(F_Cu, B_Cu)
    board.Add(via)
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(p.GetPosition())
    tr.SetEnd(via.GetPosition())
    tr.SetWidth(int(0.2 * 1e6))
    tr.SetLayer(F_Cu)
    tr.SetNet(netobj)
    board.Add(tr)
    used_vias.append((cx, cy))
    added += 1

print("Vias + Stubs gesetzt: %d, verwaist (kein freier Zwischenraum): %d" % (added, stuck))

# GND-Zonen von In2/In3/In5 entfernen
removed_zones = 0
for z in list(board.Zones()):
    if z.GetNetname() == "GND" and pcbnew.LayerName(z.GetLayer()) in ("In2.Cu", "In3.Cu", "In5.Cu"):
        board.Remove(z)
        removed_zones += 1
print("GND-Zonen entfernt (In2/In3/In5):", removed_zones)

# Power-Zonen anlegen
for netname, (lname, x0, y0, x1, y1) in ZONES.items():
    net = board.FindNet(netname)
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(lname))
    z.SetNet(net)
    z.SetLocalClearance(int(0.2 * 1e6))
    z.SetMinThickness(int(0.25 * 1e6))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = pcbnew.SHAPE_POLY_SET()
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        chain.Append(int(px * 1e6), int(py * 1e6))
    chain.SetClosed(True)
    outline.AddOutline(chain)
    z.AddPolygon(outline.Outline(0))
    board.Add(z)
    print("Power-Zone %-14s auf %-6s (%5.1f,%5.1f)-(%5.1f,%5.1f)" % (netname, lname, x0, y0, x1, y1))

pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD)
