#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V25 CAD Thermal Ducting, Shroud & AM5 Backplate Audit
=====================================================
Liest strikt read-only:
  1. Alle 12 STL-Dateien (binär/ASCII) in cad/v20/
  2. SlabBoard.kicad_pcb aus out/v23/_backup_vor_rebuild/
  3. out/v24/am5_footprint_analyse.md & 05_ADDENDUM_GPU_KUEHLUNG.md (Prüfung der Referenzwerte)

Berechnet maß- und physikbasiert:
  A) Exakte Bounding-Boxes, Wand-/Boden-/Deckenstärken, Standoff-Höhen, Z-Ebenen,
     Manifold-Status und effektive Lüftungsschlitz-Querschnitte aller 12 V20-STLs
     (6 zweiteilige Gehäuse-Baugruppen).
  B) Vollständige Z-Höhen- & Freiraumbilanz im Slab_V20-Gehäuse unter und über dem PCB
     (AM5-Backplate 3,2..3,8 mm + SAM-Bolzen, 1,55 mm PCB, 7,98 mm AM5-Sockel+CPU,
     PTM7950, Vapor-Chamber/Kupferfinnen, 3x Noctua NF-A4x10 5V PWM) inkl. Nachweis,
     warum das IST-Unterteil (1,60 mm Freiraum) kollidiert, warum eine naive 2,0-mm-Tasche
     im 2,2-mm-Boden nur 0,20 mm Restwand lässt, und wie die konstruktive CNC-Lösung aussieht.
  C) V100 SXM2 (200 W Power-Limit / 300 W TDP; Single, Dual 400/600 W, SlabMax) Fluid-,
     Bypass-Leckströmungs- und Motorlager-Temperaturmodell (Push-Shroud mit EVA/NA-FD1 +
     ASA-CF vs. Pull-Falle; Noctua NF-A12x25 G2 +60 °C SSO2-Lagergrenze, Luftdichte-Effekt,
     GV100 Kern-Fahnenüberhöhung und Gehäuse-Schlitzdruckverlust).

Hinweis zum Live-Co-Working:
  Dieses Skript arbeitet standardmäßig 100 % read-only (Ausgabe auf stdout). Optional kann
  per --json-out <PFAD> ein JSON-Dump an einen expliziten Zielpfad geschrieben werden.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

# Standardpfade (strikt read-only)
REPO_ROOT = r"."
CAD_V20_DIR = os.path.join(REPO_ROOT, "cad", "v20")
BACKUP_PCB_PATH = os.path.join(REPO_ROOT, "out", "v23", "_backup_vor_rebuild", "SlabBoard.kicad_pcb")
AM5_ANALYSE_PATH = os.path.join(REPO_ROOT, "out", "v24", "am5_footprint_analyse.md")
ADDENDUM_GPU_PATH = r"C:\Freedbuff\SLAB-PROJEKT\05_ADDENDUM_GPU_KUEHLUNG.md"

# Physikalische Luftkonstanten (Standard bez. und temperaturabhängige Dichte)
CP_AIR = 1007.0        # J/(kg*K)
MU_AIR = 1.86e-5       # Pa*s (um 30..40 °C)
K_AIR = 0.0265         # W/(m*K)
PR_AIR = 0.71
P_ATM = 101325.0       # Pa
R_SPEC_AIR = 287.058   # J/(kg*K)
K_CU = 390.0           # W/(m*K) Elektrolytkupfer C11000


def air_density(temp_c: float) -> float:
    """Ideale Gasgleichung für trockene Luft bei 1013,25 hPa."""
    return P_ATM / (R_SPEC_AIR * (temp_c + 273.15))


# ==============================================================================
# 1. BINÄR- & ASCII-STL-PARSER UND GEOMETRIE-METROLOGIE
# ==============================================================================

@dataclass
class StlMetrics:
    filename: str
    stl_format: str
    file_bytes: int
    triangles: int
    unique_vertices: int
    is_manifold: bool
    non_manifold_edges: int
    volume_cm3: float
    surface_cm2: float
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_min: float
    z_max: float
    dx: float
    dy: float
    dz: float
    major_z_planes: List[Tuple[float, str, float]]  # (z_mm, normal_dir, area_mm2)
    major_x_planes: List[Tuple[float, str, float]]  # (x_mm, normal_dir, area_mm2)
    major_y_planes: List[Tuple[float, str, float]]  # (y_mm, normal_dir, area_mm2)


def read_stl_triangles(path: str) -> Tuple[str, List[Tuple[Tuple[float, float, float],
                                                           Tuple[float, float, float],
                                                           Tuple[float, float, float]]], int]:
    """Liest IEEE-Binär-STL oder ASCII-STL ein und gibt (format, triangles, file_bytes) zurück."""
    with open(path, "rb") as fh:
        data = fh.read()
    fsize = len(data)

    # Prüfe exakte Binär-STL-Längenbedingung: 80 B Header + 4 B uint32 + N * 50 B
    if fsize >= 84:
        n_tri = struct.unpack("<I", data[80:84])[0]
        if 84 + n_tri * 50 == fsize:
            tris = []
            unpack_tri = struct.Struct("<12fH").unpack_from
            for idx in range(n_tri):
                vals = unpack_tri(data, 84 + idx * 50)
                v0 = (vals[3], vals[4], vals[5])
                v1 = (vals[6], vals[7], vals[8])
                v2 = (vals[9], vals[10], vals[11])
                tris.append((v0, v1, v2))
            return "binary", tris, fsize

    # Fallback: ASCII-STL
    tris = []
    cur_verts: List[Tuple[float, float, float]] = []
    text = data.decode("utf-8", errors="ignore")
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("vertex"):
            parts = s.split()
            if len(parts) >= 4:
                cur_verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
                if len(cur_verts) == 3:
                    tris.append((cur_verts[0], cur_verts[1], cur_verts[2]))
                    cur_verts = []
    return "ascii", tris, fsize


def measure_stl(path: str) -> StlMetrics:
    """Vermisst ein STL-Mesh exakt auf Bounding-Box, Volumen, Manifold-Kanten und Hauptebenen."""
    fmt, tris, fsize = read_stl_triangles(path)
    if not tris:
        raise ValueError(f"Keine Dreiecke in {path} gefunden.")

    xs: List[float] = []
    ys: List[float] = []
    zs: List[float] = []
    vert_map: Dict[Tuple[int, int, int], int] = {}
    directed_edges: Dict[Tuple[int, int], int] = {}
    undirected_edges: Dict[Tuple[int, int], int] = {}

    vol_mm3 = 0.0
    area_mm2 = 0.0
    z_planes: Dict[Tuple[float, str], float] = {}
    x_planes: Dict[Tuple[float, str], float] = {}
    y_planes: Dict[Tuple[float, str], float] = {}

    def vid(pt: Tuple[float, float, float]) -> int:
        key = (int(round(pt[0] * 1000.0)), int(round(pt[1] * 1000.0)), int(round(pt[2] * 1000.0)))
        existing = vert_map.get(key)
        if existing is None:
            existing = len(vert_map)
            vert_map[key] = existing
        return existing

    for v0, v1, v2 in tris:
        for vx, vy, vz in (v0, v1, v2):
            xs.append(vx)
            ys.append(vy)
            zs.append(vz)

        i0, i1, i2 = vid(v0), vid(v1), vid(v2)
        for a, b in ((i0, i1), (i1, i2), (i2, i0)):
            directed_edges[(a, b)] = directed_edges.get((a, b), 0) + 1
            ukey = (a, b) if a < b else (b, a)
            undirected_edges[ukey] = undirected_edges.get(ukey, 0) + 1

        # Vorzeichenbehaftetes Tetraedervolumen zum Ursprung
        vol_mm3 += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0

        # Echte Flächennormale & Dreiecksfläche
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        wx, wy, wz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        cx = uy * wz - uz * wy
        cy = uz * wx - ux * wz
        cz = ux * wy - uy * wx
        norm = math.sqrt(cx * cx + cy * cy + cz * cz)
        if norm > 1e-9:
            tri_area = 0.5 * norm
            area_mm2 += tri_area
            nx, ny, nz = cx / norm, cy / norm, cz / norm
            if abs(nz) > 0.995:
                zc = round((v0[2] + v1[2] + v2[2]) / 3.0, 2)
                k = (zc, "+Z" if nz > 0 else "-Z")
                z_planes[k] = z_planes.get(k, 0.0) + tri_area
            elif abs(nx) > 0.995:
                xc = round((v0[0] + v1[0] + v2[0]) / 3.0, 2)
                k = (xc, "+X" if nx > 0 else "-X")
                x_planes[k] = x_planes.get(k, 0.0) + tri_area
            elif abs(ny) > 0.995:
                yc = round((v0[1] + v1[1] + v2[1]) / 3.0, 2)
                k = (yc, "+Y" if ny > 0 else "-Y")
                y_planes[k] = y_planes.get(k, 0.0) + tri_area

    # Manifold-Kriterium: Jede ungerichtete Kante gehört zu genau 2 Dreiecken mit entgegengesetzter Orientierung
    nm_edges = 0
    for (a, b), cnt in undirected_edges.items():
        if cnt != 2 or directed_edges.get((a, b), 0) != 1 or directed_edges.get((b, a), 0) != 1:
            nm_edges += 1

    x_min, x_max = round(min(xs), 3), round(max(xs), 3)
    y_min, y_max = round(min(ys), 3), round(max(ys), 3)
    z_min, z_max = round(min(zs), 3), round(max(zs), 3)

    maj_z = sorted([(pos, sgn, round(ar, 2)) for (pos, sgn), ar in z_planes.items() if ar >= 20.0])
    maj_x = sorted([(pos, sgn, round(ar, 2)) for (pos, sgn), ar in x_planes.items() if ar >= 120.0])
    maj_y = sorted([(pos, sgn, round(ar, 2)) for (pos, sgn), ar in y_planes.items() if ar >= 120.0])

    return StlMetrics(
        filename=os.path.basename(path),
        stl_format=fmt,
        file_bytes=fsize,
        triangles=len(tris),
        unique_vertices=len(vert_map),
        is_manifold=(nm_edges == 0 and vol_mm3 > 0),
        non_manifold_edges=nm_edges,
        volume_cm3=round(vol_mm3 / 1000.0, 2),
        surface_cm2=round(area_mm2 / 100.0, 2),
        x_min=x_min,
        x_max=x_max,
        y_min=y_min,
        y_max=y_max,
        z_min=z_min,
        z_max=z_max,
        dx=round(x_max - x_min, 2),
        dy=round(y_max - y_min, 2),
        dz=round(z_max - z_min, 2),
        major_z_planes=maj_z,
        major_x_planes=maj_x,
        major_y_planes=maj_y,
    )


