# -*- coding: utf-8 -*-
"""
Blender 4.4 Master Film Builder: SlabBoard V20 (Konzept C — Sculpted Rear-Step Shoulder) Desk Showcase
Integrates:
  - Photorealistic warm walnut desk environment (`desk_env_v20.py`) with 34" Ultrawide + 27" 4K Slab Display V20
  - Exact final V20 Konzept C CAD assemblies imported directly from `blender/v20_cases/Slab_V20_ConceptC.blend`
    (2.6 mm sculpted 45-deg CNC rear-step shoulder, flush retractable metallic shield over gold SlabLink_V17,
    2.45 mm interlocking bottom counter-lip for puzzle-piece stacking, 100% hidden bottom screws, zero loose parts,
    real 65.89 mm SXM2 internals + black anodized heatsinks + Noctua chromax.black fans).

Usage:
  blender.exe -b --factory-startup -P build_v20_desk_film.py -- <stills|save> [pct] [samples]
"""
import json
import math
import os
import sys
import time
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

SB = r"."
V20_DIR = os.path.join(SB, "blender", "v20")
TEX_DIR = os.path.join(V20_DIR, "textures")
STILL_DIR = os.path.join(V20_DIR, "stills")
CASES_BLEND = os.path.join(SB, "blender", "v20_cases", "Slab_V20_ConceptC.blend")
SLAB_SCREEN_TEX = os.path.join(TEX_DIR, "screen_slab_display.png")
UW_SCREEN_TEX = os.path.join(TEX_DIR, "screen_main_ultrawide.png")
BLEND_OUT = os.path.join(V20_DIR, "Slab_V20_ConceptC_Desk_Film.blend")
LABELS_OUT = os.path.join(V20_DIR, "v20_labels.json")

os.makedirs(STILL_DIR, exist_ok=True)
if V20_DIR not in sys.path:
    sys.path.insert(0, V20_DIR)

import desk_env_v20 as desk
import sxm2_internals_v20 as sxm

MM = 0.001

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if len(argv) > 0 else "stills"
PCT = int(argv[1]) if len(argv) > 1 else 75
SAMPLES = int(argv[2]) if len(argv) > 2 else 14

def log(msg):
    print(f"[V20 {time.strftime('%H:%M:%S')}] {msg}", flush=True)


t_start = time.time()
log(f"Starting V20 Konzept C Master Film Build | MODE={MODE} | PCT={PCT}% | SPP={SAMPLES}")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "SlabBoard_V20_ConceptC_Desk_Film"
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'
sc.render.fps = 30

env = desk.build_desk_environment(sc, ultrawide_tex=UW_SCREEN_TEX)
log(f"Desk environment built ({time.time() - t_start:.1f}s)")

# ------------------------------------------------------------------------------
# Import V20 CAD Asset Pool from Slab_V20_ConceptC.blend
# ------------------------------------------------------------------------------
if not os.path.exists(CASES_BLEND):
    raise FileNotFoundError(f"Missing V20 CAD master blend: {CASES_BLEND}")

SKIP_PREFIXES = ("Studioboden", "V20_Cam", "LightRig", "LightAim",
                 "Key_", "Top_", "Rim_", "Fill_", "Desk_")

pool_col = bpy.data.collections.new("_V20_ASSET_POOL")
sc.collection.children.link(pool_col)
pool_col.hide_render = True
pool_col.hide_viewport = True

with bpy.data.libraries.load(CASES_BLEND, link=False) as (data_from, data_to):
    data_to.objects = [n for n in data_from.objects if not any(n.startswith(p) for p in SKIP_PREFIXES)]

imported_objs = {}
for ob in data_to.objects:
    if ob is not None:
        pool_col.objects.link(ob)
        imported_objs[ob.name] = ob

log(f"Loaded {len(imported_objs)} V20 Konzept C CAD objects")

