# -*- coding: utf-8 -*-
"""
Reusable Blender 4.4 module: Photorealistic luxury modern walnut desk environment
for the SlabBoard V19 Desk Showcase (1440p30 EEVEE Next + AgX).

Coordinate system (meters internally, MM = 0.001):
  - Z = 0.000 m is the TOP SURFACE of the walnut desk.
  - Felt desk mat top surface is at Z = 0.0035 m (3.5 mm), spanning X=[-560, +340] mm, Y=[-365, +55] mm.
  - Desk spans X=[-980, +980] mm (1960 mm wide), Y=[-435, +435] mm (870 mm deep), thickness 36 mm.
  - Acoustic slatted wood wall stands at Y=+475 mm.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

MM = 0.001
SB = r"."
TEX_DIR = os.path.join(SB, "blender", "v20", "textures")


# ------------------------------------------------------------------------------
# Geometry helpers
# ------------------------------------------------------------------------------
def rround(w, d, r, n=6, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    r = max(0.05, min(r, hw - 0.02, hd - 0.02))
    pts = []
    for qx, qy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)):
        for i in range(n):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((qx + r * math.cos(a) + cx, qy + r * math.sin(a) + cy))
    return pts


def rcham(w, d, k, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    k = max(0.05, min(k, hw - 0.02, hd - 0.02))
    pts = [
        (-hw + k, -hd), (hw - k, -hd), (hw, -hd + k), (hw, hd - k),
        (hw - k, hd), (-hw + k, hd), (-hw, hd - k), (-hw, -hd + k),
    ]
    return [(x + cx, y + cy) for x, y in pts]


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


def mk_obj(sc, name, bm, mats, parent=None, smooth=False):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if parent:
        ob.parent = parent
    return ob


def mk_empty(sc, name, loc_mm=(0.0, 0.0, 0.0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.025
    sc.collection.objects.link(e)
    e.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
    if parent:
        e.parent = parent
    return e


# ------------------------------------------------------------------------------
# Rich procedural materials (Walnut wood, charcoal felt, matte black metal, etc.)
# ------------------------------------------------------------------------------
def make_simple_mat(name, color, metal=0.0, rough=0.45, spec=0.45, coat=0.0, grain=0.0, grain_scale=3000.0):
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
        nz.inputs["Scale"].default_value = grain_scale
        nz.inputs["Detail"].default_value = 4.0
        nz.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        bp.inputs["Strength"].default_value = grain
        bp.inputs["Distance"].default_value = 0.00012
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def make_walnut_mat(name="Desk_Walnut_Wood", tone=1.0, vertical=False):
    """Procedural natural dark American walnut / smoked oak woodgrain with hand-rubbed satin oil finish."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    if vertical:
        mp.inputs["Scale"].default_value = (12.0, 12.0, 0.9)
    else:
        # Organic elongated wood fibers running along desk width (X)
        mp.inputs["Scale"].default_value = (0.75, 5.2, 4.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Primary organic wood grain (stretched distorted noise â€” NO artificial corduroy stripes!)
    nz_grain = nt.nodes.new("ShaderNodeTexNoise")
    nz_grain.inputs["Scale"].default_value = 3.2
    nz_grain.inputs["Detail"].default_value = 9.0
    nz_grain.inputs["Roughness"].default_value = 0.62
    nz_grain.inputs["Distortion"].default_value = 1.85
    nt.links.new(mp.outputs["Vector"], nz_grain.inputs["Vector"])

    # Subtle cathedral wood rings
    wav = nt.nodes.new("ShaderNodeTexWave")
    wav.wave_type = 'BANDS'
    wav.bands_direction = 'X' if vertical else 'Y'
    wav.wave_profile = 'SIN'
    wav.inputs["Scale"].default_value = 0.42
    wav.inputs["Distortion"].default_value = 9.5
    wav.inputs["Detail"].default_value = 4.0
    wav.inputs["Detail Scale"].default_value = 1.5
    wav.inputs["Detail Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], wav.inputs["Vector"])

    # Ultra-fine wood pore micro-detail
    nz_pore = nt.nodes.new("ShaderNodeTexNoise")
    nz_pore.inputs["Scale"].default_value = 28.0
    nz_pore.inputs["Detail"].default_value = 6.0
    nz_pore.inputs["Roughness"].default_value = 0.70
    nt.links.new(mp.outputs["Vector"], nz_pore.inputs["Vector"])

    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = 'FLOAT'
    mix1.inputs["Factor"].default_value = 0.25
    nt.links.new(nz_grain.outputs["Fac"], mix1.inputs["A"])
    nt.links.new(wav.outputs["Fac"], mix1.inputs["B"])

    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = 'FLOAT'
    mix2.inputs["Factor"].default_value = 0.18
    nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
    nt.links.new(nz_pore.outputs["Fac"], mix2.inputs["B"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = 'B_SPLINE'
    e0 = cr.color_ramp.elements[0]
    e0.position = 0.22
    e0.color = (0.015 * tone, 0.0075 * tone, 0.0038 * tone, 1.0)
    e1 = cr.color_ramp.elements[1]
    e1.position = 0.80
    e1.color = (0.056 * tone, 0.027 * tone, 0.0125 * tone, 1.0)
    e_mid = cr.color_ramp.elements.new(0.50)
    e_mid.color = (0.033 * tone, 0.016 * tone, 0.0072 * tone, 1.0)
    nt.links.new(mix2.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])

    # Satin hand-rubbed walnut oil roughness
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.2
    mr.inputs["From Max"].default_value = 0.8
    mr.inputs["To Min"].default_value = 0.34
    mr.inputs["To Max"].default_value = 0.50
    nt.links.new(mix2.outputs["Result"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])

    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.10
        b.inputs["Coat Roughness"].default_value = 0.28
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.38

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.055
    bp.inputs["Distance"].default_value = 0.00025
    nt.links.new(nz_pore.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def make_felt_mat(name="Desk_Felt_Mat"):
    """Deep dark charcoal merino wool felt desk pad (no white sheen washout!)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz1 = nt.nodes.new("ShaderNodeTexNoise")
    nz1.inputs["Scale"].default_value = 220.0
    nz1.inputs["Detail"].default_value = 10.0
    nz1.inputs["Roughness"].default_value = 0.82
    nt.links.new(tc.outputs["Object"], nz1.inputs["Vector"])

    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 1600.0
    nz2.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.28
    cr.color_ramp.elements[0].color = (0.017, 0.018, 0.021, 1.0)
    cr.color_ramp.elements[1].position = 0.76
    cr.color_ramp.elements[1].color = (0.036, 0.038, 0.043, 1.0)
    nt.links.new(nz1.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])

    b.inputs["Roughness"].default_value = 0.94
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.08
    if "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = 0.05
        b.inputs["Sheen Roughness"].default_value = 0.85
    if "Sheen Tint" in b.inputs:
        try:
            b.inputs["Sheen Tint"].default_value = (0.08, 0.08, 0.09, 1.0)
        except Exception:
            pass

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.34
    bp.inputs["Distance"].default_value = 0.00022
    nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def make_emissive_mat(name, color, strength=3.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Emission Color"].default_value = (*color, 1.0)
    b.inputs["Emission Strength"].default_value = strength
    return m


def make_screen_mat(name, img_path, strength=1.55):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.002, 0.002, 0.004, 1.0)
    # Matte anti-glare OLED coating -> crystal-clear dashboard with zero white area-light reflection!
    b.inputs["Roughness"].default_value = 0.44
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.04

    if img_path and os.path.exists(img_path):
        img = bpy.data.images.load(img_path, check_existing=True)
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = img
        ti.extension = 'EXTEND'
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])
        nt.links.new(ti.outputs["Color"], b.inputs["Emission Color"])
    else:
        b.inputs["Emission Color"].default_value = (0.08, 0.14, 0.24, 1.0)
    b.inputs["Emission Strength"].default_value = strength
    return m


# ------------------------------------------------------------------------------
# Build complete luxury desk environment
# ------------------------------------------------------------------------------
def build_desk_environment(sc, ultrawide_tex=None):
    """
    Builds the complete modern dark walnut desk setup at (0, 0, 0).
    Returns dict of key parent empties & material handles so scenes can customize
    visibility, screen dimming, or light balance cleanly.
    """
    if ultrawide_tex is None:
        ultrawide_tex = os.path.join(TEX_DIR, "screen_main_ultrawide.png")

    ROOT = mk_empty(sc, "DESK_ENV_ROOT", (0, 0, 0))

    DM = {
        "walnut":     make_walnut_mat("Desk_Walnut_Top", tone=1.15, vertical=False),
        "slat_wood":  make_walnut_mat("Wall_Oak_Slats", tone=0.95, vertical=True),
        "felt":       make_felt_mat("Desk_Felt_Pad"),
        "wall_felt":  make_simple_mat("Wall_Acoustic_Backing", (0.015, 0.016, 0.018), rough=0.95, spec=0.05),
        "wall_dark":  make_simple_mat("Room_Matte_Wall", (0.024, 0.025, 0.029), rough=0.86, spec=0.10),
        "steel_blk":  make_simple_mat("Desk_Matte_Steel", (0.016, 0.017, 0.019), metal=0.82, rough=0.38, spec=0.45),
        "alu_dark":   make_simple_mat("Desk_Anodized_Alu", (0.022, 0.023, 0.026), metal=0.88, rough=0.28, spec=0.52),
        "kb_case":    make_simple_mat("KB_Obsidian_Alu", (0.016, 0.017, 0.020), metal=0.78, rough=0.32, spec=0.48),
        "key_alpha":  make_simple_mat("KB_Key_DarkSlate", (0.026, 0.028, 0.032), metal=0.0, rough=0.58, spec=0.32, grain=0.12, grain_scale=6000),
        "key_mod":    make_simple_mat("KB_Key_Obsidian", (0.014, 0.015, 0.017), metal=0.0, rough=0.60, spec=0.30, grain=0.12, grain_scale=6000),
        "key_accent": make_simple_mat("KB_Key_WarmAmber", (0.58, 0.34, 0.11), metal=0.05, rough=0.45, spec=0.42),
        "mouse_body": make_simple_mat("Mouse_Matte_Black", (0.016, 0.017, 0.019), metal=0.04, rough=0.42, spec=0.40, coat=0.08),
        "wheel_met":  make_simple_mat("Mouse_Wheel_Gunmetal", (0.14, 0.15, 0.17), metal=0.92, rough=0.26),
        "cable":      make_simple_mat("Cable_Braided_Blk", (0.012, 0.012, 0.014), rough=0.82, spec=0.18),
        "ceramic":    make_simple_mat("Mug_Matte_Ceramic", (0.020, 0.021, 0.024), rough=0.52, spec=0.38, coat=0.12),
        "cork":       make_simple_mat("Coaster_Cork", (0.19, 0.11, 0.055), rough=0.86, spec=0.14, grain=0.45, grain_scale=1200),
        "coffee":     make_simple_mat("Coffee_Espresso", (0.022, 0.010, 0.004), rough=0.06, spec=0.65),
        "mon_glass":  make_simple_mat("Mon_Glass_Edge", (0.004, 0.004, 0.005), rough=0.08, spec=0.55),
        "lamp_glow":  make_emissive_mat("Lamp_Warm_2850K", (1.0, 0.68, 0.34), strength=9.5),
        "bias_glow":  make_emissive_mat("Wall_Bias_Warm", (1.0, 0.64, 0.28), strength=3.2),
        "uw_screen":  make_screen_mat("Ultrawide_Screen_Mat", ultrawide_tex, strength=1.50),
    }

    # 1. SOLID WALNUT DESK TOP (1960 x 870 x 36 mm, Z = -36..0 mm, chamfered edge)
    DESK_W, DESK_D, DESK_T = 1960.0, 870.0, 36.0
    bm = bmesh.new()
    rings = [
        (rround(DESK_W - 4.0, DESK_D - 4.0, 8.0, 6), -DESK_T),
        (rround(DESK_W, DESK_D, 9.0, 6), -DESK_T + 2.5),
        (rround(DESK_W, DESK_D, 9.0, 6), -2.5),
        (rround(DESK_W - 4.0, DESK_D - 4.0, 8.0, 6), 0.0),
    ]
    loft_bm(bm, rings, 'Z')
    desk_top = mk_obj(sc, "Desk_Walnut_Slab", bm, DM["walnut"], ROOT)

    # Sleek matte-black steel under-frame + legs
    bm = bmesh.new()
    box_bm(bm, -880, 880, -330, -290, -76, -36)
    box_bm(bm, -880, 880, 290, 330, -76, -36)
    for sx in (-1, 1):
        lx = sx * 830.0
        box_bm(bm, lx - 30, lx + 30, -340, 340, -76, -36)
        box_bm(bm, lx - 28, lx + 28, -32, 32, -740, -76)
        box_bm(bm, lx - 32, lx + 32, -330, 330, -760, -736)
    mk_obj(sc, "Desk_Steel_Legs", bm, DM["steel_blk"], ROOT)

    # 2. CHARCOAL FELT DESK MAT (720 x 400 x 3.5 mm, Z = 0..3.5 mm)
    # Tailored neatly under keyboard & mouse (X=[-540, +180]), leaving X=[+200, +960] flat walnut for Slab V19!
    MAT_CX, MAT_CY = -180.0, -165.0
    MAT_W, MAT_D, MAT_H = 720.0, 400.0, 3.5
    bm = bmesh.new()
    rings = [
        (rround(MAT_W, MAT_D, 16.0, 8, MAT_CX, MAT_CY), 0.0),
        (rround(MAT_W, MAT_D, 16.0, 8, MAT_CX, MAT_CY), MAT_H - 0.8),
        (rround(MAT_W - 1.6, MAT_D - 1.6, 15.2, 8, MAT_CX, MAT_CY), MAT_H),
    ]
    loft_bm(bm, rings, 'Z')
    felt_mat = mk_obj(sc, "Desk_Felt_Pad", bm, DM["felt"], ROOT)

    # 3. ARCHITECTURAL ACOUSTIC SLATTED WOOD WALL (behind desk at Y=+485 mm)
    WALL_GRP = mk_empty(sc, "DESK_WALL_GRP", (0, 0, 0), ROOT)
    bm = bmesh.new()
    # Wide dark matte studio room backing wall + floor far below so no void ever leaks
    box_bm(bm, -4500, 4500, 505, 535, -800, 2400)
    # Side return walls for realistic reflection enclosure
    box_bm(bm, -4500, -4450, -3000, 535, -800, 2400)
    box_bm(bm, 4450, 4500, -3000, 535, -800, 2400)
    # Studio floor far below
    box_bm(bm, -4500, 4500, -3000, 535, -780, -760)
    mk_obj(sc, "Room_Enclosure", bm, DM["wall_dark"], WALL_GRP)

    # Acoustic black felt panel behind slats (X = -2200..+2200)
    bm = bmesh.new()
    box_bm(bm, -2200, 2200, 492, 506, -450, 1750)
    mk_obj(sc, "Wall_Acoustic_Felt", bm, DM["wall_felt"], WALL_GRP)

    # Vertical walnut acoustic slats (26 mm wide, 44 mm pitch)
    bm = bmesh.new()
    x_s = -2160.0
    while x_s <= 2160.0:
        box_bm(bm, x_s - 13.0, x_s + 13.0, 474, 493, -450, 1750)
        x_s += 44.0
    mk_obj(sc, "Wall_Wood_Slats", bm, DM["slat_wood"], WALL_GRP)

    # Subtle hidden LED cove strip along rear edge of desk casting warm upward glow onto slats
    bm = bmesh.new()
    box_bm(bm, -860, 860, 428, 435, -10, -2)
    mk_obj(sc, "Desk_Rear_BiasStrip", bm, DM["bias_glow"], WALL_GRP)

    # 4. MAIN 34" ULTRAWIDE WORKSTATION / GAMING MONITOR (814 x 364 mm, 21:9)
    UW_GRP = mk_empty(sc, "DESK_ULTRAWIDE_GRP", (-215.0, 255.0, 0.0), ROOT)
    UW_GRP.rotation_euler.z = math.radians(-7.5)

    UW_W, UW_H, UW_D = 814.0, 364.0, 22.0
    UW_Z0 = 132.0
    UW_ZC = UW_Z0 + UW_H / 2.0

    # Monitor stand base & sleek vertical column
    bm = bmesh.new()
    rings = [
        (rcham(265, 200, 10), 0.0),
        (rcham(265, 200, 10), 7.0),
        (rcham(261, 196, 9), 9.5),
    ]
    loft_bm(bm, rings, 'Z', (0, 35, 0))
    # Angled sleek column
    box_bm(bm, -28, 28, 48, 72, 8, UW_ZC + 15)
    # VESA mount neck
    box_bm(bm, -58, 58, 22, 52, UW_ZC - 48, UW_ZC + 48)
    mk_obj(sc, "UW_Stand", bm, DM["alu_dark"], UW_GRP)

    # Monitor frame & sleek tapered back shell
    bm = bmesh.new()
    prism_bm(bm, rcham(UW_W, UW_H, 4.0), 0.0, 9.0, 'Y', (0, 0, UW_ZC))
    loft_bm(bm, [
        (rcham(UW_W - 24, UW_H - 24, 10.0), 9.0),
        (rcham(UW_W - 140, UW_H - 90, 14.0), UW_D + 6.0),
    ], 'Y', (0, 0, UW_ZC))
    mk_obj(sc, "UW_Chassis", bm, DM["alu_dark"], UW_GRP)

    # Thin front glass border
    bm = bmesh.new()
    prism_bm(bm, rcham(UW_W - 2.0, UW_H - 2.0, 3.0), -0.8, 0.1, 'Y', (0, 0, UW_ZC))
    mk_obj(sc, "UW_Glass", bm, DM["mon_glass"], UW_GRP)

    # UV-mapped glowing 21:9 screen quad (exact 1:1 UV, zero mirroring!)
    sw, sh = UW_W - 14.0, UW_H - 18.0
    sc_z = UW_ZC + 3.0
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    v0 = bm.verts.new((-sw / 2.0 * MM, -1.05 * MM, (sc_z - sh / 2.0) * MM))
    v1 = bm.verts.new((sw / 2.0 * MM, -1.05 * MM, (sc_z - sh / 2.0) * MM))
    v2 = bm.verts.new((sw / 2.0 * MM, -1.05 * MM, (sc_z + sh / 2.0) * MM))
    v3 = bm.verts.new((-sw / 2.0 * MM, -1.05 * MM, (sc_z + sh / 2.0) * MM))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_lay].uv = uv
    uw_panel = mk_obj(sc, "UW_Screen_Panel", bm, DM["uw_screen"], UW_GRP)

    # Monitor Lightbar mounted cleanly atop the 34" Ultrawide
    bm = bmesh.new()
    # Clamp bracket
    box_bm(bm, -36, 36, -6, 34, UW_Z0 + UW_H - 2, UW_Z0 + UW_H + 14)
    # Cylindrical matte-black aluminum lightbar tube
    prism_bm(bm, circle(11.5, 24, -18.0, UW_Z0 + UW_H + 10.0), -235.0, 235.0, 'X')
    mk_obj(sc, "UW_Lightbar_Body", bm, DM["alu_dark"], UW_GRP)
    # Warm emissive strip on bottom of lightbar
    bm = bmesh.new()
    box_bm(bm, -220, 220, -24, -13, UW_Z0 + UW_H - 1.5, UW_Z0 + UW_H + 0.5)
    mk_obj(sc, "UW_Lightbar_LED", bm, DM["lamp_glow"], UW_GRP)

    # 5. MINIMALIST 75% BLACK MECHANICAL KEYBOARD (on charcoal felt mat)
    KB_GRP = mk_empty(sc, "DESK_KEYBOARD_GRP", (-230.0, -185.0, MAT_H), ROOT)
    KB_GRP.rotation_euler.z = math.radians(1.5)

    KB_W, KB_D = 324.0, 138.0
    # Machined chamfered aluminum case with 5.5 deg wedge slope
    bm = bmesh.new()
    v_bl = [(-KB_W / 2, -KB_D / 2, 0.0), (KB_W / 2, -KB_D / 2, 0.0), (KB_W / 2, KB_D / 2, 0.0), (-KB_W / 2, KB_D / 2, 0.0)]
    v_tl = [(-KB_W / 2, -KB_D / 2, 13.5), (KB_W / 2, -KB_D / 2, 13.5), (KB_W / 2, KB_D / 2, 24.0), (-KB_W / 2, KB_D / 2, 24.0)]
    v_in = [(-KB_W / 2 + 5, -KB_D / 2 + 5, 15.0), (KB_W / 2 - 5, -KB_D / 2 + 5, 15.0),
            (KB_W / 2 - 5, KB_D / 2 - 5, 25.5), (-KB_W / 2 + 5, KB_D / 2 - 5, 25.5)]
    # Simple clean loft for wedge case
    vb = [bm.verts.new((x * MM, y * MM, z * MM)) for x, y, z in v_bl]
    vt = [bm.verts.new((x * MM, y * MM, z * MM)) for x, y, z in v_tl]
    vi = [bm.verts.new((x * MM, y * MM, z * MM)) for x, y, z in v_in]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
        bm.faces.new((vt[i], vt[j], vi[j], vi[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vi)
    mk_obj(sc, "KB_Alu_Case", bm, DM["kb_case"], KB_GRP)

    # Individual sculpted PBT keycaps (6 rows, 75% layout + amber ESC & Enter + rotary knob!)
    bm_alpha = bmesh.new()
    bm_mod = bmesh.new()
    bm_acc = bmesh.new()

    pitch = 19.05
    slope = (24.0 - 13.5) / KB_D  # dz per dy

    def add_keycap(target_bm, cx, cy, u_w=1.0, h=8.2):
        kw = u_w * pitch - 2.6
        kd = pitch - 2.8
        z_base = 14.2 + (cy + KB_D / 2.0) * slope
        # Tapered sculpted keycap (wider bottom, narrower dished top)
        loft_bm(target_bm, [
            (rcham(kw, kd, 1.2, cx, cy), z_base),
            (rcham(kw - 3.2, kd - 3.6, 1.2, cx, cy), z_base + h),
        ], 'Z')

    # Row specs: list of (u_width, kind: 'a'=alpha, 'm'=mod, 'x'=accent)
    rows_spec = [
        # Row 5 (top F-row): ESC + F1..F12 + DEL + space for knob
        [(1.0, 'x')] + [(1.0, 'a')] * 4 + [(1.0, 'm')] * 4 + [(1.0, 'a')] * 4 + [(1.0, 'm')],
        # Row 4 (numbers)
        [(1.0, 'm')] + [(1.0, 'a')] * 12 + [(2.0, 'm'), (1.0, 'm')],
        # Row 3 (QWERTY)
        [(1.5, 'm')] + [(1.0, 'a')] * 12 + [(1.5, 'm'), (1.0, 'm')],
        # Row 2 (ASDF + Amber Enter!)
        [(1.75, 'm')] + [(1.0, 'a')] * 11 + [(2.25, 'x'), (1.0, 'm')],
        # Row 1 (ZXCV)
        [(2.25, 'm')] + [(1.0, 'a')] * 10 + [(1.75, 'm'), (1.0, 'm'), (1.0, 'm')],
        # Row 0 (Spacebar bottom row)
        [(1.25, 'm'), (1.25, 'm'), (1.25, 'm'), (6.25, 'a'), (1.0, 'm'), (1.0, 'm'), (1.0, 'm'), (1.0, 'm'), (1.0, 'm'), (1.0, 'm')],
    ]
    start_x = -KB_W / 2.0 + 10.0
    for r_idx, row in enumerate(rows_spec):
        cy = KB_D / 2.0 - 17.5 - r_idx * pitch
        cur_x = start_x
        for uw, kind in row:
            cx = cur_x + uw * pitch / 2.0
            tbm = bm_alpha if kind == 'a' else (bm_acc if kind == 'x' else bm_mod)
            add_keycap(tbm, cx, cy, uw, h=7.8 if r_idx > 0 else 7.2)
            cur_x += uw * pitch

    mk_obj(sc, "KB_Keys_Alpha", bm_alpha, DM["key_alpha"], KB_GRP)
    mk_obj(sc, "KB_Keys_Mod", bm_mod, DM["key_mod"], KB_GRP)
    mk_obj(sc, "KB_Keys_Accent", bm_acc, DM["key_accent"], KB_GRP)

    # Anodized rotary volume knob at top-right corner of keyboard
    bm = bmesh.new()
    kx, ky = KB_W / 2.0 - 18.0, KB_D / 2.0 - 17.5
    kz = 14.2 + (ky + KB_D / 2.0) * slope
    prism_bm(bm, circle(8.2, 24, kx, ky), kz, kz + 11.5, 'Z')
    mk_obj(sc, "KB_Knob", bm, DM["wheel_met"], KB_GRP, smooth=True)

    # Minimal coiled matte-black cable exiting rear of keyboard with gunmetal aviator coupler
    bm = bmesh.new()
    for ci in range(20):
        cx_c = -126.0 + ci * 5.6
        prism_bm(bm, circle(8.4, 16, 0, 0), cx_c, cx_c + 4.1, 'X', (0, 108.0, 8.4))
    # Straight connector into keyboard
    prism_bm(bm, circle(3.0, 12, -126.0, 8.4), 68.0, 108.0, 'Y')
    # Straight exit backward to monitor stand
    prism_bm(bm, circle(2.6, 12, 24.0, 4.5), 108.0, 265.0, 'Y')
    mk_obj(sc, "KB_Coiled_Cable", bm, DM["cable"], KB_GRP, smooth=True)
    # Gunmetal GX16 aviator connector cylinder
    bm = bmesh.new()
    prism_bm(bm, circle(6.8, 20, 0, 0), -12.0, 24.0, 'X', (0, 108.0, 8.4))
    mk_obj(sc, "KB_Aviator_Plug", bm, DM["wheel_met"], KB_GRP, smooth=True)

    # 6. ERGONOMIC WIRELESS MOUSE (on felt mat to the right of keyboard)
    MS_GRP = mk_empty(sc, "DESK_MOUSE_GRP", (42.0, -188.0, MAT_H), ROOT)
    MS_GRP.rotation_euler.z = math.radians(-8.0)

    bm = bmesh.new()
    # Smooth ergonomic teardrop loft along Z
    mouse_rings = [
        (rround(58.0, 114.0, 24.0, 8, 0.0, 0.0), 0.5),
        (rround(63.0, 120.0, 26.0, 8, 0.0, 0.0), 10.0),
        (rround(60.0, 112.0, 24.0, 8, 0.0, -2.0), 22.0),
        (rround(49.0, 92.0, 20.0, 8, 0.0, -7.0), 32.0),
        (rround(32.0, 58.0, 13.0, 8, 0.0, -12.0), 37.5),
    ]
    loft_bm(bm, mouse_rings, 'Z')
    mk_obj(sc, "Mouse_Shell", bm, DM["mouse_body"], MS_GRP, smooth=True)

    # Scroll wheel
    bm = bmesh.new()
    prism_bm(bm, circle(9.0, 20, 32.0, 27.0), -3.5, 3.5, 'X')
    mk_obj(sc, "Mouse_Wheel", bm, DM["wheel_met"], MS_GRP, smooth=True)

    # 7. ARCHITECTURAL WARM DESK LAMP (far left back â€” gives gorgeous warm rim highlight!)
    LAMP_GRP = mk_empty(sc, "DESK_LAMP_GRP", (-790.0, 185.0, 0.0), ROOT)
    LAMP_GRP.rotation_euler.z = math.radians(-32.0)

    bm = bmesh.new()
    # Heavy matte black cylinder base
    loft_bm(bm, [(circle(66.0, 32), 0.0), (circle(66.0, 32), 18.0), (circle(63.0, 32), 21.0)], 'Z')
    # Vertical anodized stem
    prism_bm(bm, circle(7.5, 20, 0, 24.0), 18.0, 445.0, 'Z')
    # Horizontal cantilevered LED arm pointing toward desk center-right
    box_bm(bm, -11.0, 265.0, 13.0, 35.0, 434.0, 448.0)
    mk_obj(sc, "Desk_Lamp_Body", bm, DM["alu_dark"], LAMP_GRP, smooth=True)

    # Warm glowing diffuser underside
    bm = bmesh.new()
    box_bm(bm, 18.0, 255.0, 16.5, 31.5, 432.5, 434.5)
    mk_obj(sc, "Desk_Lamp_Diffuser", bm, DM["lamp_glow"], LAMP_GRP)

    # 8. TASTEFUL PROP: MATTE BLACK ESPRESSO MUG ON CORK COASTER (far front-left)
    MUG_GRP = mk_empty(sc, "DESK_MUG_GRP", (-710.0, -130.0, 0.0), ROOT)
    bm = bmesh.new()
    prism_bm(bm, circle(48.0, 32), 0.0, 4.5, 'Z')
    mk_obj(sc, "Coaster_Cork", bm, DM["cork"], MUG_GRP, smooth=True)

    bm = bmesh.new()
    loft_bm(bm, [
        (circle(34.0, 32), 4.5),
        (circle(38.0, 32), 14.0),
        (circle(39.0, 32), 92.0),
        (circle(37.5, 32), 94.0),
        (circle(35.0, 32), 94.0),
        (circle(34.0, 32), 76.0),
    ], 'Z', caps=(True, True))
    # Minimalist handle loop
    box_bm(bm, -56.0, -37.0, -5.0, 5.0, 68.0, 76.0)
    box_bm(bm, -56.0, -37.0, -5.0, 5.0, 26.0, 34.0)
    box_bm(bm, -56.0, -48.0, -5.0, 5.0, 26.0, 76.0)
    mk_obj(sc, "Espresso_Mug", bm, DM["ceramic"], MUG_GRP, smooth=True)

    bm = bmesh.new()
    prism_bm(bm, circle(34.2, 28), 75.5, 76.8, 'Z')
    mk_obj(sc, "Espresso_Liquid", bm, DM["coffee"], MUG_GRP, smooth=True)

    # 9. LIGHTING & WORLD (Cool studio key + Warm tungsten desk lamp & acoustic wall cove!)
    w = bpy.data.worlds.new("V20_Desk_World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs[1].default_value = 0.14
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment")
        tex.image = bpy.data.images.load(hdr, check_existing=True)
        nt.links.new(tex.outputs[0], bg.inputs[0])
        lp = nt.nodes.new("ShaderNodeLightPath")
        bg2 = nt.nodes.new("ShaderNodeBackground")
        bg2.inputs[0].default_value = (0.010, 0.011, 0.014, 1.0)
        bg2.inputs[1].default_value = 1.0
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(bg.outputs[0], mx.inputs[1])
        nt.links.new(bg2.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    except Exception:
        bg.inputs[0].default_value = (0.03, 0.035, 0.045, 1.0)

    LIGHT_ROOT = mk_empty(sc, "DESK_LIGHTS_ROOT", (0, 0, 0), ROOT)
    LIGHT_AIM = mk_empty(sc, "DESK_LIGHTS_AIM", (80.0, -40.0, 40.0), ROOT)
    LIGHTS = {}

    def add_area(name, loc_m, aim_obj, size_m, energy, color=(1.0, 1.0, 1.0), shape='RECTANGLE', size_y=None, spread_deg=None):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.shape = shape
        ld.size = size_m
        if size_y is not None:
            ld.size_y = size_y
        ld.energy = energy
        ld.color = color
        if spread_deg is not None and hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        try:
            ld.use_shadow_jitter = False
        except Exception:
            pass
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.parent = LIGHT_ROOT
        lo.location = loc_m
        if aim_obj is not None:
            c = lo.constraints.new('TRACK_TO')
            c.target = aim_obj
            c.track_axis = 'TRACK_NEGATIVE_Z'
            c.up_axis = 'UP_Y'
        LIGHTS[name] = (lo, ld, energy)
        return lo, ld

    # Cool-neutral cinematic studio keylight (upper right-front -> reveals obsidian bevels cleanly)
    add_area("Desk_Key_Cool", (0.78, -0.82, 0.92), LIGHT_AIM, 0.95, 24.0, color=(0.90, 0.95, 1.0), shape='RECTANGLE', size_y=0.65)
    # Overhead soft fill (gives satin chamfer gleam across flat horizontal Slab tops!)
    add_area("Desk_Top_Soft", (0.05, -0.10, 1.28), LIGHT_AIM, 1.65, 11.5, color=(0.95, 0.96, 1.0), shape='RECTANGLE', size_y=0.80)
    # Warm tungsten desk lamp practical pool (left side -> rich amber edge highlights on walnut & hardware!)
    lamp_aim = mk_empty(sc, "Lamp_Aim", (-350.0, -40.0, 0.0), ROOT)
    add_area("Desk_Warm_Lamp", (-0.64, 0.14, 0.42), lamp_aim, 0.24, 15.0, color=(1.0, 0.68, 0.36), shape='RECTANGLE', size_y=0.06, spread_deg=95)
    # Warm indirect cove glow washing up the acoustic oak wall slats
    wall_aim = mk_empty(sc, "Wall_Aim", (0.0, 480.0, 520.0), ROOT)
    add_area("Wall_Warm_Cove", (0.0, 0.41, 0.03), wall_aim, 1.75, 14.0, color=(1.0, 0.62, 0.28), shape='RECTANGLE', size_y=0.08, spread_deg=110)
    # Subtle crisp cool rim from rear-right (compact 0.42m width well clear of Y=0.474 wall -> zero slat hotspot!)
    add_area("Desk_Rim_BackR", (0.86, 0.08, 0.66), LIGHT_AIM, 0.42, 11.0, color=(0.86, 0.92, 1.0), shape='RECTANGLE', size_y=0.20)
    # Gentle front-left fill so shadow side of hardware retains louver detail
    add_area("Desk_Fill_FrontL", (-0.80, -0.70, 0.42), LIGHT_AIM, 1.10, 6.5, color=(0.96, 0.92, 0.88), shape='SQUARE')

    return {
        "root": ROOT,
        "desk_top": desk_top,
        "felt_mat": felt_mat,
        "wall_grp": WALL_GRP,
        "ultrawide_grp": UW_GRP,
        "keyboard_grp": KB_GRP,
        "mouse_grp": MS_GRP,
        "lamp_grp": LAMP_GRP,
        "mug_grp": MUG_GRP,
        "lights": LIGHTS,
        "light_aim": LIGHT_AIM,
        "mats": DM,
        "mat_z_mm": MAT_H,
    }


def configure_eevee_v19(sc, width=2560, height=1440, pct=100, samples=16, fast_anim=False):
    r = sc.render
    r.resolution_x = width
    r.resolution_y = height
    r.resolution_percentage = pct
    r.fps = 30
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            r.engine = eng
            break
        except Exception:
            pass
    try:
        r.filter_size = 1.25
    except Exception:
        pass

    ee = sc.eevee
    settings = [
        ("taa_render_samples", samples),
        ("use_raytracing", True),
        ("ray_tracing_method", 'SCREEN'),
        ("use_shadows", True),
        ("shadow_ray_count", 1 if fast_anim else 2),
        ("shadow_step_count", 6 if fast_anim else 8),
        ("use_fast_gi", False),
    ]
    for k, v in settings:
        try:
            setattr(ee, k, v)
        except Exception:
            pass
    try:
        ee.ray_tracing_options.resolution_scale = '4' if fast_anim else '2'
        ee.ray_tracing_options.trace_max_roughness = 0.48
    except Exception:
        pass

    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.25

