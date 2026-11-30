# -*- coding: utf-8 -*-
# Blender 4.4: SlabBoard V20 — KONZEPT C ("Sculpted Rear-Step Shoulder") Komplette Familie
# Fabians Entscheidung (#86):
#  - Formschlüssige 2,6 mm abgesetzte 45°-CNC-Architektur-Schulter hinten (29 mm tief, y=33,5..62,5 mm) +
#    passender 2,45 mm Gegen-Absatz (Interlocking-Lippe) am Boden -> präzises Puzzleteil-Stapeln!
#  - 0 sichtbare Schrauben oben/vorn/seitlich (100% verdeckte Unterseiten-M3 + blinde Ruthex-Einsätze, 0 Klick-Clips)
#  - 0 lose Teile (bündige Ton-in-Ton Metall-Klappe in der dunklen Rückschulter-Terrasse über Gold-SlabLink)
#  - 0 sichtbares Kupfer, 0 braune Lüfter, 0 externe Kabel, 0 rundes Deckelloch; 0,000-mm Sync zu realen 65,89-mm SXM2-PCBs
#  - Exporte: 12 wasserdichte Manifold-STLs (nm=0, 1:1 mm) + OBJs nach cad/v20/ + stl_verification_report.json
#  - Master-Blend: blender/v20_cases/Slab_V20_ConceptC.blend
#  - 11 gestochen scharfe 2560x1440 Studio- & Desk-Renders (V20_01..V20_11) nach out/v20/parts/
#
# Aufruf:
#   & "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" -b --factory-startup -P .\blender\v20_cases\build_v20_concept_c.py

import bpy
import bmesh
import os
import math
import json
import time
import struct
from mathutils import Vector

SB = r"."
CAD_OUT = os.path.join(SB, "cad", "v20")
PART_OUT = os.path.join(SB, "out", "v20", "parts")
BL_DIR = os.path.join(SB, "blender", "v20_cases")
WALL_IMG_PATH = os.path.join(SB, "blender", "slab_v12_bildschirm.jpg")

os.makedirs(CAD_OUT, exist_ok=True)
os.makedirs(PART_OUT, exist_ok=True)
os.makedirs(BL_DIR, exist_ok=True)

MM = 0.001

# Exakte 0,000-mm SXM2- & PCB-Koordinaten (verifiziert #65/#73/#76)
SXM2_SPEC = {
    "source": "bbenchoff/SXM2toPCIe + Amphenol GS-20-033 (#65/#73/#76, 0.000-mm Sync)",
    "mod_w": 140.0,
    "mod_d": 78.0,
    "conn_dx": 32.945,
    "conn_w_x": 17.34,
    "conn_l_y": 56.80,
    "hs_inner_dx": 32.945,
    "hs_inner_dy": 34.48,
    "hs_outer_dx": 65.50,
    "hs_outer_dy": 34.03,
    "align_left": (-61.93, 5.97),
    "align_right": (63.66, 5.97),
    "single_pcb_m3": [(-76.0, 46.0), (76.0, 46.0), (-76.0, -46.0), (76.0, -46.0)],
    "single_mod_xy": (-3.5, -9.0),
    "dual_pcb_m3":   [(-91.5, 81.5), (91.5, 81.5), (-91.5, -81.5), (91.5, -81.5), (-91.5, 0.0), (91.5, -68.0)],
    "dual_mod_xys":  [(-18.0, 43.0), (-18.0, -43.0)],
    "max_pcb_m3":    [(-88.0, 49.0), (88.0, 49.0), (-88.0, -49.0), (88.0, -49.0)],
    "max_mod_xy":    (-18.0, -8.5),
}

# Konzept C Konstanten (einheitlich über die gesamte V20-Familie!)
STEP_Y0 = 33.5    # Beginn der 45°-CNC-Rückschulter (29 mm Tiefe bis +62,5 mm)
STEP_H  = 2.6     # 2,6 mm abgesetzte Schulterhöhe
LIP_H   = 2.45    # 2,45 mm formschlüssige Gegen-Lippe unten (0,15 mm vertikales Spiel)
CY_LINK = 48.0    # Exakte Mitte des SlabLink_V17 auf der Rückschulter-Terrasse

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

log("Starte SlabBoard V20 Konzept-C Generator in Blender " + bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "SlabBoard_V20_ConceptC"
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

# ==============================================================================
# 1. TIEFES OBSIDIAN-DUNKELSTUDIO-MATERIALSYSTEM (#111215, NICHT AUSGEWASCHEN!)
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
        b.inputs["Coat Roughness"].default_value = 0.22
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
    "obsidian":     make_mat("V20_Obsidian_111215",   (0.0058, 0.0062, 0.0074), metal=0.26, rough=0.45, spec=0.36, grain=0.28),
    "satin_bar":    make_mat("V20_SatinStep_16181D",  (0.0082, 0.0088, 0.0108), metal=0.28, rough=0.40, spec=0.38, grain=0.14, grain_scale=7500.0),
    "chamfer_dark": make_mat("V20_DarkChamfer",       (0.017,  0.019,  0.024),  metal=0.82, rough=0.25, spec=0.48),
    "fuge":         make_mat("V20_ShadowSeam",        (0.0018, 0.0020, 0.0024), metal=0.0,  rough=0.72, spec=0.12),
    "peek":         make_mat("V20_PEEK_Black",        (0.0026, 0.0028, 0.0034), metal=0.0,  rough=0.52, spec=0.22),
    "rail":         make_mat("V20_DarkTitanRail",     (0.014,  0.0155, 0.019),  metal=0.78, rough=0.30, spec=0.45),
    "baffle":       make_mat("V20_StealthBaffle",     (0.0025, 0.0027, 0.0032), metal=0.15, rough=0.75, spec=0.12),
    "blackfin":     make_mat("V20_BlackAnodizedFin",  (0.0085, 0.0092, 0.0110), metal=0.86, rough=0.32, spec=0.44),
    "chromax":      make_mat("V20_Noctua_ChromaxBlk", (0.0095, 0.0100, 0.0115), metal=0.0,  rough=0.48, spec=0.32),
    "gummi":        make_mat("V20_RubberFoot",        (0.0045, 0.0048, 0.0055), metal=0.0,  rough=0.88, spec=0.15),
    "port":         make_mat("V20_PortRecess",        (0.0022, 0.0024, 0.0030), metal=0.0,  rough=0.75, spec=0.16),
    "steel":        make_mat("V20_PortShield",        (0.15,   0.16,   0.18),   metal=0.92, rough=0.28, spec=0.50),
    "gold":         make_mat("V20_ENIG_Gold",         (1.00,   0.74,   0.26),   metal=1.0,  rough=0.18, spec=0.60),
    "gravur":       make_mat("V20_LaserMark_Subtle",  (0.18,   0.19,   0.22),   metal=0.35, rough=0.52, spec=0.35),
    "led_warm":     make_mat("V20_MicroLED_Amber",    (0.15,   0.10,   0.04),   metal=0.0,  rough=0.15, emis=(1.0, 0.74, 0.38), emis_str=6.5),
    "glass":        make_mat("V20_DisplayGlass",      (0.002,  0.0022, 0.0028), metal=0.0,  rough=0.06, spec=0.55),
    "stand":        make_mat("V20_AluStand",          (0.020,  0.022,  0.027),  metal=0.88, rough=0.26, spec=0.50),
    "pcb":          make_mat("V20_PCB_MatteBlack",    (0.0045, 0.0050, 0.0058), metal=0.0,  rough=0.28, coat=0.35),
    "sxm":          make_mat("V20_SXM2_DarkGreen",    (0.008,  0.019,  0.013),  metal=0.0,  rough=0.34, coat=0.25),
    "silicon":      make_mat("V20_GV100_Silicon",     (0.12,   0.15,   0.22),   metal=0.90, rough=0.10),
    "hbm":          make_mat("V20_HBM2_Dark",         (0.030,  0.032,  0.040),  metal=0.45, rough=0.24),
    "lcp":          make_mat("V20_Connector_LCP",     (0.012,  0.012,  0.014),  metal=0.0,  rough=0.42),
    "felt":         make_mat("V20_DeskFelt",          (0.014,  0.015,  0.017),  metal=0.0,  rough=0.92, spec=0.10, grain=0.55, grain_scale=9500.0),
    "keycap":       make_mat("V20_Keycap_PBT",        (0.007,  0.0075, 0.009),  metal=0.0,  rough=0.60, spec=0.26),
    "key_acc":      make_mat("V20_Keycap_WarmAcc",    (0.24,   0.14,   0.06),   metal=0.0,  rough=0.50, spec=0.28),
}

# Prozedurales dunkles Walnuss-Holz für V20_11_Desk_Hero_Setup.png
def make_walnut_mat():
    m = bpy.data.materials.new("V20_DarkWalnut")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.22
        b.inputs["Coat Roughness"].default_value = 0.30
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 12.0, 4.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    wv.inputs["Scale"].default_value = 3.2
    wv.inputs["Distortion"].default_value = 6.5
    wv.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.15
    cr.color_ramp.elements[0].color = (0.018, 0.009, 0.005, 1.0)
    cr.color_ramp.elements[1].position = 0.85
    cr.color_ramp.elements[1].color = (0.058, 0.030, 0.015, 1.0)
    nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.06
    bp.inputs["Distance"].default_value = 0.0005
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

M["walnut"] = make_walnut_mat()

WALL_IMG = None
if os.path.exists(WALL_IMG_PATH):
    try:
        WALL_IMG = bpy.data.images.load(WALL_IMG_PATH)
        log("Display-Hintergrundbild geladen: " + WALL_IMG_PATH)
    except Exception as e:
        log("Wallpaper-Warnung: " + repr(e))

# ==============================================================================
# 2. GEOMETRIE-HELFER (100% Manifold-sicher)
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

def cyl_bm(bm, cx, cy, z0, z1, r, n=24):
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
# 3. KONZEPT-C KERNBAUSTEINE (SCHULTER, FORMSCHLUSS-LIPPE, GOLD-LINK, UNTERSEITEN-M3)
# ==============================================================================
EXPORT_PARTS = []

def rear_lip_poly(w, d, k, y_front, inset=0.0):
    """Formschlüssige hintere Gegen-Lippe (greift exakt in die 2,6-mm-Schulter des unteren Slabs!)."""
    hw = w / 2.0 - inset
    y1 = d / 2.0 - inset
    y0 = y_front + inset
    kk = max(0.5, k - inset * 0.5858)
    return [
        (-hw, y0), (hw, y0), (hw, y1 - kk), (hw - kk, y1), (-hw + kk, y1), (-hw, y1 - kk)
    ]

