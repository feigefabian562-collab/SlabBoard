# -*- coding: utf-8 -*-
"""K5 â€“ Via-Detour-Router fuer blockierte Netze (VSYS, CHG_ACN, +5V_USBA_R).

Zwei-Lagen-Routing: Pad -> F.Cu-Stub -> Via -> B.Cu -> Via -> F.Cu-Stub -> Pad.
Alle Kandidaten werden lagenbewusst gegen Pads/Tracks/Vias/Kante geprueft
(Abstand >= 0,15 mm). Nur freie Wege werden gebaut; DRC am Ende.
"""
import pcbnew, os, sys, math, json, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"

CLEAR = 0.15
TRACK_W = 0.3
VIA_D, VIA_DRILL = 0.4, 0.2
EDGE_CLEAR = 0.6
TARGETS = ["WL_PETp0", "WL_PETn0", "USB4_DP", "USB4_DN", "PCIE_RST0_L__EGPIO26"]

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER"); sys.exit(1)

def pad_layers(p):
    ls = p.GetLayerSet()
    f = ls.Contains(pcbnew.F_Cu)
    b = ls.Contains(pcbnew.B_Cu)
    return "FB" if (f and b) else ("F" if f else ("B" if b else ""))

pads = []  # (cx,cy,hw,hh,net,layers)
for fp in board.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        w, h = p.GetSizeX() / 1e6, p.GetSizeY() / 1e6
        if abs(math.sin(math.radians(p.GetOrientationDegrees()))) > 0.5:
            w, h = h, w
        pads.append((pos.x / 1e6, pos.y / 1e6, w / 2, h / 2, p.GetNetname(), pad_layers(p)))

tracks = []  # (x1,y1,x2,y2,w,net,layer)
for t in board.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        pos = t.GetPosition()
        try:
            vw = t.GetWidth(pcbnew.F_Cu) / 1e6
        except Exception:
            vw = VIA_D
        tracks.append((pos.x / 1e6, pos.y / 1e6, pos.x / 1e6, pos.y / 1e6, vw, "", "FB"))
    else:
        s, e = t.GetStart(), t.GetEnd()
        layer = "F" if t.GetLayer() == pcbnew.F_Cu else "B"
        tracks.append((s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6, t.GetWidth() / 1e6, t.GetNetname(), layer))

def on_layer(entry_layers, want):
    return want in entry_layers or "FB" in entry_layers

def d_point_rect(px, py, r):
    return math.hypot(max(abs(px - r[0]) - r[2], 0.0), max(abs(py - r[1]) - r[3], 0.0))

def d_point_seg(px, py, s):
    x1, y1, x2, y2, w, _, _ = s
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)) - w / 2

def seg_clear(x1, y1, x2, y2, layer, net):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.05))
    for i in range(n + 1):
        t = i / n
        px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        if px < 73 + EDGE_CLEAR or px > 230 - EDGE_CLEAR or py < 33 + EDGE_CLEAR or py > 152 - EDGE_CLEAR:
            return False
        for r in pads:
            if r[4] == net or not on_layer(r[5], layer):
                continue
            if d_point_rect(px, py, r) < CLEAR + TRACK_W / 2:
                return False
        for s in tracks:
            if s[5] == net or not on_layer(s[6], layer):
                continue
            if d_point_seg(px, py, s) < CLEAR + TRACK_W / 2:
                return False
    return True

def via_clear(cx, cy, net):
    # Via ist durchgehend: auf BEIDEN Lagen pruefen; Pad-Abstand: Via-Radius + 0,15
    if cx < 73 + EDGE_CLEAR or cx > 230 - EDGE_CLEAR or cy < 33 + EDGE_CLEAR or cy > 152 - EDGE_CLEAR:
        return False
    for r in pads:
        if r[4] == net:
            continue
        if d_point_rect(cx, cy, r) < CLEAR + VIA_D / 2:
            return False
    for s in tracks:
        if s[5] == net:
            continue
        if d_point_seg(cx, cy, s) < CLEAR + VIA_D / 2:
            return False
    return True

def via_candidates(px, py):
    out = []
    for r in (1.1, 1.6):
        for k in range(8):
            a = math.radians(45 * k)
            out.append((round(px + r * math.cos(a), 3), round(py + r * math.sin(a), 3)))
    return out

def add_track(x1, y1, x2, y2, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(TRACK_W * 1e6))
    tr.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)
    tracks.append((x1, y1, x2, y2, TRACK_W, net, layer))   # sofort als Hindernis fuehren

def add_via(cx, cy, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(cx * 1e6)), int(round(cy * 1e6))))
    v.SetDrill(int(VIA_DRILL * 1e6))
    v.SetWidth(int(VIA_D * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)
    tracks.append((cx, cy, cx, cy, VIA_D, net, "FB"))      # sofort als Hindernis fuehren

def try_pair(a, b, net):
    (ax, ay), (bx, by) = a, b
    for va in via_candidates(ax, ay):
        if not via_clear(*va, net):
            continue
        if not seg_clear(ax, ay, va[0], va[1], "F", net):
            continue
        for vb in via_candidates(bx, by):
            if vb == va:
                continue
            if not via_clear(*vb, net):
                continue
            if not seg_clear(bx, by, vb[0], vb[1], "F", net):
                continue
            for path in (
                [va, vb],
                [va, (vb[0], va[1]), vb],
                [va, (va[0], vb[1]), vb],
            ):
                ok = all(seg_clear(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1], "B", net)
                         for i in range(len(path) - 1))
                if not ok:
                    continue
                # bauen
                add_via(*va, net)
                add_via(*vb, net)
                add_track(ax, ay, va[0], va[1], "F", net)
                for i in range(len(path) - 1):
                    add_track(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1], "B", net)
                add_track(bx, by, vb[0], vb[1], "F", net)
                return 1
    return 0

done = 0
for net in TARGETS:
    net_pads = [(x, y) for (x, y, hw, hh, n, l) in pads if n == net]
    net_pads.sort()
    if len(net_pads) < 2:
        print(net, ": <2 Pads"); continue
    pairs = 0
    for a, b in zip(net_pads, net_pads[1:]):
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05:
            continue
        pairs += try_pair(a, b, net)
    print("%-12s Pads=%d verbunden=%d" % (net, len(net_pads), pairs))
    done += pairs

pcbnew.SaveBoard(BOARD, board)
print("Via-Detours gebaut:", done)

r = subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all",
                    "--refill-zones", "--save-board",
                    "--output", os.path.join(ROOT, "out", "drc_router3.json"), BOARD],
                   capture_output=True, text=True, timeout=900)
d = json.load(open(os.path.join(ROOT, "out", "drc_router3.json"), encoding="utf-8-sig"))
print("DRC Verletzungen:", len(d.get("violations", [])), "| unverbunden:", len(d.get("unconnected_items", [])))
for v in d.get("violations", [])[:8]:
    its = v.get("items", [])
    print(" ", v.get("type"), "|", (its[0].get("description", "")[:70] if its else ""))