slab_disp_img = bpy.data.images.load(SLAB_SCREEN_TEX, check_existing=True) if os.path.exists(SLAB_SCREEN_TEX) else None
def upgrade_display_panel_mat(panel_ob, mat_name, emis_strength=1.55):
    m = bpy.data.materials.new(mat_name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.002, 0.002, 0.004, 1.0)
    bs.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.05
    if slab_disp_img is not None:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        cb = nt.nodes.new("ShaderNodeCombineXYZ")
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = slab_disp_img
        ti.extension = 'EXTEND'
        nt.links.new(tc.outputs["Generated"], sp.inputs[0])
        nt.links.new(sp.outputs["X"], cb.inputs["X"])
        nt.links.new(sp.outputs["Z"], cb.inputs["Y"])
        nt.links.new(cb.outputs[0], ti.inputs["Vector"])
        nt.links.new(ti.outputs["Color"], bs.inputs["Emission Color"])
    else:
        bs.inputs["Emission Color"].default_value = (0.08, 0.14, 0.24, 1.0)
    bs.inputs["Emission Strength"].default_value = emis_strength
    if panel_ob.data.materials:
        panel_ob.data.materials[0] = m
    else:
        panel_ob.data.materials.append(m)
    return m


def clone_tree(src_name, prefix, parent_ob, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), skip_substr=()):
    src_root = imported_objs[src_name]
    mapping = {}

    def _rec(src_ob, new_parent, is_root=False):
        if any(s in src_ob.name for s in skip_substr):
            return None
        c = src_ob.copy()
        c.name = f"{prefix}__{src_ob.name}"
        c.hide_render = False
        c.hide_viewport = False
        sc.collection.objects.link(c)
        c.parent = new_parent
        if is_root:
            c.matrix_parent_inverse = Matrix.Identity(4)
            c.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
            c.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            c.scale = (1.0, 1.0, 1.0)
        else:
            c.matrix_parent_inverse = src_ob.matrix_parent_inverse.copy()
            c.location = src_ob.location.copy()
            c.rotation_euler = src_ob.rotation_euler.copy()
            c.scale = src_ob.scale.copy()
        mapping[src_ob.name] = c
        for ch in src_ob.children:
            _rec(ch, c, is_root=False)
        return c

    root_clone = _rec(src_root, parent_ob, is_root=True)
    return root_clone, mapping


def find_in(mapping, substr):
    for k, v in mapping.items():
        if substr in k:
            return v
    return None


def make_display_clone(prefix, parent_ob, loc_mm, rot_deg_z, emis_strength=1.55):
    holder = desk.mk_empty(sc, f"{prefix}_Holder", loc_mm, parent_ob)
    holder.rotation_euler = (0.0, 0.0, math.radians(rot_deg_z))
    disp, mp = clone_tree("S09_DispFront_Root", prefix, holder, loc_mm=(0, 0, 0), rot_deg=(-16.0, 0.0, 0.0))
    panel = find_in(mp, "DispFront_Panel")
    panel.data = panel.data.copy()
    mat = upgrade_display_panel_mat(panel, f"{prefix}_OLED_Mat", emis_strength=emis_strength)
    return holder, disp, mp, mat


def key(ob, prop, frame, val):
    setattr(ob, prop, val)
    ob.keyframe_insert(prop, frame=frame)


def key_loc_mm(ob, frame, xyz_mm):
    key(ob, "location", frame, (xyz_mm[0] * MM, xyz_mm[1] * MM, xyz_mm[2] * MM))


# ------------------------------------------------------------------------------
# Build All 8 3D Scene Hardware Groups (V20 Konzept C) on the Unified Walnut Desk
# ------------------------------------------------------------------------------
SCENE_GROUPS = {}
def make_scene_grp(tag):
    g = desk.mk_empty(sc, f"HERO_{tag}", (0, 0, 0))
    SCENE_GROUPS[tag] = g
    return g