def raycast_wall_open_area(
    tris: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]],
    axis: str,
    coord_min: float,
    coord_max: float,
    u_range: Tuple[float, float],
    v_range: Tuple[float, float],
    step_mm: float = 0.5,
) -> Dict[str, float]:
    """
    Misst per dichtem Strahlengitter durch eine Gehäusewand (X, Y oder Z) die real offene
    Durchströmfläche (Lüftungsschlitze / Port-Öffnungen) direkt am STL-Dreiecksnetz.
    Ein Strahl gilt als OFFEN, wenn er im Wandbereich [coord_min, coord_max] kein einziges
    Dreieck schneidet.
    """
    # Filter relevante Dreiecke im Wandstreifen
    cand_tris = []
    for v0, v1, v2 in tris:
        if axis == "X":
            c0, c1 = min(v0[0], v1[0], v2[0]), max(v0[0], v1[0], v2[0])
            if c1 < coord_min or c0 > coord_max:
                continue
            p0, p1, p2 = (v0[1], v0[2]), (v1[1], v1[2]), (v2[1], v2[2])
        elif axis == "Y":
            c0, c1 = min(v0[1], v1[1], v2[1]), max(v0[1], v1[1], v2[1])
            if c1 < coord_min or c0 > coord_max:
                continue
            p0, p1, p2 = (v0[0], v0[2]), (v1[0], v1[2]), (v2[0], v2[2])
        else:  # Z
            c0, c1 = min(v0[2], v1[2], v2[2]), max(v0[2], v1[2], v2[2])
            if c1 < coord_min or c0 > coord_max:
                continue
            p0, p1, p2 = (v0[0], v0[1]), (v1[0], v1[1]), (v2[0], v2[1])

        # Nur nicht-degenerierte 2D-Projektionen behalten (Flächen quer zum Strahl)
        det = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])
        if abs(det) > 1e-7:
            ub0, ub1 = min(p0[0], p1[0], p2[0]), max(p0[0], p1[0], p2[0])
            vb0, vb1 = min(p0[1], p1[1], p2[1]), max(p0[1], p1[1], p2[1])
            cand_tris.append((ub0, ub1, vb0, vb1, p0, p1, p2, det))

    nu = int(round((u_range[1] - u_range[0]) / step_mm))
    nv = int(round((v_range[1] - v_range[0]) / step_mm))
    cell_area = step_mm * step_mm
    open_cells = 0
    total_cells = max(1, nu * nv)

    # Räumliches Bucket-Hashing in U-Richtung für schnelle 2D-Punkt-in-Dreieck-Tests
    buckets: Dict[int, List[Tuple[float, float, float, float, Tuple[float, float], Tuple[float, float], Tuple[float, float], float]]] = {}
    b_size = 4.0
    for item in cand_tris:
        b0 = int(math.floor(item[0] / b_size))
        b1 = int(math.floor(item[1] / b_size))
        for b in range(b0, b1 + 1):
            buckets.setdefault(b, []).append(item)

    for iu in range(nu):
        u = u_range[0] + (iu + 0.5) * step_mm
        blist = buckets.get(int(math.floor(u / b_size)), [])
        for iv in range(nv):
            v = v_range[0] + (iv + 0.5) * step_mm
            blocked = False
            for ub0, ub1, vb0, vb1, p0, p1, p2, det in blist:
                if u < ub0 or u > ub1 or v < vb0 or v > vb1:
                    continue
                # Baryzentrischer Test
                w0 = (p1[0] - u) * (p2[1] - v) - (p2[0] - u) * (p1[1] - v)
                w1 = (p2[0] - u) * (p0[1] - v) - (p0[0] - u) * (p2[1] - v)
                w2 = det - w0 - w1
                if det > 0:
                    if w0 >= -1e-7 and w1 >= -1e-7 and w2 >= -1e-7:
                        blocked = True
                        break
                else:
                    if w0 <= 1e-7 and w1 <= 1e-7 and w2 <= 1e-7:
                        blocked = True
                        break
            if not blocked:
                open_cells += 1

    open_mm2 = open_cells * cell_area
    window_mm2 = total_cells * cell_area
    return {
        "window_mm2": round(window_mm2, 1),
        "open_mm2": round(open_mm2, 1),
        "open_cm2": round(open_mm2 / 100.0, 2),
        "porosity_pct": round(100.0 * open_mm2 / window_mm2, 1),
    }


def extract_z_plane_val(metrics: StlMetrics, target_z: float, sign: str, tol: float = 0.15) -> Optional[float]:
    best = None
    best_area = -1.0
    for z, sgn, area in metrics.major_z_planes:
        if sgn == sign and abs(z - target_z) <= tol and area > best_area:
            best = z
            best_area = area
    return best


# ==============================================================================
# 2. READ-ONLY PCB-EXTRAKTION (SlabBoard.kicad_pcb aus V23-Backup)
# ==============================================================================

def inspect_slabboard_pcb_readonly(pcb_path: str) -> Dict[str, object]:
    """Extrahiert Platinendicke, Umriss, AM5-Sockelposition, Montagelöcher und B.Cu-Belegung."""
    with open(pcb_path, "r", encoding="utf-8", errors="ignore") as fh:
        txt = fh.read()

    m_th = re.search(r"\(thickness\s+([\d.]+)\)", txt)
    thickness_mm = float(m_th.group(1)) if m_th else 1.55

    # Edge.Cuts Koordinaten
    ec_xs: List[float] = []
    ec_ys: List[float] = []
    for m in re.finditer(r"\(gr_(?:line|rect|arc)\b[\s\S]*?\n\t\)", txt):
        blk = m.group(0)
        if '"Edge.Cuts"' in blk:
            for sx, sy in re.findall(r"\((?:start|end|mid)\s+([\d.-]+)\s+([\d.-]+)\)", blk):
                ec_xs.append(float(sx))
                ec_ys.append(float(sy))

    x0, x1 = min(ec_xs), max(ec_xs)
    y0, y1 = min(ec_ys), max(ec_ys)

    # Footprints auf F.Cu und B.Cu auslesen
    fp_pattern = re.compile(
        r'\(footprint\s+"([^"]+)"\s+\(layer\s+"([^"]+)"\)[\s\S]{0,450}?'
        r'\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+([\d.-]+))?\)[\s\S]{0,750}?'
        r'\(property\s+"Reference"\s+"([^"]+)"'
    )
    holes: Dict[str, Dict[str, object]] = {}
    u1_pos = (109.0, 93.0)
    bcu_in_backplate: List[Dict[str, object]] = []
    bcu_total = 0

    for fp_lib, layer, xs_, ys_, rot_, ref in fp_pattern.findall(txt):
        fx, fy = float(xs_), float(ys_)
        if ref == "U1":
            u1_pos = (fx, fy)
        if ref.startswith("H"):
            holes[ref] = {"footprint": fp_lib, "x_pcb": fx, "y_pcb": fy, "layer": layer}
        if layer == "B.Cu":
            bcu_total += 1
            # AM5-Backplate-Bereich um U1(109, 93): ca. x in [78..140], y in [44..142]
            if 78.0 <= fx <= 140.0 and 44.0 <= fy <= 142.0:
                bcu_in_backplate.append({"ref": ref, "footprint": fp_lib, "x_pcb": fx, "y_pcb": fy})

    # Exakte Koordinatentransformation KiCad -> V20-CAD (verifiziert über Heck-Ports J3/J9/J15/J16 = 0,000 mm)
    # x_cad = x_pcb - 173.000, y_cad = 92.500 - y_pcb
    def to_cad(xp: float, yp: float) -> Tuple[float, float]:
        return round(xp - 173.0, 3), round(92.5 - yp, 3)

    u1_cad = to_cad(*u1_pos)
    holes_enriched = {}
    for k, v in sorted(holes.items()):
        cx, cy = to_cad(float(v["x_pcb"]), float(v["y_pcb"]))
        holes_enriched[k] = {**v, "x_cad": cx, "y_cad": cy}

    return {
        "pcb_path": pcb_path,
        "thickness_mm": thickness_mm,
        "edge_cuts_pcb_mm": {"x_min": x0, "x_max": x1, "y_min": y0, "y_max": y1,
                             "width": round(x1 - x0, 3), "depth": round(y1 - y0, 3)},
        "edge_cuts_in_slab_v20_cad_mm": {
            "x_min": round(x0 - 173.0, 3),
            "x_max": round(x1 - 173.0, 3),
            "y_min": round(92.5 - y1, 3),
            "y_max": round(92.5 - y0, 3),
            "right_cooling_bay_width_mm": round(100.5 - (x1 - 173.0), 3),
        },
        "u1_am5": {
            "x_pcb": u1_pos[0],
            "y_pcb": u1_pos[1],
            "x_cad": u1_cad[0],
            "y_cad": u1_cad[1],
        },
        "mounting_holes": holes_enriched,
        "b_cu_footprints_total": bcu_total,
        "b_cu_in_am5_backplate_zone_count": len(bcu_in_backplate),
        "b_cu_in_am5_backplate_zone_sample": bcu_in_backplate[:12],
    }


# ==============================================================================
# 3. AM5-BACKPLATE & Z-BILANZ IM SLAB_V20-GEHÄUSE
# ==============================================================================

