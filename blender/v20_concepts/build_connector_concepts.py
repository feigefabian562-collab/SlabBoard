# -*- coding: utf-8 -*-
# Blender 4.4: SlabBoard V20 Design-Sprint – 4 radikal sauberere High-End-Connector-Konzepte (A–D)
#   Konzept A: "Rear-Edge Flush Bar" (durchgängige 18-mm-Satin-Obsidian-Rückkanten-Leiste, 82% Deckel 100% glatt)
#   Konzept B: "Invisible Monolith Seam" (0 Rahmen, 0 Linien, nur 0.25-mm Schattenfuge im hinteren Drittel y=+22 mm)
#   Konzept C: "Sculpted Rear-Step Shoulder" (echte Body-Formänderung: 2.6 mm tiefere CNC-Architektur-Schulter hinten)
#   Konzept D: "Minimalist Center Jewel" (kompakt mittig 68x18 mm Ton-in-Ton #16181D + 3-mm Gold/Bronze-Mikroakzent)
#
# Jedes Konzept wird als edles Duo (vorn links: GESCHLOSSEN im Solo-Betrieb | hinten rechts: OFFEN mit Gold-Connector)
# in tiefem, realistischem Obsidian-Dunkelstudio (#111215, NICHT ausgewaschen hellgrau!) in 1920x1080 gerendert.
#
# Aufruf:
#   & "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" -b --factory-startup -P .\blender\v20_concepts\build_connector_concepts.py

import bpy
import bmesh
import os
import math
import time
from mathutils import Vector

SB = r"."
OUT_DIR = os.path.join(SB, "out", "v20_concepts")
BL_DIR = os.path.join(SB, "blender", "v20_concepts")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(BL_DIR, exist_ok=True)

MM = 0.001

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

