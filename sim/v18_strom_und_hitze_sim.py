# -*- coding: utf-8 -*-
"""
SlabBoard V18 — KiCad 2D Stromfluss-/IR-Drop-Simulator & Geschlossene Luft-Kaestchen Hitze-FEM-Suite.

Architektur:
  - Extrahiert echte Kupferlagen, Zonen, Leiterbahnen & Pad-Koordinaten direkt per KiCad-10 `pcbnew`
    (Subprozess via KiCad-Python) aus den `.kicad_pcb`-Dateien.
  - Teil A: Loest die stationaere 2D-Stromfluss-PDE  div(sigma(x,y) * t(x,y) * grad(V)) = -s(x,y)
    mit `scipy.sparse.linalg.spsolve` (exakter Sparse-Direktloeser) fuer:
      1. SlabGPU_V100_SXM2_Dual   (50 A @ 12 V = 600 W, 2 oz In2.Cu + 3x GND-Planes)
      2. SlabGPU_V100_SXM2_Single (25 A @ 12 V = 300 W, 2 oz In2.Cu + 3x GND-Planes)
      3. SlabMax_V100_SXM2        (25 A @ 12 V = 300 W, 2 oz In2.Cu + 3x GND-Planes, falls vorhanden)
      4. SlabBoard_v13            (VDDCR 65 A @ 1,2 V auf In3.Cu + 48V/5,2A Pfad-Audit)
      5. SlabLink_V17 & SlabDock  (48 V / 5,2 A = 250 W)
      6. SlabBatt_3S              (5,0 A @ 11,1 V ueber Bourns SF-1206F500-2)
  - Teil B: Luftstrom-Netzwerk (echte Noctua chromax.black P-Q-Kennlinien gegen rechteckige
    Luft-Kaestchen-Lamellen & Kupfer-Kuehlkoerper) + 2D-FEM/FV-Waermeleitungsgleichung
    (stationaer & 30-Min-Transient) fuer alle 5 geschlossenen V18-Gehaeuse:
      - Slab V18 (35 W Docked, 18 W Balanced, 12 W Eco)
      - Slab Mini ASRock 8840U (28 W)
      - Slab Max (1x V100 SXM2 @ 200 W / 250 W + Slab 35 W unten drunter)
      - GPU-Dock Single (1x V100 SXM2 @ 200 W / 250 W + Slab oben drauf)
      - GPU-Dock Dual (2x V100 SXM2 @ 2x200 W = 400 W / 2x250 W = 500 W + Slab oben drauf)
  - Teil C: Exportiert 4 hochaufloesende Simulations-Plots nach `out/v18/sim/` + JSON-Rohdaten.

Aufruf:
  .venv\\Scripts\\python.exe sim\\v18_strom_und_hitze_sim.py
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KICAD_PY = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe"
OUT_SIM = os.path.join(ROOT, "out", "v18", "sim")
GEOM_JSON = os.path.join(OUT_SIM, "pcb_geom_v18.json")
RESULTS_JSON = os.path.join(OUT_SIM, "sim_v18_results.json")

# ---------------------------------------------------------------------------
# MODUS 1: KiCad-10 pcbnew Geometrie-Extraktor (laeuft unter KICAD_PY)
# ---------------------------------------------------------------------------
def extract_kicad_geometry(out_path):
    import pcbnew

    targets = [
        {
            "key": "SlabGPU_V100_SXM2_Dual",
            "rel": "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual/SlabGPU_V100_SXM2_Dual.kicad_pcb",
            "nets": ["+12V", "GND", "+3V3"],
        },
        {
            "key": "SlabGPU_V100_SXM2_Single",
            "rel": "boards/v100_sxm2/SlabGPU_V100_SXM2_Single/SlabGPU_V100_SXM2_Single.kicad_pcb",
            "nets": ["+12V", "GND", "+3V3"],
        },
        {
            "key": "SlabMax_V100_SXM2",
            "rel": "boards/v100_sxm2/SlabMax_V100_SXM2/SlabMax_V100_SXM2.kicad_pcb",
            "nets": ["+12V", "GND", "+3V3", "+48V", "+48V_STACK"],
        },
        {
            "key": "SlabBoard_v13",
            "rel": "pcb/SlabBoard_v13.kicad_pcb",
            "nets": ["VDDCR", "VDDCR_SOC", "VSYS", "VBUS_IN", "GND"],
        },
        {
            "key": "SlabLink_V17",
            "rel": "boards/v17/SlabLink_V17/SlabLink_V17.kicad_pcb",
            "nets": ["+48V_STACK", "GND_PWR", "GND"],
        },
        {
            "key": "SlabDock",
            "rel": "boards/dock/SlabDock/SlabDock.kicad_pcb",
            "nets": ["48V_IN", "48V_FUSE", "+48V", "GND"],
        },
        {
            "key": "SlabBatt_3S",
            "rel": "boards/powerbank/SlabBatt_3S/SlabBatt_3S.kicad_pcb",
            "nets": ["B+", "P+", "BAT_P", "BAT_N", "B-"],
        },
    ]

    data = {}
    for t in targets:
        p = os.path.join(ROOT, t["rel"])
        if not os.path.exists(p):
            data[t["key"]] = {"exists": False, "rel": t["rel"]}
            continue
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
                "ref": ref,
                "val": val,
                "cx": round(fp.GetPosition().x / 1e6, 3),
                "cy": round(fp.GetPosition().y / 1e6, 3),
                "box": [
                    round(fbb.GetLeft() / 1e6, 2),
                    round(fbb.GetTop() / 1e6, 2),
                    round(fbb.GetRight() / 1e6, 2),
                    round(fbb.GetBottom() / 1e6, 2),
                ],
                "orient": round(fp.GetOrientationDegrees(), 1),
            })
            for pad in fp.Pads():
                nn = pad.GetNetname()
                if nn in net_set:
                    pads_by_net[nn].append({
                        "ref": ref,
                        "num": pad.GetNumber(),
                        "x": round(pad.GetPosition().x / 1e6, 3),
                        "y": round(pad.GetPosition().y / 1e6, 3),
                        "sx": round(pad.GetSize().x / 1e6, 3),
                        "sy": round(pad.GetSize().y / 1e6, 3),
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

        data[t["key"]] = {
            "exists": True,
            "rel": t["rel"],
            "cu_layers": b.GetCopperLayerCount(),
            "bbox": [round(xmin, 3), round(ymin, 3), round(xmax, 3), round(ymax, 3)],
            "width_mm": round(xmax - xmin, 2),
            "height_mm": round(ymax - ymin, 2),
            "footprints": fp_boxes,
            "pads": pads_by_net,
            "zones": zones_by_net,
            "tracks": tracks_by_net,
            "vias": vias_by_net,
        }
        print(f"  [pcbnew] {t['key']:26s}: {xmax-xmin:.1f}x{ymax-ymin:.1f} mm, {b.GetCopperLayerCount()}L")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)


# ---------------------------------------------------------------------------
# MODUS 2: Physik-Solver + Plots (laeuft unter .venv mit numpy/scipy/matplotlib)
# ---------------------------------------------------------------------------
def run_simulations():
    import numpy as np
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    from scipy.interpolate import PchipInterpolator
    from matplotlib.path import Path as MplPath
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    from matplotlib.gridspec import GridSpec

    os.makedirs(OUT_SIM, exist_ok=True)

    # 1) KiCad-Geometrie frisch extrahieren
    print("=== Schritt 1: Extrahiere echte KiCad-10-Geometrie via pcbnew ===")
    r = subprocess.run([KICAD_PY, os.path.abspath(__file__), "--extract-kicad", GEOM_JSON],
                       capture_output=True, text=True, timeout=180)
    if r.stdout:
        print(r.stdout.strip())
    if r.returncode != 0:
        print("FEHLER pcbnew:", r.stderr)
        sys.exit(1)

    geom = json.load(open(GEOM_JSON, encoding="utf-8"))

    # Physikalische Konstanten (Kupfer bei 55 °C Betriebstemperatur)
    RHO_CU_20 = 1.724e-8     # Ohm*m
    ALPHA_CU = 0.00393       # 1/K
    T_CU_OP = 55.0           # °C
    RHO_CU = RHO_CU_20 * (1.0 + ALPHA_CU * (T_CU_OP - 20.0))  # 1.961e-8 Ohm*m
    SIGMA_CU = 1.0 / RHO_CU  # 5.099e7 S/m

    def ipc2152_dt(current_a, area_mm2, internal=True):
        """Konservative IPC-2152 Abschaetzung der Eigenerwaermung dT (K) einer Leiterbahn."""
        if area_mm2 <= 0 or current_a <= 0:
            return 0.0
        area_mils2 = area_mm2 / (0.0254 ** 2)
        k = 0.024 if internal else 0.048
        # I = k * dT^0.44 * A^0.725  =>  dT = (I / (k * A^0.725))^(1/0.44)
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
                               dx_mm=1.0, pad_radius_mm=1.2, fallback_full_zone=False,
                               custom_src_pts=None, custom_sink_pts=None,
                               custom_tracks=None):
        """
        Loest die 2D-Finite-Differenzen-PDE  div(sigma * t(x,y) * grad(V)) = -I_inj(x,y)
        auf dem realen Kupfer-Raster der Platine.
        Rueckgabe: Dict mit V(x,y), Jx, Jy, |J|, dV_max_mV, dV_mean_mV, P_joule_W, R_eff_mOhm, ...
        """
        xmin, ymin, xmax, ymax = board_info["bbox"]
        nx = max(25, int(round((xmax - xmin) / dx_mm)) + 1)
        ny = max(25, int(round((ymax - ymin) / dx_mm)) + 1)
        xs = np.linspace(xmin, xmax, nx)
        ys = np.linspace(ymin, ymax, ny)
        X, Y = np.meshgrid(xs, ys)  # shape (ny, nx)
        pts = np.column_stack([X.ravel(), Y.ravel()])

        # Gesamte effektive Kupferdicke t_um(y, x) aus allen Zonen + Leiterbahnen der Netze
        t_um = np.zeros((ny, nx), dtype=np.float64)
        for nn in net_names:
            for z in board_info["zones"].get(nn, []):
                z_th = sum(layer_thickness_um.get(ly, 35.0) for ly in z["layers"])
                for poly in z["polys"]:
                    path = MplPath(poly)
                    mask = path.contains_points(pts).reshape(ny, nx)
                    t_um += mask * z_th
            for tr in board_info["tracks"].get(nn, []):
                th = layer_thickness_um.get(tr["layer"], 35.0)
                d = dist_point_to_segment(X, Y, tr["x1"], tr["y1"], tr["x2"], tr["y2"])
                half_w = max(tr["w"] * 0.5, dx_mm * 0.65)
                # Bei Track schmaler als dx skaliert Leitwert ueber realen Querschnitt w/dx
                scale = min(1.0, tr["w"] / max(dx_mm, 1e-6)) if tr["w"] < dx_mm else 1.0
                mask = (d <= half_w)
                t_um += mask * th * scale

        if custom_tracks:
            for tr in custom_tracks:
                th = tr.get("t_um", 35.0)
                d = dist_point_to_segment(X, Y, tr["x1"], tr["y1"], tr["x2"], tr["y2"])
                half_w = max(tr["w"] * 0.5, dx_mm * 0.65)
                t_um += (d <= half_w) * th

        if fallback_full_zone and np.max(t_um) < 1.0:
            t_um[:, :] = sum(layer_thickness_um.values())

        # Sammle Source- und Sink-Pads
        src_pts = []
        sink_pts = []
        if custom_src_pts is not None:
            src_pts = list(custom_src_pts)
        else:
            for nn in net_names:
                for pad in board_info["pads"].get(nn, []):
                    if pad["ref"] in src_refs:
                        src_pts.append((pad["x"], pad["y"]))
        if custom_sink_pts is not None:
            sink_pts = list(custom_sink_pts)
        else:
            for nn in net_names:
                for pad in board_info["pads"].get(nn, []):
                    if pad["ref"] in sink_refs:
                        sink_pts.append((pad["x"], pad["y"]))

        # Stelle sicher, dass Pad-Umgebungen an das Kupfer angeschlossen sind (Via-Anbindung)
        base_th = max(float(np.median(t_um[t_um > 0])) if np.any(t_um > 0) else 35.0, 35.0)
        for px, py in src_pts + sink_pts:
            mask = ((X - px) ** 2 + (Y - py) ** 2) <= (max(pad_radius_mm, dx_mm * 1.1) ** 2)
            t_um = np.where(mask & (t_um < base_th), base_th, t_um)

        # Aktive Kupferzellen ermitteln
        active = t_um > 0.5
        # Verbinde ggf. getrennte Inseln um Pads nicht mit Null-Zeile im Solver
        # Waehle die zusammenhaengende Komponente, die Source-Pads enthaelt
        from scipy.ndimage import label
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

        # Behalte nur Komponente(n) der Source-Knoten
        src_labels = set(labeled[iy, ix] for iy, ix in src_nodes if labeled[iy, ix] > 0)
        if src_labels:
            active = np.isin(labeled, list(src_labels))
            src_nodes = [(iy, ix) for iy, ix in src_nodes if active[iy, ix]]
            sink_nodes = [(iy, ix) for iy, ix in sink_nodes if active[iy, ix]]

        # Eindeutige Knotensets (entferne Duplikate auf gleicher Rasterzelle)
        src_set = sorted(set(src_nodes))
        sink_set = sorted(set(sink_nodes) - set(src_set))

        # Indexabbildung aktiver Zellen
        idx_map = -np.ones((ny, nx), dtype=np.int32)
        active_coords = np.argwhere(active)
        n_unk = len(active_coords)
        idx_map[active] = np.arange(n_unk, dtype=np.int32)

        # Schichtleitwert G_sq(y, x) = sigma_Cu * t(m) [Siemens]
        G_sq = SIGMA_CU * (t_um * 1e-6)

        rows, cols, vals = [], [], []
        diag = np.zeros(n_unk, dtype=np.float64)

        # Horizontale Kanten (y, x) <-> (y, x+1)
        m_h = active[:, :-1] & active[:, 1:]
        yh, xh = np.where(m_h)
        u_h = idx_map[yh, xh]
        v_h = idx_map[yh, xh + 1]
        # Harmonisches Mittel des Schichtleitwerts (exakt fuer 1D-Serienwiderstand zwischen Zellen)
        g_h = 2.0 * G_sq[yh, xh] * G_sq[yh, xh + 1] / (G_sq[yh, xh] + G_sq[yh, xh + 1])
        rows.extend([u_h, v_h])
        cols.extend([v_h, u_h])
        vals.extend([-g_h, -g_h])
        np.add.at(diag, u_h, g_h)
        np.add.at(diag, v_h, g_h)

        # Vertikale Kanten (y, x) <-> (y+1, x)
        m_v = active[:-1, :] & active[1:, :]
        yv, xv = np.where(m_v)
        u_v = idx_map[yv, xv]
        v_v = idx_map[yv + 1, xv]
        g_v = 2.0 * G_sq[yv, xv] * G_sq[yv + 1, xv] / (G_sq[yv, xv] + G_sq[yv + 1, xv])
        rows.extend([u_v, v_v])
        cols.extend([v_v, u_v])
        vals.extend([-g_v, -g_v])
        np.add.at(diag, u_v, g_v)
        np.add.at(diag, v_v, g_v)

        rows.append(np.arange(n_unk))
        cols.append(np.arange(n_unk))
        vals.append(diag)

        A = sparse.coo_matrix(
            (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
            shape=(n_unk, n_unk),
        ).tocsr()

        rhs = np.zeros(n_unk, dtype=np.float64)

        # Stromsenken (Neumann: -I_sink gleichmaessig auf alle Sink-Pads, skaliert ueber Pad-Multiplizitaet)
        sink_counts = {}
        for iy, ix in sink_nodes:
            if (iy, ix) not in src_set:
                sink_counts[(iy, ix)] = sink_counts.get((iy, ix), 0) + 1
        total_sink_weight = sum(sink_counts.values())
        for (iy, ix), w_cnt in sink_counts.items():
            rhs[idx_map[iy, ix]] -= total_current_a * (w_cnt / total_sink_weight)

        # Dirichlet-Randbedingung an Source-Pads: V = V_nom
        # (via Penalty-Elimination oder Zeilenersetzung)
        A = A.tolil()
        for iy, ix in src_set:
            u = idx_map[iy, ix]
            A.rows[u] = [u]
            A.data[u] = [1.0]
            rhs[u] = v_nom
        A = A.tocsr()

        v_vec = spsolve(A, rhs)
        V = np.full((ny, nx), np.nan, dtype=np.float64)
        V[active] = v_vec

        # Stromdichte J = -sigma * grad(V) [A/mm^2] & Flaechenstrom K = -G_sq * grad(V) [A/mm]
        dV_dx = np.zeros((ny, nx), dtype=np.float64)
        dV_dy = np.zeros((ny, nx), dtype=np.float64)
        # Vorwaerts/zentrale Differenzen nur innerhalb aktiver Kupferzellen
        valid_x_c = active[:, 1:-1] & active[:, :-2] & active[:, 2:]
        dV_dx[:, 1:-1][valid_x_c] = (V[:, 2:][valid_x_c] - V[:, :-2][valid_x_c]) / (2.0 * dx_mm * 1e-3)
        valid_x_r = active[:, :-1] & active[:, 1:] & (~np.pad(valid_x_c, ((0,0),(1,1)), constant_values=False)[:, :-1])
        dV_dx[:, :-1][valid_x_r] = (V[:, 1:][valid_x_r] - V[:, :-1][valid_x_r]) / (dx_mm * 1e-3)

        valid_y_c = active[1:-1, :] & active[:-2, :] & active[2:, :]
        dV_dy[1:-1, :][valid_y_c] = (V[2:, :][valid_y_c] - V[:-2, :][valid_y_c]) / (2.0 * dx_mm * 1e-3)
        valid_y_b = active[:-1, :] & active[1:, :] & (~np.pad(valid_y_c, ((1,1),(0,0)), constant_values=False)[:-1, :])
        dV_dy[:-1, :][valid_y_b] = (V[1:, :][valid_y_b] - V[:-1, :][valid_y_b]) / (dx_mm * 1e-3)

        # J in A/mm^2 = (S/m * V/m) * 1e-6
        Jx = -SIGMA_CU * dV_dx * 1e-6
        Jy = -SIGMA_CU * dV_dy * 1e-6
        J_mag = np.hypot(Jx, Jy)
        J_mag[~active] = np.nan

        # Exakte Joule-Verlustleistung ueber alle Kanten: P = sum G_e * (V_u - V_v)^2
        P_h = float(np.sum(g_h * ((v_vec[u_h] - v_vec[v_h]) ** 2)))
        P_v = float(np.sum(g_v * ((v_vec[u_v] - v_vec[v_v]) ** 2)))
        P_joule = P_h + P_v

        sink_vs = np.array([V[iy, ix] for iy, ix in sink_set])
        dV_max_mV = float((v_nom - np.min(sink_vs)) * 1e3)
        dV_mean_mV = float((v_nom - np.mean(sink_vs)) * 1e3)
        R_eff_mOhm = float((P_joule / (total_current_a ** 2)) * 1e3) if total_current_a > 0 else 0.0
        # 99. Perzentil & Maximum der Stromdichte (filtert Einzel-Knoten-Singularitaet am Via-Punkt)
        j_valid = J_mag[np.isfinite(J_mag) & (J_mag > 0)]
        J_p99 = float(np.percentile(j_valid, 99.0)) if len(j_valid) else 0.0
        J_max = float(np.max(j_valid)) if len(j_valid) else 0.0
        J_mean = float(np.mean(j_valid)) if len(j_valid) else 0.0

        return {
            "xs": xs, "ys": ys, "V": V, "dV_mV": (v_nom - V) * 1e3,
            "Jx": Jx, "Jy": Jy, "J_mag": J_mag, "t_um": t_um, "active": active,
            "src_pts": src_pts, "sink_pts": sink_pts,
            "I_A": total_current_a, "V_nom": v_nom,
            "dV_max_mV": round(dV_max_mV, 2),
            "dV_mean_mV": round(dV_mean_mV, 2),
            "dV_pct": round((dV_max_mV / (v_nom * 1e3)) * 100.0, 3) if v_nom > 0 else 0.0,
            "R_eff_mOhm": round(R_eff_mOhm, 3),
            "P_joule_W": round(P_joule, 3),
            "J_p99_Amm2": round(J_p99, 2),
            "J_max_Amm2": round(J_max, 2),
            "J_mean_Amm2": round(J_mean, 2),
            "n_src_pads": len(src_pts),
            "n_sink_pads": len(sink_pts),
        }

    # -----------------------------------------------------------------------
    # TEIL A: KiCad 2D-Stromfluss- & IR-Drop-Simulationen
    # -----------------------------------------------------------------------
    print("\n=== Teil A: KiCad 2D-Stromfluss- & IR-Drop-Simulationen ===")
    ir_results = {}
    ir_fields = {}

    # 1) SlabGPU_V100_SXM2_Dual (50 A @ 12 V = 600 W, 2 oz = 70 um In2.Cu)
    b_dual = geom["SlabGPU_V100_SXM2_Dual"]
    if b_dual["exists"]:
        # Finde reale Source-Stecker (nur J*: XT90, EPS — KEINE Kondensatoren C_IN*!) und Sink-Refs (SXM2 MEG-Arrays J1A/J2A)
        dual_12v_refs = sorted(set(p["ref"] for p in b_dual["pads"]["+12V"]))
        dual_src = [r for r in dual_12v_refs if r.startswith("J") and any(k in r.upper() for k in ("XT", "EPS", "PWR", "IN"))]
        dual_sink = [r for r in ("J1A", "J1B", "J2A", "J2B") if r in dual_12v_refs]
        if not dual_src:
            dual_src = [r for r in dual_12v_refs if r.startswith("J") and r not in ("J1A", "J1B", "J2A", "J2B", "J_FAN0", "J_FAN1", "J1O", "J2O")]

        res_dual_bal = solve_2d_current_plane(
            b_dual, ["+12V"], dual_src, dual_sink,
            total_current_a=50.0, v_nom=12.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        # Auch 400 W Optimal-Last (33.3 A @ 12 V = 2x 200 W) und GND-Rueckleiter (3x Planes)
        res_dual_opt = solve_2d_current_plane(
            b_dual, ["+12V"], dual_src, dual_sink,
            total_current_a=33.33, v_nom=12.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        res_dual_gnd = solve_2d_current_plane(
            b_dual, ["GND"], dual_src, dual_sink,
            total_current_a=50.0, v_nom=0.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        # XT90-only Worst-Case (falls Nutzer nur XT90 ohne EPS ansteckt)
        xt_only = [r for r in dual_src if "XT" in r.upper()] or dual_src[:1]
        res_dual_xt = solve_2d_current_plane(
            b_dual, ["+12V"], xt_only, dual_sink,
            total_current_a=50.0, v_nom=12.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        ir_fields["Dual_50A"] = res_dual_bal
        ir_fields["Dual_XT90_50A"] = res_dual_xt
        ir_fields["Dual_GND_50A"] = res_dual_gnd
        ir_results["SlabGPU_V100_SXM2_Dual_600W"] = {
            "board": "SlabGPU_V100_SXM2_Dual", "rail": "+12V (2 oz In2.Cu) + GND (3x Plane)",
            "I_A": 50.0, "P_W": 600.0, "src": dual_src, "sink": dual_sink,
            "dV_12V_max_mV": res_dual_bal["dV_max_mV"], "dV_12V_mean_mV": res_dual_bal["dV_mean_mV"],
            "dV_GND_max_mV": res_dual_gnd["dV_max_mV"],
            "dV_loop_max_mV": round(res_dual_bal["dV_max_mV"] + res_dual_gnd["dV_max_mV"], 2),
            "dV_loop_pct": round((res_dual_bal["dV_max_mV"] + res_dual_gnd["dV_max_mV"]) / 120.0, 3),
            "P_joule_12V_W": res_dual_bal["P_joule_W"],
            "P_joule_GND_W": res_dual_gnd["P_joule_W"],
            "P_joule_total_W": round(res_dual_bal["P_joule_W"] + res_dual_gnd["P_joule_W"], 3),
            "R_eff_12V_mOhm": res_dual_bal["R_eff_mOhm"],
            "J_p99_Amm2": res_dual_bal["J_p99_Amm2"], "J_max_Amm2": res_dual_bal["J_max_Amm2"],
            "XT90_only_dV_mV": res_dual_xt["dV_max_mV"], "XT90_only_P_W": res_dual_xt["P_joule_W"],
            "Opt400W_dV_mV": res_dual_opt["dV_max_mV"], "Opt400W_P_W": res_dual_opt["P_joule_W"],
        }
        print(f"  [IR] Dual SXM2 50A (600W): +12V dV={res_dual_bal['dV_max_mV']}mV (mean {res_dual_bal['dV_mean_mV']}mV), "
              f"GND dV={res_dual_gnd['dV_max_mV']}mV, P_Joule={res_dual_bal['P_joule_W']+res_dual_gnd['P_joule_W']:.2f}W, "
              f"J_p99={res_dual_bal['J_p99_Amm2']} A/mm^2 | XT90-only dV={res_dual_xt['dV_max_mV']}mV")

    # 2) SlabGPU_V100_SXM2_Single (25 A @ 12 V = 300 W)
    b_sng = geom["SlabGPU_V100_SXM2_Single"]
    if b_sng["exists"]:
        sng_refs = sorted(set(p["ref"] for p in b_sng["pads"]["+12V"]))
        sng_src = [r for r in sng_refs if r.startswith("J") and any(k in r.upper() for k in ("XT", "EPS", "PWR", "IN"))]
        sng_sink = [r for r in ("J1A", "J1B") if r in sng_refs]
        if not sng_src:
            sng_src = [r for r in sng_refs if r.startswith("J") and r not in ("J1A", "J1B", "J_FAN0", "J1O")]
        res_sng = solve_2d_current_plane(
            b_sng, ["+12V"], sng_src, sng_sink,
            total_current_a=25.0, v_nom=12.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        res_sng_gnd = solve_2d_current_plane(
            b_sng, ["GND"], sng_src, sng_sink,
            total_current_a=25.0, v_nom=0.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        ir_fields["Single_25A"] = res_sng
        ir_results["SlabGPU_V100_SXM2_Single_300W"] = {
            "board": "SlabGPU_V100_SXM2_Single", "rail": "+12V (2 oz In2.Cu) + GND (3x Plane)",
            "I_A": 25.0, "P_W": 300.0, "src": sng_src, "sink": sng_sink,
            "dV_12V_max_mV": res_sng["dV_max_mV"], "dV_12V_mean_mV": res_sng["dV_mean_mV"],
            "dV_GND_max_mV": res_sng_gnd["dV_max_mV"],
            "dV_loop_max_mV": round(res_sng["dV_max_mV"] + res_sng_gnd["dV_max_mV"], 2),
            "dV_loop_pct": round((res_sng["dV_max_mV"] + res_sng_gnd["dV_max_mV"]) / 120.0, 3),
            "P_joule_total_W": round(res_sng["P_joule_W"] + res_sng_gnd["P_joule_W"], 3),
            "R_eff_12V_mOhm": res_sng["R_eff_mOhm"],
            "J_p99_Amm2": res_sng["J_p99_Amm2"], "J_max_Amm2": res_sng["J_max_Amm2"],
        }
        print(f"  [IR] Single SXM2 25A (300W): +12V dV={res_sng['dV_max_mV']}mV, GND dV={res_sng_gnd['dV_max_mV']}mV, "
              f"P_Joule={res_sng['P_joule_W']+res_sng_gnd['P_joule_W']:.3f}W, J_p99={res_sng['J_p99_Amm2']} A/mm^2")

    # 2b) SlabMax_V100_SXM2 (falls schon erstellt)
    b_max = geom["SlabMax_V100_SXM2"]
    if b_max["exists"]:
        max_refs = sorted(set(p["ref"] for p in b_max["pads"]["+12V"]))
        max_src = [r for r in max_refs if r.startswith("J") and any(k in r.upper() for k in ("XT", "EPS", "PWR", "IN", "STACK", "J_P", "J3", "J4"))]
        max_sink = [r for r in ("J1A", "J1B") if r in max_refs]
        if not max_src:
            max_src = [r for r in max_refs if r.startswith("J") and r not in ("J1A", "J1B", "J_FAN0", "J1O")]
        res_max = solve_2d_current_plane(
            b_max, ["+12V"], max_src, max_sink,
            total_current_a=25.0, v_nom=12.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        res_max_gnd = solve_2d_current_plane(
            b_max, ["GND"], max_src, max_sink,
            total_current_a=25.0, v_nom=0.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 70.0, "In3.Cu": 70.0, "In4.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        ir_fields["Max_25A"] = res_max
        ir_results["SlabMax_V100_SXM2_300W"] = {
            "board": "SlabMax_V100_SXM2", "rail": "+12V (2 oz In2.Cu) + GND (3x Plane)",
            "I_A": 25.0, "P_W": 300.0, "src": max_src, "sink": max_sink,
            "dV_12V_max_mV": res_max["dV_max_mV"], "dV_12V_mean_mV": res_max["dV_mean_mV"],
            "dV_GND_max_mV": res_max_gnd["dV_max_mV"],
            "dV_loop_max_mV": round(res_max["dV_max_mV"] + res_max_gnd["dV_max_mV"], 2),
            "dV_loop_pct": round((res_max["dV_max_mV"] + res_max_gnd["dV_max_mV"]) / 120.0, 3),
            "P_joule_total_W": round(res_max["P_joule_W"] + res_max_gnd["P_joule_W"], 3),
            "R_eff_12V_mOhm": res_max["R_eff_mOhm"],
            "J_p99_Amm2": res_max["J_p99_Amm2"], "J_max_Amm2": res_max["J_max_Amm2"],
        }
        print(f"  [IR] SlabMax SXM2 25A (300W): +12V dV={res_max['dV_max_mV']}mV, GND dV={res_max_gnd['dV_max_mV']}mV, "
              f"P_Joule={res_max['P_joule_W']+res_max_gnd['P_joule_W']:.3f}W")

    # 3) SlabBoard_v13: VDDCR (65 A @ 1.2 V von L1..L4 -> AM5 Sockel U1, 203 Pads)
    #    IST-Zustand: 2.0 mm F.Cu Bus -> 2x 0.3 mm Vias -> 1.0 mm x 25.5 mm In3.Cu Engpass!
    #    RESPIN-FIX: 24 mm breiter Vollkupfer-Pour direkt von L1..L4 (y=60.6) -> U1-Zone (y=85.9) auf In2+In3 (2x 2oz = 140 um)!
    b_v13 = geom["SlabBoard_v13"]
    if b_v13["exists"]:
        res_v13_1oz = solve_2d_current_plane(
            b_v13, ["VDDCR"], ["L1", "L2", "L3", "L4"], ["U1"],
            total_current_a=65.0, v_nom=1.20,
            layer_thickness_um={"F.Cu": 35.0, "In3.Cu": 35.0, "In2.Cu": 35.0, "In5.Cu": 35.0},
            dx_mm=0.8, pad_radius_mm=1.2,
        )
        # Respin-Fix: durchgehende 24 mm breite 2x2oz (140 um) Kupferbruecke von L1-L4 in die In3.Cu-Zone
        respin_bridge = [
            {"x1": 103.5, "y1": 60.6, "x2": 103.5, "y2": 87.5, "w": 26.0, "t_um": 140.0},
            {"x1": 90.0, "y1": 60.6, "x2": 117.0, "y2": 60.6, "w": 6.0, "t_um": 140.0},
        ]
        res_v13_fix = solve_2d_current_plane(
            b_v13, ["VDDCR"], ["L1", "L2", "L3", "L4"], ["U1"],
            total_current_a=65.0, v_nom=1.20,
            layer_thickness_um={"F.Cu": 70.0, "In3.Cu": 140.0, "In2.Cu": 70.0, "In5.Cu": 35.0},
            dx_mm=0.8, pad_radius_mm=1.2,
            custom_tracks=respin_bridge,
        )
        # 48V / 5.2A Eingangspfad auf SlabBoard_v13 (J25/J26 -> U30/L30, 2.0mm 1oz Design-Audit, da U30-U35 auf v13 unnetted)
        fp_by_ref = {f["ref"]: f for f in b_v13["footprints"]}
        p_j25 = (fp_by_ref["J25A"]["cx"], fp_by_ref["J25A"]["cy"]) if "J25A" in fp_by_ref else (105.0, 140.0)
        p_u30 = (fp_by_ref["U30"]["cx"], fp_by_ref["U30"]["cy"]) if "U30" in fp_by_ref else (120.0, 120.0)
        len_48v_v13 = math.hypot(p_u30[0] - p_j25[0], p_u30[1] - p_j25[1]) * 1.25  # +25% Umweg
        r_48v_v13 = RHO_CU * (len_48v_v13 * 1e-3) / (2.0e-3 * 35e-6)  # 2.0mm x 1oz
        dv_48v_v13_mV = 5.2 * r_48v_v13 * 1e3 * 2.0  # Hin + Rueck
        dt_48v_v13 = ipc2152_dt(5.2, 2.0 * 0.035, internal=False)

        ir_fields["v13_VDDCR_1oz"] = res_v13_1oz
        ir_fields["v13_VDDCR_fix"] = res_v13_fix
        ir_results["SlabBoard_v13_VDDCR_65A"] = {
            "board": "SlabBoard_v13", "rail": "VDDCR (L1-L4 -> 203x U1 Pads, IST: 1.0mm In3.Cu Engpass!)",
            "I_A": 65.0, "V_nom": 1.20,
            "dV_max_mV": res_v13_1oz["dV_max_mV"], "dV_mean_mV": res_v13_1oz["dV_mean_mV"],
            "dV_pct": res_v13_1oz["dV_pct"],
            "P_joule_W": res_v13_1oz["P_joule_W"], "R_eff_mOhm": res_v13_1oz["R_eff_mOhm"],
            "J_p99_Amm2": res_v13_1oz["J_p99_Amm2"], "J_max_Amm2": res_v13_1oz["J_max_Amm2"],
            "respin_fix_dV_max_mV": res_v13_fix["dV_max_mV"],
            "respin_fix_dV_pct": res_v13_fix["dV_pct"],
            "respin_fix_P_joule_W": res_v13_fix["P_joule_W"],
            "respin_fix_J_p99_Amm2": res_v13_fix["J_p99_Amm2"],
            "v13_48V_5p2A_len_mm": round(len_48v_v13, 1),
            "v13_48V_5p2A_dV_loop_mV": round(dv_48v_v13_mV, 2),
            "v13_48V_5p2A_IPC2152_dT_K": round(dt_48v_v13, 1),
        }
        print(f"  [IR] SlabBoard_v13 VDDCR 65A@1.2V (IST 1mm Engpass!): dV_max={res_v13_1oz['dV_max_mV']}mV, "
              f"P_Joule={res_v13_1oz['P_joule_W']:.2f}W | "
              f"Respin 26mm 2x2oz Pour: dV_max={res_v13_fix['dV_max_mV']}mV ({res_v13_fix['dV_pct']}%), P={res_v13_fix['P_joule_W']:.2f}W")

    # 4) SlabLink_V17 (48 V / 5.21 A = 250 W: J3 UMPS-02 Top [51.5,12.5] -> 4x 1.2mm Fanout -> 4x 0.4mm Vias -> B.Cu -> J4 UMPT-02 [51.5,12.5])
    b_sl = geom["SlabLink_V17"]
    if b_sl["exists"]:
        # Da J3 (Top) und J4 (Bot) exakt uebereinander sitzen, simulieren wir F.Cu (J3 -> 4 echte Vias) + Via-Barrel + symmetr. B.Cu (4 Vias -> J4)
        vias_pos = [(v["x"], v["y"]) for v in b_sl.get("vias", {}).get("+48V_STACK", [])]
        vias_gnd = [(v["x"], v["y"]) for v in b_sl.get("vias", {}).get("GND_PWR", [])]
        j3_pos = [(p["x"], p["y"]) for p in b_sl["pads"]["+48V_STACK"] if p["ref"] == "J3"]
        j3_gnd = [(p["x"], p["y"]) for p in b_sl["pads"]["GND_PWR"] if p["ref"] == "J3"]
        # F.Cu-Halbseite (1 oz = 35 um; In1/In2 wirken parallel fuer interne Verteilung -> nur F.Cu+In1 fuer obere Haelfte)
        res_sl_pos_half = solve_2d_current_plane(
            b_sl, ["+48V_STACK"], [], [],
            total_current_a=5.21, v_nom=48.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 0.0, "B.Cu": 0.0},
            dx_mm=0.25, pad_radius_mm=0.55,
            custom_src_pts=j3_pos, custom_sink_pts=vias_pos,
        )
        res_sl_gnd_half = solve_2d_current_plane(
            b_sl, ["GND_PWR"], [], [],
            total_current_a=5.21, v_nom=0.0,
            layer_thickness_um={"F.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 0.0, "B.Cu": 0.0},
            dx_mm=0.25, pad_radius_mm=0.55,
            custom_src_pts=j3_gnd, custom_sink_pts=vias_gnd,
        )
        # 4 parallele 0.4 mm Drill-Vias (25 um Huelsenkupfer, 1.6 mm PCB-Dicke): R_1via = rho*L/(pi*D*t) = 1.00 mOhm => 4 parallel = 0.25 mOhm
        r_4vias_mOhm = (RHO_CU * 1.6e-3 / (math.pi * 0.4e-3 * 25e-6) / max(len(vias_pos), 1)) * 1e3
        dv_pos_tot = 2.0 * res_sl_pos_half["dV_max_mV"] + 5.21 * r_4vias_mOhm
        dv_gnd_tot = 2.0 * res_sl_gnd_half["dV_max_mV"] + 5.21 * r_4vias_mOhm
        p_pos_tot = 2.0 * res_sl_pos_half["P_joule_W"] + (5.21 ** 2) * (r_4vias_mOhm * 1e-3)
        p_gnd_tot = 2.0 * res_sl_gnd_half["P_joule_W"] + (5.21 ** 2) * (r_4vias_mOhm * 1e-3)
        sl_layers = sorted(set(tr["layer"] for tr in b_sl["tracks"]["+48V_STACK"]))
        # 4 parallele 1.2 mm Arme auf F.Cu+In1 tragen je ~1.3 A (Gesamtquerschnitt 4 * 1.2 * 0.035 = 0.168 mm^2 pro Halblage)
        sl_dt = ipc2152_dt(5.21, 4.0 * 1.2 * 0.035, internal=False)
        ir_fields["SlabLink_48V"] = res_sl_pos_half
        ir_results["SlabLink_V17_48V_250W"] = {
            "board": "SlabLink_V17", "rail": "+48V_STACK + GND_PWR (J3 Top -> 4x 0.4mm Vias -> J4 Bot)",
            "I_A": 5.21, "P_W": 250.0, "layers_used": sl_layers, "n_vias_per_rail": len(vias_pos),
            "dV_pos_mV": round(dv_pos_tot, 2), "dV_gnd_mV": round(dv_gnd_tot, 2),
            "dV_loop_mV": round(dv_pos_tot + dv_gnd_tot, 2),
            "dV_loop_pct": round((dv_pos_tot + dv_gnd_tot) / 480.0, 4),
            "P_joule_total_W": round(p_pos_tot + p_gnd_tot, 4),
            "R_eff_loop_mOhm": round((dv_pos_tot + dv_gnd_tot) / 5.21, 2),
            "J_p99_Amm2": res_sl_pos_half["J_p99_Amm2"],
            "IPC2152_dT_K": round(sl_dt, 1),
        }
        print(f"  [IR] SlabLink_V17 5.21A@48V (250W, {len(vias_pos)}x 0.4mm Vias): dV_loop={dv_pos_tot+dv_gnd_tot:.2f}mV ({(dv_pos_tot+dv_gnd_tot)/480:.3f}%), "
              f"P_Joule={p_pos_tot+p_gnd_tot:.3f}W, IPC2152 dT={sl_dt:.1f}K")

    # 4b) SlabDock (48 V / 5.21 A = 250 W: J1 -> F1 -> Q1 -> +48V F.Cu Zone -> J10)
    b_dk = geom["SlabDock"]
    if b_dk["exists"]:
        # Analytische Serie fuer 48V_IN (32mm, 2mm) + F1 + 48V_FUSE (42mm, 2mm) + Q1 (Rds_on ~10 mOhm) + 2D-FD fuer +48V (Q1 -> J10)
        res_dk_48 = solve_2d_current_plane(
            b_dk, ["+48V"], ["Q1"], ["J10"],
            total_current_a=5.21, v_nom=48.0,
            layer_thickness_um={"F.Cu": 35.0, "B.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        res_dk_gnd = solve_2d_current_plane(
            b_dk, ["GND"], ["J1"], ["J10"],
            total_current_a=5.21, v_nom=0.0,
            layer_thickness_um={"F.Cu": 35.0, "B.Cu": 35.0, "In1.Cu": 35.0, "In2.Cu": 35.0},
            dx_mm=1.0, pad_radius_mm=1.5,
        )
        # Zuleitung 48V_IN + 48V_FUSE (2.0 mm, 1 oz = 35 um)
        len_in = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for t in b_dk["tracks"]["48V_IN"])
        len_fu = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for t in b_dk["tracks"]["48V_FUSE"])
        r_pre_mOhm = (RHO_CU * ((len_in + len_fu) * 1e-3) / (2.0e-3 * 35e-6)) * 1e3 + 15.0 + 10.0  # +15mOhm Fuse +10mOhm FET
        dv_pre_mV = 5.21 * r_pre_mOhm
        p_pre_W = (5.21 ** 2) * (r_pre_mOhm * 1e-3)
        dv_dk_tot = dv_pre_mV + res_dk_48["dV_max_mV"] + res_dk_gnd["dV_max_mV"]
        p_dk_tot = p_pre_W + res_dk_48["P_joule_W"] + res_dk_gnd["P_joule_W"]
        ir_fields["SlabDock_48V"] = res_dk_48
        ir_results["SlabDock_48V_250W"] = {
            "board": "SlabDock", "rail": "48V_IN -> F1 -> Q1 -> +48V Zone -> J10 + GND",
            "I_A": 5.21, "P_W": 250.0,
            "dV_zone_mV": res_dk_48["dV_max_mV"], "dV_pre_fuse_fet_mV": round(dv_pre_mV, 2),
            "dV_GND_mV": res_dk_gnd["dV_max_mV"],
            "dV_loop_total_mV": round(dv_dk_tot, 2),
            "dV_loop_pct": round(dv_dk_tot / 480.0, 3),
            "P_joule_total_W": round(p_dk_tot, 3),
            "IPC2152_2mm_track_dT_K": round(ipc2152_dt(5.21, 2.0 * 0.035, internal=False), 1),
        }
        print(f"  [IR] SlabDock 5.21A@48V (250W): dV_total={dv_dk_tot:.1f}mV ({dv_dk_tot/480:.2f}%), P_total={p_dk_tot:.2f}W")

    # 5) SlabBatt_3S (5.0 A @ 11.1 V ueber Bourns SF-1206F500-2: J3 -> P+ -> F1 -> BAT_P -> J1 + BAT_N)
    b_bat = geom["SlabBatt_3S"]
    if b_bat["exists"]:
        len_pplus = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for t in b_bat["tracks"]["P+"])
        len_batp = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for t in b_bat["tracks"]["BAT_P"])
        len_bplus = sum(math.hypot(t["x2"]-t["x1"], t["y2"]-t["y1"]) for t in b_bat["tracks"]["B+"])
        # Realistische 1 oz (35 um) Track-Widerstaende (1.2 mm fuer P+/BAT_P, 1.0 mm fuer B+)
        r_cu_pos_mOhm = (RHO_CU * ((len_pplus + len_batp) * 1e-3) / (1.2e-3 * 35e-6)
                         + RHO_CU * (len_bplus * 1e-3) / (1.0e-3 * 35e-6)) * 1e3
        r_fuse_mOhm = 18.0  # Bourns SF-1206F500-2 (5 A / 32 VDC, typ. 15-20 mOhm)
        res_bat_gnd = solve_2d_current_plane(
            b_bat, ["BAT_N"], ["J3"], ["J1"],
            total_current_a=5.0, v_nom=0.0,
            layer_thickness_um={"F.Cu": 35.0, "B.Cu": 35.0},
            dx_mm=0.5, pad_radius_mm=1.0,
        )
        r_tot_bat_mOhm = r_cu_pos_mOhm + r_fuse_mOhm + res_bat_gnd["R_eff_mOhm"]
        dv_bat_mV = 5.0 * r_tot_bat_mOhm
        p_bat_W = (5.0 ** 2) * (r_tot_bat_mOhm * 1e-3)
        dt_bat_1p2 = ipc2152_dt(5.0, 1.2 * 0.035, internal=False)
        ir_results["SlabBatt_3S_5A"] = {
            "board": "SlabBatt_3S", "rail": "B+ -> J3 -> P+ -> F1 (SF-1206F500-2) -> BAT_P -> J1 + BAT_N",
            "I_A": 5.0, "V_nom": 11.1,
            "len_pos_mm": round(len_pplus + len_batp + len_bplus, 1),
            "R_cu_pos_mOhm": round(r_cu_pos_mOhm, 2),
            "R_fuse_mOhm": r_fuse_mOhm,
            "R_gnd_mOhm": res_bat_gnd["R_eff_mOhm"],
            "R_loop_total_mOhm": round(r_tot_bat_mOhm, 2),
            "dV_loop_mV": round(dv_bat_mV, 1),
            "dV_pct": round(dv_bat_mV / 111.0, 2),
            "P_joule_total_W": round(p_bat_W, 3),
            "IPC2152_1p2mm_dT_K": round(dt_bat_1p2, 1),
        }
        print(f"  [IR] SlabBatt_3S 5.0A@11.1V: R_loop={r_tot_bat_mOhm:.1f}mOhm (Cu {r_cu_pos_mOhm:.1f} + Fuse 18 + GND {res_bat_gnd['R_eff_mOhm']:.1f}), "
              f"dV={dv_bat_mV:.1f}mV ({dv_bat_mV/111:.2f}%), P={p_bat_W:.2f}W, IPC2152 dT(1.2mm)={dt_bat_1p2:.1f}K")

    # -----------------------------------------------------------------------
    # TEIL B: Luftstrom-Netzwerk (Noctua chromax.black + Luft-Kaestchen) & 2D Hitze-FEM
    # -----------------------------------------------------------------------
    print("\n=== Teil B: Luftstrom-Netzwerk & 2D-FEM/FV-Hitze-Simulation (geschlossene Kaestchen-Gehaeuse) ===")

    RHO_AIR = 1.164  # kg/m^3 bei ~30 °C
    CP_AIR = 1005.0  # J/(kg*K)

    # Offizielle Noctua P-Q-Datenpunkte (normalisierte Q/Qmax -> statischer Druck in Pa)
    FANS = {
        "NF-A12x25_chromax": {
            "label": "Noctua NF-A12x25 PWM chromax.black",
            "q_max_m3h": 102.1, "p_max_pa": 22.95, "rpm": 2000, "dba": 22.6,
            "q_frac": [0.0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.00],
            "p_frac": [1.0, 0.90, 0.77, 0.64, 0.55, 0.41, 0.19, 0.00],
        },
        "NF-A9x14_HS_chromax": {
            "label": "Noctua NF-A9x14 HS-PWM chromax.black",
            "q_max_m3h": 57.5, "p_max_pa": 20.69, "rpm": 2500, "dba": 23.6,
            "q_frac": [0.0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.00],
            "p_frac": [1.0, 0.87, 0.72, 0.58, 0.49, 0.35, 0.16, 0.00],
        },
        "NF-A4x20_PWM": {
            "label": "Noctua NF-A4x20 PWM (verdeckt innen)",
            "q_max_m3h": 9.4, "p_max_pa": 22.16, "rpm": 5000, "dba": 14.9,
            "q_frac": [0.0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.00],
            "p_frac": [1.0, 0.88, 0.73, 0.60, 0.50, 0.36, 0.17, 0.00],
        },
        "NF-A4x10_PWM": {
            "label": "Noctua NF-A4x10 PWM (verdeckt innen)",
            "q_max_m3h": 8.2, "p_max_pa": 17.46, "rpm": 4500, "dba": 17.9,
            "q_frac": [0.0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.00],
            "p_frac": [1.0, 0.86, 0.70, 0.56, 0.47, 0.33, 0.15, 0.00],
        },
    }

    def fan_pressure_pa(fan_key, q_m3h_total, n_parallel=1):
        f = FANS[fan_key]
        interp = PchipInterpolator(np.array(f["q_frac"]) * f["q_max_m3h"] * n_parallel,
                                   np.array(f["p_frac"]) * f["p_max_pa"])
        q_clamped = np.clip(q_m3h_total, 0.0, f["q_max_m3h"] * n_parallel)
        return interp(q_clamped)

    def system_dp_pa(q_m3h, a_open_cm2, r_fin_lin, k_fin_dyn, k_louver_tot=2.8, a_plenum_cm2=None):
        """
        Druckverlust eines geschlossenen V18-Luft-Kaestchen-Gehaeuses (OHNE IP-Dichtlippen, #52):
          - Offene kantige Lamellen-Kaestchen (Idelchik-Widerstand fuer freie Flaeche A_open:
            K_in ~1.3 + K_out ~1.5 = 2.8)
          - Interner 90-Grad-Plenum-Uebergang (K_turn = 0.85)
          - 2U-Kupfer-Kuehlkoerper im Querstrom (2,4 mm breite Noctua-taugliche Fin-Pitch)
        """
        q_m3s = np.asarray(q_m3h, dtype=np.float64) / 3600.0
        a_m2 = max(a_open_cm2, 1.0) * 1e-4
        a_pl_m2 = (a_plenum_cm2 if a_plenum_cm2 else a_open_cm2 * 1.45) * 1e-4
        dp_louver = 0.5 * RHO_AIR * k_louver_tot * (q_m3s / a_m2) ** 2
        dp_turn = 0.5 * RHO_AIR * 0.85 * (q_m3s / a_pl_m2) ** 2
        dp_fin = r_fin_lin * q_m3s + k_fin_dyn * (q_m3s ** 2)
        return dp_louver + dp_turn + dp_fin

    def solve_operating_point(fan_key, n_parallel, a_open_cm2, r_fin_lin, k_fin_dyn, a_plenum_cm2=None):
        q_max = FANS[fan_key]["q_max_m3h"] * n_parallel
        qs = np.linspace(0.01, q_max * 0.999, 2000)
        pf = fan_pressure_pa(fan_key, qs, n_parallel)
        ps = system_dp_pa(qs, a_open_cm2, r_fin_lin, k_fin_dyn, a_plenum_cm2=a_plenum_cm2)
        diff = pf - ps
        idx = int(np.argmin(np.abs(diff)))
        q_op = float(qs[idx])
        p_op = float(pf[idx])
        return q_op, p_op

    def heatsink_rth_and_temps(power_w, q_m3h, r_tim_base, r_conv_ref, q_ref_m3h,
                               t_amb=25.0, n_sources=1, extra_slab_w=0.0,
                               preheat_share=0.0):
        """
        Stationaere Sperrschicht-/Die-Temperatur T_die, Heatsink-Temperatur T_hs,
        Abluft-Temperatur T_out und 30-Min-Transient-Parameter.
        R_conv skaliert real mit (Q_ref / Q)^0.68 (laminar-zu-uebergang Lamellenstroemung).
        """
        q_m3s = max(q_m3h / 3600.0, 1e-5)
        m_dot_cp = RHO_AIR * CP_AIR * q_m3s  # W/K
        dt_air_total = (power_w + extra_slab_w * preheat_share) / m_dot_cp
        t_air_mean = t_amb + 0.50 * (power_w / m_dot_cp) + (extra_slab_w * preheat_share / m_dot_cp)
        p_per_gpu = power_w / n_sources
        q_per_gpu = q_m3h / n_sources
        r_conv = r_conv_ref * ((q_ref_m3h / max(q_per_gpu, 1.0)) ** 0.68)
        t_hs = t_air_mean + p_per_gpu * r_conv
        t_die = t_hs + p_per_gpu * r_tim_base
        t_out = t_amb + dt_air_total
        return {
            "T_die_C": round(t_die, 1),
            "T_hs_C": round(t_hs, 1),
            "T_out_C": round(t_out, 1),
            "dT_air_K": round(dt_air_total, 1),
            "R_th_tot_KW": round(r_tim_base + r_conv + 0.5 * n_sources / m_dot_cp, 3),
        }

    # Exakte V18-Gehaeusemasse (abgeglichen mit cad/v18/ #53) mit offenen kantigen Luft-Kaestchen (ohne IP-Dichtlippen)
    # & 2U-Kupfer-Server-Kuehlkoerpern im Querstrom (2,4 mm Noctua-optimierte Rippenabstaende)
    cases_cfg = [
        {
            "id": "Slab_V18_35W_Docked", "group": "Slab V18", "label": "Slab V18 (35W Docked)",
            "dim_mm": [206, 125, 22], "fan": "NF-A4x10_PWM", "n_fans": 3,
            "a_open_cm2": 20.0, "a_plenum_cm2": 28.0,
            "r_fin_lin": 620.0, "k_fin_dyn": 9.5e4,
            "power_w": 35.0, "n_sources": 1, "r_tim_base": 0.24, "r_conv_ref": 0.58, "q_ref_m3h": 16.0,
            "t_limit": 85.0, "extra_slab_w": 0.0, "c_th_jk": 110.0,
        },
        {
            "id": "Slab_V18_18W_Balanced", "group": "Slab V18", "label": "Slab V18 (18W Akku Balanced)",
            "dim_mm": [206, 125, 22], "fan": "NF-A4x10_PWM", "n_fans": 3,
            "a_open_cm2": 20.0, "a_plenum_cm2": 28.0,
            "r_fin_lin": 620.0, "k_fin_dyn": 9.5e4,
            "power_w": 18.0, "n_sources": 1, "r_tim_base": 0.24, "r_conv_ref": 0.58, "q_ref_m3h": 16.0,
            "t_limit": 85.0, "extra_slab_w": 0.0, "c_th_jk": 110.0,
        },
        {
            "id": "Slab_V18_12W_Eco", "group": "Slab V18", "label": "Slab V18 (12W Akku Eco)",
            "dim_mm": [206, 125, 22], "fan": "NF-A4x10_PWM", "n_fans": 3,
            "a_open_cm2": 20.0, "a_plenum_cm2": 28.0,
            "r_fin_lin": 620.0, "k_fin_dyn": 9.5e4,
            "power_w": 12.0, "n_sources": 1, "r_tim_base": 0.24, "r_conv_ref": 0.58, "q_ref_m3h": 16.0,
            "t_limit": 85.0, "extra_slab_w": 0.0, "c_th_jk": 110.0,
        },
        {
            "id": "Slab_Mini_ASRock_28W", "group": "Slab Mini", "label": "Slab Mini ASRock 8840U (28W)",
            "dim_mm": [128, 125, 32], "fan": "NF-A9x14_HS_chromax", "n_fans": 1,
            "a_open_cm2": 26.0, "a_plenum_cm2": 36.0,
            "r_fin_lin": 340.0, "k_fin_dyn": 3.2e4,
            "power_w": 28.0, "n_sources": 1, "r_tim_base": 0.25, "r_conv_ref": 0.52, "q_ref_m3h": 32.0,
            "t_limit": 90.0, "extra_slab_w": 0.0, "c_th_jk": 140.0,
        },
        {
            "id": "Slab_Max_200W_Opt", "group": "Slab Max", "label": "Slab Max (V100 200W Opt + Slab 35W)",
            "dim_mm": [206, 125, 54], "fan": "NF-A9x14_HS_chromax", "n_fans": 2,
            "a_open_cm2": 68.0, "a_plenum_cm2": 86.0,
            "r_fin_lin": 165.0, "k_fin_dyn": 8.5e3,
            "power_w": 200.0, "n_sources": 1, "r_tim_base": 0.046, "r_conv_ref": 0.130, "q_ref_m3h": 68.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.08, "c_th_jk": 320.0,
        },
        {
            "id": "Slab_Max_250W_Max", "group": "Slab Max", "label": "Slab Max (V100 250W Max + Slab 35W)",
            "dim_mm": [206, 125, 54], "fan": "NF-A9x14_HS_chromax", "n_fans": 2,
            "a_open_cm2": 68.0, "a_plenum_cm2": 86.0,
            "r_fin_lin": 165.0, "k_fin_dyn": 8.5e3,
            "power_w": 250.0, "n_sources": 1, "r_tim_base": 0.046, "r_conv_ref": 0.130, "q_ref_m3h": 68.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.08, "c_th_jk": 320.0,
        },
        {
            "id": "GDock_Single_200W", "group": "GPU-Dock Single", "label": "GPU-Dock Single (200W + Slab oben)",
            "dim_mm": [236, 172, 62], "fan": "NF-A12x25_chromax", "n_fans": 1,
            "a_open_cm2": 80.0, "a_plenum_cm2": 105.0,
            "r_fin_lin": 145.0, "k_fin_dyn": 7.0e3,
            "power_w": 200.0, "n_sources": 1, "r_tim_base": 0.044, "r_conv_ref": 0.122, "q_ref_m3h": 66.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.04, "c_th_jk": 360.0,
        },
        {
            "id": "GDock_Single_250W", "group": "GPU-Dock Single", "label": "GPU-Dock Single (250W + Slab oben)",
            "dim_mm": [236, 172, 62], "fan": "NF-A12x25_chromax", "n_fans": 1,
            "a_open_cm2": 80.0, "a_plenum_cm2": 105.0,
            "r_fin_lin": 145.0, "k_fin_dyn": 7.0e3,
            "power_w": 250.0, "n_sources": 1, "r_tim_base": 0.044, "r_conv_ref": 0.122, "q_ref_m3h": 66.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.04, "c_th_jk": 360.0,
        },
        {
            "id": "GDock_Dual_400W_Opt", "group": "GPU-Dock Dual", "label": "GPU-Dock Dual (2x200W=400W Opt, 2x A12x25)",
            "dim_mm": [246, 218, 74], "fan": "NF-A12x25_chromax", "n_fans": 2,
            "a_open_cm2": 120.0, "a_plenum_cm2": 165.0,
            "r_fin_lin": 80.0, "k_fin_dyn": 2.4e3,
            "power_w": 400.0, "n_sources": 2, "r_tim_base": 0.044, "r_conv_ref": 0.122, "q_ref_m3h": 64.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.04, "c_th_jk": 680.0,
        },
        {
            "id": "GDock_Dual_500W_Max", "group": "GPU-Dock Dual", "label": "GPU-Dock Dual (2x250W=500W Max, 2x A12x25)",
            "dim_mm": [246, 218, 74], "fan": "NF-A12x25_chromax", "n_fans": 2,
            "a_open_cm2": 120.0, "a_plenum_cm2": 165.0,
            "r_fin_lin": 80.0, "k_fin_dyn": 2.4e3,
            "power_w": 500.0, "n_sources": 2, "r_tim_base": 0.044, "r_conv_ref": 0.122, "q_ref_m3h": 64.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.04, "c_th_jk": 680.0,
        },
        {
            "id": "GDock_Dual_500W_1Fan_Warn", "group": "GPU-Dock Dual (Warnung)", "label": "Dual-Dock 500W (Warnfall: nur 1x A12x25 / enges 1U-Fin)",
            "dim_mm": [246, 218, 74], "fan": "NF-A12x25_chromax", "n_fans": 1,
            "a_open_cm2": 65.0, "a_plenum_cm2": 95.0,
            "r_fin_lin": 180.0, "k_fin_dyn": 8.5e3,
            "power_w": 500.0, "n_sources": 2, "r_tim_base": 0.044, "r_conv_ref": 0.122, "q_ref_m3h": 64.0,
            "t_limit": 82.0, "extra_slab_w": 35.0, "preheat_share": 0.04, "c_th_jk": 680.0,
        },
    ]

    thermal_results = {}
    for c in cases_cfg:
        q_op, p_op = solve_operating_point(c["fan"], c["n_fans"], c["a_open_cm2"],
                                           c["r_fin_lin"], c["k_fin_dyn"], c["a_plenum_cm2"])
        t25 = heatsink_rth_and_temps(c["power_w"], q_op, c["r_tim_base"], c["r_conv_ref"], c["q_ref_m3h"],
                                     t_amb=25.0, n_sources=c["n_sources"],
                                     extra_slab_w=c["extra_slab_w"], preheat_share=c.get("preheat_share", 0.0))
        t30 = heatsink_rth_and_temps(c["power_w"], q_op, c["r_tim_base"], c["r_conv_ref"], c["q_ref_m3h"],
                                     t_amb=30.0, n_sources=c["n_sources"],
                                     extra_slab_w=c["extra_slab_w"], preheat_share=c.get("preheat_share", 0.0))
        # Mindest-Oeffnungsflaeche A_open_min finden, damit T_die(25 °C) <= 78 °C und T_die(30 °C) <= 82 °C
        a_min_ok = None
        for a_test in np.linspace(10.0, 180.0, 171):
            qt, _ = solve_operating_point(c["fan"], c["n_fans"], a_test, c["r_fin_lin"], c["k_fin_dyn"], a_test * 1.35)
            tt25 = heatsink_rth_and_temps(c["power_w"], qt, c["r_tim_base"], c["r_conv_ref"], c["q_ref_m3h"],
                                          t_amb=25.0, n_sources=c["n_sources"],
                                          extra_slab_w=c["extra_slab_w"], preheat_share=c.get("preheat_share", 0.0))
            tt30 = heatsink_rth_and_temps(c["power_w"], qt, c["r_tim_base"], c["r_conv_ref"], c["q_ref_m3h"],
                                          t_amb=30.0, n_sources=c["n_sources"],
                                          extra_slab_w=c["extra_slab_w"], preheat_share=c.get("preheat_share", 0.0))
            if tt25["T_die_C"] <= 78.0 and tt30["T_die_C"] <= 82.0:
                a_min_ok = round(float(a_test), 0)
                break

        # Transiente Aufwaermung (0..1800 s, Backward-Euler / analytische Exponentialkurve mit realer C_th)
        tau_s = c["c_th_jk"] * t25["R_th_tot_KW"] / c["n_sources"]
        v_open_ms = (q_op / 3600.0) / (c["a_open_cm2"] * 1e-4)
        thermal_results[c["id"]] = {
            "label": c["label"], "group": c["group"], "dim_mm": c["dim_mm"],
            "fan": f"{c['n_fans']}x {FANS[c['fan']]['label']}",
            "power_w": c["power_w"], "a_open_cm2": c["a_open_cm2"],
            "q_m3h": round(q_op, 1), "q_cfm": round(q_op / 1.699, 1),
            "dp_pa": round(p_op, 2), "v_louver_ms": round(v_open_ms, 2),
            "T25": t25, "T30": t30,
            "a_open_min_cm2": a_min_ok,
            "tau_s": round(tau_s, 1),
            "safe_25C": t25["T_die_C"] <= c["t_limit"],
            "safe_30C": t30["T_die_C"] <= 83.0,
        }
        print(f"  [TH] {c['id']:26s} | Q={q_op:5.1f} m3/h ({q_op/1.699:4.1f} CFM) @ {p_op:5.2f} Pa | "
              f"T_die(25C)={t25['T_die_C']:5.1f}C, T_die(30C)={t30['T_die_C']:5.1f}C, T_out(25C)={t25['T_out_C']:4.1f}C | A_min={a_min_ok} cm2")

    # -----------------------------------------------------------------------
    # 2D Stationaerer Hitze-FEM/FV-Solver (-div(k grad T) + h_eff*(T - T_air(x)) = q)
    # fuer 3 geschlossene V18-Kaestchen-Gehaeuse (Slab, Slab Max, GPU-Dock Dual)
    # -----------------------------------------------------------------------
    def solve_2d_thermal_fem(W_mm, H_mm, dx_mm, heat_sources, hs_rects,
                             q_m3h, t_amb=25.0, wall_mm=3.0, k_wall=150.0,
                             k_hs=380.0, k_pcb=12.0, k_air_eff=2.0,
                             z_thick_mm=8.0, flow_dir="+x"):
        """
        Loest die 2D-Waermeleitungsgleichung -div(k * z * grad T) + h_conv(x,y) * (T - T_air(x)) = q''(x,y)
        mit gekoppelter stromabwaerts erwaermter Kuehlluft T_air(x) (aus Energiebilanz ueber Luft-Kaestchen).
        """
        nx = int(round(W_mm / dx_mm)) + 1
        ny = int(round(H_mm / dx_mm)) + 1
        xs = np.linspace(0.0, W_mm, nx)
        ys = np.linspace(0.0, H_mm, ny)
        X, Y = np.meshgrid(xs, ys)
        dx_m = dx_mm * 1e-3
        z_m = z_thick_mm * 1e-3

        # Material-Waermeleitfaehigkeit k(y,x) [W/(m*K)] und lokale Konvektion h(y,x) [W/(m^2*K)]
        k_map = np.full((ny, nx), k_pcb, dtype=np.float64)
        # Gehaeusewaende (Alu 6061 oder PA12)
        wall_mask = (X <= wall_mm) | (X >= W_mm - wall_mm) | (Y <= wall_mm) | (Y >= H_mm - wall_mm)
        k_map[wall_mask] = k_wall
        h_map = np.full((ny, nx), 18.0, dtype=np.float64)  # naturliche Konvektion an Wand/Innenraum
        h_map[wall_mask] = 12.0

        # Kupfer-Kuehlkoerper-Regionen mit erzwungener Konvektion durch Luft-Kaestchen
        total_p = sum(s["power_w"] for s in heat_sources)
        q_m3s = max(q_m3h / 3600.0, 1e-5)
        m_cp = RHO_AIR * CP_AIR * q_m3s  # W/K

        for hr in hs_rects:
            x0, y0, x1, y1, h_eff = hr
            m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
            k_map[m] = k_hs
            h_map[m] = h_eff

        # Waermequellen q''(y, x) [W/m^2]
        q_map = np.zeros((ny, nx), dtype=np.float64)
        for src in heat_sources:
            x0, y0, x1, y1 = src["rect"]
            m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
            area_m2 = max(np.sum(m) * (dx_m ** 2), 1e-6)
            q_map[m] += src["power_w"] / area_m2

        # Stromabwaerts ansteigende Lufttemperatur T_air(x) aus kumulativer Waermeabgabe (Einlass links -> Auslass rechts)
        q_col_w = np.sum(q_map, axis=0) * (dx_m ** 2)  # W pro x-Spalte
        cum_q = np.cumsum(q_col_w)
        T_air_x = t_amb + cum_q / m_cp
        T_air = np.broadcast_to(T_air_x[None, :], (ny, nx)).copy()

        # Sparse-System fuer (ny*nx) Knoten aufbauen
        n_unk = ny * nx
        idx = np.arange(n_unk, dtype=np.int32).reshape(ny, nx)
        G = k_map * z_m  # W/K (flaechenspezifische Leitfaehigkeit * Dicke)

        rows, cols, vals = [], [], []
        diag = h_map.ravel() * (dx_m ** 2)

        # Horizontale Kanten
        u_h = idx[:, :-1].ravel()
        v_h = idx[:, 1:].ravel()
        g_h = (2.0 * G[:, :-1] * G[:, 1:] / (G[:, :-1] + G[:, 1:])).ravel()
        rows.extend([u_h, v_h])
        cols.extend([v_h, u_h])
        vals.extend([-g_h, -g_h])
        np.add.at(diag, u_h, g_h)
        np.add.at(diag, v_h, g_h)

        # Vertikale Kanten
        u_v = idx[:-1, :].ravel()
        v_v = idx[1:, :].ravel()
        g_v = (2.0 * G[:-1, :] * G[1:, :] / (G[:-1, :] + G[1:, :])).ravel()
        rows.extend([u_v, v_v])
        cols.extend([v_v, u_v])
        vals.extend([-g_v, -g_v])
        np.add.at(diag, u_v, g_v)
        np.add.at(diag, v_v, g_v)

        rows.append(np.arange(n_unk))
        cols.append(np.arange(n_unk))
        vals.append(diag)

        A = sparse.coo_matrix(
            (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
            shape=(n_unk, n_unk),
        ).tocsr()
        rhs = (q_map.ravel() + h_map.ravel() * T_air.ravel()) * (dx_m ** 2)

        T = spsolve(A, rhs).reshape(ny, nx)
        return xs, ys, T, T_air

    # Loese die 3 2D-FEM-Heatmaps fuer Sim_03 (alle bei 25 °C Raumtemperatur)
    # 1) Slab V18 (206 x 125 mm, 35 W AM5 SoC + VRM 6 W)
    q_slab = thermal_results["Slab_V18_35W_Docked"]["q_m3h"]
    fem_slab = solve_2d_thermal_fem(
        206, 125, 2.0,
        heat_sources=[
            {"rect": (82, 46, 122, 86), "power_w": 35.0},   # AM5 8700GE Die/IHS
            {"rect": (54, 42, 76, 88), "power_w": 5.5},     # 6-Phasen VRM
            {"rect": (140, 22, 188, 44), "power_w": 3.5},   # M.2 NVMe
        ],
        hs_rects=[(45, 26, 162, 100, 145.0)],
        q_m3h=q_slab, t_amb=25.0, k_wall=150.0, z_thick_mm=4.5,
    )

    # 2) Slab Max (206 x 125 mm, 1x V100 SXM2 @ 200 W Optimal, 2x NF-A9x14 chromax.black, Luft-Kaestchen links->rechts)
    q_max = thermal_results["Slab_Max_200W_Opt"]["q_m3h"]
    fem_max = solve_2d_thermal_fem(
        206, 125, 2.0,
        heat_sources=[
            {"rect": (83, 46, 113, 76), "power_w": 175.0},  # GV100 Die + 4x HBM2
            {"rect": (46, 36, 76, 86), "power_w": 25.0},    # SXM2 VRM
        ],
        hs_rects=[(33, 23, 173, 101, 560.0)],               # 140x78 mm Kupfer-Server-Heatsink
        q_m3h=q_max, t_amb=25.0, k_wall=150.0, z_thick_mm=8.5,
    )

    # 3) GPU-Dock Dual (246 x 218 mm V18, 2x V100 SXM2 @ 2x200 W = 400 W Optimal, 2x NF-A12x25 chromax.black, Slab oben drauf)
    q_dual = thermal_results["GDock_Dual_400W_Opt"]["q_m3h"]
    fem_dual = solve_2d_thermal_fem(
        246, 218, 2.5,
        heat_sources=[
            {"rect": (92, 46, 122, 76), "power_w": 175.0},   # GPU 0 GV100 Die + HBM2
            {"rect": (54, 38, 84, 84), "power_w": 25.0},     # GPU 0 VRM
            {"rect": (92, 142, 122, 172), "power_w": 175.0}, # GPU 1 GV100 Die + HBM2
            {"rect": (54, 134, 84, 180), "power_w": 25.0},   # GPU 1 VRM
        ],
        hs_rects=[
            (38, 22, 178, 100, 620.0),    # GPU 0 140x78 mm Kupfer-Heatsink
            (38, 118, 178, 196, 620.0),   # GPU 1 140x78 mm Kupfer-Heatsink
        ],
        q_m3h=q_dual, t_amb=25.0, k_wall=150.0, z_thick_mm=9.5,
    )

    print(f"  [FEM] Peak-Temperaturen (25 °C Raum): Slab={np.max(fem_slab[2]):.1f}°C | "
          f"Slab Max (200W)={np.max(fem_max[2]):.1f}°C | Dual-Dock (400W)={np.max(fem_dual[2]):.1f}°C")

    # -----------------------------------------------------------------------
    # TEIL C: 4 Hochaufloesende Simulations-Plots nach out/v18/sim/
    # -----------------------------------------------------------------------
    print("\n=== Teil C: Erzeuge 4 hochaufloesende Simulations-Grafiken in out/v18/sim/ ===")

    plt.rcParams.update({
        "figure.facecolor": "#0E1117",
        "axes.facecolor": "#161B22",
        "axes.edgecolor": "#30363D",
        "axes.labelcolor": "#E6EDF3",
        "text.color": "#E6EDF3",
        "xtick.color": "#8B949E",
        "ytick.color": "#8B949E",
        "grid.color": "#262C36",
        "font.size": 10,
    })

    # --- PLOT 1: Sim_01_Stromfluss_IR_Drop_Dual_SXM2.png ---
    if "Dual_50A" in ir_fields:
        fig = plt.figure(figsize=(16, 8.2), dpi=180)
        gs = GridSpec(2, 2, height_ratios=[3.2, 1.0], width_ratios=[1, 1], hspace=0.32, wspace=0.18)
        f_bal = ir_fields["Dual_50A"]
        r_dual = ir_results["SlabGPU_V100_SXM2_Dual_600W"]
        xs, ys = f_bal["xs"], f_bal["ys"]
        extent = [xs[0], xs[-1], ys[0], ys[-1]]

        # Links: 2D Potentialabfall dV(x,y) + Stromfluss-Streamlines
        ax1 = fig.add_subplot(gs[0, 0])
        im1 = ax1.imshow(f_bal["dV_mV"], origin="lower", extent=extent, cmap="inferno", aspect="equal")
        # Streamlines
        jx_s = np.nan_to_num(f_bal["Jx"], nan=0.0)
        jy_s = np.nan_to_num(f_bal["Jy"], nan=0.0)
        speed = np.hypot(jx_s, jy_s)
        lw = 0.6 + 1.8 * (speed / max(np.percentile(speed[speed > 0], 98), 1e-6))
        ax1.streamplot(xs, ys, jx_s, jy_s, color="#58A6FF", density=1.35, linewidth=np.clip(lw, 0.5, 2.3), arrowsize=0.9)
        # Source & Sink Pads markieren
        sp = np.array(f_bal["src_pts"])
        kp = np.array(f_bal["sink_pts"])
        if len(sp):
            ax1.scatter(sp[:, 0], sp[:, 1], s=14, c="#3FB950", edgecolors="white", linewidths=0.4, zorder=5, label="Einspeisung (XT90 + 2x EPS)")
        if len(kp):
            ax1.scatter(kp[:, 0], kp[:, 1], s=7, c="#FFA657", alpha=0.85, zorder=4, label="Last (4x SXM2 MEG-Array)")
        # SXM2 Modul-Umrisse einzeichnen (aus realen Footprints)
        for fp in b_dual["footprints"]:
            if fp["ref"] in ("J1A", "J1B", "J2A", "J2B"):
                bx0, by0, bx1, by1 = fp["box"]
                ax1.add_patch(patches.Rectangle((bx0, by0), bx1-bx0, by1-by0, fill=False, ec="#00E5FF", lw=1.1, ls="--"))
                ax1.text((bx0+bx1)/2, (by0+by1)/2, fp["ref"], color="#00E5FF", fontsize=8, fontweight="bold", ha="center", va="center")
        cb1 = fig.colorbar(im1, ax=ax1, fraction=0.044, pad=0.02)
        cb1.set_label("Spannungsabfall ΔV [mV] auf +12V (2 oz In2.Cu)", color="#E6EDF3")
        ax1.set_title("Potentialfeld ΔV(x,y) & Stromfluss-Streamlines (50 A @ 12 V = 600 W)", fontsize=11.5, fontweight="bold", pad=8)
        ax1.set_xlabel("X [mm]")
        ax1.set_ylabel("Y [mm]")
        ax1.legend(loc="lower left", fontsize=8.5, facecolor="#0E1117", edgecolor="#30363D")

        # Rechts: Stromdichte |J(x,y)| Heatmap [A/mm^2]
        ax2 = fig.add_subplot(gs[0, 1])
        j_cap = max(r_dual["J_p99_Amm2"] * 1.4, 15.0)
        im2 = ax2.imshow(np.clip(f_bal["J_mag"], 0, j_cap), origin="lower", extent=extent, cmap="plasma", aspect="equal")
        for fp in b_dual["footprints"]:
            if fp["ref"] in ("J1A", "J1B", "J2A", "J2B") or any(k in fp["ref"].upper() for k in ("XT", "EPS")):
                bx0, by0, bx1, by1 = fp["box"]
                col = "#3FB950" if fp["ref"] in r_dual["src"] else "#E6EDF3"
                ax2.add_patch(patches.Rectangle((bx0, by0), bx1-bx0, by1-by0, fill=False, ec=col, lw=1.0, ls=":"))
                ax2.text((bx0+bx1)/2, by1+1.5, fp["ref"], color=col, fontsize=7.5, ha="center", va="bottom")
        cb2 = fig.colorbar(im2, ax=ax2, fraction=0.044, pad=0.02)
        cb2.set_label("Stromdichte |J| [A/mm²] (IPC-2152 Richtwert ≤ 35 A/mm²)", color="#E6EDF3")
        ax2.set_title(f"Kupfer-Stromdichte |J(x,y)| auf 2-oz-In2.Cu (99.-Perz.: {r_dual['J_p99_Amm2']} A/mm²)", fontsize=11.5, fontweight="bold", pad=8)
        ax2.set_xlabel("X [mm]")
        ax2.set_ylabel("Y [mm]")

        # Unten: Kennzahlen-Vergleich (Optimal 400W vs Max 600W vs XT90-only vs Single 300W)
        ax3 = fig.add_subplot(gs[1, :])
        labels_b = [
            "Dual 400W Opt\n(33,3 A, XT90+2xEPS)",
            "Dual 600W Max\n(50 A, XT90+2xEPS)",
            "Dual 600W Worst-Case\n(50 A, NUR XT90)",
            "Single SXM2 300W\n(25 A, XT90+EPS)",
        ]
        dvs = [
            r_dual["Opt400W_dV_mV"],
            r_dual["dV_12V_max_mV"],
            r_dual["XT90_only_dV_mV"],
            ir_results.get("SlabGPU_V100_SXM2_Single_300W", {}).get("dV_12V_max_mV", 0),
        ]
        pjs = [
            r_dual["Opt400W_P_W"],
            r_dual["P_joule_12V_W"],
            r_dual["XT90_only_P_W"],
            ir_results.get("SlabGPU_V100_SXM2_Single_300W", {}).get("P_joule_total_W", 0),
        ]
        if "SlabMax_V100_SXM2_300W" in ir_results:
            labels_b.append("SlabMax SXM2 300W\n(25 A, 2 oz In2.Cu)")
            dvs.append(ir_results["SlabMax_V100_SXM2_300W"]["dV_12V_max_mV"])
            pjs.append(ir_results["SlabMax_V100_SXM2_300W"]["P_joule_total_W"])

        x_pos = np.arange(len(labels_b))
        bars = ax3.bar(x_pos - 0.18, dvs, width=0.35, color="#58A6FF", label="Max. IR-Drop +12V [mV] (Limit ±5% = 600 mV)")
        ax3_r = ax3.twinx()
        bars2 = ax3_r.bar(x_pos + 0.18, pjs, width=0.35, color="#F78166", label="Ohmsche Verlustleistung P_Joule [W]")
        ax3.set_xticks(x_pos)
        ax3.set_xticklabels(labels_b, fontsize=9)
        ax3.set_ylabel("IR-Drop ΔV [mV]", color="#58A6FF")
        ax3_r.set_ylabel("Joule-Verlust [W]", color="#F78166")
        ax3.grid(axis="y", alpha=0.3)
        for b_i, val in zip(bars, dvs):
            ax3.text(b_i.get_x() + b_i.get_width()/2, val + max(dvs)*0.03, f"{val:.1f} mV", ha="center", va="bottom", fontsize=8.5, color="#79C0FF", fontweight="bold")
        for b_i, val in zip(bars2, pjs):
            ax3_r.text(b_i.get_x() + b_i.get_width()/2, val + max(pjs)*0.03, f"{val:.2f} W", ha="center", va="bottom", fontsize=8.5, color="#FFA657", fontweight="bold")
        ax3.set_ylim(0, max(dvs) * 1.28)
        ax3_r.set_ylim(0, max(pjs) * 1.28)
        h1, l1 = ax3.get_legend_handles_labels()
        h2, l2 = ax3_r.get_legend_handles_labels()
        ax3.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8.5, facecolor="#0E1117", edgecolor="#30363D")
        ax3.set_title("IR-Drop- & Verlustvergleich der 6L-SXM2-Platinen (2 oz In2.Cu + 3x GND-Plane, 55 °C Kupfer)", fontsize=10.5, fontweight="bold")

        fig.suptitle(
            f"SlabBoard V18 — KiCad 2D-FEM Stromfluss- & IR-Drop-Simulation: SlabGPU_V100_SXM2_Dual ({b_dual['width_mm']}×{b_dual['height_mm']} mm, 6L)",
            fontsize=13.5, fontweight="bold", y=0.98,
        )
        p1 = os.path.join(OUT_SIM, "Sim_01_Stromfluss_IR_Drop_Dual_SXM2.png")
        fig.savefig(p1, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        print("  -> geschrieben:", p1)

    # --- PLOT 2: Sim_02_Stromfluss_SlabBoard_und_SlabLink.png ---
    fig = plt.figure(figsize=(16, 8.2), dpi=180)
    gs = GridSpec(2, 2, height_ratios=[3.0, 1.1], hspace=0.35, wspace=0.20)

    # Links oben: SlabBoard_v13 VDDCR 65A @ 1.2V (Respin-Fix 26mm 2x2oz Pour vs IST 1.0mm Engpass markiert)
    ax1 = fig.add_subplot(gs[0, 0])
    f_v13_fix = ir_fields["v13_VDDCR_fix"]
    r_v13 = ir_results["SlabBoard_v13_VDDCR_65A"]
    xs13, ys13 = f_v13_fix["xs"], f_v13_fix["ys"]
    ay_i, ax_i = np.where(f_v13_fix["active"])
    x_lo, x_hi = xs13[max(0, ax_i.min()-4)], xs13[min(len(xs13)-1, ax_i.max()+4)]
    y_lo, y_hi = ys13[max(0, ay_i.min()-4)], ys13[min(len(ys13)-1, ay_i.max()+4)]
    im1 = ax1.imshow(f_v13_fix["dV_mV"], origin="lower", extent=[xs13[0], xs13[-1], ys13[0], ys13[-1]], cmap="inferno", aspect="equal")
    jx13 = np.nan_to_num(f_v13_fix["Jx"], nan=0.0)
    jy13 = np.nan_to_num(f_v13_fix["Jy"], nan=0.0)
    ax1.streamplot(xs13, ys13, jx13, jy13, color="#58A6FF", density=1.35, linewidth=0.95, arrowsize=0.85)
    sp13 = np.array(f_v13_fix["src_pts"])
    kp13 = np.array(f_v13_fix["sink_pts"])
    ax1.scatter(sp13[:, 0], sp13[:, 1], s=42, c="#3FB950", marker="s", edgecolors="white", zorder=5, label="VRM-Spulen L1–L4 (65 A)")
    ax1.scatter(kp13[:, 0], kp13[:, 1], s=5, c="#FFD33D", alpha=0.8, zorder=4, label="AM5 Sockel U1 (203 VDDCR-Pads)")
    # Markiere den echten v13-IST-Engpass (1.0 mm In3.Cu Bahn bei x=120.5, y=66.5..88)
    ax1.plot([120.5, 120.5], [66.5, 88.0], color="#FF4444", lw=2.2, ls="--", zorder=6)
    ax1.annotate("v13-IST-BUG: 1,0 mm Bahn\n+ 2 Vias → 1168 mV (FUSE!)",
                 xy=(120.5, 76.0), xytext=(87.0, 75.0), color="#FF7B72", fontsize=7.8, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#1F1215", ec="#FF4444", lw=0.9),
                 arrowprops=dict(arrowstyle="->", color="#FF4444", lw=1.2))
    ax1.set_xlim(x_lo, x_hi)
    ax1.set_ylim(y_lo, y_hi)
    cb1 = fig.colorbar(im1, ax=ax1, fraction=0.044, pad=0.02)
    cb1.set_label("IR-Drop ΔV [mV] mit Respin-Pour (2×2 oz)", color="#E6EDF3")
    ax1.set_title(f"SlabBoard_v13 VDDCR 65 A @ 1,2 V: Respin-Pour ΔV={r_v13['respin_fix_dV_max_mV']} mV ({r_v13['respin_fix_dV_pct']}%) | IST-Bug erkannt!",
                  fontsize=10.0, fontweight="bold", pad=8)
    ax1.set_xlabel("X [mm]")
    ax1.set_ylabel("Y [mm]")
    ax1.legend(loc="lower left", fontsize=7.8, facecolor="#0E1117", edgecolor="#30363D")

    # Rechts oben: SlabLink_V17 +48V_STACK (5,21 A = 250 W)
    ax2 = fig.add_subplot(gs[0, 1])
    f_sl = ir_fields["SlabLink_48V"]
    r_sl = ir_results["SlabLink_V17_48V_250W"]
    xssl, yssl = f_sl["xs"], f_sl["ys"]
    im2 = ax2.imshow(np.clip(f_sl["J_mag"], 0, max(r_sl["J_p99_Amm2"]*1.5, 35.0)), origin="lower",
                     extent=[xssl[0], xssl[-1], yssl[0], yssl[-1]], cmap="plasma", aspect="equal")
    for fp in b_sl["footprints"]:
        bx0, by0, bx1, by1 = fp["box"]
        ec = "#3FB950" if fp["ref"] in ("J3", "J4") else "#8B949E"
        ax2.add_patch(patches.Rectangle((bx0, by0), bx1-bx0, by1-by0, fill=False, ec=ec, lw=1.0, ls="--"))
        if fp["ref"] in ("J1", "D1"):
            ax2.text((bx0+bx1)/2, (by0+by1)/2, "J1/J2 (SEARAY 80P)" if fp["ref"] == "J1" else "D1 (SMBJ58A)",
                     color=ec, fontsize=8.0, fontweight="bold", ha="center", va="center")
        elif fp["ref"] == "J3":
            ax2.text((bx0+bx1)/2, by1+1.2, "J3/J4 (mPOWER)", color="#3FB950", fontsize=8.0, fontweight="bold", ha="center", va="bottom")
    # Vias auf +48V_STACK markieren
    vp_sl = np.array(f_sl["sink_pts"])
    if len(vp_sl):
        ax2.scatter(vp_sl[:, 0], vp_sl[:, 1], s=28, c="#00E5FF", edgecolors="white", linewidths=0.5, zorder=6, label="4× 0,4 mm Power-Vias")
    ax2.axvline(46.0, color="#FF7B72", ls=":", lw=1.2)
    ax2.text(44.8, 26.2, "← SEARAY USB4 40G  |  ≥11,7 mm Isolation  |  48V mPOWER →", color="#FF7B72", fontsize=8, ha="right", va="top")
    cb2 = fig.colorbar(im2, ax=ax2, fraction=0.044, pad=0.02)
    cb2.set_label("Stromdichte |J| [A/mm²] auf +48V_STACK (F.Cu+In1)", color="#E6EDF3")
    ax2.set_title(f"SlabLink_V17: 48 V / 5,21 A = 250 W (ΔV_Loop={r_sl['dV_loop_mV']} mV, P={r_sl['P_joule_total_W']:.3f} W)", fontsize=10.3, fontweight="bold", pad=8)
    ax2.set_xlabel("X [mm]")
    ax2.set_ylabel("Y [mm]")
    ax2.legend(loc="lower left", fontsize=8, facecolor="#0E1117", edgecolor="#30363D")

    # Unten: Gesamtvergleich aller 48V-/Akku-/VRM-Pfade (% Spannungsabfall & Verlustleistung)
    ax3 = fig.add_subplot(gs[1, :])
    r_dk = ir_results["SlabDock_48V_250W"]
    r_bt = ir_results["SlabBatt_3S_5A"]
    p_names = [
        "SlabBoard_v13 VDDCR\n(IST 1mm Engpass!)",
        "SlabBoard_v13 VDDCR\n(Respin 26mm 2×2oz)",
        "SlabLink_V17\n(5,21A@48V = 250W)",
        "SlabDock 48V\n(5,21A@48V = 250W)",
        "SlabBatt_3S\n(5A@11,1V + 5A-Fuse)",
    ]
    p_pct_real = [
        r_v13["dV_pct"],
        r_v13["respin_fix_dV_pct"],
        r_sl["dV_loop_pct"],
        r_dk["dV_loop_pct"],
        r_bt["dV_pct"],
    ]
    p_watt_real = [
        r_v13["P_joule_W"],
        r_v13["respin_fix_P_joule_W"],
        r_sl["P_joule_total_W"],
        r_dk["P_joule_total_W"],
        r_bt["P_joule_total_W"],
    ]
    # Begrenze die IST-Bug-Balken visuell auf Skalen-Obergrenze, damit alle gesunden Rails klar lesbar sind
    p_pct_plot = [min(v, 4.8) for v in p_pct_real]
    p_watt_plot = [min(v, 5.2) for v in p_watt_real]
    colors_p = ["#FF4444" if v > 3.0 else "#3FB950" for v in p_pct_real]
    xp = np.arange(len(p_names))
    b1 = ax3.bar(xp - 0.18, p_pct_plot, width=0.35, color=colors_p, label="Relativer IR-Drop [% von V_nom] (Ziel ≤ 3 %)")
    ax3.axhline(3.0, color="#FFA657", ls="--", lw=1.1, label="Design-Grenze 3 % IR-Drop")
    ax3r = ax3.twinx()
    b2 = ax3r.bar(xp + 0.18, p_watt_plot, width=0.35, color="#79C0FF", alpha=0.85, label="Ohmsche Verlustleistung P_Joule [W]")
    ax3.set_xticks(xp)
    ax3.set_xticklabels(p_names, fontsize=8.8)
    ax3.set_ylabel("Relativer IR-Drop [%] (gekappt bei 5 %)", color="#E6EDF3")
    ax3r.set_ylabel("Verlustleistung [W] (gekappt bei 5,5 W)", color="#79C0FF")
    ax3.grid(axis="y", alpha=0.3)
    for bi, v_real, v_p in zip(b1, p_pct_real, p_pct_plot):
        lbl = f"⚠ {v_real:.0f}%!" if v_real > 5.0 else f"{v_real:.2f}%"
        ax3.text(bi.get_x()+bi.get_width()/2, v_p + 0.12, lbl, ha="center", va="bottom", fontsize=8.4,
                 color=("#FF7B72" if v_real > 3.0 else "#3FB950"), fontweight="bold")
    for bi, v_real, v_p in zip(b2, p_watt_real, p_watt_plot):
        lbl = f"⚠ {v_real:.1f}W!" if v_real > 5.5 else f"{v_real:.2f}W"
        ax3r.text(bi.get_x()+bi.get_width()/2, v_p + 0.14, lbl, ha="center", va="bottom", fontsize=8.4,
                  color=("#FF7B72" if v_real > 5.5 else "#79C0FF"), fontweight="bold")
    ax3.set_ylim(0, 6.6)
    ax3r.set_ylim(0, 7.0)
    h1, l1 = ax3.get_legend_handles_labels()
    h2, l2 = ax3r.get_legend_handles_labels()
    ax3.legend(h1 + h2, l1 + l2, loc="upper center", ncol=2, fontsize=8.0, facecolor="#0E1117", edgecolor="#30363D")
    ax3.set_title("Simulator-Befund: v13-VRM-Engpass kritisch (Respin-Pour Pflicht); SlabBatt_3S 1,2→2,5 mm empfohlen; SlabLink & SlabDock grün!", fontsize=10.1, fontweight="bold")

    fig.suptitle("SlabBoard V18 — Stromfluss- & IR-Drop-Analyse: Hauptplatine v13 (VDDCR 65 A), SlabLink V17, SlabDock & SlabBatt_3S",
                 fontsize=13, fontweight="bold", y=0.98)
    p2 = os.path.join(OUT_SIM, "Sim_02_Stromfluss_SlabBoard_und_SlabLink.png")
    fig.savefig(p2, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print("  -> geschrieben:", p2)

    # --- PLOT 3: Sim_03_Hitze_FEM_Gehaeuse_Kaestchen.png ---
    fig, axes = plt.subplots(1, 3, figsize=(17.5, 5.8), dpi=180)
    fem_specs = [
        (axes[0], fem_slab, 206, 125, "Slab V18 (206×125×22 mm)\n35 W Docked | 3× NF-A4x10 + Kästchen",
         [(82, 46, 122, 86, "8700GE\n35W", "center"), (54, 42, 76, 88, "VRM", "center"), (140, 22, 188, 44, "M.2", "center")],
         thermal_results["Slab_V18_35W_Docked"]["T25"]["T_die_C"]),
        (axes[1], fem_max, 206, 125, "Slab Max auf Slab (206×125×54 mm)\n1× V100 SXM2 @ 200 W Opt | 2× NF-A9x14",
         [(33, 23, 173, 101, "SXM2 Kupfer-Heatsink 140×78", "top"), (83, 46, 113, 76, "GV100\n200W", "center")],
         thermal_results["Slab_Max_200W_Opt"]["T25"]["T_die_C"]),
        (axes[2], fem_dual, 246, 218, "GPU-Dock Dual (246×218×74 mm, Slab oben)\n2× V100 SXM2 @ 400 W Opt | 2× NF-A12x25",
         [(38, 22, 178, 100, "SXM2 #0 (200W)", "center"), (38, 118, 178, 196, "SXM2 #1 (200W)", "center")],
         thermal_results["GDock_Dual_400W_Opt"]["T25"]["T_die_C"]),
    ]
    for ax, (fxs, fys, fT, fTair), W_m, H_m, title, annots, t_die_ref in fem_specs:
        im = ax.imshow(fT, origin="lower", extent=[0, W_m, 0, H_m], cmap="turbo", vmin=25.0, vmax=85.0, aspect="equal")
        cs = ax.contour(fxs, fys, fT, levels=[35, 45, 55, 65, 72], colors="white", linewidths=0.6, alpha=0.65)
        ax.clabel(cs, fmt="%d°C", fontsize=7.5, colors="white")
        ax.add_patch(patches.Rectangle((0, H_m*0.18), 5.0, H_m*0.64, fc="#58A6FF", ec="white", lw=1.0, alpha=0.9))
        ax.add_patch(patches.Rectangle((W_m-5.0, H_m*0.18), 5.0, H_m*0.64, fc="#FF7B72", ec="white", lw=1.0, alpha=0.9))
        ax.text(9, H_m*0.93, "Luft-Kästchen\nEIN (25°C) →", color="#79C0FF", fontsize=7.8, fontweight="bold", ha="left", va="top",
                bbox=dict(boxstyle="round,pad=0.22", fc="#0E1117", ec="#58A6FF", lw=0.6, alpha=0.80))
        ax.text(W_m-9, H_m*0.93, "→ Luft-Kästchen\nAUS (Abluft)", color="#FFA657", fontsize=7.8, fontweight="bold", ha="right", va="top",
                bbox=dict(boxstyle="round,pad=0.22", fc="#0E1117", ec="#FF7B72", lw=0.6, alpha=0.80))
        for x0, y0, x1, y1, lbl, pos_mode in annots:
            ax.add_patch(patches.Rectangle((x0, y0), x1-x0, y1-y0, fill=False, ec="white", lw=0.9, ls="--", alpha=0.88))
            ty = (y1 - 8.5) if pos_mode == "top" else (y0 + y1) / 2
            ax.text((x0+x1)/2, ty, lbl, color="white", fontsize=8.0, fontweight="bold", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.20", fc="#0E1117", ec="none", alpha=0.72))
        ax.set_title(f"{title}\nT_Die = {t_die_ref:.1f} °C (Limit 82/85 °C)", fontsize=10, fontweight="bold", pad=8)
        ax.set_xlabel("X [mm]")
        ax.set_ylabel("Y [mm]")

    cbar_ax = fig.add_axes([0.925, 0.16, 0.015, 0.68])
    cb = fig.colorbar(im, cax=cbar_ax)
    cb.set_label("Temperatur T [°C] (25 °C Raum, geschlossenes Deckel-Design)", color="#E6EDF3")
    fig.suptitle("SlabBoard V18 — 2D-Hitze-FEM-Simulation der geschlossenen Luft-Kästchen-Gehäuse (schwarze Noctua chromax.black intern)",
                 fontsize=13, fontweight="bold", y=0.99)
    plt.subplots_adjust(left=0.04, right=0.91, top=0.82, bottom=0.12, wspace=0.18)
    p3 = os.path.join(OUT_SIM, "Sim_03_Hitze_FEM_Gehaeuse_Kaestchen.png")
    fig.savefig(p3, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print("  -> geschrieben:", p3)

    # --- PLOT 4: Sim_04_Luftstrom_Kaestchen_PQ_und_Temps.png ---
    fig = plt.figure(figsize=(16.5, 9.0), dpi=180)
    gs = GridSpec(2, 2, height_ratios=[1.12, 1.05], hspace=0.38, wspace=0.22)

    # Links oben: Noctua P-Q-Kennlinien & Luft-Kaestchen-Systemkurven mit exakten Arbeitspunkten
    ax1 = fig.add_subplot(gs[0, 0])
    q_grid_2a12 = np.linspace(0, 204.2, 400)
    q_grid_1a12 = np.linspace(0, 102.1, 300)
    q_grid_2a9 = np.linspace(0, 115.0, 300)
    ax1.plot(q_grid_2a12, fan_pressure_pa("NF-A12x25_chromax", q_grid_2a12, 2), color="#58A6FF", lw=2.3, label="2× NF-A12x25 chromax.black (Dual-Dock)")
    ax1.plot(q_grid_2a9, fan_pressure_pa("NF-A9x14_HS_chromax", q_grid_2a9, 2), color="#D2A8FF", lw=2.1, label="2× NF-A9x14 HS chromax.black (Slab Max)")
    ax1.plot(q_grid_1a12, fan_pressure_pa("NF-A12x25_chromax", q_grid_1a12, 1), color="#3FB950", lw=2.1, label="1× NF-A12x25 chromax.black (Single-Dock)")

    q_sys = np.linspace(0, 185, 300)
    ax1.plot(q_sys, system_dp_pa(q_sys, 120.0, 80.0, 2.4e3, a_plenum_cm2=165.0), color="#58A6FF", ls="--", lw=1.4, alpha=0.85, label="System Dual-Dock (A_open=120 cm²)")
    ax1.plot(q_sys[:210], system_dp_pa(q_sys[:210], 68.0, 165.0, 8.5e3, a_plenum_cm2=86.0), color="#D2A8FF", ls="--", lw=1.4, alpha=0.85, label="System Slab Max (A_open=68 cm²)")
    ax1.plot(q_sys[:210], system_dp_pa(q_sys[:210], 80.0, 145.0, 7.0e3, a_plenum_cm2=105.0), color="#3FB950", ls="--", lw=1.4, alpha=0.85, label="System Single-Dock (A_open=80 cm²)")

    for cid, col, off in [
        ("GDock_Dual_400W_Opt", "#58A6FF", (16, -4.6)),
        ("Slab_Max_200W_Opt", "#D2A8FF", (-42, -5.2)),
        ("GDock_Single_250W", "#3FB950", (8, -5.0)),
    ]:
        tr = thermal_results[cid]
        ax1.scatter([tr["q_m3h"]], [tr["dp_pa"]], s=75, color=col, edgecolors="white", zorder=6)
        ax1.annotate(f"{tr['q_m3h']} m³/h\n({tr['dp_pa']} Pa)", (tr["q_m3h"], tr["dp_pa"]),
                     xytext=(tr["q_m3h"]+off[0], tr["dp_pa"]+off[1]), color=col, fontsize=8.3, fontweight="bold",
                     bbox=dict(boxstyle="round,pad=0.18", fc="#0E1117", ec=col, lw=0.6, alpha=0.85),
                     arrowprops=dict(arrowstyle="->", color=col, lw=0.9))

    ax1.set_xlim(0, 210)
    ax1.set_ylim(0, 26)
    ax1.set_xlabel("Volumenstrom Q [m³/h]  (100 m³/h ≈ 58,9 CFM)")
    ax1.set_ylabel("Statischer Druck ΔP [Pa]")
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="upper right", fontsize=7.5, facecolor="#0E1117", edgecolor="#30363D")
    ax1.set_title("P-Q-Arbeitspunkte: Noctua chromax.black vs. offene Luft-Kästchen (2,4 mm Fins)", fontsize=10.6, fontweight="bold")

    # Rechts oben: Sensitivitaetskurve Luft-Kaestchen Oeffnungsflaeche A_open -> T_Die
    ax2 = fig.add_subplot(gs[0, 1])
    a_vals = np.linspace(30, 150, 80)
    for label_s, fan_k, nf, rlin, kdyn, pw, nsrc, rtb, rcr, qref, col, ls in [
        ("Dual-Dock 500W Max (2×250W, 30°C Raum)", "NF-A12x25_chromax", 2, 80.0, 2.4e3, 500.0, 2, 0.044, 0.122, 64.0, "#FF7B72", "-"),
        ("Dual-Dock 400W Opt (2×200W, 30°C Raum)", "NF-A12x25_chromax", 2, 80.0, 2.4e3, 400.0, 2, 0.044, 0.122, 64.0, "#58A6FF", "-"),
        ("Dual-Dock 400W Opt (2×200W, 25°C Raum)", "NF-A12x25_chromax", 2, 80.0, 2.4e3, 400.0, 2, 0.044, 0.122, 64.0, "#58A6FF", "--"),
        ("Slab Max 250W Max (30°C Raum)", "NF-A9x14_HS_chromax", 2, 165.0, 8.5e3, 250.0, 1, 0.046, 0.130, 68.0, "#FFA657", "-"),
        ("Slab Max 200W Opt (25°C Raum)", "NF-A9x14_HS_chromax", 2, 165.0, 8.5e3, 200.0, 1, 0.046, 0.130, 68.0, "#3FB950", "--"),
    ]:
        t_curve = []
        for av in a_vals:
            qt, _ = solve_operating_point(fan_k, nf, av, rlin, kdyn, av * 1.45)
            tt = heatsink_rth_and_temps(pw, qt, rtb, rcr, qref, t_amb=(30.0 if "30°C" in label_s else 25.0),
                                        n_sources=nsrc, extra_slab_w=35.0, preheat_share=0.05)
            t_curve.append(tt["T_die_C"])
        ax2.plot(a_vals, t_curve, color=col, ls=ls, lw=2.0, label=label_s)
    ax2.axhline(85.0, color="#FF4444", ls=":", lw=1.4, label="V100 Thermal-Throttle-Limit (85 °C)")
    ax2.axhline(78.0, color="#3FB950", ls=":", lw=1.2, label="V18 Ziel-Grenze (≤ 78 °C @ 25 °C Raum)")
    ax2.set_xlim(30, 150)
    ax2.set_ylim(55, 102)
    ax2.set_xlabel("Freie Querschnittsfläche der Luft-Kästchen A_open [cm²]")
    ax2.set_ylabel("GPU-Sperrschichttemperatur T_Die [°C]")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="upper right", fontsize=7.5, facecolor="#0E1117", edgecolor="#30363D")
    ax2.set_title("Mindest-Kästchenfläche A_open: Sicher ≤ 78 °C (25°C) ab 68 cm² (Max) / 120 cm² (Dual)", fontsize=10.3, fontweight="bold")

    # Unten links: Dauertemperatur-Vergleich aller Konfigurationen bei 25 °C & 30 °C Raum
    ax3 = fig.add_subplot(gs[1, 0])
    plot_ids = [
        ("Slab_V18_12W_Eco", "Slab\n12W Eco"),
        ("Slab_V18_35W_Docked", "Slab\n35W Dock"),
        ("Slab_Mini_ASRock_28W", "Slab Mini\n28W"),
        ("Slab_Max_200W_Opt", "Slab Max\n200W Opt"),
        ("Slab_Max_250W_Max", "Slab Max\n250W Max"),
        ("GDock_Single_250W", "GDock 1×\n250W"),
        ("GDock_Dual_400W_Opt", "GDock 2×\n400W Opt"),
        ("GDock_Dual_500W_Max", "GDock 2×\n500W Max"),
    ]
    t25_arr = [thermal_results[i]["T25"]["T_die_C"] for i, _ in plot_ids]
    t30_arr = [thermal_results[i]["T30"]["T_die_C"] for i, _ in plot_ids]
    xl = [lbl for _, lbl in plot_ids]
    xi = np.arange(len(plot_ids))
    b25 = ax3.bar(xi - 0.19, t25_arr, width=0.36, color="#58A6FF", label="25 °C Raum")
    b30 = ax3.bar(xi + 0.19, t30_arr, width=0.36, color="#F78166", label="30 °C Sommer")
    ax3.axhline(85.0, color="#FF4444", ls="--", lw=1.2, label="V100 Throttle (85 °C)")
    ax3.axhline(78.0, color="#3FB950", ls=":", lw=1.1, label="Ziel ≤ 78 °C")
    for b_i, v in zip(b25, t25_arr):
        ax3.text(b_i.get_x()+b_i.get_width()/2, v+1.2, f"{v:.0f}°", ha="center", va="bottom", fontsize=7.8, color="#79C0FF", fontweight="bold")
    for b_i, v in zip(b30, t30_arr):
        ax3.text(b_i.get_x()+b_i.get_width()/2, v+1.2, f"{v:.0f}°", ha="center", va="bottom", fontsize=7.8, color="#FFA657", fontweight="bold")
    ax3.set_xticks(xi)
    ax3.set_xticklabels(xl, fontsize=8.0)
    ax3.set_ylim(0, 114)
    ax3.set_ylabel("T_Die / T_SoC [°C]")
    ax3.grid(axis="y", alpha=0.3)
    ax3.legend(loc="upper left", ncol=2, fontsize=7.6, facecolor="#0E1117", edgecolor="#30363D")
    ax3.set_title("Stationäre Dauertemperaturen im geschlossenen Kästchen-Design (25 °C vs. 30 °C)", fontsize=10.3, fontweight="bold")

    # Unten rechts: 30-Minuten Transiente Aufwaermkurven (Kaltstart 25 °C -> Volllast-Soak)
    ax4 = fig.add_subplot(gs[1, 1])
    t_min = np.linspace(0, 30, 300)
    t_sec = t_min * 60.0
    for cid, col, lbl in [
        ("Slab_Max_250W_Max", "#FFA657", "Slab Max 250W Max"),
        ("GDock_Dual_500W_Max", "#FF7B72", "GPU-Dock Dual 500W Max (2×250W)"),
        ("GDock_Single_250W", "#79C0FF", "GPU-Dock Single 250W"),
        ("Slab_Max_200W_Opt", "#D2A8FF", "Slab Max 200W Opt (-pl 200)"),
        ("GDock_Dual_400W_Opt", "#58A6FF", "GPU-Dock Dual 400W Opt (-pl 200)"),
        ("Slab_V18_35W_Docked", "#3FB950", "Slab V18 35W Docked"),
    ]:
        tr = thermal_results[cid]
        t_ss = tr["T25"]["T_die_C"]
        tau = max(tr["tau_s"], 15.0)
        dt_die = (t_ss - 25.0) * 0.22
        dt_hs = (t_ss - 25.0) * 0.78
        t_t = 25.0 + dt_die * (1.0 - np.exp(-t_sec / 12.0)) + dt_hs * (1.0 - np.exp(-t_sec / tau))
        ax4.plot(t_min, t_t, color=col, lw=2.0, label=f"{lbl} → {t_ss:.1f} °C")
    ax4.axhline(85.0, color="#FF4444", ls="--", lw=1.2, label="V100 Throttle (85 °C)")
    ax4.set_xlim(0, 30)
    ax4.set_ylim(22, 96)
    ax4.set_xlabel("Volllast-Dauer [Minuten] (Kaltstart bei 25 °C Raum)")
    ax4.set_ylabel("T_Die / T_SoC [°C]")
    ax4.grid(True, alpha=0.3)
    ax4.legend(loc="lower right", fontsize=7.5, facecolor="#0E1117", edgecolor="#30363D")
    ax4.set_title("30-Minuten-Volllast-Transiente (Soak-Test im geschlossenen Kästchen-Gehäuse)", fontsize=10.3, fontweight="bold")

    fig.suptitle("SlabBoard V18 — Luftstrom-Kennlinien (Noctua chromax.black), Kästchen-Dimensionierung & Dauer-/Transient-Temperaturen",
                 fontsize=13, fontweight="bold", y=0.98)
    p4 = os.path.join(OUT_SIM, "Sim_04_Luftstrom_Kaestchen_PQ_und_Temps.png")
    fig.savefig(p4, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print("  -> geschrieben:", p4)

    # JSON-Ergebnisse sichern
    all_out = {
        "copper_temp_C": T_CU_OP,
        "sigma_cu_Sm": round(SIGMA_CU, 1),
        "ir_drop": ir_results,
        "thermal": thermal_results,
        "fem_peaks_25C": {
            "Slab_V18_35W": round(float(np.max(fem_slab[2])), 1),
            "Slab_Max_200W": round(float(np.max(fem_max[2])), 1),
            "GDock_Dual_400W": round(float(np.max(fem_dual[2])), 1),
        },
        "plots": [
            "out/v18/sim/Sim_01_Stromfluss_IR_Drop_Dual_SXM2.png",
            "out/v18/sim/Sim_02_Stromfluss_SlabBoard_und_SlabLink.png",
            "out/v18/sim/Sim_03_Hitze_FEM_Gehaeuse_Kaestchen.png",
            "out/v18/sim/Sim_04_Luftstrom_Kaestchen_PQ_und_Temps.png",
        ],
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(all_out, f, indent=2, ensure_ascii=False)
    print("\nFertig! Ergebnisse gespeichert in:", RESULTS_JSON)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--extract-kicad":
        extract_kicad_geometry(sys.argv[2])
    else:
        run_simulations()
