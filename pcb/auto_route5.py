# -*- coding: utf-8 -*-
"""K5 - Router mit Innenlagen-Detour (F/B -> Via -> In5/In2 -> Via -> F/B)."""
import pcbnew, os, sys, math, json, subprocess
from collections import defaultdict

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
DRC_IN = os.path.join(ROOT, "out", "drc_v135.json")
DRC_OUT = os.path.join(ROOT, "out", "drc_route_auto7.json")
CLEAR = 0.15
VIA_D, VIA_DR = 0.4, 0.2

board = pcbnew.LoadBoard(BOARD)

pads = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        w, h = p.GetSizeX() / 1e6, p.GetSizeY() / 1e6
        if abs(math.sin(math.radians(p.GetOrientationDegrees()))) > 0.5:
            w, h = h, w
        ls = p.GetLayerSet()
        f, b = ls.Contains(pcbnew.F_Cu), ls.Contains(pcbnew.B_Cu)
        lay = "FB" if (f and b) else ("F" if f else ("B" if b else ""))
        pads.append((pos.x / 1e6, pos.y / 1e6, w / 2, h / 2, p.GetNetname(), lay))

tracks = []
for t in board.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        pos = t.GetPosition()
        tracks.append((pos.x / 1e6, pos.y / 1e6, pos.x / 1e6, pos.y / 1e6, VIA_D, "", "FB"))
    else:
        s, e = t.GetStart(), t.GetEnd()
        lay = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B", pcbnew.In2_Cu: "In2", pcbnew.In5_Cu: "In5"}.get(t.GetLayer(), "F")
        tracks.append((s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6, t.GetWidth() / 1e6, t.GetNetname(), lay))

def on_layer(l, w):
    return w in l or "FB" in l

def d_rect(px, py, r):
    return math.hypot(max(abs(px - r[0]) - r[2], 0.0), max(abs(py - r[1]) - r[3], 0.0))

def d_seg(px, py, s):
    x1, y1, x2, y2, w, _, _ = s
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)) - w / 2

def seg_clear(x1, y1, x2, y2, layer, net, tw=0.2):
    # Innenlagen: SMD-Pads sind keine Hindernisse, aber Vias/THT schon
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.05))
    inner = layer in ("In2", "In5")
    for i in range(n + 1):
        t = i / n
        px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        if px < 73.6 or px > 229.4 or py < 33.6 or py > 151.4:
            return False
        for r in pads:
            if r[4] == net:
                continue
            if inner and r[5] in ("F", "B"):
                continue
            if not inner and not on_layer(r[5], layer):
                continue
            if d_rect(px, py, r) < CLEAR + tw / 2:
                return False
        for s in tracks:
            if s[5] == net:
                continue
            if inner and s[6] in ("F", "B"):
                continue
            if not inner and not on_layer(s[6], layer):
                continue
            if d_seg(px, py, s) < CLEAR + tw / 2:
                return False
    return True

def via_clear(cx, cy, net):
    for r in pads:
        if r[4] == net:
            continue
        if d_rect(cx, cy, r) < CLEAR + VIA_D / 2:
            return False
    for s in tracks:
        if s[5] == net:
            continue
        if d_seg(cx, cy, s) < CLEAR + VIA_D / 2:
            return False
    return True