# === SZENE 1 (S1): Desk Hero Establishing ===
G_S1 = make_scene_grp("S1")
make_display_clone("S1_Disp27", G_S1, (545.0, 225.0, 0.0), rot_deg_z=-24.0, emis_strength=1.50)
clone_tree("S02_Dock_Root",   "S1_Dock", G_S1, (365.0, -165.0,  0.9), (0, 0, -12.0))
clone_tree("S02_Slab_1_Root", "S1_Slab", G_S1, (365.0, -165.0, 16.4), (0, 0, -12.0))
clone_tree("S07_GDockD_Root", "S1_GDD",  G_S1, (670.0, -110.0,  1.2), (0, 0, -18.0))

# === SZENE 2 (S2): Konzept C — 2.6 mm Sculpted Rear-Step Shoulder & Flush Metallic Shield ===
G_S2 = make_scene_grp("S2")
make_display_clone("S2_Disp27Bg", G_S2, (585.0, 240.0, 0.0), rot_deg_z=-25.0, emis_strength=1.25)
s2_slab, s2_m = clone_tree("S01_SlabClosed_Root", "S2_Slab", G_S2, (420.0, -110.0, 2.45), (0, 0, -16.0))
s2_shield = find_in(s2_m, "FlushShield")
s2_seam   = find_in(s2_m, "SeamFloor")

# Animate Flush Metallic Shield smoothly retracting straight down (-2.2 mm) inside the shoulder pocket (zero rear overhang!)
for f, dy, dz in ((201, 0.0, 0.0), (255, 0.0, 0.0), (312, 0.0, -2.20), (365, 0.0, -2.20)):
    key_loc_mm(s2_shield, f, (0.0, dy, dz))
    if s2_seam is not None:
        key_loc_mm(s2_seam, f, (0.0, 0.0, -2.25 if f >= 270 else 0.0))

# === SZENE 3 (S3): Interlocking 4-Slab Stacking on Desk (Puzzle-Piece Rear-Step Shoulder!) ===
G_S3 = make_scene_grp("S3")
make_display_clone("S3_Disp27Bg", G_S3, (595.0, 245.0, 0.0), rot_deg_z=-26.0, emis_strength=1.25)
S3_X, S3_Y, S3_RZ = 415.0, -95.0, -26.0  # Angled -26 deg so the interlocking rear-step puzzle joint is unmistakably visible!
clone_tree("S02_Dock_Root", "S3_Dock", G_S3, (S3_X, S3_Y, 0.9), (0, 0, S3_RZ))
s3_target_zs = (16.4, 38.7, 61.0, 83.3)
s3_timings   = ((412, 446), (442, 476), (472, 506), (502, 540))
for idx, (src_nm, tz, (f0, f1)) in enumerate(zip(
    ("S02_Slab_1_Root", "S02_Slab_2_Root", "S02_Slab_3_Root", "S02_Slab_4_Root"),
    s3_target_zs, s3_timings
)):
    ob, _ = clone_tree(src_nm, f"S3_Slab{idx+1}", G_S3, (S3_X, S3_Y, tz + 160.0), (0, 0, S3_RZ))
    key_loc_mm(ob, 401, (S3_X, S3_Y, tz + 160.0))
    key_loc_mm(ob, f0,  (S3_X, S3_Y, tz + 160.0))
    key_loc_mm(ob, f1,  (S3_X, S3_Y, tz))
    key_loc_mm(ob, 565, (S3_X, S3_Y, tz))

# === SZENE 4 (S4): Slab Max V20 Interlocking ON TOP of Slab V20 + Slab Mini V20 (ASRock) ===
G_S4 = make_scene_grp("S4")
make_display_clone("S4_Disp27Bg", G_S4, (595.0, 245.0, 0.0), rot_deg_z=-25.0, emis_strength=1.25)
s4_max_root, s4_max_m = clone_tree("S05_Max_Root", "S4_MaxStack", G_S4, (370.0, -90.0, 2.45), (0, 0, -14.0))
s4_max_top = find_in(s4_max_m, "S05_Max_Max_Root")
clone_tree("S03_Mini_Root", "S4_Mini", G_S4, (575.0, -135.0, 2.0), (0, 0, -20.0))