log("Starte V20 Connector-Design-Studie (Konzepte A–D) in Blender " + bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "SlabBoard_V20_Connector_Concepts"
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

# ==============================================================================
# 1. ECHTES TIEFES OBSIDIAN-STEALTH-MATERIALSYSTEM (#111215, KEIN AUSGEWASCHENES GRAU!)
# ==============================================================================
def make_mat(name, color, metal=0.0, rough=0.5, spec=0.35, grain=0.0, grain_scale=5400.0, coat=0.0, emis=None, emis_str=0.0):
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
    if emis is not None:
        b.inputs["Emission Color"].default_value = (*emis, 1.0)
        b.inputs["Emission Strength"].default_value = emis_str
    if grain > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        bp = nt.nodes.new("ShaderNodeBump")
        nz.inputs["Scale"].default_value = grain_scale
        nz.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        bp.inputs["Strength"].default_value = grain
        bp.inputs["Distance"].default_value = 0.000025
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = max(0.06, rough - 0.035)
        mr.inputs["To Max"].default_value = min(0.95, rough + 0.035)
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m

M = {
    # Echtes tiefmattes Obsidian-Schwarz (#111215): niedriges Albedo, feine Glasperlen-Struktur
    "obsidian":     make_mat("V20_Obsidian_111215",   (0.0058, 0.0062, 0.0074), metal=0.26, rough=0.45, spec=0.36, grain=0.28),
    # Satin-Obsidian (minimal glatter, Ton-in-Ton #16181D für Rear-Edge Bar, Rear-Step & Center Jewel)
    "satin_bar":    make_mat("V20_SatinObsidian_1618",(0.0082, 0.0088, 0.0108), metal=0.28, rough=0.40, spec=0.38, grain=0.14, grain_scale=7500.0),
    # Tiefes eloxiertes Gunmetal NUR auf den schmalen 45°-Gehäuse-Eckfasen (dezenter Leica-Kanten-Schimmer)
    "chamfer_dark": make_mat("V20_DarkChamfer",       (0.016,  0.018,  0.022),  metal=0.82, rough=0.26, spec=0.48),
    # Schattenfuge / tiefschwarzer PEEK-Connector-Schacht
    "fuge":         make_mat("V20_ShadowSeam",        (0.0018, 0.0020, 0.0024), metal=0.0,  rough=0.72, spec=0.12),
    "peek":         make_mat("V20_PEEK_Black",        (0.0026, 0.0028, 0.0034), metal=0.0,  rough=0.52, spec=0.22),
    "rail":         make_mat("V20_DarkTitanRail",     (0.014,  0.0155, 0.019),  metal=0.78, rough=0.30, spec=0.45),
    "baffle":       make_mat("V20_StealthBaffle",     (0.0025, 0.0027, 0.0032), metal=0.15, rough=0.75, spec=0.12),
    "blackfin":     make_mat("V20_BlackAnodizedFin",  (0.008,  0.0085, 0.010),  metal=0.85, rough=0.34, spec=0.42),
    "gummi":        make_mat("V20_RubberFoot",        (0.005,  0.0052, 0.0058), metal=0.0,  rough=0.88, spec=0.16),
    "port":         make_mat("V20_PortRecess",        (0.0022, 0.0024, 0.0030), metal=0.0,  rough=0.75, spec=0.16),
    "steel":        make_mat("V20_PortShield",        (0.14,   0.15,   0.17),   metal=0.92, rough=0.28, spec=0.50),
    "gold":         make_mat("V20_ENIG_Gold",         (1.00,   0.74,   0.26),   metal=1.0,  rough=0.18, spec=0.60),
    "bronze":       make_mat("V20_WarmBronze_Accent", (0.72,   0.52,   0.26),   metal=0.96, rough=0.24, spec=0.55),
    "gravur":       make_mat("V20_LaserMark_Subtle",  (0.16,   0.17,   0.19),   metal=0.35, rough=0.55, spec=0.35),
    "led_warm":     make_mat("V20_MicroLED_Amber",    (0.15,   0.10,   0.04),   metal=0.0,  rough=0.15, emis=(1.0, 0.74, 0.38), emis_str=6.5),
}

# ==============================================================================
# 2. GEOMETRIE-HELFER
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

def add_text_mesh(body, size_mm, loc_mm, parent, rot_deg=(0, 0, 0), spacing=1.65, mat=None):
    cu = bpy.data.curves.new("Txt_" + body[:12], 'FONT')
    cu.body = body
    cu.size = size_mm * MM
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    cu.extrude = 0.025 * MM
    ob = bpy.data.objects.new("Txt_" + body[:12], cu)
    sc.collection.objects.link(ob)
    ob.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
    ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    cu.materials.append(mat or M["gravur"])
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
    cut = mk_obj(target.name + "_cut", cutter_bm, M["obsidian"])
    cut.matrix_world = target.matrix_world.copy()
    bpy.context.view_layer.update()
    mo = target.modifiers.new("bool_" + op, 'BOOLEAN')
    mo.operation = op
    mo.object = cut
    mo.solver = 'EXACT'
    with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
        bpy.ops.object.modifier_apply(modifier=mo.name)
    bpy.data.objects.remove(cut, do_unlink=True)

# ==============================================================================
# 3. GEMEINSAME SLAB-BASIS (206 x 125 x 22 mm, 0 SCHRAUBEN OBEN, MIKRO-LUFT-KÄSTCHEN)
# ==============================================================================
def build_gold_slablink_well(prefix, parent, cx, cy, z_surf, well_w=64.0, well_d=13.4, well_k=1.8):
    """Präziser tiefschwarzer PEEK-Schacht + vergoldeter Samtec SEARAY 80P + 48V mPOWER + dunkle Titan-Führungen."""
    W_GRP = make_empty(prefix + "_GoldWell", (cx, cy, z_surf), parent)

    bm_fl = bmesh.new()
    prism_bm(bm_fl, rcham(well_w + 0.4, well_d + 0.4, well_k), -2.4, -1.85, 'Z')
    mk_obj(prefix + "_PEEK_Floor", bm_fl, M["peek"], W_GRP)

    # Dunkle Titan-Führungsschienen links/rechts + zentraler 48V-Trennsteg
    bm_r = bmesh.new()
    for sx in (-1, 1):
        rx = sx * (well_w / 2.0 - 3.6)
        box_bm(bm_r, rx - 2.2, rx + 2.2, -4.6, 4.6, -1.88, -0.75)
        frame_bm(bm_r, circle(1.6, 18, rx, 0.0), circle(0.95, 18, rx, 0.0), -0.75, -0.55, 'Z')
    box_bm(bm_r, 6.2, 9.6, -4.5, 4.5, -1.88, -0.68)
    mk_obj(prefix + "_TitanRails", bm_r, M["rail"], W_GRP)

    # Tiefschwarze PEEK-Shrouds (symmetrisch balanciert von x = -25.5 bis +25.5)
    bm_p = bmesh.new()
    box_bm(bm_p, -25.5, 4.5, -4.4, 4.4, -1.88, -0.92)
    frame_bm(bm_p, rcham(30.0, 8.8, 0.8, -10.5, 0.0), rcham(27.0, 6.2, 0.5, -10.5, 0.0), -0.92, -0.62, 'Z')
    box_bm(bm_p, 11.4, 25.5, -4.4, 4.4, -1.88, -0.92)
    frame_bm(bm_p, rcham(14.1, 8.8, 0.8, 18.45, 0.0), rcham(11.2, 6.2, 0.5, 18.45, 0.0), -0.92, -0.62, 'Z')
    mk_obj(prefix + "_PEEK_Shrouds", bm_p, M["peek"], W_GRP)

    # Vergoldete Präzisions-Kontakte (4x20 SEARAY + 2x 48V mPOWER Blades + 2x Sense)
    bm_g = bmesh.new()
    for col in range(20):
        px = -10.5 + (col - 9.5) * 1.24
        for row in range(4):
            py = (row - 1.5) * 1.22
            box_bm(bm_g, px - 0.25, px + 0.25, py - 0.24, py + 0.24, -0.94, -0.68)
    for bi in (-1, 1):
        box_bm(bm_g, 18.45 + bi * 1.9 - 0.65, 18.45 + bi * 1.9 + 0.65, -2.3, 2.3, -0.94, -0.64)
        box_bm(bm_g, 18.45 + bi * 4.2 - 0.30, 18.45 + bi * 4.2 + 0.30, -1.3, 1.3, -0.94, -0.70)
    mk_obj(prefix + "_GoldContacts", bm_g, M["gold"], W_GRP)
    return W_GRP

def build_slab_shell(prefix, parent, rear_step=False):
    """
    Baut das makellose, schraubenfreie Slab-Gehäuse (206 x 125 x 22 mm) mit Front-Ports, Mikro-LED &
    rechtem Mikro-Lamellen-Luft-Kästchen. Bei rear_step=True (Konzept C) wird hinten eine markante
    2.6 mm tiefe CNC-Architektur-Schulter über die volle 206-mm-Breite ausgeformt!
    """
    W, D, K, H = 206.0, 125.0, 4.0, 22.0
    CHAM = 1.9
    WALL = 2.5
    ZC = 12.0

    G = make_empty(prefix + "_Root", (0, 0, 0), None)

    # Untere Schattenfugen-Bodenplatte (z = 0..4) + 4 verdeckte Gummifüße
    bm_b = bmesh.new()
    loft_bm(bm_b, [
        (rcham(W - 1.4, D - 1.4, K - 0.4), 0.0),
        (rcham(W, D, K), 0.7),
        (rcham(W, D, K), 3.4),
    ], 'Z')
    mk_obj(prefix + "_Base", bm_b, M["obsidian"], G)
    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.6, D - 1.6, K - 0.45), 3.3, 4.1, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)
    bm_ft = bmesh.new()
    for (fx, fy) in ((-94.0, -53.5), (94.0, -53.5), (-94.0, 53.5), (94.0, 53.5)):
        prism_bm(bm_ft, rround(11.5, 11.5, 4.5, 6, fx, fy), -2.0, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm_ft, M["gummi"], G)

    # Hauptkörper (z = 4.0..22.0) mit feiner 45°-Diamantfase
    bm = bmesh.new()
    rings = [
        (rcham(W, D, K), 4.0),
        (rcham(W, D, K), H - CHAM),
        (rcham(W - 2 * CHAM, D - 2 * CHAM, max(0.5, K - CHAM * 0.586)), H),
    ]
    faces = loft_bm(bm, rings)
    ns = len(rings[0][0])
    for f in faces:
        f.material_index = 0
    for i in range(ns):
        if i % 2 == 1:
            faces[i].material_index = 1  # vertikale Eckfasen
    for i in range(ns, 2 * ns):
        faces[i].material_index = 1  # obere 45°-Kantenfase in dezentem Dark-Gunmetal
    body = mk_obj(prefix + "_Body", bm, [M["obsidian"], M["chamfer_dark"]], G)

    # Konzept C Body-Formänderung: 2.6 mm tiefere CNC-gefräste Architektur-Schulter über die volle 206-mm-Breite hinten!
    if rear_step:
        STEP_Y0 = 33.5  # vordere Schulterkante (hintere 29 mm = 23% der Tiefe abgesetzt!)
        STEP_H = 2.6
        bm_st = bmesh.new()
        loft_bm(bm_st, [
            ([(-W/2 - 2, STEP_Y0 + STEP_H), (W/2 + 2, STEP_Y0 + STEP_H), (W/2 + 2, D/2 + 2), (-W/2 - 2, D/2 + 2)], H - STEP_H),
            ([(-W/2 - 2, STEP_Y0),          (W/2 + 2, STEP_Y0),          (W/2 + 2, D/2 + 2), (-W/2 - 2, D/2 + 2)], H),
            ([(-W/2 - 2, STEP_Y0),          (W/2 + 2, STEP_Y0),          (W/2 + 2, D/2 + 2), (-W/2 - 2, D/2 + 2)], H + 2.0),
        ], 'Z')
        apply_bool(body, bm_st, 'DIFFERENCE')

    # Front-Ports + rechtes Mikro-Lamellen-Luft-Kästchen
    FRONT = [("btn", -87.0, 6.2, 6.2, 0), ("usbc", -75.5, 9.0, 3.5, 1.5),
             ("rund", -63.5, 6.0, 6.0, 0), ("usba", -48.5, 13.2, 5.8, 0.5)]
    bm_rec = bmesh.new()
    air_y_len = 86.0 if not rear_step else 62.0
    air_yc = 0.0 if not rear_step else -12.0
    prism_bm(bm_rec, rround(air_y_len, 11.8, 1.1, 4), W / 2.0 - 0.9, W / 2.0 + 1.5, 'X', (0, air_yc, 12.2))
    apply_bool(body, bm_rec, 'DIFFERENCE')

    bm_cut = bmesh.new()
    for kind, px, pw, ph, pr in FRONT:
        shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
        prism_bm(bm_cut, shp, -D / 2.0 - 2.0, -D / 2.0 + 3.5, 'Y', (px, 0, ZC))
    n_sl = 24 if not rear_step else 17
    for i in range(n_sl):
        vy = (air_yc - (n_sl - 1) * 1.7) + i * 3.4
        prism_bm(bm_cut, rround(1.6, 9.2, 0.7, 4), W / 2.0 - 4.5, W / 2.0 + 1.0, 'X', (0, vy, 12.2))
    apply_bool(body, bm_cut, 'DIFFERENCE')

    # Port-Einsätze + Mikro-LED + Stealth-Lamellen-Baffle
    bm_d, bm_s = bmesh.new(), bmesh.new()
    for kind, x, w_, h_, r_ in FRONT:
        yb = -D / 2.0 + 2.4
        if kind == "btn":
            bm_bt = bmesh.new()
            prism_bm(bm_bt, circle(w_ / 2.0 - 0.22, 24), -D / 2.0 + 0.12, -D / 2.0 + 2.0, 'Y', (x, 0, ZC))
            mk_obj(prefix + "_Btn", bm_bt, M["obsidian"], G)
            continue
        if kind == "rund":
            prism_bm(bm_d, circle(w_ / 2.0 - 0.08, 24), yb, yb + 0.3, 'Y', (x, 0, ZC))
            frame_bm(bm_s, circle(w_ / 2.0 - 0.08, 24), circle(w_ / 2.0 - 0.48, 24), -D / 2.0 + 0.45, yb, 'Y', (x, 0, ZC))
            continue
        prism_bm(bm_d, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4), yb, yb + 0.3, 'Y', (x, 0, ZC))
        frame_bm(bm_s, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4),
                 rround(w_ - 0.62, h_ - 0.62, max(0.1, r_ - 0.2), 4), -D / 2.0 + 0.45, yb, 'Y', (x, 0, ZC))
    mk_obj(prefix + "_PortsD", bm_d, M["port"], G)
    mk_obj(prefix + "_PortsS", bm_s, M["steel"], G)

    # Mikro-LED (4.2 x 0.55 mm warm-amber)
    bm_lf = bmesh.new()
    prism_bm(bm_lf, rround(4.8, 1.0, 0.3, 4), -D / 2.0 - 0.04, -D / 2.0 + 0.3, 'Y', (0.0, 0, ZC))
    mk_obj(prefix + "_LEDFrame", bm_lf, M["fuge"], G)
    bm_ll = bmesh.new()
    prism_bm(bm_ll, rround(4.2, 0.55, 0.22, 4), -D / 2.0 - 0.06, -D / 2.0 + 0.2, 'Y', (0.0, 0, ZC))
    mk_obj(prefix + "_LEDSlit", bm_ll, M["led_warm"], G)

    # Luft-Kästchen Rahmen + schwarze Lamellen
    bm_tr = bmesh.new()
    frame_bm(bm_tr, rround(air_y_len + 0.15, 11.95, 1.15, 4, air_yc, 12.2),
             rround(air_y_len - 1.2, 10.6, 0.65, 4, air_yc, 12.2), W / 2.0 - 0.9, W / 2.0, 'X')
    mk_obj(prefix + "_AirTrim", bm_tr, M["chamfer_dark"], G)
    bm_bf = bmesh.new()
    box_bm(bm_bf, W / 2.0 - 5.0, W / 2.0 - 4.2, air_yc - air_y_len / 2.0, air_yc + air_y_len / 2.0, 6.2, 18.2)
    mk_obj(prefix + "_Baffle", bm_bf, M["baffle"], G)

    return G, body, (W, D, H)

