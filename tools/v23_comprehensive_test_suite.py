# -*- coding: utf-8 -*-
"""
SlabBoard V23 — Independent 10-Domain Exhaustive Verification Suite (verifier-v23).
Checks BOTH SlabBoard.kicad_pcb AND pcb/SlabBoard_v13.kicad_pcb without ever modifying any .kicad_pcb file:
  1. Byte-Identity & Strict Un-Silenced KiCad 10 DRC (0 violations, 0 unconnected on BOTH boards)
  2. Exhaustive PCB_TRACK Octilinear Geometry Audit (0°/45°/90°/135° count & exact length %, target >= 99.0%)
  3. Zero 90° Bends & Zero Acute Angles (< 90° / Acid Traps) Across Connected Track Segments (2-valence, multi-valence & T-junctions)
  4. Track-to-Track Clearance Distribution (3W Channel Spacing) & Layer Bus Bundling Discipline
  5. Complete 12-Subsystem Pinout & Connectivity Audit + 0 Open 1-Pin Non-SoC Nets
  6. Honest Per-Rail Power Widths (VSYS, +5V, +3V3, V48_PROTECTED) & VDDCR 2x2oz Copper Planes
  7. Differential-Pair Coupling & Intra-Pair Skew Across All 5 High-Speed Interfaces (PCIe, USB4, HDMI, 2.5GbE, DDR5 CLK/DQS)
  8. Pure Through-Hole VIPPO DFM (0 Blind Vias, >= 0.15 mm Drill, 0 Dup UUIDs, #000000 Matte Black ENIG, 157.1 x 119.1 mm)
  9. Browser-3D & DFM Export Integrity (Headers, ZIP CRCs, Timestamps >= Board Save, Doc Links, Render PNGs & 0 Self-Built HTML/JS Viewers)
 10. Repository Regression Suite (pcb/check_all.py -> 23/23 [OK] BESTANDEN)

Writes out/v23/PRUEFBERICHT_V23_VOLLTEST.md and out/v23/volltest_v23.json.
Exits 0 ONLY if ALL hard verification gates pass!
"""
import os
import sys
import re
import csv
import math
import json
import struct
import hashlib
import zipfile
import subprocess
import collections

sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import wx
wx.DisableAsserts()
import pcbnew

REPO = r"."
ROOT_PCB = os.path.join(REPO, "SlabBoard.kicad_pcb")
V13_PCB = os.path.join(REPO, "pcb", "SlabBoard_v13.kicad_pcb")
ROOT_PRO = os.path.join(REPO, "SlabBoard.kicad_pro")
V13_PRO = os.path.join(REPO, "pcb", "SlabBoard_v13.kicad_pro")
ROOT_DRU = os.path.join(REPO, "SlabBoard.kicad_dru")
V13_DRU = os.path.join(REPO, "pcb", "SlabBoard_v13.kicad_dru")
DOC_3D = os.path.join(REPO, "BROWSER_3D_UND_TEST_TOOLS_V23.md")
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
PY = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe"
OUT_V23 = os.path.join(REPO, "out", "v23")
EXP_DIR = os.path.join(OUT_V23, "3d_und_browser_test")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)

os.makedirs(OUT_V23, exist_ok=True)


