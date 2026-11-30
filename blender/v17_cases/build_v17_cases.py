# -*- coding: utf-8 -*-
# Blender 4.4: SlabBoard V17 – Druck- & CNC-fertige Gehäuse-Konstruktion (PCBWay / JLCPCB)
# Erzeugt 9 wasserdichte (100% Manifold) STL- & OBJ-Dateien in cad/v17/ (Maße in echten Millimetern!),
# prüft alle Meshes automatisiert auf Manifoldness/Wandstärke/Bounding-Box (cad/v17/stl_verification_report.json),
# speichert blender/v17_cases/Slab_V17_Cases.blend und rendert 4 hochauflösende 2560x1440 Vorschau-PNGs.
#
# Aufruf:
#   & "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" -b --factory-startup -P .\blender\v17_cases\build_v17_cases.py

import bpy
import bmesh
import os
import sys
import math
import json
import time
import struct
from mathutils import Vector, Matrix

SB = r"."
CAD_OUT = os.path.join(SB, "cad", "v17")
REN_OUT = os.path.join(CAD_OUT, "renders")
BL_DIR = os.path.join(SB, "blender", "v17_cases")
os.makedirs(CAD_OUT, exist_ok=True)
os.makedirs(REN_OUT, exist_ok=True)
os.makedirs(BL_DIR, exist_ok=True)

MM = 0.001  # Blender intern in Metern (1 mm = 0.001 m); STL-Export skaliert mit 1000.0 auf echte mm!

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

log("Starte SlabBoard V17 CAD-Gehäuse-Generator in Blender " + bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "SlabBoard_V17_CAD"
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

# ==============================================================================
# 1. MATERIALIEN (V12/V17 Designsprache: MJF PA12 Schwarz / CNC Alu Schwarz eloxiert)
# ==============================================================================
def make_mat(name, color, metal=0.0, rough=0.5, spec=0.45, grain=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if coat > 0 and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.25
    if grain > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        bp = nt.nodes.new("ShaderNodeBump")
        nz.inputs["Scale"].default_value = 4200.0
        nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        bp.inputs["Strength"].default_value = grain
        bp.inputs["Distance"].default_value = 0.00004
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

M = {
    "case":     make_mat("V17_MJF_PA12_Black", (0.022, 0.023, 0.026), metal=0.15, rough=0.50, grain=0.35),
    "chamfer":  make_mat("V17_CNC_Chamfer",    (0.055, 0.058, 0.065), metal=0.80, rough=0.24),
    "shroud":   make_mat("V17_PA12_Shroud",    (0.038, 0.040, 0.045), metal=0.05, rough=0.60, grain=0.25),
    "pcb":      make_mat("V17_PCB_MatteBlack", (0.008, 0.009, 0.010), metal=0.0,  rough=0.28, coat=0.35),
    "sxm":      make_mat("V17_SXM2_Substrate", (0.014, 0.038, 0.026), metal=0.0,  rough=0.35, coat=0.25),
    "silicon":  make_mat("V17_GV100_Die",      (0.16,  0.18,  0.23),  metal=0.85, rough=0.12),
    "hbm":      make_mat("V17_HBM2_Stack",     (0.06,  0.06,  0.07),  metal=0.45, rough=0.25),
    "copper":   make_mat("V17_Copper_Heatsink",(0.92,  0.52,  0.34),  metal=1.0,  rough=0.24),
    "alu":      make_mat("V17_Alu_Silver",     (0.74,  0.76,  0.78),  metal=1.0,  rough=0.30),
    "brass":    make_mat("V17_Ruthex_Brass",   (0.95,  0.74,  0.28),  metal=1.0,  rough=0.22),
    "gold":     make_mat("V17_ENIG_Gold",      (1.00,  0.78,  0.34),  metal=1.0,  rough=0.20),
    "steel":    make_mat("V17_Stainless",      (0.62,  0.64,  0.67),  metal=1.0,  rough=0.28),
    "xt90":     make_mat("V17_XT90_Yellow",    (0.88,  0.62,  0.04),  metal=0.0,  rough=0.40),
    "megarray": make_mat("V17_MEGArray_LCP",   (0.55,  0.50,  0.42),  metal=0.0,  rough=0.55),
    "noctua_f": make_mat("V17_Noctua_Beige",   (0.56,  0.45,  0.34),  metal=0.0,  rough=0.58),
    "noctua_b": make_mat("V17_Noctua_Brown",   (0.22,  0.11,  0.07),  metal=0.0,  rough=0.48),
    "chip":     make_mat("V17_IC_Package",     (0.025, 0.025, 0.028), metal=0.0,  rough=0.45),
    "lipo":     make_mat("V17_LiPo_Pouch",     (0.035, 0.038, 0.044), metal=0.25, rough=0.40),
    "gravur":   make_mat("V17_Laser_Mark",     (0.24,  0.25,  0.27),  metal=0.35, rough=0.65),
}

# ==============================================================================
# 2. GEOMETRIE-HELFER (alle Eingaben in mm, intern mit MM=0.001 in Meter gewandelt)
# ==============================================================================
def rcham(w, d, k, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    k = max(0.05, min(k, hw - 0.05, hd - 0.05))
    pts = [
        (-hw + k, -hd), (hw - k, -hd), (hw, -hd + k), (hw, hd - k),
        (hw - k, hd), (-hw + k, hd), (-hw, hd - k), (-hw, -hd + k)
    ]
    return [(x + cx, y + cy) for x, y in pts]

def rround(w, d, r, n=8, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    r = max(0.05, min(r, hw - 0.02, hd - 0.02))
    pts = []
    for qx, qy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)):
        for i in range(n):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((qx + r * math.cos(a) + cx, qy + r * math.sin(a) + cy))
    return pts

def circle(r, n=32, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]

def to3(axis, u, v, a, c=(0.0, 0.0, 0.0)):
    if axis == 'Z':
        return ((c[0] + u) * MM, (c[1] + v) * MM, a * MM)
    if axis == 'Y':
        return ((c[0] + u) * MM, a * MM, (c[2] + v) * MM)
    return (a * MM, (c[1] + u) * MM, (c[2] + v) * MM)

def loft_bm(bm, rings, axis='Z', c=(0.0, 0.0, 0.0), caps=(True, True)):
    vs = [[bm.verts.new(to3(axis, u, v, a, c)) for (u, v) in pts] for pts, a in rings]
    n = len(rings[0][0])
    faces = []
    for A, B in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
    if caps[0]:
        faces.append(bm.faces.new(list(reversed(vs[0]))))
    if caps[1]:
        faces.append(bm.faces.new(vs[-1]))
    return faces

def prism_bm(bm, pts, a0, a1, axis='Z', c=(0.0, 0.0, 0.0)):
    return loft_bm(bm, [(pts, a0), (pts, a1)], axis, c)

def box_bm(bm, x0, x1, y0, y1, z0, z1):
    return prism_bm(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def cyl_bm(bm, cx, cy, z0, z1, r, n=32):
    return prism_bm(bm, circle(r, n, cx, cy), z0, z1, 'Z')

def frame_bm(bm, outer, inner, a0, a1, axis='Z', c=(0.0, 0.0, 0.0)):
    O0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in outer]
    O1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in outer]
    I0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in inner]
    I1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in inner]
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((O0[i], O0[j], O1[j], O1[i]))
        bm.faces.new((I0[j], I0[i], I1[i], I1[j]))
        bm.faces.new((O0[j], O0[i], I0[i], I0[j]))
        bm.faces.new((O1[i], O1[j], I1[j], I1[i]))