# ==============================================================================
# 4. DIE 4 RADIKAL SAUBEREREN HIGH-END-KONZEPTE (A, B, C, D)
# ==============================================================================
def build_concept_A(parent_set, is_open=False, prefix="A"):
    """KONZEPT A — 'Rear-Edge Flush Bar': 18-mm Satin-Obsidian-Rückkanten-Leiste über volle 206 mm; vorn 82% 100% glatt!"""
    G, body, (W, D, H) = build_slab_shell(prefix, parent_set, rear_step=False)
    CY = 47.0
    BAR_Y0, BAR_Y1 = 38.5, 59.8

    # 0.35-mm CNC-Schattenfuge quer über die volle Deckelbreite als architektonische Trennlinie + Vertiefung für Leiste
    bm_c = bmesh.new()
    box_bm(bm_c, -W / 2.0 + 2.0, W / 2.0 - 2.0, BAR_Y0, BAR_Y1, H - 0.55, H + 1.0)
    apply_bool(body, bm_c, 'DIFFERENCE')

    if is_open:
        bm_w = bmesh.new()
        prism_bm(bm_w, rcham(65.0, 14.0, 1.8, 0.0, CY), H - 2.6, H + 1.0, 'Z')
        apply_bool(body, bm_w, 'DIFFERENCE')

    # Durchgängige bündige Satin-Obsidian-Leiste (#16181D Ton-in-Ton, 0 helle Linien!)
    bm_bar = bmesh.new()
    if is_open:
        # Links & rechts neben der offenen Connector-Bucht + schmaler hinterer Steg
        box_bm(bm_bar, -W / 2.0 + 2.3, -33.2, BAR_Y0 + 0.45, BAR_Y1 - 0.3, H - 0.58, H - 0.02)
        box_bm(bm_bar,  33.2, W / 2.0 - 2.3,  BAR_Y0 + 0.45, BAR_Y1 - 0.3, H - 0.58, H - 0.02)
        box_bm(bm_bar, -33.2, 33.2, BAR_Y0 + 0.45, CY - 7.1, H - 0.58, H - 0.02)
        box_bm(bm_bar, -33.2, 33.2, CY + 7.1, BAR_Y1 - 0.3,  H - 0.58, H - 0.02)
    else:
        # Geschlossene Leiste mit bündiger Ton-in-Ton Klappe (nur hauchdünne 0.30-mm Schattenfuge um die Klappe!)
        box_bm(bm_bar, -W / 2.0 + 2.3, -33.15, BAR_Y0 + 0.45, BAR_Y1 - 0.3, H - 0.58, H - 0.02)
        box_bm(bm_bar,  33.15, W / 2.0 - 2.3,  BAR_Y0 + 0.45, BAR_Y1 - 0.3, H - 0.58, H - 0.02)
        box_bm(bm_bar, -33.15, 33.15, BAR_Y0 + 0.45, CY - 7.0, H - 0.58, H - 0.02)
        box_bm(bm_bar, -33.15, 33.15, CY + 7.0, BAR_Y1 - 0.3,  H - 0.58, H - 0.02)
        # Bündige Schiebeklappe in exakt demselben Satin-Obsidian (#16181D)
        bm_dr = bmesh.new()
        prism_bm(bm_dr, rcham(65.6, 13.3, 1.5, 0.0, CY), H - 0.56, H - 0.02, 'Z')
        mk_obj(prefix + "_FlushDoor", bm_dr, M["satin_bar"], G)
    mk_obj(prefix + "_RearBar", bm_bar, M["satin_bar"], G)

    # Dunkle Schattenfugen-Einlage unter der Leiste (bei offenem Schacht in der Mitte ausgespart!)
    bm_sf = bmesh.new()
    if is_open:
        box_bm(bm_sf, -W / 2.0 + 2.1, -33.2, BAR_Y0, BAR_Y1, H - 0.68, H - 0.52)
        box_bm(bm_sf,  33.2, W / 2.0 - 2.1,  BAR_Y0, BAR_Y1, H - 0.68, H - 0.52)
    else:
        box_bm(bm_sf, -W / 2.0 + 2.1, W / 2.0 - 2.1, BAR_Y0, BAR_Y1, H - 0.68, H - 0.52)
    mk_obj(prefix + "_SeamFloor", bm_sf, M["fuge"], G)

    if is_open:
        build_gold_slablink_well(prefix, G, 0.0, CY, H - 0.02, 64.6, 13.8, 1.6)

    # Dezentes SLAB-Logo weit vorn rechts — 82% der Oberseite absolut makellos & ruhig!
    add_text_mesh("SLAB", 4.6, (66.0, -40.0, H + 0.015), G, spacing=1.85)
    G.parent = parent_set
    bpy.context.view_layer.update()
    return G