for f, z_mm in ((601, 112.0), (618, 112.0), (676, 22.3), (735, 22.3)):
    key_loc_mm(s4_max_top, f, (0.0, 0.0, z_mm))

# === SZENE 5A (S5A): GPU-Dock Single & Dual V20 Closed on Desk (Slab V20 ON TOP!) ===
G_S5A = make_scene_grp("S5A")
make_display_clone("S5A_Disp27Bg", G_S5A, (600.0, 250.0, 0.0), rot_deg_z=-24.0, emis_strength=1.20)
clone_tree("S06_GDockS_Root", "S5A_Single", G_S5A, (345.0, -85.0, 1.2), (0, 0, -6.0))
clone_tree("S07_GDockD_Root", "S5A_Dual",   G_S5A, (635.0, -78.0, 1.2), (0, 0, -16.0))

# === SZENE 5B (S5B): Detailed 7-Layer Explosion of Dual-V100-SXM2 Dock V20 ===
G_S5B = make_scene_grp("S5B")
S5B_X, S5B_Y, S5B_RZ = 465.0, -60.0, -12.0
s5b_holder = desk.mk_empty(sc, "S5B_Exp_Holder", (S5B_X, S5B_Y, 1.2), G_S5B)
s5b_holder.rotation_euler = (0.0, 0.0, math.radians(S5B_RZ))

s5b_outer, s5b_om = clone_tree(
    "S07_GDockD_Root", "S5B_Outer", s5b_holder, (0, 0, 0), (0, 0, 0),
    skip_substr=("Dock_StealthBaffle", "Dock_MidGroove")
)
s5b_lid_grp  = find_in(s5b_om, "S07_GDockD_Dock_LidGrp")
s5b_slab_top = find_in(s5b_om, "S07_GDockD_SlabTop_Root")

# Clone cad-cases's V20_Dual_SXM2_Internals (already real 65.89mm PCB + PowerConns + 2x V100 + Black Heatsinks + 3x chromax.black!)
s5b_int_raw, s5b_im = clone_tree("V20_Dual_SXM2_Internals", "S5B_Int", s5b_holder, (0, 0, 0), (0, 0, 0))

s5b_pcb_grp = desk.mk_empty(sc, "S5B_Layer_PCB", (0, 0, 0), s5b_holder)
s5b_gpu_grp = desk.mk_empty(sc, "S5B_Layer_GPUs", (0, 0, 0), s5b_holder)
s5b_hs_grp  = desk.mk_empty(sc, "S5B_Layer_Heatsinks", (0, 0, 0), s5b_holder)
s5b_fan_grp = desk.mk_empty(sc, "S5B_Layer_Fans", (0, 0, 0), s5b_holder)

for orig_n, ob_c in s5b_im.items():
    if orig_n == "V20_Dual_SXM2_Internals":
        continue
    if any(k in orig_n for k in ("PCB_195x175", "PCB_PowerConns", "MEGArray", "Standoffs")):
        ob_c.parent = s5b_pcb_grp
    elif any(k in orig_n for k in ("SXM2_Module", "GV100_Die", "HBM2")):
        ob_c.parent = s5b_gpu_grp
    elif "BlackAnodized_Heatsink" in orig_n:
        ob_c.parent = s5b_hs_grp
    elif "ChromaxBlack_Fan" in orig_n:
        ob_c.parent = s5b_fan_grp
    ob_c.matrix_parent_inverse = Matrix.Identity(4)

# Add crisp white silkscreen outlines + yellow XT90 + blue polymer caps on top of V20_Dual_PCB_195x175 (which sits at z=30.0..31.6)
hw_mats = sxm.get_hw_mats()
bm_xt = bmesh.new()
sxm.box_bm(bm_xt, 72.0, 91.0, -10.5, 10.5, 31.6, 43.5)
sxm.mk_obj(sc, "S5B_PCB_XT90", bm_xt, hw_mats["xt90"], s5b_pcb_grp)

