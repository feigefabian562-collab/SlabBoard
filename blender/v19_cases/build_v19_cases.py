# -*- coding: utf-8 -*-
# Blender 4.4: SlabBoard V19 – Premium Stealth-Gehäuse-Familie (1000x veredelt!)
# V19 Highlights (nach Fabians Design-Update #67):
#  1) 0 sichtbare Schrauben oben/vorn/seitlich: 100% stabil verschraubt von der UNTERSEITE (M3-Senkkopf tief in
#     bündigen Gummifuß-Ringen -> durch PCB-Standoffs -> in blinde Ruthex-M3-Gewindeeinsätze im Deckel, 0 Klick-Clips!)
#  2) KEINE lose Gummi-/TPU-Kappe! Stattdessen eine harmonisch MITTIG (0, 0) platzierte, scharfkantig-achteckige
#     (stufig 45°-gefaste) Satin-Gunmetal-Design-Insel (#1F2228) mit integrierter, bündiger, selbst-zurückfahrender
#     Twin-Leaf-Metall-Schutzplatte (Flush-Retractable Metallic Shield) über dem vergoldeten Samtec SEARAY 80P + 48V mPOWER!
#  3) Verfeinerte Zweiton-Stealth-Ästhetik (Obsidian-Matt #111215 + Satin-Gunmetal #23262D an Doppel-45°-Fasen &
#     Luft-Kästchen-Rahmen), feinere Mikro-Lamellen (0 sichtbares Kupfer, 0 braune Lüfter, 0 Kabel, 0 rundes Deckelloch),
#     sowie ultrafeiner 4.0 x 0.6 mm Mikro-Status-LED-Lichtschlitz (sanftes Warmweiß/Bernstein).
#  4) Exporte: 12 wasserdichte (100% Manifold, nm=0, echte mm) Gehäuse-STLs & OBJs nach cad/v19/ + stl_verification_report.json
#  5) Master-Blend (blender/v19_cases/Slab_V19_Cases.blend, inkl. Dual-SXM2-Innenleben mit schwarzen Kühlern & chromax.black
#     Lüftern sowie animierbarer Retractable-Shield-Klappen für @video-v19!) + 9 gestochen scharfe 2560x1440 Einzelbilder.
#
# Aufruf:
#   & "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" -b --factory-startup -P .\blender\v19_cases\build_v19_cases.py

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
CAD_OUT = os.path.join(SB, "cad", "v19")
PART_OUT = os.path.join(SB, "out", "v19", "parts")
BL_DIR = os.path.join(SB, "blender", "v19_cases")
WALL_IMG_PATH = os.path.join(SB, "blender", "slab_v12_bildschirm.jpg")

os.makedirs(CAD_OUT, exist_ok=True)
os.makedirs(PART_OUT, exist_ok=True)
os.makedirs(BL_DIR, exist_ok=True)

MM = 0.001

# ==============================================================================
# EXAKTE V19 SXM2- & PCB-KOORDINATEN (1:1 verifiziert aus fc-gpu #65 / bbenchoff SXM2toPCIe + Amphenol GS-20-033)
# ==============================================================================
SXM2_SPEC = {
    "source": "bbenchoff/SXM2toPCIe (caliper-verified working PCB) + Amphenol GS-20-033 (fc-gpu #65)",
    "mod_w": 140.0,
    "mod_d": 78.0,
    # Exakte Amphenol ICC MEG-Array 74221-101LF (400-Pin, rot=90° -> 17.34 x 56.80 mm, Abstand A<->B = 65.89 mm!)
    "conn_dx": 32.945,
    "conn_w_x": 17.34,
    "conn_l_y": 56.80,
    # Exakte 8x SXM2-Standoff-/Heatsink-Bohrungen (Ø 4.4 mm, Pad Ø 7.4 mm):
    # 4x Innere (auf Konnektor-X-Achsen, Raster 65.89 x 68.96 mm) + 4x Äußere Ecken (131.00 x 68.06 mm)
    "hs_inner_dx": 32.945,
    "hs_inner_dy": 34.48,
    "hs_outer_dx": 65.50,
    "hs_outer_dy": 34.03,
    # Exakte 2x Alignment-Guide-Bohrungen (KiCad Y -> Blender +Y gespiegelt)
    "align_left": (-61.93, 5.97),
    "align_right": (63.66, 5.97),
    # Exakte M3-Bohrungen der 3 V19 SXM2-Carrier-PCBs (0.00-mm Sync mit @pcb-v100 #73!)
    "single_pcb_m3": [(-76.0, 46.0), (76.0, 46.0), (-76.0, -46.0), (76.0, -46.0)],
    "single_mod_xy": (-3.5, -9.0),
    "dual_pcb_m3":   [(-91.5, 81.5), (91.5, 81.5), (-91.5, -81.5), (91.5, -81.5), (-91.5, 0.0), (91.5, -68.0)],
    "dual_mod_xys":  [(-18.0, 43.0), (-18.0, -43.0)],
    "max_pcb_m3":    [(-88.0, 49.0), (88.0, 49.0), (-88.0, -49.0), (88.0, -49.0)],
    "max_mod_xy":    (-18.0, -8.5),
}

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