def build_concept_B(parent_set, is_open=False, prefix="B"):
    """KONZEPT B — 'Invisible Monolith Seam': 0 Rahmen, 0 helle Linien, 0 Deko! Nur 0.25-mm Schattenfuge bei y=+22 mm."""
    G, body, (W, D, H) = build_slab_shell(prefix, parent_set, rear_step=False)
    CY = 22.0

    # Exakte minimalistische 66 x 16 mm Klappen-Tasche (k = 2.0 mm) direkt im makellosen Obsidian-Deckel
    bm_c = bmesh.new()
    prism_bm(bm_c, rcham(66.5, 16.5, 2.1, 0.0, CY), H - (2.6 if is_open else 0.9), H + 1.0, 'Z')
    apply_bool(body, bm_c, 'DIFFERENCE')

    if is_open:
        build_gold_slablink_well(prefix, G, 0.0, CY, H - 0.02, 66.0, 16.0, 2.0)
    else:
        # Tiefschwarze 0.25-mm Schattenfugen-Rinne unter dem Spalt
        bm_sf = bmesh.new()
        prism_bm(bm_sf, rcham(66.4, 16.4, 2.05, 0.0, CY), H - 0.95, H - 0.75, 'Z')
        mk_obj(prefix + "_SeamFloor", bm_sf, M["fuge"], G)
        # Bündige Klappe in EXAKT demselben tiefmatten Obsidian (#111215) -> 0.25 mm Schattenfuge, sonst unsichtbar!
        bm_dr = bmesh.new()
        prism_bm(bm_dr, rcham(65.9, 15.9, 1.95, 0.0, CY), H - 0.78, H - 0.01, 'Z')
        mk_obj(prefix + "_InvisibleDoor", bm_dr, M["obsidian"], G)

    # Flüsterleises SLAB-Logo vorn mittig — reiner Dieter-Rams-/Apple-Monolith!
    add_text_mesh("SLAB", 4.6, (0.0, -42.0, H + 0.015), G, spacing=1.9)
    G.parent = parent_set
    bpy.context.view_layer.update()
    return G

