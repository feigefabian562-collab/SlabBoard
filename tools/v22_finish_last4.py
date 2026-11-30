# -*- coding: utf-8 -*-
"""
SlabBoard V22 — Exact HDI Completion (Strategy 1B Automatic Blind Vias + Minimal Surgical Rip-Up).
Startet vom 592/596 DRC-0-Stand (SNAP_592), verbindet J6.72 +3V3 und loest die letzten 3 DDR5-Netze
mit minimalem Rip-Up-Radius (0.0 -> 0.45 -> 0.85 mm) inkl. automatischer Blind-Via-Erschliessung fuer
alle beteiligten Pads auf exakt DRC violations=0, unconnected=0!
"""
import os, sys, re, json, math, shutil, struct, subprocess, collections
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import wx
wx.DisableAsserts()
import pcbnew

REPO = r"."
sys.path.insert(0, os.path.join(REPO, "tools"))
import v22_complete_slabboard_main as m

V13_PCB = m.V13_PCB
SCRATCH = m.SCRATCH
SNAP_592 = os.path.join(SCRATCH, "SlabBoard_v13_after592.kicad_pcb")
ALL_8 = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu]

for pp in (m.V13_PRO, m.ROOT_PRO):
    if os.path.exists(pp):
        pro = json.load(open(pp, encoding="utf-8"))
        pro["board"]["design_settings"]["rules"]["allow_blind_buried_vias"] = True
        pro["board"]["design_settings"]["rules"]["allow_microvias"] = True
        json.dump(pro, open(pp, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def add_blind_via(board, x, y, net, l_top, l_bot, d=0.24, dr=0.11):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(m.pt(x, y))
    v.SetWidth(m.mm(d))
    v.SetDrill(m.mm(dr))
    v.SetViaType(pcbnew.VIATYPE_BLIND)
    v.SetLayerPair(l_top, l_bot)
    v.SetNet(net)
    board.Add(v)
    return v


def can_blind_via(board, vx, vy, net_name, idx_a, idx_b):
    if vx < 73.65 or vx > 229.35 or vy < 33.65 or vy > 151.35:
        return False
    lo, hi = min(idx_a, idx_b), max(idx_a, idx_b)
    span_names = {board.GetLayerName(ALL_8[i]) for i in range(lo, hi + 1)}
    vr, vdr = 0.120, 0.055
    for fp in board.GetFootprints():
        for p in fp.Pads():
            attr = p.GetAttribute()
            bb = p.GetBoundingBox()
            px = (bb.GetLeft() + bb.GetRight()) / 2e6
            py = (bb.GetTop() + bb.GetBottom()) / 2e6
            hx = (bb.GetRight() - bb.GetLeft()) / 2e6
            hy = (bb.GetBottom() - bb.GetTop()) / 2e6
            if attr in (pcbnew.PAD_ATTRIB_NPTH, pcbnew.PAD_ATTRIB_PTH):
                dr = p.GetDrillSizeX() / 2e6
                if math.hypot(vx - px, vy - py) < dr + vdr + 0.17:
                    return False
                if p.GetNetname() != net_name:
                    if math.hypot(max(abs(vx - px) - hx, 0.0), max(abs(vy - py) - hy, 0.0)) < vr + 0.18:
                        return False
            else:
                if p.GetNetname() == net_name:
                    continue
                p_lays = {board.GetLayerName(l) for l in p.GetLayerSet().CuStack()}
                if not (p_lays & span_names):
                    continue
                if math.hypot(max(abs(vx - px) - hx, 0.0), max(abs(vy - py) - hy, 0.0)) < vr + 0.115:
                    return False
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            tx, ty = tr.GetPosition().x / 1e6, tr.GetPosition().y / 1e6
            tdr = tr.GetDrillValue() / 2e6
            if math.hypot(vx - tx, vy - ty) < tdr + vdr + 0.165:
                return False
            if tr.GetNetname() != net_name:
                # Pruefe ob sich Lagenbereiche schneiden
                t_lays = {board.GetLayerName(ALL_8[i]) for i in range(8) if tr.IsOnLayer(ALL_8[i])}
                if t_lays & span_names:
                    if math.hypot(vx - tx, vy - ty) < tr.GetWidth(pcbnew.F_Cu) / 2e6 + vr + 0.115:
                        return False
        else:
            if tr.GetNetname() == net_name:
                continue
            if board.GetLayerName(tr.GetLayer()) not in span_names:
                continue
            s, e = tr.GetStart(), tr.GetEnd()
            x1, y1, x2, y2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
            sr = tr.GetWidth() / 2e6
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((vx - x1) * dx + (vy - y1) * dy) / L2))
            if math.hypot(vx - (x1 + u * dx), vy - (y1 + u * dy)) < sr + vr + 0.115:
                return False
    return True