bm_cap = bmesh.new()
bm_sh  = bmesh.new()
bm_slk = bmesh.new()
for cy_c in (-52.0, -25.0, -16.0, 16.0, 25.0, 52.0):
    sxm.prism_bm(bm_cap, sxm.circle(4.3, 20, 65.5, cy_c), 31.6, 41.5, 'Z')
    sxm.prism_bm(bm_sh, sxm.circle(3.6, 20, 65.5, cy_c), 41.4, 42.0, 'Z')
for my in (-43.0, 43.0):
    for x0, x1, y0, y1 in (
        (-88.0, 52.0, my - 39.0, my - 38.3), (-88.0, 52.0, my + 38.3, my + 39.0),
        (-88.0, -87.3, my - 39.0, my + 39.0), (51.3, 52.0, my - 39.0, my + 39.0),
    ):
        sxm.box_bm(bm_slk, x0, x1, y0, y1, 31.64, 31.78)
sxm.mk_obj(sc, "S5B_PCB_PolymerCaps", bm_cap, hw_mats["cap_blue"], s5b_pcb_grp, smooth=True)
sxm.mk_obj(sc, "S5B_PCB_CapTops", bm_sh, hw_mats["steel"], s5b_pcb_grp, smooth=True)
sxm.mk_obj(sc, "S5B_PCB_Silkscreen", bm_slk, hw_mats["silk"], s5b_pcb_grp)

# Keyframe 7-Layer Explosion (start inside closed tub -> smooth rise into exact museum-grade 7 layers!)
# Mesh baked Zs: PCB=30, GPU=63.6, HS=101.2..129.2, Fan=26..80, Lid=40.8..74, SlabTop base loc_z=72.8
EXP_SPEC = [
    # (obj,         start_xyz_mm,       end_xyz_mm,          f0,   f1)
    (s5b_pcb_grp,   (0.0,  0.0, -22.0), (0.0,   0.0,  14.0), 1014, 1068),  # z=8 -> z=44
    (s5b_gpu_grp,   (0.0,  0.0, -49.0), (0.0,   0.0,  28.0), 1020, 1078),  # z=14.6 -> z=91.6
    (s5b_hs_grp,    (0.0,  0.0, -82.0), (0.0,   0.0,  42.0), 1026, 1090),  # z=19.2 -> z=143.2..171.2
    (s5b_fan_grp,   (0.0,  0.0, -16.0), (0.0, -48.0,  80.0), 1030, 1098),  # z=10..64 -> y-48, z=106..160
    (s5b_lid_grp,   (0.0,  0.0,   0.0), (0.0,   0.0, 168.0), 1034, 1110),  # z=40.8..74 -> z=208.8..242
    (s5b_slab_top,  (0.0,  0.0,  72.8), (0.0,   0.0, 286.8), 1040, 1124),  # z=72.8 -> z=286.8..308.8
]
for ob, p0, p1, f0, f1 in EXP_SPEC:
    key_loc_mm(ob, 1001, p0)
    key_loc_mm(ob, f0,   p0)
    key_loc_mm(ob, f1,   p1)
    key_loc_mm(ob, 1140, p1)

# === SZENE 6 (S6): Extra Monitor & Desktop Showcase (27" 4K Slab Display V20 + 34" Ultrawide) ===
G_S6 = make_scene_grp("S6")
s6_disp_h, s6_disp, s6_disp_m, s6_disp_mat = make_display_clone("S6_Disp27", G_S6, (505.0, 55.0, 0.0), rot_deg_z=-26.0, emis_strength=0.0)
s6_ks = find_in(s6_disp_m, "Kickstand")
s6_sl_back = find_in(s6_disp_m, "SlabDocked_Root")
clone_tree("S07_GDockD_Root", "S6_GDockDual", G_S6, (565.0, -210.0, 1.2), (0, 0, -14.0))