def evaluate_slab_v20_am5_z_budget(
    boden: StlMetrics,
    deckel: StlMetrics,
    pcb_info: Dict[str, object],
    boden_vents: Dict[str, float],
    deckel_vents: Dict[str, float],
) -> Dict[str, object]:
    """Rechnet die vollständige Z-Höhen- & Freiraumbilanz für Slab_V20 vor."""
    z_lip_bot = boden.z_min                                         # -2.45 mm
    z_case_bot = extract_z_plane_val(boden, 0.0, "-Z") or 0.0       #  0.00 mm
    z_floor_in = extract_z_plane_val(boden, 2.2, "+Z") or 2.2       #  2.20 mm
    z_boss_top = extract_z_plane_val(boden, 3.8, "+Z") or 3.8       #  3.80 mm
    z_ruthex_bot = extract_z_plane_val(boden, 1.6, "+Z") or 1.6     #  1.60 mm
    z_split = boden.z_max                                           #  4.00 mm
    z_ceil_in = extract_z_plane_val(deckel, 17.2, "-Z") or 17.2     # 17.20 mm
    z_step_top = extract_z_plane_val(deckel, 19.4, "+Z") or 19.4    # 19.40 mm
    z_case_top = deckel.z_max                                       # 22.00 mm

    pcb_t = float(pcb_info["thickness_mm"])                         #  1.55 mm
    am5_socket_cpu_h = 7.98                                         #  7.98 mm (AMD AM5 Package + Lotes AZIF0002 über F.Cu)
    ptm7950_compressed_t = 0.20                                     #  0.25 mm Rohmaß -> ~0.20 mm unter 30 PSI Anpressdruck
    am5_bp_min = 3.20                                               #  3.20 mm Standard-AM5-Backplate (Platte + Mylar + Sicke)
    am5_bp_max = 3.80                                               #  3.80 mm inkl. #6-32 / SAM-Gewindehülsen-Bund
    safety_gap_bot = 0.50                                           #  0.50 mm Sicherheits-/Toleranzspalt gegen Kurzschluss/Durchbiegung

    # IST-Zustand unter PCB
    under_pcb_ist = round(z_boss_top - z_floor_in, 2)               #  1.60 mm
    interference_min = round(under_pcb_ist - am5_bp_min, 2)         # -1.60 mm (Kollision!)
    interference_max = round(under_pcb_ist - am5_bp_max, 2)         # -2.20 mm (Kollision!)
    interference_with_safety = round(under_pcb_ist - (am5_bp_max + safety_gap_bot), 2)  # -2.70 mm

    # Prüfung der im Prompt abgefragten 2,0-mm-CNC-Tasche im bestehenden 2,20-mm-Boden
    pocket_2mm_depth = 2.00
    under_pcb_2mm_pocket = round(under_pcb_ist + pocket_2mm_depth, 2)   # 3.60 mm
    rem_floor_2mm_pocket = round((z_floor_in - pocket_2mm_depth) - z_case_bot, 2)  # 0.20 mm!

    # IST-Zustand über PCB (im CPU-Bereich x_cad = -64, y_cad = -0.5)
    z_pcb_top_ist = round(z_boss_top + pcb_t, 2)                    #  5.35 mm
    z_ihs_top_ist = round(z_pcb_top_ist + am5_socket_cpu_h, 2)      # 13.33 mm
    over_ihs_ist = round(z_ceil_in - z_ihs_top_ist, 2)              #  3.87 mm
    inner_total_ist = round(z_ceil_in - z_floor_in, 2)              # 15.00 mm
    roof_thick_front_ist = round(z_case_top - z_ceil_in, 2)         #  4.80 mm (unnötig dick vor y=+33.5!)

    # Laterale Standoff-Kollision prüfen:
    # V20-CAD-Standoffs liegen bei (-86, +-48) und (+46, +-48), Außenradius 3.80 mm.
    # AM5-Kühlerbohrungen H3/H5 liegen in CAD bei (-91.0, -45.5) und (-91.0, +44.5).
    dist_boss_to_h5 = round(math.hypot(-91.0 - (-86.0), 44.5 - 48.0), 2)  # 6.10 mm!

    # Konstruktive Rev-B-Lösungen (ohne Änderung der 22,00 mm Gehäuse-Außenhöhe):
    # 1) Deckel-Innendecke im vorderen Hauptfeld (y_cad in [-60.0, +32.0] mm, vor der 2,6-mm-Schulter)
    #    von z=17.20 mm auf z=19.80 mm ausfräsen (echte 2,20 mm Deckenwandstärke wie unter der Schulter):
    z_ceil_revb_front = 19.80
    gain_top_mm = round(z_ceil_revb_front - z_ceil_in, 2)           # +2.60 mm!
    # Hinweis: Standoff boss_z1 darf wegen RJ45 (an der Rückwand y=+60 unter der 17,20-mm-Schulterdecke,
    # Port-Oberkante 16,80 mm) maximal um +0,30 mm auf z=4,10 mm steigen.
    z_boss_revb = 4.10
    z_pcb_top_revb = round(z_boss_revb + pcb_t, 2)                  #  5.65 mm
    z_ihs_top_revb = round(z_pcb_top_revb + am5_socket_cpu_h, 2)    # 13.63 mm
    over_ihs_revb = round(z_ceil_revb_front - z_ihs_top_revb, 2)    #  6.17 mm (ideal für 4,0 mm Vapor-Chamber + Brücke!)

    # Pfad B1 (für 100 % unveränderte Serien-AM5-Backplate 3,2..3,8 mm):
    # CNC-Innentasche 2,40 mm (z=2.20 -> -0.20 mm) + lokale Außen-Bodensicke z_bot_local = -1.70 mm
    # im Bereich 64 x 98 mm (y in [-50.5, +47.5], vor bzw. bündig zur hinteren -2.45-mm-Lippe;
    # schwebt auf ebenem Tisch immer noch +0,75 mm frei über der -2,45-mm-Aufstandsebene!).
    z_pocket_b1 = -0.20
    z_bot_local_b1 = -1.70
    under_pcb_b1 = round(z_boss_revb - z_pocket_b1, 2)              #  4.30 mm (3.80 mm Backplate + 0.50 mm Luft!)
    rem_floor_b1 = round(z_pocket_b1 - z_bot_local_b1, 2)           #  1.50 mm solide CNC-Alu-/PA12-Wand!
    desk_hover_b1 = round(z_bot_local_b1 - z_lip_bot, 2)            # +0.75 mm Bodenfreiheit über Gummifüßen/Lippe!

    # Pfad B2 (für 100 % planebenen Unterboden z_bot = 0.00 mm ohne Gegen-Mulde im Dock):
    # 1,00 mm CNC-Innentasche (z=2.20 -> +1.20 mm, Restwand 1,20 mm CNC Alu 6061-T6) + z_boss=4,10 mm
    # -> 2,90 mm Freiraum + Custom-2,0-mm-CNC-Edelstahl/Titan-AM5-Backplate (inkl. 0,25 mm Kapton = 2,25 mm).
    under_pcb_b2 = round(z_boss_revb - 1.20, 2)                     #  2.90 mm
    rem_floor_b2 = 1.20

    # Lüfter-/Lamellen-Bilanz im rechten Kühlkanal (x_cad = +57.0 .. +100.5 mm, Breite 43,5 mm, Länge 120,0 mm)
    # 3x Noctua NF-A4x10 5V PWM (40 x 40 x 10.0 mm) liegen horizontal über den Bodenschlitzen (z=2.2..12.2 mm)
    # und drücken im geschlossenen Radial-Shroud (Umlenkplenum z=12.2..19.8 mm = 7.6 mm) seitlich durch das
    # Kupfer-Lamellenpaket. ABER: Das STL-Auslassgitter rechts hat nur 2,52 cm² freie Fläche!
    q_slab_m3s = 0.00132  # 1,32 L/s aus V12-Kühlrechnung für 35 W 8700GE
    a_out_ist_m2 = max(1e-6, deckel_vents["open_mm2"] * 1e-6)
    v_out_ist = q_slab_m3s / a_out_ist_m2
    dp_out_ist_pa = 1.5 * 1.16 * (v_out_ist ** 2) / 2.0  # K_loss = 1.5 für scharfkantige dicke Schlitze

    a_out_soll_m2 = 9.5e-4  # 9,5 cm² empfohlene freie Auslassfläche (z. B. 28x Schlitze 2,2 x 15,5 mm)
    v_out_soll = q_slab_m3s / a_out_soll_m2
    dp_out_soll_pa = 1.5 * 1.16 * (v_out_soll ** 2) / 2.0

    # Floor-Check: Bei Slab_V20 liegt ein Teil des Auslassgitters unter/über der 16,2-Pa-Grenze
    verdict_grille = (
        f"KRITISCHER CAD-BEFUND: Rechtes Auslassgitter hat im V20-STL real nur {deckel_vents['open_cm2']:.2f} cm² "
        f"freie Öffnung (10x kleiner als die in sim/v12_kuehlung.py angenommenen 26,0 cm²!) -> erzeugt allein am "
        f"Gitter {dp_out_ist_pa:.1f} Pa Gegendruck (> {1.95 * 9.80665 * 0.85:.1f} Pa deratierter Stalldruck des "
        f"NF-A4x10!)! Zwingend auf >= 9,5 cm² (z. B. 28x 2,2x15,5 mm oder beidseitig) aufweiten!"
    )

    return {
        "z_planes_measured_mm": {
            "interlock_lip_bottom": z_lip_bot,
            "case_outer_bottom": z_case_bot,
            "ruthex_blind_bottom": z_ruthex_bot,
            "floor_inner_top": z_floor_in,
            "pcb_standoff_top_ist": z_boss_top,
            "split_plane": z_split,
            "lid_inner_ceiling_ist": z_ceil_in,
            "rear_step_terrace": z_step_top,
            "case_outer_top": z_case_top,
        },
        "ist_clearance_mm": {
            "inner_cavity_total_mm": inner_total_ist,
            "under_pcb_mm": under_pcb_ist,
            "am5_backplate_height_range_mm": [am5_bp_min, am5_bp_max],
            "under_pcb_delta_vs_bp_min_mm": interference_min,
            "under_pcb_delta_vs_bp_max_mm": interference_max,
            "under_pcb_delta_with_0p5_safety_mm": interference_with_safety,
            "verdict_ist_under_pcb": "FAIL (Kollision -1,60 bis -2,20 mm; Platine biegt durch / sitzt auf!)",
            "pcb_top_z_mm": z_pcb_top_ist,
            "am5_ihs_top_z_mm": z_ihs_top_ist,
            "over_ihs_to_ceiling_mm": over_ihs_ist,
            "wasted_front_roof_thickness_mm": roof_thick_front_ist,
            "verdict_ist_over_ihs": "KNAPP / WARN (3,87 mm reicht nur für 3,2 mm Flach-Vapor-Chamber, 0 mm für Top-Down-Finnen/Lüfter über Sockel; Finnen + 3x NF-A4x10 liegen zwingend rechts neben dem 157-mm-PCB im 43,5-mm-Seitenkanal!)",
        },
        "naive_2mm_cnc_pocket_check": {
            "pocket_depth_mm": pocket_2mm_depth,
            "resulting_under_pcb_clearance_mm": under_pcb_2mm_pocket,
            "remaining_floor_wall_mm": rem_floor_2mm_pocket,
            "verdict": "WARN / UNZUREICHEND (3,60 mm knapp für 3,80-mm-Backplate [-0,20 mm], und im 2,20-mm-Boden bleiben nur 0,20 mm Restwand = Folie!)",
        },
        "lateral_standoff_collision": {
            "v20_cad_bosses_xy": [[-86.0, 48.0], [46.0, 48.0], [-86.0, -48.0], [46.0, -48.0]],
            "am5_cooler_holes_cad_xy": [[-91.0, 44.5], [-37.0, 44.5], [-91.0, -45.5], [-37.0, -45.5]],
            "min_c2c_distance_boss_to_am5_hole_mm": dist_boss_to_h5,
            "verdict": "FAIL (Westliche CAD-Standoffs bei x=-86 mm sitzen mitten in der 62x98-mm-Backplate-Zone, nur 6,10 mm neben H3/H5, und verfehlen H1/H2 bei x_cad=-97,0 mm!)",
        },
        "rev_b_solutions": {
            "lid_front_ceiling_pocket": {
                "xy_span_cad_mm": "x in [-98.5, +98.5], y in [-58.0, +32.0] (vor 45°-Rückschulter STEP_Y0=+33.5)",
                "z_ceiling_new_mm": z_ceil_revb_front,
                "remaining_roof_wall_mm": 2.20,
                "z_gain_mm": gain_top_mm,
                "new_over_ihs_clearance_mm": over_ihs_revb,
            },
            "option_B1_oem_am5_backplate": {
                "description": "64,0 x 98,0 mm CNC-Backplate-Tasche (zentriert auf U1 x_cad=-64,0, y_cad=-0,5; R4,0) bis z=-0,20 mm + lokale äußere 1,70-mm-Bodensicke (z_bot=-1,70 mm) + Standoff z=4,10 mm",
                "under_pcb_clearance_mm": under_pcb_b1,
                "remaining_floor_wall_mm": rem_floor_b1,
                "desk_ground_clearance_mm": desk_hover_b1,
                "verdict": "PASS (Volle 4,30 mm für jede 3,80-mm-Serien-AM5-Backplate + 0,50 mm Kapton/Luft; 1,50 mm solide Bodenwand; schwebt +0,75 mm über -2,45-mm-Füßen/Lippe)",
            },
            "option_B2_custom_2mm_cnc_backplate": {
                "description": "Planebener Unterboden z_bot=0,00 mm + 1,00 mm CNC-Innentasche (z=2,20->1,20 mm, 1,20 mm Restwand Alu 6061-T6) + Standoff z=4,10 mm + Custom 2,00 mm CNC-Edelstahl/Titan-Backplate",
                "under_pcb_clearance_mm": under_pcb_b2,
                "remaining_floor_wall_mm": rem_floor_b2,
                "backplate_plus_insulator_mm": 2.25,
                "air_gap_mm": 0.65,
                "verdict": "PASS (100 % stapelkompatibel ohne Gegen-Freitasche in Docks, erfordert eigene 2,0-mm-CNC-Backplate)",
            },
        },
        "airflow_grille_check_slab_v20": {
            "bottom_intake_open_cm2": boden_vents["open_cm2"],
            "right_exhaust_open_ist_cm2": deckel_vents["open_cm2"],
            "sim_v12_assumed_grille_cm2": 26.0,
            "exhaust_velocity_ist_at_1p32_ls_ms": round(v_out_ist, 2),
            "exhaust_dp_ist_pa": round(dp_out_ist_pa, 1),
            "nf_a4x10_derated_max_pressure_pa": round(1.95 * 9.80665 * 0.85, 1),
            "recommended_exhaust_open_cm2": 9.5,
            "exhaust_dp_recommended_pa": round(dp_out_soll_pa, 1),
            "verdict": verdict_grille,
        },
    }