def build_concept_C(parent_set, is_open=False, prefix="C"):
    """KONZEPT C — 'Sculpted Rear-Step Shoulder': Echte Body-Formänderung! Hintere 29 mm sind 2.6 mm tiefere CNC-Schulter."""
    G, body, (W, D, H) = build_slab_shell(prefix, parent_set, rear_step=True)
    Z_STEP = H - 2.6  # 19.4 mm Stufenhöhe
    CY = 48.0

    # Feine dunkle Satin-Oberfläche auf der abgesetzten Schulter-Terrasse (immer sauber um den Connector ausgespart!)
    bm_sh = bmesh.new()
    box_bm(bm_sh, -W / 2.0 + 3.5, -33.3, 36.2, 60.5, Z_STEP - 0.15, Z_STEP + 0.03)
    box_bm(bm_sh,  33.3, W / 2.0 - 3.5,  36.2, 60.5, Z_STEP - 0.15, Z_STEP + 0.03)
    box_bm(bm_sh, -33.3, 33.3, 36.2, CY - 7.3, Z_STEP - 0.15, Z_STEP + 0.03)
    box_bm(bm_sh, -33.3, 33.3, CY + 7.3, 60.5, Z_STEP - 0.15, Z_STEP + 0.03)
    mk_obj(prefix + "_StepTerrace", bm_sh, M["satin_bar"], G)

    # Präzise 45°-Lichtkante entlang der geschwungenen CNC-Schulter
    bm_edge = bmesh.new()
    box_bm(bm_edge, -W / 2.0 + 2.2, W / 2.0 - 2.2, 33.35, 33.85, H - 0.12, H + 0.02)
    mk_obj(prefix + "_ShoulderCrest", bm_edge, M["chamfer_dark"], G)

    # Connector-Kammer bündig in der abgesetzten hinteren Architektur-Schulter
    bm_c = bmesh.new()
    prism_bm(bm_c, rcham(66.4, 14.4, 1.8, 0.0, CY), Z_STEP - (2.6 if is_open else 0.8), Z_STEP + 1.0, 'Z')
    apply_bool(body, bm_c, 'DIFFERENCE')

    if is_open:
        build_gold_slablink_well(prefix, G, 0.0, CY, Z_STEP + 0.01, 65.8, 14.0, 1.7)
    else:
        bm_sf = bmesh.new()
        prism_bm(bm_sf, rcham(66.4, 14.4, 1.8, 0.0, CY), Z_STEP - 0.85, Z_STEP - 0.62, 'Z')
        mk_obj(prefix + "_SeamFloor", bm_sf, M["fuge"], G)
        bm_dr = bmesh.new()
        prism_bm(bm_dr, rcham(65.7, 13.7, 1.6, 0.0, CY), Z_STEP - 0.64, Z_STEP + 0.03, 'Z')
        mk_obj(prefix + "_StepFlushDoor", bm_dr, M["satin_bar"], G)

    # Makellose erhöhte Hauptfläche vorn — dezentes SLAB vorn rechts
    add_text_mesh("SLAB", 4.6, (66.0, -40.0, H + 0.015), G, spacing=1.85)
    G.parent = parent_set
    bpy.context.view_layer.update()
    return G