ks_open_rad = s6_ks.rotation_euler.x
for f, ang_r in ((1201, 0.05), (1210, 0.05), (1245, ks_open_rad), (1410, ks_open_rad)):
    key(s6_ks, "rotation_euler", f, (ang_r, 0.0, 0.0))

sl_base_loc = tuple(v / MM for v in s6_sl_back.location)
for f, dy, dz in ((1201, 95.0, 110.0), (1235, 95.0, 110.0), (1270, 22.0, 0.0), (1292, 0.0, 0.0), (1410, 0.0, 0.0)):
    key_loc_mm(s6_sl_back, f, (sl_base_loc[0], sl_base_loc[1] + dy, sl_base_loc[2] + dz))

for f, (dx, dy) in ((1201, (505.0, 55.0)), (1295, (505.0, 55.0)), (1355, (535.0, 195.0)), (1410, (535.0, 195.0))):
    key_loc_mm(s6_disp_h, f, (dx, dy, 0.0))

emis_inp = s6_disp_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for f, val in ((1201, 0.0), (1290, 0.0), (1325, 1.55), (1410, 1.55)):
    emis_inp.default_value = val
    emis_inp.keyframe_insert("default_value", frame=f)

# === SZENE 7B (S7B): Grand Desk Finale (Complete V20 Konzept C Family on Luxury Walnut Desk!) ===
G_S7B = make_scene_grp("S7B")
make_display_clone("S7B_Disp27", G_S7B, (545.0, 220.0, 0.0), rot_deg_z=-22.0, emis_strength=1.55)
clone_tree("S02_Dock_Root",   "S7B_Dock", G_S7B, (305.0,  15.0,  0.9), (0, 0,  6.0))
clone_tree("S02_Slab_1_Root", "S7B_St1",  G_S7B, (305.0,  15.0, 16.4), (0, 0,  6.0))
clone_tree("S02_Slab_2_Root", "S7B_St2",  G_S7B, (305.0,  15.0, 38.7), (0, 0,  6.0))
clone_tree("S02_Slab_3_Root", "S7B_St3",  G_S7B, (305.0,  15.0, 61.0), (0, 0,  6.0))
clone_tree("S02_Slab_4_Root", "S7B_St4",  G_S7B, (305.0,  15.0, 83.3), (0, 0,  6.0))
clone_tree("S03_Mini_Root",   "S7B_Mini", G_S7B, (295.0, -195.0, 2.0), (0, 0,  8.0))
clone_tree("S05_Max_Root",    "S7B_Max",  G_S7B, (510.0, -185.0, 2.45), (0, 0, -6.0))
clone_tree("S06_GDockS_Root", "S7B_GDS",  G_S7B, (560.0,  15.0,  1.2), (0, 0, -14.0))
clone_tree("S07_GDockD_Root", "S7B_GDD",  G_S7B, (785.0, -130.0, 1.2), (0, 0, -18.0))

log("All 8 V20 Konzept C scene hardware setups built!")

# ------------------------------------------------------------------------------
# Cameras & Cinematic Choreography
# ------------------------------------------------------------------------------
CAMS = {}
def add_camera(tag, lens_mm, fstop, keyframes):
    cd = bpy.data.cameras.new(f"Cam_{tag}")
    cd.lens = lens_mm
    cd.sensor_width = 36.0
    cd.clip_start = 0.008
    cd.clip_end = 40.0
    cam = bpy.data.objects.new(f"Cam_{tag}", cd)
    sc.collection.objects.link(cam)
    tgt = desk.mk_empty(sc, f"Aim_{tag}", (0, 0, 0))
    tr = cam.constraints.new('TRACK_TO')
    tr.target = tgt
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    if fstop > 0:
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = fstop
    for f, loc_m, aim_m in keyframes:
        key(cam, "location", f, loc_m)
        key(tgt, "location", f, aim_m)
    CAMS[tag] = cam
    return cam