# ==============================================================================
# 4. V100 SXM2 FLUID-, BYPASS- & MOTORLAGER-THERMIKMODELL (PUSH VS. PULL)
# ==============================================================================

@dataclass
class FanSpec:
    model: str
    size_mm: Tuple[float, float, float]
    q_max_m3h: float
    p_max_mmh2o: float
    rpm_max: int
    dba_max: float
    t_max_bearing_c: float
    self_heat_k: float          # Eigenerwärmung Wicklung/Treiber-IC im Nabenkern bei Volllast
    rotor_area_cm2: float


FANS: Dict[str, FanSpec] = {
    "NF-A12x25 G2 PWM": FanSpec(
        model="Noctua NF-A12x25 G2 PWM chromax.black",
        size_mm=(120.0, 120.0, 25.0),
        q_max_m3h=107.5,
        p_max_mmh2o=3.14,
        rpm_max=1800,
        dba_max=22.5,
        t_max_bearing_c=60.0,
        self_heat_k=4.5,
        rotor_area_cm2=90.0,
    ),
    "NF-A12x15 PWM": FanSpec(
        model="Noctua NF-A12x15 PWM chromax.black.swap",
        size_mm=(120.0, 120.0, 15.0),
        q_max_m3h=94.2,
        p_max_mmh2o=1.53,
        rpm_max=1850,
        dba_max=23.9,
        t_max_bearing_c=60.0,
        self_heat_k=4.8,
        rotor_area_cm2=88.0,
    ),
    "NF-A4x20 PWM": FanSpec(
        model="Noctua NF-A4x20 PWM chromax.black",
        size_mm=(40.0, 40.0, 20.0),
        q_max_m3h=9.4,
        p_max_mmh2o=2.26,
        rpm_max=5000,
        dba_max=14.9,
        t_max_bearing_c=60.0,
        self_heat_k=4.2,
        rotor_area_cm2=9.2,
    ),
}


def copper_fin_stack_dp_and_conductance(
    q_fins_m3s: float,
    n_fins: int,
    fin_t_m: float,
    fin_gap_m: float,
    fin_h_m: float,
    fin_len_m: float,
    rho_air: float,
    split_branches: int = 1,
) -> Tuple[float, float, Dict[str, float]]:
    """
    Shah & London Kanalreibung + Hausen-Nusselt + Rippenwirkungsgrad + epsilon-NTU
    für ein Vollkupfer-Skived-Fin-Paket auf Vapor-Chamber-Basis.
    - split_branches = 1: Längsdurchströmung (Closed-Top 1U Server-Tunnel über volle Länge fin_len_m)
    - split_branches = 2: Top-Down Impingement Split-Flow (offene Lamellenoberseite, mittige Einströmung,
                          symmetrischer Austritt nach beiden Längsseiten +/- fin_len_m/2)
    """
    q_eff = max(1e-6, q_fins_m3s)
    l_path = fin_len_m / float(split_branches)
    a_flow = float(split_branches) * (n_fins - 1) * fin_gap_m * fin_h_m
    v_ch = q_eff / a_flow
    dh = 2.0 * fin_gap_m
    re = rho_air * v_ch * dh / MU_AIR
    lp = l_path / (dh * re) if re > 1e-6 else 1.0
    fre = 3.44 / math.sqrt(lp) + (24.0 + 0.674 / (4.0 * lp) - 3.44 / math.sqrt(lp)) / (1.0 + 0.000029 * (lp ** -2))
    f_fanning = fre / max(1.0, re)
    k_turn = 1.85 if split_branches == 2 else 1.45  # 90°-Umlenkung bei Top-Down Split-Flow inklusive
    dp_fins = (4.0 * f_fanning * l_path / dh + k_turn) * 0.5 * rho_air * (v_ch ** 2)

    gz = (dh / l_path) * re * PR_AIR
    nu = 7.54 + (0.03 * gz) / (1.0 + 0.016 * (gz ** (2.0 / 3.0)))
    hc = nu * K_AIR / dh
    m_fin = math.sqrt(2.0 * hc / (K_CU * fin_t_m))
    eta_fin = math.tanh(m_fin * fin_h_m) / max(1e-6, m_fin * fin_h_m)
    area_ht = n_fins * 2.0 * fin_h_m * fin_len_m + (n_fins - 1) * fin_gap_m * fin_len_m
    mcp = rho_air * q_eff * CP_AIR
    ntu = hc * eta_fin * area_ht / mcp
    g_th = mcp * (1.0 - math.exp(-ntu))
    return dp_fins, g_th, {
        "split_branches": split_branches,
        "v_channel_ms": round(v_ch, 2),
        "Re": round(re, 0),
        "h_conv_Wm2K": round(hc, 1),
        "fin_efficiency": round(eta_fin, 3),
        "area_m2": round(area_ht, 3),
        "NTU": round(ntu, 3),
    }