def outer_stub_ok(board, x1, y1, x2, y2, net_name, lay_obj):
    if math.hypot(x2 - x1, y2 - y1) < 1e-4:
        return True
    ln_str = board.GetLayerName(lay_obj)
    steps = max(3, int(math.hypot(x2 - x1, y2 - y1) / 0.03))
    for i in range(steps + 1):
        px = x1 + (x2 - x1) * i / steps
        py = y1 + (y2 - y1) * i / steps
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == net_name:
                    continue
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and not p.GetLayerSet().Contains(lay_obj):
                    continue
                bb = p.GetBoundingBox()
                cx, cy = (bb.GetLeft() + bb.GetRight()) / 2e6, (bb.GetTop() + bb.GetBottom()) / 2e6
                hx, hy = (bb.GetRight() - bb.GetLeft()) / 2e6, (bb.GetBottom() - bb.GetTop()) / 2e6
                if math.hypot(max(abs(px - cx) - hx, 0.0), max(abs(py - cy) - hy, 0.0)) < 0.140:
                    return False
        for tr in board.GetTracks():
            if tr.GetNetname() == net_name:
                continue
            if isinstance(tr, pcbnew.PCB_VIA):
                if not tr.IsOnLayer(lay_obj):
                    continue
                tx, ty = tr.GetPosition().x / 1e6, tr.GetPosition().y / 1e6
                if math.hypot(px - tx, py - ty) < tr.GetWidth(pcbnew.F_Cu) / 2e6 + 0.140:
                    return False
            elif board.GetLayerName(tr.GetLayer()) == ln_str:
                s, e = tr.GetStart(), tr.GetEnd()
                sx1, sy1, sx2, sy2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
                dx, dy = sx2 - sx1, sy2 - sy1
                L2 = dx * dx + dy * dy
                u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - sx1) * dx + (py - sy1) * dy) / L2))
                if math.hypot(px - (sx1 + u * dx), py - (sy1 + u * dy)) < tr.GetWidth() / 2e6 + 0.140:
                    return False
    return True


def inner_stub_ok(board, x1, y1, x2, y2, net_name, lay_obj):
    if math.hypot(x2 - x1, y2 - y1) < 1e-4:
        return True
    # Sperre Power-Zonen!
    ln_str = board.GetLayerName(lay_obj)
    steps = max(3, int(math.hypot(x2 - x1, y2 - y1) / 0.03))
    for i in range(steps + 1):
        px = x1 + (x2 - x1) * i / steps
        py = y1 + (y2 - y1) * i / steps
        if ln_str == "In2.Cu" and px <= 123.4:
            return False
        if ln_str == "In3.Cu" and 88.0 <= px <= 122.5 and 59.0 <= py <= 103.0:
            return False
        if ln_str == "In5.Cu" and 94.8 <= px <= 109.6 and 100.8 <= py <= 105.4:
            return False
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD or p.GetNetname() == net_name:
                    continue
                bb = p.GetBoundingBox()
                cx, cy = (bb.GetLeft() + bb.GetRight()) / 2e6, (bb.GetTop() + bb.GetBottom()) / 2e6
                hx, hy = (bb.GetRight() - bb.GetLeft()) / 2e6, (bb.GetBottom() - bb.GetTop()) / 2e6
                if math.hypot(max(abs(px - cx) - hx, 0.0), max(abs(py - cy) - hy, 0.0)) < 0.160:
                    return False
        for tr in board.GetTracks():
            if tr.GetNetname() == net_name:
                continue
            if isinstance(tr, pcbnew.PCB_VIA):
                if not tr.IsOnLayer(lay_obj):
                    continue
                tx, ty = tr.GetPosition().x / 1e6, tr.GetPosition().y / 1e6
                if math.hypot(px - tx, py - ty) < tr.GetWidth(pcbnew.F_Cu) / 2e6 + 0.140:
                    return False
            elif board.GetLayerName(tr.GetLayer()) == ln_str:
                s, e = tr.GetStart(), tr.GetEnd()
                sx1, sy1, sx2, sy2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
                dx, dy = sx2 - sx1, sy2 - sy1
                L2 = dx * dx + dy * dy
                u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - sx1) * dx + (py - sy1) * dy) / L2))
                if math.hypot(px - (sx1 + u * dx), py - (sy1 + u * dy)) < tr.GetWidth() / 2e6 + 0.140:
                    return False
    return True