# S1: Sweeping Desk Hero Establishing
add_camera("S1", 33.0, 6.3, [
    (1,   (-0.08, -1.28, 0.44), (0.14,  0.04, 0.14)),
    (130, ( 0.42, -1.32, 0.43), (0.16,  0.04, 0.13)),
])

# S2: Macro Hero of Konzept C 2.6mm Sculpted Rear-Step Shoulder & Flush Metallic Shield Retracting!
add_camera("S2", 50.0, 8.0, [
    (201, (0.64, -0.47, 0.175), (0.450, -0.095, 0.018)),
    (260, (0.48, -0.44, 0.220), (0.455, -0.092, 0.020)),
    (325, (0.39, -0.41, 0.255), (0.460, -0.090, 0.020)),
    (365, (0.38, -0.40, 0.260), (0.460, -0.090, 0.020)),
])

# S3: Interlocking 4-Slab Stacking (angled to highlight the puzzle-piece 2.6mm rear shoulder interlocking!)
add_camera("S3", 44.0, 8.0, [
    (401, (0.66, -0.64, 0.15), (0.475, -0.095, 0.045)),
    (540, (0.62, -0.72, 0.24), (0.485, -0.095, 0.062)),
    (565, (0.60, -0.72, 0.245), (0.485, -0.095, 0.062)),
])

# S4: Slab Max V20 locking onto Slab V20 + Slab Mini V20 ASRock
add_camera("S4", 40.0, 8.0, [
    (601, (0.62, -0.78, 0.23), (0.525, -0.10, 0.046)),
    (685, (0.55, -0.78, 0.22), (0.530, -0.10, 0.040)),
    (735, (0.52, -0.78, 0.22), (0.530, -0.10, 0.040)),
])

# S5A: GPU-Dock Single & Dual V20 Closed on Desk (Slab V20 ON TOP!)
add_camera("S5A", 38.0, 7.1, [
    (801, (0.30, -0.92, 0.26), (0.54, -0.08, 0.045)),
    (915, (0.76, -0.92, 0.28), (0.55, -0.08, 0.045)),
])

# S5B: Dual-V100-SXM2 Detailed 7-Layer Explosion
add_camera("S5B", 38.0, 0.0, [
    (1001, (0.76, -0.68, 0.22), (0.465, -0.060, 0.065)),
    (1126, (0.86, -0.82, 0.37), (0.465, -0.065, 0.145)),
    (1140, (0.86, -0.82, 0.37), (0.465, -0.065, 0.145)),
])

# S6: Extra Monitor & Desktop Showcase (Beat 1 Rear 27" Slab Display + Beat 2 Front Dual-Monitor)
add_camera("S6", 28.0, 8.0, [
    (1201, ( 1.04,  0.37, 0.30), (0.50,  0.06, 0.17)),
    (1285, ( 0.96,  0.40, 0.31), (0.50,  0.06, 0.17)),
    (1345, ( 1.08, -0.45, 0.38), (0.28,  0.12, 0.20)),
    (1410, ( 0.12, -1.28, 0.39), (0.14,  0.14, 0.21)),
])

# S7B: Grand Desk Finale
add_camera("S7B", 28.0, 8.0, [
    (1501, (0.14, -1.36, 0.46), (0.24, 0.02, 0.13)),
    (1620, (0.14, -1.54, 0.50), (0.34, 0.02, 0.13)),
])

for ob in list(bpy.data.objects) + list(bpy.data.materials):
    ad = getattr(ob, "animation_data", None)
    if ob.__class__.__name__ == "Material":
        ad = ob.node_tree.animation_data if ob.node_tree else None
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.easing = 'EASE_IN_OUT'