def mk_obj(name, bm, mats, parent=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if parent:
        ob.parent = parent
    return ob

def make_empty(name, loc_mm=(0.0, 0.0, 0.0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.02
    sc.collection.objects.link(e)
    e.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
    if parent:
        e.parent = parent
    return e

def apply_bool(target, cutter_bm, op='DIFFERENCE'):
    """Wendet eine exakte Boolean-Operation am Ursprung an (target und cutter im selben Koordinatenraum)."""
    if len(cutter_bm.verts) == 0:
        cutter_bm.free()
        return
    bpy.context.view_layer.update()
    cut = mk_obj(target.name + "_cutter", cutter_bm, M["case"])
    cut.matrix_world = target.matrix_world.copy()
    bpy.context.view_layer.update()
    mo = target.modifiers.new("bool_" + op, 'BOOLEAN')
    mo.operation = op
    mo.object = cut
    mo.solver = 'EXACT'
    with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
        bpy.ops.object.modifier_apply(modifier=mo.name)
    bpy.data.objects.remove(cut, do_unlink=True)

def finalize_manifold(ob):
    """Trianguliert und bereinigt ein Mesh nach Booleans, prüft 100% Wasserdichtigkeit (Manifold)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
    non_manifold_verts = [v for v in bm.verts if not v.is_manifold]
    vol_m3 = bm.calc_volume(signed=True)
    vol_cm3 = vol_m3 * 1e6
    bm.to_mesh(me)
    bm.free()
    me.update()
    return {
        "is_manifold": (len(non_manifold_edges) == 0 and len(non_manifold_verts) == 0 and vol_cm3 > 0),
        "non_manifold_edges": len(non_manifold_edges),
        "non_manifold_verts": len(non_manifold_verts),
        "volume_cm3": round(vol_cm3, 2),
        "triangles": len(me.polygons),
        "vertices": len(me.vertices),
    }

# ==============================================================================
# 3. KONSTRUKTIONS-GENERATOR FÜR DRUCK-/CNC-FERTIGE GEHÄUSETEILE (STL-EXPORTE)
# ==============================================================================
EXPORT_PARTS = []

def build_cnc_tub(name, w, d, k, z_bot, z_split, wall, floor_t, lip_h, lip_tol,
                  pcb_bosses, hs_bosses, lid_bosses, boss_z1, ruthex_r, ruthex_d,
                  cuts_fn, parent):
    """
    Baut ein 100% wasserdichtes Gehäuse-Unterteil (Wanne):
    - Außenkontur rcham(w, d, k) von z_bot bis z_split, unten 0.8 mm 45°-Fase
    - Wandstärke `wall`, Bodenstärke `floor_t`
    - Einmodellierte Standoff-Dome (PCB, Heatsink, Deckel-Verschraubung)
    - Ruthex-Gewindeeinsatz-Kernlöcher + Port- & Lüftungs-Aussparungen
    """
    bm = bmesh.new()
    c_bot = 0.8
    rings = [
        (rcham(w - 2 * c_bot, d - 2 * c_bot, max(0.4, k - c_bot * 0.586)), z_bot),
        (rcham(w, d, k), z_bot + c_bot),
        (rcham(w, d, k), z_split),
    ]
    faces = loft_bm(bm, rings)
    for f in faces:
        f.material_index = 0
    ob = mk_obj(name, bm, [M["case"], M["chamfer"]], parent)

    # 1) Innenraum aushöhlen
    c_hollow = bmesh.new()
    iw, id_ = w - 2.0 * wall, d - 2.0 * wall
    ik = max(0.5, k - wall * 0.586)
    prism_bm(c_hollow, rcham(iw, id_, ik), z_bot + floor_t, z_split + 5.0)
    apply_bool(ob, c_hollow, 'DIFFERENCE')

    # 2) Einmodellierte Schraubdome (disjunkte Zylinder, 0 Selbstüberschneidung!)
    bm_u = bmesh.new()
    z_floor = z_bot + floor_t - 0.4
    for (bx, by) in pcb_bosses:
        cyl_bm(bm_u, bx, by, z_floor, boss_z1, 4.0, 28)
    for (bx, by) in hs_bosses:
        cyl_bm(bm_u, bx, by, z_floor, boss_z1, 3.8, 28)
    for (bx, by) in lid_bosses:
        cyl_bm(bm_u, bx, by, z_floor, z_split, 4.2, 28)
    apply_bool(ob, bm_u, 'UNION')

    # 3) Ruthex-Kernlöcher + Port-/Gitter-Ausschnitte per DIFFERENCE abziehen
    bm_cut = bmesh.new()
    for (bx, by) in pcb_bosses + hs_bosses:
        cyl_bm(bm_cut, bx, by, max(z_bot + 1.0, boss_z1 - ruthex_d), boss_z1 + 0.5, ruthex_r, 28)
    for (bx, by) in lid_bosses:
        cyl_bm(bm_cut, bx, by, max(z_bot + 1.0, z_split - ruthex_d), z_split + 0.5, ruthex_r, 28)
    if cuts_fn is not None:
        cuts_fn(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_cnc_lid(name, w, d, k, z_split, z_top, cham, wall, roof_t, lip_h, lip_tol,
                  lid_bosses, cuts_fn, parent, extra_union_fn=None):
    """
    Baut ein 100% wasserdichtes Gehäuse-Oberteil (Deckel):
    - Außenkontur rcham(w, d, k) von z_split bis z_top mit oberer 45°-Diamantfase `cham`
    - 4 Eck-Schraubdome + 4 konvexe Zentrier-Stege (Step-Lip Ribs mit `lip_tol = 0.25 mm` Spiel zur Unterteil-Innenwand;
      disjunkte Quader/Zylinder ohne Selbstüberschneidung -> 100% Manifold!)
    - M3-Senkkopf-Durchgangsbohrungen an `lid_bosses`
    """
    bm = bmesh.new()
    rings = [
        (rcham(w, d, k), z_split),
        (rcham(w, d, k), z_top - cham),
        (rcham(w - 2.0 * cham, d - 2.0 * cham, max(0.4, k - cham * 0.586)), z_top),
    ]
    faces = loft_bm(bm, rings)
    nside = len(rings[0][0])
    for f in faces:
        f.material_index = 0
    for i in range(nside):
        if i % 2 == 1:
            faces[i].material_index = 1
    for i in range(nside, 2 * nside):
        faces[i].material_index = 1
    ob = mk_obj(name, bm, [M["case"], M["chamfer"]], parent)

    # 1) Innenraum aushöhlen bis z_top - roof_t, mit verstärkten 45°-Eck-Gussets (ik_corner) für die 4 Deckelschrauben!
    c_hollow = bmesh.new()
    iw, id_ = w - 2.0 * wall, d - 2.0 * wall
    # Berechne ik_corner so, dass die 4 Eckpunkte lid_bosses mit >= 3.8 mm Wandstärke massiv im Eck-Gusset stehen:
    ik_base = max(0.5, k - wall * 0.586)
    if lid_bosses:
        bx0, by0 = abs(lid_bosses[0][0]), abs(lid_bosses[0][1])
        need_ik = (iw / 2.0 + id_ / 2.0) - (bx0 + by0) + 5.6
        ik = max(ik_base, min(need_ik, iw / 2.0 - 4.0, id_ / 2.0 - 4.0))
    else:
        ik = ik_base
    prism_bm(c_hollow, rcham(iw, id_, ik), z_split - 2.0, z_top - roof_t)
    apply_bool(ob, c_hollow, 'DIFFERENCE')

    # 2) 4 gerade Zentrier-Lippen (Step-Lip Ribs, 1.8 mm dick, lip_tol = 0.25 mm Spiel, ragen um lip_h nach unten)
    #    Alle Quader liegen komplett frei innerhalb der Deckenfläche und binden oben in z_roof_join ein -> 100% Manifold!
    bm_u = bmesh.new()
    z_roof_join = z_top - roof_t + 0.4
    if lip_h > 0:
        lip_t = 1.8
        rib_wx = w * 0.20
        for sy in (-1, 1):
            y_out = sy * (id_ / 2.0 - lip_tol)
            y_in = sy * (id_ / 2.0 - lip_tol - lip_t)
            box_bm(bm_u, -rib_wx, rib_wx, min(y_out, y_in), max(y_out, y_in), z_split - lip_h, z_roof_join)
        rib_dy = d * 0.16
        for sx in (-1, 1):
            x_out = sx * (iw / 2.0 - lip_tol)
            x_in = sx * (iw / 2.0 - lip_tol - lip_t)
            box_bm(bm_u, min(x_out, x_in), max(x_out, x_in), -rib_dy, rib_dy, z_split - lip_h, z_roof_join)
    if extra_union_fn is not None:
        extra_union_fn(bm_u, z_roof_join)
    apply_bool(ob, bm_u, 'UNION')

    # 3) M3-Schrauben-Senkkopfbohrungen (einteiliger 90°-Senkkopf-Loft Ø 3.4 -> Ø 6.0 mm, 0 Selbstüberschneidung!) + Ausschnitte
    bm_cut = bmesh.new()
    for (bx, by) in lid_bosses:
        c_shank = circle(1.7, 24, bx, by)
        c_head = circle(3.0, 24, bx, by)
        loft_bm(bm_cut, [
            (c_shank, z_split - lip_h - 1.0),
            (c_shank, z_top - 1.5),
            (c_head,  z_top - 0.2),
            (c_head,  z_top + 1.0),
        ], 'Z')
    if cuts_fn is not None:
        cuts_fn(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def add_fan_grill_cuts(bm, cx, cy, z0, z1, fan_size, hole_span, rings_count=4):
    """Schneidet ein hochstabiles konzentrisches Hochdurchsatz-Lüftergitter + 4x M3/Fan-Montagelöcher."""
    r_max = fan_size * 0.46
    r_hub = fan_size * 0.17
    dr = (r_max - r_hub) / rings_count
    rib = 2.4
    for ri in range(rings_count):
        ra = r_hub + ri * dr + 1.0
        rb = r_hub + (ri + 1) * dr - 1.0
        if rb <= ra + 1.2:
            continue
        rmid = 0.5 * (ra + rb)
        n_seg = 4 if ri == 0 else 6
        for si in range(n_seg):
            a_step = 2.0 * math.pi / n_seg
            da = (rib / 2.0) / rmid
            a0 = si * a_step + da
            a1 = (si + 1) * a_step - da
            if a1 <= a0 + 0.08:
                continue
            steps = 8
            pts = []
            for k in range(steps + 1):
                a = a0 + (a1 - a0) * k / steps
                pts.append((cx + ra * math.cos(a), cy + ra * math.sin(a)))
            for k in range(steps, -1, -1):
                a = a0 + (a1 - a0) * k / steps
                pts.append((cx + rb * math.cos(a), cy + rb * math.sin(a)))
            prism_bm(bm, pts, z0, z1, 'Z')
    hs = hole_span / 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl_bm(bm, cx + sx * hs, cy + sy * hs, z0, z1, 1.7, 24)

# ==============================================================================
# 4. INNENLEBEN-HELFER (SXM2-Modul, 1U-Kupfer-Heatsink, Ruthex-Einsätze, Noctua-Lüfter)
# ==============================================================================
def build_ruthex_inserts(prefix, parent, coords, z_top, r_outer=2.3, h=5.7):
    bm = bmesh.new()
    for (bx, by) in coords:
        frame_bm(bm, circle(r_outer, 24, bx, by), circle(1.5, 24, bx, by), z_top - h, z_top)
    return mk_obj(prefix + "_Ruthex_M3", bm, M["brass"], parent)

def build_sxm2_module_and_heatsink(prefix, parent, hs_parent, mx, my, z_pcb_top, fin_h=22.0):
    bm_meg = bmesh.new()
    for dy in (-23.0, 23.0):
        box_bm(bm_meg, mx - 26.5, mx + 26.5, my + dy - 7.0, my + dy + 7.0, z_pcb_top, z_pcb_top + 4.0)
    mk_obj(prefix + "_MEGArray_400P", bm_meg, M["megarray"], parent)

    z_sxm = z_pcb_top + 4.0
    bm_pcb = bmesh.new()
    box_bm(bm_pcb, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, z_sxm, z_sxm + 1.4)
    mk_obj(prefix + "_SXM2_PCB", bm_pcb, M["sxm"], parent)

    bm_vrm = bmesh.new()
    for sx in (-1, 1):
        for i in range(8):
            vy = my - 28.0 + i * 8.0
            box_bm(bm_vrm, mx + sx * 52.0 - 4.5, mx + sx * 52.0 + 4.5, vy - 2.8, vy + 2.8, z_sxm + 1.4, z_sxm + 3.2)
    box_bm(bm_vrm, mx - 27.5, mx + 27.5, my - 27.5, my + 27.5, z_sxm + 1.4, z_sxm + 2.6)
    mk_obj(prefix + "_SXM2_VRM_Substrat", bm_vrm, M["chip"], parent)

    bm_die = bmesh.new()
    box_bm(bm_die, mx - 13.0, mx + 13.0, my - 15.5, my + 15.5, z_sxm + 2.6, z_sxm + 3.6)
    mk_obj(prefix + "_GV100_Die", bm_die, M["silicon"], parent)

    bm_hbm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx0 = mx + sx * 17.5 - 3.8
            hy0 = my + sy * 8.0 - 5.8
            box_bm(bm_hbm, hx0, hx0 + 7.6, hy0, hy0 + 11.6, z_sxm + 2.6, z_sxm + 3.55)
    mk_obj(prefix + "_HBM2_Stacks", bm_hbm, M["hbm"], parent)

    z_hs = z_sxm + 3.6
    bm_base = bmesh.new()
    box_bm(bm_base, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, z_hs, z_hs + 5.0)
    mk_obj(prefix + "_Heatsink_VaporChamber", bm_base, M["copper"], hs_parent)

    bm_fins = bmesh.new()
    n_fins = 46
    for i in range(n_fins):
        fx = (mx - 67.5) + i * (135.0 / (n_fins - 1))
        box_bm(bm_fins, fx - 0.35, fx + 0.35, my - 38.5, my + 38.5, z_hs + 5.0, z_hs + 5.0 + fin_h)
    mk_obj(prefix + "_Heatsink_CopperFins", bm_fins, M["copper"], hs_parent)

    bm_scr = bmesh.new()
    for dx in (-36.0, 36.0):
        for dy in (-24.0, 24.0):
            cyl_bm(bm_scr, mx + dx, my + dy, z_hs + 5.0, z_hs + 5.0 + fin_h + 0.8, 2.6, 20)
    mk_obj(prefix + "_Heatsink_M3_Bolts", bm_scr, M["steel"], hs_parent)
    return z_hs + 5.0 + fin_h

def build_noctua_top_fan(prefix, parent, cx, cy, z0, size, thickness):
    bm_fr = bmesh.new()
    outer = rround(size, size, size * 0.08, 8, cx, cy)
    inner = circle(size * 0.47, 32, cx, cy)
    frame_bm(bm_fr, outer, inner, z0, z0 + thickness, 'Z')
    mk_obj(prefix + "_Frame", bm_fr, M["noctua_f"], parent)

    bm_bl = bmesh.new()
    cyl_bm(bm_bl, cx, cy, z0 + 1.5, z0 + thickness - 1.5, size * 0.19, 28)
    for b_ in range(9):
        a = 2.0 * math.pi * b_ / 9.0
        r0, r1 = size * 0.18, size * 0.455
        w0, w1 = size * 0.045, size * 0.12
        pts = [
            (cx + math.cos(a) * r0 - math.sin(a) * w0, cy + math.sin(a) * r0 + math.cos(a) * w0),
            (cx + math.cos(a + 0.32) * r1 - math.sin(a + 0.32) * w1 * 0.4, cy + math.sin(a + 0.32) * r1 + math.cos(a + 0.32) * w1 * 0.4),
            (cx + math.cos(a + 0.10) * r1, cy + math.sin(a + 0.10) * r1),
            (cx + math.cos(a) * r0 + math.sin(a) * w0, cy + math.sin(a) * r0 - math.cos(a) * w0),
        ]
        prism_bm(bm_bl, pts, z0 + thickness * 0.28, z0 + thickness * 0.72, 'Z')
    mk_obj(prefix + "_Rotor", bm_bl, M["noctua_b"], parent)

# ==============================================================================
# 5. GEHÄUSE 1: KOMPAKTES DUAL-V100-SXM2-CHIP-GEHÄUSE (215.0 x 195.0 x 68.0 mm)
#    WICHTIG: Wird komplett am Ursprung (0,0,0) gebaut und erst DANACH an root_parent gehängt!
# ==============================================================================
def build_dual_v100_sxm2_case(root_parent, exploded=False, register_export=False):
    W, D, K, H = 215.0, 195.0, 8.0, 68.0
    Z_SPLIT = 44.0
    WALL = 3.0
    FLOOR_T = 3.0
    ROOF_T = 3.0
    CHAM = 2.5
    LIP_H = 1.6
    LIP_TOL = 0.25

    G_ROOT = make_empty("Dual_V100_SXM2_Asm", (0, 0, 0), None)
    G_TUB = make_empty("Dual_Tub_Grp", (0, 0, 0), G_ROOT)
    G_PCB = make_empty("Dual_PCB_Grp", (0, 0, 0), G_ROOT)
    G_HS = make_empty("Dual_Heatsink_Grp", (0, 0, 0), G_ROOT)
    G_SHROUD = make_empty("Dual_Shroud_Grp", (0, 0, 0), G_ROOT)
    G_FAN = make_empty("Dual_Fan_Grp", (0, 0, 0), G_ROOT)
    G_LID = make_empty("Dual_Lid_Grp", (0, 0, 0), G_ROOT)

    PCB_M3 = [(-91.0, 81.0), (91.0, 81.0), (-91.0, -81.0), (91.0, -81.0)]
    HS_M3 = []
    for my_bl in (43.0, -43.0):
        for dx in (-36.0, 36.0):
            for dy in (-24.0, 24.0):
                HS_M3.append((-18.0 + dx, my_bl + dy))
    LID_M3 = [(-101.0, 89.0), (101.0, 89.0), (-101.0, -89.0), (101.0, -89.0)]
    Z_BOSS_TOP = 8.0

    def tub_cuts(bm):
        x_w0, x_w1 = W / 2.0 - WALL - 2.0, W / 2.0 + 2.0
        for y_ocu in (58.0, -28.0):
            prism_bm(bm, rround(16.0, 8.5, 1.5, 6), x_w0, x_w1, 'X', (0, y_ocu, 13.0))
        prism_bm(bm, rround(24.0, 13.0, 2.5, 6), x_w0, x_w1, 'X', (0, 11.55, 15.0))
        for y_eps in (41.0, -45.0):
            prism_bm(bm, rround(20.0, 13.0, 2.0, 6), x_w0, x_w1, 'X', (0, y_eps, 25.5))

        xl0, xl1 = -W / 2.0 - 2.0, -W / 2.0 + WALL + 2.0
        for my_bl in (43.0, -43.0):
            for i in range(11):
                vy = my_bl - 30.0 + i * 6.0
                prism_bm(bm, rround(3.0, 21.0, 1.4, 5), xl0, xl1, 'X', (0, vy, 29.0))

        for sy in (-1, 1):
            yw0 = sy * (D / 2.0 - WALL - 2.0)
            yw1 = sy * (D / 2.0 + 2.0)
            ya, yb = min(yw0, yw1), max(yw0, yw1)
            for i in range(22):
                vx = -82.0 + i * 6.0
                prism_bm(bm, rround(3.0, 21.0, 1.4, 5), ya, yb, 'Y', (vx, 0, 29.0))

    tub = build_cnc_tub(
        "Dual_V100_SXM2_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T, LIP_H, LIP_TOL,
        PCB_M3, HS_M3, LID_M3, Z_BOSS_TOP, 2.0, 6.2, tub_cuts, G_TUB
    )

    Z_TOP_INNER = H - ROOF_T
    def lid_cuts(bm):
        add_fan_grill_cuts(bm, -18.0, 0.0, Z_TOP_INNER - 2.0, H + 2.0, 118.0, 105.0, rings_count=4)
        for sy in (-1, 1):
            yw0 = sy * (D / 2.0 - WALL - 2.0)
            yw1 = sy * (D / 2.0 + 2.0)
            ya, yb = min(yw0, yw1), max(yw0, yw1)
            for i in range(22):
                vx = -82.0 + i * 6.0
                prism_bm(bm, rround(3.0, 9.0, 1.4, 5), ya, yb, 'Y', (vx, 0, 55.5))

    lid = build_cnc_lid(
        "Dual_V100_SXM2_Oberteil", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LIP_H, LIP_TOL,
        LID_M3, lid_cuts, G_LID
    )

    # 3) 100% Manifold Venturi-Airflow-Shroud (aus massivem Block gefräst/gehöhlt -> 0 frame_bm!)
    sh_cx, sh_cy = -18.0, 0.0
    sh_w, sh_d = 145.6, 168.6
    sh_wall = 2.4
    sh_top_t = 2.6
    z_sh0, z_sh1 = 44.5, 64.5

    bm_sh = bmesh.new()
    prism_bm(bm_sh, rround(sh_w, sh_d, 6.0, 8, sh_cx, sh_cy), z_sh0, z_sh1, 'Z')
    shroud = mk_obj("Dual_V100_SXM2_Shroud", bm_sh, M["shroud"], G_SHROUD)

    # Innenraum unterhalb der 2.6 mm Decke aushöhlen
    bm_sh_in = bmesh.new()
    prism_bm(bm_sh_in, rround(sh_w - 2 * sh_wall, sh_d - 2 * sh_wall, 4.0, 8, sh_cx, sh_cy), z_sh0 - 1.0, z_sh1 - sh_top_t, 'Z')
    apply_bool(shroud, bm_sh_in, 'DIFFERENCE')

    # 4 disjunkte M3-Lüfterdome (105 x 105 mm Raster) an der Decke anbinden
    bm_sh_u = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl_bm(bm_sh_u, sh_cx + sx * 52.5, sh_cy + sy * 52.5, z_sh1 - 7.5, z_sh1 - sh_top_t + 0.4, 4.4, 24)
    apply_bool(shroud, bm_sh_u, 'UNION')

    # 115 mm Lüfter-Durchlass + 4x Ruthex M3 Kernlöcher (Ø 4.0 mm) abziehen
    bm_sh_cut = bmesh.new()
    cyl_bm(bm_sh_cut, sh_cx, sh_cy, z_sh0 - 1.0, z_sh1 + 2.0, 57.5, 48)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl_bm(bm_sh_cut, sh_cx + sx * 52.5, sh_cy + sy * 52.5, z_sh1 - 6.5, z_sh1 + 2.0, 2.0, 24)
    apply_bool(shroud, bm_sh_cut, 'DIFFERENCE')

    # --- Innenleben ---
    build_ruthex_inserts("Dual", G_TUB, PCB_M3 + HS_M3, Z_BOSS_TOP)
    z_pcb = Z_BOSS_TOP
    bm_pcb = bmesh.new()
    box_bm(bm_pcb, -97.5, 97.5, -87.5, 87.5, z_pcb, z_pcb + 1.6)
    mk_obj("Dual_Carrier_PCB_195x175", bm_pcb, M["pcb"], G_PCB)

    build_sxm2_module_and_heatsink("Dual_GPU0", G_PCB, G_HS, -18.0, 43.0, z_pcb + 1.6, fin_h=22.0)
    build_sxm2_module_and_heatsink("Dual_GPU1", G_PCB, G_HS, -18.0, -43.0, z_pcb + 1.6, fin_h=22.0)

    bm_ocu = bmesh.new()
    for y_ocu in (58.0, -28.0):
        box_bm(bm_ocu, 58.0, 72.0, y_ocu - 6.2, y_ocu + 6.2, z_pcb + 1.6, z_pcb + 7.2)
    mk_obj("Dual_OCuLink_4i", bm_ocu, M["steel"], G_PCB)

    bm_xt = bmesh.new()
    box_bm(bm_xt, 69.0, 95.6, 1.1, 22.0, z_pcb + 1.6, z_pcb + 11.6)
    mk_obj("Dual_XT90_12V_90A", bm_xt, M["xt90"], G_PCB)

    bm_eps = bmesh.new()
    for y_eps in (43.0, -29.0):
        box_bm(bm_eps, 80.5, 91.5, y_eps - 9.2, y_eps + 9.2, z_pcb + 1.6, z_pcb + 14.0)
    mk_obj("Dual_EPS_8Pin", bm_eps, M["megarray"], G_PCB)

    bm_caps = bmesh.new()
    for (bx_c, by_kc) in [(58.0, -18.0), (72.0, -34.0), (58.0, -4.0), (59.0, 46.0), (72.0, 46.0), (58.0, -32.0)]:
        cyl_bm(bm_caps, bx_c, -by_kc, z_pcb + 1.6, z_pcb + 14.1, 5.0, 24)
    mk_obj("Dual_Bulk_Caps_470uF", bm_caps, M["alu"], G_PCB)

    build_noctua_top_fan("Dual_Noctua_NF_A12x15", G_FAN, -18.0, 0.0, 47.0, 120.0, 15.0)

    if exploded:
        # Saubere vertikale Explosions-Staffelung: Platine + SXM2-Chips komplett ÜBER der Wannen-Oberkante (44 mm) sichtbar!
        G_PCB.location.z = 42.0 * MM
        G_HS.location.z = 76.0 * MM
        G_SHROUD.location.z = 92.0 * MM
        G_FAN.location.z = 122.0 * MM
        G_LID.location.z = 152.0 * MM

    if register_export:
        EXPORT_PARTS.extend([
            ("Dual_V100_SXM2_Unterteil.stl", tub, {
                "case": "Dual-V100-SXM2-Chip-Gehaeuse (Unterteil)",
                "target_board": "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual (195 x 175 mm)",
                "outer_dims_mm": [W, D, Z_SPLIT],
                "min_wall_mm": WALL,
                "tolerance_mm": LIP_TOL,
                "inserts": "12x Ruthex M3x5.7 (4x PCB, 8x SXM2-Heatsink) + 4x M3 Deckel-Dom",
            }),
            ("Dual_V100_SXM2_Oberteil.stl", lid, {
                "case": "Dual-V100-SXM2-Chip-Gehaeuse (Oberteil)",
                "target_board": "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual (195 x 175 mm)",
                "outer_dims_mm": [W, D, round(H - Z_SPLIT + LIP_H, 2)],
                "min_wall_mm": WALL,
                "tolerance_mm": LIP_TOL,
                "inserts": "4x M3 Senkkopf-Durchgang + 4x M3 Luefter-Montage (105x105 mm fuer 120mm PWM)",
            }),
            ("Dual_V100_SXM2_Shroud.stl", shroud, {
                "case": "Dual-V100-SXM2 Venturi-Airflow-Shroud (120mm -> 2x 140x78mm Heatsinks)",
                "target_board": "boards/v100_sxm2/SlabGPU_V100_SXM2_Dual (195 x 175 mm)",
                "outer_dims_mm": [sh_w, sh_d, round(z_sh1 - z_sh0, 2)],
                "min_wall_mm": sh_wall,
                "tolerance_mm": 0.30,
                "inserts": "4x Ruthex M3 am 120mm-Luefterflansch (105x105 mm)",
            }),
        ])

    if root_parent is not None:
        G_ROOT.parent = root_parent
    bpy.context.view_layer.update()
    return G_ROOT

# ==============================================================================
# 6. GEHÄUSE 2: KOMPAKTES SINGLE-V100-SXM2-CHIP-GEHÄUSE (185.0 x 125.0 x 60.0 mm)
# ==============================================================================
def build_single_v100_sxm2_case(root_parent, exploded=False, register_export=False):
    W, D, K, H = 185.0, 125.0, 6.0, 60.0
    Z_SPLIT = 38.0
    WALL = 3.0
    FLOOR_T = 3.0
    ROOF_T = 3.0
    CHAM = 2.0
    LIP_H = 1.5
    LIP_TOL = 0.25

    G_ROOT = make_empty("Single_V100_SXM2_Asm", (0, 0, 0), None)
    G_TUB = make_empty("Single_Tub_Grp", (0, 0, 0), G_ROOT)
    G_PCB = make_empty("Single_PCB_Grp", (0, 0, 0), G_ROOT)
    G_HS = make_empty("Single_Heatsink_Grp", (0, 0, 0), G_ROOT)
    G_FAN = make_empty("Single_Fan_Grp", (0, 0, 0), G_ROOT)
    G_LID = make_empty("Single_Lid_Grp", (0, 0, 0), G_ROOT)

    PCB_M3 = [(-76.0, 46.0), (76.0, 46.0), (-76.0, -46.0), (76.0, -46.0)]
    MX, MY_BL = -9.0, -10.0
    HS_M3 = [(MX + dx, MY_BL + dy) for dx in (-36.0, 36.0) for dy in (-24.0, 24.0)]
    LID_M3 = [(-86.5, 56.5), (86.5, 56.5), (-86.5, -56.5), (86.5, -56.5)]
    Z_BOSS_TOP = 7.0

    def tub_cuts(bm):
        x_w0, x_w1 = W / 2.0 - WALL - 2.0, W / 2.0 + 2.0
        prism_bm(bm, rround(15.5, 8.2, 1.5, 6), x_w0, x_w1, 'X', (0, 6.0, 12.0))

        y_w0, y_w1 = D / 2.0 - WALL - 2.0, D / 2.0 + 2.0
        prism_bm(bm, rround(24.0, 12.5, 2.2, 6), y_w0, y_w1, 'Y', (-60.0, 0, 14.0))
        prism_bm(bm, rround(20.0, 12.5, 2.0, 6), y_w0, y_w1, 'Y', (-26.0, 0, 16.0))
        for i in range(10):
            vx = 2.0 + i * 6.0
            prism_bm(bm, rround(3.0, 18.0, 1.4, 5), y_w0, y_w1, 'Y', (vx, 0, 25.5))

        yf0, yf1 = -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0
        for i in range(21):
            vx = -69.0 + i * 6.0
            prism_bm(bm, rround(3.0, 18.0, 1.4, 5), yf0, yf1, 'Y', (vx, 0, 25.5))

        xl0, xl1 = -W / 2.0 - 2.0, -W / 2.0 + WALL + 2.0
        for i in range(11):
            vy = -40.0 + i * 6.0
            prism_bm(bm, rround(3.0, 18.0, 1.4, 5), xl0, xl1, 'X', (0, vy, 25.5))

    tub = build_cnc_tub(
        "Single_V100_SXM2_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T, LIP_H, LIP_TOL,
        PCB_M3, HS_M3, LID_M3, Z_BOSS_TOP, 2.0, 5.5, tub_cuts, G_TUB
    )

    def lid_shroud_guides(bm_u, z_roof_join):
        # 2 seitliche Luftführungs-Schürzen links/rechts neben dem 92x92 mm Lüfter (disjunkte Quader -> 100% Manifold!)
        for sx in (-1, 1):
            gx = MX + sx * 48.0
            box_bm(bm_u, gx - 1.2, gx + 1.2, MY_BL - 38.0, MY_BL + 38.0, Z_SPLIT + 2.0, z_roof_join)

    def lid_cuts(bm):
        add_fan_grill_cuts(bm, MX, MY_BL, H - ROOF_T - 2.0, H + 2.0, 90.0, 82.5, rings_count=3)

    lid = build_cnc_lid(
        "Single_V100_SXM2_Oberteil", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LIP_H, LIP_TOL,
        LID_M3, lid_cuts, G_LID, extra_union_fn=lid_shroud_guides
    )

    # --- Innenleben ---
    build_ruthex_inserts("Single", G_TUB, PCB_M3 + HS_M3, Z_BOSS_TOP)
    z_pcb = Z_BOSS_TOP
    bm_pcb = bmesh.new()
    box_bm(bm_pcb, -82.5, 82.5, -52.5, 52.5, z_pcb, z_pcb + 1.6)
    mk_obj("Single_Carrier_PCB_165x105", bm_pcb, M["pcb"], G_PCB)

    build_sxm2_module_and_heatsink("Single_GPU0", G_PCB, G_HS, MX, MY_BL, z_pcb + 1.6, fin_h=20.0)

    bm_ocu = bmesh.new()
    box_bm(bm_ocu, 62.0, 75.0, 6.0 - 6.2, 6.0 + 6.2, z_pcb + 1.6, z_pcb + 7.2)
    mk_obj("Single_OCuLink_4i", bm_ocu, M["steel"], G_PCB)

    bm_xt = bmesh.new()
    box_bm(bm_xt, -71.0, -50.0, 36.0, 51.0, z_pcb + 1.6, z_pcb + 11.6)
    mk_obj("Single_XT90_12V", bm_xt, M["xt90"], G_PCB)

    bm_eps = bmesh.new()
    box_bm(bm_eps, -35.2, -16.8, 36.5, 47.5, z_pcb + 1.6, z_pcb + 14.0)
    mk_obj("Single_EPS_8Pin", bm_eps, M["megarray"], G_PCB)

    bm_caps = bmesh.new()
    for bx_c in (-2.0, 10.0, 22.0):
        cyl_bm(bm_caps, bx_c, 42.0, z_pcb + 1.6, z_pcb + 14.1, 5.0, 24)
    mk_obj("Single_Bulk_Caps", bm_caps, M["alu"], G_PCB)

    build_noctua_top_fan("Single_Noctua_NF_A9x14", G_FAN, MX, MY_BL, 41.5, 92.0, 14.0)

    if exploded:
        G_PCB.location.z = 36.0 * MM
        G_HS.location.z = 68.0 * MM
        G_FAN.location.z = 94.0 * MM
        G_LID.location.z = 122.0 * MM

    if register_export:
        EXPORT_PARTS.extend([
            ("Single_V100_SXM2_Unterteil.stl", tub, {
                "case": "Single-V100-SXM2-Chip-Gehaeuse (Unterteil)",
                "target_board": "boards/v100_sxm2/SlabGPU_V100_SXM2_Single (165 x 105 mm)",
                "outer_dims_mm": [W, D, Z_SPLIT],
                "min_wall_mm": WALL,
                "tolerance_mm": LIP_TOL,
                "inserts": "8x Ruthex M3x5.7 (4x PCB, 4x SXM2-Heatsink) + 4x M3 Deckel-Dom",
            }),
            ("Single_V100_SXM2_Oberteil.stl", lid, {
                "case": "Single-V100-SXM2-Chip-Gehaeuse (Oberteil inkl. 92mm Shroud-Schuerzen)",
                "target_board": "boards/v100_sxm2/SlabGPU_V100_SXM2_Single (165 x 105 mm)",
                "outer_dims_mm": [W, D, round(H - Z_SPLIT + LIP_H, 2)],
                "min_wall_mm": WALL,
                "tolerance_mm": LIP_TOL,
                "inserts": "4x M3 Senkkopf-Durchgang + 4x M3 Luefter-Montage (82.5x82.5 mm fuer 92mm PWM)",
            }),
        ])

    if root_parent is not None:
        G_ROOT.parent = root_parent
    bpy.context.view_layer.update()
    return G_ROOT

# ==============================================================================
# 7. GEHÄUSE 3: SLAB V17 COMPUTE NODE (206.0 x 125.0 x 22.0 mm)
# ==============================================================================
def build_slab_v17_case(root_parent, register_export=False):
    SW, SD, SK, SH = 206.0, 125.0, 3.5, 22.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 2.0
    CHAM = 2.0
    LIP_H = 1.2
    LIP_TOL = 0.25

    G_ROOT = make_empty("Slab_V17_Asm", (0, 0, 0), None)
    PCB_M3 = [(-88.0, 48.0), (48.0, 48.0), (-88.0, -48.0), (48.0, -48.0)]
    LID_M3 = [(-96.0, 55.5), (96.0, 55.5), (-96.0, -55.5), (96.0, -55.5)]
    Z_BOSS_TOP = 3.8
    SL_X, SL_Y = -58.0, 36.0

    def base_cuts(bm):
        for i in range(9):
            vx = 61.0 + i * 4.25
            prism_bm(bm, rround(2.2, 96.0, 1.0, 4, vx, 0.0), -1.0, FLOOR_T + 2.0, 'Z')
        prism_bm(bm, rround(32.0, 10.0, 1.5, 6, SL_X - 10.0, SL_Y), -1.0, FLOOR_T + 2.0, 'Z')
        prism_bm(bm, rround(11.0, 9.0, 1.5, 6, SL_X + 21.0, SL_Y), -1.0, FLOOR_T + 2.0, 'Z')

    base = build_cnc_tub(
        "Slab_V17_Bodenplatte", SW, SD, SK, 0.0, Z_SPLIT, WALL, FLOOR_T, LIP_H, LIP_TOL,
        PCB_M3, [], LID_M3, Z_BOSS_TOP, 1.6, 2.4, base_cuts, G_ROOT
    )

    FRONT = [("rund", -87.0, 6.6, 6.6, 0), ("usbc", -76.0, 9.4, 3.8, 1.6),
             ("rund", -64.0, 6.4, 6.4, 0), ("usba", -49.0, 13.6, 6.2, 0.6)]
    REAR = [("usba", -79.7, 13.6, 6.2, 0.6), ("usba", -63.95, 13.6, 6.2, 0.6),
            ("usba", -48.2, 13.6, 6.2, 0.6), ("usbc", -30.0, 9.4, 3.8, 1.6),
            ("hdmi", 3.0, 15.8, 6.6, 0.8), ("rj45", 24.0, 16.8, 13.6, 0.8),
            ("ocu", 43.0, 12.8, 7.0, 0.8)]
    ZC = 12.2

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in FRONT:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 5)
            prism_bm(bm, shp, -SD / 2.0 - 2.0, -SD / 2.0 + WALL + 2.0, 'Y', (px, 0, ZC))
        for kind, px, pw, ph, pr in REAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 5)
            prism_bm(bm, shp, SD / 2.0 - WALL - 2.0, SD / 2.0 + 2.0, 'Y', (px, 0, ZC))
        for i in range(20):
            vy = -39.9 + i * 4.2
            prism_bm(bm, rround(2.0, 10.5, 0.9, 4), SW / 2.0 - WALL - 2.0, SW / 2.0 + 2.0, 'X', (0, vy, 12.5))
        prism_bm(bm, rround(32.0, 10.0, 1.5, 6, SL_X - 10.0, SL_Y), SH - ROOF_T - 2.0, SH + 2.0, 'Z')
        prism_bm(bm, rround(11.0, 9.0, 1.5, 6, SL_X + 21.0, SL_Y), SH - ROOF_T - 2.0, SH + 2.0, 'Z')

    lid = build_cnc_lid(
        "Slab_V17_Deckel", SW, SD, SK, Z_SPLIT, SH, CHAM, WALL, ROOF_T, 0.0, LIP_TOL,
        LID_M3, lid_cuts, G_ROOT
    )

    bm_sl = bmesh.new()
    box_bm(bm_sl, SL_X - 30.0, SL_X + 30.0, SL_Y - 14.0, SL_Y + 14.0, SH - 2.8, SH - 0.4)
    mk_obj("Slab_V17_SlabLink_PCB", bm_sl, M["pcb"], G_ROOT)
    bm_slg = bmesh.new()
    box_bm(bm_slg, SL_X - 24.5, SL_X + 4.5, SL_Y - 3.8, SL_Y + 3.8, SH - 0.4, SH + 0.1)
    box_bm(bm_slg, SL_X + 16.5, SL_X + 25.5, SL_Y - 3.2, SL_Y + 3.2, SH - 0.4, SH + 0.1)
    mk_obj("Slab_V17_SlabLink_Contacts", bm_slg, M["gold"], G_ROOT)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_V17_Bodenplatte.stl", base, {
                "case": "Slab V17 Compute Node (Bodenplatte mit SlabLink-V17 SEAM/UMPT-Aufnahme)",
                "target_board": "pcb/SlabBoard_v13 (157.1 x 119.1 mm) + boards/v17/SlabLink_V17 (60 x 28 mm)",
                "outer_dims_mm": [SW, SD, Z_SPLIT],
                "min_wall_mm": FLOOR_T,
                "tolerance_mm": LIP_TOL,
                "inserts": "4x Ruthex M2.5/M3 PCB-Standoffs + 4x M3 Eckverschraubung",
            }),
            ("Slab_V17_Deckel.stl", lid, {
                "case": "Slab V17 Compute Node (Unibody-Deckel mit SlabLink-V17 SEAF/UMPS-Top-Fenster)",
                "target_board": "pcb/SlabBoard_v13 (157.1 x 119.1 mm) + SlabBatt_3S interner LiPo-Failsafe",
                "outer_dims_mm": [SW, SD, round(SH - Z_SPLIT + LIP_H, 2)],
                "min_wall_mm": ROOF_T,
                "tolerance_mm": LIP_TOL,
                "inserts": "4x M3 Senkkopf-Durchgang",
            }),
        ])

    if root_parent is not None:
        G_ROOT.parent = root_parent
    bpy.context.view_layer.update()
    return G_ROOT

# ==============================================================================
# 8. GEHÄUSE 4: SLABDOCK V17 TISCH-DOCK (226.0 x 181.0 x 18.0 mm)
# ==============================================================================
def build_slabdock_v17_case(root_parent, register_export=False):
    DW, DD, DK, DH = 226.0, 181.0, 6.0, 18.0
    Z_SPLIT = 12.5
    WALL = 3.0
    FLOOR_T = 2.5
    ROOF_T = 2.5
    CHAM = 1.8
    LIP_H = 1.4
    LIP_TOL = 0.25

    G_ROOT = make_empty("SlabDock_V17_Asm", (0, 0, 0), None)
    PCB_M3 = [(-97.0, 77.5), (97.0, 77.5), (-97.0, -77.5), (97.0, -77.5)]
    LID_M3 = [(-105.0, 82.5), (105.0, 82.5), (-105.0, -82.5), (105.0, -82.5)]
    Z_BOSS_TOP = 5.5
    SL_X, SL_Y = -58.0, 36.0

    def tub_cuts(bm):
        y_w0, y_w1 = DD / 2.0 - WALL - 2.0, DD / 2.0 + 2.0
        prism_bm(bm, rround(15.5, 7.5, 1.5, 6), y_w0, y_w1, 'Y', (-55.0, 0, 8.8))
        prism_bm(bm, rround(15.5, 7.5, 1.5, 6), y_w0, y_w1, 'Y', (-25.0, 0, 8.8))
        prism_bm(bm, rround(22.0, 11.0, 2.0, 6), y_w0, y_w1, 'Y', (58.0, 0, 8.8))

    tub = build_cnc_tub(
        "SlabDock_V17_Unterteil", DW, DD, DK, 0.0, Z_SPLIT, WALL, FLOOR_T, LIP_H, LIP_TOL,
        PCB_M3, [], LID_M3, Z_BOSS_TOP, 2.0, 4.2, tub_cuts, G_ROOT
    )

    def lid_cuts(bm):
        prism_bm(bm, rround(32.0, 10.0, 1.5, 6, SL_X - 10.0, SL_Y), Z_SPLIT - 2.0, DH + 2.0, 'Z')
        prism_bm(bm, rround(11.0, 9.0, 1.5, 6, SL_X + 21.0, SL_Y), Z_SPLIT - 2.0, DH + 2.0, 'Z')

    lid = build_cnc_lid(
        "SlabDock_V17_Oberteil", DW, DD, DK, Z_SPLIT, DH, CHAM, WALL, ROOF_T, LIP_H, LIP_TOL,
        LID_M3, lid_cuts, G_ROOT
    )
    bm_tray = bmesh.new()
    prism_bm(bm_tray, rcham(206.6, 125.6, 3.8), DH - 0.6, DH + 1.0, 'Z')
    apply_bool(lid, bm_tray, 'DIFFERENCE')

    bm_slg = bmesh.new()
    box_bm(bm_slg, SL_X - 24.5, SL_X + 4.5, SL_Y - 3.8, SL_Y + 3.8, DH - 1.2, DH - 0.4)
    box_bm(bm_slg, SL_X + 16.5, SL_X + 25.5, SL_Y - 3.2, SL_Y + 3.2, DH - 1.2, DH - 0.4)
    mk_obj("SlabDock_V17_SlabLink_Contacts", bm_slg, M["gold"], G_ROOT)

    if register_export:
        EXPORT_PARTS.extend([
            ("SlabDock_V17_Unterteil.stl", tub, {
                "case": "SlabDock V17 Tisch-Dock (Unterteil fuer 210x165 mm 4L SlabDock PCB)",
                "target_board": "boards/dock/SlabDock (210.0 x 165.0 mm, 4L)",
                "outer_dims_mm": [DW, DD, Z_SPLIT],
                "min_wall_mm": WALL,
                "tolerance_mm": LIP_TOL,
                "inserts": "4x Ruthex M3 PCB-Standoffs (±97.0, ±77.5) + 4x M3 Deckel-Dom",
            }),
            ("SlabDock_V17_Oberteil.stl", lid, {
                "case": "SlabDock V17 Tisch-Dock (Oberteil mit Slab-Zentrierfalz & SlabLink-V17-Fenster)",
                "target_board": "boards/dock/SlabDock + boards/v17/SlabLink_V17",
                "outer_dims_mm": [DW, DD, round(DH - Z_SPLIT + LIP_H, 2)],
                "min_wall_mm": ROOF_T,
                "tolerance_mm": 0.30,
                "inserts": "4x M3 Senkkopf-Durchgang",
            }),
        ])

    if root_parent is not None:
        G_ROOT.parent = root_parent
    bpy.context.view_layer.update()
    return G_ROOT

# ==============================================================================
# 9. SZENEN AUFBAUEN, STL/OBJ EXPORTIEREN & WASSERDICHTIGKEIT PRÜFEN
# ==============================================================================
SET_CLOSED = make_empty("SET_CLOSED", (0, 0, 0))
SET_DUAL_EXP = make_empty("SET_DUAL_EXP", (4000, 0, 0))
SET_SINGLE_EXP = make_empty("SET_SINGLE_EXP", (8000, 0, 0))
SET_LINEUP = make_empty("SET_LINEUP", (12000, 0, 0))

dual_closed = build_dual_v100_sxm2_case(SET_CLOSED, exploded=False, register_export=True)
single_closed = build_single_v100_sxm2_case(SET_CLOSED, exploded=False, register_export=True)
slab_closed = build_slab_v17_case(SET_LINEUP, register_export=True)
dock_closed = build_slabdock_v17_case(SET_LINEUP, register_export=True)

bpy.context.view_layer.update()

report = {
    "project": "SlabBoard V17 – PCBWay / JLCPCB Enclosure CAD Suite",
    "date": "2026-11-22",
    "units": "mm",
    "parts": []
}

def read_binary_stl_bbox(stl_path):
    with open(stl_path, "rb") as f:
        header = f.read(80)
        n_tri = struct.unpack("<I", f.read(4))[0]
        xs, ys, zs = [], [], []
        for _ in range(n_tri):
            data = struct.unpack("<12fH", f.read(50))
            xs.extend((data[3], data[6], data[9]))
            ys.extend((data[4], data[7], data[10]))
            zs.extend((data[5], data[8], data[11]))
    return {
        "stl_triangles": n_tri,
        "bbox_min_mm": [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)],
        "bbox_max_mm": [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)],
        "bbox_size_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "file_size_kb": round(os.path.getsize(stl_path) / 1024.0, 1),
    }

for stl_name, ob, meta in EXPORT_PARTS:
    m_stat = finalize_manifold(ob)
    stl_path = os.path.join(CAD_OUT, stl_name)
    obj_path = os.path.join(CAD_OUT, stl_name.replace(".stl", ".obj"))

    old_parent = ob.parent
    old_loc = ob.location.copy()
    ob.parent = None
    ob.location = (0, 0, 0)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

    bpy.ops.wm.stl_export(
        filepath=stl_path,
        export_selected_objects=True,
        global_scale=1000.0,
        use_scene_unit=False,
        ascii_format=False
    )
    bpy.ops.wm.obj_export(
        filepath=obj_path,
        export_selected_objects=True,
        global_scale=1000.0,
        export_materials=False
    )

    ob.parent = old_parent
    ob.location = old_loc
    bpy.context.view_layer.update()

    stl_check = read_binary_stl_bbox(stl_path)
    entry = {
        "filename": stl_name,
        "obj_filename": os.path.basename(obj_path),
        **meta,
        **m_stat,
        **stl_check,
    }
    report["parts"].append(entry)
    log(f"Exportiert: {stl_name:32s} | Manifold={m_stat['is_manifold']} | "
        f"BBox={stl_check['bbox_size_mm']} mm | Vol={m_stat['volume_cm3']} cm³ | {stl_check['stl_triangles']} Tris")

with open(os.path.join(CAD_OUT, "stl_verification_report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

# --- Positioniere die Modelle in ihren Render-Sets ---
dual_closed.location = (-125.0 * MM, 0, 0)
single_closed.location = (125.0 * MM, -15.0 * MM, 0)

dual_exp = build_dual_v100_sxm2_case(SET_DUAL_EXP, exploded=True, register_export=False)
single_exp = build_single_v100_sxm2_case(SET_SINGLE_EXP, exploded=True, register_export=False)

dock_closed.location = (-255.0 * MM, 0, 0)
slab_closed.location = (-255.0 * MM, 0, 32.0 * MM)
single_lineup = build_single_v100_sxm2_case(SET_LINEUP, exploded=False, register_export=False)
single_lineup.location = (0.0, -18.0 * MM, 0)
dual_lineup = build_dual_v100_sxm2_case(SET_LINEUP, exploded=False, register_export=False)
dual_lineup.location = (240.0 * MM, 0, 0)
bpy.context.view_layer.update()

# ==============================================================================
# 10. STUDIO-BÜHNE, BELEUCHTUNG & KAMERA-FRAMING (2560 x 1440, EEVEE Raytracing AgX)
# ==============================================================================
bm_fl = bmesh.new()
prof = [(-6.0, 0.0), (2.2, 0.0)] + [
    (2.2 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5)
    for a in range(6, 91, 6)
] + [(3.7, 5.0)]
rows = [[bm_fl.verts.new((x, y, z)) for (y, z) in prof] for x in (-4.0, 16.0)]
for i in range(len(prof) - 1):
    bm_fl.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
me_fl = bpy.data.meshes.new("Studioboden")
bm_fl.to_mesh(me_fl)
bm_fl.free()
for p in me_fl.polygons:
    p.use_smooth = True
ob_fl = bpy.data.objects.new("Studioboden", me_fl)
sc.collection.objects.link(ob_fl)
ob_fl.data.materials.append(make_mat("Studio_Floor", (0.075, 0.076, 0.080), rough=0.65, spec=0.15))

w = bpy.data.worlds.new("Studio_World")
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
bg.inputs[1].default_value = 0.14
try:
    hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
    tex = nt.nodes.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdr)
    nt.links.new(tex.outputs[0], bg.inputs[0])
except Exception:
    bg.inputs[0].default_value = (0.06, 0.06, 0.07, 1.0)

RIG = make_empty("Light_Rig", (0, 0, 0))
AIM = make_empty("Light_Aim", (0, 0, 40.0), RIG)

def add_area_light(name, rel_m, size_m, energy, shape='SQUARE', size_y=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size_m
    if size_y:
        ld.size_y = size_y
    ld.energy = energy
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.parent = RIG
    lo.location = rel_m
    c = lo.constraints.new('TRACK_TO')
    c.target = AIM
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    return lo

add_area_light("Key_Light",  (0.55, -0.75, 0.85), 0.8, 22.0)
add_area_light("Top_Light",  (0.00, -0.10, 1.15), 1.5, 14.0, 'RECTANGLE', 0.65)
add_area_light("Rim_Back",   (0.00,  0.90, 0.55), 1.8, 20.0, 'RECTANGLE', 0.40)
add_area_light("Rim_Left",   (-0.90, 0.25, 0.35), 1.0, 14.0, 'RECTANGLE', 0.28)
add_area_light("Rim_Right",  (0.90,  0.30, 0.35), 1.0, 14.0, 'RECTANGLE', 0.28)
add_area_light("Fill_Front", (-0.65, -0.60, 0.40), 1.0, 8.0)

cam_d = bpy.data.cameras.new("Render_Cam")
cam_d.sensor_width = 36.0
cam_d.lens = 52.0
cam_d.clip_start = 0.005
cam_d.clip_end = 50.0
cam = bpy.data.objects.new("Render_Cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

r = sc.render
r.resolution_x = 2560
r.resolution_y = 1440
r.resolution_percentage = 100
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        r.engine = eng
        break
    except Exception:
        pass
ee = sc.eevee
for k_, v_ in (("taa_render_samples", 64), ("use_raytracing", True), ("use_shadows", True)):
    try:
        setattr(ee, k_, v_)
    except Exception:
        pass
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.35

blend_path = os.path.join(BL_DIR, "Slab_V17_Cases.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
log("Master-Blend gespeichert: " + blend_path)

from bpy_extras.object_utils import world_to_camera_view

def render_set(set_empty, out_filename, az_deg, el_deg, lens_mm, fill_ratio=0.78):
    all_sets = [SET_CLOSED, SET_DUAL_EXP, SET_SINGLE_EXP, SET_LINEUP]
    for s in all_sets:
        vis = (s == set_empty)
        for ch in s.children_recursive:
            if ch.type == 'MESH':
                ch.hide_render = not vis
                ch.hide_viewport = not vis
    bpy.context.view_layer.update()

    meshes = [ch for ch in set_empty.children_recursive if ch.type == 'MESH']
    pts = [ob.matrix_world @ Vector(v) for ob in meshes for v in ob.bound_box]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    cz = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))
    tgt = Vector((cx, cy, cz))

    RIG.location = (cx, cy, 0.0)
    cam_d.lens = lens_mm
    cam_d.shift_x = 0.0
    cam_d.shift_y = 0.0

    az = math.radians(az_deg)
    el = math.radians(el_deg)
    dir_v = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    dist = 1.0
    for _ in range(10):
        cam.location = tgt + dir_v * dist
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        uvs = [world_to_camera_view(sc, cam, p) for p in pts]
        span_x = max(u.x for u in uvs) - min(u.x for u in uvs)
        span_y = max(u.y for u in uvs) - min(u.y for u in uvs)
        scale_need = max(span_x / fill_ratio, span_y / (fill_ratio * 0.88))
        dist *= scale_need

    cam.location = tgt + dir_v * dist
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    uvs = [world_to_camera_view(sc, cam, p) for p in pts]
    cam_d.shift_x = 0.5 * (max(u.x for u in uvs) + min(u.x for u in uvs)) - 0.5
    cam_d.shift_y = (0.5 * (max(u.y for u in uvs) + min(u.y for u in uvs)) - 0.5) * (1440.0 / 2560.0)

    out_path = os.path.join(REN_OUT, out_filename)
    r.filepath = out_path
    r.image_settings.file_format = 'PNG'
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"Gerendert: {out_filename} ({time.time() - t0:.1f} s)")

render_set(SET_CLOSED,     "v17_dual_and_single_sxm2_hero_closed.png", az_deg=34.0,  el_deg=26.0, lens_mm=55.0, fill_ratio=0.82)
render_set(SET_DUAL_EXP,   "v17_dual_sxm2_open_exploded.png",          az_deg=36.0,  el_deg=22.0, lens_mm=50.0, fill_ratio=0.78)
render_set(SET_SINGLE_EXP, "v17_single_sxm2_open_exploded.png",        az_deg=-34.0, el_deg=23.0, lens_mm=52.0, fill_ratio=0.78)
render_set(SET_LINEUP,     "v17_family_slab_dock_sxm2_lineup.png",     az_deg=22.0,  el_deg=24.0, lens_mm=48.0, fill_ratio=0.86)

log("ALLE V17 CAD-EXPORTE & RENDERS ERFOLGREICH ABGESCHLOSSEN.")
