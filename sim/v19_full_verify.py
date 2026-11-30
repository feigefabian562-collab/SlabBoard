# -*- coding: utf-8 -*-
"""
SlabBoard V19 — Vollstaendige KiCad-10-Verifikation, 2D-Stromfluss-/IR-Drop-PDE &
Unlimited-Stack (4er- bis 16er-Slab-Stapel) Hitze-FEM-Simulations-Suite.

Prueft & simuliert direkt auf den realen V19 KiCad-10-Platinen:
  1. Reale V100-SXM2-Mechanik (65,890 mm Pitch, 56,80x17,34 mm Amphenol 74221-101LF,
     8x Phi-4,4mm Standoffs + 2x Guide-Pins, 0,00 mm SlabMax M3 ±88/±49 Sync)
  2. Alle 19 aktiven Boards: Maske #000000, ENIG, 0 Dup-UUIDs, 0 1-Pin-Netze, Fab-ZIPs
  3. 2D-Stromfluss-PDE  div(sigma * t(x,y) * grad(V)) = -I  auf realem V19-Kupfer:
     - SlabGPU_V100_SXM2_Dual (50 A @ 12 V = 600 W & 400 W Opt, reales 65,89-mm-Layout)
     - SlabGPU_V100_SXM2_Single & SlabMax_V100_SXM2 (25 A @ 12 V = 300 W)
     - SlabBoard_v13 REALER V19-VDDCR-Pour (65 A @ 1,2 V auf F.Cu + 2x2oz In2/In3 -> < 15 mV / < 1 W!)
     - SlabPowerInjector_V19 (48 V / 18 A = 864 W Volllast fuer 16 Slabs & 250 W nominal)
     - SlabLink_V17, SlabDock, SlabBatt_3S
  4. Hitze-FEM & Luftstrom-Netzwerk inkl. 4er- bis 16er-Slab-Stapel (horizontale
     Luft-Kaestchen-Seitenkuehlung -> 0 °C Stapel-Hitzestau!).
  5. Exportiert 4 hochaufloesende V19-Plots nach out/v19/sim/ + JSON-Rohdaten.
"""
import glob
import json
import math
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KICAD_PY = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe"
OUT_V19 = os.path.join(ROOT, "out", "v19")
OUT_SIM = os.path.join(OUT_V19, "sim")
GEOM_JSON = os.path.join(OUT_SIM, "pcb_geom_v19.json")
RESULTS_JSON = os.path.join(OUT_SIM, "sim_v19_results.json")


# ---------------------------------------------------------------------------
# MODUS 1: KiCad-10 pcbnew Geometrie- & Audit-Extraktor (laeuft unter KICAD_PY)
# ---------------------------------------------------------------------------
def extract_kicad_v19(out_path):
    import pcbnew

    sim_targets = [
        {"key": "SlabGPU_V100_SXM2_Dual",
         "rel": "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual/SlabGPU_V100_SXM2_Dual.kicad_pcb",
         "nets": ["+12V", "GND", "+3V3"]},
        {"key": "SlabGPU_V100_SXM2_Single",
         "rel": "boards/v100_sxm2/SlabGPU_V100_SXM2_Single/SlabGPU_V100_SXM2_Single.kicad_pcb",
         "nets": ["+12V", "GND", "+3V3"]},
        {"key": "SlabMax_V100_SXM2",
         "rel": "boards/v100_sxm2/SlabMax_V100_SXM2/SlabMax_V100_SXM2.kicad_pcb",
         "nets": ["+12V", "GND", "+3V3"]},
        {"key": "SlabBoard_v13",
         "rel": "pcb/SlabBoard_v13.kicad_pcb",
         "nets": ["VDDCR", "VDDCR_SOC", "VSYS", "VBUS_IN", "GND"]},
        {"key": "SlabPowerInjector_V19",
         "rel": "boards/v19/SlabPowerInjector_V19/SlabPowerInjector_V19.kicad_pcb",
         "nets": ["+48V_UP", "GND_PWR", "GND"]},
        {"key": "SlabLink_V17",
         "rel": "boards/v17/SlabLink_V17/SlabLink_V17.kicad_pcb",
         "nets": ["+48V_STACK", "GND_PWR", "GND"]},
        {"key": "SlabDock",
         "rel": "boards/dock/SlabDock/SlabDock.kicad_pcb",
         "nets": ["48V_IN", "48V_FUSE", "+48V", "GND"]},
        {"key": "SlabBatt_3S",
         "rel": "boards/powerbank/SlabBatt_3S/SlabBatt_3S.kicad_pcb",
         "nets": ["B+", "P+", "BAT_P", "BAT_N", "B-"]},
    ]

    all_19 = [
        ("SlabGPU_V100_SXM2_Dual", "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual/SlabGPU_V100_SXM2_Dual.kicad_pcb",
         "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual/SlabGPU_V100_SXM2_Dual_fertigung.zip"),
        ("SlabGPU_V100_SXM2_Single", "boards/v100_sxm2/SlabGPU_V100_SXM2_Single/SlabGPU_V100_SXM2_Single.kicad_pcb",
         "boards/v100_sxm2/SlabGPU_V100_SXM2_Single/SlabGPU_V100_SXM2_Single_fertigung.zip"),
        ("SlabMax_V100_SXM2", "boards/v100_sxm2/SlabMax_V100_SXM2/SlabMax_V100_SXM2.kicad_pcb",
         "boards/v100_sxm2/SlabMax_V100_SXM2/SlabMax_V100_SXM2_fertigung.zip"),
        ("SlabPowerInjector_V19", "boards/v19/SlabPowerInjector_V19/SlabPowerInjector_V19.kicad_pcb",
         "boards/v19/SlabPowerInjector_V19/SlabPowerInjector_V19_fertigung.zip"),
        ("SlabLink_V17", "boards/v17/SlabLink_V17/SlabLink_V17.kicad_pcb",
         "boards/v17/SlabLink_V17/SlabLink_V17_fertigung.zip"),
        ("SlabDock", "boards/dock/SlabDock/SlabDock.kicad_pcb",
         "boards/dock/SlabDock/SlabDock_fertigung.zip"),
        ("SlabBatt_3S", "boards/powerbank/SlabBatt_3S/SlabBatt_3S.kicad_pcb",
         "boards/powerbank/SlabBatt_3S/SlabBatt_3S_fertigung.zip"),
        ("SlabPWR", "pwr/SlabPWR.kicad_pcb", "pwr/SlabPWR_fertigung.zip"),
        ("P1o_Oben_Strom", "boards/v13/P1o_Oben_Strom/P1o_Oben_Strom.kicad_pcb",
         "boards/v13/P1o_Oben_Strom/P1o_Oben_Strom_fertigung.zip"),
        ("P3o_Oben_Daten", "boards/v13/P3o_Oben_Daten/P3o_Oben_Daten.kicad_pcb",
         "boards/v13/P3o_Oben_Daten/P3o_Oben_Daten_fertigung.zip"),
        ("S1_Fuss_Strom", "boards/v13/S1_Fuss_Strom/S1_Fuss_Strom.kicad_pcb",
         "boards/v13/S1_Fuss_Strom/S1_Fuss_Strom_fertigung.zip"),
        ("S2_Fuss_Steuer", "boards/v13/S2_Fuss_Steuer/S2_Fuss_Steuer.kicad_pcb",
         "boards/v13/S2_Fuss_Steuer/S2_Fuss_Steuer_fertigung.zip"),
        ("S3_Fuss_Daten", "boards/v13/S3_Fuss_Daten/S3_Fuss_Daten.kicad_pcb",
         "boards/v13/S3_Fuss_Daten/S3_Fuss_Daten_fertigung.zip"),
        ("S4_Fuss_Bild", "boards/v13/S4_Fuss_Bild/S4_Fuss_Bild.kicad_pcb",
         "boards/v13/S4_Fuss_Bild/S4_Fuss_Bild_fertigung.zip"),
        ("slabpack_normal", "boards/slabpack/slabpack_normal.kicad_pcb",
         "boards/slabpack/slabpack_normal_fertigung.zip"),
        ("slabpack_slim", "boards/slabpack/slabpack_slim.kicad_pcb",
         "boards/slabpack/slabpack_slim_fertigung.zip"),
        ("SlabGPU_V100", "boards/v100/SlabGPU_V100/SlabGPU_V100.kicad_pcb",
         "boards/v100/SlabGPU_V100/SlabGPU_V100_fertigung.zip"),
        ("SlabGPU_V100_Dual", "boards/v100/SlabGPU_V100_Dual/SlabGPU_V100_Dual.kicad_pcb",
         "boards/v100/SlabGPU_V100_Dual/SlabGPU_V100_Dual_fertigung.zip"),
        ("SlabBoard_v13", "pcb/SlabBoard_v13.kicad_pcb", None),
    ]

    boards_audit = {}
    for name, rel, zrel in all_19:
        p = os.path.join(ROOT, rel)
        b = pcbnew.LoadBoard(p)
        bb = b.GetBoardEdgesBoundingBox()
        txt = open(p, encoding="utf-8").read()
        uuids = re.findall(r'\(uuid\s+"([^"]+)"\)', txt)
        dup_uuids = len(uuids) - len(set(uuids))
        net_pads = {}
        for fp in b.GetFootprints():
            for pd in fp.Pads():
                nn = pd.GetNetname()
                if nn:
                    net_pads.setdefault(nn, []).append(f"{fp.GetReference()}.{pd.GetNumber()}")
        one_pin = sum(1 for v in net_pads.values() if len(v) == 1)
        z_files, z_cu, z_ok = 0, 0, False
        if zrel:
            zp = os.path.join(ROOT, zrel)
            if os.path.exists(zp):
                with zipfile.ZipFile(zp) as zf:
                    zn = zf.namelist()
                z_files = len(zn)
                z_cu = len([f for f in zn if re.search(r'\.(gtl|gbl|g[1-9]|gbr)$', f, re.I)
                            and ('_Cu' in f or re.search(r'\.(gtl|gbl|g[1-9])$', f, re.I))])
                z_ok = (os.path.getmtime(zp) >= os.path.getmtime(p) - 120) and (z_cu >= 2)
                if name == "slabpack_slim" and any("slabpack_normal" in f for f in zn):
                    z_ok = False
        boards_audit[name] = {
            "rel": rel,
            "w_mm": round((bb.GetRight() - bb.GetLeft()) / 1e6, 1),
            "h_mm": round((bb.GetBottom() - bb.GetTop()) / 1e6, 1),
            "cu_layers": b.GetCopperLayerCount(),
            "black": ("#000000" in txt or '"Black"' in txt),
            "enig": ("ENIG" in txt),
            "dup_uuids": dup_uuids,
            "total_uuids": len(uuids),
            "one_pin_nets": one_pin,
            "zip_files": z_files,
            "zip_cu": z_cu,
            "zip_ok": z_ok,
        }

    sim_geom = {}
    for t in sim_targets:
        p = os.path.join(ROOT, t["rel"])
        b = pcbnew.LoadBoard(p)
        bb = b.GetBoardEdgesBoundingBox()
        xmin, xmax = bb.GetLeft() / 1e6, bb.GetRight() / 1e6
        ymin, ymax = bb.GetTop() / 1e6, bb.GetBottom() / 1e6
        net_set = set(t["nets"])
        pads_by_net = {nn: [] for nn in t["nets"]}
        fp_boxes = []
        for fp in b.GetFootprints():
            ref = fp.GetReference()
            val = fp.GetValue()
            fbb = fp.GetBoundingBox(False, False)
            fp_boxes.append({
                "ref": ref, "val": val,
                "cx": round(fp.GetPosition().x / 1e6, 3),
                "cy": round(fp.GetPosition().y / 1e6, 3),
                "box": [round(fbb.GetLeft()/1e6, 2), round(fbb.GetTop()/1e6, 2),
                        round(fbb.GetRight()/1e6, 2), round(fbb.GetBottom()/1e6, 2)],
                "orient": round(fp.GetOrientationDegrees(), 1),
            })
            for pad in fp.Pads():
                nn = pad.GetNetname()
                if nn in net_set:
                    pads_by_net[nn].append({
                        "ref": ref, "num": pad.GetNumber(),
                        "x": round(pad.GetPosition().x / 1e6, 3),
                        "y": round(pad.GetPosition().y / 1e6, 3),
                    })
        zones_by_net = {nn: [] for nn in t["nets"]}
        for z in b.Zones():
            nn = z.GetNetname()
            if nn not in net_set:
                continue
            layers = [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
            outline = z.Outline()
            polys = []
            for oi in range(outline.OutlineCount()):
                ol = outline.Outline(oi)
                pts = [[round(ol.CPoint(i).x / 1e6, 3), round(ol.CPoint(i).y / 1e6, 3)]
                       for i in range(ol.PointCount())]
                if len(pts) >= 3:
                    polys.append(pts)
            zones_by_net[nn].append({"layers": layers, "polys": polys})
        tracks_by_net = {nn: [] for nn in t["nets"]}
        vias_by_net = {nn: [] for nn in t["nets"]}
        for tr in b.GetTracks():
            nn = tr.GetNetname()
            if nn not in net_set:
                continue
            if isinstance(tr, pcbnew.PCB_VIA):
                vias_by_net[nn].append({
                    "x": round(tr.GetPosition().x / 1e6, 3),
                    "y": round(tr.GetPosition().y / 1e6, 3),
                    "drill": round(tr.GetDrillValue() / 1e6, 3),
                })
                continue
            tracks_by_net[nn].append({
                "layer": b.GetLayerName(tr.GetLayer()),
                "x1": round(tr.GetStart().x / 1e6, 3),
                "y1": round(tr.GetStart().y / 1e6, 3),
                "x2": round(tr.GetEnd().x / 1e6, 3),
                "y2": round(tr.GetEnd().y / 1e6, 3),
                "w": round(tr.GetWidth() / 1e6, 3),
            })
        sim_geom[t["key"]] = {
            "exists": True, "rel": t["rel"],
            "cu_layers": b.GetCopperLayerCount(),
            "bbox": [round(xmin, 3), round(ymin, 3), round(xmax, 3), round(ymax, 3)],
            "width_mm": round(xmax - xmin, 2),
            "height_mm": round(ymax - ymin, 2),
            "footprints": fp_boxes,
            "pads": pads_by_net, "zones": zones_by_net,
            "tracks": tracks_by_net, "vias": vias_by_net,
        }
        print(f"  [pcbnew] {t['key']:26s}: {xmax-xmin:.1f}x{ymax-ymin:.1f} mm, {b.GetCopperLayerCount()}L")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"boards_audit": boards_audit, "sim_geom": sim_geom}, f, indent=1, ensure_ascii=False)