def build_concept_D(parent_set, is_open=False, prefix="D"):
    """KONZEPT D — 'Minimalist Center Jewel': Kompakt mittig (68x18 mm), 0 Sci-Fi-Flügel/Rillen, Ton-in-Ton + 3-mm Bronze-Akzent."""
    G, body, (W, D, H) = build_slab_shell(prefix, parent_set, rear_step=False)
    CY = 0.0

    # Kompakte, ruhige 45°-gefaste Mittel-Fassung (70 x 20 mm, k = 3.2 mm) — KEINE Flügel, KEINE hellen Linien!
    bm_c = bmesh.new()
    loft_bm(bm_c, [
        (rcham(68.4, 18.4, 2.8, 0.0, CY), H - 0.85),
        (rcham(70.0, 20.0, 3.2, 0.0, CY), H),
        (rcham(70.0, 20.0, 3.2, 0.0, CY), H + 1.0),
    ], 'Z')
    apply_bool(body, bm_c, 'DIFFERENCE')

    if is_open:
        bm_w = bmesh.new()
        prism_bm(bm_w, rcham(65.0, 14.8, 2.0, 0.0, CY), H - 2.7, H + 0.5, 'Z')
        apply_bool(body, bm_w, 'DIFFERENCE')

    # Ton-in-Ton dunkler eloxierter Titan-Rahmen (#16181D, ultraruhig)
    bm_fr = bmesh.new()
    frame_bm(bm_fr, rcham(68.2, 18.2, 2.75, 0.0, CY), rcham(64.8, 14.6, 1.95, 0.0, CY), H - 0.85, H - 0.03, 'Z')
    mk_obj(prefix + "_JewelFrame", bm_fr, M["satin_bar"], G)

    if is_open:
        build_gold_slablink_well(prefix, G, 0.0, CY, H - 0.04, 64.4, 14.2, 1.85)
    else:
        bm_sf = bmesh.new()
        prism_bm(bm_sf, rcham(64.8, 14.6, 1.95, 0.0, CY), H - 0.90, H - 0.65, 'Z')
        mk_obj(prefix + "_SeamFloor", bm_sf, M["fuge"], G)
        # Nahtlose einteilige Schiebeklappe in Ton-in-Ton #16181D
        bm_dr = bmesh.new()
        prism_bm(bm_dr, rcham(64.2, 14.0, 1.85, 0.0, CY), H - 0.68, H - 0.03, 'Z')
        mk_obj(prefix + "_JewelDoor", bm_dr, M["satin_bar"], G)
        # Winziger, edler 3.2 x 0.75 mm Warm-Gold-/Bronze-Mikroakzent (Leica-Signatur-Index!)
        bm_br = bmesh.new()
        prism_bm(bm_br, rround(3.2, 0.75, 0.30, 4, 0.0, -5.2), H - 0.12, H - 0.015, 'Z')
        mk_obj(prefix + "_BronzeJewelAccent", bm_br, M["bronze"], G)

    add_text_mesh("SLAB", 4.6, (0.0, -42.0, H + 0.015), G, spacing=1.9)
    G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 5. ALLE 4 KONZEPT-DUOS AUFBAUEN (VORN LINKS: GESCHLOSSEN | HINTEN RECHTS: OFFEN)