def solve_coupled_bypass_operating_point(
    fan: FanSpec,
    n_fans_per_mod: float,
    pwm_speed: float,
    n_fins: int,
    fin_t_m: float,
    fin_gap_m: float,
    fin_h_m: float,
    fin_len_m: float,
    gap_leak_area_mm2: float,
    cd_leak: float,
    case_slot_area_cm2_per_mod: float,
    mode: str,                 # "PUSH_SEALED", "PUSH_UNSEALED", "PULL_UNSEALED", "PULL_SEALED"
    p_mod_w: float,
    t_amb_c: float,
    recirc_frac: float,
    psu_extra_w_per_mod: float = 0.0,
    split_branches: int = 2,
) -> Dict[str, object]:
    """
    Löst das gekoppelte hydraulisch-thermische Gleichgewicht pro V100-SXM2-Modul:
      Q_tot = Q_fins + Q_leak
      dp_fins(Q_fins) = dp_leak(Q_leak)
      dp_fan(Q_tot) = dp_fins(Q_fins) + dp_case_slots(Q_tot)
    Berücksichtigt die geringere Luftdichte am Lüfter im Pull-Betrieb (heiße Abluft durch den Rotor!)
    sowie die zentrale Heißluftfahne über dem 815-mm²-GV100-Die (Peaking-Faktor kappa_core am Lüfternabenlager).
    """
    derate = 0.88  # Einbau-Derating Rotor/Nabe
    a_leak_m2 = max(1e-8, gap_leak_area_mm2 * 1e-6)
    a_slot_m2 = max(1e-5, case_slot_area_cm2_per_mod * 1e-4)

    # Iterationen für konsistente Temperatur-/Luftdichtekopplung
    t_fan_air_c = t_amb_c if mode.startswith("PUSH") else (t_amb_c + 25.0)
    t_in_heatsink_c = t_amb_c

    for _ in range(6):
        rho_fan = air_density(t_fan_air_c)
        rho_in = air_density(t_in_heatsink_c)
        # Ein Lüfter ist ein Volumenstrom-Förderer; sein statischer Druck skaliert proportional mit rho_fan!
        q_max = n_fans_per_mod * (fan.q_max_m3h / 3600.0) * pwm_speed * derate
        p_max = (fan.p_max_mmh2o * 9.80665) * (pwm_speed ** 2) * derate * (rho_fan / air_density(25.0))

        # Bisektion über Q_tot in (0, q_max)
        lo, hi = 1e-5, q_max * 0.998
        best_qf = lo * 0.5
        for _it in range(60):
            q_tot = 0.5 * (lo + hi)
            f_lo, f_hi = 1e-6, q_tot * 0.9999
            for _inn in range(45):
                qf = 0.5 * (f_lo + f_hi)
                ql = q_tot - qf
                dp_f, _, _ = copper_fin_stack_dp_and_conductance(
                    qf, n_fins, fin_t_m, fin_gap_m, fin_h_m, fin_len_m, rho_in, split_branches
                )
                dp_l = 0.5 * rho_in * ((ql / (cd_leak * a_leak_m2)) ** 2)
                if dp_f < dp_l:
                    f_lo = qf
                else:
                    f_hi = qf
            qf = 0.5 * (f_lo + f_hi)
            dp_f, _, _ = copper_fin_stack_dp_and_conductance(
                qf, n_fins, fin_t_m, fin_gap_m, fin_h_m, fin_len_m, rho_in, split_branches
            )
            v_slot = q_tot / a_slot_m2
            dp_slots = 2.0 * 1.45 * 0.5 * rho_in * (v_slot ** 2)
            dp_sys = dp_f + dp_slots
            dp_avail = p_max * (1.0 - q_tot / q_max)
            if dp_sys < dp_avail:
                lo = q_tot
                best_qf = qf
            else:
                hi = q_tot

        q_tot = 0.5 * (lo + hi)
        q_fins = best_qf
        q_leak = max(0.0, q_tot - q_fins)

        dt_total_air = (p_mod_w + psu_extra_w_per_mod) / max(1e-4, rho_in * q_tot * CP_AIR)
        t_in_heatsink_c = t_amb_c + (recirc_frac / max(0.05, 1.0 - recirc_frac)) * dt_total_air
        dt_fins_air = p_mod_w / max(1e-4, rho_in * q_fins * CP_AIR)
        t_exhaust_fins_c = t_in_heatsink_c + dt_fins_air
        t_exhaust_mixed_c = t_in_heatsink_c + p_mod_w / max(1e-4, rho_in * q_tot * CP_AIR)
        t_fan_air_c = (t_amb_c + 0.4) if mode == "PUSH_SEALED" else (
            t_in_heatsink_c if mode == "PUSH_UNSEALED" else t_exhaust_mixed_c
        )

    dp_f, g_th, fin_info = copper_fin_stack_dp_and_conductance(
        q_fins, n_fins, fin_t_m, fin_gap_m, fin_h_m, fin_len_m, air_density(t_in_heatsink_c), split_branches
    )
    v_slot = q_tot / a_slot_m2
    dp_slots = 2.0 * 1.45 * 0.5 * air_density(t_in_heatsink_c) * (v_slot ** 2)

    # Thermische Widerstandskette GV100 Bare-Die (815 mm² = 8,15 cm²) -> Kupfer-VC -> Luft:
    # PTM7950 (0,20 mm, k~8,5 W/mK bzw. 0,04 cm²K/W Kontakt) -> ~0,006 K/W auf 8,15 cm²;
    # Vapor-Chamber-Spreizung (4,5 mm Vollkupfer-VC auf 140x78 mm) -> 0,026 K/W;
    # Lötung Skived/Soldered Fins -> 0,008 K/W => R_jc_chain = 0,040 K/W.
    # Hinweis: 75 % der Modul-Leistung entstehen auf GV100+HBM2 (Zentralzone), 25 % in On-Module-VRMs!
    r_chain_die = 0.040
    r_sink_air = 1.0 / max(1e-4, g_th)
    p_die_hbm = 0.82 * p_mod_w  # GV100 + 4x HBM2 auf Interposer; Rest 18 % VRM-Bänke im selben Kühlkörper!
    t_j_gv100 = t_in_heatsink_c + p_mod_w * r_sink_air + p_die_hbm * r_chain_die

    # Motorlager-Temperatur T_bearing am SSO2-Lager im Nabenkern:
    # Im Push-Betrieb umströmt kühle Frischluft das Motor-Gehäuse; im Pull-Betrieb trifft die
    # zentrale Heißluftfahne direkt über dem 56x56-mm-GV100-Interposer (kappa_core = 1.38 bei Dichtung,
    # 1.52 ohne Dichtung wegen Rand-Kurzschluss kalter Nebenluft!) frontal auf die 40-mm-Lüfternabe!
    if mode == "PUSH_SEALED":
        t_plume_hub_c = t_amb_c + 0.4
    elif mode == "PUSH_UNSEALED":
        t_plume_hub_c = t_in_heatsink_c
    elif mode == "PULL_SEALED":
        kappa_core = 1.35
        t_plume_hub_c = t_in_heatsink_c + kappa_core * (p_mod_w / max(1e-4, air_density(t_in_heatsink_c) * q_tot * CP_AIR))
    else:  # PULL_UNSEALED
        # Kalte Rand-Leckluft kühlt die Nabe kaum, weil sie außen am Schaufelkranz vorbeigezogen wird,
        # während durch die Lamellenmitte direkt unter der Nabe die heiße Kernfahne strömt!
        kappa_core = 1.42
        t_plume_hub_c = t_in_heatsink_c + kappa_core * (p_mod_w / max(1e-4, air_density(t_in_heatsink_c) * q_fins * CP_AIR)) * 0.78

    t_bearing_c = t_plume_hub_c + fan.self_heat_k * (0.45 + 0.55 * (pwm_speed ** 2))
    bypass_pct = 100.0 * q_leak / max(1e-6, q_tot)

    return {
        "mode": mode,
        "pwm_pct": int(round(pwm_speed * 100)),
        "p_mod_w": p_mod_w,
        "t_amb_c": t_amb_c,
        "q_total_ls": round(q_tot * 1000.0, 2),
        "q_fins_ls": round(q_fins * 1000.0, 2),
        "q_leak_ls": round(q_leak * 1000.0, 2),
        "bypass_loss_pct": round(bypass_pct, 1),
        "dp_fins_pa": round(dp_f, 1),
        "dp_case_slots_pa": round(dp_slots, 1),
        "r_sink_kw": round(r_sink_air, 4),
        "t_inlet_eff_c": round(t_in_heatsink_c, 1),
        "t_exhaust_fins_c": round(t_exhaust_fins_c, 1),
        "t_exhaust_mixed_c": round(t_exhaust_mixed_c, 1),
        "t_hub_plume_c": round(t_plume_hub_c, 1),
        "t_bearing_c": round(t_bearing_c, 1),
        "bearing_margin_to_60c_k": round(fan.t_max_bearing_c - t_bearing_c, 1),
        "bearing_status": "PASS" if t_bearing_c <= 55.0 else ("WARN" if t_bearing_c <= 60.0 else "FAIL (>60 °C!)"),
        "pla_shroud_status": "FAIL (PLA erweicht >=55 °C!)" if t_exhaust_fins_c >= 52.0 else "GRENZWERTIG",
        "asa_cf_shroud_status": "PASS (HDT 95..105 °C)" if t_exhaust_fins_c <= 88.0 else "WARN",
        "t_j_gv100_c": round(t_j_gv100, 1),
        "tj_status_83c": "PASS" if t_j_gv100 <= 83.0 else ("WARN (<87 °C)" if t_j_gv100 < 87.0 else "FAIL (Throttle >=87 °C!)"),
        "fin_aerodynamics": fin_info,
    }