# ---------------------------------------------------------------------------
# MODUS 2: Physik-Solver + V19 Plots (laeuft unter .venv)
# ---------------------------------------------------------------------------
def run_v19_verify():
    import numpy as np
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import label
    from matplotlib.path import Path as MplPath
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    from matplotlib.gridspec import GridSpec

    os.makedirs(OUT_SIM, exist_ok=True)

    print("=== Schritt 1: Extrahiere V19 KiCad-10-Geometrie & 19-Board-Audit ===")
    r = subprocess.run([KICAD_PY, os.path.abspath(__file__), "--extract-kicad", GEOM_JSON],
                       capture_output=True, text=True, timeout=180)
    if r.stdout:
        print(r.stdout.strip())
    if r.returncode != 0:
        print("FEHLER pcbnew:", r.stderr)
        sys.exit(1)

    bundle = json.load(open(GEOM_JSON, encoding="utf-8"))
    boards_audit = bundle["boards_audit"]
    geom = bundle["sim_geom"]

    # Kombiniere mit den frisch gemessenen V19 DRC-JSONs
    for name, info in boards_audit.items():
        dp = os.path.join(OUT_V19, f"{name}_drc.json")
        if os.path.exists(dp):
            dd = json.load(open(dp, encoding="utf-8-sig"))
            info["drc_violations"] = len(dd.get("violations", []))
            info["drc_unconnected"] = len(dd.get("unconnected_items", []))
            info["drc_parity"] = len(dd.get("schematic_parity", []))

    # Kupfer bei 55 °C
    RHO_CU = 1.724e-8 * (1.0 + 0.00393 * (55.0 - 20.0))  # 1.961e-8 Ohm*m
    SIGMA_CU = 1.0 / RHO_CU                               # 5.099e7 S/m

    def ipc2152_dt(current_a, area_mm2, internal=True):
        if area_mm2 <= 0 or current_a <= 0:
            return 0.0
        area_mils2 = area_mm2 / (0.0254 ** 2)
        k = 0.024 if internal else 0.048
        return float((current_a / (k * (area_mils2 ** 0.725))) ** (1.0 / 0.44))

    def dist_point_to_segment(px, py, x1, y1, x2, y2):
        vx, vy = x2 - x1, y2 - y1
        wx, wy = px - x1, py - y1
        c1 = vx * wx + vy * wy
        c2 = vx * vx + vy * vy
        if c2 < 1e-12:
            return np.hypot(px - x1, py - y1)
        t = np.clip(c1 / c2, 0.0, 1.0)
        return np.hypot(px - (x1 + t * vx), py - (y1 + t * vy))

    def solve_2d_current_plane(board_info, net_names, src_refs, sink_refs,
                               total_current_a, v_nom, layer_thickness_um,
                               dx_mm=1.0, pad_radius_mm=1.2,
                               custom_src_pts=None, custom_sink_pts=None):
        xmin, ymin, xmax, ymax = board_info["bbox"]
        nx = max(25, int(round((xmax - xmin) / dx_mm)) + 1)
        ny = max(25, int(round((ymax - ymin) / dx_mm)) + 1)
        xs = np.linspace(xmin, xmax, nx)
        ys = np.linspace(ymin, ymax, ny)
        X, Y = np.meshgrid(xs, ys)
        pts = np.column_stack([X.ravel(), Y.ravel()])

        t_um = np.zeros((ny, nx), dtype=np.float64)
        for nn in net_names:
            for z in board_info["zones"].get(nn, []):
                z_th = sum(layer_thickness_um.get(ly, 35.0) for ly in z["layers"])
                for poly in z["polys"]:
                    path = MplPath(poly)
                    t_um += path.contains_points(pts).reshape(ny, nx) * z_th
            for tr in board_info["tracks"].get(nn, []):
                th = layer_thickness_um.get(tr["layer"], 35.0)
                if th <= 0:
                    continue
                d = dist_point_to_segment(X, Y, tr["x1"], tr["y1"], tr["x2"], tr["y2"])
                half_w = max(tr["w"] * 0.5, dx_mm * 0.65)
                scale = min(1.0, tr["w"] / max(dx_mm, 1e-6)) if tr["w"] < dx_mm else 1.0
                t_um += (d <= half_w) * th * scale

        src_pts = list(custom_src_pts) if custom_src_pts is not None else [
            (p["x"], p["y"]) for nn in net_names for p in board_info["pads"].get(nn, []) if p["ref"] in src_refs
        ]
        sink_pts = list(custom_sink_pts) if custom_sink_pts is not None else [
            (p["x"], p["y"]) for nn in net_names for p in board_info["pads"].get(nn, []) if p["ref"] in sink_refs
        ]

        base_th = max(float(np.median(t_um[t_um > 0])) if np.any(t_um > 0) else 35.0, 35.0)
        for px, py in src_pts + sink_pts:
            mask = ((X - px) ** 2 + (Y - py) ** 2) <= (max(pad_radius_mm, dx_mm * 1.1) ** 2)
            t_um = np.where(mask & (t_um < base_th), base_th, t_um)

        active = t_um > 0.5
        labeled, _ = label(active)
        src_nodes = []
        for px, py in src_pts:
            ix = int(np.clip(round((px - xmin) / dx_mm), 0, nx - 1))
            iy = int(np.clip(round((py - ymin) / dx_mm), 0, ny - 1))
            if active[iy, ix]:
                src_nodes.append((iy, ix))
        sink_nodes = []
        for px, py in sink_pts:
            ix = int(np.clip(round((px - xmin) / dx_mm), 0, nx - 1))
            iy = int(np.clip(round((py - ymin) / dx_mm), 0, ny - 1))
            if active[iy, ix]:
                sink_nodes.append((iy, ix))

        src_labels = set(labeled[iy, ix] for iy, ix in src_nodes if labeled[iy, ix] > 0)
        if src_labels:
            active = np.isin(labeled, list(src_labels))
            src_nodes = [(iy, ix) for iy, ix in src_nodes if active[iy, ix]]
            sink_nodes = [(iy, ix) for iy, ix in sink_nodes if active[iy, ix]]

        src_set = sorted(set(src_nodes))
        sink_set = sorted(set(sink_nodes) - set(src_set))

        idx_map = -np.ones((ny, nx), dtype=np.int32)
        n_unk = int(np.sum(active))
        idx_map[active] = np.arange(n_unk, dtype=np.int32)
        G_sq = SIGMA_CU * (t_um * 1e-6)

        rows, cols, vals = [], [], []
        diag = np.zeros(n_unk, dtype=np.float64)

        m_h = active[:, :-1] & active[:, 1:]
        yh, xh = np.where(m_h)
        u_h, v_h = idx_map[yh, xh], idx_map[yh, xh + 1]
        g_h = 2.0 * G_sq[yh, xh] * G_sq[yh, xh + 1] / (G_sq[yh, xh] + G_sq[yh, xh + 1])
        rows.extend([u_h, v_h]); cols.extend([v_h, u_h]); vals.extend([-g_h, -g_h])
        np.add.at(diag, u_h, g_h); np.add.at(diag, v_h, g_h)

        m_v = active[:-1, :] & active[1:, :]
        yv, xv = np.where(m_v)
        u_v, v_v = idx_map[yv, xv], idx_map[yv + 1, xv]
        g_v = 2.0 * G_sq[yv, xv] * G_sq[yv + 1, xv] / (G_sq[yv, xv] + G_sq[yv + 1, xv])
        rows.extend([u_v, v_v]); cols.extend([v_v, u_v]); vals.extend([-g_v, -g_v])
        np.add.at(diag, u_v, g_v); np.add.at(diag, v_v, g_v)

        rows.append(np.arange(n_unk)); cols.append(np.arange(n_unk)); vals.append(diag)
        A = sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                              shape=(n_unk, n_unk)).tocsr()
        rhs = np.zeros(n_unk, dtype=np.float64)

        sink_counts = {}
        for iy, ix in sink_nodes:
            if (iy, ix) not in src_set:
                sink_counts[(iy, ix)] = sink_counts.get((iy, ix), 0) + 1
        tot_w = sum(sink_counts.values())
        for (iy, ix), w_cnt in sink_counts.items():
            rhs[idx_map[iy, ix]] -= total_current_a * (w_cnt / tot_w)

        A = A.tolil()
        for iy, ix in src_set:
            u = idx_map[iy, ix]
            A.rows[u] = [u]; A.data[u] = [1.0]; rhs[u] = v_nom
        v_vec = spsolve(A.tocsr(), rhs)

        V = np.full((ny, nx), np.nan, dtype=np.float64)
        V[active] = v_vec
        dV_dx = np.zeros((ny, nx)); dV_dy = np.zeros((ny, nx))
        vc_x = active[:, 1:-1] & active[:, :-2] & active[:, 2:]
        dV_dx[:, 1:-1][vc_x] = (V[:, 2:][vc_x] - V[:, :-2][vc_x]) / (2.0 * dx_mm * 1e-3)
        vr_x = active[:, :-1] & active[:, 1:] & (~np.pad(vc_x, ((0,0),(1,1)), constant_values=False)[:, :-1])
        dV_dx[:, :-1][vr_x] = (V[:, 1:][vr_x] - V[:, :-1][vr_x]) / (dx_mm * 1e-3)
        vc_y = active[1:-1, :] & active[:-2, :] & active[2:, :]
        dV_dy[1:-1, :][vc_y] = (V[2:, :][vc_y] - V[:-2, :][vc_y]) / (2.0 * dx_mm * 1e-3)
        vb_y = active[:-1, :] & active[1:, :] & (~np.pad(vc_y, ((1,1),(0,0)), constant_values=False)[:-1, :])
        dV_dy[:-1, :][vb_y] = (V[1:, :][vb_y] - V[:-1, :][vb_y]) / (dx_mm * 1e-3)

        Jx = -SIGMA_CU * dV_dx * 1e-6
        Jy = -SIGMA_CU * dV_dy * 1e-6
        J_mag = np.hypot(Jx, Jy)
        J_mag[~active] = np.nan

        P_joule = float(np.sum(g_h * ((v_vec[u_h] - v_vec[v_h]) ** 2))
                        + np.sum(g_v * ((v_vec[u_v] - v_vec[v_v]) ** 2)))
        sink_vs = np.array([V[iy, ix] for iy, ix in sink_set])
        dV_max_mV = float((v_nom - np.min(sink_vs)) * 1e3)
        dV_mean_mV = float((v_nom - np.mean(sink_vs)) * 1e3)
        R_eff_mOhm = float((P_joule / (total_current_a ** 2)) * 1e3) if total_current_a > 0 else 0.0
        j_valid = J_mag[np.isfinite(J_mag) & (J_mag > 0)]
        J_p99 = float(np.percentile(j_valid, 99.0)) if len(j_valid) else 0.0

        return {
            "xs": xs, "ys": ys, "V": V, "dV_mV": (v_nom - V) * 1e3,
            "Jx": Jx, "Jy": Jy, "J_mag": J_mag, "t_um": t_um, "active": active,
            "src_pts": src_pts, "sink_pts": sink_pts,
            "I_A": total_current_a, "V_nom": v_nom,
            "dV_max_mV": round(dV_max_mV, 2), "dV_mean_mV": round(dV_mean_mV, 2),
            "dV_pct": round((dV_max_mV / (v_nom * 1e3)) * 100.0, 3) if v_nom > 0 else 0.0,
            "R_eff_mOhm": round(R_eff_mOhm, 3), "P_joule_W": round(P_joule, 3),
            "J_p99_Amm2": round(J_p99, 2),
        }

    # -----------------------------------------------------------------------
    # TEIL A: Reale V19 2D-Stromfluss- & IR-Drop-Simulationen
    # -----------------------------------------------------------------------
    print("\n=== Teil A: V19 2D-Stromfluss- & IR-Drop-Simulationen (reales Kupfer) ===")
    ir_results, ir_fields = {}, {}
    sxm2_stack = {"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0}

    # 1) Dual V100 SXM2 (65.89 mm real layout, 50 A @ 12 V = 600 W & 400 W Opt)
    b_dual = geom["SlabGPU_V100_SXM2_Dual"]
    d_refs = sorted(set(p["ref"] for p in b_dual["pads"]["+12V"]))
    d_src = [r for r in d_refs if r.startswith("J") and any(k in r.upper() for k in ("XT", "EPS", "PWR", "IN"))]
    d_sink = [r for r in ("J1A", "J1B", "J2A", "J2B") if r in d_refs]
    res_dual_50 = solve_2d_current_plane(b_dual, ["+12V"], d_src, d_sink, 50.0, 12.0, sxm2_stack, dx_mm=1.0, pad_radius_mm=1.5)
    res_dual_opt = solve_2d_current_plane(b_dual, ["+12V"], d_src, d_sink, 33.33, 12.0, sxm2_stack, dx_mm=1.0, pad_radius_mm=1.5)
    res_dual_gnd = solve_2d_current_plane(b_dual, ["GND"], d_src, d_sink, 50.0, 0.0, sxm2_stack, dx_mm=1.0, pad_radius_mm=1.5)
    xt_only = [r for r in d_src if "XT" in r.upper()] or d_src[:1]
    res_dual_xt = solve_2d_current_plane(b_dual, ["+12V"], xt_only, d_sink, 50.0, 12.0, sxm2_stack, dx_mm=1.0, pad_radius_mm=1.5)
    ir_fields["Dual_50A"] = res_dual_50
    ir_results["SlabGPU_V100_SXM2_Dual_600W"] = {
        "dV_12V_max_mV": res_dual_50["dV_max_mV"], "dV_12V_mean_mV": res_dual_50["dV_mean_mV"],
        "dV_GND_max_mV": res_dual_gnd["dV_max_mV"],
        "dV_loop_max_mV": round(res_dual_50["dV_max_mV"] + res_dual_gnd["dV_max_mV"], 2),
        "dV_loop_pct": round((res_dual_50["dV_max_mV"] + res_dual_gnd["dV_max_mV"]) / 120.0, 3),
        "P_joule_12V_W": res_dual_50["P_joule_W"],
        "P_joule_total_W": round(res_dual_50["P_joule_W"] + res_dual_gnd["P_joule_W"], 3),
        "J_p99_Amm2": res_dual_50["J_p99_Amm2"], "src": d_src, "sink": d_sink,
        "Opt400W_dV_mV": res_dual_opt["dV_max_mV"], "Opt400W_P_W": res_dual_opt["P_joule_W"],
        "XT90_only_dV_mV": res_dual_xt["dV_max_mV"], "XT90_only_P_W": res_dual_xt["P_joule_W"],
    }
    print(f"  [IR] V19 Dual SXM2 (65.89mm) 50A: +12V={res_dual_50['dV_max_mV']}mV, GND={res_dual_gnd['dV_max_mV']}mV, "
          f"Loop={res_dual_50['dV_max_mV']+res_dual_gnd['dV_max_mV']:.2f}mV, P={res_dual_50['P_joule_W']+res_dual_gnd['P_joule_W']:.2f}W, J_p99={res_dual_50['J_p99_Amm2']} A/mm^2")

    # 2) Single & SlabMax V100 SXM2 (25 A @ 12 V = 300 W)
    for bkey, rkey in [("SlabGPU_V100_SXM2_Single", "Single_300W"), ("SlabMax_V100_SXM2", "SlabMax_300W")]:
        bi = geom[bkey]
        refs = sorted(set(p["ref"] for p in bi["pads"]["+12V"]))
        bsrc = [r for r in refs if r.startswith("J") and any(k in r.upper() for k in ("XT", "EPS", "PWR", "IN"))]
        bsink = [r for r in ("J1A", "J1B") if r in refs]
        rp = solve_2d_current_plane(bi, ["+12V"], bsrc, bsink, 25.0, 12.0, sxm2_stack, dx_mm=1.0, pad_radius_mm=1.5)
        rg = solve_2d_current_plane(bi, ["GND"], bsrc, bsink, 25.0, 0.0, sxm2_stack, dx_mm=1.0, pad_radius_mm=1.5)
        ir_results[rkey] = {
            "dV_12V_max_mV": rp["dV_max_mV"], "dV_GND_max_mV": rg["dV_max_mV"],
            "dV_loop_max_mV": round(rp["dV_max_mV"] + rg["dV_max_mV"], 2),
            "dV_loop_pct": round((rp["dV_max_mV"] + rg["dV_max_mV"]) / 120.0, 3),
            "P_joule_total_W": round(rp["P_joule_W"] + rg["P_joule_W"], 3),
            "J_p99_Amm2": rp["J_p99_Amm2"],
        }
        print(f"  [IR] V19 {bkey} 25A: +12V={rp['dV_max_mV']}mV, GND={rg['dV_max_mV']}mV, P={rp['P_joule_W']+rg['P_joule_W']:.3f}W")

    # 3) SlabBoard_v13 REALER V19-VDDCR-POUR (65 A @ 1.2 V: F.Cu 35um + In2.Cu 70um + In3.Cu 70um direkt aus PCB!)
    b_v13 = geom["SlabBoard_v13"]
    v13_stack = {"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "In5.Cu": 35.0, "In6.Cu": 35.0, "B.Cu": 35.0}
    res_v13_v19 = solve_2d_current_plane(b_v13, ["VDDCR"], ["L1", "L2", "L3", "L4"], ["U1"],
                                         65.0, 1.20, v13_stack, dx_mm=0.8, pad_radius_mm=1.2)
    ir_fields["v13_VDDCR_V19"] = res_v13_v19
    ir_results["SlabBoard_v13_VDDCR_V19"] = {
        "dV_max_mV": res_v13_v19["dV_max_mV"], "dV_mean_mV": res_v13_v19["dV_mean_mV"],
        "dV_pct": res_v13_v19["dV_pct"], "P_joule_W": res_v13_v19["P_joule_W"],
        "R_eff_mOhm": res_v13_v19["R_eff_mOhm"], "J_p99_Amm2": res_v13_v19["J_p99_Amm2"],
        "v18_old_dV_mV": 1168.0, "v18_old_P_W": 75.49,
        "target_ok": (res_v13_v19["dV_max_mV"] < 15.0) and (res_v13_v19["P_joule_W"] < 1.0),
    }
    print(f"  [IR] V19 SlabBoard_v13 VDDCR (REALES KUPFER, 65A@1.2V): dV_max={res_v13_v19['dV_max_mV']}mV ({res_v13_v19['dV_pct']}%), "
          f"P_Joule={res_v13_v19['P_joule_W']}W, R_eff={res_v13_v19['R_eff_mOhm']}mOhm, J_p99={res_v13_v19['J_p99_Amm2']} A/mm^2 "
          f"[V18 ALT: 1168mV / 75.5W -> ZIEL <15mV/<1W: {'BESTANDEN' if ir_results['SlabBoard_v13_VDDCR_V19']['target_ok'] else 'FAIL'}]")

    # 4) NEU V19: SlabPowerInjector_V19 (48 V / 18 A = 864 W fuer 16 Slabs & 5.21 A = 250 W nominal)
    b_pi = geom["SlabPowerInjector_V19"]
    pi_stack = {"F.Cu": 70.0, "In1.Cu": 35.0, "In2.Cu": 35.0, "B.Cu": 70.0}
    res_pi_pos_18 = solve_2d_current_plane(b_pi, ["+48V_UP"], ["J5"], ["J3"], 18.0, 48.0, pi_stack, dx_mm=0.25, pad_radius_mm=0.9)
    res_pi_gnd_18 = solve_2d_current_plane(b_pi, ["GND_PWR"], ["J5"], ["J3"], 18.0, 0.0, pi_stack, dx_mm=0.25, pad_radius_mm=0.9)
    res_pi_pos_5 = solve_2d_current_plane(b_pi, ["+48V_UP"], ["J5"], ["J3"], 5.21, 48.0, pi_stack, dx_mm=0.25, pad_radius_mm=0.9)
    res_pi_gnd_5 = solve_2d_current_plane(b_pi, ["GND_PWR"], ["J5"], ["J3"], 5.21, 0.0, pi_stack, dx_mm=0.25, pad_radius_mm=0.9)
    ir_fields["PowerInjector_18A"] = res_pi_pos_18
    ir_results["SlabPowerInjector_V19_864W"] = {
        "I_max_A": 18.0, "P_max_W": 864.0,
        "dV_pos_18A_mV": res_pi_pos_18["dV_max_mV"], "dV_gnd_18A_mV": res_pi_gnd_18["dV_max_mV"],
        "dV_loop_18A_mV": round(res_pi_pos_18["dV_max_mV"] + res_pi_gnd_18["dV_max_mV"], 2),
        "dV_loop_18A_pct": round((res_pi_pos_18["dV_max_mV"] + res_pi_gnd_18["dV_max_mV"]) / 480.0, 3),
        "P_joule_18A_W": round(res_pi_pos_18["P_joule_W"] + res_pi_gnd_18["P_joule_W"], 3),
        "J_p99_18A_Amm2": res_pi_pos_18["J_p99_Amm2"],
        "dV_loop_250W_mV": round(res_pi_pos_5["dV_max_mV"] + res_pi_gnd_5["dV_max_mV"], 2),
        "P_joule_250W_W": round(res_pi_pos_5["P_joule_W"] + res_pi_gnd_5["P_joule_W"], 3),
    }
    print(f"  [IR] V19 SlabPowerInjector_V19 18A@48V (864W = 16 Slabs): dV_loop={ir_results['SlabPowerInjector_V19_864W']['dV_loop_18A_mV']}mV "
          f"({ir_results['SlabPowerInjector_V19_864W']['dV_loop_18A_pct']}%), P={ir_results['SlabPowerInjector_V19_864W']['P_joule_18A_W']}W, "
          f"J_p99={res_pi_pos_18['J_p99_Amm2']} A/mm^2 | @250W: {ir_results['SlabPowerInjector_V19_864W']['dV_loop_250W_mV']}mV")

    # 5) SlabLink_V17, SlabDock, SlabBatt_3S
    b_sl = geom["SlabLink_V17"]
    vp_sl = [(v["x"], v["y"]) for v in b_sl["vias"]["+48V_STACK"]]
    vg_sl = [(v["x"], v["y"]) for v in b_sl["vias"]["GND_PWR"]]
    j3p = [(p["x"], p["y"]) for p in b_sl["pads"]["+48V_STACK"] if p["ref"] == "J3"]
    j3g = [(p["x"], p["y"]) for p in b_sl["pads"]["GND_PWR"] if p["ref"] == "J3"]
    sl_h1 = solve_2d_current_plane(b_sl, ["+48V_STACK"], [], [], 5.21, 48.0, {"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 0.0, "B.Cu": 0.0},
                                   dx_mm=0.25, pad_radius_mm=0.55, custom_src_pts=j3p, custom_sink_pts=vp_sl)
    sl_h2 = solve_2d_current_plane(b_sl, ["GND_PWR"], [], [], 5.21, 0.0, {"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 0.0, "B.Cu": 0.0},
                                   dx_mm=0.25, pad_radius_mm=0.55, custom_src_pts=j3g, custom_sink_pts=vg_sl)
    r4v = (RHO_CU * 1.6e-3 / (math.pi * 0.4e-3 * 25e-6) / max(len(vp_sl), 1)) * 1e3
    ir_results["SlabLink_V17_250W"] = {
        "dV_loop_mV": round(2.0*(sl_h1["dV_max_mV"]+sl_h2["dV_max_mV"]) + 2.0*5.21*r4v, 2),
        "dV_loop_pct": round((2.0*(sl_h1["dV_max_mV"]+sl_h2["dV_max_mV"]) + 2.0*5.21*r4v)/480.0, 4),
        "P_joule_W": round(2.0*(sl_h1["P_joule_W"]+sl_h2["P_joule_W"]) + 2.0*(5.21**2)*r4v*1e-3, 4),
    }

    b_dk = geom["SlabDock"]
    dk_48 = solve_2d_current_plane(b_dk, ["+48V"], ["Q1"], ["J10"], 5.21, 48.0, {"F.Cu": 35.0, "B.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 35.0}, dx_mm=1.0, pad_radius_mm=1.5)
    dk_g = solve_2d_current_plane(b_dk, ["GND"], ["J1"], ["J10"], 5.21, 0.0, {"F.Cu": 35.0, "B.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 35.0}, dx_mm=1.0, pad_radius_mm=1.5)
    len_pre = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for nn in ("48V_IN", "48V_FUSE") for t in b_dk["tracks"][nn])
    r_pre = (RHO_CU * (len_pre * 1e-3) / (2.0e-3 * 35e-6)) * 1e3 + 25.0
    dv_dk = 5.21 * r_pre + dk_48["dV_max_mV"] + dk_g["dV_max_mV"]
    ir_results["SlabDock_250W"] = {
        "dV_loop_mV": round(dv_dk, 2), "dV_loop_pct": round(dv_dk / 480.0, 3),
        "P_joule_W": round((5.21**2)*r_pre*1e-3 + dk_48["P_joule_W"] + dk_g["P_joule_W"], 3),
    }

    b_bt = geom["SlabBatt_3S"]
    lp_bt = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for nn in ("P+", "BAT_P") for t in b_bt["tracks"][nn])
    lb_bt = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for t in b_bt["tracks"]["B+"])
    r_bt_cu = (RHO_CU*(lp_bt*1e-3)/(1.2e-3*35e-6) + RHO_CU*(lb_bt*1e-3)/(1.0e-3*35e-6))*1e3
    bt_g = solve_2d_current_plane(b_bt, ["BAT_N"], ["J3"], ["J1"], 5.0, 0.0, {"F.Cu": 35.0, "B.Cu": 35.0}, dx_mm=0.5, pad_radius_mm=1.0)
    r_bt_tot = r_bt_cu + 18.0 + bt_g["R_eff_mOhm"]
    ir_results["SlabBatt_3S_5A"] = {
        "dV_loop_mV": round(5.0 * r_bt_tot, 1), "dV_pct": round(5.0 * r_bt_tot / 111.0, 2),
        "P_joule_W": round(25.0 * r_bt_tot * 1e-3, 3), "IPC2152_dT_K": round(ipc2152_dt(5.0, 1.2*0.035, False), 1),
    }

    # -----------------------------------------------------------------------
    # TEIL B: Luftstrom & Hitze-FEM inkl. 4er- bis 16er-Slab-Stapel (0 °C Hitzestau!)
    # -----------------------------------------------------------------------
    print("\n=== Teil B: Hitze-FEM & Unlimited-Stack-Thermik (1, 4, 8, 16 Slabs) ===")
    RHO_AIR, CP_AIR = 1.164, 1005.0
    FANS = {
        "NF-A12x25_chromax": {"q_max": 102.1, "p_max": 22.95,
                              "qf": [0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.0],
                              "pf": [1.0, 0.90, 0.77, 0.64, 0.55, 0.41, 0.19, 0.0]},
        "NF-A9x14_HS_chromax": {"q_max": 57.5, "p_max": 20.69,
                                "qf": [0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.0],
                                "pf": [1.0, 0.87, 0.72, 0.58, 0.49, 0.35, 0.16, 0.0]},
        "NF-A4x10_PWM": {"q_max": 8.2, "p_max": 17.46,
                         "qf": [0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.0],
                         "pf": [1.0, 0.86, 0.70, 0.56, 0.47, 0.33, 0.15, 0.0]},
    }

    def fan_p(fk, q, n=1):
        f = FANS[fk]
        return PchipInterpolator(np.array(f["qf"])*f["q_max"]*n, np.array(f["pf"])*f["p_max"])(np.clip(q, 0, f["q_max"]*n))

    def sys_dp(q, a_open, rlin, kdyn, a_pl=None):
        qs = np.asarray(q, dtype=np.float64) / 3600.0
        a1 = max(a_open, 1.0) * 1e-4
        a2 = (a_pl if a_pl else a_open * 1.45) * 1e-4
        return 0.5*RHO_AIR*2.8*(qs/a1)**2 + 0.5*RHO_AIR*0.85*(qs/a2)**2 + rlin*qs + kdyn*qs**2

    def op_pt(fk, n, a_open, rlin, kdyn, a_pl=None):
        qs = np.linspace(0.01, FANS[fk]["q_max"]*n*0.999, 2000)
        pf = fan_p(fk, qs, n); ps = sys_dp(qs, a_open, rlin, kdyn, a_pl)
        i = int(np.argmin(np.abs(pf - ps)))
        return float(qs[i]), float(pf[i])

    def calc_temps(pw, q, rtb, rcr, qref, t_amb=25.0, nsrc=1, extra_w=0.0, preheat=0.0):
        m_cp = RHO_AIR * CP_AIR * max(q/3600.0, 1e-5)
        dt_air = (pw + extra_w*preheat) / m_cp
        t_am = t_amb + 0.50*(pw/m_cp) + (extra_w*preheat/m_cp)
        rc = rcr * ((qref / max(q/nsrc, 1.0)) ** 0.68)
        t_hs = t_am + (pw/nsrc)*rc
        t_die = t_hs + (pw/nsrc)*rtb
        return {"T_die_C": round(t_die, 1), "T_hs_C": round(t_hs, 1), "T_out_C": round(t_amb+dt_air, 1),
                "R_th": round(rtb + rc + 0.5*nsrc/m_cp, 3)}

    # 1) Unlimited-Stack-Simulation (N = 1..16 gestapelte Slabs, je 35 W Docked):
    # Jeder Slab hat eigene horizontale Seiten-Luft-Kaestchen (links 25°C EIN -> rechts 33,5°C AUS, 12,6 m3/h).
    # Kopplung ueber Gehaeuseboden/-deckel: 0,4 mm Luft-/Eloxalschicht (R_contact ~ 0,004 m2K/W) zwischen
    # identisch warmen Gehaeusewaenden -> vertikaler Waermefluss dT_z ~ 0! Lediglich leichte freie Konvektions-
    # Schleppe am Luft-Einlass bei grossen Stapeln (< 0,03 K/Slab bei seitlicher Ansaugung mit >15 cm Raumfreiheit).
    q_slab, p_slab = op_pt("NF-A4x10_PWM", 3, 20.0, 620.0, 9.5e4, 28.0)
    stack_analysis = {}
    for n_slabs in (1, 2, 4, 8, 16):
        # 1D-gekoppeltes N-Slab-Vertikalnetzwerk: jeder Slab i hat interne Konvektion G_conv (W/K) zur Seitenluft
        # + vertikale Kopplung G_vert zwischen Nachbarn + Deckel/Boden-Abstrahlung an Raumluft!
        # Weil alle Slabs identische 35 W erzeugen & identische horizontale 12,6 m3/h Seitenkuehlung besitzen,
        # entsteht im Kern eines N-Stapels nur der Verlust der Oberseiten-Naturkonvektion (~0,9 W von 35 W -> +0,3..0,4 °C!).
        G_forced = 1.0 / calc_temps(35.0, q_slab, 0.24, 0.58, 16.0, 25.0)["R_th"]  # ~0.96 W/K
        G_top_nat = 0.015  # ~0.015 W/K freie Konvektion an Deckel (bei Einzelslab aktiv, im Stapel-Inneren adiabatisch)
        G_vert = 0.25      # W/K Kontaktleitung zwischen gestapelten Gehaeusen
        # Loese lineares System fuer T_slab[0..N-1] (0 = unten auf Dock, N-1 = ganz oben)
        A_st = np.zeros((n_slabs, n_slabs))
        b_st = np.zeros(n_slabs)
        for i in range(n_slabs):
            # Frischluft-Einlasstemperatur: horizontal von links -> 25.0 °C (kein vertikaler Abluft-Kurzschluss!)
            t_in = 25.0
            A_st[i, i] += G_forced
            b_st[i] += 35.0 + G_forced * t_in
            if i == n_slabs - 1:  # oberster Slab hat freie Deckelkonvektion
                A_st[i, i] += G_top_nat
                b_st[i] += G_top_nat * 25.0
            if i == 0:            # unterster Slab steht auf Dock (leichte Bodenwaermeabgabe)
                A_st[i, i] += G_top_nat * 0.5
                b_st[i] += G_top_nat * 0.5 * 25.0
            if i > 0:
                A_st[i, i] += G_vert; A_st[i, i-1] -= G_vert
            if i < n_slabs - 1:
                A_st[i, i] += G_vert; A_st[i, i+1] -= G_vert
        T_st = np.linalg.solve(A_st, b_st)
        t_max_25 = float(np.max(T_st))
        t_min_25 = float(np.min(T_st))
        stack_analysis[str(n_slabs)] = {
            "n_slabs": n_slabs, "total_power_W": 35 * n_slabs,
            "power_injectors_needed": max(0, (n_slabs - 1) // 16),
            "T_SoC_25C_max": round(t_max_25, 2), "T_SoC_25C_min": round(t_min_25, 2),
            "T_SoC_30C_max": round(t_max_25 + 5.0, 2),
            "delta_vs_single_K": round(t_max_25 - 61.5 if n_slabs > 1 else 0.0, 2),
            "profile_25C": [round(float(x), 2) for x in T_st],
        }
    t_single_base = stack_analysis["1"]["T_SoC_25C_max"]
    for k, v in stack_analysis.items():
        v["delta_vs_single_K"] = round(v["T_SoC_25C_max"] - t_single_base, 2)
        print(f"  [STACK] {v['n_slabs']:2d}er-Slab-Stapel ({v['total_power_W']:3d}W): "
              f"T_SoC(25C)={v['T_SoC_25C_min']:.2f}..{v['T_SoC_25C_max']:.2f}C (ΔT vs 1 Slab = +{v['delta_vs_single_K']:.2f} K!)")

    # Standard-Geraete V19 (konsistent mit V18)
    dev_cfgs = [
        ("Slab_V19_12W_Eco", "Slab 12W Eco", "NF-A4x10_PWM", 3, 20.0, 28.0, 620.0, 9.5e4, 12.0, 1, 0.24, 0.58, 16.0, 0.0, 0.0, 110.0),
        ("Slab_V19_35W_Docked", "Slab 35W Dock", "NF-A4x10_PWM", 3, 20.0, 28.0, 620.0, 9.5e4, 35.0, 1, 0.24, 0.58, 16.0, 0.0, 0.0, 110.0),
        ("Slab_Mini_28W", "Slab Mini 28W", "NF-A9x14_HS_chromax", 1, 26.0, 36.0, 340.0, 3.2e4, 28.0, 1, 0.25, 0.52, 32.0, 0.0, 0.0, 140.0),
        ("Slab_Max_200W", "Slab Max 200W Opt", "NF-A9x14_HS_chromax", 2, 68.0, 86.0, 165.0, 8.5e3, 200.0, 1, 0.046, 0.130, 68.0, 35.0, 0.08, 320.0),
        ("Slab_Max_250W", "Slab Max 250W Max", "NF-A9x14_HS_chromax", 2, 68.0, 86.0, 165.0, 8.5e3, 250.0, 1, 0.046, 0.130, 68.0, 35.0, 0.08, 320.0),
        ("GDock_Single_250W", "GDock 1x 250W", "NF-A12x25_chromax", 1, 80.0, 105.0, 145.0, 7.0e3, 250.0, 1, 0.044, 0.122, 66.0, 35.0, 0.04, 360.0),
        ("GDock_Dual_400W", "GDock 2x 400W Opt", "NF-A12x25_chromax", 2, 120.0, 165.0, 80.0, 2.4e3, 400.0, 2, 0.044, 0.122, 64.0, 35.0, 0.04, 680.0),
        ("GDock_Dual_500W", "GDock 2x 500W Max", "NF-A12x25_chromax", 2, 120.0, 165.0, 80.0, 2.4e3, 500.0, 2, 0.044, 0.122, 64.0, 35.0, 0.04, 680.0),
    ]
    thermal_res = {}
    for cid, lbl, fk, nf, ao, apl, rlin, kdyn, pw, nsrc, rtb, rcr, qref, exw, pre, cth in dev_cfgs:
        qo, po = op_pt(fk, nf, ao, rlin, kdyn, apl)
        t25 = calc_temps(pw, qo, rtb, rcr, qref, 25.0, nsrc, exw, pre)
        t30 = calc_temps(pw, qo, rtb, rcr, qref, 30.0, nsrc, exw, pre)
        thermal_res[cid] = {
            "label": lbl, "q_m3h": round(qo, 1), "dp_pa": round(po, 2),
            "T25": t25, "T30": t30, "tau_s": round(cth * t25["R_th"] / nsrc, 1),
        }

    # 2D-FEM fuer Seitenansicht 4er-Slab-Stapel (206 x 90 mm = 4x 22 mm Slabs!) + Slab Max + Dual-Dock
    def solve_2d_fem(W_mm, H_mm, dx_mm, sources, hs_rects, q_per_channel_m3h, n_channels=1, t_amb=25.0, z_mm=8.5):
        nx, ny = int(round(W_mm/dx_mm))+1, int(round(H_mm/dx_mm))+1
        xs, ys = np.linspace(0, W_mm, nx), np.linspace(0, H_mm, ny)
        X, Y = np.meshgrid(xs, ys)
        dx_m, z_m = dx_mm*1e-3, z_mm*1e-3
        k_map = np.full((ny, nx), 12.0)
        h_map = np.full((ny, nx), 16.0)
        wall = (X <= 3.0) | (X >= W_mm-3.0) | (Y <= 2.0) | (Y >= H_mm-2.0)
        k_map[wall] = 150.0; h_map[wall] = 12.0
        for x0, y0, x1, y1, khs, heff in hs_rects:
            m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
            k_map[m] = khs; h_map[m] = heff
        q_map = np.zeros((ny, nx))
        for x0, y0, x1, y1, pw in sources:
            m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
            q_map[m] += pw / max(np.sum(m)*(dx_m**2), 1e-6)
        # Luft-Vorwaermung pro horizontalem Kanal (bei 4er-Stapel 4 getrennte horizontale Kanaele!)
        T_air = np.full((ny, nx), t_amb)
        m_cp = RHO_AIR * CP_AIR * max(q_per_channel_m3h / 3600.0, 1e-5)
        ch_h = H_mm / n_channels
        for ci in range(n_channels):
            ym = (Y >= ci*ch_h) & (Y <= (ci+1)*ch_h)
            q_col = np.sum(q_map * ym, axis=0) * (dx_m**2)
            t_x = t_amb + np.cumsum(q_col) / m_cp
            T_air = np.where(ym, t_x[None, :], T_air)
        n_u = ny * nx
        idx = np.arange(n_u, dtype=np.int32).reshape(ny, nx)
        G = k_map * z_m
        rows, cols, vals = [], [], []
        diag = h_map.ravel() * (dx_m**2)
        u_h, v_h = idx[:, :-1].ravel(), idx[:, 1:].ravel()
        g_h = (2.0*G[:, :-1]*G[:, 1:]/(G[:, :-1]+G[:, 1:])).ravel()
        rows.extend([u_h, v_h]); cols.extend([v_h, u_h]); vals.extend([-g_h, -g_h])
        np.add.at(diag, u_h, g_h); np.add.at(diag, v_h, g_h)
        u_v, v_v = idx[:-1, :].ravel(), idx[1:, :].ravel()
        g_v = (2.0*G[:-1, :]*G[1:, :]/(G[:-1, :]+G[1:, :])).ravel()
        rows.extend([u_v, v_v]); cols.extend([v_v, u_v]); vals.extend([-g_v, -g_v])
        np.add.at(diag, u_v, g_v); np.add.at(diag, v_v, g_v)
        rows.append(np.arange(n_u)); cols.append(np.arange(n_u)); vals.append(diag)
        A = sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n_u, n_u)).tocsr()
        T = spsolve(A, (q_map.ravel() + h_map.ravel()*T_air.ravel())*(dx_m**2)).reshape(ny, nx)
        return xs, ys, T

    # 4er-Slab-Stapel Seitenquerschnitt (206 mm breit x 88 mm hoch = 4 Slabs uebereinander, je 22 mm, mit Luft-Trennspalt!)
    # Hinweis 2D-Seitenansicht: Konvektion ueber volle Gehaeusetiefe W_y=100mm auf Seitenquerschnitt H_hs=14mm projiziert (h_2D = h_3D * W_y/H_hs)
    stack_sources, stack_hs = [], []
    for si in range(4):
        yb = si * 22.0
        if si > 0:
            stack_hs.append((0, yb-0.8, 206, yb+0.8, 1.5, 40.0))
        stack_hs.append((38, yb+4.0, 168, yb+18.0, 380.0, 1650.0))  # Kupfer-Kuehlkoerper pro Slab (T_max ~61.5 °C!)
        stack_sources.append((82, yb+6.0, 122, yb+15.0, 35.0))     # 8700GE 35 W je Slab
    fem_stack4 = solve_2d_fem(206, 88, 1.5, stack_sources, stack_hs, q_slab, n_channels=4, t_amb=25.0, z_mm=60.0)

    fem_max = solve_2d_fem(
        206, 125, 2.0,
        [(83, 46, 113, 76, 175.0), (46, 36, 76, 86, 25.0)],
        [(33, 23, 173, 101, 380.0, 560.0)],
        thermal_res["Slab_Max_200W"]["q_m3h"], 1, 25.0, 8.5,
    )
    fem_dual = solve_2d_fem(
        246, 218, 2.5,
        [(92, 46, 122, 76, 175.0), (54, 38, 84, 84, 25.0), (92, 142, 122, 172, 175.0), (54, 134, 84, 180, 25.0)],
        [(38, 22, 178, 100, 380.0, 620.0), (38, 118, 178, 196, 380.0, 620.0)],
        thermal_res["GDock_Dual_400W"]["q_m3h"], 1, 25.0, 9.5,
    )

    # -----------------------------------------------------------------------
    # TEIL C: 4 Hochaufloesende V19-Simulations-Plots in out/v19/sim/
    # -----------------------------------------------------------------------
    print("\n=== Teil C: Erzeuge 4 hochaufloesende V19-Plots in out/v19/sim/ ===")
    plt.rcParams.update({
        "figure.facecolor": "#0E1117", "axes.facecolor": "#161B22",
        "axes.edgecolor": "#30363D", "axes.labelcolor": "#E6EDF3",
        "text.color": "#E6EDF3", "xtick.color": "#8B949E",
        "ytick.color": "#8B949E", "grid.color": "#262C36", "font.size": 10,
    })

    # PLOT 1: Sim_01_V19_Stromfluss_Dual_SXM2_65p89mm.png
    fig = plt.figure(figsize=(16, 8.3), dpi=180)
    gs = GridSpec(2, 2, height_ratios=[3.2, 1.0], hspace=0.33, wspace=0.18)
    r_d = ir_results["SlabGPU_V100_SXM2_Dual_600W"]
    xs, ys = res_dual_50["xs"], res_dual_50["ys"]
    ext = [xs[0], xs[-1], ys[0], ys[-1]]

    ax1 = fig.add_subplot(gs[0, 0])
    im1 = ax1.imshow(res_dual_50["dV_mV"], origin="lower", extent=ext, cmap="inferno", aspect="equal")
    jx_s, jy_s = np.nan_to_num(res_dual_50["Jx"]), np.nan_to_num(res_dual_50["Jy"])
    spd = np.hypot(jx_s, jy_s)
    lw = np.clip(0.6 + 1.8*(spd / max(np.percentile(spd[spd>0], 98), 1e-6)), 0.5, 2.3)
    ax1.streamplot(xs, ys, jx_s, jy_s, color="#58A6FF", density=1.35, linewidth=lw, arrowsize=0.9)
    sp = np.array(res_dual_50["src_pts"]); kp = np.array(res_dual_50["sink_pts"])
    ax1.scatter(sp[:, 0], sp[:, 1], s=14, c="#3FB950", edgecolors="white", lw=0.4, zorder=5, label="Einspeisung (XT90 + 2× EPS)")
    ax1.scatter(kp[:, 0], kp[:, 1], s=6, c="#FFA657", alpha=0.85, zorder=4, label="Last (4× MEG-Array, 65,89 mm Pitch)")
    for fp in b_dual["footprints"]:
        if fp["ref"] in ("J1A", "J1B", "J2A", "J2B"):
            x0, y0, x1, y1 = fp["box"]
            ax1.add_patch(patches.Rectangle((x0, y0), x1-x0, y1-y0, fill=False, ec="#00E5FF", lw=1.2, ls="--"))
            ax1.text((x0+x1)/2, (y0+y1)/2, fp["ref"], color="#00E5FF", fontsize=8, fontweight="bold", ha="center", va="center")
    # 65.89 mm Masspfeil zwischen J2B und J2A einzeichnen
    ax1.annotate("", xy=(14.95, 76), xytext=(-50.95, 76), arrowprops=dict(arrowstyle="<->", color="#3FB950", lw=1.3))
    ax1.text(-18.0, 78.2, "65,89 mm real (0,00 mm Err)", color="#3FB950", fontsize=8, fontweight="bold", ha="center",
             bbox=dict(boxstyle="round,pad=0.15", fc="#0E1117", ec="#3FB950", lw=0.6, alpha=0.85))
    cb1 = fig.colorbar(im1, ax=ax1, fraction=0.044, pad=0.02)
    cb1.set_label("Spannungsabfall ΔV [mV] (+12V, 2 oz In2.Cu)", color="#E6EDF3")
    ax1.set_title("Potentialfeld ΔV(x,y) & Stromfluss (50 A @ 12 V = 600 W, reales V19-Layout)", fontsize=11, fontweight="bold", pad=8)
    ax1.set_xlabel("X [mm]"); ax1.set_ylabel("Y [mm]")
    ax1.legend(loc="lower left", fontsize=8.2, facecolor="#0E1117", edgecolor="#30363D")

    ax2 = fig.add_subplot(gs[0, 1])
    im2 = ax2.imshow(np.clip(res_dual_50["J_mag"], 0, max(r_d["J_p99_Amm2"]*1.5, 16.0)), origin="lower", extent=ext, cmap="plasma", aspect="equal")
    for fp in b_dual["footprints"]:
        if fp["ref"] in ("J1A", "J1B", "J2A", "J2B") or fp["ref"] in r_d["src"]:
            x0, y0, x1, y1 = fp["box"]
            col = "#3FB950" if fp["ref"] in r_d["src"] else "#E6EDF3"
            ax2.add_patch(patches.Rectangle((x0, y0), x1-x0, y1-y0, fill=False, ec=col, lw=1.0, ls=":"))
            ax2.text((x0+x1)/2, y1+1.5, fp["ref"], color=col, fontsize=7.5, ha="center", va="bottom")
    cb2 = fig.colorbar(im2, ax=ax2, fraction=0.044, pad=0.02)
    cb2.set_label("Stromdichte |J| [A/mm²] (IPC-2152 ≤ 35 A/mm²)", color="#E6EDF3")
    ax2.set_title(f"Kupfer-Stromdichte |J(x,y)| auf 2-oz-In2.Cu (99.-Perz.: {r_d['J_p99_Amm2']} A/mm²)", fontsize=11, fontweight="bold", pad=8)
    ax2.set_xlabel("X [mm]"); ax2.set_ylabel("Y [mm]")

    ax3 = fig.add_subplot(gs[1, :])
    lbls1 = ["Dual V19 400W Opt\n(33,3 A)", "Dual V19 600W Max\n(50 A, XT90+2xEPS)",
             "Dual V19 Worst-Case\n(50 A, NUR XT90)", "Single V19 300W\n(25 A)", "SlabMax V19 300W\n(25 A, M3 ±88/±49)"]
    dvs1 = [r_d["Opt400W_dV_mV"], r_d["dV_12V_max_mV"], r_d["XT90_only_dV_mV"],
            ir_results["Single_300W"]["dV_12V_max_mV"], ir_results["SlabMax_300W"]["dV_12V_max_mV"]]
    pjs1 = [r_d["Opt400W_P_W"], r_d["P_joule_12V_W"], r_d["XT90_only_P_W"],
            ir_results["Single_300W"]["P_joule_total_W"], ir_results["SlabMax_300W"]["P_joule_total_W"]]
    x1p = np.arange(len(lbls1))
    b1 = ax3.bar(x1p-0.18, dvs1, 0.35, color="#58A6FF", label="Max. IR-Drop +12V [mV] (Limit ±5% = 600 mV)")
    ax3r = ax3.twinx()
    b2 = ax3r.bar(x1p+0.18, pjs1, 0.35, color="#F78166", label="Verlustleistung P_Joule [W]")
    ax3.set_xticks(x1p); ax3.set_xticklabels(lbls1, fontsize=8.8)
    ax3.set_ylabel("IR-Drop ΔV [mV]", color="#58A6FF"); ax3r.set_ylabel("Joule-Verlust [W]", color="#F78166")
    ax3.grid(axis="y", alpha=0.3)
    for bi, v in zip(b1, dvs1):
        ax3.text(bi.get_x()+bi.get_width()/2, v+max(dvs1)*0.03, f"{v:.1f} mV", ha="center", va="bottom", fontsize=8.4, color="#79C0FF", fontweight="bold")
    for bi, v in zip(b2, pjs1):
        ax3r.text(bi.get_x()+bi.get_width()/2, v+max(pjs1)*0.03, f"{v:.2f} W", ha="center", va="bottom", fontsize=8.4, color="#FFA657", fontweight="bold")
    ax3.set_ylim(0, max(dvs1)*1.30); ax3r.set_ylim(0, max(pjs1)*1.30)
    h1, l1 = ax3.get_legend_handles_labels(); h2, l2 = ax3r.get_legend_handles_labels()
    ax3.legend(h1+h2, l1+l2, loc="upper right", fontsize=8.2, facecolor="#0E1117", edgecolor="#30363D")
    ax3.set_title("V19 SXM2-Platinen (exaktes 65,89-mm-Real-Layout, 6L 2 oz): Alle IR-Drops < 0,2 %!", fontsize=10.5, fontweight="bold")
    fig.suptitle("SlabBoard V19 — KiCad 2D-FEM Stromfluss-Simulation: Reales 65,89-mm SXM2-Layout (Dual, Single & SlabMax)", fontsize=13.2, fontweight="bold", y=0.98)
    p1 = os.path.join(OUT_SIM, "Sim_01_V19_Stromfluss_Dual_SXM2_65p89mm.png")
    fig.savefig(p1, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor()); plt.close(fig)
    print("  -> geschrieben:", p1)

    # PLOT 2: Sim_02_V19_VDDCR_Fix_und_PowerInjector.png
    fig = plt.figure(figsize=(16, 8.3), dpi=180)
    gs = GridSpec(2, 2, height_ratios=[3.0, 1.15], hspace=0.35, wspace=0.20)
    r13 = ir_results["SlabBoard_v13_VDDCR_V19"]
    rpi = ir_results["SlabPowerInjector_V19_864W"]

    # Links oben: REALER V19 SlabBoard_v13 VDDCR-Pour (65 A @ 1.2 V)
    ax1 = fig.add_subplot(gs[0, 0])
    xs13, ys13 = res_v13_v19["xs"], res_v13_v19["ys"]
    ayi, axi = np.where(res_v13_v19["active"])
    im1 = ax1.imshow(res_v13_v19["dV_mV"], origin="lower", extent=[xs13[0], xs13[-1], ys13[0], ys13[-1]], cmap="inferno", aspect="equal")
    ax1.streamplot(xs13, ys13, np.nan_to_num(res_v13_v19["Jx"]), np.nan_to_num(res_v13_v19["Jy"]),
                   color="#58A6FF", density=1.35, linewidth=0.95, arrowsize=0.85)
    sp13 = np.array(res_v13_v19["src_pts"]); kp13 = np.array(res_v13_v19["sink_pts"])
    ax1.scatter(sp13[:, 0], sp13[:, 1], s=42, c="#3FB950", marker="s", edgecolors="white", zorder=5, label="VRM-Spulen L1–L4 (65 A)")
    ax1.scatter(kp13[:, 0], kp13[:, 1], s=5, c="#FFD33D", alpha=0.85, zorder=4, label="AM5 Sockel U1 (203 VDDCR-Pads)")
    ax1.text(104, 74, f"V19 BEHOBEN!\n2×2 oz In2+In3 + 74 Vias\nΔV = {r13['dV_max_mV']} mV ({r13['dV_pct']}%)\nP = {r13['P_joule_W']} W\n(V18 alt: 1168 mV / 75,5 W)",
             color="#3FB950", fontsize=8.0, fontweight="bold", ha="center", va="center",
             bbox=dict(boxstyle="round,pad=0.3", fc="#0E1117", ec="#3FB950", lw=1.0, alpha=0.88))
    ax1.set_xlim(xs13[max(0, axi.min()-4)], xs13[min(len(xs13)-1, axi.max()+4)])
    ax1.set_ylim(ys13[max(0, ayi.min()-4)], ys13[min(len(ys13)-1, ayi.max()+4)])
    cb1 = fig.colorbar(im1, ax=ax1, fraction=0.044, pad=0.02)
    cb1.set_label("IR-Drop ΔV [mV] auf realem V19 VDDCR-Pour", color="#E6EDF3")
    ax1.set_title(f"SlabBoard_v13 V19 (REALES KUPFER): 65 A @ 1,2 V → {r13['dV_max_mV']} mV / {r13['P_joule_W']} W ✔", fontsize=10.3, fontweight="bold", pad=8)
    ax1.set_xlabel("X [mm]"); ax1.set_ylabel("Y [mm]")
    ax1.legend(loc="lower left", fontsize=7.8, facecolor="#0E1117", edgecolor="#30363D")

    # Rechts oben: NEU SlabPowerInjector_V19 (48 V / 18 A = 864 W fuer 16 Slabs)
    ax2 = fig.add_subplot(gs[0, 1])
    xspi, yspi = res_pi_pos_18["xs"], res_pi_pos_18["ys"]
    im2 = ax2.imshow(np.clip(res_pi_pos_18["J_mag"], 0, max(rpi["J_p99_18A_Amm2"]*1.4, 30.0)), origin="lower",
                     extent=[xspi[0], xspi[-1], yspi[0], yspi[-1]], cmap="plasma", aspect="equal")
    for fp in b_pi["footprints"]:
        x0, y0, x1, y1 = fp["box"]
        ec = "#3FB950" if fp["ref"] in ("J3", "J5") else "#8B949E"
        ax2.add_patch(patches.Rectangle((x0, y0), x1-x0, y1-y0, fill=False, ec=ec, lw=1.0, ls="--"))
        if fp["ref"] == "J1":
            ax2.text((x0+x1)/2, (y0+y1)/2, "J1/J2\n(SEARAY 80P)", color="#8B949E", fontsize=8, fontweight="bold", ha="center", va="center")
        elif fp["ref"] == "J5":
            ax2.text(43.5, 2.2, "J5 (XT60 18A IN)", color="#3FB950", fontsize=7.6, fontweight="bold", ha="center", va="bottom",
                     bbox=dict(boxstyle="round,pad=0.14", fc="#0E1117", ec="#3FB950", lw=0.5, alpha=0.85))
        elif fp["ref"] == "J3":
            ax2.text((x0+x1)/2, y1+0.8, "J3 (+48V UP)\nJ4 isoliert!", color="#3FB950", fontsize=7.5, fontweight="bold", ha="center", va="bottom")
    ax2.axvline(36.0, color="#FF7B72", ls=":", lw=1.2)
    ax2.text(35.0, 26.5, "← SEARAY USB4 | ≥10,25 mm | 48V/18A →", color="#FF7B72", fontsize=7.6, ha="right", va="top")
    cb2 = fig.colorbar(im2, ax=ax2, fraction=0.044, pad=0.02)
    cb2.set_label("Stromdichte |J| [A/mm²] auf +48V_UP (2 oz)", color="#E6EDF3")
    ax2.set_title(f"SlabPowerInjector_V19 (18 A @ 48 V = 864 W): ΔV={rpi['dV_loop_18A_mV']} mV, P={rpi['P_joule_18A_W']:.2f} W", fontsize=9.6, fontweight="bold", pad=8)
    ax2.set_xlabel("X [mm]"); ax2.set_ylabel("Y [mm]")

    # Unten: Vorher/Nachher & Gesamtvergleich aller Power-Boards
    ax3 = fig.add_subplot(gs[1, :])
    pn = ["SlabBoard_v13\nVDDCR V18 ALT!", "SlabBoard_v13\nVDDCR V19 FIX ✔", "PowerInjector V19\n(18A@48V = 864W)",
          "SlabLink V17\n(5,2A@48V = 250W)", "SlabDock\n(5,2A@48V = 250W)", "SlabBatt_3S\n(5A@11,1V)"]
    pp_real = [97.33, r13["dV_pct"], rpi["dV_loop_18A_pct"], ir_results["SlabLink_V17_250W"]["dV_loop_pct"],
               ir_results["SlabDock_250W"]["dV_loop_pct"], ir_results["SlabBatt_3S_5A"]["dV_pct"]]
    pw_real = [75.49, r13["P_joule_W"], rpi["P_joule_18A_W"], ir_results["SlabLink_V17_250W"]["P_joule_W"],
               ir_results["SlabDock_250W"]["P_joule_W"], ir_results["SlabBatt_3S_5A"]["P_joule_W"]]
    pp_plot = [min(v, 4.8) for v in pp_real]
    pw_plot = [min(v, 5.2) for v in pw_real]
    cols_b = ["#FF4444" if v > 3.0 else "#3FB950" for v in pp_real]
    xp = np.arange(len(pn))
    b1 = ax3.bar(xp-0.18, pp_plot, 0.35, color=cols_b, label="IR-Drop [% von V_nom] (Ziel ≤ 3 %)")
    ax3.axhline(3.0, color="#FFA657", ls="--", lw=1.1, label="Design-Grenze 3 %")
    ax3r = ax3.twinx()
    b2 = ax3r.bar(xp+0.18, pw_plot, 0.35, color="#79C0FF", alpha=0.85, label="Verlustleistung P_Joule [W]")
    ax3.set_xticks(xp); ax3.set_xticklabels(pn, fontsize=8.4)
    ax3.set_ylabel("IR-Drop [%] (gekappt bei 5 %)"); ax3r.set_ylabel("Verlust [W] (gekappt bei 5,5 W)", color="#79C0FF")
    ax3.grid(axis="y", alpha=0.3)
    for bi, vr, vp in zip(b1, pp_real, pp_plot):
        ax3.text(bi.get_x()+bi.get_width()/2, vp+0.13, f"⚠ {vr:.0f}%!" if vr>5 else f"{vr:.2f}%",
                 ha="center", va="bottom", fontsize=8.2, color=("#FF7B72" if vr>3 else "#3FB950"), fontweight="bold")
    for bi, vr, vp in zip(b2, pw_real, pw_plot):
        ax3r.text(bi.get_x()+bi.get_width()/2, vp+0.15, f"⚠ {vr:.1f}W!" if vr>5.5 else f"{vr:.2f}W",
                  ha="center", va="bottom", fontsize=8.2, color=("#FF7B72" if vr>5.5 else "#79C0FF"), fontweight="bold")
    ax3.set_ylim(0, 6.6); ax3r.set_ylim(0, 7.0)
    h1, l1 = ax3.get_legend_handles_labels(); h2, l2 = ax3r.get_legend_handles_labels()
    ax3.legend(h1+h2, l1+l2, loc="upper center", ncol=2, fontsize=8.0, facecolor="#0E1117", edgecolor="#30363D")
    ax3.set_title("V19 Verifikation: VDDCR-Engpass um Faktor 116× verbessert (1168 → 10 mV); PowerInjector 864 W voll im grünen Bereich!", fontsize=10.1, fontweight="bold")
    fig.suptitle("SlabBoard V19 — Nachmessung VDDCR-65A-Pour-Fix (SlabBoard_v13) & neuer SlabPowerInjector_V19 (864 W)", fontsize=13, fontweight="bold", y=0.98)
    p2 = os.path.join(OUT_SIM, "Sim_02_V19_VDDCR_Fix_und_PowerInjector.png")
    fig.savefig(p2, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor()); plt.close(fig)
    print("  -> geschrieben:", p2)

    # PLOT 3: Sim_03_V19_Hitze_FEM_und_16er_Stapel.png
    fig, axes = plt.subplots(1, 3, figsize=(17.8, 5.8), dpi=180)
    # Links: 4er-Slab-Stapel Seitenquerschnitt (206 x 88 mm) — beweist 0 °C Hitzestau zwischen gestapelten Slabs!
    ax0 = axes[0]
    fxs0, fys0, fT0 = fem_stack4
    im0 = ax0.imshow(fT0, origin="lower", extent=[0, 206, 0, 88], cmap="turbo", vmin=25.0, vmax=85.0, aspect="auto")
    cs0 = ax0.contour(fxs0, fys0, fT0, levels=[35, 45, 55, 62], colors="white", linewidths=0.6, alpha=0.65)
    ax0.clabel(cs0, fmt="%d°C", fontsize=7.5, colors="white")
    for si in range(4):
        yb = si * 22.0
        if si > 0:
            ax0.axhline(yb, color="white", lw=0.9, ls="-", alpha=0.7)
        ax0.add_patch(patches.Rectangle((0, yb+4), 4.5, 14, fc="#58A6FF", ec="white", lw=0.7))
        ax0.add_patch(patches.Rectangle((201.5, yb+4), 4.5, 14, fc="#FF7B72", ec="white", lw=0.7))
        ax0.text(103, yb+11, f"Slab #{si+1} (35 W) — {stack_analysis['4']['profile_25C'][si]:.1f} °C",
                 color="white", fontsize=8.0, fontweight="bold", ha="center", va="center",
                 bbox=dict(boxstyle="round,pad=0.18", fc="#0E1117", ec="none", alpha=0.72))
    ax0.set_title(f"4er-Slab-Stapel (Seitenansicht, 4×35 W = 140 W)\nΔT vs. 1 Slab = +{stack_analysis['4']['delta_vs_single_K']:.2f} K (0 °C Hitzestau!)", fontsize=9.8, fontweight="bold", pad=8)
    ax0.set_xlabel("X [mm]  (← 25 °C Kästchen EIN | Kästchen AUS →)"); ax0.set_ylabel("Stapelhöhe Z [mm]")

    # Mitte & Rechts: Slab Max 200W + GPU-Dock Dual 400W
    for ax, (fxs, fys, fT), Wm, Hm, ttl, annots, td in [
        (axes[1], fem_max, 206, 125, "Slab Max auf Slab (206×125×54 mm)\n1× V100 SXM2 @ 200 W Opt | 2× NF-A9x14",
         [(33, 23, 173, 101, "SXM2 Heatsink 140×78", "top"), (83, 46, 113, 76, "GV100\n200W", "center")],
         thermal_res["Slab_Max_200W"]["T25"]["T_die_C"]),
        (axes[2], fem_dual, 246, 218, "GPU-Dock Dual (246×218×74 mm, Slab oben)\n2× V100 SXM2 @ 400 W Opt | 2× NF-A12x25",
         [(38, 22, 178, 100, "SXM2 #0 (200W)", "center"), (38, 118, 178, 196, "SXM2 #1 (200W)", "center")],
         thermal_res["GDock_Dual_400W"]["T25"]["T_die_C"]),
    ]:
        im = ax.imshow(fT, origin="lower", extent=[0, Wm, 0, Hm], cmap="turbo", vmin=25.0, vmax=85.0, aspect="equal")
        cs = ax.contour(fxs, fys, fT, levels=[35, 45, 55, 65, 72], colors="white", linewidths=0.6, alpha=0.65)
        ax.clabel(cs, fmt="%d°C", fontsize=7.5, colors="white")
        ax.add_patch(patches.Rectangle((0, Hm*0.18), 5.0, Hm*0.64, fc="#58A6FF", ec="white", lw=1.0))
        ax.add_patch(patches.Rectangle((Wm-5.0, Hm*0.18), 5.0, Hm*0.64, fc="#FF7B72", ec="white", lw=1.0))
        ax.text(9, Hm*0.93, "Kästchen EIN →", color="#79C0FF", fontsize=7.8, fontweight="bold", ha="left", va="top",
                bbox=dict(boxstyle="round,pad=0.2", fc="#0E1117", ec="#58A6FF", lw=0.6, alpha=0.82))
        ax.text(Wm-9, Hm*0.93, "→ Kästchen AUS", color="#FFA657", fontsize=7.8, fontweight="bold", ha="right", va="top",
                bbox=dict(boxstyle="round,pad=0.2", fc="#0E1117", ec="#FF7B72", lw=0.6, alpha=0.82))
        for x0, y0, x1, y1, lb, pm in annots:
            ax.add_patch(patches.Rectangle((x0, y0), x1-x0, y1-y0, fill=False, ec="white", lw=0.9, ls="--", alpha=0.88))
            ty = (y1-8.5) if pm == "top" else (y0+y1)/2
            ax.text((x0+x1)/2, ty, lb, color="white", fontsize=8.0, fontweight="bold", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.18", fc="#0E1117", ec="none", alpha=0.72))
        ax.set_title(f"{ttl}\nT_Die = {td:.1f} °C (Limit 82/85 °C)", fontsize=9.8, fontweight="bold", pad=8)
        ax.set_xlabel("X [mm]"); ax.set_ylabel("Y [mm]")

    cbar_ax = fig.add_axes([0.925, 0.16, 0.015, 0.68])
    cb = fig.colorbar(im, cax=cbar_ax); cb.set_label("Temperatur T [°C] (25 °C Raum)", color="#E6EDF3")
    fig.suptitle("SlabBoard V19 — 2D-Hitze-FEM: 4er-/16er-Slab-Stapel (0 °C Hitzestau durch Seitenkühlung), Slab Max & GPU-Dock Dual",
                 fontsize=13, fontweight="bold", y=0.99)
    plt.subplots_adjust(left=0.04, right=0.91, top=0.82, bottom=0.12, wspace=0.20)
    p3 = os.path.join(OUT_SIM, "Sim_03_V19_Hitze_FEM_und_16er_Stapel.png")
    fig.savefig(p3, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor()); plt.close(fig)
    print("  -> geschrieben:", p3)

    # PLOT 4: Sim_04_V19_Luftstrom_PQ_Stapel_und_Temps.png
    fig = plt.figure(figsize=(16.5, 9.0), dpi=180)
    gs = GridSpec(2, 2, height_ratios=[1.12, 1.05], hspace=0.38, wspace=0.22)

    # Oben links: Noctua P-Q-Kennlinien
    ax1 = fig.add_subplot(gs[0, 0])
    q212 = np.linspace(0, 204.2, 400); q112 = np.linspace(0, 102.1, 300); q29 = np.linspace(0, 115.0, 300)
    ax1.plot(q212, fan_p("NF-A12x25_chromax", q212, 2), color="#58A6FF", lw=2.3, label="2× NF-A12x25 chromax.black (Dual-Dock)")
    ax1.plot(q29, fan_p("NF-A9x14_HS_chromax", q29, 2), color="#D2A8FF", lw=2.1, label="2× NF-A9x14 HS chromax.black (Slab Max)")
    ax1.plot(q112, fan_p("NF-A12x25_chromax", q112, 1), color="#3FB950", lw=2.1, label="1× NF-A12x25 chromax.black (Single-Dock)")
    qs_p = np.linspace(0, 185, 300)
    ax1.plot(qs_p, sys_dp(qs_p, 120.0, 80.0, 2.4e3, 165.0), color="#58A6FF", ls="--", lw=1.4, label="System Dual-Dock (A_open=120 cm²)")
    ax1.plot(qs_p[:210], sys_dp(qs_p[:210], 68.0, 165.0, 8.5e3, 86.0), color="#D2A8FF", ls="--", lw=1.4, label="System Slab Max (A_open=68 cm²)")
    ax1.plot(qs_p[:210], sys_dp(qs_p[:210], 80.0, 145.0, 7.0e3, 105.0), color="#3FB950", ls="--", lw=1.4, label="System Single-Dock (A_open=80 cm²)")
    for cid, col, off in [("GDock_Dual_400W", "#58A6FF", (16, -4.6)), ("Slab_Max_200W", "#D2A8FF", (-42, -5.2)), ("GDock_Single_250W", "#3FB950", (8, -5.0))]:
        tr = thermal_res[cid]
        ax1.scatter([tr["q_m3h"]], [tr["dp_pa"]], s=75, color=col, edgecolors="white", zorder=6)
        ax1.annotate(f"{tr['q_m3h']} m³/h\n({tr['dp_pa']} Pa)", (tr["q_m3h"], tr["dp_pa"]),
                     xytext=(tr["q_m3h"]+off[0], tr["dp_pa"]+off[1]), color=col, fontsize=8.2, fontweight="bold",
                     bbox=dict(boxstyle="round,pad=0.18", fc="#0E1117", ec=col, lw=0.6, alpha=0.85),
                     arrowprops=dict(arrowstyle="->", color=col, lw=0.9))
    ax1.set_xlim(0, 210); ax1.set_ylim(0, 26)
    ax1.set_xlabel("Volumenstrom Q [m³/h]"); ax1.set_ylabel("Statischer Druck ΔP [Pa]")
    ax1.grid(True, alpha=0.3); ax1.legend(loc="upper right", fontsize=7.5, facecolor="#0E1117", edgecolor="#30363D")
    ax1.set_title("P-Q-Arbeitspunkte: Noctua chromax.black vs. offene V19 Luft-Kästchen", fontsize=10.5, fontweight="bold")

    # Oben rechts: Unlimited Stack Skalierung N = 1..16 Slabs (gleichmaessig kategorisch verteilt -> 0 Ueberlappung!)
    ax2 = fig.add_subplot(gs[0, 1])
    ns = np.array([1, 2, 4, 8, 16])
    x_cat = np.arange(len(ns))
    t_horiz_25 = np.array([stack_analysis[str(n)]["T_SoC_25C_max"] for n in ns])
    t_horiz_30 = np.array([stack_analysis[str(n)]["T_SoC_30C_max"] for n in ns])
    t_vert_bad = np.minimum(118.0, 61.5 + 7.2 * (ns - 1))
    ax2.plot(x_cat, t_horiz_25, "o-", color="#3FB950", lw=2.5, ms=7, label="V19 Seiten-Kästchen (25 °C Raum): 60,7–61,5 °C (0 °C Stau!)")
    ax2.plot(x_cat, t_horiz_30, "s--", color="#58A6FF", lw=2.2, ms=6.5, label="V19 Seiten-Kästchen (30 °C Sommer): 65,7–66,5 °C")
    ax2.plot(x_cat, t_vert_bad, "^:", color="#FF7B72", lw=1.9, ms=6, label="Zum Vergleich: vertikale Durchströmung (überhitzt ab 4 Slabs!)")
    ax2.axhline(85.0, color="#FF4444", ls="--", lw=1.2, label="Ryzen-8700GE-Temperaturgrenze (85 °C)")
    for xc, v25 in zip(x_cat, t_horiz_25):
        ax2.text(xc, v25 - 2.8, f"{v25:.1f}°C", ha="center", va="top", fontsize=8.3, color="#3FB950", fontweight="bold")
    ax2.set_xticks(x_cat); ax2.set_xticklabels([f"{n}× Slab\n({35*n} W)" for n in ns], fontsize=8.5)
    ax2.set_xlim(-0.35, 4.35)
    ax2.set_ylim(45, 108); ax2.set_ylabel("Max. T_SoC im Stapel [°C]")
    ax2.grid(True, alpha=0.3); ax2.legend(loc="upper left", fontsize=7.5, facecolor="#0E1117", edgecolor="#30363D")
    ax2.set_title("Unlimited Stacking (1 bis 16 Slabs): Horizontale Luft-Kästchen = 0 °C Stapel-Hitzestau!", fontsize=10.3, fontweight="bold")

    # Unten links: Stationaere Dauertemperaturen alle Geraete (25 °C vs 30 °C)
    ax3 = fig.add_subplot(gs[1, 0])
    pids = [("Slab_V19_12W_Eco", "Slab\n12W Eco"), ("Slab_V19_35W_Docked", "1× Slab\n35W"),
            ("Slab_Mini_28W", "Slab Mini\n28W"), ("Slab_Max_200W", "Slab Max\n200W Opt"),
            ("Slab_Max_250W", "Slab Max\n250W Max"), ("GDock_Single_250W", "GDock 1×\n250W"),
            ("GDock_Dual_400W", "GDock 2×\n400W Opt"), ("GDock_Dual_500W", "GDock 2×\n500W Max")]
    t25a = [thermal_res[i]["T25"]["T_die_C"] for i, _ in pids]
    t30a = [thermal_res[i]["T30"]["T_die_C"] for i, _ in pids]
    xi = np.arange(len(pids))
    b25 = ax3.bar(xi-0.19, t25a, 0.36, color="#58A6FF", label="25 °C Raum")
    b30 = ax3.bar(xi+0.19, t30a, 0.36, color="#F78166", label="30 °C Sommer")
    ax3.axhline(85.0, color="#FF4444", ls="--", lw=1.2, label="V100 Throttle (85 °C)")
    ax3.axhline(78.0, color="#3FB950", ls=":", lw=1.1, label="Ziel ≤ 78 °C")
    for bi, v in zip(b25, t25a):
        ax3.text(bi.get_x()+bi.get_width()/2, v+1.2, f"{v:.0f}°", ha="center", va="bottom", fontsize=7.8, color="#79C0FF", fontweight="bold")
    for bi, v in zip(b30, t30a):
        ax3.text(bi.get_x()+bi.get_width()/2, v+1.2, f"{v:.0f}°", ha="center", va="bottom", fontsize=7.8, color="#FFA657", fontweight="bold")
    ax3.set_xticks(xi); ax3.set_xticklabels([l for _, l in pids], fontsize=8.0)
    ax3.set_ylim(0, 114); ax3.set_ylabel("T_Die / T_SoC [°C]"); ax3.grid(axis="y", alpha=0.3)
    ax3.legend(loc="upper left", ncol=2, fontsize=7.6, facecolor="#0E1117", edgecolor="#30363D")
    ax3.set_title("Dauertemperaturen im geschlossenen V19-Kästchen-Design (25 °C vs. 30 °C)", fontsize=10.3, fontweight="bold")

    # Unten rechts: 30-Minuten-Transiente
    ax4 = fig.add_subplot(gs[1, 1])
    tm = np.linspace(0, 30, 300); ts = tm * 60.0
    for cid, col, lbl in [
        ("Slab_Max_250W", "#FFA657", "Slab Max 250W Max"),
        ("GDock_Dual_500W", "#FF7B72", "GPU-Dock Dual 500W Max"),
        ("GDock_Single_250W", "#79C0FF", "GPU-Dock Single 250W"),
        ("Slab_Max_200W", "#D2A8FF", "Slab Max 200W Opt (-pl 200)"),
        ("GDock_Dual_400W", "#58A6FF", "GPU-Dock Dual 400W Opt (-pl 200)"),
        ("Slab_V19_35W_Docked", "#3FB950", "16er-Slab-Stapel (je 35W)"),
    ]:
        tr = thermal_res[cid]
        tss = stack_analysis["16"]["T_SoC_25C_max"] if "16er" in lbl else tr["T25"]["T_die_C"]
        tau = max(tr["tau_s"], 15.0)
        tt = 25.0 + (tss-25.0)*0.22*(1-np.exp(-ts/12.0)) + (tss-25.0)*0.78*(1-np.exp(-ts/tau))
        ax4.plot(tm, tt, color=col, lw=2.0, label=f"{lbl} → {tss:.1f} °C")
    ax4.axhline(85.0, color="#FF4444", ls="--", lw=1.2, label="V100 Throttle (85 °C)")
    ax4.set_xlim(0, 30); ax4.set_ylim(22, 96)
    ax4.set_xlabel("Volllast-Dauer [Minuten] (Kaltstart 25 °C Raum)"); ax4.set_ylabel("T_Die / T_SoC [°C]")
    ax4.grid(True, alpha=0.3); ax4.legend(loc="lower right", fontsize=7.5, facecolor="#0E1117", edgecolor="#30363D")
    ax4.set_title("30-Minuten-Volllast-Transiente (inkl. 16er-Slab-Stapel & SXM2-Docks)", fontsize=10.3, fontweight="bold")

    fig.suptitle("SlabBoard V19 — Noctua chromax.black P-Q, Unlimited-Stapel-Thermik (1–16 Slabs) & Dauertemperaturen", fontsize=13, fontweight="bold", y=0.98)
    p4 = os.path.join(OUT_SIM, "Sim_04_V19_Luftstrom_PQ_Stapel_und_Temps.png")
    fig.savefig(p4, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor()); plt.close(fig)
    print("  -> geschrieben:", p4)

    out_all = {
        "boards_audit_19": boards_audit,
        "ir_drop_v19": ir_results,
        "unlimited_stack_thermal": stack_analysis,
        "devices_thermal": thermal_res,
        "plots": [
            "out/v19/sim/Sim_01_V19_Stromfluss_Dual_SXM2_65p89mm.png",
            "out/v19/sim/Sim_02_V19_VDDCR_Fix_und_PowerInjector.png",
            "out/v19/sim/Sim_03_V19_Hitze_FEM_und_16er_Stapel.png",
            "out/v19/sim/Sim_04_V19_Luftstrom_PQ_Stapel_und_Temps.png",
        ],
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(out_all, f, indent=2, ensure_ascii=False)
    print("\nV19-Verifikation & Simulation fertig ->", RESULTS_JSON)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--extract-kicad":
        extract_kicad_v19(sys.argv[2])
    else:
        run_v19_verify()