# ==============================================================================
SETS = {
    "A": make_empty("SET_Concept_A", (0, 0, 0)),
    "B": make_empty("SET_Concept_B", (2500, 0, 0)),
    "C": make_empty("SET_Concept_C", (5000, 0, 0)),
    "D": make_empty("SET_Concept_D", (7500, 0, 0)),
}

BUILDERS = {
    "A": build_concept_A,
    "B": build_concept_B,
    "C": build_concept_C,
    "D": build_concept_D,
}

for key, fn in BUILDERS.items():
    # Vorn links: GESCHLOSSEN (Solo-Hero im Vordergrund, sauber getrennt ohne Berührung!)
    c_closed = fn(SETS[key], is_open=False, prefix=f"C{key}_Closed")
    c_closed.location = (-104.0 * MM, -58.0 * MM, 2.0 * MM)
    c_closed.rotation_euler = (0.0, 0.0, math.radians(-8.0))

    # Hinten rechts klar getrennt: OFFEN (enthüllt vergoldeten SlabLink-Schacht!)
    c_open = fn(SETS[key], is_open=True, prefix=f"C{key}_Open")
    c_open.location = (108.0 * MM, 62.0 * MM, 2.0 * MM)
    c_open.rotation_euler = (0.0, 0.0, math.radians(8.0))

bpy.context.view_layer.update()

# ==============================================================================
# 6. EDLE, DUNKLE OBSIDIAN-STUDIO-BÜHNE (KEIN AUSGEWASCHENES GRAU!)
# ==============================================================================
bm_fl = bmesh.new()
prof = [(-4.0, 0.0), (1.8, 0.0)] + [
    (1.8 + math.sin(math.radians(a)) * 1.2, 1.2 - math.cos(math.radians(a)) * 1.2)
    for a in range(6, 91, 6)
] + [(3.0, 4.5)]
rows = [[bm_fl.verts.new((x, y, z)) for (y, z) in prof] for x in (-3.0, 12.0)]
for i in range(len(prof) - 1):
    bm_fl.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
me_fl = bpy.data.meshes.new("DarkStudioFloor")
bm_fl.to_mesh(me_fl)
bm_fl.free()
for p in me_fl.polygons:
    p.use_smooth = True