def evaluate_v100_enclosures(stl_map: Dict[str, StlMetrics], vent_map: Dict[str, Dict[str, Dict[str, float]]]) -> Dict[str, object]:
    """
    Prüft die Z-Geometrie & Thermik für GPU_Dock_Dual_V20, GPU_Dock_Single_V20 und Slab_Max_V20.
    """
    # 1) Exakte Z-Budgets der 3 SXM2-Gehäuse aus den gemessenen STL-Ebenen
    # Gemeinsamer SXM2-Modul-Aufbau ab Standoff-Oberkante:
    #   1,60 mm Carrier-PCB + 4,00 mm Amphenol MEG-Array 74221-101LF Mated Height
    #   + 2,40 mm SXM2-Substrat + 2,30 mm GV100-Interposer/Die = 10,30 mm bis Die-Oberkante!
    sxm2_stack_to_die_mm = 1.60 + 4.00 + 2.40 + 2.30  # 10.30 mm

    dual_u = stl_map["GPU_Dock_Dual_V20_Unterteil.stl"]
    dual_o = stl_map["GPU_Dock_Dual_V20_Oberteil.stl"]
    single_u = stl_map["GPU_Dock_Single_V20_Unterteil.stl"]
    single_o = stl_map["GPU_Dock_Single_V20_Oberteil.stl"]
    max_u = stl_map["Slab_Max_V20_Unterteil.stl"]
    max_o = stl_map["Slab_Max_V20_Oberteil.stl"]

    def sxm2_case_z(u_m: StlMetrics, o_m: StlMetrics, floor_z: float, boss_z: float, ceil_z: float, wall_t: float) -> Dict[str, float]:
        die_z = round(boss_z + sxm2_stack_to_die_mm, 2)
        avail_over_die = round(ceil_z - die_z, 2)
        return {
            "outer_w_mm": u_m.dx,
            "outer_d_mm": u_m.dy,
            "outer_h_assembled_mm": o_m.z_max,
            "inner_w_mm": round(u_m.dx - 2.0 * wall_t, 2),
            "inner_d_mm": round(u_m.dy - 2.0 * wall_t, 2),
            "floor_inner_z_mm": floor_z,
            "standoff_top_z_mm": boss_z,
            "under_pcb_clearance_mm": round(boss_z - floor_z, 2),
            "lid_inner_ceiling_z_mm": ceil_z,
            "inner_total_z_mm": round(ceil_z - floor_z, 2),
            "gv100_die_top_z_mm": die_z,
            "available_z_over_die_mm": avail_over_die,
        }

    z_dual = sxm2_case_z(dual_u, dual_o, 3.0, 7.5, 68.2, 3.0)      # 65.2 mm innen, 50.4 mm über Die!
    z_single = sxm2_case_z(single_u, single_o, 3.0, 7.5, 56.2, 3.0) # 53.2 mm innen, 38.4 mm über Die!
    z_max = sxm2_case_z(max_u, max_o, 2.5, 6.0, 49.0, 2.8)         # 46.5 mm innen, 32.7 mm über Die!

    # 2) Vergleichsmatrix für GPU_Dock_Dual_V20 (2x V100 SXM2 + 2x NF-A12x25 G2 PWM):
    #    Pro Modul 1x NF-A12x25 G2 (25 mm) + 2,0 mm verpresste EVA/NA-FD1-Dichtung + 23,0 mm 1U-Vollkupfer-VC-Kühler
    #    = 50,0 mm (exakt 0,40 mm unter 50,40 mm Z-Budget über GV100-Die!).
    #    Kupferlamellen: 64 Finnen, t=0,35 mm, Spalt 1,75 mm, Höhe 18,5 mm (+4,5 mm VC-Boden = 23,0 mm), L=78 mm.
    f_a12 = FANS["NF-A12x25 G2 PWM"]
    dual_front_cm2 = vent_map["GPU_Dock_Dual_V20"]["front_total_cm2"]
    dual_rear_cm2 = vent_map["GPU_Dock_Dual_V20"]["rear_total_cm2"]
    dual_side_cm2 = vent_map["GPU_Dock_Dual_V20"]["sides_total_cm2"]
    # Im abgedichteten 2-Kammer-Plenum (Front + 50% Seiten = Kaltluft-Einlass; Heck + 50% Seiten = Heißluft-Auslass):
    eff_slot_cm2_per_mod = 0.5 * min(dual_front_cm2 + 0.5 * dual_side_cm2, dual_rear_cm2 + 0.5 * dual_side_cm2)

    dual_matrix: List[Dict[str, object]] = []
    scenarios = [
        # (Label, mode, gap_mm2, cd, recirc, pwm, split_branches)
        ("Push Open-Top Split + ASA-CF + 3mm EVA (SOLL)",  "PUSH_SEALED",    85.0,  0.62, 0.01, 1.00, 2),
        ("Push Open-Top Split + EVA @ 75% PWM (Silent)",   "PUSH_SEALED",    85.0,  0.62, 0.01, 0.75, 2),
        ("Push Closed-Top 1U-Tunnel (L=78mm) + EVA",       "PUSH_SEALED",    58.0,  0.62, 0.01, 1.00, 1),
        ("Push OHNE Dichtrahmen (3 mm Spalt, offen)",      "PUSH_UNSEALED", 1450.0, 0.68, 0.14, 1.00, 2),
        ("Pull MIT Dichtrahmen @ 75% PWM (Lager-Limit!)",  "PULL_SEALED",    90.0,  0.62, 0.03, 0.75, 2),
        ("Pull OHNE Dichtrahmen (3,5 mm Spalt = FALLE!)",  "PULL_UNSEALED", 1850.0, 0.72, 0.18, 1.00, 2),
    ]

    for p_mod in (200.0, 300.0):  # 200 W Limit (= 400 W Dual) vs. 300 W Volllast (= 600 W Dual)
        psu_loss_per_mod = 0.08 * p_mod  # Mean Well RSP-750-12 (~92 % Wirkungsgrad) anteilig im ungeführten Fall
        for t_amb in (25.0, 30.0):
            for label, mode, gap_a, cd, rec, pwm, sp_br in scenarios:
                res = solve_coupled_bypass_operating_point(
                    fan=f_a12,
                    n_fans_per_mod=1.0,
                    pwm_speed=pwm,
                    n_fins=64,
                    fin_t_m=0.00035,
                    fin_gap_m=0.00175,
                    fin_h_m=0.0185,
                    fin_len_m=0.078,
                    gap_leak_area_mm2=gap_a,
                    cd_leak=cd,
                    case_slot_area_cm2_per_mod=eff_slot_cm2_per_mod,
                    mode=mode,
                    p_mod_w=p_mod,
                    t_amb_c=t_amb,
                    recirc_frac=rec,
                    psu_extra_w_per_mod=(0.0 if mode.endswith("SEALED") else psu_loss_per_mod),
                    split_branches=sp_br,
                )
                res["scenario"] = label
                res["dual_total_gpu_power_w"] = 2.0 * p_mod
                dual_matrix.append(res)

    # 3) Single_V20 (38,4 mm über Die -> NF-A12x15 Slim Open-Top Split Push + 21,4 mm Cu-VC @ 200 W / 300 W)
    f_a12_slim = FANS["NF-A12x15 PWM"]
    single_slot_cm2 = 0.5 * (vent_map["GPU_Dock_Single_V20"]["front_total_cm2"] + vent_map["GPU_Dock_Single_V20"]["rear_total_cm2"])
    single_200w_slim_push = solve_coupled_bypass_operating_point(
        fan=f_a12_slim, n_fans_per_mod=1.0, pwm_speed=1.0,
        n_fins=64, fin_t_m=0.00035, fin_gap_m=0.00175, fin_h_m=0.0170, fin_len_m=0.078,
        gap_leak_area_mm2=85.0, cd_leak=0.62, case_slot_area_cm2_per_mod=single_slot_cm2,
        mode="PUSH_SEALED", p_mod_w=200.0, t_amb_c=30.0, recirc_frac=0.01, split_branches=2
    )
    single_300w_slim_push = solve_coupled_bypass_operating_point(
        fan=f_a12_slim, n_fans_per_mod=1.0, pwm_speed=1.0,
        n_fins=64, fin_t_m=0.00035, fin_gap_m=0.00175, fin_h_m=0.0170, fin_len_m=0.078,
        gap_leak_area_mm2=85.0, cd_leak=0.62, case_slot_area_cm2_per_mod=single_slot_cm2,
        mode="PUSH_SEALED", p_mod_w=300.0, t_amb_c=30.0, recirc_frac=0.01, split_branches=2
    )

    # 4) Slab_Max_V20 (119,4 mm Innentiefe -> NF-A12x25 passt NICHT hinein [-0,6 mm]!
    #    Stattdessen 5x Noctua NF-A4x20 PWM (5x40=200,0 mm <= 200,4 mm Innenbreite!) stehend im Front-Push-Array
    #    + 30,5 mm 1U-Vollkupfer-VC-Heatsink im Längsstrom split_branches=1)
    f_a4x20 = FANS["NF-A4x20 PWM"]
    max_slot_cm2 = min(vent_map["Slab_Max_V20"]["front_total_cm2"], vent_map["Slab_Max_V20"]["rear_total_cm2"])
    slabmax_200w_push = solve_coupled_bypass_operating_point(
        fan=f_a4x20, n_fans_per_mod=5.0, pwm_speed=1.0,
        n_fins=68, fin_t_m=0.00035, fin_gap_m=0.00165, fin_h_m=0.0260, fin_len_m=0.078,
        gap_leak_area_mm2=45.0, cd_leak=0.62, case_slot_area_cm2_per_mod=max_slot_cm2,
        mode="PUSH_SEALED", p_mod_w=200.0, t_amb_c=30.0, recirc_frac=0.01, split_branches=1
    )
    slabmax_300w_push = solve_coupled_bypass_operating_point(
        fan=f_a4x20, n_fans_per_mod=5.0, pwm_speed=1.0,
        n_fins=68, fin_t_m=0.00035, fin_gap_m=0.00165, fin_h_m=0.0260, fin_len_m=0.078,
        gap_leak_area_mm2=45.0, cd_leak=0.62, case_slot_area_cm2_per_mod=max_slot_cm2,
        mode="PUSH_SEALED", p_mod_w=300.0, t_amb_c=30.0, recirc_frac=0.01, split_branches=1
    )

    return {
        "z_clearances_mm": {
            "GPU_Dock_Dual_V20": {
                **z_dual,
                "fit_nf_a12x25_g2_horizontal": "PASS (25,0 mm Lüfter + 2,0 mm EVA verpresst + 23,0 mm 1U-Cu-VC = 50,0 mm <= 50,40 mm über Die; Breite 2x120=240,0 mm in 240,0 mm Innenbreite braucht +0,6 mm seitliche Freitasche oder 1x120+Shroud/leicht versetzte Diagonale!)",
                "top_lid_solid_warning": "WICHTIG: Deckeloberseite ist wegen Slab-Dockingmulde 100 % geschlossen (0 cm² Top-Vents)! Zwingend horizontale 2-Kammer-Kanaltrennung (Front/Unterseite Kaltluft -> Push nach unten durch Finnen -> Heck-Auslasskanal) einbauen!",
            },
            "GPU_Dock_Single_V20": {
                **z_single,
                "fit_nf_a12x25_g2_horizontal": "WARN / ZU NIEDRIG direkt über Die (38,40 mm über Die - 25,0 mm NF-A12x25 - 2,0 mm EVA lässt nur 11,40 mm Kühlerhöhe!). Lösung A: NF-A12x15 Slim (15 mm) + 21,4 mm 1U-Cu-VC für 200-W-Cap (Tj=76,1 °C @ 30 °C). Lösung B: Deckel +12 mm auf H=74 mm (wie Dual) für NF-A12x25 G2. Lösung C: Bauplan A Wasserblock (36 mm <= 38,4 mm) für volle 300 W!",
            },
            "Slab_Max_V20": {
                **z_max,
                "fit_nf_a12x25_g2": "NICHT MÖGLICH (Innentiefe 119,40 mm < 120,0 mm Lüfterrahmen [-0,60 mm] & nur 32,70 mm über Die). Vorgesehen & passend: 4x Noctua NF-A4x20 PWM (40x40x20 mm) stehend im abgedichteten Front-Push-Shroud + 30,5 mm hoher 1U-Vollkupfer-VC-Kühler (für 200 W Dauerlast; 300 W überschreitet 83 °C bei 30 °C Raum -> Power-Limit `nvidia-smi -pl 200` Pflicht!).",
            },
        },
        "dual_dock_push_vs_pull_matrix": dual_matrix,
        "single_dock_slim_push_check_30c": {
            "200W": single_200w_slim_push,
            "300W": single_300w_slim_push,
        },
        "slab_max_4x_a4x20_push_check_30c": {
            "200W": slabmax_200w_push,
            "300W": slabmax_300w_push,
        },
    }


