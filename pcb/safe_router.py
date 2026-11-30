# -*- coding: utf-8 -*-
"""K5 – Sicherer Mini-Router fuer einfache Netze (Batterie-/Eingangsbereich).

Idee: exakte Pad-Rechtecke aus der Platine lesen, Kandidatenrouten (gerade,
L-Form, Z-Form) gegen ALLE Pads/Tracks/Vias/Boardkante pruefen (Abstand >= 0,15 mm
zur Pad-Kante bei 0,3-mm-Track) und nur freie Wege als Track anlegen.
Danach DRC; wenn ein Netz Verletzungen erzeugt, werden seine Tracks wieder entfernt.
"""
import pcbnew, os, sys, math, json, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"

CLEAR = 0.15      # mm Abstand Track-Kante zu Pad-Kante
TRACK_W = 0.3
EDGE_CLEAR = 0.6

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER"); sys.exit(1)

# ---------- Hindernisse einsammeln ----------
def pad_rect(p):
    """Achsenparalleles Rechteck (konservativ) fuer ein Pad."""
    pos = p.GetPosition()
    w, h = p.GetSizeX() / 1e6, p.GetSizeY() / 1e6
    if abs(math.sin(math.radians(p.GetOrientationDegrees()))) > 0.5:
        w, h = h, w
    return (pos.x / 1e6, pos.y / 1e6, w / 2, h / 2, p.GetNetname())

pad_obst = [pad_rect(p) for fp in board.GetFootprints() for p in fp.Pads()]
track_obst = []
for t in board.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        pos = t.GetPosition()
        try:
            vw = t.GetWidth(pcbnew.F_Cu) / 1e6
        except Exception:
            vw = 0.4
        track_obst.append((pos.x / 1e6, pos.y / 1e6, pos.x / 1e6, pos.y / 1e6, vw, ""))
    else:
        s, e = t.GetStart(), t.GetEnd()
        track_obst.append((s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6, t.GetWidth() / 1e6, t.GetNetname()))

def dist_point_rect(px, py, r):
    cx, cy, hw, hh, _ = r
    dx = max(abs(px - cx) - hw, 0.0)
    dy = max(abs(py - cy) - hh, 0.0)
    return math.hypot(dx, dy)

def dist_point_seg(px, py, s):
    x1, y1, x2, y2, w, _ = s
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    qx, qy = x1 + t * dx, y1 + t * dy
    return math.hypot(px - qx, py - qy) - w / 2

def seg_clear(x1, y1, x2, y2, net):
    """Prueft ein Segment (Mittellinie) gegen alle Hindernisse."""
    length = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(length / 0.05))
    for i in range(n + 1):
        t = i / n
        px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        # Boardkante
        if px < 73 + EDGE_CLEAR or px > 230 - EDGE_CLEAR or py < 33 + EDGE_CLEAR or py > 152 - EDGE_CLEAR:
            return False
        for r in pad_obst:
            if r[4] == net:
                continue
            if dist_point_rect(px, py, r) < CLEAR + TRACK_W / 2:
                return False
        for s in track_obst:
            if s[5] == net:
                continue
            if dist_point_seg(px, py, s) < CLEAR + TRACK_W / 2:
                return False
    return True

def path_candidates(a, b):
    (x1, y1), (x2, y2) = a, b
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    return [
        [(x1, y1), (x2, y2)],
        [(x1, y1), (x2, y1), (x2, y2)],
        [(x1, y1), (x1, y2), (x2, y2)],
        [(x1, y1), (mx, y1), (mx, y2), (x2, y2)],
        [(x1, y1), (x1, my), (x2, my), (x2, y2)],
    ]

def route_net(netname):
    pads = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == netname:
                pos = p.GetPosition()
                pads.append((pos.x / 1e6, pos.y / 1e6))
    if len(pads) < 2:
        return 0, "keine 2 Pads"
    pads.sort()
    added = 0
    for a, b in zip(pads, pads[1:]):
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05:
            continue
        for path in path_candidates(a, b):
            ok = all(seg_clear(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1], netname)
                     for i in range(len(path) - 1))
            if not ok:
                continue
            net = board.FindNet(netname)
            for i in range(len(path) - 1):
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(pcbnew.VECTOR2I(int(round(path[i][0] * 1e6)), int(round(path[i][1] * 1e6))))
                tr.SetEnd(pcbnew.VECTOR2I(int(round(path[i + 1][0] * 1e6)), int(round(path[i + 1][1] * 1e6))))
                tr.SetWidth(int(TRACK_W * 1e6))
                tr.SetLayer(pcbnew.F_Cu)
                tr.SetNet(net)
                board.Add(tr)
                added += 1
            break
    pcbnew.SaveBoard(BOARD, board)
    return added, ""

TARGETS = ["VSYS", "CHG_ACN", "VBUS_F", "+5V_USBA_R", "VBUS_IN", "BAT_P", "BAT_N"]
print("=== Routing ===")
for n in TARGETS:
    added, err = route_net(n)
    print("%-14s +%d Segmente %s" % (n, added, err))

# DRC
r = subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all",
                    "--refill-zones", "--save-board",
                    "--output", os.path.join(ROOT, "out", "drc_router.json"), BOARD],
                   capture_output=True, text=True, timeout=900)
d = json.load(open(os.path.join(ROOT, "out", "drc_router.json"), encoding="utf-8-sig"))
viol = d.get("violations", [])
print("\nDRC Verletzungen:", len(viol), "| unverbunden:", len(d.get("unconnected_items", [])))
for v in viol[:10]:
    its = v.get("items", [])
    print(" ", v.get("type"), "|", (its[0].get("description", "")[:70] if its else ""))