def activate_scene(tag):
    for k, grp in SCENE_GROUPS.items():
        vis = (k == tag)
        grp.hide_render = not vis
        grp.hide_viewport = not vis
        for ch in grp.children_recursive:
            ch.hide_render = not vis
            ch.hide_viewport = not vis
    uw_bs = env["mats"]["uw_screen"].node_tree.nodes["Principled BSDF"]
    uw_bs.inputs["Emission Strength"].default_value = 0.22 if tag == "S5B" else 1.50
    aim_map = {
        "S1":  (0.25, -0.05, 0.06),
        "S2":  (0.42, -0.11, 0.02),
        "S3":  (0.42, -0.09, 0.06),
        "S4":  (0.46, -0.10, 0.04),
        "S5A": (0.49, -0.08, 0.05),
        "S5B": (0.46, -0.06, 0.16),
        "S6":  (0.25,  0.10, 0.18),
        "S7B": (0.30,  0.00, 0.10),
    }
    env["light_aim"].location = aim_map.get(tag, (0.20, -0.04, 0.06))
    sc.camera = CAMS[tag]
    bpy.context.view_layer.update()

# ------------------------------------------------------------------------------
# Exact 3D->2D Callout Coordinates for Scene 5B Explosion (Frame 1132)
# ------------------------------------------------------------------------------
activate_scene("S5B")
sc.frame_set(1132)
bpy.context.view_layer.update()

M_s5b = s5b_holder.matrix_world
def proj_s5b(local_xyz_mm):
    wpt = M_s5b @ Vector((local_xyz_mm[0] * MM, local_xyz_mm[1] * MM, local_xyz_mm[2] * MM))
    u = world_to_camera_view(sc, CAMS["S5B"], wpt)
    return {"x": float(u.x), "y": float(1.0 - u.y)}

S5B_ANCHORS = [
    ("slab_top",   ( 45.0,  -40.0, 298.0)),
    ("lid",        (-75.0,  -75.0, 224.0)),
    ("heatsinks",  ( 42.0,  -30.0, 156.0)),
    ("fans",       (-45.0, -142.0, 134.0)),
    ("gpus",       ( 45.0,  -42.0,  93.0)),
    ("pcb",        ( 78.0,  -25.0,  50.0)),
    ("tub",        (-82.0,  -80.0,  22.0)),
]
LABELS = {"S5B": []}
for key_nm, pt_mm in S5B_ANCHORS:
    p2 = proj_s5b(pt_mm)
    LABELS["S5B"].append({"key": key_nm, "x": p2["x"], "y": p2["y"]})

with open(LABELS_OUT, "w", encoding="utf-8") as f:
    json.dump(LABELS, f, indent=2)

desk.configure_eevee_v19(sc, width=2560, height=1440, pct=PCT, samples=SAMPLES, fast_anim=False)
sc.frame_start = 1
sc.frame_end = 1620
activate_scene("S1")
sc.frame_set(125)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
log(f"Saved V20 master blend: {BLEND_OUT} ({os.path.getsize(BLEND_OUT)/1e6:.1f} MB)")

if MODE == "stills":
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    STILL_FRAMES = [
        ("S1",  125,  "still_S1_desk_hero.png"),
        ("S2",  230,  "still_S2a_shoulder_closed.png"),
        ("S2",  345,  "still_S2b_shoulder_open.png"),
        ("S3",  555,  "still_S3_4slab_interlock.png"),
        ("S4",  720,  "still_S4_max_and_mini.png"),
        ("S5A", 900,  "still_S5A_gpu_docks_closed.png"),
        ("S5B", 1132, "still_S5B_dual_sxm2_explosion.png"),
        ("S6",  1265, "still_S6a_display_rear_dock.png"),
        ("S6",  1405, "still_S6b_dual_monitors_front.png"),
        ("S7B", 1615, "still_S7B_desk_finale.png"),
    ]
    for tag, frm, fname in STILL_FRAMES:
        activate_scene(tag)
        sc.frame_set(frm)
        bpy.context.view_layer.update()
        out_p = os.path.join(STILL_DIR, fname)
        sc.render.filepath = out_p
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        log(f"Still {fname} (frame {frm}): {time.time() - t1:.1f}s")

log(f"DONE build_v20_desk_film.py in {time.time() - t_start:.1f}s!")