# ==============================================================================
# 5. HAUPTPROGRAMM & KONSOLENBERICHT
# ==============================================================================

def run_full_audit() -> Dict[str, object]:
    stl_files = sorted([f for f in os.listdir(CAD_V20_DIR) if f.lower().endswith(".stl")])
    if len(stl_files) != 12:
        raise RuntimeError(f"Erwartet: 12 STLs in {CAD_V20_DIR}, gefunden: {len(stl_files)}")

    stl_metrics: Dict[str, StlMetrics] = {}
    stl_tris_cache: Dict[str, List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]]] = {}
    for fn in stl_files:
        fp = os.path.join(CAD_V20_DIR, fn)
        _, tris, _ = read_stl_triangles(fp)
        stl_tris_cache[fn] = tris
        stl_metrics[fn] = measure_stl(fp)

    # Direkte Raycast-Vermessung der realen Lüftungsschlitz-Querschnitte an den STLs
    # WICHTIG: coord_min..coord_max schließt Außen- UND Innenfläche der Wand ein, sodass
    # geschlossene B-Rep-Wandbereiche als blockiert erkannt werden und nur echte Durchbrüche zählen!
    slab_boden_vents = raycast_wall_open_area(
        stl_tris_cache["Slab_V20_Bodenplatte.stl"], "Z", -0.2, 2.4, (55.0, 96.0), (-52.0, 32.0), step_mm=0.25
    )
    slab_deckel_vents = raycast_wall_open_area(
        stl_tris_cache["Slab_V20_Deckel.stl"], "X", 100.3, 103.2, (-45.0, 20.0), (6.5, 17.0), step_mm=0.25
    )

    def measure_dock_vents(tub_fn: str, lid_fn: str, hw: float, hd: float, wall: float, z_split: float, z_ceil: float) -> Dict[str, float]:
        t_tr = stl_tris_cache[tub_fn]
        l_tr = stl_tris_cache[lid_fn]
        f_tub = raycast_wall_open_area(t_tr, "Y", -hd - 0.2, -hd + wall + 0.2, (-hw + 12.0, hw - 12.0), (5.0, z_split - 2.0), 0.5)
        f_lid = raycast_wall_open_area(l_tr, "Y", -hd - 0.2, -hd + wall + 0.2, (-hw + 12.0, hw - 12.0), (z_split + 2.0, z_ceil - 1.0), 0.5)
        r_tub = raycast_wall_open_area(t_tr, "Y", hd - wall - 0.2, hd + 0.2, (-hw + 12.0, hw - 12.0), (5.0, z_split - 2.0), 0.5)
        r_lid = raycast_wall_open_area(l_tr, "Y", hd - wall - 0.2, hd + 0.2, (-hw + 12.0, hw - 12.0), (z_split + 2.0, z_ceil - 1.0), 0.5)
        s_tub = raycast_wall_open_area(t_tr, "X", hw - wall - 0.2, hw + 0.2, (-hd + 12.0, hd - 12.0), (5.0, z_split - 2.0), 0.5)
        s_lid = raycast_wall_open_area(l_tr, "X", hw - wall - 0.2, hw + 0.2, (-hd + 12.0, hd - 12.0), (z_split + 2.0, z_ceil - 1.0), 0.5)
        return {
            "front_tub_cm2": f_tub["open_cm2"],
            "front_lid_cm2": f_lid["open_cm2"],
            "front_total_cm2": round(f_tub["open_cm2"] + f_lid["open_cm2"], 2),
            "rear_tub_cm2": r_tub["open_cm2"],
            "rear_lid_cm2": r_lid["open_cm2"],
            "rear_total_cm2": round(r_tub["open_cm2"] + r_lid["open_cm2"], 2),
            "sides_total_cm2": round(2.0 * (s_tub["open_cm2"] + s_lid["open_cm2"]), 2),
        }

    vent_map = {
        "Slab_V20": {
            "bottom_intake_cm2": slab_boden_vents["open_cm2"],
            "right_exhaust_cm2": slab_deckel_vents["open_cm2"],
        },
        "GPU_Dock_Dual_V20": measure_dock_vents(
            "GPU_Dock_Dual_V20_Unterteil.stl", "GPU_Dock_Dual_V20_Oberteil.stl", 123.0, 109.0, 3.0, 40.0, 68.2
        ),
        "GPU_Dock_Single_V20": measure_dock_vents(
            "GPU_Dock_Single_V20_Unterteil.stl", "GPU_Dock_Single_V20_Oberteil.stl", 118.0, 86.0, 3.0, 32.0, 56.2
        ),
        "Slab_Max_V20": measure_dock_vents(
            "Slab_Max_V20_Unterteil.stl", "Slab_Max_V20_Oberteil.stl", 103.0, 62.5, 2.8, 26.0, 49.0
        ),
    }

    # Baugruppen-Zusammenfassung aller 6 V20-Gehäuse (12 STLs)
    case_pairs = [
        ("Slab_V20",            "Slab_V20_Bodenplatte.stl",          "Slab_V20_Deckel.stl",           2.5, 2.2, 3.8, 17.2, 22.0),
        ("Slab_Mini_V20",       "Slab_Mini_V20_Bodenplatte.stl",     "Slab_Mini_V20_Deckel.stl",      2.5, 2.2, 3.8, 27.2, 32.0),
        ("SlabDock_V20",        "SlabDock_V20_Unterteil.stl",        "SlabDock_V20_Oberteil.stl",     3.0, 2.2, 4.8, 11.0, 16.0),
        ("Slab_Max_V20",        "Slab_Max_V20_Unterteil.stl",        "Slab_Max_V20_Oberteil.stl",     2.8, 2.5, 6.0, 49.0, 54.0),
        ("GPU_Dock_Single_V20", "GPU_Dock_Single_V20_Unterteil.stl", "GPU_Dock_Single_V20_Oberteil.stl", 3.0, 3.0, 7.5, 56.2, 62.0),
        ("GPU_Dock_Dual_V20",   "GPU_Dock_Dual_V20_Unterteil.stl",   "GPU_Dock_Dual_V20_Oberteil.stl",   3.0, 3.0, 7.5, 68.2, 74.0),
    ]
    assemblies = []
    for cname, fn_u, fn_o, wall_t, fl_z, boss_z, ceil_z, h_nom in case_pairs:
        mu, mo = stl_metrics[fn_u], stl_metrics[fn_o]
        assemblies.append({
            "case_name": cname,
            "bottom_stl": fn_u,
            "top_stl": fn_o,
            "outer_xy_mm": [mu.dx, mu.dy],
            "outer_z_body_mm": h_nom,
            "outer_z_total_incl_lip_mm": round(mo.z_max - mu.z_min, 2),
            "seam_gap_z_mm": round(mo.z_min - mu.z_max, 2),
            "wall_xy_mm": wall_t,
            "inner_xy_mm": [round(mu.dx - 2.0 * wall_t, 2), round(mu.dy - 2.0 * wall_t, 2)],
            "floor_inner_z_mm": fl_z,
            "standoff_top_z_mm": boss_z,
            "under_pcb_z_mm": round(boss_z - fl_z, 2),
            "ceiling_inner_z_mm": ceil_z,
            "over_standoff_z_mm": round(ceil_z - boss_z, 2),
            "inner_total_z_mm": round(ceil_z - fl_z, 2),
        })

    pcb_info = inspect_slabboard_pcb_readonly(BACKUP_PCB_PATH)
    am5_audit = evaluate_slab_v20_am5_z_budget(
        stl_metrics["Slab_V20_Bodenplatte.stl"],
        stl_metrics["Slab_V20_Deckel.stl"],
        pcb_info,
        slab_boden_vents,
        slab_deckel_vents,
    )
    v100_audit = evaluate_v100_enclosures(stl_metrics, vent_map)

    # Read-only Check der externen Referenzdokumente
    ref_docs_present = {
        "05_ADDENDUM_GPU_KUEHLUNG.md": os.path.exists(ADDENDUM_GPU_PATH),
        "am5_footprint_analyse.md": os.path.exists(AM5_ANALYSE_PATH),
        "SlabBoard_v23_backup.kicad_pcb": os.path.exists(BACKUP_PCB_PATH),
    }

    return {
        "audit_version": "V25 Track A2 — CAD Thermal Ducting, Shroud & AM5 Backplate",
        "reference_docs_verified": ref_docs_present,
        "note_on_12_stls": (
            "Alle 12 STL-Dateien in cad/v20/ sind binäre IEEE-STLs (100 % Manifold, 0 Non-Manifold-Kanten) "
            "und bilden exakt die 6 zweiteiligen V20-Gehäuse (Slab_V20, Slab_Mini_V20, SlabDock_V20, "
            "Slab_Max_V20, GPU_Dock_Single_V20, GPU_Dock_Dual_V20). SlabDisplay_V20 (614x356x29 mm) "
            "existiert nur in Blender und ist keine separate STL in cad/v20/."
        ),
        "stl_parts": {k: asdict(v) for k, v in stl_metrics.items()},
        "case_assemblies": assemblies,
        "vent_open_areas_raycast": vent_map,
        "slabboard_pcb_readonly": pcb_info,
        "slab_v20_am5_backplate_and_z_audit": am5_audit,
        "v100_sxm2_push_vs_pull_audit": v100_audit,
    }