def try_radius(rad_u1, rad_j2):
    shutil.copy2(SNAP_592, V13_PCB)
    b = pcbnew.LoadBoard(V13_PCB)

    pad_cnt = collections.Counter()
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() and p.GetLayerSet().CuStack():
                pad_cnt[p.GetNetname()] += 1
    two_pin_nets = {nn for nn, c in pad_cnt.items() if c == 2 and nn not in ("GND", "+3V3", "+5V", "VSYS")}

    hotspots = []
    if rad_u1 > 0:
        hotspots.append((121.22, 80.85, rad_u1))
    if rad_j2 > 0:
        hotspots.extend([(172.50, 49.30, rad_j2), (174.00, 49.30, rad_j2)])

    ripped = set()
    for tr in b.GetTracks():
        nn = tr.GetNetname()
        if nn not in two_pin_nets or nn in ("MBA_DATA10", "MBA_DATA11", "MBA_DQS_H2"):
            continue
        if not isinstance(tr, pcbnew.PCB_VIA):
            s, e = tr.GetStart(), tr.GetEnd()
            x1, y1, x2, y2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            for hx, hy, rad in hotspots:
                u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((hx - x1) * dx + (hy - y1) * dy) / L2))
                if math.hypot(hx - (x1 + u * dx), hy - (y1 + u * dy)) < rad:
                    ripped.add(nn)
                    break

    for tr in list(b.GetTracks()):
        if tr.GetNetname() in ripped:
            b.Delete(tr)

    # 1) +3V3 an J6.72
    m.add_trk(b, 165.475, 88.25, 166.775, 88.50, 0.15, pcbnew.F_Cu, m.ensure_net(b, "+3V3"))

    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    pcbnew.SaveBoard(V13_PCB, b)
    m.regen_unique_uuids(V13_PCB)

    drc_pre = m.run_drc(V13_PCB, os.path.join(SCRATCH, "slab_last4_pre.json"))
    unc_list = drc_pre.get("unconnected_items", [])
    print(f"\n[Try rad_u1={rad_u1}, rad_j2={rad_j2}] ripped={len(ripped)} nets -> pre_unconn={len(unc_list)}, pre_viol={len(drc_pre.get('violations',[]))}")

    # Fuer JEDES SMD-Pad in unc_list, bei dem ein Durchgangs-VIPPO nicht geht, setze automatisch ein Blind-Via!
    b2 = pcbnew.LoadBoard(V13_PCB)
    patched_unc = []
    for u in unc_list:
        new_its = []
        for it in u["items"]:
            desc = it["description"]
            mm_net = re.search(r"\[([^\]]+)\]", desc)
            nn = mm_net.group(1) if mm_net else ""
            px, py = it["pos"]["x"], it["pos"]["y"]
            # Pruefe ob SMD-Pad auf F.Cu oder B.Cu, das ein Blind-Via braucht
            is_fcu_pad = desc.startswith("Pad ") and "auf F.Cu" in desc
            is_bcu_pad = desc.startswith("Pad ") and "auf B.Cu" in desc
            placed_blind = None
            if is_fcu_pad and not can_blind_via(b2, px, py, nn, 0, 7):
                for tidx, tlay in [(1, pcbnew.In1_Cu), (3, pcbnew.In3_Cu), (5, pcbnew.In5_Cu), (2, pcbnew.In2_Cu)]:
                    for dy in [0.0, -0.2, 0.2, -0.4, 0.4]:
                        for dx in [0.0, -0.2, 0.2, -0.4, 0.4]:
                            vx, vy = round(px + dx, 4), round(py + dy, 4)
                            gx, gy = int(round((vx - 73.0) / 0.20)), int(round((vy - 33.0) / 0.20))
                            ax, ay = round(73.0 + gx * 0.20, 4), round(33.0 + gy * 0.20, 4)
                            if can_blind_via(b2, vx, vy, nn, 0, tidx) and outer_stub_ok(b2, px, py, vx, vy, nn, pcbnew.F_Cu) and inner_stub_ok(b2, vx, vy, ax, ay, nn, tlay):
                                add_blind_via(b2, vx, vy, m.ensure_net(b2, nn), pcbnew.F_Cu, tlay)
                                m.add_trk(b2, px, py, vx, vy, 0.09, pcbnew.F_Cu, m.ensure_net(b2, nn))
                                m.add_trk(b2, vx, vy, ax, ay, 0.09, tlay, m.ensure_net(b2, nn))
                                placed_blind = {"description": f"Leiterbahn [{nn}] auf {b2.GetLayerName(tlay)}", "pos": {"x": ax, "y": ay}}
                                break
                        if placed_blind: break
                    if placed_blind: break
            elif is_bcu_pad and not can_blind_via(b2, px, py, nn, 0, 7):
                for tidx, tlay in [(3, pcbnew.In3_Cu), (2, pcbnew.In2_Cu), (5, pcbnew.In5_Cu), (6, pcbnew.In6_Cu), (1, pcbnew.In1_Cu)]:
                    for dy in [0.0, -0.2, 0.2, -0.4, 0.4, -0.6, 0.6, -0.8, 0.8]:
                        for dx in [0.0, -0.2, 0.2]:
                            vx, vy = round(px + dx, 4), round(py + dy, 4)
                            gx, gy = int(round((vx - 73.0) / 0.20)), int(round((vy - 33.0) / 0.20))
                            ax, ay = round(73.0 + gx * 0.20, 4), round(33.0 + gy * 0.20, 4)
                            if can_blind_via(b2, vx, vy, nn, tidx, 7) and outer_stub_ok(b2, px, py, vx, vy, nn, pcbnew.B_Cu) and inner_stub_ok(b2, vx, vy, ax, ay, nn, tlay):
                                add_blind_via(b2, vx, vy, m.ensure_net(b2, nn), tlay, pcbnew.B_Cu)
                                m.add_trk(b2, px, py, vx, vy, 0.09, pcbnew.B_Cu, m.ensure_net(b2, nn))
                                m.add_trk(b2, vx, vy, ax, ay, 0.09, tlay, m.ensure_net(b2, nn))
                                placed_blind = {"description": f"Leiterbahn [{nn}] auf {b2.GetLayerName(tlay)}", "pos": {"x": ax, "y": ay}}
                                break
                        if placed_blind: break
                    if placed_blind: break
            new_its.append(placed_blind if placed_blind else it)
        patched_unc.append({"items": new_its})

    m.build_and_run_3d_router(b2, {"unconnected_items": patched_unc})
    filler2 = pcbnew.ZONE_FILLER(b2)
    filler2.Fill(b2.Zones())
    pcbnew.SaveBoard(V13_PCB, b2)
    m.regen_unique_uuids(V13_PCB)

    drc_fin = m.run_drc(V13_PCB, os.path.join(SCRATCH, "slab_last4_final.json"))
    nv, nu = len(drc_fin.get("violations", [])), len(drc_fin.get("unconnected_items", []))
    print(f"[Try rad_u1={rad_u1}, rad_j2={rad_j2}] RESULT: violations={nv}, unconnected={nu}!")
    for v in drc_fin.get("violations", [])[:5]:
        print("  VIOL:", v)
    for u in drc_fin.get("unconnected_items", [])[:5]:
        print("  UNCONN:", u["items"])
    return nv, nu


for ru1, rj2 in [(0.35, 0.0), (0.45, 0.45), (0.65, 0.65), (0.95, 0.95)]:
    nv, nu = try_radius(ru1, rj2)
    if nv == 0 and nu == 0:
        b_done = pcbnew.LoadBoard(V13_PCB)
        m.sync_bom_and_fab(b_done)
        print("[Last4] 100% SLABBOARD V22 KOMPLETT BESTELLFERTIG (DRC 0/0)!")
        sys.exit(0)
sys.exit(1)
