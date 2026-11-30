# -*- coding: utf-8 -*-
"""Baut das PWR-Board (60 x 35 mm, 4 Lagen, schwarz): Platzierung + Netze + GND-Zonen.

U1 sitzt bei x=126 (Kanal zu J1 = 4,9 mm breit). Schaltbild:
J1 (10-pol) -> LM2596S-5.0 -> 33 uH -> +5V -> AMS1117-3.3 -> +3V3
"""
import pcbnew, os, sys

ROOT = r"."
PWR = os.path.join(ROOT, "pwr")
os.makedirs(PWR, exist_ok=True)
BOARD = os.path.join(PWR, "SlabPWR.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"

board = pcbnew.NewBoard(BOARD)
board.SetCopperLayerCount(4)

io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

def load(libname, fpname):
    return plug.FootprintLoad(os.path.join(LIB, libname + ".pretty"), fpname)

PARTS = [
    ("J1",  "Connector_Molex", "Molex_Pico-Lock_205338-0010_1x10-1MP_P2.00mm_Horizontal", "Power 10-pol (VSYS/5V/3V3/GND)", 107.0, 117.5, 90),
    ("U1",  "Package_TO_SOT_SMD", "TO-263-5_TabPin3", "LM2596S-5.0", 126.0, 108.0, 0),
    ("L1",  "Inductor_SMD", "L_Bourns-SRN1060", "33 uH 3 A", 140.0, 108.0, 0),
    ("D1",  "Diode_SMD", "D_SMA", "SS34", 130.0, 117.0, 0),
    ("C1",  "Capacitor_SMD", "CP_Elec_8x10", "100 uF 35 V", 118.0, 128.0, 0),
    ("C2",  "Capacitor_SMD", "CP_Elec_6.3x7.7", "220 uF 16 V", 151.0, 109.5, 0),
    ("C3",  "Capacitor_SMD", "C_0805_2012Metric", "100 nF", 112.5, 101.3, 0),
    ("C4",  "Capacitor_SMD", "C_0805_2012Metric", "100 nF", 143.5, 116.0, 0),
    ("U2",  "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", "AMS1117-3.3", 154.0, 126.0, 0),
    ("C5",  "Capacitor_SMD", "C_0805_2012Metric", "10 uF", 158.0, 119.0, 0),
    ("C6",  "Capacitor_SMD", "C_0805_2012Metric", "10 uF", 148.0, 131.0, 0),
    ("H1",  "MountingHole", "MountingHole_2.2mm_M2", "M2", 102.5, 102.5, 0),
    ("H2",  "MountingHole", "MountingHole_2.2mm_M2", "M2", 157.5, 102.5, 0),
    ("H3",  "MountingHole", "MountingHole_2.2mm_M2", "M2", 102.5, 132.5, 0),
    ("H4",  "MountingHole", "MountingHole_2.2mm_M2", "M2", 157.5, 132.5, 0),
]

placed = {}
for ref, lib, name, val, x, y, rot in PARTS:
    fp = load(lib, name)
    if fp is None:
        print("FEHLT:", lib, name); sys.exit(1)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    placed[ref] = fp
    print("platziert %-3s (%.1f, %.1f) rot %d" % (ref, x, y, rot))

for n in ("VSYS", "GND", "SW5V", "+5V", "+3V3"):
    board.Add(pcbnew.NETINFO_ITEM(board, n))

def net(name):
    return board.FindNet(name)

def setnet(ref, pad, name):
    found = False
    for p in placed[ref].Pads():
        if p.GetNumber() == pad:
            p.SetNet(net(name))
            found = True
    if not found:
        print("!! Pad %s.%s fehlt" % (ref, pad))

for pad, n in (("1", "VSYS"), ("2", "VSYS"), ("3", "GND"), ("4", "GND"),
               ("5", "+5V"), ("6", "+5V"), ("7", "+3V3"), ("8", "+3V3"),
               ("9", "GND"), ("10", "GND")):
    setnet("J1", pad, n)
for pad, n in (("1", "VSYS"), ("2", "SW5V"), ("3", "GND"), ("4", "+5V"), ("5", "GND")):
    setnet("U1", pad, n)
setnet("L1", "1", "SW5V"); setnet("L1", "2", "+5V")
setnet("D1", "1", "SW5V"); setnet("D1", "2", "GND")
setnet("C1", "1", "VSYS"); setnet("C1", "2", "GND")
setnet("C2", "1", "+5V"); setnet("C2", "2", "GND")
setnet("C3", "1", "VSYS"); setnet("C3", "2", "GND")
setnet("C4", "1", "+5V"); setnet("C4", "2", "GND")
setnet("U2", "1", "GND"); setnet("U2", "2", "+3V3"); setnet("U2", "3", "+5V")
setnet("C5", "1", "+5V"); setnet("C5", "2", "GND")
setnet("C6", "1", "+3V3"); setnet("C6", "2", "GND")

def line(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(int(x1 * 1e6), int(y1 * 1e6)))
    s.SetEnd(pcbnew.VECTOR2I(int(x2 * 1e6), int(y2 * 1e6)))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(int(0.15 * 1e6))
    board.Add(s)

line(100, 100, 160, 100)
line(160, 100, 160, 135)
line(160, 135, 100, 135)
line(100, 135, 100, 100)

for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net("GND"))
    z.SetLocalClearance(int(0.25 * 1e6))
    z.SetMinThickness(int(0.2 * 1e6))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    try:
        z.SetIslandRemovalMode(0)
        z.SetMinIslandArea(0)
    except Exception:
        pass
    out = z.Outline()
    out.NewOutline()
    for (px, py) in ((100.5, 100.5), (159.5, 100.5), (159.5, 134.5), (100.5, 134.5)):
        out.Append(int(px * 1e6), int(py * 1e6))
    board.Add(z)
    print("Zone", pcbnew.LayerName(layer))

def padpos(ref, num):
    best = None
    for p in placed[ref].Pads():
        if p.GetNumber() == num:
            area = p.GetSizeX() * p.GetSizeY()
            if best is None or area > best[0]:
                pos = p.GetPosition()
                best = (area, pos.x / 1e6, pos.y / 1e6)
    return None if best is None else (best[1], best[2])

def gnd_via(px, py, vx, vy):
    netg = net("GND")
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(px * 1e6), int(py * 1e6)))
    tr.SetEnd(pcbnew.VECTOR2I(int(vx * 1e6), int(vy * 1e6)))
    tr.SetWidth(int(0.5 * 1e6))
    tr.SetLayer(pcbnew.F_Cu)
    tr.SetNet(netg)
    board.Add(tr)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(vx * 1e6), int(vy * 1e6)))
    v.SetDrill(int(0.3 * 1e6))
    v.SetWidth(int(0.6 * 1e6))
    v.SetNet(netg)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)

for ref, num, dx, dy in (
        ("C1", "2", 2.3, 0.0),
        ("C2", "2", 2.3, 1.0),
        ("U1", "3", 4.0, 3.5),
        ("U2", "1", 1.8, -1.4),
        ("D1", "2", -2.5, -2.0),
        ("J1", "9", 2.4, -1.0)):
    pp = padpos(ref, num)
    if pp:
        gnd_via(pp[0], pp[1], pp[0] + dx, pp[1] + dy)

try:
    placed['C3'].Reference().SetVisible(False)
except Exception:
    pass

pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD)