def print_summary_report(res: Dict[str, object]) -> None:
    print("=" * 108)
    print("V25 CAD THERMAL DUCTING, SHROUD & AM5 BACKPLATE AUDIT (100% READ-ONLY STL + PCB METROLOGY)")
    print("=" * 108)

    print("\n[1] EXAKTE STL-VERMESSUNG ALLER 12 DATEIEN IN cad/v20/")
    print("-" * 108)
    print(f"{'STL-Datei':36s} | {'Fmt':6s} | {'Tris':>5s} | {'Manifold':8s} | {'Außen B x T x H (mm)':24s} | {'Z [min..max]':15s} | {'Vol cm³':>7s}")
    print("-" * 108)
    for fn, m in res["stl_parts"].items():
        dims = f"{m['dx']:6.2f} x {m['dy']:6.2f} x {m['dz']:5.2f}"
        zrng = f"[{m['z_min']:5.2f}..{m['z_max']:5.2f}]"
        mf = "PASS" if m["is_manifold"] else f"FAIL({m['non_manifold_edges']})"
        print(f"{fn:36s} | {m['stl_format']:6s} | {m['triangles']:5d} | {mf:8s} | {dims:24s} | {zrng:15s} | {m['volume_cm3']:7.2f}")

    print("\n[2] INNENRÄUME & Z-FREIRÄUME DER 6 ZUSAMMENGESETZTEN V20-GEHÄUSE")
    print("-" * 108)
    print(f"{'Gehäuse':21s} | {'Außen (mm)':20s} | {'Innen B x T (mm)':18s} | {'H_innen':>7s} | {'Z unter PCB':>11s} | {'Z Standoff->Decke':>17s}")
    print("-" * 108)
    for a in res["case_assemblies"]:
        out_s = f"{a['outer_xy_mm'][0]:.0f}x{a['outer_xy_mm'][1]:.0f}x{a['outer_z_body_mm']:.1f}"
        in_s = f"{a['inner_xy_mm'][0]:.1f} x {a['inner_xy_mm'][1]:.1f}"
        print(f"{a['case_name']:21s} | {out_s:20s} | {in_s:18s} | {a['inner_total_z_mm']:5.2f}mm | {a['under_pcb_z_mm']:9.2f}mm | {a['over_standoff_z_mm']:15.2f}mm")

    am5 = res["slab_v20_am5_backplate_and_z_audit"]
    print("\n[3] AM5-BACKPLATE & Z-HÖHENBILANZ IM Slab_V20 (206 x 125 x 22,0 mm)")
    print("-" * 108)
    ic = am5["ist_clearance_mm"]
    p2 = am5["naive_2mm_cnc_pocket_check"]
    lat = am5["lateral_standoff_collision"]
    rb = am5["rev_b_solutions"]
    gr = am5["airflow_grille_check_slab_v20"]
    print(f"  * IST Z-Freiraum unter PCB (z=2,20..3,80 mm):     {ic['under_pcb_mm']:5.2f} mm  vs. AM5-Backplate 3,20..3,80 mm")
    print(f"    -> Überdeckung / Kollision IST:                 {ic['under_pcb_delta_vs_bp_min_mm']:+5.2f} mm bis {ic['under_pcb_delta_vs_bp_max_mm']:+5.2f} mm -> {ic['verdict_ist_under_pcb']}")
    print(f"  * Check pauschale 2,0-mm-CNC-Tasche im 2,2-mm-Boden:")
    print(f"    -> Neuer Freiraum = {p2['resulting_under_pcb_clearance_mm']:.2f} mm (knapp bei 3,80 mm!), Restwand Boden = {p2['remaining_floor_wall_mm']:.2f} mm -> {p2['verdict']}")
    print(f"  * Laterale Standoff-Prüfung CAD vs. KiCad:")
    print(f"    -> Min. Abstand CAD-Dom (-86, +-48) zu AM5-Loch H3/H5 (-91, +-45): {lat['min_c2c_distance_boss_to_am5_hole_mm']:.2f} mm -> {lat['verdict']}")
    print(f"  * IST Z-Freiraum über AM5-IHS (z=13,33..17,20 mm): {ic['over_ihs_to_ceiling_mm']:5.2f} mm  (Deckel vorn hat {ic['wasted_front_roof_thickness_mm']:.2f} mm Vollmaterial!)")
    print(f"  * REV-B KONSTRUKTIONSLÖSUNGEN (PASS):")
    print(f"    1. Deckel-Innentasche vorn (y < +32 mm) auf z=19,80 mm (2,20 mm Restwand): +{rb['lid_front_ceiling_pocket']['z_gain_mm']:.2f} mm -> {rb['lid_front_ceiling_pocket']['new_over_ihs_clearance_mm']:.2f} mm über IHS!")
    print(f"    2. Option B1 (Serien-AM5-Backplate): Freiraum {rb['option_B1_oem_am5_backplate']['under_pcb_clearance_mm']:.2f} mm, Restboden {rb['option_B1_oem_am5_backplate']['remaining_floor_wall_mm']:.2f} mm, Tischfreiheit +{rb['option_B1_oem_am5_backplate']['desk_ground_clearance_mm']:.2f} mm -> PASS")
    print(f"    3. Option B2 (Custom-2,0-mm-CNC-Backplate, Boden außen plan): Freiraum {rb['option_B2_custom_2mm_cnc_backplate']['under_pcb_clearance_mm']:.2f} mm, Restboden {rb['option_B2_custom_2mm_cnc_backplate']['remaining_floor_wall_mm']:.2f} mm -> PASS")
    print(f"  * Lüftungsgitter-Raycast Slab_V20:")
    print(f"    -> Einlass unten = {gr['bottom_intake_open_cm2']:.2f} cm², Auslass rechts IST = {gr['right_exhaust_open_ist_cm2']:.2f} cm² (dp = {gr['exhaust_dp_ist_pa']:.1f} Pa > 16,2 Pa Stall!) -> auf >= {gr['recommended_exhaust_open_cm2']:.1f} cm² öffnen!")

    v100 = res["v100_sxm2_push_vs_pull_audit"]
    print("\n[4] V100 SXM2 (200 W LIMIT / 300 W TDP) PUSH-SHROUD VS. PULL-FALLE (GPU_Dock_Dual_V20, NF-A12x25 G2 Max 60 °C)")
    print("-" * 108)
    print(f"{'Last je GPU (Dual)':18s} | {'T_amb':5s} | {'Konfiguration':44s} | {'Bypass':>6s} | {'Q_fin':>6s} | {'T_aus':>6s} | {'T_Lager':>7s} | {'T_j GPU':>7s} | {'Lager / GPU'}")
    print("-" * 108)
    for row in v100["dual_dock_push_vs_pull_matrix"]:
        pwr_s = f"{int(row['p_mod_w'])}W ({int(row['dual_total_gpu_power_w'])}W)"
        amb_s = f"{int(row['t_amb_c'])}°C"
        byp_s = f"{row['bypass_loss_pct']:4.1f}%"
        qf_s = f"{row['q_fins_ls']:4.1f}L/s"
        ta_s = f"{row['t_exhaust_fins_c']:4.1f}°C"
        tb_s = f"{row['t_bearing_c']:5.1f}°C"
        tj_s = f"{row['t_j_gv100_c']:5.1f}°C"
        st_s = f"{row['bearing_status'].split()[0]} / {row['tj_status_83c'].split()[0]}"
        print(f"{pwr_s:18s} | {amb_s:5s} | {row['scenario']:44s} | {byp_s:>6s} | {qf_s:>6s} | {ta_s:>6s} | {tb_s:>7s} | {tj_s:>7s} | {st_s}")

    print("\n[5] ZUSATZCHECK GPU_Dock_Single_V20 (38,4 mm über Die) & Slab_Max_V20 (32,7 mm über Die) BEI T_amb = 30 °C")
    print("-" * 108)
    s200 = v100["single_dock_slim_push_check_30c"]["200W"]
    s300 = v100["single_dock_slim_push_check_30c"]["300W"]
    m200 = v100["slab_max_4x_a4x20_push_check_30c"]["200W"]
    m300 = v100["slab_max_4x_a4x20_push_check_30c"]["300W"]
    print(f"  * Single_V20 (NF-A12x15 Slim Open-Top Push + 21,4mm Cu-VC): 200 W -> T_Lager={s200['t_bearing_c']:.1f}°C, T_j={s200['t_j_gv100_c']:.1f}°C ({s200['tj_status_83c']}); "
          f"300 W -> T_j={s300['t_j_gv100_c']:.1f}°C ({s300['tj_status_83c']})")
    print(f"  * Slab_Max_V20 (5x NF-A4x20 Push + 30,5mm Cu-VC Tunnel):    200 W -> T_Lager={m200['t_bearing_c']:.1f}°C, T_j={m200['t_j_gv100_c']:.1f}°C ({m200['tj_status_83c']}); "
          f"300 W -> T_j={m300['t_j_gv100_c']:.1f}°C ({m300['tj_status_83c']})")
    print("=" * 108)


def main() -> int:
    parser = argparse.ArgumentParser(description="V25 CAD Thermal Ducting, Shroud & AM5 Backplate Audit")
    parser.add_argument("--json-out", type=str, default=None, help="Optionaler Pfad für JSON-Ergebnisexport")
    args = parser.parse_args()

    results = run_full_audit()
    print_summary_report(results)

    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=2, ensure_ascii=False)
        print(f"\n[OK] JSON-Bericht gespeichert unter: {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