ob_fl = bpy.data.objects.new("DarkStudioFloor", me_fl)
sc.collection.objects.link(ob_fl)
fm = make_mat("V20_DarkCharcoalFloor", (0.018, 0.019, 0.023), rough=0.68, spec=0.22)
ob_fl.data.materials.append(fm)

# Sehr dunkle, edle Studio-Welt (damit Obsidian #111215 tief & satt schwarz bleibt!)
w = bpy.data.worlds.new("V20_ObsidianWorld")
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
bg.inputs[0].default_value = (0.008, 0.009, 0.011, 1.0)
bg.inputs[1].default_value = 0.65

RIG = make_empty("LightRig", (0, 0, 0))
AIM = make_empty("LightAim", (0, 0, 16.0), RIG)

def add_light(name, rel_m, size_m, energy, shape='SQUARE', size_y=None, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size_m
    ld.color = color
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

# Streiflicht-Architektur-Setup (KEIN flaches weißes Deckenlicht!):
# - Kanten-Rim von hinten-oben für messerscharfe 45°-Fasen & Schulter-Silhouetten
# - Warmes seitliches Streiflicht für plastische Tiefe & Gold-Funkeln
# - Kühles, weiches Key-Streiflicht schräg von links-vorn
add_light("Rim_BackEdge",  ( 0.05,  0.92, 0.36), 1.65, 22.0, 'RECTANGLE', 0.22, color=(0.90, 0.94, 1.0))
add_light("Key_SculptL",   (-0.78, -0.62, 0.56), 0.72, 13.5, 'RECTANGLE', 0.42, color=(0.95, 0.97, 1.0))
add_light("Rim_WarmR",     ( 0.88, -0.18, 0.32), 0.95, 11.5, 'RECTANGLE', 0.24, color=(1.00, 0.91, 0.80))
add_light("Gold_Sparkle",  ( 0.22, -0.35, 0.68), 0.26,  4.2, 'SQUARE',    None, color=(1.00, 0.96, 0.88))
add_light("Fill_Subtle",   (-0.55,  0.55, 0.48), 0.90,  4.0, 'SQUARE',    None, color=(0.88, 0.92, 1.0))

cam_d = bpy.data.cameras.new("V20_Cam")
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.005
cam_d.clip_end = 40.0
cam = bpy.data.objects.new("V20_Cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

r = sc.render
r.resolution_x = 1920
r.resolution_y = 1080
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
    sc.view_settings.look = 'AgX - High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.18

blend_path = os.path.join(BL_DIR, "Slab_V20_Connector_Concepts.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
log("Design-Studien-Blend gespeichert: " + blend_path)

from bpy_extras.object_utils import world_to_camera_view

def render_concept(key, out_name, az_deg=22.0, el_deg=34.0, lens_mm=58.0, fill=0.80):
    target_set = SETS[key]
    for k_, s_ in SETS.items():
        vis = (k_ == key)
        for ch in s_.children_recursive:
            if ch.type == 'MESH':
                ch.hide_render = not vis
                ch.hide_viewport = not vis
    bpy.context.view_layer.update()

    meshes = [ch for ch in target_set.children_recursive if ch.type == 'MESH' and not ch.hide_render]
    pts = [ob.matrix_world @ Vector(v) for ob in meshes for v in ob.bound_box]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    cz = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))
    tgt = Vector((cx, cy, cz))

    RIG.location = (cx, cy, 0.0)
    cam_d.lens = lens_mm
    cam_d.shift_x = 0.0
    cam_d.shift_y = 0.0

    az, el = math.radians(az_deg), math.radians(el_deg)
    dir_v = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    dist = 1.0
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
    cam_d.shift_y = (0.5 * (max(u.y for u in uvs) + min(u.y for u in uvs)) - 0.5) * (1080.0 / 1920.0)

    out_path = os.path.join(OUT_DIR, out_name)
    r.filepath = out_path
    r.image_settings.file_format = 'PNG'
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"Gerendert: {out_name} ({time.time() - t0:.1f} s)")

render_concept("A", "Concept_A_Rear_Edge_Bar.png",        az_deg=24.0, el_deg=34.0, lens_mm=58.0, fill=0.80)
render_concept("B", "Concept_B_Invisible_Monolith.png",   az_deg=22.0, el_deg=35.0, lens_mm=58.0, fill=0.80)
render_concept("C", "Concept_C_Sculpted_Rear_Step.png",   az_deg=30.0, el_deg=29.0, lens_mm=58.0, fill=0.80)
render_concept("D", "Concept_D_Minimalist_Center_Jewel.png", az_deg=22.0, el_deg=35.0, lens_mm=58.0, fill=0.80)

log("ALLE 4 KONZEPT-RENDERS (A–D) ERFOLGREICH ABGESCHLOSSEN.")