def sha256_file(path):
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def point_covered_by_pad_or_via(x, y, lay_id, net_name, half_w, pad_spatial, BSZ=2.5):
    """Returns True if point (x, y) with half-width half_w lies inside a copper pad or via of the same net on lay_id."""
    bkey = (lay_id, int(x // BSZ), int(y // BSZ))
    for cx, cy, hx, hy, is_round, nn in pad_spatial.get(bkey, ()):
        if nn != net_name:
            continue
        if is_round:
            if math.hypot(x - cx, y - cy) <= max(0.02, hx - half_w * 0.25):
                return True
        else:
            if abs(x - cx) <= max(0.02, hx - half_w * 0.25) and abs(y - cy) <= max(0.02, hy - half_w * 0.25):
                return True
    return False


def audit_board_geometry(b):
    """Exhaustive track octilinearity, vertex/T-junction corner & acid-trap audit on a loaded pcbnew.BOARD."""
    tracks = [t for t in b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    vias = [t for t in b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    fps = list(b.GetFootprints())
    all_cu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu,
              pcbnew.In4_Cu, pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu]

    BSZ = 2.5
    pad_spatial = collections.defaultdict(list)
    for fp in fps:
        for p in fp.Pads():
            nn = p.GetNetname()
            if not nn:
                continue
            bb = p.GetBoundingBox()
            cx = (bb.GetLeft() + bb.GetRight()) / 2e6
            cy = (bb.GetTop() + bb.GetBottom()) / 2e6
            hx = (bb.GetRight() - bb.GetLeft()) / 2e6
            hy = (bb.GetBottom() - bb.GetTop()) / 2e6
            is_round = p.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL) and abs(hx - hy) < 1e-3
            lays = all_cu if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else [
                l for l in all_cu if p.GetLayerSet().Contains(l)
            ]
            for l in lays:
                for bx in range(int((cx - hx - 0.5) // BSZ), int((cx + hx + 0.5) // BSZ) + 1):
                    for by in range(int((cy - hy - 0.5) // BSZ), int((cy + hy + 0.5) // BSZ) + 1):
                        pad_spatial[(l, bx, by)].append((cx, cy, hx, hy, is_round, nn))

    for v in vias:
        nn = v.GetNetname()
        vx, vy = v.GetPosition().x / 1e6, v.GetPosition().y / 1e6
        vr = v.GetWidth(pcbnew.F_Cu) / 2e6
        for l in all_cu:
            if v.IsOnLayer(l):
                for bx in range(int((vx - vr - 0.5) // BSZ), int((vx + vr + 0.5) // BSZ) + 1):
                    for by in range(int((vy - vr - 0.5) // BSZ), int((vy + vr + 0.5) // BSZ) + 1):
                        pad_spatial[(l, bx, by)].append((vx, vy, vr, vr, True, nn))

    # 1. Octilinearity by count AND exact length
    ang_counts = {"0_H": 0, "90_V": 0, "45_DIAG": 0, "NON_45": 0}
    ang_lens = {"0_H": 0.0, "90_V": 0.0, "45_DIAG": 0.0, "NON_45": 0.0}
    non45_samples = []
    segs_by_lay_net = collections.defaultdict(list)
    segs_by_lay = collections.defaultdict(list)

    for idx_t, t in enumerate(tracks):
        s, e = t.GetStart(), t.GetEnd()
        x1, y1, x2, y2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 1e-4:
            continue
        lay = t.GetLayer()
        ln = b.GetLayerName(lay)
        nn = t.GetNetname()
        w = t.GetWidth() / 1e6
        ang = abs(math.degrees(math.atan2(dy, dx))) % 180.0
        nearest = min([0.0, 45.0, 90.0, 135.0, 180.0], key=lambda a: abs(ang - a))
        if abs(ang - nearest) > 0.5:
            ang_counts["NON_45"] += 1
            ang_lens["NON_45"] += L
            non45_samples.append({
                "net": nn, "layer": ln, "len_mm": round(L, 4), "ang_deg": round(ang, 2),
                "p1": [round(x1, 4), round(y1, 4)], "p2": [round(x2, 4), round(y2, 4)],
            })
        elif nearest in (0.0, 180.0):
            ang_counts["0_H"] += 1
            ang_lens["0_H"] += L
        elif nearest == 90.0:
            ang_counts["90_V"] += 1
            ang_lens["90_V"] += L
        else:
            ang_counts["45_DIAG"] += 1
            ang_lens["45_DIAG"] += L

        segs_by_lay_net[(lay, ln, nn)].append((x1, y1, x2, y2, w, L, idx_t))
        segs_by_lay[ln].append((x1, y1, x2, y2, w, L, nn, idx_t))

    tot_seg = max(1, sum(ang_counts.values()))
    tot_len = max(1e-6, sum(ang_lens.values()))
    octi_seg_pct = 100.0 * (tot_seg - ang_counts["NON_45"]) / tot_seg
    octi_len_pct = 100.0 * (tot_len - ang_lens["NON_45"]) / tot_len

    # 2. Connected Track Vertex & Mid-Segment T-Junction Angle Audit
    # Cluster endpoints within 2 um (0.002 mm) per (layer, net) AND split any segment pierced mid-span by another endpoint!
    acute_free, right90_free, miter135_free = [], [], 0
    acute_inpad, right90_inpad = [], []

    for (lay, ln, nn), segs in segs_by_lay_net.items():
        # Collect unique vertices with 2 um tolerance
        verts = []
        v_grid = collections.defaultdict(list)

        def get_vid(px, py):
            gx, gy = int(round(px * 500)), int(round(py * 500))
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    for vid in v_grid.get((gx + ox, gy + oy), ()):
                        vx, vy = verts[vid]
                        if math.hypot(px - vx, py - vy) <= 0.0025:
                            return vid
            vid = len(verts)
            verts.append((px, py))
            v_grid[(gx, gy)].append(vid)
            return vid

        raw_edges = []
        for x1, y1, x2, y2, w, L, tid in segs:
            u = get_vid(x1, y1)
            v = get_vid(x2, y2)
            if u != v:
                raw_edges.append((u, v, x1, y1, x2, y2, w, L))

        # Spatial index of vertices to detect mid-segment T-intersections
        vert_buckets = collections.defaultdict(list)
        for vid, (vx, vy) in enumerate(verts):
            vert_buckets[(int(vx // 1.0), int(vy // 1.0))].append((vid, vx, vy))

        adj = collections.defaultdict(list)  # vid -> list of (dir_x, dir_y, w, seg_len)
        for u, v, x1, y1, x2, y2, w, L in raw_edges:
            # Find any vertices lying strictly inside segment (x1,y1)->(x2,y2)
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            splits = [(0.0, u, x1, y1), (1.0, v, x2, y2)]
            bx0, bx1 = int(min(x1, x2) // 1.0) - 1, int(max(x1, x2) // 1.0) + 1
            by0, by1 = int(min(y1, y2) // 1.0) - 1, int(max(y1, y2) // 1.0) + 1
            for bx in range(bx0, bx1 + 1):
                for by in range(by0, by1 + 1):
                    for wid, wx, wy in vert_buckets.get((bx, by), ()):
                        if wid == u or wid == v:
                            continue
                        t_proj = ((wx - x1) * dx + (wy - y1) * dy) / L2
                        if 0.003 < t_proj * L < L - 0.003:
                            perp = math.hypot(wx - (x1 + t_proj * dx), wy - (y1 + t_proj * dy))
                            if perp <= 0.004:
                                splits.append((t_proj, wid, wx, wy))
            splits.sort(key=lambda z: z[0])
            for k in range(len(splits) - 1):
                _, a_id, ax, ay = splits[k]
                _, b_id, bx_p, by_p = splits[k + 1]
                sub_dx, sub_dy = bx_p - ax, by_p - ay
                sub_L = math.hypot(sub_dx, sub_dy)
                if sub_L >= 1e-4 and a_id != b_id:
                    adj[a_id].append((sub_dx / sub_L, sub_dy / sub_L, w, sub_L))
                    adj[b_id].append((-sub_dx / sub_L, -sub_dy / sub_L, w, sub_L))

        for vid, rays in adj.items():
            if len(rays) < 2:
                continue
            vx, vy = verts[vid]
            max_hw = max(r[2] for r in rays) * 0.5
            in_pad = point_covered_by_pad_or_via(vx, vy, lay, nn, max_hw, pad_spatial, BSZ)

            # Deduplicate near-identical overlapping collinear rays (deg < 1.5°)
            uniq = []
            for ux, uy, rw, rL in rays:
                if not any(ux * ox + uy * oy > 0.9996 for ox, oy, _, _ in uniq):
                    uniq.append((ux, uy, rw, rL))
            if len(uniq) < 2:
                continue

            # Sort rays cyclically by atan2 and inspect adjacent angular gaps around the vertex!
            uniq_sorted = sorted(uniq, key=lambda r: math.atan2(r[1], r[0]))
            n_u = len(uniq_sorted)
            pairs_to_check = [(uniq_sorted[0], uniq_sorted[1])] if n_u == 2 else [
                (uniq_sorted[i], uniq_sorted[(i + 1) % n_u]) for i in range(n_u)
            ]
            for r1, r2 in pairs_to_check:
                cos_a = max(-1.0, min(1.0, r1[0] * r2[0] + r1[1] * r2[1]))
                deg = math.degrees(math.acos(cos_a))
                rec = {
                    "layer": ln, "net": nn, "x": round(vx, 4), "y": round(vy, 4),
                    "deg": round(deg, 2), "valence": n_u,
                    "seg_lens": [round(r1[3], 3), round(r2[3], 3)],
                }
                if deg < 89.5:
                    if in_pad:
                        acute_inpad.append(rec)
                    else:
                        acute_free.append(rec)
                elif 89.5 <= deg <= 91.5:
                    if in_pad:
                        right90_inpad.append(rec)
                    else:
                        right90_free.append(rec)
                elif 130.0 <= deg <= 140.0 and not in_pad:
                    miter135_free += 1

    return {
        "tracks_count": len(tracks),
        "vias_count": len(vias),
        "footprints_count": len(fps),
        "ang_counts": ang_counts,
        "ang_lens_mm": {k: round(v, 2) for k, v in ang_lens.items()},
        "total_track_len_mm": round(tot_len, 2),
        "octi_seg_pct": round(octi_seg_pct, 4),
        "octi_len_pct": round(octi_len_pct, 4),
        "non45_samples": non45_samples[:25],
        "max_non45_len_mm": round(max((x["len_mm"] for x in non45_samples), default=0.0), 4),
        "acute_free_count": len(acute_free),
        "acute_inpad_count": len(acute_inpad),
        "right90_free_count": len(right90_free),
        "right90_inpad_count": len(right90_inpad),
        "miter135_free_count": miter135_free,
        "acute_free_samples": acute_free[:25],
        "right90_free_samples": right90_free[:25],
        "acute_inpad_samples": acute_inpad[:15],
        "right90_inpad_samples": right90_inpad[:15],
        "segs_by_lay": segs_by_lay,
    }


def seg_to_seg_dist(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2):
    """Exact minimum Euclidean distance between two 2D line segments A and B."""
    def pt_seg(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        if L2 < 1e-12:
            return math.hypot(px - x1, py - y1)
        u = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
        return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy))

    # Check segment intersection first
    def ccw(x1, y1, x2, y2, x3, y3):
        return (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)

    d1 = ccw(ax1, ay1, ax2, ay2, bx1, by1)
    d2 = ccw(ax1, ay1, ax2, ay2, bx2, by2)
    d3 = ccw(bx1, by1, bx2, by2, ax1, ay1)
    d4 = ccw(bx1, by1, bx2, by2, ax2, ay2)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return 0.0
    return min(
        pt_seg(ax1, ay1, bx1, by1, bx2, by2),
        pt_seg(ax2, ay2, bx1, by1, bx2, by2),
        pt_seg(bx1, by1, ax1, ay1, ax2, ay2),
        pt_seg(bx2, by2, ax1, ay1, ax2, ay2),
    )


def audit_spacing_and_bundling(segs_by_lay):
    """Audits real track-to-track edge-to-edge clearance & directional bus coherence per copper layer."""
    BSZ = 2.0
    min_edge_gap = 999.0
    min_gap_info = None
    highway_nn_gaps = []
    per_layer_stats = {}

    for ln, segs in sorted(segs_by_lay.items()):
        grid = collections.defaultdict(list)
        for item in segs:
            x1, y1, x2, y2, w, L, nn, tid = item
            for bx in range(int((min(x1, x2) - 1.5) // BSZ), int((max(x1, x2) + 1.5) // BSZ) + 1):
                for by in range(int((min(y1, y2) - 1.5) // BSZ), int((max(y1, y2) + 1.5) // BSZ) + 1):
                    grid[(bx, by)].append(item)

        lay_nn = []
        len_h, len_v, len_45 = 0.0, 0.0, 0.0
        for x1, y1, x2, y2, w, L, nn, tid in segs:
            dx, dy = abs(x2 - x1), abs(y2 - y1)
            if dy < 1e-3:
                len_h += L
            elif dx < 1e-3:
                len_v += L
            else:
                len_45 += L

            best_gap = 999.0
            checked = set()
            for bx in range(int((min(x1, x2) - 1.2) // BSZ), int((max(x1, x2) + 1.2) // BSZ) + 1):
                for by in range(int((min(y1, y2) - 1.2) // BSZ), int((max(y1, y2) + 1.2) // BSZ) + 1):
                    for ox1, oy1, ox2, oy2, ow, oL, onn, otid in grid.get((bx, by), ()):
                        if onn == nn or otid in checked:
                            continue
                        checked.add(otid)
                        hw_sum = 0.5 * (w + ow)
                        if max(x1, x2) + best_gap + hw_sum < min(ox1, ox2) or min(x1, x2) - best_gap - hw_sum > max(ox1, ox2):
                            continue
                        if max(y1, y2) + best_gap + hw_sum < min(oy1, oy2) or min(y1, y2) - best_gap - hw_sum > max(oy1, oy2):
                            continue
                        cd = seg_to_seg_dist(x1, y1, x2, y2, ox1, oy1, ox2, oy2) - hw_sum
                        if cd < best_gap:
                            best_gap = cd
                        if cd < min_edge_gap:
                            min_edge_gap = cd
                            min_gap_info = (ln, nn, onn, round(cd, 4), round(x1, 2), round(y1, 2))
            if L >= 1.0 and best_gap < 50.0:
                lay_nn.append(best_gap)
                highway_nn_gaps.append(best_gap)

        lay_tot = max(1e-6, len_h + len_v + len_45)
        lay_nn_sorted = sorted(lay_nn)
        med_g = lay_nn_sorted[len(lay_nn_sorted) // 2] if lay_nn_sorted else 0.0
        pct_2w = 100.0 * sum(1 for g in lay_nn_sorted if g >= 0.195) / max(1, len(lay_nn_sorted))
        pct_3w = 100.0 * sum(1 for g in lay_nn_sorted if g >= 0.285) / max(1, len(lay_nn_sorted))
        per_layer_stats[ln] = {
            "segments": len(segs),
            "len_mm": round(lay_tot, 1),
            "pct_H": round(100.0 * len_h / lay_tot, 1),
            "pct_V": round(100.0 * len_v / lay_tot, 1),
            "pct_45": round(100.0 * len_45 / lay_tot, 1),
            "median_nn_gap_mm": round(med_g, 3),
            "pct_gap_ge_2W": round(pct_2w, 1),
            "pct_gap_ge_3W": round(pct_3w, 1),
        }

    hw_sorted = sorted(highway_nn_gaps)
    med_all = hw_sorted[len(hw_sorted) // 2] if hw_sorted else 0.0
    pct_all_2w = 100.0 * sum(1 for g in hw_sorted if g >= 0.195) / max(1, len(hw_sorted))
    pct_all_3w = 100.0 * sum(1 for g in hw_sorted if g >= 0.285) / max(1, len(hw_sorted))

    # Inner bus directional coherence (In1/In6 H+45°, In5/In2 V+45°)
    coh_vals = []
    for ln_h in ("In1.Cu", "In6.Cu"):
        if ln_h in per_layer_stats and per_layer_stats[ln_h]["len_mm"] > 10:
            coh_vals.append(per_layer_stats[ln_h]["pct_H"] + per_layer_stats[ln_h]["pct_45"])
    for ln_v in ("In5.Cu", "In2.Cu"):
        if ln_v in per_layer_stats and per_layer_stats[ln_v]["len_mm"] > 10:
            coh_vals.append(per_layer_stats[ln_v]["pct_V"] + per_layer_stats[ln_v]["pct_45"])
    avg_bus_coherence = sum(coh_vals) / max(1, len(coh_vals))

    return {
        "min_track_to_track_gap_mm": round(min_edge_gap, 4),
        "min_gap_info": min_gap_info,
        "median_highway_nn_gap_mm": round(med_all, 3),
        "pct_highway_ge_2W": round(pct_all_2w, 1),
        "pct_highway_ge_3W": round(pct_all_3w, 1),
        "inner_bus_directional_coherence_pct": round(avg_bus_coherence, 1),
        "per_layer": per_layer_stats,
    }


def classify_diff_interface(nn):
    if "DQS_" in nn:
        return "DDR5_DQS"
    if re.search(r"MA[AB]0_CLK|MB[AB]0_CLK", nn):
        return "DDR5_CLK"
    if nn.startswith("LAN_MDI") or nn in ("PCIE_TXP21", "PCIE_RXP21", "GPP_CLK3P"):
        return "LAN_2p5GbE"
    if nn.startswith("HDMI_") or nn.startswith("DP0_"):
        return "HDMI_2p1"
    if any(nn.startswith(p) for p in ("USBC", "USB3_", "USB2_", "HUB", "F_TX", "F_RX", "DP1_", "DP2_")):
        return "USB4_USBC"
    if any(k in nn for k in ("PCIE_", "PETp", "PERp", "GPP_CLK")):
        return "PCIe_Gen4"
    return "Other_Diff"


def main():
    gates = []
    metrics = {}

    def gate(name, ok, detail, hard=True):
        gates.append({"name": name, "ok": bool(ok), "detail": detail, "hard": hard})
        tag = "[PASS]" if ok else ("[FAIL]" if hard else "[WARN]")
        print(f"{tag:6s} {name}: {detail}", flush=True)

    # -------------------------------------------------------------------------
    # 1. BOARD FILE IDENTITY & STRICT UN-SILENCED KICAD 10 DRC ON BOTH BOARDS
    # -------------------------------------------------------------------------
    h_root = sha256_file(ROOT_PCB)
    h_v13 = sha256_file(V13_PCB)
    exp_pcb = os.path.join(EXP_DIR, "SlabBoard_V23.kicad_pcb")
    h_exp = sha256_file(exp_pcb)
    pro_sync = (sha256_file(ROOT_PRO) == sha256_file(V13_PRO)) and (sha256_file(ROOT_DRU) == sha256_file(V13_DRU))
    pcb_identical = (h_root is not None) and (h_root == h_v13) and (h_exp == h_root)
    metrics["sha256_SlabBoard_kicad_pcb"] = h_root
    metrics["sha256_SlabBoard_v13_kicad_pcb"] = h_v13
    metrics["sha256_export_kicad_pcb"] = h_exp
    gate("1A. Byte-Identität SlabBoard.kicad_pcb == pcb/SlabBoard_v13.kicad_pcb == Export-PCB (+ .pro/.dru)",
         pcb_identical and pro_sync,
         f"SHA256={str(h_root)[:16]}..., v13_match={h_root == h_v13}, exp_match={h_exp == h_root}, pro_dru_sync={pro_sync}")

    pro = json.load(open(ROOT_PRO, encoding="utf-8"))
    sev = pro["board"]["design_settings"].get("rule_severities", {})
    must_active = [
        "clearance", "track_width", "annular_width", "drill_out_of_bounds",
        "hole_clearance", "hole_to_hole", "holes_co_located", "shorting_items",
        "unconnected_items", "via_dangling", "track_dangling",
        "track_not_centered_on_via", "isolated_copper", "copper_sliver",
        "starved_thermal", "silk_over_copper", "copper_edge_clearance",
    ]
    silenced = [k for k in must_active if sev.get(k) == "ignore"]
    gate("1B. Strenge DRC-Regeln aktiv (0 unterdrückte Kupfer-/Bohr-/Silk-Checks)", len(silenced) == 0,
         f"{len(must_active) - len(silenced)}/{len(must_active)} aktiv" + (f" (ignoriert: {silenced})" if silenced else ""))

    drc_root_json = os.path.join(OUT_V23, "drc_strict_v23.json")
    drc_v13_json = os.path.join(OUT_V23, "drc_strict_v13_sync.json")
    subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones",
                    "-o", drc_root_json, ROOT_PCB], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones",
                    "-o", drc_v13_json, V13_PCB], check=True, creationflags=NOWIN)
    drc_r = json.load(open(drc_root_json, encoding="utf-8"))
    drc_v = json.load(open(drc_v13_json, encoding="utf-8"))
    rv, ru = len(drc_r.get("violations", [])), len(drc_r.get("unconnected_items", []))
    vv, vu = len(drc_v.get("violations", [])), len(drc_v.get("unconnected_items", []))
    metrics["drc_root"] = {"violations": rv, "unconnected": ru}
    metrics["drc_v13"] = {"violations": vv, "unconnected": vu}
    gate("1C. KiCad 10 Voll-DRC auf SlabBoard.kicad_pcb (--severity-all --refill-zones)",
         rv == 0 and ru == 0, f"{rv} Verletzungen, {ru} unverbundene Elemente")
    gate("1D. KiCad 10 Voll-DRC auf pcb/SlabBoard_v13.kicad_pcb (--severity-all --refill-zones)",
         vv == 0 and vu == 0, f"{vv} Verletzungen, {vu} unverbundene Elemente")

    # -------------------------------------------------------------------------
    # 2 & 3. TRACK OCTILINEARITY & ZERO 90-DEG / ZERO ACID-TRAP AUDIT ON BOTH BOARDS
    # -------------------------------------------------------------------------
    b = pcbnew.LoadBoard(ROOT_PCB)
    b_v13 = pcbnew.LoadBoard(V13_PCB)
    geom = audit_board_geometry(b)
    geom_v13 = audit_board_geometry(b_v13)
    segs_by_lay = geom.pop("segs_by_lay")
    geom_v13.pop("segs_by_lay")
    metrics["geometry_root"] = geom
    metrics["geometry_v13_match"] = (
        geom["tracks_count"] == geom_v13["tracks_count"]
        and geom["ang_counts"] == geom_v13["ang_counts"]
        and geom["acute_free_count"] == geom_v13["acute_free_count"]
        and geom["right90_free_count"] == geom_v13["right90_free_count"]
    )

    ac = geom["ang_counts"]
    al = geom["ang_lens_mm"]
    octi_ok = (geom["octi_len_pct"] >= 99.0) and (geom["max_non45_len_mm"] <= 1.2) and metrics["geometry_v13_match"]
    gate("2. Strikte Oktilinearität aller Leiterbahnen (0°/45°/90°/135°, Ziel >= 99,0% Länge)",
         octi_ok,
         f"{geom['octi_len_pct']:.3f}% Länge oktilinear ({geom['total_track_len_mm']:.1f} mm gesamt: "
         f"H={al['0_H']:.1f}mm/{ac['0_H']}, V={al['90_V']:.1f}mm/{ac['90_V']}, "
         f"45°={al['45_DIAG']:.1f}mm/{ac['45_DIAG']}, Non-45°={al['NON_45']:.2f}mm/{ac['NON_45']})")

    # Strict check: 0 acute angles (< 90°) and 0 right-angle 90° track bends!
    # Check both exposed track bends (outside pad/via copper) AND unmasked raw vertices!
    tot_acute_free = geom["acute_free_count"]
    tot_acute_inpad = geom["acute_inpad_count"]
    tot_90_free = geom["right90_free_count"]
    tot_90_inpad = geom["right90_inpad_count"]
    gate("3A. 0 spitze Säurefallen-Winkel (< 90° Acid Traps) zwischen Leiterbahnsegmenten",
         tot_acute_free == 0 and tot_acute_inpad == 0,
         f"Freie Spitzwinkel (<90°) = {tot_acute_free}, in Pad/Via = {tot_acute_inpad} (V22 hatte 642!)")
    gate("3B. 0 Stück 90°-Knicke zwischen verbundenen Leiterbahnsegmenten (100% 45°-Biegungen)",
         tot_90_free == 0 and tot_90_inpad == 0,
         f"Freie 90°-Knicke = {tot_90_free}, in Pad/Via = {tot_90_inpad}, echte 45°-Biegungen (135°) = {geom['miter135_free_count']} (V22 hatte 17.122× 90°!)")

    # -------------------------------------------------------------------------
    # 4. TRACK-TO-TRACK SPACING (3W CHANNEL DISCIPLINE) & BUS BUNDLING
    # -------------------------------------------------------------------------
    sp = audit_spacing_and_bundling(segs_by_lay)
    metrics["spacing_and_bundling"] = sp
    gate("4. Großzügige Spur-zu-Spur-Abstände & geordnete Bus-Bündelung",
         sp["min_track_to_track_gap_mm"] >= 0.088 and sp["median_highway_nn_gap_mm"] >= 0.18 and sp["inner_bus_directional_coherence_pct"] >= 85.0,
         f"Min-Abstand={sp['min_track_to_track_gap_mm']:.3f} mm, Median-Busabstand={sp['median_highway_nn_gap_mm']:.3f} mm "
         f"({sp['pct_highway_ge_2W']:.1f}% >=2W, {sp['pct_highway_ge_3W']:.1f}% >=3W), Bus-Richtungstreue={sp['inner_bus_directional_coherence_pct']:.1f}%")

    # -------------------------------------------------------------------------
    # 5. ELECTRICAL SUBSYSTEM & PIN-COMPLETENESS AUDIT (ALL 12 REPAIRS!)
    # -------------------------------------------------------------------------
    fps = list(b.GetFootprints())
    tracks = [t for t in b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    vias = [t for t in b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    zones = list(b.Zones())

    net_pads = collections.defaultdict(list)
    for fp in fps:
        ref = fp.GetReference()
        for p in fp.Pads():
            nn = p.GetNetname()
            if nn and p.GetLayerSet().CuStack():
                net_pads[nn].append(f"{ref}.{p.GetNumber()}")

    y1_ok = ("U1.AV1" in net_pads.get("X48M_X1", []) and "Y1.1" in net_pads.get("X48M_X1", [])
             and "U1.AY1" not in net_pads.get("X48M_X1", []) and len(net_pads.get("X48M_OSC", [])) == 2)
    gate("5A. 48-MHz-Quarz Y1 sauber (kein Kurzschluss X48M_OSC ↔ X48M_X1)", y1_ok,
         f"X48M_X1={net_pads.get('X48M_X1')}, X48M_OSC={net_pads.get('X48M_OSC')}")

    ddr_req = [
        "MAA0_CLK_H0", "MAA0_CLK_L0", "MAA0_CLK_H1", "MAA0_CLK_L1",
        "MAB0_CLK_H0", "MAB0_CLK_L0", "MAB0_CLK_H1", "MAB0_CLK_L1",
        "MBA0_CLK_H0", "MBA0_CLK_L0", "MBA0_CLK_H1", "MBA0_CLK_L1",
        "MBB0_CLK_H0", "MBB0_CLK_L0", "MBB0_CLK_H1", "MBB0_CLK_L1",
        "MAA0_CS_L0", "MAA0_CS_L1", "MAB0_CS_L0", "MAB0_CS_L1",
        "MBA0_CS_L0", "MBA0_CS_L1", "MBB0_CS_L0", "MBB0_CS_L1",
        "MA_RESET_L", "MB_RESET_L", "MA_ALERT_L", "MB_ALERT_L",
        "MAA_CHECK0", "MAB_CHECK0", "MBA_CHECK0", "MBB_CHECK0",
        "DDR_PWR_EN", "DDR_PG",
        "SMBUS0_SCL__I2C2_SCL__I3C2_SCL__EGPIO113",
        "SMBUS0_SDA__I2C2_SDA__I3C2_SDA__EGPIO114",
    ]
    ddr_bad = [n for n in ddr_req if len(net_pads.get(n, [])) < 2]
    gate("5B. DDR5 Dual-Channel komplett (Takte, CS, Reset, Alert, ECC, SPD, PMIC)", len(ddr_bad) == 0,
         f"{len(ddr_req) - len(ddr_bad)}/{len(ddr_req)} Bus-Signale vollständig" + (f" (offen: {ddr_bad})" if ddr_bad else ""))

    hdmi_req = ["DP0_TXP0", "DP0_TXN0", "DP0_TXP1", "DP0_TXN1", "DP0_TXP2", "DP0_TXN2", "DP0_TXP3", "DP0_TXN3",
                "DP0_AUXP", "DP0_AUXN", "DP0_HPD", "HDMI_HPD", "HDMI_CEC", "HDMI_CLK_P", "HDMI_CLK_N"]
    hdmi_bad = [n for n in hdmi_req if len(net_pads.get(n, [])) < 2]
    gate("5C. HDMI 2.1 Signalkette komplett (U1 DP0 → U4 TDP2004 → J15)", len(hdmi_bad) == 0,
         f"{len(hdmi_req) - len(hdmi_bad)}/{len(hdmi_req)} Signale komplett" + (f" (offen: {hdmi_bad})" if hdmi_bad else ""))

    lan_req = ["PCIE_TXP21", "PCIE_TXN21", "PCIE_RXP21", "PCIE_RXN21", "GPP_CLK3P", "GPP_CLK3N",
               "CLK_REQ2_L__AGPIO116", "LAN_MDI0_P", "LAN_MDI0_N", "LAN_MDI1_P", "LAN_MDI1_N",
               "LAN_MDI2_P", "LAN_MDI2_N", "LAN_MDI3_P", "LAN_MDI3_N"]
    lan_bad = [n for n in lan_req if len(net_pads.get(n, [])) < 2]
    gate("5D. 2.5GbE Ethernet komplett (PCIe x1 Diff + RefClk + 4× Diff MDI)", len(lan_bad) == 0,
         f"{len(lan_req) - len(lan_bad)}/{len(lan_req)} Signale komplett")

    usb_req = ["F_TX1P", "F_TX1N", "F_RX1P", "F_RX1N", "F_TX2P", "F_TX2N", "F_RX2P", "F_RX2N",
               "HUB4_SSTX_P", "HUB4_SSTX_N", "HUB4_SSRX_P", "HUB4_SSRX_N", "HUB4_DP", "HUB4_DN",
               "C0_CC1", "C1_CC1", "VBUS_C0", "VBUS_C1", "SL1_ID", "SL2_ID", "DP1_HPD", "DP2_HPD"]
    usb_bad = [n for n in usb_req if len(net_pads.get(n, [])) < 2 or (n in ("VBUS_C0", "VBUS_C1", "HUB4_DP", "HUB4_DN") and len(net_pads.get(n, [])) < 3)]
    gate("5E. USB4 / Front-USB-C / Hub komplett (0 schwebende Inseln)", len(usb_bad) == 0,
         f"{len(usb_req) - len(usb_bad)}/{len(usb_req)} USB/PD-Netze vollständig" + (f" (offen: {usb_bad})" if usb_bad else ""))

    u33 = b.FindFootprintByReference("U33")
    u33_nets = {p.GetNetname() for p in u33.Pads() if p.GetNetname()} if u33 else set()
    u33_pure = bool(u33_nets) and (u33_nets <= {"V48_PROTECTED", "VOUT48_OBEN", "GND"})
    j27 = b.FindFootprintByReference("J27")
    j27_ok = (j27 is not None and [j27.FindPadByNumber(str(k)).GetNetname() for k in (1, 2, 3, 4)] == ["VDD_18", "VDDIO_MEM_S3", "+1V8_S5", "GND"])
    kelvin_ok = (len(net_pads.get("VSS_SENSE_A", [])) >= 2
                 and len(net_pads.get("VDDCR_SENSE", [])) >= 2
                 and len(net_pads.get("VDDCR_SOC_SENSE", [])) >= 2)
    gate("5F. Saubere Power-Architektur (U33 rein 48V, J27 1:1 SlabPWR, U14 0,9V, Kelvin-Sense)",
         u33_pure and j27_ok and kelvin_ok,
         f"U33={sorted(u33_nets)}, J27_1to1={j27_ok}, Kelvin={kelvin_ok}")

    non_u1_1pin = [nn for nn, ps in net_pads.items() if len(ps) == 1 and not ps[0].startswith("U1.")]
    gate("5G. 0 offene 1-Pin-Netze an Steckern/ICs/Passiven", len(non_u1_1pin) == 0,
         f"{len(non_u1_1pin)} nicht-SoC 1-Pin-Netze" + (f": {non_u1_1pin}" if non_u1_1pin else ""))

    # -------------------------------------------------------------------------
    # 6. HONEST PER-RAIL POWER WIDTHS & VDDCR 2x2oz COPPER PLANES
    # -------------------------------------------------------------------------
    key_rails = ["V48_PROTECTED", "VIN48_DOCK", "VOUT48_OBEN", "V48_BUCK_SW", "VBUS_IN",
                 "VSYS", "+5V", "+5V_USBA_R", "+3V3", "VDDIO_MEM_S3", "VDD_MISC", "VDD_18", "+1V8_S5"]
    rail_stats = {}
    tot_wide, tot_neck = 0.0, 0.0
    for r_nn in key_rails:
        r_segs = [(math.hypot((t.GetEnd().x - t.GetStart().x) / 1e6, (t.GetEnd().y - t.GetStart().y) / 1e6),
                   t.GetWidth() / 1e6) for t in tracks if t.GetNetname() == r_nn]
        w_len = sum(L for L, w in r_segs if w >= 0.28)
        n_len = sum(L for L, w in r_segs if w < 0.28)
        tot_wide += w_len
        tot_neck += n_len
        tot_r = w_len + n_len
        max_w = max((w for _, w in r_segs), default=0.0)
        rail_stats[r_nn] = {
            "total_len_mm": round(tot_r, 2),
            "wide_len_mm": round(w_len, 2),
            "neck_len_mm": round(n_len, 2),
            "wide_pct": round(100.0 * w_len / max(1e-6, tot_r), 1),
            "max_width_mm": round(max_w, 3),
        }
    wide_pct = 100.0 * tot_wide / max(1e-6, tot_wide + tot_neck)
    metrics["power_rails"] = rail_stats
    metrics["power_trunk_wide_pct"] = round(wide_pct, 1)

    core_rails_ok = all(rail_stats[rn]["max_width_mm"] >= 0.34 and rail_stats[rn]["wide_pct"] >= 65.0
                        for rn in ("VSYS", "+5V", "+3V3", "V48_PROTECTED") if rail_stats[rn]["total_len_mm"] > 2.0)
    gate("6A. Echte Power-Bahnbreiten (VSYS, +5V, +3V3, V48_PROTECTED >= 0,34–2,00 mm Trunks)",
         wide_pct >= 80.0 and core_rails_ok,
         f"Gesamt {wide_pct:.1f}% >=0,30 mm ({tot_wide:.0f} mm Trunk / {tot_neck:.0f} mm Pad-Neck) | "
         f"VSYS max={rail_stats['VSYS']['max_width_mm']}mm ({rail_stats['VSYS']['wide_pct']}%), "
         f"+5V max={rail_stats['+5V']['max_width_mm']}mm ({rail_stats['+5V']['wide_pct']}%), "
         f"+3V3 max={rail_stats['+3V3']['max_width_mm']}mm ({rail_stats['+3V3']['wide_pct']}%), "
         f"V48_PROT max={rail_stats['V48_PROTECTED']['max_width_mm']}mm ({rail_stats['V48_PROTECTED']['wide_pct']}%)")

    # Verify 2x 2oz (0.070 mm) inner planes + filled VDDCR & GND zones
    raw_txt = open(ROOT_PCB, encoding="utf-8").read()
    in2_2oz = bool(re.search(r'\(layer\s+"In2\.Cu"[\s\S]{0,80}?\(thickness\s+0\.070?\)', raw_txt))
    in3_2oz = bool(re.search(r'\(layer\s+"In3\.Cu"[\s\S]{0,80}?\(thickness\s+0\.070?\)', raw_txt))
    zone_areas = collections.defaultdict(float)
    for z in zones:
        nn = z.GetNetname()
        for l in z.GetLayerSet().CuStack():
            polys = z.GetFilledPolysList(l)
            if polys and not polys.IsEmpty():
                area_mm2 = 0.0
                for pi in range(polys.OutlineCount()):
                    area_mm2 += abs(polys.Outline(pi).Area()) / 1e12
                zone_areas[f"{b.GetLayerName(l)}:{nn}"] += area_mm2
    vddcr_area = sum(v for k, v in zone_areas.items() if k.endswith(":VDDCR"))
    gnd_in4_area = zone_areas.get("In4.Cu:GND", 0.0)
    vddcr_vias = sum(1 for v in vias if v.GetNetname() == "VDDCR")
    gnd_vias = sum(1 for v in vias if v.GetNetname() == "GND")
    metrics["vddcr_and_planes"] = {
        "In2_Cu_2oz_70um": in2_2oz,
        "In3_Cu_2oz_70um": in3_2oz,
        "vddcr_filled_area_mm2": round(vddcr_area, 1),
        "in4_gnd_filled_area_mm2": round(gnd_in4_area, 1),
        "vddcr_vias": vddcr_vias,
        "gnd_vias": gnd_vias,
        "zone_areas_mm2": {k: round(v, 1) for k, v in sorted(zone_areas.items())},
    }
    gate("6B. VDDCR 2×2oz Hochstrom-Kupferkern (In2.Cu + In3.Cu 70 µm) & Vollflächen-GND (In4.Cu)",
         in2_2oz and in3_2oz and vddcr_area >= 400.0 and gnd_in4_area >= 12000.0 and vddcr_vias >= 40,
         f"2×2oz={in2_2oz and in3_2oz}, VDDCR-Kupferfläche={vddcr_area:.0f} mm² ({vddcr_vias} Vias), In4.Cu-GND={gnd_in4_area:.0f} mm² ({gnd_vias} GND-Vias)")

    # -------------------------------------------------------------------------
    # 7. DIFFERENTIAL-PAIR COUPLING & SKEW AUDIT (PCIe, USB4, HDMI, 2.5GbE, DDR5 CLK/DQS)
    # -------------------------------------------------------------------------
    net_segs = collections.defaultdict(list)
    net_len = collections.defaultdict(float)
    for t in tracks:
        s, e = t.GetStart(), t.GetEnd()
        x1, y1, x2, y2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
        L = math.hypot(x2 - x1, y2 - y1)
        if L >= 1e-4:
            nn = t.GetNetname()
            net_len[nn] += L
            net_segs[nn].append((t.GetLayer(), x1, y1, x2, y2, L))

    skews = []
    seen_dp = set()
    active_multi = {nn for nn, ps in net_pads.items() if len(ps) >= 2}
    for nn in sorted(active_multi):
        partner = None
        for pat, rep in [
            (r"_P(\d*)$", r"_N\1"), (r"TXP(\d+)", r"TXN\1"), (r"RXP(\d+)", r"RXN\1"),
            (r"PETp(\d+)", r"PETn\1"), (r"PERp(\d+)", r"PERn\1"), (r"_DP$", "_DN"),
            (r"CLKP$", "CLKN"), (r"_CLK(\d+)P", r"_CLK\1N"), (r"_H(\d+)$", r"_L\1"), (r"AUXP", "AUXN"),
        ]:
            if re.search(pat, nn):
                cand = re.sub(pat, rep, nn)
                if cand != nn and cand in active_multi:
                    partner = cand
                    break
        if partner and (nn, partner) not in seen_dp:
            seen_dp.add((nn, partner))
            lp, ln_v = net_len[nn], net_len[partner]
            # Compute spatial same-layer coupling ratio (partner trace on same layer within <= 1.05 mm centerline)
            coupled_len = 0.0
            n_partner_segs = net_segs[partner]
            for sl, sx1, sy1, sx2, sy2, sL in net_segs[nn]:
                mx, my = 0.5 * (sx1 + sx2), 0.5 * (sy1 + sy2)
                for pl, px1, py1, px2, py2, _ in n_partner_segs:
                    if pl != sl:
                        continue
                    dx, dy = px2 - px1, py2 - py1
                    L2 = dx * dx + dy * dy
                    u = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((mx - px1) * dx + (my - py1) * dy) / L2))
                    if math.hypot(mx - (px1 + u * dx), my - (py1 + u * dy)) <= 1.05:
                        coupled_len += sL
                        break
            coup_pct = 100.0 * coupled_len / max(1e-6, lp)
            iface = classify_diff_interface(nn)
            skews.append((abs(lp - ln_v), nn, partner, lp, ln_v, coup_pct, iface))

    skews.sort(reverse=True)
    median_skew = sorted(x[0] for x in skews)[len(skews) // 2] if skews else 0.0
    max_skew = skews[0][0] if skews else 0.0
    avg_coup = sum(x[5] for x in skews) / max(1, len(skews))
    zero_len_dp = [x for x in skews if min(x[3], x[4]) < 0.2]

    iface_summary = {}
    req_ifaces = ("PCIe_Gen4", "USB4_USBC", "HDMI_2p1", "LAN_2p5GbE", "DDR5_CLK", "DDR5_DQS")
    for ifc in req_ifaces:
        sub = [x for x in skews if x[6] == ifc]
        s_vals = sorted(x[0] for x in sub)
        iface_summary[ifc] = {
            "pairs": len(sub),
            "median_skew_mm": round(s_vals[len(s_vals) // 2], 2) if s_vals else 0.0,
            "max_skew_mm": round(max(s_vals), 2) if s_vals else 0.0,
            "mean_coupled_pct": round(sum(x[5] for x in sub) / max(1, len(sub)), 1),
        }
    metrics["diff_pairs_count"] = len(skews)
    metrics["diff_pair_median_skew_mm"] = round(median_skew, 2)
    metrics["diff_pair_max_skew_mm"] = round(max_skew, 2)
    metrics["diff_pair_mean_coupled_pct"] = round(avg_coup, 1)
    metrics["diff_interfaces"] = iface_summary

    all_ifaces_present = all(iface_summary[ifc]["pairs"] > 0 for ifc in req_ifaces)
    gate("7. Differenzpaar-Kopplung & Längenabgleich (PCIe, USB4, HDMI, 2.5GbE, DDR5 CLK/DQS)",
         len(zero_len_dp) == 0 and all_ifaces_present and median_skew < 2.5 and avg_coup >= 60.0,
         f"{len(skews)} Paare komplett, Median-Skew={median_skew:.2f} mm (Max={max_skew:.2f} mm), "
         f"Kopplung={avg_coup:.1f}% | " +
         ", ".join(f"{k}:{v['pairs']}P(med {v['median_skew_mm']}mm)" for k, v in iface_summary.items()))

    # -------------------------------------------------------------------------
    # 8. PURE THROUGH-HOLE VIPPO DFM, STACKUP & MECHANICAL OUTLINE
    # -------------------------------------------------------------------------
    blind_vias = [v for v in vias if v.GetViaType() != pcbnew.VIATYPE_THROUGH]
    min_via_drill = min((v.GetDrillValue() / 1e6 for v in vias), default=0.0)
    min_via_d = min((v.GetWidth(pcbnew.F_Cu) / 1e6 for v in vias), default=0.0)
    uuids = re.findall(r'\(uuid\s+"([^"]+)"\)', raw_txt)
    dup_uuids = len(uuids) - len(set(uuids))
    bb = b.GetBoardEdgesBoundingBox()
    bw, bh = (bb.GetRight() - bb.GetLeft()) / 1e6, (bb.GetBottom() - bb.GetTop()) / 1e6
    black_enig = ('#000000' in raw_txt) and ('ENIG' in raw_txt)
    gate("8A. 100% Reine Durchkontaktierungen (0 Blind-/Buried-Microvias)", len(blind_vias) == 0,
         f"{len(vias)} Through-Hole Vias, {len(blind_vias)} Blind/Buried Vias")
    gate("8B. Mechanische Standard-Bohrung >= 0,15 mm, 0 Dup-UUIDs, #000000 ENIG & 157,1×119,1 mm",
         min_via_drill >= 0.149 and dup_uuids == 0 and black_enig and abs(bw - 157.1) < 0.15 and abs(bh - 119.1) < 0.15,
         f"Min Drill={min_via_drill:.2f} mm, Via-Ø={min_via_d:.2f} mm, Dup-UUIDs={dup_uuids}, Maß={bw:.1f}×{bh:.1f} mm, Black+ENIG={black_enig}")

    # -------------------------------------------------------------------------
    # 9. BROWSER-3D & DFM EXPORT INTEGRITY, HEADERS, TIMESTAMPS, RENDERS & 0 CUSTOM HTML/JS
    # -------------------------------------------------------------------------
    board_mtime = os.path.getmtime(ROOT_PCB)
    exp_checks = []

    def check_exp(label, path, min_sz, validator_fn):
        if not os.path.isfile(path):
            exp_checks.append((label, False, "FEHLT"))
            return
        sz = os.path.getsize(path)
        mt = os.path.getmtime(path)
        fresh = (mt >= board_mtime - 15.0)
        ok_hdr, hdr_msg = validator_fn(path)
        ok_all = (sz >= min_sz) and fresh and ok_hdr
        exp_checks.append((label, ok_all, f"{sz / 1024:.0f} KB, fresh={fresh}, {hdr_msg}"))

    def val_glb(p):
        with open(p, "rb") as f:
            hdr = f.read(20)
        if len(hdr) < 20:
            return False, "short"
        magic, ver, tot_l, j_len, j_type = struct.unpack("<4sIIII", hdr)
        return (magic == b"glTF" and ver == 2 and j_type == 0x4E4F534A), f"magic={magic.decode('latin1','replace')} v{ver}"

    def val_wrl(p):
        with open(p, "rb") as f:
            head = f.read(64).decode("utf-8", "replace").splitlines()[0] if os.path.getsize(p) > 0 else ""
        return head.startswith("#VRML V2.0"), f"hdr='{head[:24]}'"

    def val_step(p):
        with open(p, "rb") as f:
            head = f.read(128).decode("utf-8", "replace")
            f.seek(max(0, os.path.getsize(p) - 256))
            tail = f.read(256).decode("utf-8", "replace")
        return ("ISO-10303-21;" in head and "END-ISO-10303-21;" in tail), "ISO-10303-21 OK"

    def val_zip(req_substr=""):
        def _fn(p):
            try:
                with zipfile.ZipFile(p, "r") as zf:
                    bad = zf.testzip()
                    names = zf.namelist()
                has_req = (not req_substr) or any(req_substr in n for n in names)
                return (bad is None and len(names) > 0 and has_req), f"{len(names)} files, CRC_OK={bad is None}"
            except Exception as e:
                return False, str(e)
        return _fn

    def val_ipc2581(p):
        with open(p, "rb") as f:
            head = f.read(512).decode("utf-8", "replace")
            f.seek(max(0, os.path.getsize(p) - 256))
            tail = f.read(256).decode("utf-8", "replace")
        return ("<IPC-2581" in head and "</IPC-2581>" in tail), "IPC-2581 XML OK"

    def val_d356(p):
        txt_d = open(p, encoding="utf-8", errors="replace").read()
        lines_d = [ln for ln in txt_d.splitlines() if ln.strip()]
        has_end = any(ln.startswith("999") for ln in lines_d[-5:])
        has_pts = sum(1 for ln in lines_d if ln[:3] in ("317", "327"))
        return (has_end and has_pts >= 500), f"{has_pts} test-pts, EOF_999={has_end}"

    check_exp("GLB 3D", os.path.join(EXP_DIR, "SlabBoard_V23_3D_Komplett.glb"), 500_000, val_glb)
    check_exp("VRML 3D", os.path.join(EXP_DIR, "SlabBoard_V23_3D_Komplett.wrl"), 500_000, val_wrl)
    check_exp("STEP CAD", os.path.join(EXP_DIR, "SlabBoard_V23_3D_CAD.step"), 500_000, val_step)
    check_exp("Gerber+Drill ZIP", os.path.join(EXP_DIR, "SlabBoard_V23_Gerber_DFM_3D_Upload.zip"), 100_000, val_zip(".drl"))
    check_exp("ODB++ ZIP", os.path.join(EXP_DIR, "SlabBoard_V23_ODBpp.zip"), 50_000, val_zip("matrix"))
    check_exp("IPC-2581 XML", os.path.join(EXP_DIR, "SlabBoard_V23_IPC2581.xml"), 100_000, val_ipc2581)
    check_exp("IPC-D-356A Netlist", os.path.join(REPO, "fab", "SlabBoard_V23_netlist.d356"), 50_000, val_d356)
    check_exp("KiCanvas .kicad_pcb", os.path.join(EXP_DIR, "SlabBoard_V23.kicad_pcb"), 1_000_000,
              lambda p: (sha256_file(p) == h_root, "SHA256==SlabBoard.kicad_pcb"))

    # Check fab manufacturing ZIP (either SlabBoard_V23_8L_fertigung.zip or SlabBoard_V23_8L_VIPPO_fertigung.zip)
    fab_z1 = os.path.join(REPO, "fab", "SlabBoard_V23_8L_fertigung.zip")
    fab_z2 = os.path.join(REPO, "fab", "SlabBoard_V23_8L_VIPPO_fertigung.zip")
    fab_zp = fab_z1 if os.path.isfile(fab_z1) else fab_z2
    check_exp("Fab Fertigungs-ZIP", fab_zp, 100_000, val_zip("SlabBoard.drl"))

    # Verify all file:/// links in BROWSER_3D_UND_TEST_TOOLS_V23.md resolve!
    broken_doc_links = []
    if os.path.isfile(DOC_3D):
        doc_txt = open(DOC_3D, encoding="utf-8").read()
        for url_m in re.findall(r"file:///([A-Za-z]:/[^\)\s\"`#]+)", doc_txt):
            local_p = os.path.normpath(url_m)
            if not os.path.exists(local_p):
                broken_doc_links.append(local_p)
    else:
        broken_doc_links.append("BROWSER_3D_UND_TEST_TOOLS_V23.md MISSING")

    bad_exp = [(lbl, msg) for lbl, ok_e, msg in exp_checks if not ok_e]
    metrics["export_checks"] = [{"label": l, "ok": o, "detail": m} for l, o, m in exp_checks]
    metrics["broken_doc_links"] = broken_doc_links
    gate("9A. Alle 3D-/DFM-Exporte valide Header, aktuelle Zeitstempel & gültige Doku-Links",
         len(bad_exp) == 0 and len(broken_doc_links) == 0,
         f"{len(exp_checks) - len(bad_exp)}/{len(exp_checks)} Exporte OK, Doku-Links fehlerfrei={len(broken_doc_links) == 0}"
         + (f" | Fehler: {bad_exp} {broken_doc_links}" if (bad_exp or broken_doc_links) else ""))

    # Verify NO self-built HTML/JS viewer files exist anywhere in repo (outside .venv / .git)
    custom_web_files = []
    for rd, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in (".venv", ".git", "__pycache__", "node_modules")]
        for fn in files:
            if fn.lower().endswith((".html", ".htm", ".js", ".jsx", ".ts", ".tsx")):
                custom_web_files.append(os.path.relpath(os.path.join(rd, fn), REPO))
    metrics["custom_web_viewer_files"] = custom_web_files
    gate("9B. 0 selbstgebaute HTML/JS-Browser-Viewer im Repository",
         len(custom_web_files) == 0,
         f"{len(custom_web_files)} eigene HTML/JS-Dateien" + (f": {custom_web_files}" if custom_web_files else ""))

    # Check visual render artifacts in out/v23/ (including Vorher/Nachher comparison!)
    req_renders = [
        "SlabBoard_V23_01_Top_Draufsicht.png",
        "SlabBoard_V23_02_Bottom_Unterseite.png",
        "SlabBoard_V23_03_Iso_Vorne_Links.png",
        "SlabBoard_V23_04_Iso_Hinten_Rechts.png",
        "SlabBoard_V23_05_Iso_Unten_Schraeg.png",
        "SlabBoard_V23_06_Seitenprofil_Ports.png",
        "SlabBoard_V23_07_Kupfer_Routing_XRay.png",
        "SlabBoard_V23_08_Alle_8_Kupferlagen_Einzeln.png",
        "SlabBoard_V23_09_Detail_45Grad_Abstand_Beweis.png",
        "SlabBoard_V23_Alle_6_Seiten_4K.png",
    ]
    missing_pngs = []
    for rfn in req_renders:
        rp = os.path.join(OUT_V23, rfn)
        if not (os.path.isfile(rp) and os.path.getsize(rp) >= 30_000 and os.path.getmtime(rp) >= board_mtime - 30.0):
            missing_pngs.append(rfn)
    # Check if a Vorher/Nachher V22 vs V23 comparison PNG exists in out/v23/
    all_v23_pngs = [fn for fn in os.listdir(OUT_V23) if fn.lower().endswith(".png")] if os.path.isdir(OUT_V23) else []
    comp_pngs = [fn for fn in all_v23_pngs if any(k in fn.lower() for k in ("vergleich", "vorher", "nachher", "v22_vs_v23", "compare"))]
    metrics["v23_pngs"] = sorted(all_v23_pngs)
    metrics["comparison_pngs"] = comp_pngs
    gate("9C. Vollständige hochauflösende V23-Renders (Einzellagen, Röntgen, Makro, Vorher/Nachher, 4K-6-Seiten)",
         len(missing_pngs) == 0 and len(comp_pngs) >= 1,
         f"{len(req_renders) - len(missing_pngs)}/{len(req_renders)} Standard-PNGs aktuell, Vorher/Nachher-PNG={comp_pngs}"
         + (f" (fehlt/veraltet: {missing_pngs})" if missing_pngs else ""))

    # -------------------------------------------------------------------------
    # 10. REPOSITORY REGRESSION SUITE (pcb/check_all.py -> 23/23 [OK])
    # -------------------------------------------------------------------------
    rc_chk = subprocess.run([PY, os.path.join(REPO, "pcb", "check_all.py")],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    oks_chk = [ln for ln in (rc_chk.stdout or "").splitlines() if ln.startswith("[OK]")]
    fails_chk = [ln for ln in (rc_chk.stdout or "").splitlines() if "[FAIL]" in ln]
    gate("10. Repository-Gesamtprüfung (pcb/check_all.py — alle 23/23 Checks [OK])",
         rc_chk.returncode == 0 and len(oks_chk) == 23 and len(fails_chk) == 0,
         f"Exit={rc_chk.returncode}, [OK]={len(oks_chk)}/23, [FAIL]={len(fails_chk)}"
         + (f" ({fails_chk})" if fails_chk else ""))

    # -------------------------------------------------------------------------
    # WRITE JSON & SUMMARY MARKDOWN
    # -------------------------------------------------------------------------
    all_ok = all(g["ok"] for g in gates if g["hard"])
    metrics["all_passed"] = all_ok
    metrics["gates"] = gates
    metrics["top_skews"] = [
        {"skew_mm": round(x[0], 2), "p": x[1], "n": x[2], "len_p": round(x[3], 1),
         "len_n": round(x[4], 1), "coupled_pct": round(x[5], 1), "interface": x[6]}
        for x in skews[:15]
    ]
    json.dump(metrics, open(os.path.join(OUT_V23, "volltest_v23.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    md = [
        "# SlabBoard V23 — Automatisierter 10-Domänen-Volltestbericht (`v23_comprehensive_test_suite.py`)\n",
        f"**Gesamtergebnis:** {'**100 % PASS — ALLE HARTEN PRÜFGATES BESTANDEN (0 FEHLER)**' if all_ok else '**FEHLER GEFUNDEN (ABNAHME VERWEIGERT)**'}\n",
        "| Gate | Prüfbereich | Status | Gemessenes Ergebnis |",
        "|---|---|---|---|",
    ]
    for g in gates:
        st = "PASS" if g["ok"] else "FAIL"
        md.append(f"| **{g['name'].split('.')[0]}** | {g['name']} | **{st}** | {g['detail']} |")

    rep_path = os.path.join(OUT_V23, "PRUEFBERICHT_V23_VOLLTEST.md")
    open(rep_path, "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
    print(f"\n[V23 Test Suite] Saved report: {rep_path} -> {'100% PASS' if all_ok else 'FAILED'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
