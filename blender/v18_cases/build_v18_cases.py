# -*- coding: utf-8 -*-
# Blender 4.4: SlabBoard V18 – Kantige Gehäuse-Familie mit Luft-Kästchen (MJF PA12 / CNC Alu Schwarz)
# Design-Vorgaben V18 (100% strikt):
#  - Zurück zum ikonischen kantigen V9/V12-Design mit eingelassenen rechteckigen Luft-Kästchen (Louver-Boxen)
#  - Außen KEINE sichtbaren Noctua-Lüfter (braun/beige), KEINE sichtbaren Kupfer-Heatpipes/Lamellen,
#    KEIN rundes Deckel-Lüfterloch, KEINE sichtbaren Kabel (100% versteckte SlabLink-V17-/OCuLink-Kopplung)
#  - Innen ausschließlich stealth-schwarz: Noctua chromax.black (#141414) + schwarz eloxierte Kühlkörper (#101012)
#  - Stapel-Logik:
#      * GPU-Dock Single & Dual V100 SXM2: Slab V18 sitzt bündig OBEN DRAUF (versteckte Verbindung)
#      * Slab Max V18 (206x125x54 mm): sitzt flach/bündig OBEN AUF dem Slab V18 (206x125x22 mm) -> 206x125x78.5 mm Monolith
#      * Slab Mini V18 (128x125x32 mm): kantiges Gehäuse für vorgefertigtes ASRock 4X4 / Mini-STX Board
#      * Slab V18 (206x125x22 mm), SlabDock V18 (218x137x16 mm), Slab Display 27" 4K (614x356x34 mm)
#  - Export: 12 wasserdichte (100% Manifold) STLs & OBJs in cad/v18/ (echte mm) + stl_verification_report.json
#  - Renders: 8 Einzelbilder (2560x1440, AgX Studio) nach out/v18/parts/Part_01..08_*.png
#
# Aufruf:
#   & "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" -b --factory-startup -P .\blender\v18_cases\build_v18_cases.py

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
CAD_OUT = os.path.join(SB, "cad", "v18")
PART_OUT = os.path.join(SB, "out", "v18", "parts")
BL_DIR = os.path.join(SB, "blender", "v18_cases")
WALL_IMG_PATH = os.path.join(SB, "blender", "slab_v12_bildschirm.jpg")

os.makedirs(CAD_OUT, exist_ok=True)
os.makedirs(PART_OUT, exist_ok=True)
os.makedirs(BL_DIR, exist_ok=True)

MM = 0.001  # Blender intern in Metern; STL/OBJ-Export skaliert mit 1000.0 auf exakte Millimeter

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