def add_track(x1, y1, x2, y2, w, layer, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(int(round(x1 * 1e6)), int(round(y1 * 1e6))))
    tr.SetEnd(pcbnew.VECTOR2I(int(round(x2 * 1e6)), int(round(y2 * 1e6))))
    tr.SetWidth(int(w * 1e6))
    tr.SetLayer({"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "In2": pcbnew.In2_Cu, "In5": pcbnew.In5_Cu}[layer])
    tr.SetNet(board.FindNet(net))
    board.Add(tr)
    tracks.append((x1, y1, x2, y2, w, net, layer))

def add_via(cx, cy, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(int(round(cx * 1e6)), int(round(cy * 1e6))))
    v.SetDrill(int(VIA_DR * 1e6))
    v.SetWidth(int(VIA_D * 1e6))
    v.SetNet(board.FindNet(net))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)
    tracks.append((cx, cy, cx, cy, VIA_D, net, "FB"))

def route_net(net, a, la, b, lb):
    ax, ay = a
    bx, by = b
    w = 0.2
    layA = "F" if la in ("F", "FB") else "B"
    layB = "F" if lb in ("F", "FB") else "B"
    # 1) gleiche Lage direkt
    if layA == layB:
        for cand in ([(layA, (ax, ay), (bx, by))],
                     [(layA, (ax, ay), (bx, ay)), (layA, (bx, ay), (bx, by))],
                     [(layA, (ax, ay), (ax, by)), (layA, (ax, by), (bx, by))]):
            if all(seg_clear(p[0], p[1], q[0], q[1], l, net) for (l, p, q) in cand):
                for (l, p, q) in cand:
                    add_track(p[0], p[1], q[0], q[1], w, l, net)
                return True
    # 2) Innenlagen-Detour
    import math as _m
    offs = []
    for dist in (0.9, 1.1, 1.3, 1.5):
        for k in range(16):
            a = _m.radians(22.5 * k)
            offs.append((round(dist * _m.cos(a), 2), round(dist * _m.sin(a), 2)))
    for inner in ("In5", "In2"):
        for oa in offs:
            va = (round(ax + oa[0], 2), round(ay + oa[1], 2))
            if not via_clear(*va, net) or not seg_clear(ax, ay, va[0], va[1], layA, net):
                continue
            for ob in offs:
                vb = (round(bx + ob[0], 2), round(by + ob[1], 2))
                if vb == va or not via_clear(*vb, net) or not seg_clear(bx, by, vb[0], vb[1], layB, net):
                    continue
                for ipath in ([va, vb], [va, (vb[0], va[1]), vb], [va, (va[0], vb[1]), vb]):
                    if all(seg_clear(ipath[i][0], ipath[i][1], ipath[i + 1][0], ipath[i + 1][1], inner, net)
                           for i in range(len(ipath) - 1)):
                        add_via(*va, net)
                        add_via(*vb, net)
                        add_track(ax, ay, va[0], va[1], w, layA, net)
                        for i in range(len(ipath) - 1):
                            add_track(ipath[i][0], ipath[i][1], ipath[i + 1][0], ipath[i + 1][1], w, inner, net)
                        add_track(bx, by, vb[0], vb[1], w, layB, net)
                        return True
    return False

d = json.load(open(DRC_IN, encoding="utf-8-sig"))
cnt = defaultdict(int)
for u in d.get("unconnected_items", []):
    for it in u.get("items", []):
        desc = it.get("description", "")
        if "[" in desc and "]" in desc:
            cnt[desc.split("[", 1)[1].split("]", 1)[0]] += 1

targets = [n for n, c in cnt.items() if c == 2]
print("Kandidaten:", len(targets))
netpads = defaultdict(list)
for r in pads:
    if r[4]:
        netpads[r[4]].append(((r[0], r[1]), r[5]))

routed = 0
for net in sorted(targets):
    pts = netpads.get(net, [])
    if len(pts) < 2:
        continue
    (a, la), (b, lb) = pts[0], pts[1]
    if math.hypot(a[0] - b[0], a[1] - b[1]) > 40:
        continue
    if route_net(net, a, la, b, lb):
        routed += 1
        print("  ok  %-28s (%.1f,%.1f)%s-(%.1f,%.1f)%s" % (net, a[0], a[1], la, b[0], b[1], lb))

pcbnew.SaveBoard(BOARD, board)
print("Geroutet:", routed)
subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all",
                "--refill-zones", "--save-board", "--output", DRC_OUT, BOARD],
               capture_output=True, text=True, timeout=1800)
dd = json.load(open(DRC_OUT, encoding="utf-8-sig"))
print("DRC:", len(dd.get("violations", [])), "Verletzungen |", len(dd.get("unconnected_items", [])), "unverbunden")