log("Starte SlabBoard V19 Premium-CAD- & Einzelbild-Generator in Blender " + bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "SlabBoard_V19_Cases"
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

# ==============================================================================
# 1. ZWEITON-STEALTH-MATERIALIEN V19 (Obsidian-Matt #111215 + Gunmetal-Satin #23262D + Soft-TPU 95A)
# ==============================================================================
def make_mat(name, color, metal=0.0, rough=0.5, spec=0.45, grain=0.0, grain_scale=5200.0, coat=0.0, emis=None, emis_str=0.0):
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
        b.inputs["Coat Roughness"].default_value = 0.20
    if emis is not None:
        b.inputs["Emission Color"].default_value = (*emis, 1.0)
        b.inputs["Emission Strength"].default_value = emis_str
    if grain > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        bp = nt.nodes.new("ShaderNodeBump")
        nz.inputs["Scale"].default_value = grain_scale
        nz.inputs["Detail"].default_value = 3.5
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        bp.inputs["Strength"].default_value = grain
        bp.inputs["Distance"].default_value = 0.00003
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = max(0.06, rough - 0.045)
        mr.inputs["To Max"].default_value = min(0.95, rough + 0.045)
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m

M = {
    # Primärkörper: Tiefmattes Obsidian-Schwarz (#111215, feinperlgestrahltes Eloxal / Vapor-Smoothed MJF PA12)
    "obsidian": make_mat("V19_Obsidian_Matte",    (0.0085, 0.0092, 0.0110), metal=0.14, rough=0.56, spec=0.34, grain=0.30),
    # Hauchdünne, glänzende Mikro-Fase (#3B404B) NUR für messerscharfe 45°-Diamantkanten & Luft-Kästchen-Rahmen
    "gunmetal": make_mat("V19_MicroChamfer_3B404B",(0.044, 0.049,  0.062),  metal=0.88, rough=0.20, spec=0.55),
    # Stealth Ton-in-Ton Satin-Titangrau (#181A1F) für CNC-Spine-Einlage & Connector-Rahmen (kein hellgrauer Blitz!)
    "island":   make_mat("V19_SatinTitan_181A1F", (0.0145, 0.0160, 0.0195), metal=0.30, rough=0.46, spec=0.38, grain=0.20, grain_scale=6400.0),
    # Integrierte bündige, selbst-zurückfahrende Metall-Schutzplatte (dunkles Satin-Titangrau #181A1F, wie aus einem Guss!)
    "shield":   make_mat("V19_Retractable_Shield",(0.0125, 0.0138, 0.0170), metal=0.28, rough=0.48, spec=0.36, grain=0.24, grain_scale=7200.0),
    # Tiefschwarzer Aerospace-PEEK-Isolierkörper & dunkle Titan-Führungsschienen im offenen Connector
    "peek":     make_mat("V19_Aerospace_PEEK",    (0.0040, 0.0042, 0.0050), metal=0.0,  rough=0.48, spec=0.24),
    "rail":     make_mat("V19_DarkTitan_Rail",    (0.022,  0.024,  0.030),  metal=0.78, rough=0.28, spec=0.48),
    # Schattenfugen, Luft-Fallen, schwarz eloxierte Kühler & Noctua chromax.black
    "fuge":     make_mat("V19_ShadowGroove",      (0.0045, 0.0048, 0.0055), metal=0.0,  rough=0.62, spec=0.20),
    "baffle":   make_mat("V19_StealthBaffle",     (0.004,  0.0042, 0.0048), metal=0.15, rough=0.72, spec=0.15),
    "blackfin": make_mat("V19_BlackAnodizedFin",  (0.011,  0.0115, 0.0135), metal=0.88, rough=0.34, spec=0.45),
    "chromax":  make_mat("V19_Noctua_ChromaxBlk", (0.014,  0.0145, 0.016),  metal=0.0,  rough=0.50, spec=0.35),
    "gummi":    make_mat("V19_Rubber_Foot",       (0.008,  0.0082, 0.009),  metal=0.0,  rough=0.88, spec=0.18),
    "port":     make_mat("V19_Port_Recess",       (0.0035, 0.0038, 0.0045), metal=0.0,  rough=0.72, spec=0.18),
    "steel":    make_mat("V19_Port_Gunmetal",     (0.22,   0.23,   0.255),  metal=0.95, rough=0.28, spec=0.52),
    "gold":     make_mat("V19_ENIG_Gold",         (1.00,   0.77,   0.30),   metal=1.0,  rough=0.18, spec=0.60),
    "gravur":   make_mat("V19_Laser_Mark",        (0.26,   0.27,   0.30),   metal=0.45, rough=0.55, spec=0.40),
    "led_warm": make_mat("V19_MicroLED_WarmAmber",(0.15,   0.10,   0.04),   metal=0.0,  rough=0.15, emis=(1.0, 0.76, 0.42), emis_str=5.5),
    "glass":    make_mat("V19_Display_Glass",     (0.0025, 0.0028, 0.0035), metal=0.0,  rough=0.06, spec=0.55),
    "stand":    make_mat("V19_Alu_Stand",         (0.032,  0.035,  0.042),  metal=0.90, rough=0.26, spec=0.52),
    "pcb":      make_mat("V19_PCB_MatteBlack",    (0.006,  0.0065, 0.0075), metal=0.0,  rough=0.28, coat=0.35),
    "sxm":      make_mat("V19_SXM2_DarkGreen",    (0.010,  0.022,  0.016),  metal=0.0,  rough=0.35, coat=0.25),
    "silicon":  make_mat("V19_GV100_Silicon",     (0.14,   0.16,   0.22),   metal=0.88, rough=0.10),
    "hbm":      make_mat("V19_HBM2_Dark",         (0.04,   0.042,  0.05),   metal=0.45, rough=0.25),
    "lcp":      make_mat("V19_Connector_LCP",     (0.016,  0.016,  0.018),  metal=0.0,  rough=0.42),
}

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

def spine_poly(w_tot, h_wing, w_mid, h_mid, k_end=4.5, inset=0.0, cx=0.0, cy=0.0):
    """16-eckige, mathematisch exakt 45°-gefaste CNC-Design-Spine mit zentraler Achteck-Erweiterung."""
    hx = w_tot / 2.0 - inset
    hy = h_wing / 2.0 - inset
    my = h_mid / 2.0 - inset
    k = max(0.4, k_end - inset * 0.5858)
    mx = w_mid / 2.0 - inset * 0.4142
    dy = max(0.5, my - hy)
    pts = [
        (-hx + k, -hy), (-mx - dy, -hy), (-mx, -my), (mx, -my),
        (mx + dy, -hy), (hx - k, -hy), (hx, -hy + k), (hx, hy - k),
        (hx - k, hy), (mx + dy, hy), (mx, my), (-mx, my),
        (-mx - dy, hy), (-hx + k, hy), (-hx, hy - k), (-hx, -hy + k),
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

def add_text_mesh(body, size_mm, loc_mm, parent, rot_deg=(0, 0, 0), spacing=1.55, mat=None):
    cu = bpy.data.curves.new("Txt_" + body[:12], 'FONT')
    cu.body = body
    cu.size = size_mm * MM
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    cu.extrude = 0.035 * MM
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
# 3. V19 PREMIUM-BAUSTEINE: VERDECKTE UNTERSEITEN-SCHRAUBEN, DOPPEL-45°-FASE,
#    SOFT-TPU-KAPPE + GUNMETAL-CONNECTOR-BEZEL, MIKRO-STATUS-LED
# ==============================================================================
EXPORT_PARTS = []

def build_tub_v19(name, w, d, k, z_bot, z_split, wall, floor_t, pcb_bosses, hs_bosses, lid_bosses,
                  boss_z1, ruthex_r, ruthex_d, parent, extra_cuts=None, recess_cuts=None, bottom_cham=0.9):
    """
    V19 Unterteil mit 100% VERDECKTER UNTERSEITEN-VERSCHRAUBUNG:
    - Die 4 Eck-Schrauben (`lid_bosses`) treten von UNTEN durch tiefe Senkkopf-Taschen (`z_bot`) nach oben
      durch die integralen Eck-Gussets in blinde Ruthex-M3-Einsätze im Oberteil -> 0 Schrauben oben sichtbar!
    - Doppelte 45°-Kantenführung unten + Satin-Gunmetal-Eckfasen.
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
        faces[i].material_index = 1  # untere 45°-Fase in Satin-Gunmetal
    for i in range(nside, 2 * nside):
        if (i - nside) % 2 == 1:
            faces[i].material_index = 1  # senkrechte Eckfasen in Satin-Gunmetal
    ob = mk_obj(name, bm, [M["obsidian"], M["gunmetal"]], parent)

    # 1) Innenraum aushöhlen mit integralen Eck-Gussets für die 4 verdeckten Unterseiten-Schrauben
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

    # 2) Innen-Standoffs (PCB + Heatsink)
    if pcb_bosses or hs_bosses:
        bm_u = bmesh.new()
        zf = z_bot + floor_t - 0.4
        for (bx, by) in pcb_bosses + hs_bosses:
            cyl_bm(bm_u, bx, by, zf, boss_z1, 3.8, 24)
        apply_bool(ob, bm_u, 'UNION')

    # 3) Optionale eingelassene Luft-Kästchen-Taschen separat abziehen
    if recess_cuts is not None:
        bm_rec = bmesh.new()
        recess_cuts(bm_rec)
        apply_bool(ob, bm_rec, 'DIFFERENCE')

    # 4) Verdeckte Unterseiten-Senkkopf-Durchgangsbohrungen (einteiliger Loft von UNTEN!) + Ruthex-PCB-Kernlöcher + Schlitze
    bm_cut = bmesh.new()
    for (bx, by) in pcb_bosses + hs_bosses:
        cyl_bm(bm_cut, bx, by, max(z_bot + 1.0, boss_z1 - ruthex_d), boss_z1 + 0.5, ruthex_r, 24)
    for (bx, by) in lid_bosses:
        # Von UNTEN (z_bot) nach OBEN (z_split): versenkter M3-Kopf sitzt unsichtbar im Gummifuß-Ring unten!
        c_hd = circle(3.0, 24, bx, by)
        c_sh = circle(1.65, 24, bx, by)
        cs_z = min(z_bot + 1.8, z_split - 1.0)
        loft_bm(bm_cut, [
            (c_hd, z_bot - 1.0),
            (c_hd, z_bot + 0.35),
            (c_sh, cs_z),
            (c_sh, z_split + 1.0),
        ], 'Z')
    if extra_cuts is not None:
        extra_cuts(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_lid_v19(name, w, d, k, z_split, z_top, cham, wall, roof_t, lid_bosses, parent,
                  extra_cuts=None, recess_cuts=None, top_tray_cut=None, center_island_xy=None):
    """
    V19 Oberteil (100% SCHRAUBENFREIE OBERSEITE!):
    - Doppelstufige 45°-Präzisions-Fase oben (0.35 mm Gunmetal-Akzentstufe + 45°-Diamantfase -> Leica/Apple-Kante!)
    - Blinde Ruthex-M3-Gewindeeinsatz-Bohrungen in den Eck-Gussets von UNTEN (stoppen >= 2.2 mm unter der Deckeloberfläche!)
    - Optional: Zentrierte, scharfkantig-achteckige Tasche (98 x 34 mm, k=8.5 mm) für die integrierte
      Stealth-Connector-Insel mit bündiger, selbst-zurückfahrender Metall-Schutzplatte (0 lose Teile!).
    """
    c1 = 0.35
    c2 = max(0.8, cham - c1)
    bm = bmesh.new()
    rings = [
        (rcham(w, d, k), z_split),
        (rcham(w, d, k), z_top - cham),
        # Stufe 1: feine 45°-Akzentfase
        (rcham(w - 2 * c1, d - 2 * c1, max(0.4, k - c1 * 0.586)), z_top - c2),
        # Stufe 2: minimal abgesetzter Satin-Kragen + Haupt-45°-Diamantfase bis zur makellosen Top-Fläche
        (rcham(w - 2 * (c1 + 0.12), d - 2 * (c1 + 0.12), max(0.4, k - (c1 + 0.12) * 0.586)), z_top - c2 + 0.18),
        (rcham(w - 2 * cham, d - 2 * cham, max(0.4, k - cham * 0.586)), z_top),
    ]
    faces = loft_bm(bm, rings)
    nside = len(rings[0][0])
    for f in faces:
        f.material_index = 0
    # Vertikale Eckfasen in Satin-Gunmetal
    for i in range(nside):
        if i % 2 == 1:
            faces[i].material_index = 1
    # Alle oberen Doppel-Fasenringe in Satin-Gunmetal (nur die oberste Deckfläche bleibt tiefmattes Obsidian!)
    for ring_idx in (1, 2, 3):
        for i in range(ring_idx * nside, (ring_idx + 1) * nside):
            faces[i].material_index = 1
    ob = mk_obj(name, bm, [M["obsidian"], M["gunmetal"]], parent)

    # 1) Innenraum aushöhlen mit integralen Eck-Gussets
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

    # 2) Eingelassene Luft-Kästchen-Taschen separat abziehen
    if recess_cuts is not None:
        bm_rec = bmesh.new()
        recess_cuts(bm_rec)
        apply_bool(ob, bm_rec, 'DIFFERENCE')

    # 3) Obere Slab-Aufnahmestufe separat abziehen
    if top_tray_cut is not None:
        bm_tr = bmesh.new()
        top_tray_cut(bm_tr)
        apply_bool(ob, bm_tr, 'DIFFERENCE')

    # 4) Organisch in den Body eingefräste, stufig 45°-gefaste CNC-Längs-Spine + zentrale Connector-Bucht (#71!)
    if center_island_xy is not None:
        tx, ty, z_surf = center_island_xy
        bm_sp = bmesh.new()
        sp_depth = 1.05
        loft_bm(bm_sp, [
            (spine_poly(180.0, 20.0, 92.0, 34.0, 4.5, inset=sp_depth, cx=tx, cy=ty), z_surf - sp_depth),
            (spine_poly(180.0, 20.0, 92.0, 34.0, 4.5, inset=0.0,      cx=tx, cy=ty), z_surf),
            (spine_poly(180.0, 20.0, 92.0, 34.0, 4.5, inset=0.0,      cx=tx, cy=ty), z_surf + 1.0),
        ], 'Z')
        apply_bool(ob, bm_sp, 'DIFFERENCE')

    # 5) BLINDE Ruthex-M3-Sacklöcher von UNTEN in den 4 Eck-Gussets (durchstoßen NIE die Oberseite!) + Schlitze/Ports/Pass-Through
    bm_cut = bmesh.new()
    top_clearance = 2.2 if top_tray_cut is not None else max(roof_t + 0.6, 2.2)
    blind_top = min(z_split + 6.2, z_top - top_clearance)
    if blind_top > z_split + 1.8:
        for (bx, by) in lid_bosses:
            cyl_bm(bm_cut, bx, by, z_split - 1.0, blind_top, 2.0, 24)  # Ø 4.0 mm Ruthex M3 Sackloch von unten!
    if center_island_xy is not None:
        tx, ty, z_surf = center_island_xy
        # Exaktes zentrales Durchgangsfenster zum PCB-Connector (strikt innerhalb der gefrästen Spine-Bucht -> 0 koplanare Kanten!)
        prism_bm(bm_cut, rcham(72.0, 14.0, 3.0, tx, ty), z_surf - roof_t - 2.0, z_surf - 0.65, 'Z')
    if extra_cuts is not None:
        extra_cuts(bm_cut)
    apply_bool(ob, bm_cut, 'DIFFERENCE')
    return ob

def build_center_connector_island_v19(prefix, parent, cx, cy, z_surf, shield_mode="flush"):
    """
    Fabians V19 High-End-Industriedesign-Schliff (#71):
    - Organisch in die CNC-gefräste Längs-Spine (180 x 20/34 mm, 1.05 mm tief mit 45°-Schrägen) eingebettet!
    - Stealth Ton-in-Ton: edles dunkles Satin-Titangrau (#181A1F) mit hauchdünner, glänzender Mikro-Fase (#3B404B)
      — verschmilzt im geschlossenen Zustand wie aus einem Guss mit dem Obsidian-Body (#111215)!
    - Offener Connector (shield_mode='retracted'): Aerospace-/Workstation-Präzision mit tiefschwarzem PEEK-Körper,
      gefasten dunklen Titan-Führungsschienen links/rechts, symmetrischem 80-Pin-Gold-SEARAY + balanciertem
      48-V-mPOWER-Block mit CNC-Titan-Trennsteg und dezentem Mikro-Laser-Symbol!
    """
    sp_d = 1.05
    ISL = make_empty(prefix + "_CenterIsland_Grp", (cx, cy, z_surf - sp_d), parent)

    # 1) Hauchdünne, präzise 45°-Mikro-Lichtfase (#3B404B) entlang der CNC-gefrästen Längs-Spine-Kante
    bm_sp_rim = bmesh.new()
    frame_bm(
        bm_sp_rim,
        spine_poly(180.0, 20.0, 92.0, 34.0, 4.5, inset=0.0),
        spine_poly(180.0, 20.0, 92.0, 34.0, 4.5, inset=0.42),
        sp_d - 0.22, sp_d + 0.02, 'Z'
    )
    mk_obj(prefix + "_Spine_MicroChamfer", bm_sp_rim, M["gunmetal"], ISL)

    # Dezente CNC-gefräste Längs-Stealth-Flügel links & rechts im Spine-Bett (organischer Übergang in den Body!)
    bm_wing = bmesh.new()
    for sx in (-1, 1):
        xa, xb = min(sx * 48.0, sx * 85.0), max(sx * 48.0, sx * 85.0)
        xc, xd = min(sx * 52.0, sx * 82.0), max(sx * 52.0, sx * 82.0)
        box_bm(bm_wing, xa, xb, -0.45, 0.45, -0.02, 0.12)
        box_bm(bm_wing, xc, xd, -5.8, -5.2, -0.02, 0.08)
        box_bm(bm_wing, xc, xd,  5.2,  5.8, -0.02, 0.08)
    mk_obj(prefix + "_Spine_MilledLines", bm_wing, M["fuge"], ISL)

    # 2) Zentraler Stealth-Titangrau-Connector-Rahmen (#181A1F, bündig im Spine-Bett z = 0..+0.42 mm!)
    bm_bz = bmesh.new()
    frame_bm(bm_bz, rcham(94.0, 30.8, 7.6), rcham(78.0, 16.4, 3.8), -0.35, 0.28, 'Z')
    frame_bm(bm_bz, rcham(94.0, 30.8, 7.6), rcham(79.4, 17.8, 4.1),  0.28, 0.44, 'Z')
    frame_bm(bm_bz, rcham(94.0, 30.8, 7.6), rcham(86.0, 28.4, 6.2), -1.65, -0.35, 'Z')
    mk_obj(prefix + "_Octagon_TitanFrame", bm_bz, M["island"], ISL)

    # Hauchdünne, messerscharfe 45°-Mikro-Fase (#3B404B) an der inneren & äußeren Rahmenkante
    bm_rim = bmesh.new()
    frame_bm(bm_rim, rcham(79.9, 18.3, 4.25), rcham(79.2, 17.6, 4.05), 0.36, 0.455, 'Z')
    frame_bm(bm_rim, rcham(94.1, 30.9, 7.62), rcham(93.4, 30.2, 7.42), 0.36, 0.455, 'Z')
    mk_obj(prefix + "_Octagon_MicroChamferRim", bm_rim, M["gunmetal"], ISL)

    # 3) Aerospace-/Workstation-Connector-Bucht: Tiefschwarzer PEEK-Körper + gefaste dunkle Titan-Führungsschienen!
    bm_well = bmesh.new()
    prism_bm(bm_well, rcham(78.4, 16.8, 3.8), -1.90, -1.35, 'Z')
    mk_obj(prefix + "_PEEK_Floor", bm_well, M["peek"], ISL)

    # Gefaste dunkle Titan-Führungsschienen links & rechts (Blind-Mate-Zentrierung!)
    bm_rail = bmesh.new()
    for sx in (-1, 1):
        box_bm(bm_rail, sx * 34.5 - 2.6, sx * 34.5 + 2.6, -5.8, 5.8, -1.38, -0.45)
        # Präzisions-Führungsbuchse an beiden Enden
        frame_bm(bm_rail, circle(2.0, 20, sx * 34.5, 0.0), circle(1.15, 20, sx * 34.5, 0.0), -0.45, -0.25, 'Z')
    # Symmetrischer CNC-Titan-Trennsteg zwischen Datenblock (80P SEARAY) und 48V-Power-Block (>11.7 mm Isolation!)
    box_bm(bm_rail, 8.2, 12.2, -5.2, 5.2, -1.38, -0.40)
    mk_obj(prefix + "_Titan_GuideRails", bm_rail, M["rail"], ISL)

    # Tiefschwarze PEEK-Isolierblöcke (symmetrisch von x = -30.5 bis +30.5 mm balanciert!)
    bm_peek = bmesh.new()
    # Linker Block: Samtec SEARAY 80P (x = -30.5 .. +5.5)
    box_bm(bm_peek, -30.5,  5.5, -5.0, 5.0, -1.38, -0.58)
    frame_bm(bm_peek, rcham(36.0, 10.0, 1.0, -12.5, 0.0), rcham(32.4, 7.0, 0.6, -12.5, 0.0), -0.58, -0.32, 'Z')
    # Rechter Block: 48V mPOWER Dual-Blade (symmetrisch balanciert x = +15.0 .. +30.5)
    box_bm(bm_peek,  15.0, 30.5, -5.0, 5.0, -1.38, -0.58)
    frame_bm(bm_peek, rcham(15.5, 10.0, 1.0,  22.75, 0.0), rcham(12.2, 7.0, 0.6, 22.75, 0.0), -0.58, -0.32, 'Z')
    mk_obj(prefix + "_PEEK_Shrouds", bm_peek, M["peek"], ISL)

    # Vergoldete Präzisions-Kontakte: 4x20 Samtec SEARAY + 2x schwere 48V-Hochstrom-Blades + 2x Ground-Sense-Pads
    bm_g = bmesh.new()
    for col in range(20):
        px = -12.5 + (col - 9.5) * 1.45
        for row in range(4):
            py = (row - 1.5) * 1.35
            box_bm(bm_g, px - 0.30, px + 0.30, py - 0.28, py + 0.28, -0.60, -0.38)
    # 2x kräftige vergoldete 48V/18A mPOWER-Blades + 2x flache Sense-Kontakte symmetrisch daneben
    for bi in (-1, 1):
        box_bm(bm_g, 22.75 + bi * 2.2 - 0.72, 22.75 + bi * 2.2 + 0.72, -2.5, 2.5, -0.60, -0.34)
    for bi in (-1, 1):
        box_bm(bm_g, 22.75 + bi * 4.7 - 0.35, 22.75 + bi * 4.7 + 0.35, -1.5, 1.5, -0.60, -0.38)
    mk_obj(prefix + "_SlabLink_GoldContacts", bm_g, M["gold"], ISL)

    # Dezentes Mikro-Laser-Symbol auf dem zentralen Titan-Trennsteg (sichtbar bei offenem Connector)
    add_text_mesh("48V", 1.35, (10.2, 0.0, -0.39), ISL, rot_deg=(0, 0, 90), spacing=1.2, mat=M["gravur"])

    # 4) Integrierte, bündige, selbst-zurückfahrende Twin-Leaf-Metall-Schutzplatte (#181A1F Ton-in-Ton!)
    SHIELD_GRP = make_empty(prefix + "_RetractableShield_Grp", (0, 0, 0), ISL)
    pts_front = [(-38.7 + 3.7, -7.95), (38.7 - 3.7, -7.95), (38.7, -7.95 + 3.7), (38.7, -0.14), (-38.7, -0.14), (-38.7, -7.95 + 3.7)]
    pts_rear  = [(-38.7, 0.14), (38.7, 0.14), (38.7, 7.95 - 3.7), (38.7 - 3.7, 7.95), (-38.7 + 3.7, 7.95), (-38.7, 7.95 - 3.7)]

    bm_sf = bmesh.new()
    prism_bm(bm_sf, pts_front, -0.22, 0.40, 'Z')
    leaf_f = mk_obj(prefix + "_ShieldLeaf_Front", bm_sf, M["shield"], SHIELD_GRP)

    bm_sr = bmesh.new()
    prism_bm(bm_sr, pts_rear, -0.22, 0.40, 'Z')
    leaf_r = mk_obj(prefix + "_ShieldLeaf_Rear", bm_sr, M["shield"], SHIELD_GRP)

    # Dezente dunkle Mikro-Gravur auf der bündigen Metall-Schutzplatte (sehr leiser Luxus-Kontrast!)
    add_text_mesh("SLABLINK", 1.65, (0.0, -3.9, 0.415), leaf_f, rot_deg=(0, 0, 0), spacing=1.9, mat=M["gunmetal"])

    if shield_mode == "retracted":
        # Kollisionsfrei -0.78 mm nach unten & +-8.4 mm unter die Titan-Rahmenflügel eingefahren!
        leaf_f.location = (0.0, -8.4 * MM, -0.78 * MM)
        leaf_r.location = (0.0,  8.4 * MM, -0.78 * MM)
    return ISL

def build_micro_led(prefix, parent, x, y, z, w=4.0, h=0.6):
    """Ultrafeiner architektonischer Mikro-Status-LED-Lichtschlitz (4.0 x 0.6 mm, sanftes Warmweiß/Bernstein)."""
    bm_fr = bmesh.new()
    prism_bm(bm_fr, rround(w + 0.7, h + 0.5, 0.3, 4), y - 0.04, y + 0.4, 'Y', (x, 0, z))
    mk_obj(prefix + "_LED_Frame", bm_fr, M["fuge"], parent)
    bm_l = bmesh.new()
    prism_bm(bm_l, rround(w, h, 0.25, 4), y - 0.06, y + 0.25, 'Y', (x, 0, z))
    mk_obj(prefix + "_LED_Slit", bm_l, M["led_warm"], parent)

def build_airbox_gunmetal_trim(prefix, parent, axis, face_pos, u_center, v_center, w_box, h_box, depth_dir):
    """Feiner satin-gunmetal Rahmen im eingelassenen Luft-Kästchen für markante Zweiton-Präzision."""
    bm = bmesh.new()
    outer = rround(w_box + 0.2, h_box + 0.2, 1.3, 4, u_center, v_center)
    inner = rround(w_box - 1.4, h_box - 1.4, 0.7, 4, u_center, v_center)
    a0 = face_pos
    a1 = face_pos + depth_dir * 0.95
    frame_bm(bm, outer, inner, min(a0, a1), max(a0, a1), axis)
    mk_obj(prefix + "_AirboxTrim", bm, M["gunmetal"], parent)

def build_port_inserts(prefix, spec, face_y, inward, zc, parent):
    bm_d = bmesh.new()
    bm_s = bmesh.new()
    for kind, x, w_, h_, r_ in spec:
        yb = face_y + inward * 2.4
        if kind == "btn":
            bm_b = bmesh.new()
            prism_bm(bm_b, circle(w_ / 2.0 - 0.25, 28), face_y + inward * 0.12, face_y + inward * 2.2, 'Y', (x, 0, zc))
            mk_obj(prefix + "_PowerBtn", bm_b, M["obsidian"], parent)
            bm_r = bmesh.new()
            frame_bm(bm_r, circle(w_ / 2.0 - 0.04, 28), circle(w_ / 2.0 - 0.24, 28), face_y + inward * 0.05, face_y + inward * 0.6, 'Y', (x, 0, zc))
            mk_obj(prefix + "_PowerRing", bm_r, M["gunmetal"], parent)
            prism_bm(bm_d, circle(w_ / 2.0 - 0.05, 28), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            continue
        if kind == "rund":
            prism_bm(bm_d, circle(w_ / 2.0 - 0.08, 24), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            frame_bm(bm_s, circle(w_ / 2.0 - 0.08, 24), circle(w_ / 2.0 - 0.52, 24), face_y + inward * 0.5, yb, 'Y', (x, 0, zc))
            continue
        prism_bm(bm_d, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
        frame_bm(bm_s, rround(w_ - 0.12, h_ - 0.12, max(0.15, r_), 4),
                 rround(w_ - 0.68, h_ - 0.68, max(0.1, r_ - 0.22), 4), face_y + inward * 0.45, yb, 'Y', (x, 0, zc))
        if kind in ("usba", "usbc", "hdmi"):
            tw, th = (w_ - 3.2, 0.9) if kind != "usbc" else (w_ - 3.2, 0.65)
            prism_bm(bm_d, rround(tw, th, 0.15, 2), face_y + inward * 0.85, yb, 'Y', (x, 0, zc + (0.7 if kind == "usba" else 0.0)))
    mk_obj(prefix + "_Ports_Dark", bm_d, M["port"], parent)
    if len(bm_s.verts) > 0:
        mk_obj(prefix + "_Ports_Bezel", bm_s, M["steel"], parent)
    else:
        bm_s.free()

def build_stealth_feet(prefix, parent, coords, h=2.0):
    bm = bmesh.new()
    for (fx, fy, fw, fd) in coords:
        prism_bm(bm, rround(fw, fd, min(fw, fd) * 0.38, 6, fx, fy), -h, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm, M["gummi"], parent)

# ==============================================================================
# 4. GERÄT 1: SLAB V19 (206 x 125 x 22 mm — 0 Schrauben oben, mittige Achteck-Insel + Retractable Shield)
# ==============================================================================
def build_slab_v19(parent_set, register_export=False, prefix="SlabV19",
                   with_feet=True, shield_mode="flush", with_led=True):
    W, D, K, H = 206.0, 125.0, 4.0, 22.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 3.05
    CHAM = 2.1

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-86.0, 48.0), (46.0, 48.0), (-86.0, -48.0), (46.0, -48.0)]
    LID_M3 = [(-95.5, 55.0), (95.5, 55.0), (-95.5, -55.0), (95.5, -55.0)]
    SL_X, SL_Y = 0.0, 0.0  # Harmonisch MITTIG entlang der Symmetrieachse (#67)!

    def base_cuts(bm):
        for i in range(10):
            vx = 59.0 + i * 3.9
            prism_bm(bm, rround(1.9, 96.0, 0.85, 4, vx, 0.0), -1.0, FLOOR_T + 2.0, 'Z')
        # Zentrierte Boden-Öffnung für Blind-Mate SlabLink (SEARAY 80P + 48V mPOWER, 0,00-mm fluchtend!)
        prism_bm(bm, rcham(66.0, 14.0, 3.0, SL_X, SL_Y), -1.0, FLOOR_T + 2.0, 'Z')

    base = build_tub_v19(
        "Slab_V19_Bodenplatte", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 3.8, 1.6, 2.2, G, extra_cuts=base_cuts, bottom_cham=0.7
    )

    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.5, D - 1.5, K - 0.45), 1.0, 4.05, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)

    FRONT = [("btn", -87.0, 6.4, 6.4, 0), ("usbc", -75.5, 9.2, 3.6, 1.5),
             ("rund", -63.5, 6.2, 6.2, 0), ("usba", -48.5, 13.4, 6.0, 0.5)]
    REAR = [("usba", -79.5, 13.4, 6.0, 0.5), ("usba", -63.8, 13.4, 6.0, 0.5),
            ("usba", -48.1, 13.4, 6.0, 0.5), ("usbc", -30.0, 9.2, 3.6, 1.5),
            ("hdmi", 3.0, 15.6, 6.4, 0.7), ("rj45", 24.0, 16.6, 13.0, 0.6),
            ("ocu", 43.0, 12.6, 6.8, 0.7)]
    ZC = 12.2

    def lid_recess(bm):
        prism_bm(bm, rround(96.0, 12.4, 1.2, 4), W / 2.0 - 0.9, W / 2.0 + 1.5, 'X', (0, 0.0, 12.6))

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in FRONT:
            shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, -D / 2.0 - 2.0, -D / 2.0 + WALL + 3.5, 'Y', (px, 0, ZC))
        for kind, px, pw, ph, pr in REAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, D / 2.0 - WALL - 3.5, D / 2.0 + 2.0, 'Y', (px, 0, ZC))
        # Feinere V19 Mikro-Lamellen (26 Schlitze à 1.7 mm, Steg 1.8 mm) im rechten Luft-Kästchen
        for i in range(26):
            vy = -43.75 + i * 3.5
            prism_bm(bm, rround(1.7, 9.8, 0.75, 4), W / 2.0 - WALL - 2.0, W / 2.0 + 1.0, 'X', (0, vy, 12.6))

    lid = build_lid_v19(
        "Slab_V19_Deckel", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess, center_island_xy=(SL_X, SL_Y, H)
    )

    build_port_inserts(prefix + "_Front", FRONT, -D / 2.0, 1, ZC, G)
    build_port_inserts(prefix + "_Rear", REAR, D / 2.0, -1, ZC, G)
    build_airbox_gunmetal_trim(prefix + "_Right", G, 'X', W / 2.0, 0.0, 12.6, 96.0, 12.4, -1)

    bm_fin = bmesh.new()
    box_bm(bm_fin, W / 2.0 - 5.2, W / 2.0 - 4.4, -47.0, 47.0, 6.2, 18.8)
    mk_obj(prefix + "_StealthBaffle", bm_fin, M["baffle"], G)
    bm_bf = bmesh.new()
    for i in range(26):
        vy = -43.75 + i * 3.5
        box_bm(bm_bf, W / 2.0 - 4.4, W / 2.0 - 2.9, vy - 0.18, vy + 0.18, 6.6, 18.4)
    mk_obj(prefix + "_BlackAnodizedFins", bm_bf, M["blackfin"], G)

    # Zentrierte scharfkantig-achteckige Stealth-Connector-Insel + integrierte bündige Metall-Schutzplatte
    build_center_connector_island_v19(prefix, G, SL_X, SL_Y, H, shield_mode=shield_mode)
    if with_led:
        build_micro_led(prefix, G, 0.0, -D / 2.0, 12.2, w=4.4, h=0.6)
    add_text_mesh("SLAB", 5.8, (0.0, -40.5, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.85)

    if with_feet:
        # 4 bündige Gummifuß-Ringe exakt über den verdeckten Unterseiten-M3-Schrauben (95.5, 55.0)
        build_stealth_feet(prefix, G, [(-95.5, -55.0, 11.5, 11.5), (95.5, -55.0, 11.5, 11.5),
                                       (-95.5,  55.0, 11.5, 11.5), (95.5,  55.0, 11.5, 11.5)], h=2.0)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_V19_Bodenplatte.stl", base, {"case": "Slab V19 (Bodenplatte, verdeckte M3-Unterseiten-Senkungen, mittiger SlabLink)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": FLOOR_T}),
            ("Slab_V19_Deckel.stl", lid, {"case": "Slab V19 (Schraubenfreier Deckel, Doppel-45°-Fase, mittige Achteck-Connector-Insel)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 5. GERÄT 2: SLAB MINI V19 (128 x 125 x 32 mm, ASRock 4X4 — 0 Schrauben oben)
# ==============================================================================
def build_slab_mini_v19(parent_set, register_export=False, prefix="SlabMiniV19"):
    W, D, K, H = 128.0, 125.0, 4.0, 32.0
    Z_SPLIT = 4.0
    WALL = 2.5
    FLOOR_T = 2.2
    ROOF_T = 2.5
    CHAM = 2.1

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-50.0, 50.0), (50.0, 50.0), (-50.0, -50.0), (50.0, -50.0)]
    LID_M3 = [(-56.5, 55.0), (56.5, 55.0), (-56.5, -55.0), (56.5, -55.0)]

    def base_cuts(bm):
        for i in range(6):
            vx = 14.0 + i * 7.0
            prism_bm(bm, rround(3.0, 84.0, 1.2, 4, vx, 0.0), -1.0, FLOOR_T + 2.0, 'Z')
        prism_bm(bm, rround(32.0, 10.0, 1.5, 6, -24.0, 38.0), -1.0, FLOOR_T + 2.0, 'Z')

    base = build_tub_v19(
        "Slab_Mini_V19_Bodenplatte", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 3.8, 1.6, 2.2, G, extra_cuts=base_cuts, bottom_cham=0.7
    )

    bm_fg = bmesh.new()
    prism_bm(bm_fg, rcham(W - 1.5, D - 1.5, K - 0.45), 1.0, 4.05, 'Z')
    mk_obj(prefix + "_ShadowBand", bm_fg, M["fuge"], G)

    MFRONT = [("btn", -47.0, 6.4, 6.4, 0), ("usbc", -34.0, 9.2, 3.6, 1.5), ("usbc", -20.0, 9.2, 3.6, 1.5)]
    MREAR = [("rund", -46.0, 8.0, 8.0, 0), ("hdmi", -30.0, 15.6, 6.4, 0.7), ("hdmi", -11.0, 15.6, 6.4, 0.7),
             ("usba", 8.0, 13.4, 6.0, 0.5), ("rj45", 28.0, 16.6, 13.4, 0.6)]
    ZC = 15.5

    def lid_recess(bm):
        prism_bm(bm, rround(60.0, 76.0, 1.6, 4, 24.0, 6.0), H - 0.9, H + 1.5, 'Z')
        prism_bm(bm, rround(78.0, 14.0, 1.2, 4), W / 2.0 - 0.9, W / 2.0 + 1.5, 'X', (0, 0.0, 17.5))

    def lid_cuts(bm):
        for kind, px, pw, ph, pr in MFRONT:
            shp = circle(pw / 2.0, 24) if kind in ("btn", "rund") else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, -D / 2.0 - 2.0, -D / 2.0 + WALL + 2.0, 'Y', (px, 0, ZC))
        for kind, px, pw, ph, pr in MREAR:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, D / 2.0 - WALL - 2.0, D / 2.0 + 2.0, 'Y', (px, 0, ZC))
        # Feinere 15 Mikro-Lamellen oben + 21 Mikro-Lamellen rechts
        for i in range(15):
            vx = -1.2 + i * 3.6
            prism_bm(bm, rround(1.7, 68.0, 0.75, 4, vx, 6.0), H - ROOF_T - 2.0, H + 1.0, 'Z')
        for i in range(21):
            vy = -35.0 + i * 3.5
            prism_bm(bm, rround(1.7, 11.2, 0.75, 4), W / 2.0 - WALL - 2.0, W / 2.0 + 1.0, 'X', (0, vy, 17.5))

    lid = build_lid_v19(
        "Slab_Mini_V19_Deckel", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess
    )

    build_port_inserts(prefix + "_Front", MFRONT, -D / 2.0, 1, ZC, G)
    build_port_inserts(prefix + "_Rear", MREAR, D / 2.0, -1, ZC, G)
    build_airbox_gunmetal_trim(prefix + "_Top", G, 'Z', H, 24.0, 6.0, 60.0, 76.0, -1)
    build_airbox_gunmetal_trim(prefix + "_Side", G, 'X', W / 2.0, 0.0, 17.5, 78.0, 14.0, -1)

    bm_b = bmesh.new()
    box_bm(bm_b, -4.0, 54.0, -32.0, 44.0, H - 4.4, H - 3.4)
    box_bm(bm_b, W / 2.0 - 4.8, W / 2.0 - 3.6, -39.0, 39.0, 10.5, 24.5)
    mk_obj(prefix + "_StealthBaffle", bm_b, M["baffle"], G)

    build_micro_led(prefix, G, 0.0, -D / 2.0, 15.5, w=4.0, h=0.6)
    add_text_mesh("MINI", 5.2, (28.0, -45.0, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.65)
    add_text_mesh("ASROCK 4X4", 2.2, (-26.0, -45.5, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.35)
    build_stealth_feet(prefix, G, [(-46.0, -48.0, 12.0, 12.0), (46.0, -48.0, 12.0, 12.0),
                                   (-26.0, 48.0, 44.0, 8.5), (46.0, 48.0, 12.0, 12.0)], h=2.0)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_Mini_V19_Bodenplatte.stl", base, {"case": "Slab Mini V19 ASRock (Bodenplatte, verdeckte M3)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": FLOOR_T}),
            ("Slab_Mini_V19_Deckel.stl", lid, {"case": "Slab Mini V19 ASRock (Schraubenfreier Deckel, Mikro-Luft-Kaestchen)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 6. GERÄT 3: SLABDOCK V19 (218 x 137 x 16 mm — 0 Schrauben oben, mittige Achteck-Connector-Insel)
# ==============================================================================
def build_slabdock_v19(parent_set, register_export=False, prefix="SlabDockV19", shield_mode="flush"):
    DW, DD, DK, DH = 218.0, 137.0, 6.0, 16.0
    Z_SPLIT = 9.5
    WALL = 3.0
    FLOOR_T = 2.2
    ROOF_T = 3.4
    CHAM = 1.8

    G = make_empty(prefix + "_Root", (0, 0, 0), None)
    PCB_M3 = [(-96.0, 56.0), (96.0, 56.0), (-96.0, -56.0), (96.0, -56.0)]
    LID_M3 = [(-101.0, 60.5), (101.0, 60.5), (-101.0, -60.5), (101.0, -60.5)]
    DPORTS = [("usbc", -70.0, 9.2, 3.6, 1.5), ("rund", -55.0, 7.2, 7.2, 0), ("hdmi", -35.0, 15.6, 6.4, 0.7),
              ("usbc", -14.0, 9.2, 3.6, 1.5), ("usba", 14.0, 13.4, 6.0, 0.5), ("usba", 34.0, 13.4, 6.0, 0.5)]

    def tub_recess(bm):
        prism_bm(bm, rround(78.0, 6.4, 1.0, 4), -DW / 2.0 - 1.5, -DW / 2.0 + 0.85, 'X', (0, 0.0, 6.2))

    def tub_cuts(bm):
        for kind, px, pw, ph, pr in DPORTS:
            shp = circle(pw / 2.0, 24) if kind == "rund" else rround(pw, ph, pr, 4)
            prism_bm(bm, shp, DD / 2.0 - WALL - 2.0, DD / 2.0 + 2.0, 'Y', (px, 0, 6.2))
        for i in range(21):
            vy = -35.0 + i * 3.5
            prism_bm(bm, rround(1.6, 4.4, 0.75, 4), -DW / 2.0 - 2.0, -DW / 2.0 + WALL + 2.0, 'X', (0, vy, 6.2))

    tub = build_tub_v19(
        "SlabDock_V19_Unterteil", DW, DD, DK, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, [], LID_M3, 5.0, 2.0, 4.2, G, extra_cuts=tub_cuts, recess_cuts=tub_recess, bottom_cham=0.8
    )

    def dock_tray(bm):
        prism_bm(bm, rcham(206.6, 125.6, 4.2), DH - 0.5, DH + 1.0, 'Z')

    lid = build_lid_v19(
        "SlabDock_V19_Oberteil", DW, DD, DK, Z_SPLIT, DH, CHAM, WALL, ROOF_T, LID_M3, G,
        top_tray_cut=dock_tray, center_island_xy=(0.0, 0.0, DH - 0.5)
    )

    bm_g = bmesh.new()
    prism_bm(bm_g, rcham(DW - 10.0, DD - 10.0, DK - 2.5), -0.9, 0.05, 'Z')
    mk_obj(prefix + "_RubberBase", bm_g, M["gummi"], G)
    bm_bf = bmesh.new()
    box_bm(bm_bf, -DW / 2.0 + 3.4, -DW / 2.0 + 4.2, -39.0, 39.0, 3.2, 9.8)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    build_airbox_gunmetal_trim(prefix + "_Left", G, 'X', -DW / 2.0, 0.0, 6.2, 78.0, 6.4, 1)
    build_port_inserts(prefix + "_Rear", DPORTS, DD / 2.0, -1, 6.2, G)
    build_center_connector_island_v19(prefix, G, 0.0, 0.0, DH - 0.5, shield_mode=shield_mode)
    build_micro_led(prefix, G, -24.0, -DD / 2.0, DH * 0.48, w=4.4, h=0.6)
    add_text_mesh("SLAB DOCK", 2.8, (6.0, -DD / 2.0 - 0.03, DH * 0.48), G, rot_deg=(90, 0, 0), spacing=1.7)

    if register_export:
        EXPORT_PARTS.extend([
            ("SlabDock_V19_Unterteil.stl", tub, {"case": "SlabDock V19 Tisch-Dock (Unterteil, verdeckte M3)", "outer_dims_mm": [DW, DD, Z_SPLIT], "min_wall_mm": WALL}),
            ("SlabDock_V19_Oberteil.stl", lid, {"case": "SlabDock V19 Tisch-Dock (Schraubenfreies Oberdeck + mittige Achteck-Insel)", "outer_dims_mm": [DW, DD, DH - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

# ==============================================================================
# 7. GERÄT 4: SLAB MAX V19 (206 x 125 x 54 mm) FLACH & BÜNDIG AUF SLAB V19
# ==============================================================================
def build_slab_max_module_v19(parent_set, register_export=False, prefix="SlabMaxV19"):
    W, D, K, H = 206.0, 125.0, 4.0, 54.0
    Z_SPLIT = 26.0
    WALL = 2.8
    FLOOR_T = 2.5
    ROOF_T = 3.2
    CHAM = 2.1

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
        prism_bm(bm, rcham(66.0, 14.0, 3.0, 0.0, 0.0), -1.0, FLOOR_T + 2.0, 'Z')

    tub = build_tub_v19(
        "Slab_Max_V19_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, HS_M3, LID_M3, 6.0, 2.0, 4.5, G, extra_cuts=max_tub_cuts, recess_cuts=max_tub_recess, bottom_cham=0.7
    )

    def max_lid_recess(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - 0.95), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - 0.95), sy * (D / 2.0 + 1.5))
            prism_bm(bm, rround(168.0, 19.2, 1.3, 4), y0, y1, 'Y', (0.0, 0, 38.5))

    def max_lid_cuts(bm):
        for sy in (-1, 1):
            y0, y1 = min(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5)), max(sy * (D / 2.0 - WALL - 2.0), sy * (D / 2.0 + 1.5))
            for i in range(42):
                vx = -75.85 + i * 3.7
                prism_bm(bm, rround(1.75, 15.8, 0.8, 4), y0, y1, 'Y', (vx, 0, 38.5))

    lid = build_lid_v19(
        "Slab_Max_V19_Oberteil", W, D, K, Z_SPLIT, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=max_lid_cuts, recess_cuts=max_lid_recess, center_island_xy=(0.0, 0.0, H)
    )

    for sy, ddir in ((-1, 1), (1, -1)):
        build_airbox_gunmetal_trim(f"{prefix}_T{sy}", G, 'Y', sy * D / 2.0, 0.0, 15.5, 168.0, 17.2, ddir)
        build_airbox_gunmetal_trim(f"{prefix}_L{sy}", G, 'Y', sy * D / 2.0, 0.0, 38.5, 168.0, 19.2, ddir)

    bm_bf = bmesh.new()
    box_bm(bm_bf, -85.0, 85.0, -D / 2.0 + 4.5, -D / 2.0 + 5.6, 5.0, H - 5.0)
    box_bm(bm_bf, -85.0, 85.0, D / 2.0 - 5.6, D / 2.0 - 4.5, 5.0, H - 5.0)
    mk_obj(prefix + "_StealthBaffle", bm_bf, M["baffle"], G)

    build_center_connector_island_v19(prefix, G, 0.0, 0.0, H, shield_mode="flush")
    build_micro_led(prefix, G, 0.0, -D / 2.0, Z_SPLIT + 0.4, w=4.4, h=0.6)
    add_text_mesh("SLAB MAX", 5.6, (0.0, -40.5, H + 0.02), G, rot_deg=(0, 0, 0), spacing=1.8)

    if register_export:
        EXPORT_PARTS.extend([
            ("Slab_Max_V19_Unterteil.stl", tub, {"case": "Slab Max V19 GPU-Modul (Unterteil, 0.00-mm Sync SlabMax_V100_SXM2)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": WALL}),
            ("Slab_Max_V19_Oberteil.stl", lid, {"case": "Slab Max V19 GPU-Modul (Schraubenfreier Deckel, mittige Achteck-Insel)", "outer_dims_mm": [W, D, H - Z_SPLIT], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G

def build_slab_max_stack_v19(parent_set, register_export=False, prefix="SlabMaxStackV19"):
    R = make_empty(prefix + "_Root", (0, 0, 0), None)
    build_slab_v19(R, register_export=False, prefix=prefix + "_Slab", with_feet=True, shield_mode="flush", with_led=True)
    bm_mf = bmesh.new()
    prism_bm(bm_mf, rcham(206.0 - 1.6, 125.0 - 1.6, 3.4), 21.9, 24.6, 'Z')
    mk_obj(prefix + "_Mittelfuge", bm_mf, M["fuge"], R)
    s_top = build_slab_max_module_v19(R, register_export=register_export, prefix=prefix + "_Max")
    s_top.location.z = 24.5 * MM
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 8. GERÄT 5 & 6: GPU-DOCK SINGLE & DUAL V19 MIT SLAB OBEN DRAUF + DUAL-SXM2-INNENLEBEN
# ==============================================================================
def build_dual_sxm2_internals_v19(parent_root):
    """
    Detailliertes Stealth-Innenleben für @video-v19 Explosion:
    - Schwarzes 6L-PCB (195 x 175 mm) mit exakten REALEN V100-SXM2-Konnektoren (Amphenol 74221-101LF,
      17.34 x 56.80 mm bei rot=90°, Mittenabstand 65.89 mm = +-32.95 mm, 8x Standoff-Bolzen, 2x Alignment-Pins!)
    - 2x reine NVIDIA Tesla V100 SXM2 Module (140 x 78 mm), GV100 Silicon + 4x HBM2
    - 2x schwarz eloxierte 1U Vapor-Chamber-Kühlkörper (0 Kupfer, 0 braun!)
    - 3x schwarze Noctua chromax.black (60x60x15 mm) vor dem PCB (kollisionsfrei bei y = -103..-88 mm!)
    """
    I = make_empty("V19_Dual_SXM2_Internals", (0, 0, 0), parent_root)
    z_pcb = 8.0
    bm_p = bmesh.new()
    box_bm(bm_p, -97.5, 97.5, -87.5, 87.5, z_pcb, z_pcb + 1.6)
    mk_obj("V19_Dual_PCB_195x175", bm_p, M["pcb"], I)

    cdx = SXM2_SPEC["conn_dx"]       # 32.95 mm -> 65.89 mm Mittenabstand!
    chw = SXM2_SPEC["conn_w_x"] / 2.0  # 8.67 mm (17.34 mm breit in X)
    chl = SXM2_SPEC["conn_l_y"] / 2.0  # 28.40 mm (56.80 mm lang in Y)

    for idx, (mx, my) in enumerate(SXM2_SPEC["dual_mod_xys"]):
        # Exakte Amphenol ICC MEG-Array 74221-101LF (400-Pin, rot=90°, +-32.95 mm!)
        bm_c = bmesh.new()
        bm_cg = bmesh.new()
        for dx in (-cdx, cdx):
            box_bm(bm_c, mx + dx - chw, mx + dx + chw, my - chl, my + chl, z_pcb + 1.6, z_pcb + 5.6)
            # Feine vergoldete MEG-Array-Kontaktflächen oben im Konnektor
            box_bm(bm_cg, mx + dx - 5.715, mx + dx + 5.715, my - 24.765, my + 24.765, z_pcb + 5.45, z_pcb + 5.68)
        mk_obj(f"V19_Dual_GPU{idx}_MEGArray_74221_90deg", bm_c, M["lcp"], I)
        mk_obj(f"V19_Dual_GPU{idx}_MEGArray_GoldPads", bm_cg, M["gold"], I)

        # 8x reale SXM2-Standoff-Hülsen (4x innen +-32.95/+-34.48 + 4x außen +-65.50/+-34.03) + 2x Alignment-Pins
        bm_st = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl_bm(bm_st, mx + sx * SXM2_SPEC["hs_inner_dx"], my + sy * SXM2_SPEC["hs_inner_dy"], z_pcb + 1.6, z_pcb + 9.2, 2.2, 16)
                cyl_bm(bm_st, mx + sx * SXM2_SPEC["hs_outer_dx"], my + sy * SXM2_SPEC["hs_outer_dy"], z_pcb + 1.6, z_pcb + 9.2, 2.2, 16)
        for ax, ay in (SXM2_SPEC["align_left"], SXM2_SPEC["align_right"]):
            cyl_bm(bm_st, mx + ax, my + ay, z_pcb + 1.6, z_pcb + 8.0, 1.9, 14)
        mk_obj(f"V19_Dual_GPU{idx}_SXM2_Standoffs_8x", bm_st, M["steel"], I)

        zs = z_pcb + 5.6
        bm_m = bmesh.new()
        box_bm(bm_m, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, zs, zs + 1.6)
        mk_obj(f"V19_Dual_GPU{idx}_SXM2_Module", bm_m, M["sxm"], I)

        bm_d = bmesh.new()
        box_bm(bm_d, mx - 13.0, mx + 13.0, my - 15.5, my + 15.5, zs + 2.4, zs + 3.4)
        mk_obj(f"V19_Dual_GPU{idx}_GV100_Die", bm_d, M["silicon"], I)

        bm_h = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                box_bm(bm_h, mx + sx * 17.5 - 3.8, mx + sx * 17.5 + 3.8, my + sy * 8.0 - 5.8, my + sy * 8.0 + 5.8, zs + 2.4, zs + 3.35)
        mk_obj(f"V19_Dual_GPU{idx}_HBM2", bm_h, M["hbm"], I)

        zh = zs + 3.6
        bm_hs = bmesh.new()
        box_bm(bm_hs, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, zh, zh + 5.0)
        for fi in range(44):
            fx = (mx - 67.5) + fi * (135.0 / 43.0)
            box_bm(bm_hs, fx - 0.35, fx + 0.35, my - 38.5, my + 38.5, zh + 5.0, zh + 29.0)
        mk_obj(f"V19_Dual_GPU{idx}_BlackAnodized_Heatsink", bm_hs, M["blackfin"], I)

    # 3x echte schwarze Noctua chromax.black (60x60x15 mm) kollisionsfrei vor dem PCB (y = -103..-88 mm, z = 10..64 mm!)
    for fi, fx in enumerate((-72.0, -18.0, 36.0)):
        bm_f = bmesh.new()
        frame_bm(bm_f, rround(54.0, 54.0, 4.0, 6, fx, 0.0), circle(24.5, 28, fx, 0.0), -103.0, -88.5, 'Y', (0, 0, 37.0))
        # Rotor-Nabe + 7 schwarze Lüfterblätter
        prism_bm(bm_f, circle(9.0, 20, fx, 0.0), -101.5, -90.0, 'Y', (0, 0, 37.0))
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
            prism_bm(bm_f, pts_b, -99.5, -92.0, 'Y', (0, 0, 37.0))
        mk_obj(f"V19_Dual_ChromaxBlack_Fan_{fi}", bm_f, M["chromax"], I)
    return I

def build_gpu_dock_v19(parent_set, is_dual=False, register_export=False, prefix=None):
    if is_dual:
        W, D, K, H, Z_SPLIT = 246.0, 218.0, 8.5, 74.0, 40.0
        tag = "GPU_Dock_Dual_V19"
        label = "GPU DUAL"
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
        tag = "GPU_Dock_Single_V19"
        label = "GPU SXM2"
        PCB_M3 = SXM2_SPEC["single_pcb_m3"]
        mx, my = SXM2_SPEC["single_mod_xy"]
        HS_M3 = [(mx + dx, my + dy) for dx in (-SXM2_SPEC["hs_inner_dx"], SXM2_SPEC["hs_inner_dx"])
                 for dy in (-SXM2_SPEC["hs_inner_dy"], SXM2_SPEC["hs_inner_dy"])]
        LID_M3 = [(-109.0, 77.0), (109.0, 77.0), (-109.0, -77.0), (109.0, -77.0)]
        slot_w = 190.0
        tub_z_slots = (9.5, 14.0, 18.5, 23.0, 27.5)
        lid_z_slots = (39.0, 43.5, 48.0, 52.5)

    pfx = prefix or tag
    WALL = 3.0
    FLOOR_T = 3.0
    ROOF_T = 4.2
    CHAM = 2.4
    side_l = D * 0.56

    G = make_empty(pfx + "_Root", (0, 0, 0), None)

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

    tub = build_tub_v19(
        f"{tag}_Unterteil", W, D, K, 0.0, Z_SPLIT, WALL, FLOOR_T,
        PCB_M3, HS_M3, LID_M3, 7.5, 2.0, 5.7, G, extra_cuts=tub_cuts, recess_cuts=tub_recess, bottom_cham=0.9
    )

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

    def lid_tray(bm):
        # Gefräste, stufig 45°-gefaste Docking-Mulde (~1.3 mm tiefe Schattenfuge + 45°-Fase, #71!)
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

    lid = build_lid_v19(
        f"{tag}_Oberteil", W, D, K, Z_SPLIT + 0.8, H, CHAM, WALL, ROOF_T, LID_M3, G,
        extra_cuts=lid_cuts, recess_cuts=lid_recess, top_tray_cut=lid_tray, center_island_xy=(0.0, 0.0, H - 1.3)
    )

    # Feine 45°-Gunmetal-Mikrofase (#3B404B) & dunkle Schattenfugen-Einlage rund um die GPU-Dock-Mulde (#71!)
    bm_cr = bmesh.new()
    frame_bm(bm_cr, rcham(212.0, 131.0, 5.5), rcham(211.1, 130.1, 5.25), H - 0.12, H + 0.03, 'Z')
    mk_obj(pfx + "_Cradle_MicroChamfer", bm_cr, M["gunmetal"], G)
    bm_cs = bmesh.new()
    frame_bm(bm_cs, rcham(208.8, 127.8, 4.6), rcham(205.6, 124.6, 3.8), H - 1.32, H - 1.05, 'Z')
    mk_obj(pfx + "_Cradle_ShadowGroove", bm_cs, M["fuge"], G)

    # Markante Satin-Gunmetal-Akzentrahmen um alle Luft-Kästchen!
    for zlist, tag_z in ((tub_z_slots, "Tub"), (lid_z_slots, "Lid")):
        zh0, zh1 = min(zlist) - 2.3, max(zlist) + 2.3
        zc, zh = 0.5 * (zh0 + zh1), zh1 - zh0
        build_airbox_gunmetal_trim(f"{pfx}_F_{tag_z}", G, 'Y', -D / 2.0, 0.0, zc, slot_w + 6.0, zh, 1)
        for sx, ddir in ((-1, 1), (1, -1)):
            build_airbox_gunmetal_trim(f"{pfx}_S{sx}_{tag_z}", G, 'X', sx * W / 2.0, 0.0, zc, side_l + 5.0, zh, ddir)

    bm_bf = bmesh.new()
    box_bm(bm_bf, -slot_w / 2.0 - 4.0, slot_w / 2.0 + 4.0, -D / 2.0 + 4.8, -D / 2.0 + 6.0, 6.0, H - 6.0)
    box_bm(bm_bf, -slot_w / 2.0 - 4.0, slot_w / 2.0 + 4.0, D / 2.0 - 6.0, D / 2.0 - 4.8, 6.0, H - 6.0)
    box_bm(bm_bf, -W / 2.0 + 4.8, -W / 2.0 + 6.0, -D * 0.30, D * 0.30, 6.0, H - 6.0)
    box_bm(bm_bf, W / 2.0 - 6.0, W / 2.0 - 4.8, -D * 0.30, D * 0.30, 6.0, H - 6.0)
    mk_obj(pfx + "_StealthBaffle", bm_bf, M["baffle"], G)

    bm_gb = bmesh.new()
    prism_bm(bm_gb, rcham(W - 12.0, D - 12.0, K - 3.0), -1.2, 0.05, 'Z')
    mk_obj(pfx + "_RubberBase", bm_gb, M["gummi"], G)
    build_micro_led(pfx, G, -W / 2.0 + 28.0, -D / 2.0, H - 5.2, w=5.0, h=0.65)
    add_text_mesh(label, 4.5, (W / 2.0 - 29.0, -D / 2.0 - 0.03, H - 5.0), G, rot_deg=(90, 0, 0), spacing=1.65)
    build_center_connector_island_v19(pfx, G, 0.0, 0.0, H - 1.3, shield_mode="flush")

    if register_export:
        EXPORT_PARTS.extend([
            (f"{tag}_Unterteil.stl", tub, {"case": f"{tag} (Unterteil, verdeckte M3, Front/Heck/Seiten Mikro-Luft-Kaestchen)", "outer_dims_mm": [W, D, Z_SPLIT], "min_wall_mm": WALL}),
            (f"{tag}_Oberteil.stl", lid, {"case": f"{tag} (Schraubenfreier Deckel, 45°-Docking-Mulde, CNC-Spine-Insel)", "outer_dims_mm": [W, D, round(H - (Z_SPLIT + 0.8), 2)], "min_wall_mm": ROOF_T}),
        ])
    if parent_set is not None:
        G.parent = parent_set
    bpy.context.view_layer.update()
    return G, H

def build_gpu_dock_with_slab_v19(parent_set, is_dual=False, register_export=False, prefix=None):
    pfx = prefix or ("GDockDualV19" if is_dual else "GDockSingleV19")
    R = make_empty(pfx + "_Root", (0, 0, 0), None)
    _, H_dock = build_gpu_dock_v19(R, is_dual=is_dual, register_export=register_export, prefix=pfx + "_Dock")
    slab = build_slab_v19(R, register_export=False, prefix=pfx + "_SlabTop", with_feet=False, shield_mode="flush", with_led=True)
    slab.location.z = (H_dock - 1.25) * MM
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 9. GERÄT 7: VEREDELTES SCHLANKES 27" 4K SLAB DISPLAY V19 (Gunmetal-Alu-Rahmen + Slab hinten)
# ==============================================================================
def build_display_v19(parent_set, prefix="SlabDisplayV19", with_slab_back=True, tilt_deg=18.0):
    MON_W, MON_H, DEPTH = 614.0, 356.0, 30.0  # noch schlanker: 30 mm!
    ZC = MON_H / 2.0
    R = make_empty(prefix + "_Root", (0, 0, 0), None)
    MB = make_empty(prefix + "_Body", (0, 0, 0), R)

    # Zweiton-Rahmen: Gunmetal-Alu-Außenkante + tiefschwarzes Glas
    bm = bmesh.new()
    rings = [
        (rcham(MON_W - 1.2, MON_H - 1.2, 4.0), -0.4),
        (rcham(MON_W, MON_H, 4.5), 0.6),
        (rcham(MON_W, MON_H, 4.5), 6.5),
        (rcham(MON_W - 1.6, MON_H - 1.6, 3.8), 7.5),
    ]
    faces = loft_bm(bm, rings, 'Y', (0, 0, ZC))
    for f in faces:
        f.material_index = 1  # Satin-Gunmetal-Aluminiumrahmen!
    mk_obj(prefix + "_AluFrame", bm, [M["obsidian"], M["gunmetal"]], MB)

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
    bb.inputs["Emission Strength"].default_value = 1.65

    bm = bmesh.new()
    prism_bm(bm, rcham(596.0, 335.0, 0.5), -0.76, -0.66, 'Y', (0, 0, ZC + 5.0))
    mk_obj(prefix + "_Panel", bm, scr, MB)
    add_text_mesh("SLAB DISPLAY", 2.4, (0.0, -0.74, 6.2), MB, rot_deg=(90, 0, 0), spacing=1.8)

    # Veredelter Rücken-Buckel mit Doppel-45°-Gunmetal-Fase
    bm = bmesh.new()
    rings = [
        (rcham(404.0, 248.0, 12.0), 7.5),
        (rcham(404.0, 248.0, 12.0), DEPTH - 2.4),
        (rcham(399.2, 243.2, 10.0), DEPTH),
    ]
    faces = loft_bm(bm, rings, 'Y', (0, 0, ZC - 8.0))
    ns = len(rings[0][0])
    for i in range(ns, 2 * ns):
        faces[i].material_index = 1
    mk_obj(prefix + "_BackHousing", bm, [M["obsidian"], M["gunmetal"]], MB)

    bm = bmesh.new()
    for sx in (-1, 1):
        prism_bm(bm, rround(52.0, 7.0, 2.5, 6, sx * 215.0, 4.0), -2.0, 0.05, 'Z')
    mk_obj(prefix + "_Feet", bm, M["gummi"], MB)

    # Schlanker CNC-Alu-Klappständer in Gunmetal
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

    bm = bmesh.new()
    for sx in (-1, 1):
        box_bm(bm, sx * 222.0 - 12.5, sx * 222.0 - 8.0, 7.5, 15.0, hz - 6.5, hz + 6.5)
        box_bm(bm, sx * 222.0 + 8.0, sx * 222.0 + 12.5, 7.5, 15.0, hz - 6.5, hz + 6.5)
    mk_obj(prefix + "_Hinges", bm, M["gunmetal"], MB)

    if with_slab_back:
        sl_back = build_slab_v19(MB, register_export=False, prefix=prefix + "_SlabDocked", with_feet=False, shield_mode="flush", with_led=False)
        sl_back.location = (0.0, (DEPTH + 0.5) * MM, (ZC + 42.0) * MM)
        sl_back.rotation_euler = (math.radians(-90.0), math.radians(180.0), 0.0)

    MB.location = (0.0, -6.8 * MM, 2.0 * MM)
    R.rotation_euler.x = math.radians(-tilt_deg)
    if parent_set is not None:
        R.parent = parent_set
    bpy.context.view_layer.update()
    return R

# ==============================================================================
# 10. ALLE V19 RENDER-SETS BAUEN, 12 STLs/OBJs EXPORTIEREN & VERIFIZIEREN
# ==============================================================================
SETS = {
    "P01":  make_empty("SET_01_Slab_Centerpiece", (0, 0, 0)),
    "P01B": make_empty("SET_01B_Slab_ShieldOpen", (1500, 0, 0)),
    "P02":  make_empty("SET_02_4er_Stack",        (3500, 0, 0)),
    "P03":  make_empty("SET_03_Mini",             (6500, 0, 0)),
    "P04":  make_empty("SET_04_Dock",             (9500, 0, 0)),
    "P05":  make_empty("SET_05_Max",              (12500, 0, 0)),
    "P06":  make_empty("SET_06_GDockS",           (15500, 0, 0)),
    "P07":  make_empty("SET_07_GDockD",           (19000, 0, 0)),
    "P07B": make_empty("SET_07B_Display",         (22500, 0, 0)),
    "P08":  make_empty("SET_08_Family",           (27000, 0, 0)),
}

# Set 1: Slab V19 Solo mit zentrierter scharfkantig-achteckiger Gunmetal-Insel + bündiger Metall-Schutzplatte (0 lose Teile!)
p1 = build_slab_v19(SETS["P01"], register_export=True, prefix="P01_Slab", shield_mode="flush")
p1.location.z = 2.0 * MM

# Set 1B: Slab V19 mit zurückgefahrener Twin-Leaf-Metall-Schutzplatte -> enthüllt vergoldeten SEARAY 80P + 48V mPOWER!
p1b = build_slab_v19(SETS["P01B"], register_export=False, prefix="P01B_SlabOpen", shield_mode="retracted")
p1b.location.z = 2.0 * MM

# Set 2: Unlimited 4er-Slab-Stapel direkt auf SlabDock V19 (4x Slab V19 nahtlos aufeinander, 0 Kabel, seitliche Luft-Kästchen!)
p2_dock = build_slabdock_v19(SETS["P02"], register_export=False, prefix="P02_Dock", shield_mode="flush")
p2_dock.location.z = 0.9 * MM
for si in range(4):
    s_i = build_slab_v19(SETS["P02"], register_export=False, prefix=f"P02_Slab_{si+1}", with_feet=False, shield_mode="flush", with_led=True)
    # 16.4 mm Dock-Oberkante + si * 23.0 mm (22.0 mm Slab + 1.0 mm dunkle architektonische Schattenfuge)
    s_i.location.z = (16.4 + si * 23.0) * MM
    if si > 0:
        bm_sf = bmesh.new()
        z_f0 = 16.4 + si * 23.0 - 1.15
        prism_bm(bm_sf, rcham(204.2, 123.2, 3.5), z_f0, z_f0 + 1.30, 'Z')
        mk_obj(f"P02_StackSeam_{si}", bm_sf, M["fuge"], SETS["P02"])

# Set 3: Slab Mini V19 (ASRock 4X4)
p3 = build_slab_mini_v19(SETS["P03"], register_export=True, prefix="P03_Mini")
p3.location.z = 2.0 * MM

# Set 4: SlabDock V19 mit zurückgefahrener Twin-Leaf-Metall-Schutzplatte -> enthüllt vergoldeten Dock-Connector!
p4 = build_slabdock_v19(SETS["P04"], register_export=True, prefix="P04_Dock", shield_mode="retracted")
p4.location.z = 0.9 * MM

# Set 5: Slab Max V19 flach/bündig auf Slab V19
p5 = build_slab_max_stack_v19(SETS["P05"], register_export=True, prefix="P05_Max")
p5.location.z = 2.0 * MM

# Set 6: GPU-Dock Single V19 mit Slab V19 bündig oben drauf
p6 = build_gpu_dock_with_slab_v19(SETS["P06"], is_dual=False, register_export=True, prefix="P06_GDockS")
p6.location.z = 1.2 * MM

# Set 7: GPU-Dock Dual V19 mit Slab V19 bündig oben drauf (+ verstecktes Dual-SXM2-Innenleben für @video-v19!)
p7 = build_gpu_dock_with_slab_v19(SETS["P07"], is_dual=True, register_export=True, prefix="P07_GDockD")
p7.location.z = 1.2 * MM
dual_internals = build_dual_sxm2_internals_v19(SETS["P07"])
dual_internals.location.z = 1.2 * MM
for ch in dual_internals.children_recursive:
    ch.hide_render = True  # im geschlossenen Außenrender unsichtbar; für @video-v19 Explosion direkt nutzbar!

# Set 7B: Veredeltes 27" 4K Slab Display (links Rückansicht mit angedocktem Slab V19, rechts Front 4K)
p7b_back = build_display_v19(SETS["P07B"], prefix="P07B_DispBack", with_slab_back=True, tilt_deg=16.0)
p7b_back.location = (-330.0 * MM, 20.0 * MM, 0.0)
p7b_back.rotation_euler = (math.radians(-16.0), 0.0, math.radians(160.0))
p7b_front = build_display_v19(SETS["P07B"], prefix="P07B_DispFront", with_slab_back=True, tilt_deg=16.0)
p7b_front.location = (340.0 * MM, -10.0 * MM, 0.0)
p7b_front.rotation_euler = (math.radians(-16.0), 0.0, math.radians(-16.0))

# Set 8: Komplette V19 Premium-Familie (27" 4K Display hinten + 4er-Slab-Stapel + Mini + Max auf Slab + GPU Single & Dual!)
f_disp = build_display_v19(SETS["P08"], prefix="P08_Disp", with_slab_back=True, tilt_deg=18.0)
f_disp.location = (0.0, 240.0 * MM, 0.0)

# Ganz links: 3er-Slab-Stapel auf SlabDock V19 + Slab Mini davor/daneben
f_dock = build_slabdock_v19(SETS["P08"], register_export=False, prefix="P08_Dock")
f_dock.location = (-495.0 * MM, -110.0 * MM, 0.9 * MM)
for si in range(3):
    fs = build_slab_v19(SETS["P08"], register_export=False, prefix=f"P08_Stack_{si+1}", with_feet=False, shield_mode="flush")
    fs.location = (-495.0 * MM, -110.0 * MM, (16.4 + si * 23.0) * MM)
    if si > 0:
        bm_sf = bmesh.new()
        z_f0 = 16.4 + si * 23.0 - 1.15
        prism_bm(bm_sf, rcham(204.2, 123.2, 3.5, -495.0, -110.0), z_f0, z_f0 + 1.30, 'Z')
        mk_obj(f"P08_StackSeam_{si}", bm_sf, M["fuge"], SETS["P08"])

f_mini = build_slab_mini_v19(SETS["P08"], register_export=False, prefix="P08_Mini")
f_mini.location = (-285.0 * MM, -145.0 * MM, 2.0 * MM)

f_max = build_slab_max_stack_v19(SETS["P08"], register_export=False, prefix="P08_Max")
f_max.location = (-80.0 * MM, -135.0 * MM, 2.0 * MM)

f_gds = build_gpu_dock_with_slab_v19(SETS["P08"], is_dual=False, register_export=False, prefix="P08_GDS")
f_gds.location = (185.0 * MM, -120.0 * MM, 1.2 * MM)

f_gdd = build_gpu_dock_with_slab_v19(SETS["P08"], is_dual=True, register_export=False, prefix="P08_GDD")
f_gdd.location = (475.0 * MM, -100.0 * MM, 1.2 * MM)

bpy.context.view_layer.update()

# --- Alle 13 STLs & OBJs exportieren & automatisiert auf 100% Manifoldness prüfen ---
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

report = {"project": "SlabBoard V19 – Premium Stealth-Gehaeuse (0 Schrauben oben + mittige Achteck-Connector-Insel & Retractable Shield)", "date": "2026-11-23", "units": "mm", "sxm2_spec": SXM2_SPEC, "parts": []}
for stl_name, ob, meta in EXPORT_PARTS:
    m_stat = finalize_manifold(ob)
    stl_path = os.path.join(CAD_OUT, stl_name)
    obj_path = os.path.join(CAD_OUT, stl_name.replace(".stl", ".obj"))

    old_p = ob.parent
    old_loc = ob.location.copy()
    old_rot = ob.rotation_euler.copy()
    ob.parent = None
    ob.location = (0, 0, 0)
    ob.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1000.0, use_scene_unit=False, ascii_format=False)
    bpy.ops.wm.obj_export(filepath=obj_path, export_selected_objects=True, global_scale=1000.0, export_materials=False)

    ob.parent = old_p
    ob.location = old_loc
    ob.rotation_euler = old_rot
    bpy.context.view_layer.update()

    s_chk = read_binary_stl_bbox(stl_path)
    entry = {"filename": stl_name, "obj_filename": os.path.basename(obj_path), **meta, **m_stat, **s_chk}
    report["parts"].append(entry)
    log(f"STL: {stl_name:36s} | Manifold={m_stat['is_manifold']} (nm={m_stat['non_manifold_edges']}) | BBox={s_chk['bbox_size_mm']} mm | Vol={m_stat['volume_cm3']} cm³")

with open(os.path.join(CAD_OUT, "stl_verification_report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

# ==============================================================================
# 11. LUXUS-STUDIO-BÜHNE (Dunkler architektonischer Verlauf, kristallklare Gunmetal-Kanten)
# ==============================================================================
bm_fl = bmesh.new()
prof = [(-6.0, 0.0), (2.4, 0.0)] + [
    (2.4 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5)
    for a in range(6, 91, 6)
] + [(3.9, 5.5)]
rows = [[bm_fl.verts.new((x, y, z)) for (y, z) in prof] for x in (-4.0, 32.0)]
for i in range(len(prof) - 1):
    bm_fl.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
me_fl = bpy.data.meshes.new("Studioboden")
bm_fl.to_mesh(me_fl)
bm_fl.free()
for p in me_fl.polygons:
    p.use_smooth = True
ob_fl = bpy.data.objects.new("Studioboden", me_fl)
sc.collection.objects.link(ob_fl)
fm = make_mat("V19_StudioFloor", (0.078, 0.079, 0.084), rough=0.62, spec=0.18)
try:
    nt_ = fm.node_tree
    bb_ = nt_.nodes["Principled BSDF"]
    geo = nt_.nodes.new("ShaderNodeNewGeometry")
    sp_ = nt_.nodes.new("ShaderNodeSeparateXYZ")
    ab = nt_.nodes.new("ShaderNodeMath")
    ab.operation = 'ABSOLUTE'
    mr_ = nt_.nodes.new("ShaderNodeMapRange")
    mr_.interpolation_type = 'SMOOTHERSTEP'
    mr_.inputs["From Min"].default_value = 0.65
    mr_.inputs["From Max"].default_value = 2.4
    mr_.inputs["To Min"].default_value = 1.0
    mr_.inputs["To Max"].default_value = 0.14
    mul = nt_.nodes.new("ShaderNodeVectorMath")
    mul.operation = 'SCALE'
    mul.inputs[0].default_value = (0.078, 0.079, 0.084)
    nt_.links.new(geo.outputs["Position"], sp_.inputs[0])
    nt_.links.new(sp_.outputs["Y"], ab.inputs[0])
    nt_.links.new(ab.outputs[0], mr_.inputs["Value"])
    nt_.links.new(mr_.outputs["Result"], mul.inputs["Scale"])
    nt_.links.new(mul.outputs["Vector"], bb_.inputs["Base Color"])
except Exception:
    pass
ob_fl.data.materials.append(fm)

w = bpy.data.worlds.new("V19_StudioWorld")
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
bg.inputs[1].default_value = 0.16
try:
    hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
    tex = nt.nodes.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdr)
    nt.links.new(tex.outputs[0], bg.inputs[0])
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg2 = nt.nodes.new("ShaderNodeBackground")
    bg2.inputs[0].default_value = (0.012, 0.013, 0.015, 1.0)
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

# Luxus-Produktfotografie: kühles präzises Hauptlicht + warmer Kantenakzent + lange Stripboxen für Gunmetal-Fasen!
add_light("Key_Cool",   (0.55, -0.70, 0.82), 0.75, 15.5, color=(0.95, 0.97, 1.0))
add_light("Top_Strip",  (0.00, -0.05, 1.15), 1.60, 7.5,  'RECTANGLE', 0.45, color=(0.98, 0.98, 1.0))
add_light("Rim_Back",   (0.00,  0.88, 0.52), 1.90, 18.0, 'RECTANGLE', 0.30, color=(0.92, 0.95, 1.0))
add_light("Rim_WarmL",  (-0.90, 0.25, 0.34), 1.00, 12.5, 'RECTANGLE', 0.24, color=(1.0, 0.94, 0.88))
add_light("Rim_CoolR",  (0.90,  0.28, 0.34), 1.00, 11.0, 'RECTANGLE', 0.24, color=(0.92, 0.96, 1.0))
add_light("Fill_Soft",  (-0.68, -0.58, 0.38), 1.00, 5.5, color=(0.98, 0.98, 1.0))

cam_d = bpy.data.cameras.new("V19_Cam")
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.005
cam_d.clip_end = 60.0
cam = bpy.data.objects.new("V19_Cam", cam_d)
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
sc.view_settings.exposure = 0.42

blend_path = os.path.join(BL_DIR, "Slab_V19_Cases.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
log("Master-Blend gespeichert: " + blend_path)

from bpy_extras.object_utils import world_to_camera_view

def render_part(set_key, out_name, az_deg, el_deg, lens_mm, fill=0.78, rig_scale=1.0):
    target_set = SETS[set_key]
    for k_, s_ in SETS.items():
        vis = (k_ == set_key)
        for ch in s_.children_recursive:
            if ch.type == 'MESH':
                # dual_internals bleibt im Außenrender verborgen
                if "V19_Dual_GPU" in ch.name or "V19_Dual_PCB" in ch.name or "V19_Dual_ChromaxBlack" in ch.name:
                    ch.hide_render = True
                    continue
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

render_part("P01",  "Part_01_Slab_V19_Centerpiece_Connector.png", az_deg=26.0,  el_deg=32.0, lens_mm=60.0, fill=0.78, rig_scale=1.0)
render_part("P01B", "Part_01b_Slab_V19_Shield_Offen.png",         az_deg=22.0,  el_deg=38.0, lens_mm=62.0, fill=0.78, rig_scale=1.0)
render_part("P02",  "Part_02_Slab_4er_Stapel_Unlimited.png",      az_deg=32.0,  el_deg=21.0, lens_mm=56.0, fill=0.76, rig_scale=1.2)
render_part("P03",  "Part_03_Slab_Mini_ASRock_V19.png",           az_deg=34.0,  el_deg=27.0, lens_mm=58.0, fill=0.75, rig_scale=1.0)
render_part("P04",  "Part_04_SlabDock_V19_und_Connector.png",     az_deg=-34.0, el_deg=28.0, lens_mm=58.0, fill=0.76, rig_scale=1.0)
render_part("P05",  "Part_05_Slab_Max_auf_Slab_V19.png",          az_deg=32.0,  el_deg=22.0, lens_mm=55.0, fill=0.75, rig_scale=1.15)
render_part("P06",  "Part_06_GPU_Dock_Single_V19_Slab_oben.png",  az_deg=32.0,  el_deg=24.0, lens_mm=54.0, fill=0.76, rig_scale=1.2)
render_part("P07",  "Part_07_GPU_Dock_Dual_V19_Slab_oben.png",    az_deg=32.0,  el_deg=24.0, lens_mm=54.0, fill=0.76, rig_scale=1.3)
render_part("P07B", "Part_07b_Slab_Display_27_4K_V19.png",        az_deg=4.0,   el_deg=15.0, lens_mm=46.0, fill=0.84, rig_scale=2.2)
render_part("P08",  "Part_08_V19_Familie_und_Display.png",        az_deg=6.0,   el_deg=19.0, lens_mm=44.0, fill=0.88, rig_scale=2.6)

log("ALLE V19 STLs (12) & EINZELBILDER (10) ERFOLGREICH FERTIGGESTELLT.")