log("Starte SlabBoard V18 CAD- & Einzelbild-Generator in Blender " + bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "SlabBoard_V18_Cases"
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

# ==============================================================================
# 1. MATERIALIEN (Stealth-Schwarz V18: PA12 MJF / CNC Alu Schwarz, chromax.black, KEIN Kupfer/Braun außen!)
# ==============================================================================
def make_mat(name, color, metal=0.0, rough=0.5, spec=0.42, grain=0.0, coat=0.0):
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
        b.inputs["Coat Roughness"].default_value = 0.22
    if grain > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        bp = nt.nodes.new("ShaderNodeBump")
        nz.inputs["Scale"].default_value = 4800.0
        nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        bp.inputs["Strength"].default_value = grain
        bp.inputs["Distance"].default_value = 0.000035
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = max(0.05, rough - 0.05)
        mr.inputs["To Max"].default_value = min(0.95, rough + 0.05)
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m

M = {
    "case":     make_mat("V18_PA12_MatteBlack",   (0.017, 0.0175, 0.0195), metal=0.12, rough=0.52, spec=0.40, grain=0.40),
    "chamfer":  make_mat("V18_Bevel_SatinBlack",  (0.032, 0.0335, 0.0375), metal=0.65, rough=0.26, spec=0.50),
    "fuge":     make_mat("V18_ShadowGroove",      (0.006, 0.006,  0.007),  metal=0.0,  rough=0.60, spec=0.25),
    "baffle":   make_mat("V18_StealthBaffle",     (0.005, 0.005,  0.006),  metal=0.10, rough=0.72, spec=0.15),
    "blackfin": make_mat("V18_BlackAnodizedFin",  (0.012, 0.0125, 0.014),  metal=0.85, rough=0.38, spec=0.40),
    "chromax":  make_mat("V18_Noctua_ChromaxBlk", (0.014, 0.014,  0.015),  metal=0.0,  rough=0.52, spec=0.35),
    "gummi":    make_mat("V18_Rubber_Feet",       (0.009, 0.009,  0.010),  metal=0.0,  rough=0.88, spec=0.20),
    "port":     make_mat("V18_Port_Recess",       (0.004, 0.004,  0.005),  metal=0.0,  rough=0.72, spec=0.20),
    "steel":    make_mat("V18_Port_Shield",       (0.32,  0.33,   0.35),   metal=0.95, rough=0.32, spec=0.50),
    "gravur":   make_mat("V18_Laser_Engraving",   (0.22,  0.225,  0.24),   metal=0.30, rough=0.68, spec=0.35),
    "glass":    make_mat("V18_Display_Glass",     (0.003, 0.003,  0.004),  metal=0.0,  rough=0.07, spec=0.52),
    "stand":    make_mat("V18_Stand_AnodBlack",   (0.020, 0.021,  0.023),  metal=0.85, rough=0.34, spec=0.48),
    "pcb":      make_mat("V18_PCB_Black",         (0.007, 0.0075, 0.008),  metal=0.0,  rough=0.30, coat=0.30),
}

WALL_IMG = None
if os.path.exists(WALL_IMG_PATH):
    try:
        WALL_IMG = bpy.data.images.load(WALL_IMG_PATH)
        log("Display-Hintergrundbild geladen: " + WALL_IMG_PATH)
    except Exception as e:
        log("Wallpaper-Warnung: " + repr(e))

# ==============================================================================
# 2. GEOMETRIE-HELFER (mm -> m via MM=0.001, 100% Manifold-sicher)
# ==============================================================================
def rcham(w, d, k, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    k = max(0.05, min(k, hw - 0.05, hd - 0.05))
    pts = [
        (-hw + k, -hd), (hw - k, -hd), (hw, -hd + k), (hw, hd - k),
        (hw - k, hd), (-hw + k, hd), (-hw, hd - k), (-hw, -hd + k)
    ]
    return [(x + cx, y + cy) for x, y in pts]

def rround(w, d, r, n=6, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    r = max(0.05, min(r, hw - 0.02, hd - 0.02))
    pts = []
    for qx, qy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)):
        for i in range(n):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((qx + r * math.cos(a) + cx, qy + r * math.sin(a) + cy))
    return pts

def circle(r, n=28, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]

def stadium(l, w, n=6, cx=0.0, cy=0.0):
    return rround(l, w, w / 2.0 - 0.01, n, cx, cy)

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

def cyl_bm(bm, cx, cy, z0, z1, r, n=28):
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

def add_text_mesh(body, size_mm, loc_mm, parent, rot_deg=(0, 0, 0), spacing=1.45):
    """Erzeugt eine dezente lasergravierte Schrift direkt als Mesh (kein Font-Objekt-Nachkonvertieren nötig)."""
    cu = bpy.data.curves.new("Txt_" + body[:12], 'FONT')
    cu.body = body
    cu.size = size_mm * MM
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    cu.extrude = 0.04 * MM
    ob = bpy.data.objects.new("Txt_" + body[:12], cu)
    sc.collection.objects.link(ob)
    ob.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
    ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    cu.materials.append(M["gravur"])
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
    mo = bpy.data.objects.new("Gravur_" + body[:12], me)
    sc.collection.objects.link(mo)
    mo.location = ob.location.copy()
    mo.rotation_euler = ob.rotation_euler.copy()
    if parent:
        mo.parent = parent
    bpy.data.objects.remove(ob, do_unlink=True)
    return mo

def apply_bool(target, cutter_bm, op='DIFFERENCE'):
    if len(cutter_bm.verts) == 0:
        cutter_bm.free()
        return
    bpy.context.view_layer.update()
    cut = mk_obj(target.name + "_cut", cutter_bm, M["case"])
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
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    nm_e = [e for e in bm.edges if not e.is_manifold]
    nm_v = [v for v in bm.verts if not v.is_manifold]
    vol_cm3 = bm.calc_volume(signed=True) * 1e6
    bm.to_mesh(me)
    bm.free()
    me.update()
    return {
        "is_manifold": (len(nm_e) == 0 and len(nm_v) == 0 and vol_cm3 > 0),
        "non_manifold_edges": len(nm_e),
        "non_manifold_verts": len(nm_v),
        "volume_cm3": round(vol_cm3, 2),
        "triangles": len(me.polygons),
        "vertices": len(me.vertices),
    }

# ==============================================================================
# 3. PRÄZISIONS-BASISBAUSTEINE (Wanne, Deckel mit Eck-Gussets, Luft-Kästchen, Ports, Klappen)
# ==============================================================================
EXPORT_PARTS = []

def build_tub(name, w, d, k, z_bot, z_split, wall, floor_t, pcb_bosses, hs_bosses, lid_bosses,
              boss_z1, ruthex_r, ruthex_d, parent, extra_cuts=None, recess_cuts=None, bottom_cham=0.8):
    """Wasserdichtes kantiges Gehäuse-Unterteil mit 45°-Ecken, Wandstärke >= 2.2 mm, Ruthex-Domen."""
    bm = bmesh.new()
    rings = [
        (rcham(w - 2 * bottom_cham, d - 2 * bottom_cham, max(0.4, k - bottom_cham * 0.586)), z_bot),
        (rcham(w, d, k), z_bot + bottom_cham),
        (rcham(w, d, k), z_split),
    ]
    faces = loft_bm(bm, rings)
    nside = len(rings[0][0])
    for f in faces:
        f.material_index = 0
    for i in range(nside, 2 * nside):
        if (i - nside) % 2 == 1:
            faces[i].material_index = 1
    ob = mk_obj(name, bm, [M["case"], M["chamfer"]], parent)

    # 1) Innenraum aushöhlen (mit Eck-Gussets für lid_bosses falls angegeben -> 0 Eck-Union-Probleme)
    c_hol = bmesh.new()
    iw, id_ = w - 2.0 * wall, d - 2.0 * wall
    ik_base = max(0.5, k - wall * 0.586)
    if lid_bosses:
        bx0, by0 = abs(lid_bosses[0][0]), abs(lid_bosses[0][1])
        need_ik = (iw / 2.0 + id_ / 2.0) - (bx0 + by0) + 5.2
        ik = max(ik_base, min(need_ik, iw / 2.0 - 4.0, id_ / 2.0 - 4.0))
    else:
        ik = ik_base
    prism_bm(c_hol, rcham(iw, id_, ik), z_bot + floor_t, z_split + 4.0)
    apply_bool(ob, c_hol, 'DIFFERENCE')

    # 2) Innen-Standoffs (PCB + Heatsink) als disjunkte Zylinder einbinden
    if pcb_bosses or hs_bosses:
        bm_u = bmesh.new()
        zf = z_bot + floor_t - 0.4
        for (bx, by) in pcb_bosses:
            cyl_bm(bm_u, bx, by, zf, boss_z1, 3.8, 24)
        for (bx, by) in hs_bosses:
            cyl_bm(bm_u, bx, by, zf, boss_z1, 3.8, 24)
        apply_bool(ob, bm_u, 'UNION')

    # 3) Optionale eingelassene Kästchen-Taschen (z. B. 0.7 mm Rahmen-Absatz für Luft-Kästchen) separat abziehen
    if recess_cuts is not None:
        bm_rec = bmesh.new()
        recess_cuts(bm_rec)
        apply_bool(ob, bm_rec, 'DIFFERENCE')

    # 4) Ruthex-Kernlöcher + Durchbrüche (Lüftungsschlitze & Ports) abziehen
    bm_cut = bmesh.new()
    for (bx, by) in pcb_bosses + hs_bosses:
        cyl_bm(bm_cut, bx, by, max(z_bot + 1.0, boss_z1 - ruthex_d), boss_z1 + 0.5, ruthex_r, 24)
    for (bx, by) in lid_bosses:
        cyl_bm(bm_cut, bx, by, max(z_bot + 1.0, z_split - ruthex_d), z_split + 0.5, ruthex_r, 24)
    if extra_cuts is not None:
        extra_cuts(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_lid(name, w, d, k, z_split, z_top, cham, wall, roof_t, lid_bosses, parent,
              extra_cuts=None, recess_cuts=None, top_tray_cut=None):
    """Wasserdichtes kantiges Gehäuse-Oberteil mit 45°-Diamantfase, Eck-Gussets & einteiligen Senkkopfbohrungen."""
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

    # 1) Innenraum aushöhlen (mit integralen Eck-Gussets für die 4 Eck-Schrauben)
    c_hol = bmesh.new()
    iw, id_ = w - 2.0 * wall, d - 2.0 * wall
    ik_base = max(0.5, k - wall * 0.586)
    if lid_bosses:
        bx0, by0 = abs(lid_bosses[0][0]), abs(lid_bosses[0][1])
        need_ik = (iw / 2.0 + id_ / 2.0) - (bx0 + by0) + 5.2
        ik = max(ik_base, min(need_ik, iw / 2.0 - 4.0, id_ / 2.0 - 4.0))
    else:
        ik = ik_base
    prism_bm(c_hol, rcham(iw, id_, ik), z_split - 2.0, z_top - roof_t)
    apply_bool(ob, c_hol, 'DIFFERENCE')

    # 2) Optionale eingelassene Luft-Kästchen-Taschen (0.7 mm Vertiefung) separat abziehen
    if recess_cuts is not None:
        bm_rec = bmesh.new()
        recess_cuts(bm_rec)
        apply_bool(ob, bm_rec, 'DIFFERENCE')

    # 3) Optionale obere Slab-Aufnahmestufe / Klappen-Tasche separat abziehen (0 Überlappung mit Durchbrüchen!)
    if top_tray_cut is not None:
        bm_tr = bmesh.new()
        top_tray_cut(bm_tr)
        apply_bool(ob, bm_tr, 'DIFFERENCE')

    # 4) Eck-Schraubbohrungen (einteiliger 90°-Senkkopf-Loft) + Schlitze / Ports
    bm_cut = bmesh.new()
    for (bx, by) in lid_bosses:
        c_sh = circle(1.65, 24, bx, by)
        c_hd = circle(2.9, 24, bx, by)
        loft_bm(bm_cut, [
            (c_sh, z_split - 1.5),
            (c_sh, z_top - 1.4),
            (c_hd, z_top - 0.15),
            (c_hd, z_top + 1.0),
        ], 'Z')
    if extra_cuts is not None:
        extra_cuts(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_port_inserts(prefix, spec, face_y, inward, zc, parent):
    """Feine dunkle Buchsen-Innenleben (dunkler Grund + satinierter Metallkragen, kein Blink-Blink)."""
    bm_d = bmesh.new()
    bm_s = bmesh.new()
    for kind, x, w_, h_, r_ in spec:
        yb = face_y + inward * 2.4
        if kind == "btn":
            # Bündige matte Power-Taste in Gehäusefarbe
            bm_b = bmesh.new()
            prism_bm(bm_b, circle(w_ / 2.0 - 0.25, 28), face_y + inward * 0.15, face_y + inward * 2.2, 'Y', (x, 0, zc))
            mk_obj(prefix + "_PowerBtn", bm_b, M["case"], parent)
            prism_bm(bm_d, circle(w_ / 2.0 - 0.05, 28), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            continue
        if kind == "rund":
            prism_bm(bm_d, circle(w_ / 2.0 - 0.08, 24), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            frame_bm(bm_s, circle(w_ / 2.0 - 0.08, 24), circle(w_ / 2.0 - 0.55, 24), face_y + inward * 0.55, yb, 'Y', (x, 0, zc))
            continue
        prism_bm(bm_d, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
        frame_bm(bm_s, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4),
                 rround(w_ - 0.72, h_ - 0.72, max(0.1, r_ - 0.25), 4), face_y + inward * 0.5, yb, 'Y', (x, 0, zc))
        if kind in ("usba", "usbc", "hdmi"):
            tw, th = (w_ - 3.2, 0.9) if kind != "usbc" else (w_ - 3.2, 0.65)
            prism_bm(bm_d, rround(tw, th, 0.15, 2), face_y + inward * 0.85, yb, 'Y', (x, 0, zc + (0.7 if kind == "usba" else 0.0)))
    mk_obj(prefix + "_Ports_Dark", bm_d, M["port"], parent)
    if len(bm_s.verts) > 0:
        mk_obj(prefix + "_Ports_Shield", bm_s, M["steel"], parent)
    else:
        bm_s.free()

def build_corner_screws(prefix, parent, coords, z_top):
    """Setzt echte schwarz brünierte ISO-10642-M3-Senkkopfschrauben mit Innensechskant bündig in alle Eck-Senkungen (Schrauben statt Klick-Clips!)."""
    bm_hd = bmesh.new()
    bm_hx = bmesh.new()
    for (bx, by) in coords:
        # Bündiger Schraubenkopf (Ø 5.5 mm) minimal 0.08 mm unterhalb Deckeloberkante
        cyl_bm(bm_hd, bx, by, z_top - 0.9, z_top - 0.08, 2.75, 24)
        # Feiner 2.0 mm Innensechskant (dunkel abgesetzt)
        prism_bm(bm_hx, circle(1.15, 6, bx, by), z_top - 0.09, z_top - 0.04, 'Z')
    mk_obj(prefix + "_M3_BlackScrews", bm_hd, M["chamfer"], parent)
    mk_obj(prefix + "_M3_HexSockets", bm_hx, M["fuge"], parent)

def build_flush_slablink_flap(prefix, parent, cx, cy, z_top):
    """Markante, 100% geschlossene federbelastete Schutzklappe (Flush-Shutter) in Gehäusefarbe mit 0,3-mm-Haarfuge & Ausrichtpunkten."""
    # Umlaufende 0.35 mm Haarfuge + markanter feiner Fasenrahmen
    bm_groove = bmesh.new()
    frame_bm(bm_groove, rround(64.8, 16.0, 3.2, 6, cx, cy), rround(63.4, 14.6, 2.5, 6, cx, cy), z_top - 0.45, z_top + 0.02, 'Z')
    mk_obj(prefix + "_Shutter_Groove", bm_groove, M["fuge"], parent)
    # Bündige leicht angefaste Schutzklappe (gleitet beim Aufsetzen federbelastet weg)
    bm_flap = bmesh.new()
    loft_bm(bm_flap, [
        (rround(63.3, 14.5, 2.45, 6, cx, cy), z_top - 0.40),
        (rround(63.3, 14.5, 2.45, 6, cx, cy), z_top - 0.12),
        (rround(62.8, 14.0, 2.20, 6, cx, cy), z_top + 0.02),
    ], 'Z')
    mk_obj(prefix + "_Shutter_Plate", bm_flap, M["case"], parent)
    # Zwei dezente Zentrier-Mikrofasen (Neodym-Führungsmarkierung links & rechts der Klappe)
    bm_dots = bmesh.new()
    for sx in (-1, 1):
        cyl_bm(bm_dots, cx + sx * 25.0, cy, z_top - 0.05, z_top + 0.025, 0.9, 16)
    mk_obj(prefix + "_Shutter_AlignMarks", bm_dots, M["chamfer"], parent)

def build_stealth_feet(prefix, parent, coords, h=2.0):
    """Flache dunkle Gummifüße unten am Gerät (kein sichtbares Gold/Messing von der Seite)."""
    bm = bmesh.new()
    for (fx, fy, fw, fd) in coords:
        prism_bm(bm, rround(fw, fd, min(fw, fd) * 0.35, 6, fx, fy), -h, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm, M["gummi"], parent)

# ==============================================================================
# 4. GERÄT 1: SLAB V18 (206.0 x 125.0 x 22.0 mm) — kantig, Luft-Kästchen rechts, KEIN Kupfer sichtbar!
# ==============================================================================
def build_slab_v18(parent_set, register_export=False, prefix="SlabV18", with_feet=True):
    W, D, K, H = 206.0, 125.0, 3.5, 22.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 2.0
    CHAM = 2.0

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-86.0, 48.0), (46.0, 48.0), (-86.0, -48.0), (46.0, -48.0)]
    LID_M3 = [(-95.5, 55.0), (95.5, 55.0), (-95.5, -55.0), (95.5, -55.0)]
    SL_X, SL_Y = -58.0, 38.0

    def base_cuts(bm):
        for i in range(9):
            vx = 61.0 + i * 4.25
            prism_bm(bm, rround(2.0, 96.0, 0.9, 4, vx, 0.0), -1.0, FLOOR_T + 2.0, 'Z')
        prism_bm(bm, rround(32.0, 10.0, 1.5, 6, SL_X - 10.0, SL_Y), -1.0, FLOOR_T + 2.0, 'Z')
        prism_bm(bm, rround(11.0, 9.0, 1.5, 6, SL_X + 21.0, SL_Y), -1.0, FLOOR_T + 2.0, 'Z')

    base = build_tub(
        "Slab_V18_Bodenplatte", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 3.8, 1.6, 2.2, G, extra_cuts=base_cuts, bottom_cham=0.6
    )

    # Umlaufende V12-Schattenfuge am Übergang Boden/Deckel (z = 1.0..4.0)
    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.4, D - 1.4, K - 0.4), 1.0, 4.05, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)

    FRONT = [("btn", -87.0, 6.4, 6.4, 0), ("usbc", -75.5, 9.2, 3.6, 1.5),
             ("rund", -63.5, 6.2, 6.2, 0), ("usba", -48.5, 13.4, 6.0, 0.5)]
    REAR = [("usba", -79.5, 13.4, 6.0, 0.5), ("usba", -63.8, 13.4, 6.0, 0.5),
            ("usba", -48.1, 13.4, 6.0, 0.5), ("usbc", -30.0, 9.2, 3.6, 1.5),
            ("hdmi", 3.0, 15.6, 6.4, 0.7), ("rj45", 24.0, 16.6, 13.2, 0.6),
            ("ocu", 43.0, 12.6, 6.8, 0.7)]
    ZC = 12.2

    def lid_recess(bm):
        # Kantiges eingelassenes Luft-Kästchen auf der rechten Seite (+X = +103.0 mm, 0.7 mm tief eingefräst)
        prism_bm(bm, rround(94.0, 12.6, 1.2, 4), W / 2.0 - 0.7, W / 2.0 + 1.5, 'X', (0, 0.0, 12.5))

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in FRONT:
            shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (px, 0, ZC))
        for kind, px, pw, ph, pr in REAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (px, 0, ZC))
        # 22 vertikale Abluft-Lamellen im rechten Luft-Kästchen (saubere 2.0 mm Schlitze, 2.1 mm Stege)
        for i in range(22):
            vy = -43.05 + i * 4.1
            prism_bm(bm, rround(1.9, 10.4, 0.85, 4), W / 2.0 - WALL - 2.0, W / 2.0 + 1.0, 'X', (0, vy, 12.5))

    lid = build_lid(
        "Slab_V18_Deckel", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess
    )

    build_port_inserts(prefix + "_Front", FRONT, -D / 2.0, 1, ZC, G)
    build_port_inserts(prefix + "_Rear", REAR, D / 2.0, -1, ZC, G)

    # Stealth-schwarze eloxierte Lamellen + Lichtfalle hinter dem rechten Luft-Kästchen (KEIN Kupfer!)
    bm_fin = bmesh.new()
    box_bm(bm_fin, W / 2.0 - 5.2, W / 2.0 - 4.4, -46.0, 46.0, 6.2, 18.8)
    mk_obj(prefix + "_StealthBaffle", bm_fin, M["baffle"], G)
    bm_bf = bmesh.new()
    for i in range(22):
        vy = -43.05 + i * 4.1
        box_bm(bm_bf, W / 2.0 - 4.4, W / 2.0 - 2.9, vy - 0.2, vy + 0.2, 6.5, 18.5)
    mk_obj(prefix + "_BlackAnodizedFins", bm_bf, M["blackfin"], G)

    # Bündige SlabLink-V17-Klappe oben + schwarze M3-Senkkopfschrauben + dezente Gravur
    build_corner_screws(prefix, G, LID_M3, H)
    build_flush_slablink_flap(prefix, G, SL_X + 6.0, SL_Y, H)
    add_text_mesh("SLAB", 6.2, (62.0, -38.0, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.6)

    if with_feet:
        build_stealth_feet(prefix, G, [(-85.0, -49.0, 12.0, 12.0), (58.0, -49.0, 12.0, 12.0),
                                       (-68.0, 48.0, 46.0, 8.5), (68.0, 48.0, 46.0, 8.5)], h=2.0)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_V18_Bodenplatte.stl", base, {"case": "Slab V18 (Bodenplatte)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": FLOOR_T}),
            ("Slab_V18_Deckel.stl", lid, {"case": "Slab V18 (Deckel mit rechtem Luft-Kaestchen, stealth schwarz)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 5. GERÄT 2: SLAB MINI V18 (128.0 x 125.0 x 32.0 mm, ASRock 4X4 / Mini-STX Board)
# ==============================================================================
def build_slab_mini_v18(parent_set, register_export=False, prefix="SlabMiniV18"):
    W, D, K, H = 128.0, 125.0, 3.5, 32.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 2.4
    CHAM = 2.0

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    # ASRock 4X4 (110 x 117.5 mm) M3 Standoffs
    PCB_M3 = [(-50.0, 50.0), (50.0, 50.0), (-50.0, -50.0), (50.0, -50.0)]
    LID_M3 = [(-56.5, 55.0), (56.5, 55.0), (-56.5, -55.0), (56.5, -55.0)]

    def base_cuts(bm):
        for i in range(6):
            vx = 14.0 + i * 7.0
            prism_bm(bm, rround(3.0, 84.0, 1.2, 4, vx, 0.0), -1.0, FLOOR_T + 2.0, 'Z')
        prism_bm(bm, rround(32.0, 10.0, 1.5, 6, -24.0, 38.0), -1.0, FLOOR_T + 2.0, 'Z')

    base = build_tub(
        "Slab_Mini_V18_Bodenplatte", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 3.8, 1.6, 2.2, G, extra_cuts=base_cuts, bottom_cham=0.6
    )

    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.4, D - 1.4, K - 0.4), 1.0, 4.05, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)

    MFRONT = [("btn", -47.0, 6.4, 6.4, 0), ("usbc", -34.0, 9.2, 3.6, 1.5), ("usbc", -20.0, 9.2, 3.6, 1.5)]
    MREAR = [("rund", -46.0, 8.0, 8.0, 0), ("hdmi", -30.0, 15.6, 6.4, 0.7), ("hdmi", -11.0, 15.6, 6.4, 0.7),
             ("usba", 8.0, 13.4, 6.0, 0.5), ("rj45", 28.0, 16.6, 13.6, 0.6)]
    ZC = 15.5

    def lid_recess(bm):
        # Kantiges Top-Luft-Kästchen oben rechts (wie in v12_1200.png!) + seitliches Abluft-Kästchen rechts
        prism_bm(bm, rround(58.0, 74.0, 1.6, 4, 26.0, 4.0), H - 0.7, H + 1.5, 'Z')
        prism_bm(bm, rround(76.0, 14.0, 1.2, 4), W / 2.0 - 0.7, W / 2.0 + 1.5, 'X', (0, 0.0, 17.5))

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in MFRONT:
            shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (px, 0, ZC))
        for kind, px, pw, ph, pr in MREAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (px, 0, ZC))
        # 13 scharfe parallele Lüftungsschlitze im Top-Luft-Kästchen (wie v12_1200.png)
        for i in range(13):
            vx = 0.8 + i * 4.2
            prism_bm(bm, rround(2.0, 68.0, 0.9, 4, vx, 4.0), H - ROOF_T - 2.0, H + 1.0, 'Z')
        # 17 seitliche Schlitze im rechten Luft-Kästchen
        for i in range(17):
            vy = -33.6 + i * 4.2
            prism_bm(bm, rround(2.0, 11.4, 0.85, 4), W / 2.0 - WALL - 2.0, W / 2.0 + 1.0, 'X', (0, vy, 17.5))

    lid = build_lid(
        "Slab_Mini_V18_Deckel", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess
    )

    build_port_inserts(prefix + "_Front", MFRONT, -D / 2.0, 1, ZC, G)
    build_port_inserts(prefix + "_Rear", MREAR, D / 2.0, -1, ZC, G)

    # Stealth-schwarze Lichtfalle & chromax-schwarze Lamellen hinter den Kästchen (0 Kupfer/Braun!)
    bm_b = bmesh.new()
    box_bm(bm_b, -2.0, 56.0, -33.0, 41.0, H - 4.2, H - 3.2)
    box_bm(bm_b, W / 2.0 - 4.8, W / 2.0 - 3.6, -38.0, 38.0, 10.5, 24.5)
    mk_obj(prefix + "_StealthBaffle", bm_b, M["baffle"], G)

    build_corner_screws(prefix, G, LID_M3, H)
    add_text_mesh("MINI", 5.2, (28.0, -45.0, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.6)
    add_text_mesh("ASROCK 4X4", 2.2, (-26.0, -45.5, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.35)
    build_stealth_feet(prefix, G, [(-46.0, -48.0, 11.0, 11.0), (46.0, -48.0, 11.0, 11.0),
                                   (-26.0, 48.0, 44.0, 8.5), (46.0, 48.0, 11.0, 11.0)], h=2.0)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_Mini_V18_Bodenplatte.stl", base, {"case": "Slab Mini V18 ASRock 4X4 (Bodenplatte)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": FLOOR_T}),
            ("Slab_Mini_V18_Deckel.stl", lid, {"case": "Slab Mini V18 ASRock 4X4 (Deckel mit Top- & Seiten-Luft-Kaestchen)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 6. GERÄT 3: SLABDOCK V18 (218.0 x 137.0 x 16.0 mm — kantiges V12/V18 Tisch-Dock, versteckte Kontakte)
# ==============================================================================
def build_slabdock_v18(parent_set, register_export=False, prefix="SlabDockV18"):
    DW, DD, DK, DH = 218.0, 137.0, 6.0, 16.0
    Z_SPLIT = 10.5
    WALL = 3.0
    FLOOR_T = 2.5
    ROOF_T = 2.5
    CHAM = 1.6

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-96.0, 56.0), (96.0, 56.0), (-96.0, -56.0), (96.0, -56.0)]
    LID_M3 = [(-101.0, 60.5), (101.0, 60.5), (-101.0, -60.5), (101.0, -60.5)]

    DPORTS = [("usbc", -70.0, 9.2, 3.6, 1.5), ("rund", -55.0, 7.2, 7.2, 0), ("hdmi", -35.0, 15.6, 6.4, 0.7),
              ("usbc", -14.0, 9.2, 3.6, 1.5), ("usba", 14.0, 13.4, 6.0, 0.5), ("usba", 34.0, 13.4, 6.0, 0.5)]

    def tub_recess(bm):
        # Linkes seitliches Luft-Kästchen (18 Schlitze, wie v12_1200.png!)
        prism_bm(bm, rround(76.0, 6.8, 1.0, 4), -DW / 2.0 - 1.5, -DW / 2.0 + 0.7, 'X', (0, 0.0, 6.6))

    def tub_cuts(bm):
        for kind, px, pw, ph, pr in DPORTS:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, DD / 2.0 - WALL - 2.0, DD / 2.0 + 2.0, 'Y', (px, 0, 6.5))
        for i in range(18):
            vy = -34.0 + i * 4.0
            prism_bm(bm, rround(1.8, 5.2, 0.8, 4), -DW / 2.0 - 2.0, -DW / 2.0 + WALL + 2.0, 'X', (0, vy, 6.6))

    tub = build_tub(
        "SlabDock_V18_Unterteil", DW, DD, DK, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 5.0, 2.0, 4.2, G, extra_cuts=tub_cuts, recess_cuts=tub_recess, bottom_cham=0.8
    )

    def dock_tray(bm):
        # 0.5 mm tiefe kantige Ablagekontur (206.6 x 125.6 mm) für den Slab V18
        prism_bm(bm, rcham(206.6, 125.6, 3.8), DH - 0.5, DH + 1.0, 'Z')

    lid = build_lid(
        "SlabDock_V18_Oberteil", DW, DD, DK, Z_SPLIT, DH, CHAM, WALL, ROOF_T, LID_M3, G,
        top_tray_cut=dock_tray
    )

    # Umlaufende Fuge bei z = 3.2 mm + Gummisockel
    bm_g = bmesh.new()
    prism_bm(bm_g, rcham(DW - 10.0, DD - 10.0, DK - 2.5), -0.8, 0.05, 'Z')
    mk_obj(prefix + "_RubberBase", bm_g, M["gummi"], G)
    bm_bf = bmesh.new()
    box_bm(bm_bf, -DW / 2.0 + 3.4, -DW / 2.0 + 4.2, -39.0, 39.0, 3.2, 9.8)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    build_corner_screws(prefix, G, LID_M3, DH)
    build_port_inserts(prefix + "_Rear", DPORTS, DD / 2.0, -1, 6.5, G)
    # Bündige geschlossene SlabLink-V17-Klappe auf dem Dock-Boden (Kontakte 100% verdeckt!)
    build_flush_slablink_flap(prefix, G, -52.0, 38.0, DH - 0.5)
    add_text_mesh("SLAB DOCK", 2.8, (0.0, -DD / 2.0 - 0.03, DH * 0.48), G, rot_deg=(90, 0, 0), spacing=1.65)

    if register_export:
        EXPORT_PARTS.extend([
            ("SlabDock_V18_Unterteil.stl", tub, {"case": "SlabDock V18 Tisch-Dock (Unterteil)", "outer_dims_mm": [DW, DD, Z_SPLIT], "min_wall_mm": WALL}),
            ("SlabDock_V18_Oberteil.stl", lid, {"case": "SlabDock V18 Tisch-Dock (Oberteil mit Slab-Zentrierfalz)", "outer_dims_mm": [DW, DD, DH - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 7. GERÄT 4: SLAB MAX V18 GPU-MODUL (206.0 x 125.0 x 54.0 mm) — flach/bündig AUF dem Slab V18!
#    Steht exakt bündig auf dem 206x125x22 mm Slab -> 206 x 125 x 78.5 mm kantiger Monolith!
# ==============================================================================
def build_slab_max_module_v18(parent_set, register_export=False, prefix="SlabMaxV18"):
    W, D, K, H = 206.0, 125.0, 3.5, 54.0
    Z_SPLIT = 26.0
    WALL = 2.8
    FLOOR_T = 2.5
    ROOF_T = 2.5
    CHAM = 2.0

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    # Exakt passend zur neuen SlabMax_V100_SXM2 Platine (188 x 110 mm, V18 Koordinaten aus build_slabmax_v100_sxm2.py)
    PCB_M3 = [(-88.0, 49.0), (88.0, 49.0), (-88.0, -49.0), (88.0, -49.0)]
    HS_M3 = [(-54.0, 13.0), (18.0, 13.0), (-54.0, -35.0), (18.0, -35.0)]
    LID_M3 = [(-95.5, 55.0), (95.5, 55.0), (-95.5, -55.0), (95.5, -55.0)]

    def max_tub_recess(bm):
        # Kantige rechteckige Luft-Kästchen vorn (-Y) und hinten (+Y) im Unterteil (untere Hälfte des V12-Max-Grills)
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - 0.8), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - 0.8), sy * (D / 2.0 + 1.5))
            prism_bm(bm, rround(166.0, 17.5, 1.2, 4), y0, y1, 'Y', (0.0, 0, 15.5))

    def max_tub_cuts(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5))
            for i in range(34):
                vx = -74.25 + i * 4.5
                prism_bm(bm, rround(2.0, 14.5, 0.9, 4), y0, y1, 'Y', (vx, 0, 15.5))
        # Verstecktes Boden-Docking-Fenster (SlabLink V17 + interner OCuLink zum Slab direkt darunter!)
        prism_bm(bm, rround(62.0, 14.0, 2.0, 6, -52.0, 38.0), -1.0, FLOOR_T + 2.0, 'Z')

    tub = build_tub(
        "Slab_Max_V18_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, HS_M3, LID_M3, 6.0, 2.0, 4.5, G, extra_cuts=max_tub_cuts, recess_cuts=max_tub_recess, bottom_cham=0.6
    )

    def max_lid_recess(bm):
        # Kantige rechteckige Luft-Kästchen vorn (-Y) und hinten (+Y) im Oberteil (fortgesetztes vertikales Lamellenbild!)
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - 0.8), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - 0.8), sy * (D / 2.0 + 1.5))
            prism_bm(bm, rround(166.0, 19.5, 1.2, 4), y0, y1, 'Y', (0.0, 0, 38.5))

    def max_lid_cuts(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5))
            for i in range(34):
                vx = -74.25 + i * 4.5
                prism_bm(bm, rround(2.0, 16.5, 0.9, 4), y0, y1, 'Y', (vx, 0, 38.5))

    lid = build_lid(
        "Slab_Max_V18_Oberteil", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=max_lid_cuts, recess_cuts=max_lid_recess
    )

    # Stealth-schwarze innere Lichtfalle + schwarz eloxierte Kühlerlamellen + chromax.black-Lüfter (KEIN Kupfer/Braun!)
    bm_bf = bmesh.new()
    box_bm(bm_bf, -84.0, 84.0, -D / 2.0 + 4.5, -D / 2.0 + 5.6, 5.0, H - 5.0)
    box_bm(bm_bf, -84.0, 84.0, D / 2.0 - 5.6, D / 2.0 - 4.5, 5.0, H - 5.0)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    # Bündige SlabLink-V17-Klappe oben + schwarze M3-Senkkopfschrauben + Gravur "SLAB MAX"
    build_corner_screws(prefix, G, LID_M3, H)
    build_flush_slablink_flap(prefix, G, -52.0, 38.0, H)
    add_text_mesh("SLAB MAX", 5.8, (48.0, -36.0, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.55)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_Max_V18_Unterteil.stl", tub, {"case": "Slab Max V18 GPU-Modul (Unterteil, 206x125 mm bündig auf Slab)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": WALL}),
            ("Slab_Max_V18_Oberteil.stl", lid, {"case": "Slab Max V18 GPU-Modul (Oberteil mit vertikalen Luft-Kaestchen, stealth)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

def build_slab_max_stack_v18(parent_set, register_export=False, prefix="SlabMaxStack"):
    """Baut den kompletten Slab-Max-Monolithen: unten Slab V18 (22 mm), Mittelfuge (2.5 mm), oben bündig Slab Max V18 (54 mm)."""
    R = make_empty(prefix + "_Root", (0, 0, 0), None)
    s_bot = build_slab_v18(R, register_export=False, prefix=prefix + "_Slab", with_feet=True)
    # 2.5 mm Schattenfuge exakt bündig zwischen Slab (z=22) und Max-Modul (z=24.5)
    bm_mf = bmesh.new()
    prism_bm(bm_mf, rcham(206.0 - 1.6, 125.0 - 1.6, 3.0), 21.9, 24.6, 'Z')
    mk_obj(prefix + "_Mittelfuge", bm_mf, M["fuge"], R)
    s_top = build_slab_max_module_v18(R, register_export=register_export, prefix=prefix + "_Max")
    s_top.location.z = 24.5 * MM
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 8. GERÄT 5 & 6: GPU-DOCK SINGLE (236x172x62 mm) & DUAL (246x218x74 mm) MIT SLAB OBEN DRAUF!
#    Kantiges V12-Design mit horizontalen Luft-Kästchen, KEIN Deckel-Lüfterloch, KEIN Kupfer/Braun, KEIN Kabel!
# ==============================================================================
def build_gpu_dock_v18(parent_set, is_dual=False, register_export=False, prefix=None):
    if is_dual:
        W, D, K, H, Z_SPLIT = 246.0, 218.0, 8.0, 74.0, 40.0
        tag = "GPU_Dock_Dual_V18"
        label = "GPU DUAL"
        PCB_M3 = [(-91.0, 81.0), (91.0, 81.0), (-91.0, -81.0), (91.0, -81.0)]
        HS_M3 = [(-18.0 + dx, my + dy) for my in (43.0, -43.0) for dx in (-36.0, 36.0) for dy in (-24.0, 24.0)]
        LID_M3 = [(-114.0, 100.0), (114.0, 100.0), (-114.0, -100.0), (114.0, -100.0)]
        slot_w = 198.0
        tub_z_slots = (11.0, 16.5, 22.0, 27.5, 33.0)
        lid_z_slots = (47.0, 52.5, 58.0, 63.5)
        board_desc = "SlabGPU_V100_SXM2_Dual (195x175 mm, 2x V100 SXM2 90°-gedreht)"
    else:
        W, D, K, H, Z_SPLIT = 236.0, 172.0, 7.0, 62.0, 32.0
        tag = "GPU_Dock_Single_V18"
        label = "GPU SXM2"
        PCB_M3 = [(-76.0, 46.0), (76.0, 46.0), (-76.0, -46.0), (76.0, -46.0)]
        HS_M3 = [(-9.0 + dx, -10.0 + dy) for dx in (-36.0, 36.0) for dy in (-24.0, 24.0)]
        LID_M3 = [(-109.0, 77.0), (109.0, 77.0), (-109.0, -77.0), (109.0, -77.0)]
        slot_w = 188.0
        tub_z_slots = (10.0, 15.5, 21.0, 26.5)
        lid_z_slots = (39.5, 45.0, 50.5)
        board_desc = "SlabGPU_V100_SXM2_Single (165x105 mm, 1x V100 SXM2 90°-gedreht)"

    pfx = prefix or tag
    WALL = 3.0
    FLOOR_T = 3.0
    ROOF_T = 3.0
    CHAM = 2.2

    G = make_empty(pfx + "_Root", (0, 0, 0), None)

    def tub_recess(bm):
        # Kantige eingelassene horizontale Luft-Kästchen vorn (-Y), hinten (+Y) und seitlich (±X) im Unterteil
        zh0 = min(tub_z_slots) - 2.6
        zh1 = max(tub_z_slots) + 2.6
        zc = 0.5 * (zh0 + zh1)
        zh = zh1 - zh0
        prism_bm(bm, rround(slot_w + 6.0, zh, 1.4, 4), -D / 2.0 - 1.5, -D / 2.0 + 0.9, 'Y', (0.0, 0, zc))
        prism_bm(bm, rround(slot_w * 0.72, zh, 1.4, 4), D / 2.0 - 0.9, D / 2.0 + 1.5, 'Y', (24.0, 0, zc))
        # Seitliche Luft-Kästchen links & rechts (markanter kantiger Look + Zusatz-Luftquerschnitt!)
        side_l = D * 0.54
        for sx in (-1, 1):
            x0, x1 = min(sx * (W / 2.0 - 0.9), sx * (W / 2.0 + 1.5)), max(sx * (W / 2.0 - 0.9), sx * (W / 2.0 + 1.5))
            prism_bm(bm, rround(side_l + 5.0, zh, 1.2, 4), x0, x1, 'X', (0, 0.0, zc))

    def tub_cuts(bm):
        side_l = D * 0.54
        for zz in tub_z_slots:
            prism_bm(bm, rround(slot_w, 2.6, 1.2, 4), -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (0.0, 0, zz))
            prism_bm(bm, rround(slot_w * 0.68, 2.6, 1.2, 4), D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (24.0, 0, zz))
            for sx in (-1, 1):
                x0, x1 = min(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0)), max(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0))
                prism_bm(bm, rround(side_l, 2.6, 1.2, 4), x0, x1, 'X', (0, 0.0, zz))
        prism_bm(bm, rround(26.0, 18.0, 2.0, 4), D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (-W / 2.0 + 34.0, 0, 18.0))

    tub = build_tub(
        f"{tag}_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, HS_M3, LID_M3, 7.5, 2.0, 5.7, G, extra_cuts=tub_cuts, recess_cuts=tub_recess, bottom_cham=0.8
    )

    # Umlaufende Schattenfuge zwischen Unterteil und Oberteil (z = Z_SPLIT..Z_SPLIT+0.9)
    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.4, D - 1.4, K - 0.45), Z_SPLIT - 0.05, Z_SPLIT + 0.95, 'Z')
    mk_obj(pfx + "_MidGroove", bm_fg, M["fuge"], G)

    def lid_recess(bm):
        zh0 = min(lid_z_slots) - 2.6
        zh1 = max(lid_z_slots) + 2.6
        zc = 0.5 * (zh0 + zh1)
        zh = zh1 - zh0
        prism_bm(bm, rround(slot_w + 6.0, zh, 1.4, 4), -D / 2.0 - 1.5, -D / 2.0 + 0.9, 'Y', (0.0, 0, zc))
        prism_bm(bm, rround(slot_w + 6.0, zh, 1.4, 4), D / 2.0 - 0.9, D / 2.0 + 1.5, 'Y', (0.0, 0, zc))
        side_l = D * 0.54
        for sx in (-1, 1):
            x0, x1 = min(sx * (W / 2.0 - 0.9), sx * (W / 2.0 + 1.5)), max(sx * (W / 2.0 - 0.9), sx * (W / 2.0 + 1.5))
            prism_bm(bm, rround(side_l + 5.0, zh, 1.2, 4), x0, x1, 'X', (0, 0.0, zc))

    def lid_tray(bm):
        # Kantige bündige 0.8 mm tiefe Aufnahme-Stufe oben für den Slab V18 (206.6 x 125.6 mm, KEIN rundes Lüfterloch!)
        prism_bm(bm, rcham(206.6, 125.6, 3.8), H - 0.8, H + 1.0, 'Z')

    def lid_cuts(bm):
        side_l = D * 0.54
        for zz in lid_z_slots:
            prism_bm(bm, rround(slot_w, 2.6, 1.2, 4), -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (0.0, 0, zz))
            prism_bm(bm, rround(slot_w, 2.6, 1.2, 4), D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (0.0, 0, zz))
            for sx in (-1, 1):
                x0, x1 = min(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0)), max(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0))
                prism_bm(bm, rround(side_l, 2.6, 1.2, 4), x0, x1, 'X', (0, 0.0, zz))
        # Verdeckter interner Durchlass unter dem Slab für SlabLink V17 + versteckten OCuLink-Kanal (im Muldenboden)
        prism_bm(bm, rround(62.0, 14.0, 2.0, 6, -52.0, 38.0), H - ROOF_T - 2.0, H - 0.75, 'Z')

    lid = build_lid(
        f"{tag}_Oberteil", W, D, K, Z_SPLIT + 0.8, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess, top_tray_cut=lid_tray
    )

    # Stealth-schwarze Lichtfalle & chromax.black-Lamellenwand hinter allen Luft-Kästchen (0 braun, 0 orange Kupfer!)
    bm_bf = bmesh.new()
    box_bm(bm_bf, -slot_w / 2.0 - 4.0, slot_w / 2.0 + 4.0, -D / 2.0 + 4.8, -D / 2.0 + 6.0, 6.0, H - 6.0)
    box_bm(bm_bf, -slot_w / 2.0 - 4.0, slot_w / 2.0 + 4.0, D / 2.0 - 6.0, D / 2.0 - 4.8, 6.0, H - 6.0)
    box_bm(bm_bf, -W / 2.0 + 4.8, -W / 2.0 + 6.0, -D * 0.30, D * 0.30, 6.0, H - 6.0)
    box_bm(bm_bf, W / 2.0 - 6.0, W / 2.0 - 4.8, -D * 0.30, D * 0.30, 6.0, H - 6.0)
    mk_obj(pfx + "_StealthBaffle", bm_bf, M["baffle"], G)

    # Markante horizontale Seiten-Akzent-Luft-Kästchen auf links/rechts + schwarze M3-Senkkopfschrauben oben
    build_corner_screws(pfx, G, LID_M3, H)
    # Dezente Front-Gravur oben rechts + flacher Gummisockel
    bm_gb = bmesh.new()
    prism_bm(bm_gb, rcham(W - 12.0, D - 12.0, K - 3.0), -1.2, 0.05, 'Z')
    mk_obj(pfx + "_RubberBase", bm_gb, M["gummi"], G)
    add_text_mesh(label, 4.6, (W / 2.0 - 28.0, -D / 2.0 - 0.03, H - 5.0), G, rot_deg=(90, 0, 0), spacing=1.6)
    build_flush_slablink_flap(pfx, G, -52.0, 38.0, H - 0.8)

    if register_export:
        EXPORT_PARTS.extend([
            (f"{tag}_Unterteil.stl", tub, {"case": f"{tag} (Unterteil, {board_desc})", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": WALL}),
            (f"{tag}_Oberteil.stl", lid, {"case": f"{tag} (Oberteil mit Slab-Aufnahmestufe & verstecktem SlabLink/OCuLink)", "outer_dims_mm": [W, D, round(H - (Z_SPLIT + 0.8), 2)], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G, H

def build_gpu_dock_with_slab_on_top(parent_set, is_dual=False, register_export=False, prefix=None):
    """Baut das GPU-Dock (Single oder Dual) mit dem Slab V18 bündig OBEN DRAUF (versteckte Verbindung, 0 Kabel!)."""
    pfx = prefix or ("GDockDualAsm" if is_dual else "GDockSingleAsm")
    R = make_empty(pfx + "_Root", (0, 0, 0), None)
    gd, H_dock = build_gpu_dock_v18(R, is_dual=is_dual, register_export=register_export, prefix=pfx + "_Dock")
    slab = build_slab_v18(R, register_export=False, prefix=pfx + "_SlabTop", with_feet=False)
    # Slab sitzt exakt in der 0.8 mm tiefen Aufnahmestufe oben auf dem GPU-Dock (z = H_dock - 0.6 mm)
    slab.location.z = (H_dock - 0.6) * MM
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 9. GERÄT 7: SLAB DISPLAY 27" 4K (614 x 356 x 34 mm) MIT ANGEDOCKTEM SLAB HINTEN
# ==============================================================================
def build_display_v18(parent_set, prefix="SlabDisplayV18", with_slab_back=True, tilt_deg=18.0):
    MON_W, MON_H, DEPTH = 614.0, 356.0, 34.0
    ZC = MON_H / 2.0
    R = make_empty(prefix + "_Root", (0, 0, 0), None)
    MB = make_empty(prefix + "_Body", (0, 0, 0), R)

    # Front-Rahmen + Schwarzglas + 4K-Bildfläche (Wallpaper aus V12)
    bm = bmesh.new()
    prism_bm(bm, rcham(MON_W, MON_H, 4.0), 0.0, 7.5, 'Y', (0, 0, ZC))
    mk_obj(prefix + "_Frame", bm, M["case"], MB)

    bm = bmesh.new()
    prism_bm(bm, rcham(MON_W - 1.2, MON_H - 1.2, 3.5), -0.6, 0.2, 'Y', (0, 0, ZC))
    mk_obj(prefix + "_Glass", bm, M["glass"], MB)

    scr = bpy.data.materials.new(prefix + "_ScreenMat")
    scr.use_nodes = True
    nt_ = scr.node_tree
    bb = nt_.nodes["Principled BSDF"]
    bb.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bb.inputs["Roughness"].default_value = 0.08
    tc = nt_.nodes.new("ShaderNodeTexCoord")
    sp = nt_.nodes.new("ShaderNodeSeparateXYZ")
    nt_.links.new(tc.outputs["Generated"], sp.inputs[0])
    if WALL_IMG is not None:
        cb = nt_.nodes.new("ShaderNodeCombineXYZ")
        nt_.links.new(sp.outputs["X"], cb.inputs["X"])
        nt_.links.new(sp.outputs["Z"], cb.inputs["Y"])
        ti = nt_.nodes.new("ShaderNodeTexImage")
        ti.image = WALL_IMG
        ti.extension = 'EXTEND'
        nt_.links.new(cb.outputs[0], ti.inputs["Vector"])
        col_ = ti.outputs["Color"]
    else:
        cr = nt_.nodes.new("ShaderNodeValToRGB")
        nt_.links.new(sp.outputs["Z"], cr.inputs[0])
        cr.color_ramp.elements[0].color = (0.012, 0.020, 0.040, 1.0)
        cr.color_ramp.elements[1].color = (0.14, 0.17, 0.24, 1.0)
        col_ = cr.outputs[0]
    nt_.links.new(col_, bb.inputs["Emission Color"])
    bb.inputs["Emission Strength"].default_value = 1.65

    bm = bmesh.new()
    prism_bm(bm, rcham(596.0, 335.0, 0.5), -0.72, -0.62, 'Y', (0, 0, ZC + 5.0))
    mk_obj(prefix + "_Panel", bm, scr, MB)

    # Kantiger Rücken-Buckel (404 x 250 mm, 45°-Fasen)
    bm = bmesh.new()
    rings = [(rcham(404.0, 250.0, 12.0), 7.5), (rcham(404.0, 250.0, 12.0), DEPTH - 2.2), (rcham(399.6, 245.6, 10.2), DEPTH)]
    faces = loft_bm(bm, rings, 'Y', (0, 0, ZC - 8.0))
    ns = len(rings[0][0])
    for i in range(ns, 2 * ns):
        faces[i].material_index = 1
    mk_obj(prefix + "_BackHousing", bm, [M["case"], M["chamfer"]], MB)

    # Kleine Gummifüße unten
    bm = bmesh.new()
    for sx in (-1, 1):
        prism_bm(bm, rround(52.0, 7.0, 2.5, 6, sx * 215.0, 4.0), -2.0, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm, M["gummi"], MB)

    # Klappständer hinten (U-Bügel aus schwarz eloxiertem Alu, sauber ausgeklappt auf den Boden!)
    hy, hz = 11.0, 344.0
    th = math.radians(tilt_deg)
    ks_len = 338.0
    # Winkel so berechnen, dass die untere Kante des U-Bügels exakt den Boden berührt
    val = ((hz + 2.0) * math.cos(th) - (hy - 6.8) * math.sin(th)) / ks_len
    ks_open = math.degrees(th + math.acos(max(-1.0, min(1.0, val))))

    KS = make_empty(prefix + "_Kickstand", (0, hy, hz), MB)
    bm = bmesh.new()
    for sx in (-1, 1):
        box_bm(bm, sx * 222.0 - 8.0, sx * 222.0 + 8.0, -3.0, 3.0, -ks_len + 10.0, -2.0)
    box_bm(bm, -230.0, 230.0, -3.0, 3.0, -ks_len, -ks_len + 14.0)
    mk_obj(prefix + "_StandFrame", bm, M["stand"], KS)
    KS.rotation_euler.x = math.radians(ks_open)

    # Gelenkblöcke oben hinten
    bm = bmesh.new()
    for sx in (-1, 1):
        box_bm(bm, sx * 222.0 - 13.0, sx * 222.0 - 8.5, 7.5, 15.5, hz - 7.0, hz + 7.0)
        box_bm(bm, sx * 222.0 + 8.5, sx * 222.0 + 13.0, 7.5, 15.5, hz - 7.0, hz + 7.0)
    mk_obj(prefix + "_Hinges", bm, M["chamfer"], MB)

    # Slab V18 hinten bündig angedockt (ohne Kabel, versteckte Verbindung am Rücken-Buckel!)
    if with_slab_back:
        sl_back = build_slab_v18(MB, register_export=False, prefix=prefix + "_SlabDocked", with_feet=False)
        sl_back.location = (0.0, (DEPTH + 0.5) * MM, (ZC + 42.0) * MM)
        sl_back.rotation_euler = (math.radians(-90.0), math.radians(180.0), 0.0)

    MB.location = (0.0, -6.8 * MM, 2.0 * MM)
    R.rotation_euler.x = math.radians(-tilt_deg)
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 10. ALLE 8 RENDER-SETS BAUEN & ALLE 12 STLs/OBJs EXPORTIEREN + PRÜFEN
# ==============================================================================
SETS = {
    "P01": make_empty("SET_01_Slab",      (0, 0, 0)),
    "P02": make_empty("SET_02_Mini",      (3000, 0, 0)),
    "P03": make_empty("SET_03_Dock",      (6000, 0, 0)),
    "P04": make_empty("SET_04_Max",       (9000, 0, 0)),
    "P05": make_empty("SET_05_GDockS",    (12000, 0, 0)),
    "P06": make_empty("SET_06_GDockD",    (15000, 0, 0)),
    "P07": make_empty("SET_07_Display",   (18500, 0, 0)),
    "P08": make_empty("SET_08_Family",    (23000, 0, 0)),
}

# Sets 1..6 (registrieren gleichzeitig alle 12 druck-/CNC-fertigen V18-STLs!)
p1 = build_slab_v18(SETS["P01"], register_export=True, prefix="P01_Slab")
p1.location.z = 2.0 * MM

p2 = build_slab_mini_v18(SETS["P02"], register_export=True, prefix="P02_Mini")
p2.location.z = 2.0 * MM

p3 = build_slabdock_v18(SETS["P03"], register_export=True, prefix="P03_Dock")
p3.location.z = 0.8 * MM

p4 = build_slab_max_stack_v18(SETS["P04"], register_export=True, prefix="P04_Max")
p4.location.z = 2.0 * MM

p5 = build_gpu_dock_with_slab_on_top(SETS["P05"], is_dual=False, register_export=True, prefix="P05_GDockSingle")
p5.location.z = 1.2 * MM

p6 = build_gpu_dock_with_slab_on_top(SETS["P06"], is_dual=True, register_export=True, prefix="P06_GDockDual")
p6.location.z = 1.2 * MM

# Set 7: 27" 4K Display (links Rückansicht 3/4 mit angedocktem Slab V18 + Klappständer, rechts Vorderansicht 4K-Screen!)
p7_back = build_display_v18(SETS["P07"], prefix="P07_DispBack", with_slab_back=True, tilt_deg=16.0)
p7_back.location = (-330.0 * MM, 20.0 * MM, 0.0)
p7_back.rotation_euler = (math.radians(-16.0), 0.0, math.radians(160.0))

p7_front = build_display_v18(SETS["P07"], prefix="P07_DispFront", with_slab_back=True, tilt_deg=16.0)
p7_front.location = (340.0 * MM, -10.0 * MM, 0.0)
p7_front.rotation_euler = (math.radians(-16.0), 0.0, math.radians(-16.0))

# Set 8: Komplette V18-Familie (harmonisches Gruppen-Lineup wie v12_2540.png, ohne SlabPacks!)
f_disp = build_display_v18(SETS["P08"], prefix="P08_Disp", with_slab_back=True, tilt_deg=18.0)
f_disp.location = (0.0, 210.0 * MM, 0.0)

# Links: SlabDock V18 + Slab V18 + Slab Mini (ASRock) gestapelt
f_dock = build_slabdock_v18(SETS["P08"], register_export=False, prefix="P08_Dock")
f_dock.location = (-410.0 * MM, -110.0 * MM, 0.8 * MM)
f_slab = build_slab_v18(SETS["P08"], register_export=False, prefix="P08_Slab", with_feet=False)
f_slab.location = (-410.0 * MM, -110.0 * MM, 16.3 * MM)
f_mini = build_slab_mini_v18(SETS["P08"], register_export=False, prefix="P08_Mini")
f_mini.location = (-449.0 * MM, -110.0 * MM, 40.3 * MM)

# Mitte-Links: Slab Max V18 flach/bündig auf Slab V18
f_max = build_slab_max_stack_v18(SETS["P08"], register_export=False, prefix="P08_Max")
f_max.location = (-130.0 * MM, -135.0 * MM, 2.0 * MM)

# Mitte-Rechts: GPU-Dock Single V100 SXM2 mit Slab V18 oben drauf
f_gds = build_gpu_dock_with_slab_on_top(SETS["P08"], is_dual=False, register_export=False, prefix="P08_GDS")
f_gds.location = (150.0 * MM, -120.0 * MM, 1.2 * MM)

# Rechts: GPU-Dock Dual V100 SXM2 mit Slab V18 oben drauf
f_gdd = build_gpu_dock_with_slab_on_top(SETS["P08"], is_dual=True, register_export=False, prefix="P08_GDD")
f_gdd.location = (445.0 * MM, -100.0 * MM, 1.2 * MM)

bpy.context.view_layer.update()

# --- 12 STLs & OBJs exportieren und 100% auf Manifoldness + mm-Bounding-Box prüfen ---
def read_binary_stl_bbox(stl_path):
    with open(stl_path, "rb") as f:
        f.read(80)
        n_tri = struct.unpack("<I", f.read(4))[0]
        xs, ys, zs = [], [], []
        for _ in range(n_tri):
            d_ = struct.unpack("<12fH", f.read(50))
            xs.extend((d_[3], d_[6], d_[9]))
            ys.extend((d_[4], d_[7], d_[10]))
            zs.extend((d_[5], d_[8], d_[11]))
    return {
        "stl_triangles": n_tri,
        "bbox_size_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "file_size_kb": round(os.path.getsize(stl_path) / 1024.0, 1),
    }

report = {"project": "SlabBoard V18 – Kantige Gehaeuse mit Luft-Kaestchen (PCBWay/JLCPCB)", "date": "2026-11-23", "units": "mm", "parts": []}
for stl_name, ob, meta in EXPORT_PARTS:
    m_stat = finalize_manifold(ob)
    stl_path = os.path.join(CAD_OUT, stl_name)
    obj_path = os.path.join(CAD_OUT, stl_name.replace(".stl", ".obj"))

    old_p = ob.parent
    old_loc = ob.location.copy()
    ob.parent = None
    ob.location = (0, 0, 0)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1000.0, use_scene_unit=False, ascii_format=False)
    bpy.ops.wm.obj_export(filepath=obj_path, export_selected_objects=True, global_scale=1000.0, export_materials=False)

    ob.parent = old_p
    ob.location = old_loc
    bpy.context.view_layer.update()

    s_chk = read_binary_stl_bbox(stl_path)
    entry = {"filename": stl_name, "obj_filename": os.path.basename(obj_path), **meta, **m_stat, **s_chk}
    report["parts"].append(entry)
    log(f"STL: {stl_name:36s} | Manifold={m_stat['is_manifold']} (nm={m_stat['non_manifold_edges']}) | BBox={s_chk['bbox_size_mm']} mm | Vol={m_stat['volume_cm3']} cm³")

with open(os.path.join(CAD_OUT, "stl_verification_report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

# ==============================================================================
# 11. STUDIO-BÜHNE (V12-Stil: weiche warmgraue Hohlkehle mit dunklem Horizont, AgX EEVEE Raytracing)
# ==============================================================================
bm_fl = bmesh.new()
prof = [(-6.0, 0.0), (2.4, 0.0)] + [
    (2.4 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5)
    for a in range(6, 91, 6)
] + [(3.9, 5.5)]
rows = [[bm_fl.verts.new((x, y, z)) for (y, z) in prof] for x in (-4.0, 28.0)]
for i in range(len(prof) - 1):
    bm_fl.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
me_fl = bpy.data.meshes.new("Studioboden")
bm_fl.to_mesh(me_fl)
bm_fl.free()
for p in me_fl.polygons:
    p.use_smooth = True
ob_fl = bpy.data.objects.new("Studioboden", me_fl)
sc.collection.objects.link(ob_fl)
fm = make_mat("V18_StudioFloor", (0.092, 0.091, 0.090), rough=0.68, spec=0.12)
try:
    nt_ = fm.node_tree
    bb_ = nt_.nodes["Principled BSDF"]
    geo = nt_.nodes.new("ShaderNodeNewGeometry")
    sp_ = nt_.nodes.new("ShaderNodeSeparateXYZ")
    ab = nt_.nodes.new("ShaderNodeMath")
    ab.operation = 'ABSOLUTE'
    mr_ = nt_.nodes.new("ShaderNodeMapRange")
    mr_.interpolation_type = 'SMOOTHERSTEP'
    mr_.inputs["From Min"].default_value = 0.75
    mr_.inputs["From Max"].default_value = 2.6
    mr_.inputs["To Min"].default_value = 1.0
    mr_.inputs["To Max"].default_value = 0.18
    mul = nt_.nodes.new("ShaderNodeVectorMath")
    mul.operation = 'SCALE'
    mul.inputs[0].default_value = (0.092, 0.091, 0.090)
    nt_.links.new(geo.outputs["Position"], sp_.inputs[0])
    nt_.links.new(sp_.outputs["Y"], ab.inputs[0])
    nt_.links.new(ab.outputs[0], mr_.inputs["Value"])
    nt_.links.new(mr_.outputs["Result"], mul.inputs["Scale"])
    nt_.links.new(mul.outputs["Vector"], bb_.inputs["Base Color"])
except Exception:
    pass
ob_fl.data.materials.append(fm)

w = bpy.data.worlds.new("V18_StudioWorld")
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
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg2 = nt.nodes.new("ShaderNodeBackground")
    bg2.inputs[0].default_value = (0.015, 0.015, 0.016, 1.0)
    bg2.inputs[1].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(bg2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs["Surface"])
except Exception:
    bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1.0)

RIG = make_empty("LightRig", (0, 0, 0))
AIM = make_empty("LightAim", (0, 0, 35.0), RIG)
LIGHTS = []

def add_light(name, rel_m, size_m, energy, shape='SQUARE', size_y=None):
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
    LIGHTS.append((ld, energy))
    return lo

add_light("Key",      (0.55, -0.72, 0.80), 0.80, 14.0)
add_light("Top",      (0.00, -0.05, 1.15), 1.50, 7.5,  'RECTANGLE', 0.65)
add_light("RimBack",  (0.00,  0.90, 0.50), 1.90, 15.0, 'RECTANGLE', 0.38)
add_light("RimLeft",  (-0.90, 0.25, 0.34), 1.00, 11.0, 'RECTANGLE', 0.26)
add_light("RimRight", (0.90,  0.28, 0.34), 1.00, 10.0, 'RECTANGLE', 0.26)
add_light("Fill",     (-0.68, -0.58, 0.38), 1.00, 5.5)

cam_d = bpy.data.cameras.new("V18_Cam")
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.005
cam_d.clip_end = 60.0
cam = bpy.data.objects.new("V18_Cam", cam_d)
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

blend_path = os.path.join(BL_DIR, "Slab_V18_Cases.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
log("Master-Blend gespeichert: " + blend_path)

from bpy_extras.object_utils import world_to_camera_view

def render_part(set_key, out_name, az_deg, el_deg, lens_mm, fill=0.78, rig_scale=1.0):
    target_set = SETS[set_key]
    for k_, s_ in SETS.items():
        vis = (k_ == set_key)
        for ch in s_.children_recursive:
            if ch.type == 'MESH':
                ch.hide_render = not vis
                ch.hide_viewport = not vis
    bpy.context.view_layer.update()

    meshes = [ch for ch in target_set.children_recursive if ch.type == 'MESH']
    pts = [ob.matrix_world @ Vector(v) for ob in meshes for v in ob.bound_box]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    cz = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))
    tgt = Vector((cx, cy, cz))

    RIG.location = (cx, cy, 0.0)
    RIG.scale = (rig_scale, rig_scale, rig_scale)
    for ld, base_e in LIGHTS:
        ld.energy = base_e * rig_scale * rig_scale

    cam_d.lens = lens_mm
    cam_d.shift_x = 0.0
    cam_d.shift_y = 0.0

    az, el = math.radians(az_deg), math.radians(el_deg)
    dir_v = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    dist = 1.2
    for _ in range(10):
        cam.location = tgt + dir_v * dist
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        uvs = [world_to_camera_view(sc, cam, p) for p in pts]
        sx_ = max(u.x for u in uvs) - min(u.x for u in uvs)
        sy_ = max(u.y for u in uvs) - min(u.y for u in uvs)
        dist *= max(sx_ / fill, sy_ / (fill * 0.86))

    cam.location = tgt + dir_v * dist
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    uvs = [world_to_camera_view(sc, cam, p) for p in pts]
    cam_d.shift_x = 0.5 * (max(u.x for u in uvs) + min(u.x for u in uvs)) - 0.5
    cam_d.shift_y = (0.5 * (max(u.y for u in uvs) + min(u.y for u in uvs)) - 0.5) * (1440.0 / 2560.0)

    out_path = os.path.join(PART_OUT, out_name)
    r.filepath = out_path
    r.image_settings.file_format = 'PNG'
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"Gerendert: {out_name} ({time.time() - t0:.1f} s)")

render_part("P01", "Part_01_Slab_V18.png",                 az_deg=32.0,  el_deg=24.0, lens_mm=58.0, fill=0.76, rig_scale=1.0)
render_part("P02", "Part_02_Slab_Mini_ASRock.png",         az_deg=34.0,  el_deg=26.0, lens_mm=58.0, fill=0.74, rig_scale=1.0)
render_part("P03", "Part_03_SlabDock_V18.png",             az_deg=-34.0, el_deg=25.0, lens_mm=58.0, fill=0.76, rig_scale=1.0)
render_part("P04", "Part_04_Slab_Max_auf_Slab.png",        az_deg=32.0,  el_deg=22.0, lens_mm=55.0, fill=0.75, rig_scale=1.15)
render_part("P05", "Part_05_GPU_Dock_Single_Slab_oben.png",az_deg=32.0,  el_deg=24.0, lens_mm=54.0, fill=0.76, rig_scale=1.2)
render_part("P06", "Part_06_GPU_Dock_Dual_Slab_oben.png",  az_deg=32.0,  el_deg=24.0, lens_mm=54.0, fill=0.76, rig_scale=1.3)
render_part("P07", "Part_07_Slab_Display_27_4K.png",       az_deg=4.0,   el_deg=15.0, lens_mm=46.0, fill=0.84, rig_scale=2.2)
render_part("P08", "Part_08_Komplette_V18_Familie.png",    az_deg=6.0,   el_deg=19.0, lens_mm=45.0, fill=0.86, rig_scale=2.5)

log("ALLE V18 STLs (12) & EINZELBILDER (8) ERFOLGREICH FERTIGGESTELLT.")