def build_tub_v20(name, w, d, k, z_bot, z_split, wall, floor_t, pcb_bosses, hs_bosses, lid_bosses,
                  boss_z1, ruthex_r, ruthex_d, parent, extra_cuts=None, recess_cuts=None,
                  bottom_cham=0.7, rear_interlock_lip=False):
    """
    V20 Unterteil (100% verdeckte Unterseiten-M3-Verschraubung, optional mit integraler 2,45-mm
    Konzept-C Formschluss-Gegenlippe hinten für verdrehsicheres Puzzleteil-Stapeln!).
    """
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
    for i in range(nside):
        faces[i].material_index = 1
    for i in range(nside, 2 * nside):
        if (i - nside) % 2 == 1:
            faces[i].material_index = 1
    ob = mk_obj(name, bm, [M["obsidian"], M["chamfer_dark"]], parent)

    # Optional: Formschlüssige hintere 2,45-mm Gegen-Lippe integral an Unterteil anfügen (UNION)
    if rear_interlock_lip:
        bm_lip = bmesh.new()
        # 45°-Front-Schräge (y=34.0 bei z=0 -> y=36.45 bei z=-LIP_H), seitlich 0.25 mm eingerückt
        p_bot = rear_lip_poly(w - 0.5, d - 0.5, k - 0.2, STEP_Y0 + STEP_H + 0.3, inset=0.0)
        p_top = rear_lip_poly(w - 0.5, d - 0.5, k - 0.2, STEP_Y0 + 0.45, inset=0.0)
        loft_bm(bm_lip, [
            (p_bot, z_bot - LIP_H),
            (p_top, z_bot + 0.02),
            (p_top, z_bot + 0.8),
        ], 'Z')
        apply_bool(ob, bm_lip, 'UNION')

    # 1) Innenraum aushöhlen mit integralen 45°-Eck-Gussets
    c_hol = bmesh.new()
    iw, id_ = w - 2.0 * wall, d - 2.0 * wall
    ik_base = max(0.5, k - wall * 0.586)
    if lid_bosses:
        bx0, by0 = abs(lid_bosses[0][0]), abs(lid_bosses[0][1])
        need_ik = (iw / 2.0 + id_ / 2.0) - (bx0 + by0) + 5.4
        ik = max(ik_base, min(need_ik, iw / 2.0 - 4.0, id_ / 2.0 - 4.0))
    else:
        ik = ik_base
    prism_bm(c_hol, rcham(iw, id_, ik), z_bot + floor_t, z_split + 4.0)
    apply_bool(ob, c_hol, 'DIFFERENCE')

    # 2) Innen-Standoffs (PCB + reale SXM2-Heatsink-Stützen)
    if pcb_bosses or hs_bosses:
        bm_u = bmesh.new()
        zf = z_bot + floor_t - 0.4
        for (bx, by) in pcb_bosses + hs_bosses:
            cyl_bm(bm_u, bx, by, zf, boss_z1, 3.8, 24)
        apply_bool(ob, bm_u, 'UNION')

    # 3) Optionale Luft-Kästchen-Taschen separat
    if recess_cuts is not None:
        bm_rec = bmesh.new()
        recess_cuts(bm_rec)
        apply_bool(ob, bm_rec, 'DIFFERENCE')

    # 4) Verdeckte Unterseiten-M3-Senkungen + Ruthex-PCB-Kernlöcher + Durchbrüche
    bm_cut = bmesh.new()
    for (bx, by) in pcb_bosses + hs_bosses:
        cyl_bm(bm_cut, bx, by, max(z_bot + 1.0, boss_z1 - ruthex_d), boss_z1 + 0.5, ruthex_r, 24)
    for (bx, by) in lid_bosses:
        zb_h = (z_bot - LIP_H) if (rear_interlock_lip and by > STEP_Y0 + 3.0) else z_bot
        c_hd = circle(3.0, 24, bx, by)
        c_sh = circle(1.65, 24, bx, by)
        cs_z = min(zb_h + 1.8, z_split - 1.0)
        loft_bm(bm_cut, [
            (c_hd, zb_h - 1.0),
            (c_hd, zb_h + 0.35),
            (c_sh, cs_z),
            (c_sh, z_split + 1.0),
        ], 'Z')
    if extra_cuts is not None:
        extra_cuts(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_lid_v20(name, w, d, k, z_split, z_top, cham, wall, roof_t, lid_bosses, parent,
                  extra_cuts=None, recess_cuts=None, top_tray_cut=None,
                  rear_step=False, rear_link_slot=False):
    """
    V20 Oberteil (100% SCHRAUBENFREI OBEN!):
    - Bei rear_step=True (Konzept C): 2,6 mm tiefere 45°-CNC-Architektur-Schulter hinten über volle Breite!
    - Blinde Ruthex-M3-Sacklöcher von UNTEN in den 4 Eck-Gussets (durchstoßen NIE die Oberseite!).
    """
    bm = bmesh.new()
    rings = [
        (rcham(w, d, k), z_split),
        (rcham(w, d, k), z_top - cham),
        (rcham(w - 2 * cham, d - 2 * cham, max(0.5, k - cham * 0.586)), z_top),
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
    ob = mk_obj(name, bm, [M["obsidian"], M["chamfer_dark"]], parent)

    # 1) Innenraum aushöhlen
    c_hol = bmesh.new()
    iw, id_ = w - 2.0 * wall, d - 2.0 * wall
    ik_base = max(0.5, k - wall * 0.586)
    if lid_bosses:
        bx0, by0 = abs(lid_bosses[0][0]), abs(lid_bosses[0][1])
        need_ik = (iw / 2.0 + id_ / 2.0) - (bx0 + by0) + 5.4
        ik = max(ik_base, min(need_ik, iw / 2.0 - 4.0, id_ / 2.0 - 4.0))
    else:
        ik = ik_base
    prism_bm(c_hol, rcham(iw, id_, ik), z_split - 2.0, z_top - roof_t)
    apply_bool(ob, c_hol, 'DIFFERENCE')

    # 2) Luft-Kästchen-Taschen separat
    if recess_cuts is not None:
        bm_rec = bmesh.new()
        recess_cuts(bm_rec)
        apply_bool(ob, bm_rec, 'DIFFERENCE')

    # 3) Optionale obere Docking-Mulde (SlabDock / GPU-Docks) separat
    if top_tray_cut is not None:
        bm_tr = bmesh.new()
        top_tray_cut(bm_tr)
        apply_bool(ob, bm_tr, 'DIFFERENCE')

    # 4) KONZEPT C: 2,6 mm abgesetzte 45°-CNC-Architektur-Schulter hinten über volle Breite!
    if rear_step:
        bm_st = bmesh.new()
        loft_bm(bm_st, [
            ([(-w/2 - 2, STEP_Y0 + STEP_H), (w/2 + 2, STEP_Y0 + STEP_H), (w/2 + 2, d/2 + 2), (-w/2 - 2, d/2 + 2)], z_top - STEP_H),
            ([(-w/2 - 2, STEP_Y0),          (w/2 + 2, STEP_Y0),          (w/2 + 2, d/2 + 2), (-w/2 - 2, d/2 + 2)], z_top),
            ([(-w/2 - 2, STEP_Y0),          (w/2 + 2, STEP_Y0),          (w/2 + 2, d/2 + 2), (-w/2 - 2, d/2 + 2)], z_top + 2.0),
        ], 'Z')
        apply_bool(ob, bm_st, 'DIFFERENCE')

    # 5) Blinde Ruthex-M3-Sacklöcher von UNTEN + SlabLink-Durchgang in der Rückschulter + Ports/Lamellen
    bm_cut = bmesh.new()
    top_eff = (z_top - STEP_H) if rear_step else z_top
    top_clearance = 2.2 if top_tray_cut is not None else 2.2
    blind_top = min(z_split + 6.2, top_eff - top_clearance)
    if blind_top > z_split + 1.8:
        for (bx, by) in lid_bosses:
            cyl_bm(bm_cut, bx, by, z_split - 1.0, blind_top, 2.0, 24)
    if rear_link_slot:
        z_surf = (z_top - STEP_H) if rear_step else z_top
        prism_bm(bm_cut, rcham(66.4, 14.4, 1.8, 0.0, CY_LINK), z_top - roof_t - 2.0, z_surf + 1.0, 'Z')
    if extra_cuts is not None:
        extra_cuts(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_gold_slablink_well(prefix, parent, cx, cy, z_surf, well_w=65.8, well_d=14.0, well_k=1.7):
    """Tiefschwarzer PEEK-Schacht + vergoldeter Samtec SEARAY 80P + 48V mPOWER + dunkle Titan-Führungen."""
    W_GRP = make_empty(prefix + "_GoldWell", (cx, cy, z_surf), parent)
    bm_fl = bmesh.new()
    prism_bm(bm_fl, rcham(well_w + 0.4, well_d + 0.4, well_k), -2.4, -1.85, 'Z')
    mk_obj(prefix + "_PEEK_Floor", bm_fl, M["peek"], W_GRP)

    bm_r = bmesh.new()
    for sx in (-1, 1):
        rx = sx * (well_w / 2.0 - 3.6)
        box_bm(bm_r, rx - 2.2, rx + 2.2, -4.6, 4.6, -1.88, -0.72)
        frame_bm(bm_r, circle(1.6, 18, rx, 0.0), circle(0.95, 18, rx, 0.0), -0.72, -0.52, 'Z')
    box_bm(bm_r, 6.2, 9.6, -4.5, 4.5, -1.88, -0.66)
    mk_obj(prefix + "_TitanRails", bm_r, M["rail"], W_GRP)

    bm_p = bmesh.new()
    box_bm(bm_p, -25.5, 4.5, -4.4, 4.4, -1.88, -0.90)
    frame_bm(bm_p, rcham(30.0, 8.8, 0.8, -10.5, 0.0), rcham(27.0, 6.2, 0.5, -10.5, 0.0), -0.90, -0.60, 'Z')
    box_bm(bm_p, 11.4, 25.5, -4.4, 4.4, -1.88, -0.90)
    frame_bm(bm_p, rcham(14.1, 8.8, 0.8, 18.45, 0.0), rcham(11.2, 6.2, 0.5, 18.45, 0.0), -0.90, -0.60, 'Z')
    mk_obj(prefix + "_PEEK_Shrouds", bm_p, M["peek"], W_GRP)

    bm_g = bmesh.new()
    for col in range(20):
        px = -10.5 + (col - 9.5) * 1.24
        for row in range(4):
            py = (row - 1.5) * 1.22
            box_bm(bm_g, px - 0.25, px + 0.25, py - 0.24, py + 0.24, -0.92, -0.66)
    for bi in (-1, 1):
        box_bm(bm_g, 18.45 + bi * 1.9 - 0.65, 18.45 + bi * 1.9 + 0.65, -2.3, 2.3, -0.92, -0.62)
        box_bm(bm_g, 18.45 + bi * 4.2 - 0.30, 18.45 + bi * 4.2 + 0.30, -1.3, 1.3, -0.92, -0.68)
    mk_obj(prefix + "_GoldContacts", bm_g, M["gold"], W_GRP)
    return W_GRP

def build_rear_step_terrace(prefix, parent, w, d, z_top, is_open=False, with_connector=True):
    """Konzept-C Rückschulter-Terrasse (Satin-Obsidian #16181D + 45°-Schulterkante + bündiges Metall-Shield / Gold-Link)."""
    Z_STEP = z_top - STEP_H
    bm_sh = bmesh.new()
    if with_connector:
        box_bm(bm_sh, -w / 2.0 + 3.5, -33.3, STEP_Y0 + STEP_H + 0.1, d / 2.0 - 2.0, Z_STEP - 0.15, Z_STEP + 0.03)
        box_bm(bm_sh,  33.3, w / 2.0 - 3.5,  STEP_Y0 + STEP_H + 0.1, d / 2.0 - 2.0, Z_STEP - 0.15, Z_STEP + 0.03)
        box_bm(bm_sh, -33.3, 33.3, STEP_Y0 + STEP_H + 0.1, CY_LINK - 7.3, Z_STEP - 0.15, Z_STEP + 0.03)
        box_bm(bm_sh, -33.3, 33.3, CY_LINK + 7.3, d / 2.0 - 2.0, Z_STEP - 0.15, Z_STEP + 0.03)
    else:
        box_bm(bm_sh, -w / 2.0 + 3.5, w / 2.0 - 3.5, STEP_Y0 + STEP_H + 0.1, d / 2.0 - 2.0, Z_STEP - 0.15, Z_STEP + 0.03)
    mk_obj(prefix + "_StepTerrace", bm_sh, M["satin_bar"], parent)

    bm_edge = bmesh.new()
    box_bm(bm_edge, -w / 2.0 + 2.2, w / 2.0 - 2.2, STEP_Y0 - 0.15, STEP_Y0 + 0.35, z_top - 0.10, z_top + 0.02)
    mk_obj(prefix + "_ShoulderCrest", bm_edge, M["chamfer_dark"], parent)

    if with_connector:
        build_gold_slablink_well(prefix, parent, 0.0, CY_LINK, Z_STEP + 0.01)
        if not is_open:
            bm_sf = bmesh.new()
            prism_bm(bm_sf, rcham(66.4, 14.4, 1.8, 0.0, CY_LINK), Z_STEP - 0.58, Z_STEP - 0.42, 'Z')
            mk_obj(prefix + "_SeamFloor", bm_sf, M["fuge"], parent)
            bm_dr = bmesh.new()
            prism_bm(bm_dr, rcham(65.7, 13.7, 1.6, 0.0, CY_LINK), Z_STEP - 0.44, Z_STEP + 0.03, 'Z')
            mk_obj(prefix + "_FlushShield", bm_dr, M["satin_bar"], parent)

def build_micro_led(prefix, parent, x, y, z, w=4.2, h=0.58):
    bm_fr = bmesh.new()
    prism_bm(bm_fr, rround(w + 0.65, h + 0.45, 0.28, 4), y - 0.04, y + 0.35, 'Y', (x, 0, z))
    mk_obj(prefix + "_LEDFrame", bm_fr, M["fuge"], parent)
    bm_l = bmesh.new()
    prism_bm(bm_l, rround(w, h, 0.22, 4), y - 0.06, y + 0.22, 'Y', (x, 0, z))
    mk_obj(prefix + "_LEDSlit", bm_l, M["led_warm"], parent)

def build_airbox_trim(prefix, parent, axis, face_pos, u_center, v_center, w_box, h_box, depth_dir):
    bm = bmesh.new()
    outer = rround(w_box + 0.2, h_box + 0.2, 1.25, 4, u_center, v_center)
    inner = rround(w_box - 1.3, h_box - 1.3, 0.68, 4, u_center, v_center)
    a0, a1 = face_pos, face_pos + depth_dir * 0.90
    frame_bm(bm, outer, inner, min(a0, a1), max(a0, a1), axis)
    mk_obj(prefix + "_AirTrim", bm, M["chamfer_dark"], parent)

def build_port_inserts(prefix, spec, face_y, inward, zc, parent):
    bm_d, bm_s = bmesh.new(), bmesh.new()
    for kind, x, w_, h_, r_ in spec:
        yb = face_y + inward * 2.4
        if kind == "btn":
            bm_b = bmesh.new()
            prism_bm(bm_b, circle(w_ / 2.0 - 0.24, 24), face_y + inward * 0.12, face_y + inward * 2.1, 'Y', (x, 0, zc))
            mk_obj(prefix + "_PowerBtn", bm_b, M["obsidian"], parent)
            prism_bm(bm_d, circle(w_ / 2.0 - 0.05, 24), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            continue
        if kind == "rund":
            prism_bm(bm_d, circle(w_ / 2.0 - 0.08, 24), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            frame_bm(bm_s, circle(w_ / 2.0 - 0.08, 24), circle(w_ / 2.0 - 0.50, 24), face_y + inward * 0.48, yb, 'Y', (x, 0, zc))
            continue
        prism_bm(bm_d, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
        frame_bm(bm_s, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4),
                 rround(w_ - 0.64, h_ - 0.64, max(0.1, r_ - 0.2), 4), face_y + inward * 0.45, yb, 'Y', (x, 0, zc))
    mk_obj(prefix + "_PortsD", bm_d, M["port"], parent)
    if len(bm_s.verts) > 0:
        mk_obj(prefix + "_PortsS", bm_s, M["steel"], parent)
    else:
        bm_s.free()

# ==============================================================================
# 4. GERÄT 1: SLAB V20 KONZEPT C (206 x 125 x 22 mm + 2,45 mm Formschluss-Lippe unten!)
# ==============================================================================
def build_slab_v20(parent_set, register_export=False, prefix="SlabV20",
                   with_front_feet=True, is_open=False, with_led=True):
    W, D, K, H = 206.0, 125.0, 4.0, 22.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 4.8   # 19,4 mm Rückschulter - 17,2 mm Decke = 2,2 mm solide Wand!
    CHAM = 1.9

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-86.0, 48.0), (46.0, 48.0), (-86.0, -48.0), (46.0, -48.0)]
    LID_M3 = [(-95.5, 55.0), (95.5, 55.0), (-95.5, -55.0), (95.5, -55.0)]

    def base_cuts(bm):
        for i in range(9):
            vx = 60.0 + i * 3.9
            prism_bm(bm, rround(1.9, 76.0, 0.85, 4, vx, -10.0), -1.0, FLOOR_T + 2.0, 'Z')
        # Durchbruch in der hinteren Formschluss-Lippe für den Blind-Mate SlabLink (cy = 48.0)
        prism_bm(bm, rcham(66.4, 14.4, 1.8, 0.0, CY_LINK), -LIP_H - 1.0, FLOOR_T + 2.0, 'Z')

    base = build_tub_v20(
        "Slab_V20_Bodenplatte", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 3.8, 1.6, 2.2, G, extra_cuts=base_cuts, bottom_cham=0.6,
        rear_interlock_lip=True
    )

    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.5, D - 1.5, K - 0.45), 1.0, 4.05, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)

    FRONT = [("btn", -87.0, 6.2, 6.2, 0), ("usbc", -75.5, 9.0, 3.5, 1.5),
             ("rund", -63.5, 6.0, 6.0, 0), ("usba", -48.5, 13.2, 5.8, 0.5)]
    REAR  = [("usba", -79.5, 13.2, 5.8, 0.5), ("usba", -63.8, 13.2, 5.8, 0.5),
             ("usba", -48.1, 13.2, 5.8, 0.5), ("usbc", -30.0, 9.0, 3.5, 1.5),
             ("hdmi", 3.0, 15.4, 6.2, 0.7), ("rj45", 24.0, 16.4, 12.4, 0.6),
             ("ocu", 43.0, 12.4, 6.6, 0.7)]
    ZC_F, ZC_R = 12.0, 10.6  # Heck-Ports sauber unter 17,2 mm Decke (10,6+6,2=16,8 < 17,2)!

    def lid_recess(bm):
        prism_bm(bm, rround(64.0, 11.6, 1.1, 4), W / 2.0 - 0.9, W / 2.0 + 1.5, 'X', (0, -12.0, 12.0))

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in FRONT:
            shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, -D / 2.0 - 2.0, -D / 2.0 + WALL + 3.5, 'Y', (px, 0, ZC_F))
        for kind, px, pw, ph, pr in REAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, D / 2.0 - WALL - 3.5, D / 2.0 + 2.0, 'Y', (px, 0, ZC_R))
        for i in range(18):
            vy = -40.9 + i * 3.4
            prism_bm(bm, rround(1.6, 9.0, 0.7, 4), W / 2.0 - WALL - 2.0, W / 2.0 + 1.0, 'X', (0, vy, 12.0))

    lid = build_lid_v20(
        "Slab_V20_Deckel", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess, rear_step=True, rear_link_slot=True
    )

    build_port_inserts(prefix + "_Front", FRONT, -D / 2.0, 1, ZC_F, G)
    build_port_inserts(prefix + "_Rear", REAR, D / 2.0, -1, ZC_R, G)
    build_airbox_trim(prefix + "_Right", G, 'X', W / 2.0, -12.0, 12.0, 64.0, 11.6, -1)

    bm_bf = bmesh.new()
    box_bm(bm_bf, W / 2.0 - 5.0, W / 2.0 - 4.2, -45.0, 21.0, 6.2, 17.8)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    build_rear_step_terrace(prefix, G, W, D, H, is_open=is_open, with_connector=True)
    if with_led:
        build_micro_led(prefix, G, 0.0, -D / 2.0, ZC_F)
    add_text_mesh("SLAB", 4.6, (66.0, -40.0, H + 0.015), G, spacing=1.85)

    # Vorn 2,45 mm Gummifüße (= exakt bündig mit der hinteren 2,45 mm Formschluss-Lippe auf ebenem Tisch!)
    if with_front_feet:
        bm_ft = bmesh.new()
        for fx in (-95.5, 95.5):
            prism_bm(bm_ft, rround(11.5, 11.5, 4.5, 6, fx, -55.0), -LIP_H, 0.05, 'Z')
        mk_obj(prefix + "_FrontFeet", bm_ft, M["gummi"], G)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_V20_Bodenplatte.stl", base, {"case": "Slab V20 Konzept C (Bodenplatte mit 2,45mm Formschluss-Gegenlippe & verdeckten M3)", "outer_dims_mm": [W, D, round(Z_SPLIT + LIP_H, 2)], "min_wall_mm": FLOOR_T}),
            ("Slab_V20_Deckel.stl", lid, {"case": "Slab V20 Konzept C (Schraubenfreier Deckel mit 2,6mm 45°-CNC-Rückschulter)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": 2.2}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 5. GERÄT 2: SLAB MINI V20 ASROCK (128 x 125 x 32 mm, Konzept-C Rückschulter-Designsprache!)
# ==============================================================================
def build_slab_mini_v20(parent_set, register_export=False, prefix="SlabMiniV20"):
    W, D, K, H = 128.0, 125.0, 4.0, 32.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 4.8
    CHAM = 1.9

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-50.0, 50.0), (50.0, 50.0), (-50.0, -50.0), (50.0, -50.0)]
    LID_M3 = [(-56.5, 55.0), (56.5, 55.0), (-56.5, -55.0), (56.5, -55.0)]

    def base_cuts(bm):
        for i in range(6):
            vx = 14.0 + i * 7.0
            prism_bm(bm, rround(3.0, 76.0, 1.2, 4, vx, -6.0), -1.0, FLOOR_T + 2.0, 'Z')

    base = build_tub_v20(
        "Slab_Mini_V20_Bodenplatte", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 3.8, 1.6, 2.2, G, extra_cuts=base_cuts, bottom_cham=0.6
    )
    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.5, D - 1.5, K - 0.45), 1.0, 4.05, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)

    MFRONT = [("btn", -47.0, 6.2, 6.2, 0), ("usbc", -34.0, 9.0, 3.5, 1.5), ("usbc", -20.0, 9.0, 3.5, 1.5)]
    MREAR  = [("rund", -46.0, 7.8, 7.8, 0), ("hdmi", -30.0, 15.4, 6.2, 0.7), ("hdmi", -11.0, 15.4, 6.2, 0.7),
              ("usba", 8.0, 13.2, 5.8, 0.5), ("rj45", 28.0, 16.4, 13.0, 0.6)]
    ZC = 15.2

    def lid_recess(bm):
        prism_bm(bm, rround(58.0, 60.0, 1.5, 4, 22.0, -8.0), H - 0.9, H + 1.5, 'Z')
        prism_bm(bm, rround(60.0, 13.4, 1.1, 4), W / 2.0 - 0.9, W / 2.0 + 1.5, 'X', (0, -10.0, 17.0))

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in MFRONT:
            shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.5, 'Y', (px, 0, ZC))
        for kind, px, pw, ph, pr in MREAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, D / 2.0 - WALL - 2.5, D / 2.0 + 2.0, 'Y', (px, 0, ZC))
        for i in range(14):
            vx = -1.4 + i * 3.6
            prism_bm(bm, rround(1.65, 52.0, 0.75, 4, vx, -8.0), H - ROOF_T - 2.0, H + 1.0, 'Z')
        for i in range(16):
            vy = -35.5 + i * 3.4
            prism_bm(bm, rround(1.65, 10.6, 0.72, 4), W / 2.0 - WALL - 2.0, W / 2.0 + 1.0, 'X', (0, vy, 17.0))

    lid = build_lid_v20(
        "Slab_Mini_V20_Deckel", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess, rear_step=True, rear_link_slot=False
    )

    build_port_inserts(prefix + "_Front", MFRONT, -D / 2.0, 1, ZC, G)
    build_port_inserts(prefix + "_Rear", MREAR, D / 2.0, -1, ZC, G)
    build_airbox_trim(prefix + "_Top", G, 'Z', H, 22.0, -8.0, 58.0, 60.0, -1)
    build_airbox_trim(prefix + "_Side", G, 'X', W / 2.0, -10.0, 17.0, 60.0, 13.4, -1)
    build_rear_step_terrace(prefix, G, W, D, H, is_open=False, with_connector=False)

    bm_b = bmesh.new()
    box_bm(bm_b, -8.0, 52.0, -38.0, 22.0, H - 5.8, H - 4.9)
    box_bm(bm_b, W / 2.0 - 4.8, W / 2.0 - 3.6, -42.0, 22.0, 10.2, 23.8)
    mk_obj(prefix + "_StealthBaffle", bm_b, M["baffle"], G)

    build_micro_led(prefix, G, 0.0, -D / 2.0, ZC, w=4.0, h=0.58)
    add_text_mesh("MINI", 4.6, (26.0, -47.0, H + 0.015), G, spacing=1.7)
    add_text_mesh("ASROCK 4X4", 2.0, (-28.0, -47.5, H + 0.015), G, spacing=1.35)
    bm_ft = bmesh.new()
    for (fx, fy) in ((-56.5, -55.0), (56.5, -55.0), (-56.5, 55.0), (56.5, 55.0)):
        prism_bm(bm_ft, rround(11.0, 11.0, 4.2, 6, fx, fy), -2.0, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm_ft, M["gummi"], G)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_Mini_V20_Bodenplatte.stl", base, {"case": "Slab Mini V20 ASRock (Bodenplatte, verdeckte M3)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": FLOOR_T}),
            ("Slab_Mini_V20_Deckel.stl", lid, {"case": "Slab Mini V20 ASRock (Konzept-C 2,6mm Rückschulter, Mikro-Luft-Kästchen)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": 2.2}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 6. GERÄT 3: SLABDOCK V20 KONZEPT C (218 x 137 x 16 mm, formschlüssiger Rückschulter-Kanal!)
# ==============================================================================
def build_slabdock_v20(parent_set, register_export=False, prefix="SlabDockV20", is_open=True):
    DW, DD, DK, DH = 218.0, 137.0, 6.0, 16.0
    Z_SPLIT = 9.0
    WALL = 3.0
    FLOOR_T = 2.2
    ROOF_T = 5.0  # 15,5 - 2,55 Kanal = 12,95; Decke bei 11,0 -> 1,95..2,0 mm solide Brücke!
    CHAM = 1.8

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-96.0, 56.0), (96.0, 56.0), (-96.0, -56.0), (96.0, -56.0)]
    LID_M3 = [(-101.0, 60.5), (101.0, 60.5), (-101.0, -60.5), (101.0, -60.5)]
    DPORTS = [("usbc", -70.0, 9.0, 3.5, 1.5), ("rund", -55.0, 7.0, 7.0, 0), ("hdmi", -35.0, 15.4, 6.2, 0.7),
              ("usbc", -14.0, 9.0, 3.5, 1.5), ("usba", 14.0, 13.2, 5.8, 0.5), ("usba", 34.0, 13.2, 5.8, 0.5)]

    def tub_recess(bm):
        prism_bm(bm, rround(76.0, 5.6, 0.9, 4), -DW / 2.0 - 1.5, -DW / 2.0 + 0.85, 'X', (0, 0.0, 5.6))

    def tub_cuts(bm):
        for kind, px, pw, ph, pr in DPORTS:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, DD / 2.0 - WALL - 2.0, DD / 2.0 + 2.0, 'Y', (px, 0, 5.6))
        for i in range(20):
            vy = -33.25 + i * 3.5
            prism_bm(bm, rround(1.6, 3.8, 0.7, 4), -DW / 2.0 - 2.0, -DW / 2.0 + WALL + 2.0, 'X', (0, vy, 5.6))

    tub = build_tub_v20(
        "SlabDock_V20_Unterteil", DW, DD, DK, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 4.8, 2.0, 4.0, G, extra_cuts=tub_cuts, recess_cuts=tub_recess, bottom_cham=0.7
    )

    def dock_tray(bm):
        # Obere Slab-Aufnahmestufe (DH - 0.5) + hinten tiefere 2,55-mm Konzept-C Formschluss-Mulde für die Slab-Gegenlippe!
        prism_bm(bm, rcham(206.8, 125.8, 4.2), DH - 0.5, DH + 1.0, 'Z')

    def dock_rear_channel(bm):
        # Separater boolescher Schnitt für die 2,55 mm tiefe hintere Formschluss-Rinne (y=34..62.8 -> z=12.95)
        p_bot = rear_lip_poly(206.8, 125.8, 4.2, STEP_Y0 + STEP_H + 0.1, inset=0.0)
        p_top = rear_lip_poly(206.8, 125.8, 4.2, STEP_Y0 + 0.1, inset=0.0)
        loft_bm(bm, [
            (p_bot, DH - 0.5 - STEP_H),
            (p_top, DH - 0.5),
            (p_top, DH + 0.5),
        ], 'Z')

    def dock_extra(bm):
        prism_bm(bm, rcham(66.4, 14.4, 1.8, 0.0, CY_LINK), DH - ROOF_T - 2.0, DH - 0.5 - STEP_H + 0.8, 'Z')

    lid = build_lid_v20(
        "SlabDock_V20_Oberteil", DW, DD, DK, Z_SPLIT, DH, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=dock_extra, recess_cuts=dock_rear_channel, top_tray_cut=dock_tray
    )

    bm_g = bmesh.new()
    prism_bm(bm_g, rcham(DW - 10.0, DD - 10.0, DK - 2.5), -0.9, 0.05, 'Z')
    mk_obj(prefix + "_RubberBase", bm_g, M["gummi"], G)
    bm_bf = bmesh.new()
    box_bm(bm_bf, -DW / 2.0 + 3.4, -DW / 2.0 + 4.2, -38.0, 38.0, 2.8, 8.6)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    build_airbox_trim(prefix + "_Left", G, 'X', -DW / 2.0, 0.0, 5.6, 76.0, 5.6, 1)
    build_port_inserts(prefix + "_Rear", DPORTS, DD / 2.0, -1, 5.6, G)

    # Satin-Terrasse + Gold-SlabLink in der hinteren Formschluss-Rinne (z = 12,9 mm)
    Z_CH = DH - 0.5 - STEP_H
    bm_sh = bmesh.new()
    box_bm(bm_sh, -101.0, -33.3, STEP_Y0 + STEP_H + 0.2, 61.8, Z_CH - 0.12, Z_CH + 0.04)
    box_bm(bm_sh,  33.3,  101.0, STEP_Y0 + STEP_H + 0.2, 61.8, Z_CH - 0.12, Z_CH + 0.04)
    box_bm(bm_sh, -33.3,   33.3, STEP_Y0 + STEP_H + 0.2, CY_LINK - 7.3, Z_CH - 0.12, Z_CH + 0.04)
    box_bm(bm_sh, -33.3,   33.3, CY_LINK + 7.3, 61.8, Z_CH - 0.12, Z_CH + 0.04)
    mk_obj(prefix + "_DockChannelTerrace", bm_sh, M["satin_bar"], G)

    build_gold_slablink_well(prefix, G, 0.0, CY_LINK, Z_CH + 0.02)
    if not is_open:
        bm_dr = bmesh.new()
        prism_bm(bm_dr, rcham(65.7, 13.7, 1.6, 0.0, CY_LINK), Z_CH - 0.44, Z_CH + 0.04, 'Z')
        mk_obj(prefix + "_FlushShield", bm_dr, M["satin_bar"], G)

    build_micro_led(prefix, G, -24.0, -DD / 2.0, DH * 0.48, w=4.4, h=0.58)
    add_text_mesh("SLAB DOCK", 2.8, (6.0, -DD / 2.0 - 0.03, DH * 0.48), G, rot_deg=(90, 0, 0), spacing=1.7)

    if register_export:
        EXPORT_PARTS.extend([
            ("SlabDock_V20_Unterteil.stl", tub, {"case": "SlabDock V20 Konzept C (Unterteil, verdeckte M3)", "outer_dims_mm": [DW, DD, Z_SPLIT], "min_wall_mm": WALL}),
            ("SlabDock_V20_Oberteil.stl", lid, {"case": "SlabDock V20 Konzept C (Oberdeck mit 2,6mm Formschluss-Rinne hinten)", "outer_dims_mm": [DW, DD, DH - Z_SPLIT], "min_wall_mm": 2.0}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 7. GERÄT 4: SLAB MAX V20 KONZEPT C (206 x 125 x 54 mm) FORMSCHLÜSSIG AUF SLAB V20!
# ==============================================================================
def build_slab_max_module_v20(parent_set, register_export=False, prefix="SlabMaxV20"):
    W, D, K, H = 206.0, 125.0, 4.0, 54.0
    Z_SPLIT = 26.0
    WALL = 2.8
    FLOOR_T = 2.5
    ROOF_T = 5.0
    CHAM = 1.9

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = SXM2_SPEC["max_pcb_m3"]
    mx, my = SXM2_SPEC["max_mod_xy"]
    HS_M3 = [(mx + dx, my + dy) for dx in (-SXM2_SPEC["hs_inner_dx"], SXM2_SPEC["hs_inner_dx"])
             for dy in (-SXM2_SPEC["hs_inner_dy"], SXM2_SPEC["hs_inner_dy"])]
    LID_M3 = [(-95.5, 55.0), (95.5, 55.0), (-95.5, -55.0), (95.5, -55.0)]

    def max_tub_recess(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - 0.95), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - 0.95), sy * (D / 2.0 + 1.5))
            prism_bm(bm, rround(168.0, 17.2, 1.3, 4), y0, y1, 'Y', (0.0, 0, 15.5))

    def max_tub_cuts(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5))
            for i in range(42):
                vx = -75.85 + i * 3.7
                prism_bm(bm, rround(1.75, 13.8, 0.8, 4), y0, y1, 'Y', (vx, 0, 15.5))
        prism_bm(bm, rcham(66.4, 14.4, 1.8, 0.0, CY_LINK), -LIP_H - 1.0, FLOOR_T + 2.0, 'Z')

    tub = build_tub_v20(
        "Slab_Max_V20_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, HS_M3, LID_M3, 6.0, 2.0, 4.5, G, extra_cuts=max_tub_cuts, recess_cuts=max_tub_recess,
        bottom_cham=0.6, rear_interlock_lip=True
    )

    def max_lid_recess(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - 0.95), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - 0.95), sy * (D / 2.0 + 1.5))
            prism_bm(bm, rround(168.0, 18.0, 1.3, 4), y0, y1, 'Y', (0.0, 0, 38.0))

    def max_lid_cuts(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5))
            for i in range(42):
                vx = -75.85 + i * 3.7
                prism_bm(bm, rround(1.75, 14.6, 0.8, 4), y0, y1, 'Y', (vx, 0, 38.0))

    lid = build_lid_v20(
        "Slab_Max_V20_Oberteil", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=max_lid_cuts, recess_cuts=max_lid_recess, rear_step=True, rear_link_slot=True
    )

    for sy, ddir in ((-1, 1), (1, -1)):
        build_airbox_trim(f"{prefix}_T{sy}", G, 'Y', sy * D / 2.0, 0.0, 15.5, 168.0, 17.2, ddir)
        build_airbox_trim(f"{prefix}_L{sy}", G, 'Y', sy * D / 2.0, 0.0, 38.0, 168.0, 18.0, ddir)

    bm_bf = bmesh.new()
    box_bm(bm_bf, -85.0, 85.0, -D / 2.0 + 4.5, -D / 2.0 + 5.6, 5.0, H - 6.0)
    box_bm(bm_bf, -85.0, 85.0, D / 2.0 - 5.6, D / 2.0 - 4.5, 5.0, H - 6.0)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    build_rear_step_terrace(prefix, G, W, D, H, is_open=False, with_connector=True)
    build_micro_led(prefix, G, 0.0, -D / 2.0, Z_SPLIT + 0.3, w=4.4, h=0.58)
    add_text_mesh("SLAB MAX", 4.8, (54.0, -40.0, H + 0.015), G, spacing=1.75)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_Max_V20_Unterteil.stl", tub, {"case": "Slab Max V20 Konzept C (Unterteil, 2,45mm Formschluss-Lippe, 0.000mm PCB-Sync)", "outer_dims_mm": [W, D, round(Z_SPLIT + LIP_H, 2)], "min_wall_mm": WALL}),
            ("Slab_Max_V20_Oberteil.stl", lid, {"case": "Slab Max V20 Konzept C (Deckel mit 2,6mm 45°-Rückschulter zum Weiterstapeln)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": 2.4}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

def build_slab_max_stack_v20(parent_set, register_export=False, prefix="SlabMaxStackV20"):
    R = make_empty(prefix + "_Root", (0, 0, 0), None)
    build_slab_v20(R, register_export=False, prefix=prefix + "_Slab", with_front_feet=True, is_open=False, with_led=True)
    bm_mf = bmesh.new()
    prism_bm(bm_mf, rcham(204.2, 123.2, 3.4), 21.8, 22.4, 'Z')
    mk_obj(prefix + "_Seam", bm_mf, M["fuge"], R)
    s_top = build_slab_max_module_v20(R, register_export=register_export, prefix=prefix + "_Max")
    s_top.location.z = 22.3 * MM  # Hintere 2,45-mm-Lippe greift formschlüssig exakt in 19,4..22,0-mm Schulter!
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 8. GERÄT 5 & 6: GPU-DOCK SINGLE & DUAL V20 + REALE 65,89-MM DUAL-SXM2-INTERNALS
# ==============================================================================
def build_dual_sxm2_internals_v20(parent_root, exploded=False):
    """Reale 65,89-mm V100-SXM2-Mechanik (#65/#73/#76): schwarzes 6L-PCB, 2x V100 SXM2, schwarze Kühler, chromax.black."""
    I = make_empty("V20_Dual_SXM2_Internals", (0, 0, 0), parent_root)
    z_pcb = 8.0 + (22.0 if exploded else 0.0)
    z_mod = z_pcb + 5.6 + (28.0 if exploded else 0.0)
    z_hs  = z_mod + 3.6 + (34.0 if exploded else 0.0)
    y_fan_off = -34.0 if exploded else 0.0

    # Schwarzes 6L-PCB (195 x 175 mm) + XT90 + 2x EPS-8-Pin + Bulk-Caps
    bm_p = bmesh.new()
    box_bm(bm_p, -97.5, 97.5, -87.5, 87.5, z_pcb, z_pcb + 1.6)
    mk_obj("V20_Dual_PCB_195x175", bm_p, M["pcb"], I)

    bm_pwr = bmesh.new()
    box_bm(bm_pwr, 67.0, 93.0, -21.0, -5.0, z_pcb + 1.6, z_pcb + 12.0)  # XT90
    for ey in (-44.0, 26.0):
        box_bm(bm_pwr, 80.0, 92.0, ey - 9.0, ey + 9.0, z_pcb + 1.6, z_pcb + 14.0)  # EPS-8
    mk_obj("V20_Dual_PCB_PowerConns", bm_pwr, M["lcp"], I)

    cdx = SXM2_SPEC["conn_dx"]
    chw = SXM2_SPEC["conn_w_x"] / 2.0
    chl = SXM2_SPEC["conn_l_y"] / 2.0

    for idx, (mx, my) in enumerate(SXM2_SPEC["dual_mod_xys"]):
        bm_c, bm_cg = bmesh.new(), bmesh.new()
        for dx in (-cdx, cdx):
            box_bm(bm_c, mx + dx - chw, mx + dx + chw, my - chl, my + chl, z_pcb + 1.6, z_pcb + 5.6)
            box_bm(bm_cg, mx + dx - 5.715, mx + dx + 5.715, my - 24.765, my + 24.765, z_pcb + 5.45, z_pcb + 5.72)
        mk_obj(f"V20_Dual_GPU{idx}_MEGArray_74221_90deg", bm_c, M["lcp"], I)
        mk_obj(f"V20_Dual_GPU{idx}_MEGArray_GoldPads", bm_cg, M["gold"], I)

        bm_st = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl_bm(bm_st, mx + sx * SXM2_SPEC["hs_inner_dx"], my + sy * SXM2_SPEC["hs_inner_dy"], z_pcb + 1.6, z_pcb + 9.2, 2.2, 16)
                cyl_bm(bm_st, mx + sx * SXM2_SPEC["hs_outer_dx"], my + sy * SXM2_SPEC["hs_outer_dy"], z_pcb + 1.6, z_pcb + 9.2, 2.2, 16)
        for ax, ay in (SXM2_SPEC["align_left"], SXM2_SPEC["align_right"]):
            cyl_bm(bm_st, mx + ax, my + ay, z_pcb + 1.6, z_pcb + 8.0, 1.9, 14)
        mk_obj(f"V20_Dual_GPU{idx}_SXM2_Standoffs_8x", bm_st, M["steel"], I)

        bm_m = bmesh.new()
        box_bm(bm_m, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, z_mod, z_mod + 1.6)
        mk_obj(f"V20_Dual_GPU{idx}_SXM2_Module", bm_m, M["sxm"], I)

        bm_d = bmesh.new()
        box_bm(bm_d, mx - 13.0, mx + 13.0, my - 15.5, my + 15.5, z_mod + 1.6, z_mod + 3.0)
        mk_obj(f"V20_Dual_GPU{idx}_GV100_Die", bm_d, M["silicon"], I)

        bm_h = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                box_bm(bm_h, mx + sx * 17.5 - 3.8, mx + sx * 17.5 + 3.8, my + sy * 8.0 - 5.8, my + sy * 8.0 + 5.8, z_mod + 1.6, z_mod + 2.95)
        mk_obj(f"V20_Dual_GPU{idx}_HBM2", bm_h, M["hbm"], I)

        bm_hs = bmesh.new()
        box_bm(bm_hs, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, z_hs, z_hs + 4.8)
        for fi in range(44):
            fx = (mx - 67.5) + fi * (135.0 / 43.0)
            box_bm(bm_hs, fx - 0.36, fx + 0.36, my - 38.5, my + 38.5, z_hs + 4.8, z_hs + 28.0)
        mk_obj(f"V20_Dual_GPU{idx}_BlackAnodized_Heatsink", bm_hs, M["blackfin"], I)

    # 3x schwarze Noctua chromax.black (60x60x15 mm) kollisionsfrei vor dem PCB!
    zf_c = 37.0 + (16.0 if exploded else 0.0)
    for fi, fx in enumerate((-72.0, -18.0, 36.0)):
        bm_f = bmesh.new()
        frame_bm(bm_f, rround(54.0, 54.0, 4.0, 6, fx, 0.0), circle(24.5, 28, fx, 0.0), -103.0 + y_fan_off, -88.5 + y_fan_off, 'Y', (0, 0, zf_c))
        prism_bm(bm_f, circle(9.0, 20, fx, 0.0), -101.5 + y_fan_off, -90.0 + y_fan_off, 'Y', (0, 0, zf_c))
        for bi in range(7):
            ang = 2.0 * math.pi * bi / 7.0
            ca, sa = math.cos(ang), math.sin(ang)
            nx, nz = -sa, ca
            pts_b = [
                (fx + ca * 8.5 - nx * 2.4, sa * 8.5 - nz * 2.4),
                (fx + ca * 23.5 - nx * 3.8, sa * 23.5 - nz * 3.8),
                (fx + ca * 23.5 + nx * 3.8, sa * 23.5 + nz * 3.8),
                (fx + ca * 8.5 + nx * 2.4, sa * 8.5 + nz * 2.4),
            ]
            prism_bm(bm_f, pts_b, -99.5 + y_fan_off, -92.0 + y_fan_off, 'Y', (0, 0, zf_c))
        mk_obj(f"V20_Dual_ChromaxBlack_Fan_{fi}", bm_f, M["chromax"], I)
    return I

def build_gpu_dock_v20(parent_set, is_dual=False, register_export=False, prefix=None, lid_z_lift=0.0):
    if is_dual:
        W, D, K, H, Z_SPLIT = 246.0, 218.0, 8.5, 74.0, 40.0
        tag, label = "GPU_Dock_Dual_V20", "GPU DUAL"
        PCB_M3 = SXM2_SPEC["dual_pcb_m3"]
        HS_M3 = [(mx + dx, my + dy) for (mx, my) in SXM2_SPEC["dual_mod_xys"]
                 for dx in (-SXM2_SPEC["hs_inner_dx"], SXM2_SPEC["hs_inner_dx"])
                 for dy in (-SXM2_SPEC["hs_inner_dy"], SXM2_SPEC["hs_inner_dy"])]
        LID_M3 = [(-114.0, 100.0), (114.0, 100.0), (-114.0, -100.0), (114.0, -100.0)]
        slot_w = 200.0
        tub_z_slots = (10.5, 15.0, 19.5, 24.0, 28.5, 33.0)
        lid_z_slots = (46.5, 51.0, 55.5, 60.0, 64.5)
    else:
        W, D, K, H, Z_SPLIT = 236.0, 172.0, 7.5, 62.0, 32.0
        tag, label = "GPU_Dock_Single_V20", "GPU SXM2"
        PCB_M3 = SXM2_SPEC["single_pcb_m3"]
        mx, my = SXM2_SPEC["single_mod_xy"]
        HS_M3 = [(mx + dx, my + dy) for dx in (-SXM2_SPEC["hs_inner_dx"], SXM2_SPEC["hs_inner_dx"])
                 for dy in (-SXM2_SPEC["hs_inner_dy"], SXM2_SPEC["hs_inner_dy"])]
        LID_M3 = [(-109.0, 77.0), (109.0, 77.0), (-109.0, -77.0), (109.0, -77.0)]
        slot_w = 190.0
        tub_z_slots = (9.5, 14.0, 18.5, 23.0, 27.5)
        lid_z_slots = (39.0, 43.5, 48.0, 52.5)

    pfx = prefix or tag
    WALL, FLOOR_T, ROOF_T, CHAM = 3.0, 3.0, 5.8, 2.2
    side_l = D * 0.56

    G = make_empty(pfx + "_Root", (0, 0, 0), None)
    LID_GRP = make_empty(pfx + "_LidGrp", (0, 0, 0), G)

    def tub_recess(bm):
        zh0, zh1 = min(tub_z_slots) - 2.3, max(tub_z_slots) + 2.3
        zc, zh = 0.5 * (zh0 + zh1), zh1 - zh0
        prism_bm(bm, rround(slot_w + 6.0, zh, 1.3, 4), -D / 2.0 - 1.5, -D / 2.0 + 1.0, 'Y', (0.0, 0, zc))
        prism_bm(bm, rround(slot_w * 0.72, zh, 1.3, 4), D / 2.0 - 1.0, D / 2.0 + 1.5, 'Y', (24.0, 0, zc))
        for sx in (-1, 1):
            x0, x1 = min(sx * (W / 2.0 - 1.0), sx * (W / 2.0 + 1.5)), max(sx * (W / 2.0 - 1.0), sx * (W / 2.0 + 1.5))
            prism_bm(bm, rround(side_l + 5.0, zh, 1.2, 4), x0, x1, 'X', (0, 0.0, zc))

    def tub_cuts(bm):
        for zz in tub_z_slots:
            prism_bm(bm, rround(slot_w, 2.0, 0.9, 4), -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (0.0, 0, zz))
            prism_bm(bm, rround(slot_w * 0.68, 2.0, 0.9, 4), D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (24.0, 0, zz))
            for sx in (-1, 1):
                x0, x1 = min(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0)), max(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0))
                prism_bm(bm, rround(side_l, 2.0, 0.9, 4), x0, x1, 'X', (0, 0.0, zz))
        prism_bm(bm, rround(26.0, 18.0, 2.0, 4), D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (-W / 2.0 + 34.0, 0, 18.0))

    tub = build_tub_v20(
        f"{tag}_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, HS_M3, LID_M3, 7.5, 2.0, 5.7, G, extra_cuts=tub_cuts, recess_cuts=tub_recess, bottom_cham=0.8
    )

    if lid_z_lift == 0.0:
        bm_fg = bmesh.new()
        prism_bm(bm_fg, rcham(W - 1.5, D - 1.5, K - 0.5), Z_SPLIT - 0.05, Z_SPLIT + 0.95, 'Z')
        mk_obj(pfx + "_MidGroove", bm_fg, M["fuge"], G)

    def lid_recess(bm):
        zh0, zh1 = min(lid_z_slots) - 2.3, max(lid_z_slots) + 2.3
        zc, zh = 0.5 * (zh0 + zh1), zh1 - zh0
        prism_bm(bm, rround(slot_w + 6.0, zh, 1.3, 4), -D / 2.0 - 1.5, -D / 2.0 + 1.0, 'Y', (0.0, 0, zc))
        prism_bm(bm, rround(slot_w + 6.0, zh, 1.3, 4), D / 2.0 - 1.0, D / 2.0 + 1.5, 'Y', (0.0, 0, zc))
        for sx in (-1, 1):
            x0, x1 = min(sx * (W / 2.0 - 1.0), sx * (W / 2.0 + 1.5)), max(sx * (W / 2.0 - 1.0), sx * (W / 2.0 + 1.5))
            prism_bm(bm, rround(side_l + 5.0, zh, 1.2, 4), x0, x1, 'X', (0, 0.0, zc))
        # Integrierte 2,55-mm Konzept-C Formschluss-Rinne für die hintere Lippe des oben aufliegenden Slabs!
        p_bot = rear_lip_poly(206.8, 125.8, 4.2, STEP_Y0 + STEP_H + 0.1, inset=0.0)
        p_top = rear_lip_poly(206.8, 125.8, 4.2, STEP_Y0 + 0.1, inset=0.0)
        loft_bm(bm, [
            (p_bot, H - 1.3 - STEP_H),
            (p_top, H - 1.3),
            (p_top, H + 0.5),
        ], 'Z')

    def lid_tray(bm):
        loft_bm(bm, [
            (rcham(209.0, 128.0, 4.65), H - 1.3),
            (rcham(211.6, 130.6, 5.40), H),
            (rcham(211.6, 130.6, 5.40), H + 1.0),
        ], 'Z')

    def lid_cuts(bm):
        for zz in lid_z_slots:
            prism_bm(bm, rround(slot_w, 2.0, 0.9, 4), -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (0.0, 0, zz))
            prism_bm(bm, rround(slot_w, 2.0, 0.9, 4), D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (0.0, 0, zz))
            for sx in (-1, 1):
                x0, x1 = min(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0)), max(sx * (W / 2.0 - WALL - 2.0), sx * (W / 2.0 + 2.0))
                prism_bm(bm, rround(side_l, 2.0, 0.9, 4), x0, x1, 'X', (0, 0.0, zz))
        prism_bm(bm, rcham(66.4, 14.4, 1.8, 0.0, CY_LINK), H - ROOF_T - 2.0, H - 1.3 - STEP_H + 0.8, 'Z')

    # Wichtig: lid im Ursprung bauen, erst DANACH an LID_GRP hängen (Manifold-Regel!)
    lid = build_lid_v20(
        f"{tag}_Oberteil", W, D, K, Z_SPLIT + 0.8, H, CHAM, WALL, ROOF_T, LID_M3, None,
        extra_cuts=lid_cuts, recess_cuts=lid_recess, top_tray_cut=lid_tray
    )
    lid.parent = LID_GRP

    bm_cr = bmesh.new()
    frame_bm(bm_cr, rcham(212.0, 131.0, 5.5), rcham(211.1, 130.1, 5.25), H - 0.12, H + 0.03, 'Z')
    mk_obj(pfx + "_CradleChamfer", bm_cr, M["chamfer_dark"], LID_GRP)

    for zlist, tag_z, par in ((tub_z_slots, "Tub", G), (lid_z_slots, "Lid", LID_GRP)):
        zh0, zh1 = min(zlist) - 2.3, max(zlist) + 2.3
        zc, zh = 0.5 * (zh0 + zh1), zh1 - zh0
        build_airbox_trim(f"{pfx}_F_{tag_z}", par, 'Y', -D / 2.0, 0.0, zc, slot_w + 6.0, zh, 1)
        for sx, ddir in ((-1, 1), (1, -1)):
            build_airbox_trim(f"{pfx}_S{sx}_{tag_z}", par, 'X', sx * W / 2.0, 0.0, zc, side_l + 5.0, zh, ddir)

    if lid_z_lift == 0.0:
        bm_bf = bmesh.new()
        box_bm(bm_bf, -slot_w / 2.0 - 4.0, slot_w / 2.0 + 4.0, -D / 2.0 + 4.8, -D / 2.0 + 6.0, 6.0, H - 6.0)
        box_bm(bm_bf, -slot_w / 2.0 - 4.0, slot_w / 2.0 + 4.0, D / 2.0 - 6.0, D / 2.0 - 4.8, 6.0, H - 6.0)
        box_bm(bm_bf, -W / 2.0 + 4.8, -W / 2.0 + 6.0, -D * 0.30, D * 0.30, 6.0, H - 6.0)
        box_bm(bm_bf, W / 2.0 - 6.0, W / 2.0 - 4.8, -D * 0.30, D * 0.30, 6.0, H - 6.0)
        mk_obj(pfx + "_StealthBaffle", bm_bf, M["baffle"], G)

    bm_gb = bmesh.new()
    prism_bm(bm_gb, rcham(W - 12.0, D - 12.0, K - 3.0), -1.2, 0.05, 'Z')
    mk_obj(pfx + "_RubberBase", bm_gb, M["gummi"], G)
    build_micro_led(pfx, LID_GRP, -W / 2.0 + 28.0, -D / 2.0, H - 5.2, w=5.0, h=0.62)
    add_text_mesh(label, 4.4, (W / 2.0 - 29.0, -D / 2.0 - 0.03, H - 5.0), LID_GRP, rot_deg=(90, 0, 0), spacing=1.65)
    build_gold_slablink_well(pfx, LID_GRP, 0.0, CY_LINK, H - 1.3 - STEP_H + 0.02)

    LID_GRP.location.z = lid_z_lift * MM

    if register_export:
        EXPORT_PARTS.extend([
            (f"{tag}_Unterteil.stl", tub, {"case": f"{tag} Konzept C (Unterteil, verdeckte M3, 0.000mm SXM2-Sync)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": WALL}),
            (f"{tag}_Oberteil.stl", lid, {"case": f"{tag} Konzept C (Deckel mit 45°-Mulde & 2,6mm Formschluss-Rinne)", "outer_dims_mm": [W, D, round(H - (Z_SPLIT + 0.8), 2)], "min_wall_mm": 2.0}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G, H

def build_gpu_dock_with_slab_v20(parent_set, is_dual=False, register_export=False, prefix=None):
    pfx = prefix or ("GDockDualV20" if is_dual else "GDockSingleV20")
    R = make_empty(pfx + "_Root", (0, 0, 0), None)
    _, H_dock = build_gpu_dock_v20(R, is_dual=is_dual, register_export=register_export, prefix=pfx + "_Dock")
    slab = build_slab_v20(R, register_export=False, prefix=pfx + "_SlabTop", with_front_feet=False, is_open=False, with_led=True)
    slab.location.z = (H_dock - 1.25) * MM
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 9. 27" 4K SLAB DISPLAY V20 + 34" ULTRAWIDE + REALISTISCHER WALNUSS-DESK
# ==============================================================================
def build_display_v20(parent_set, prefix="SlabDisplayV20", with_slab_back=True, tilt_deg=17.0):
    MON_W, MON_H, DEPTH = 614.0, 356.0, 29.0
    ZC = MON_H / 2.0
    R = make_empty(prefix + "_Root", (0, 0, 0), None)
    MB = make_empty(prefix + "_Body", (0, 0, 0), R)

    bm = bmesh.new()
    loft_bm(bm, [
        (rcham(MON_W - 1.2, MON_H - 1.2, 4.0), -0.4),
        (rcham(MON_W, MON_H, 4.5), 0.6),
        (rcham(MON_W, MON_H, 4.5), 6.5),
        (rcham(MON_W - 1.6, MON_H - 1.6, 3.8), 7.5),
    ], 'Y', (0, 0, ZC))
    mk_obj(prefix + "_AluFrame", bm, M["chamfer_dark"], MB)

    bm = bmesh.new()
    prism_bm(bm, rcham(MON_W - 1.6, MON_H - 1.6, 3.6), -0.65, 0.15, 'Y', (0, 0, ZC))
    mk_obj(prefix + "_Glass", bm, M["glass"], MB)

    scr = bpy.data.materials.new(prefix + "_ScreenMat")
    scr.use_nodes = True
    nt_ = scr.node_tree
    bb = nt_.nodes["Principled BSDF"]
    bb.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bb.inputs["Roughness"].default_value = 0.07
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
    bb.inputs["Emission Strength"].default_value = 1.45

    bm = bmesh.new()
    prism_bm(bm, rcham(596.0, 335.0, 0.5), -0.76, -0.66, 'Y', (0, 0, ZC + 5.0))
    mk_obj(prefix + "_Panel", bm, scr, MB)
    add_text_mesh("SLAB DISPLAY", 2.3, (0.0, -0.74, 6.2), MB, rot_deg=(90, 0, 0), spacing=1.8)

    bm = bmesh.new()
    loft_bm(bm, [
        (rcham(404.0, 248.0, 12.0), 7.5),
        (rcham(404.0, 248.0, 12.0), DEPTH - 2.4),
        (rcham(399.2, 243.2, 10.0), DEPTH),
    ], 'Y', (0, 0, ZC - 8.0))
    mk_obj(prefix + "_BackHousing", bm, M["obsidian"], MB)

    bm = bmesh.new()
    for sx in (-1, 1):
        prism_bm(bm, rround(52.0, 7.0, 2.5, 6, sx * 215.0, 4.0), -2.0, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm, M["gummi"], MB)

    hy, hz = 10.5, 344.0
    th = math.radians(tilt_deg)
    ks_len = 338.0
    val = ((hz + 2.0) * math.cos(th) - (hy - 6.8) * math.sin(th)) / ks_len
    ks_open = math.degrees(th + math.acos(max(-1.0, min(1.0, val))))
    KS = make_empty(prefix + "_Kickstand", (0, hy, hz), MB)
    bm = bmesh.new()
    for sx in (-1, 1):
        box_bm(bm, sx * 222.0 - 7.5, sx * 222.0 + 7.5, -2.8, 2.8, -ks_len + 10.0, -2.0)
    box_bm(bm, -229.5, 229.5, -2.8, 2.8, -ks_len, -ks_len + 13.0)
    mk_obj(prefix + "_StandFrame", bm, M["stand"], KS)
    KS.rotation_euler.x = math.radians(ks_open)

    if with_slab_back:
        sl_back = build_slab_v20(MB, register_export=False, prefix=prefix + "_SlabDocked", with_front_feet=False, is_open=False, with_led=False)
        sl_back.location = (0.0, (DEPTH + 0.5) * MM, (ZC + 42.0) * MM)
        sl_back.rotation_euler = (math.radians(-90.0), math.radians(180.0), 0.0)

    MB.location = (0.0, -6.8 * MM, 2.0 * MM)
    R.rotation_euler.x = math.radians(-tilt_deg)
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

def build_desk_hero_v20(parent_set):
    """Realistischer dunkler Walnuss-Schreibtisch mit 34" Ultrawide, 27" 4K Slab Display, Tastatur/Maus & Konzept-C System!"""
    D = make_empty("V20_DeskHero_Root", (0, 0, 0), parent_set)

    # Dunkle Walnuss-Tischplatte (1800 x 850 x 36 mm, Oberkante z = 0!)
    bm = bmesh.new()
    box_bm(bm, -900.0, 900.0, -420.0, 430.0, -36.0, 0.0)
    mk_obj("Desk_WalnutTop", bm, M["walnut"], D)

    # Dunkelgraue Filz-Schreibtischmatte (860 x 360 x 3.2 mm)
    bm = bmesh.new()
    prism_bm(bm, rround(860.0, 360.0, 14.0, 6, -40.0, -140.0), 0.0, 3.2, 'Z')
    mk_obj("Desk_FeltMat", bm, M["felt"], D)

    # Minimalistische schwarze 75%-Tastatur + kabellose Maus
    bm_kb = bmesh.new()
    loft_bm(bm_kb, [
        (rcham(322.0, 134.0, 4.0, -90.0, -175.0), 3.2),
        (rcham(322.0, 134.0, 4.0, -90.0, -175.0), 16.0),
        (rcham(318.0, 130.0, 3.2, -90.0, -175.0), 18.0),
    ], 'Z')
    mk_obj("Desk_KB_Body", bm_kb, M["obsidian"], D)
    bm_kc, bm_ka = bmesh.new(), bmesh.new()
    for r_i in range(5):
        for c_i in range(14):
            kx = -226.0 + c_i * 21.0
            ky = -222.0 + r_i * 21.5
            target_bm = bm_ka if (r_i == 4 and c_i == 0) or (r_i == 2 and c_i == 13) else bm_kc
            box_bm(target_bm, kx - 8.2, kx + 8.2, ky - 8.2, ky + 8.2, 18.0, 24.5)
    mk_obj("Desk_KB_Keys", bm_kc, M["keycap"], D)
    mk_obj("Desk_KB_Accent", bm_ka, M["key_acc"], D)

    bm_ms = bmesh.new()
    loft_bm(bm_ms, [
        (rround(62.0, 118.0, 26.0, 8, 165.0, -175.0), 3.2),
        (rround(60.0, 114.0, 25.0, 8, 165.0, -175.0), 22.0),
        (rround(44.0, 88.0, 18.0, 8, 165.0, -175.0), 35.0),
    ], 'Z')
    mk_obj("Desk_Mouse", bm_ms, M["obsidian"], D)

    # 34" Ultrawide Hauptmonitor links-mittig (810 x 355 mm Panel auf schlankem Alu-Fuß)
    UW = make_empty("Desk_Ultrawide34", (-195.0, 195.0, 0.0), D)
    bm_st = bmesh.new()
    prism_bm(bm_st, rcham(260.0, 190.0, 12.0, 0.0, 10.0), 0.0, 6.0, 'Z')
    box_bm(bm_st, -22.0, 22.0, 35.0, 62.0, 6.0, 340.0)
    mk_obj("UW_Stand", bm_st, M["stand"], UW)
    bm_fr = bmesh.new()
    prism_bm(bm_fr, rcham(816.0, 362.0, 4.0), -8.0, 14.0, 'Y', (0.0, 0.0, 330.0))
    mk_obj("UW_Frame", bm_fr, M["obsidian"], UW)
    uw_scr = bpy.data.materials.new("UW_ScreenMat")
    uw_scr.use_nodes = True
    nt_u = uw_scr.node_tree
    bu = nt_u.nodes["Principled BSDF"]
    bu.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bu.inputs["Roughness"].default_value = 0.08
    tcu = nt_u.nodes.new("ShaderNodeTexCoord")
    spu = nt_u.nodes.new("ShaderNodeSeparateXYZ")
    nt_u.links.new(tcu.outputs["Generated"], spu.inputs[0])
    if WALL_IMG is not None:
        cbu = nt_u.nodes.new("ShaderNodeCombineXYZ")
        nt_u.links.new(spu.outputs["X"], cbu.inputs["X"])
        nt_u.links.new(spu.outputs["Z"], cbu.inputs["Y"])
        tiu = nt_u.nodes.new("ShaderNodeTexImage")
        tiu.image = WALL_IMG
        tiu.extension = 'EXTEND'
        nt_u.links.new(cbu.outputs[0], tiu.inputs["Vector"])
        nt_u.links.new(tiu.outputs["Color"], bu.inputs["Emission Color"])
    else:
        bu.inputs["Emission Color"].default_value = (0.04, 0.07, 0.14, 1.0)
    bu.inputs["Emission Strength"].default_value = 1.35
    bm_pn = bmesh.new()
    prism_bm(bm_pn, rcham(798.0, 342.0, 0.5), -9.2, -8.1, 'Y', (0.0, 0.0, 333.0))
    mk_obj("UW_Panel", bm_pn, uw_scr, UW)

    # 27" 4K Slab Display V20 rechts neben Ultrawide leicht angewinkelt!
    d27 = build_display_v20(D, prefix="Desk_Disp27", with_slab_back=True, tilt_deg=15.0)
    d27.location = (475.0 * MM, 115.0 * MM, 0.0)
    d27.rotation_euler = (math.radians(-15.0), 0.0, math.radians(-24.0))

    # Links auf dem Desk: 3er-Interlocking-Konzept-C-Stapel auf SlabDock V20!
    dk_d = build_slabdock_v20(D, register_export=False, prefix="Desk_Dock", is_open=False)
    dk_d.location = (-605.0 * MM, -105.0 * MM, 0.9 * MM)
    dk_d.rotation_euler = (0.0, 0.0, math.radians(14.0))
    for si in range(3):
        sl = build_slab_v20(D, register_export=False, prefix=f"Desk_Stack_{si+1}", with_front_feet=False, is_open=False)
        sl.location = (-605.0 * MM, -105.0 * MM, (16.4 + si * 22.3) * MM)
        sl.rotation_euler = (0.0, 0.0, math.radians(14.0))

    # Rechts vorn auf dem Desk: GPU-Dock Dual V20 mit Slab V20 oben drauf + Slab Mini daneben!
    gd_d = build_gpu_dock_with_slab_v20(D, is_dual=True, register_export=False, prefix="Desk_GDockDual")
    gd_d.location = (555.0 * MM, -175.0 * MM, 1.2 * MM)
    gd_d.rotation_euler = (0.0, 0.0, math.radians(-18.0))

    # Solo Slab V20 Konzept C offen direkt rechts neben der Tastatur als Blickfang!
    sl_hero = build_slab_v20(D, register_export=False, prefix="Desk_SoloOpen", with_front_feet=True, is_open=False)
    sl_hero.location = (-360.0 * MM, -225.0 * MM, (3.2 + LIP_H) * MM)
    sl_hero.rotation_euler = (0.0, 0.0, math.radians(6.0))
    return D

# ==============================================================================
# 10. ALLE 11 V20-SETS BAUEN, 12 STLs/OBJs EXPORTIEREN & VERIFIZIEREN
# ==============================================================================
SETS = {
    "S01": make_empty("SET_01_Slab_ClosedOpen", (0, 0, 0)),
    "S02": make_empty("SET_02_4er_Interlock",   (3000, 0, 0)),
    "S03": make_empty("SET_03_Mini",            (6000, 0, 0)),
    "S04": make_empty("SET_04_Dock",            (9000, 0, 0)),
    "S05": make_empty("SET_05_MaxOnSlab",       (12000, 0, 0)),
    "S06": make_empty("SET_06_GDockSingle",     (15000, 0, 0)),
    "S07": make_empty("SET_07_GDockDual",       (18500, 0, 0)),
    "S08": make_empty("SET_08_DualExplosion",   (22000, 0, 0)),
    "S09": make_empty("SET_09_Display27",       (26000, 0, 0)),
    "S10": make_empty("SET_10_FamilyAll",       (30500, 0, 0)),
    "S11": make_empty("SET_11_DeskHero",        (36000, 0, 0)),
}

# 01: Slab V20 Konzept C Duo (vorn links Geschlossen | hinten rechts Geöffnet)
s1_c = build_slab_v20(SETS["S01"], register_export=True, prefix="S01_SlabClosed", with_front_feet=True, is_open=False)
s1_c.location = (-104.0 * MM, -58.0 * MM, LIP_H * MM)
s1_c.rotation_euler = (0.0, 0.0, math.radians(-8.0))
s1_o = build_slab_v20(SETS["S01"], register_export=False, prefix="S01_SlabOpen", with_front_feet=True, is_open=True)
s1_o.location = (108.0 * MM, 62.0 * MM, LIP_H * MM)
s1_o.rotation_euler = (0.0, 0.0, math.radians(8.0))

# 02: 4er-Slab-V20-Stapel formschlüssig auf SlabDock V20 (Puzzleteil-Rückschulter sichtbar!)
s2_dk = build_slabdock_v20(SETS["S02"], register_export=False, prefix="S02_Dock", is_open=False)
s2_dk.location.z = 0.9 * MM
for si in range(4):
    s_i = build_slab_v20(SETS["S02"], register_export=False, prefix=f"S02_Slab_{si+1}", with_front_feet=False, is_open=False)
    s_i.location.z = (16.4 + si * 22.3) * MM

# 03: Slab Mini V20 ASRock
s3 = build_slab_mini_v20(SETS["S03"], register_export=True, prefix="S03_Mini")
s3.location.z = 2.0 * MM

# 04: SlabDock V20 Konzept C (offener Gold-Connector in der 2,6-mm Formschluss-Rinne!)
s4 = build_slabdock_v20(SETS["S04"], register_export=True, prefix="S04_Dock", is_open=True)
s4.location.z = 0.9 * MM

# 05: Slab Max V20 formschlüssig AUF Slab V20
s5 = build_slab_max_stack_v20(SETS["S05"], register_export=True, prefix="S05_Max")
s5.location.z = LIP_H * MM

# 06: GPU-Dock Single V20 mit Slab V20 oben drauf
s6 = build_gpu_dock_with_slab_v20(SETS["S06"], is_dual=False, register_export=True, prefix="S06_GDockS")
s6.location.z = 1.2 * MM

# 07: GPU-Dock Dual V20 mit Slab V20 oben drauf
s7 = build_gpu_dock_with_slab_v20(SETS["S07"], is_dual=True, register_export=True, prefix="S07_GDockD")
s7.location.z = 1.2 * MM

# 08: GPU-Dock Dual V20 EXPLOSION (reales 65,89-mm schwarzes PCB, 2x V100 SXM2, schwarze 1U-Kühler, 3x chromax.black!)
s8_dock, _ = build_gpu_dock_v20(SETS["S08"], is_dual=True, register_export=False, prefix="S08_ExpDock", lid_z_lift=128.0)
s8_dock.location.z = 1.2 * MM
s8_int = build_dual_sxm2_internals_v20(SETS["S08"], exploded=True)
s8_int.location.z = 1.2 * MM
s8_sl = build_slab_v20(SETS["S08"], register_export=False, prefix="S08_ExpSlab", with_front_feet=False, is_open=False)
s8_sl.location.z = (1.2 + 74.0 + 128.0 + 26.0) * MM

# 09: 27" 4K Slab Display V20 (links Rückansicht mit angedocktem Slab V20, rechts Front 4K)
s9_b = build_display_v20(SETS["S09"], prefix="S09_DispBack", with_slab_back=True, tilt_deg=16.0)
s9_b.location = (-330.0 * MM, 20.0 * MM, 0.0)
s9_b.rotation_euler = (math.radians(-16.0), 0.0, math.radians(160.0))
s9_f = build_display_v20(SETS["S09"], prefix="S09_DispFront", with_slab_back=True, tilt_deg=16.0)
s9_f.location = (340.0 * MM, -10.0 * MM, 0.0)
s9_f.rotation_euler = (math.radians(-16.0), 0.0, math.radians(-16.0))

# 10: Komplette V20-Familie nebeneinander im Obsidian-Studio
f_disp = build_display_v20(SETS["S10"], prefix="S10_Disp", with_slab_back=True, tilt_deg=17.0)
f_disp.location = (0.0, 250.0 * MM, 0.0)
f_dk = build_slabdock_v20(SETS["S10"], register_export=False, prefix="S10_Dock", is_open=False)
f_dk.location = (-505.0 * MM, -110.0 * MM, 0.9 * MM)
for si in range(3):
    fs = build_slab_v20(SETS["S10"], register_export=False, prefix=f"S10_Stack_{si+1}", with_front_feet=False, is_open=False)
    fs.location = (-505.0 * MM, -110.0 * MM, (16.4 + si * 22.3) * MM)
f_mini = build_slab_mini_v20(SETS["S10"], register_export=False, prefix="S10_Mini")
f_mini.location = (-292.0 * MM, -145.0 * MM, 2.0 * MM)
f_max = build_slab_max_stack_v20(SETS["S10"], register_export=False, prefix="S10_Max")
f_max.location = (-82.0 * MM, -135.0 * MM, LIP_H * MM)
f_gds = build_gpu_dock_with_slab_v20(SETS["S10"], is_dual=False, register_export=False, prefix="S10_GDS")
f_gds.location = (185.0 * MM, -120.0 * MM, 1.2 * MM)
f_gdd = build_gpu_dock_with_slab_v20(SETS["S10"], is_dual=True, register_export=False, prefix="S10_GDD")
f_gdd.location = (475.0 * MM, -100.0 * MM, 1.2 * MM)

# 11: Realistischer dunkler Walnuss-Desk mit Ultrawide + 27" Slab Display + Tastatur/Maus + Konzept-C-System!
build_desk_hero_v20(SETS["S11"])

bpy.context.view_layer.update()

# --- 12 STLs & OBJs exportieren & automatisiert auf 100% Manifoldness prüfen ---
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

report = {
    "project": "SlabBoard V20 – Konzept C (Sculpted Rear-Step Shoulder, Interlocking, 0 Schrauben oben)",
    "date": "2026-11-23", "units": "mm", "sxm2_spec": SXM2_SPEC, "parts": []
}
for stl_name, ob, meta in EXPORT_PARTS:
    m_stat = finalize_manifold(ob)
    stl_path = os.path.join(CAD_OUT, stl_name)
    obj_path = os.path.join(CAD_OUT, stl_name.replace(".stl", ".obj"))

    old_p, old_loc, old_rot = ob.parent, ob.location.copy(), ob.rotation_euler.copy()
    ob.parent = None
    ob.location = (0, 0, 0)
    ob.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1000.0, use_scene_unit=False, ascii_format=False)
    bpy.ops.wm.obj_export(filepath=obj_path, export_selected_objects=True, global_scale=1000.0, export_materials=False)

    ob.parent, ob.location, ob.rotation_euler = old_p, old_loc, old_rot
    bpy.context.view_layer.update()

    s_chk = read_binary_stl_bbox(stl_path)
    report["parts"].append({"filename": stl_name, "obj_filename": os.path.basename(obj_path), **meta, **m_stat, **s_chk})
    log(f"STL: {stl_name:36s} | Manifold={m_stat['is_manifold']} (nm={m_stat['non_manifold_edges']}) | BBox={s_chk['bbox_size_mm']} mm | Vol={m_stat['volume_cm3']} cm³")

with open(os.path.join(CAD_OUT, "stl_verification_report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

# ==============================================================================
# 11. EDLE DUNKLE OBSIDIAN-STUDIO-BÜHNE (wie V20-Konzept-Beleuchtung!)
# ==============================================================================
bm_fl = bmesh.new()
prof = [(-4.0, 0.0), (2.2, 0.0)] + [
    (2.2 + math.sin(math.radians(a)) * 1.4, 1.4 - math.cos(math.radians(a)) * 1.4)
    for a in range(6, 91, 6)
] + [(3.6, 5.2)]
rows = [[bm_fl.verts.new((x, y, z)) for (y, z) in prof] for x in (-3.0, 33.0)]
for i in range(len(prof) - 1):
    bm_fl.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
me_fl = bpy.data.meshes.new("DarkStudioFloor")
bm_fl.to_mesh(me_fl)
bm_fl.free()
for p in me_fl.polygons:
    p.use_smooth = True
ob_fl = bpy.data.objects.new("DarkStudioFloor", me_fl)
sc.collection.objects.link(ob_fl)
ob_fl.data.materials.append(make_mat("V20_DarkCharcoalFloor", (0.017, 0.018, 0.022), rough=0.68, spec=0.22))

# Dunkle Architektur-Rückwand hinter dem Walnuss-Schreibtisch (Set S11)
bm_dw = bmesh.new()
box_bm(bm_dw, 34400.0, 37600.0, 440.0, 470.0, -300.0, 1400.0)
ob_dw = mk_obj("Desk_BackWall", bm_dw, make_mat("V20_DeskWall", (0.014, 0.015, 0.018), rough=0.82, spec=0.14))

w = bpy.data.worlds.new("V20_ObsidianWorld")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.008, 0.009, 0.011, 1.0)
bg.inputs[1].default_value = 0.65

RIG = make_empty("LightRig", (0, 0, 0))
AIM = make_empty("LightAim", (0, 0, 24.0), RIG)
LIGHTS = []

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
    LIGHTS.append((ld, energy))
    return lo

add_light("Rim_BackEdge", ( 0.05,  0.92, 0.38), 1.65, 22.0, 'RECTANGLE', 0.22, color=(0.90, 0.94, 1.0))
add_light("Key_SculptL",  (-0.78, -0.62, 0.56), 0.72, 14.0, 'RECTANGLE', 0.42, color=(0.95, 0.97, 1.0))
add_light("Rim_WarmR",    ( 0.88, -0.18, 0.34), 0.95, 12.0, 'RECTANGLE', 0.24, color=(1.00, 0.90, 0.78))
add_light("Gold_Sparkle", ( 0.22, -0.35, 0.68), 0.28,  4.5, 'SQUARE',    None, color=(1.00, 0.96, 0.88))
add_light("Fill_Subtle",  (-0.55,  0.55, 0.48), 0.90,  4.2, 'SQUARE',    None, color=(0.88, 0.92, 1.0))

cam_d = bpy.data.cameras.new("V20_Cam")
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.005
cam_d.clip_end = 60.0
cam = bpy.data.objects.new("V20_Cam", cam_d)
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
    sc.view_settings.look = 'AgX - High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.20

blend_path = os.path.join(BL_DIR, "Slab_V20_ConceptC.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
log("Master-Blend gespeichert: " + blend_path)

from bpy_extras.object_utils import world_to_camera_view

def render_part(set_key, out_name, az_deg, el_deg, lens_mm, fill=0.78, rig_scale=1.0, is_desk=False):
    target_set = SETS[set_key]
    ob_fl.hide_render = is_desk
    ob_dw.hide_render = not is_desk
    for k_, s_ in SETS.items():
        vis = (k_ == set_key)
        for ch in s_.children_recursive:
            if ch.type == 'MESH':
                ch.hide_render = not vis
                ch.hide_viewport = not vis
    bpy.context.view_layer.update()

    if is_desk:
        # Komponierte heroische Schreibtisch-Kameraperspektive auf alle Geräte & beide Monitore!
        tgt = Vector((36.0 - 0.02, 0.02, 0.16))
        RIG.location = (36.0, 0.0, 0.0)
        RIG.scale = (rig_scale, rig_scale, rig_scale)
        for ld, base_e in LIGHTS:
            ld.energy = base_e * rig_scale * rig_scale * 1.15
        cam_d.lens = lens_mm
        cam_d.shift_x = 0.0
        cam_d.shift_y = 0.0
        cam.location = Vector((36.0 - 0.34, -1.28, 0.62))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
    else:
        meshes = [ch for ch in target_set.children_recursive if ch.type == 'MESH' and not ch.hide_render]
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

render_part("S01", "V20_01_Slab_Closed_and_Open.png",         az_deg=28.0,  el_deg=30.0, lens_mm=58.0, fill=0.80, rig_scale=1.05)
render_part("S02", "V20_02_Slab_4er_Stapel_Interlocking.png", az_deg=44.0,  el_deg=22.0, lens_mm=56.0, fill=0.76, rig_scale=1.2)
render_part("S03", "V20_03_Slab_Mini_ASRock.png",             az_deg=34.0,  el_deg=27.0, lens_mm=58.0, fill=0.76, rig_scale=1.0)
render_part("S04", "V20_04_SlabDock.png",                     az_deg=-32.0, el_deg=29.0, lens_mm=58.0, fill=0.78, rig_scale=1.0)
render_part("S05", "V20_05_Slab_Max_auf_Slab.png",            az_deg=42.0,  el_deg=22.0, lens_mm=55.0, fill=0.76, rig_scale=1.15)
render_part("S06", "V20_06_GPU_Dock_Single_Slab_oben.png",    az_deg=36.0,  el_deg=24.0, lens_mm=54.0, fill=0.76, rig_scale=1.2)
render_part("S07", "V20_07_GPU_Dock_Dual_Slab_oben.png",      az_deg=36.0,  el_deg=24.0, lens_mm=54.0, fill=0.76, rig_scale=1.3)
render_part("S08", "V20_08_GPU_Dock_Dual_Explosion.png",      az_deg=34.0,  el_deg=24.0, lens_mm=52.0, fill=0.76, rig_scale=1.55)
render_part("S09", "V20_09_Slab_Display_27_4K.png",           az_deg=4.0,   el_deg=15.0, lens_mm=46.0, fill=0.84, rig_scale=2.2)
render_part("S10", "V20_10_Komplette_V20_Familie.png",        az_deg=8.0,   el_deg=20.0, lens_mm=44.0, fill=0.88, rig_scale=2.6)
render_part("S11", "V20_11_Desk_Hero_Setup.png",              az_deg=0.0,   el_deg=0.0,  lens_mm=36.0, fill=0.88, rig_scale=2.8, is_desk=True)

log("ALLE V20 KONZEPT-C STLs (12) & 1440p RENDERS (11) ERFOLGREICH FERTIGGESTELLT.")
