# -*- coding: utf-8 -*-
"""Der komplette Promo-Film in einer Szene (ca. 36 s):
1) Titel  2) Orbit um den Slab  3) Flug zum Monitor + Andocken
4) Rueckseite/Familie  5) Spec-Karte  6) Endcard
864 Frames, 24 fps, 1920x1080, H.264.
"""
import bpy, math, os
from mathutils import Vector, Matrix

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 900

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.016, 0.018, 0.023, 1)
bg.inputs[1].default_value = 0.26

def mat(name, col, metal=0.0, rough=0.5, emit=None, st=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = st
    return m

def text3d(body, size, loc, col=(0.92, 0.94, 1.0, 1), st=1.4):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object
    t.data.body = body; t.data.size = size; t.data.align_x = "CENTER"
    t.rotation_euler = (math.radians(90), 0, 0)
    m = mat("T" + body[:6].replace(" ", ""), col, 0.0, 0.4, col, st)
    t.data.materials.append(m)
    return t

# ---------- Slab-Objekte ----------
objs = [o for o in scene.objects if o.type == "MESH"]
for o in objs:
    if o.name.lower().startswith("dock"):
        o.hide_render = False   # Panel bleibt sichtbar (Dock-Station)
slab = [o for o in objs if not o.name.lower().startswith("dock")]

mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in slab:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
slab_c = (mn + mx) / 2
print("Slab-Mitte:", tuple(round(v*1000, 1) for v in slab_c))

bpy.ops.object.empty_add(location=slab_c)
rig = bpy.context.object; rig.name = "SlabRig"
for o in slab:
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()

# Panel als Dock-Station: Bounding Box
pmn = Vector((1e9,)*3); pmx = Vector((-1e9,)*3)
for o in objs:
    if o.name.lower().startswith("dock"):
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            pmn = Vector((min(pmn[i], w[i]) for i in range(3)))
            pmx = Vector((max(pmx[i], w[i]) for i in range(3)))
panel_c = (pmn + pmx) / 2
print("Panel-Mitte:", tuple(round(v*1000, 1) for v in panel_c))

# ---------- Monitor (rechts versetzt) ----------
MON_X = 0.52
TZ = 0.37
m_body = mat("M_Body", (0.022, 0.023, 0.027, 1), 0.55, 0.40)
m_edge = mat("M_Edge", (0.72, 0.74, 0.78, 1), 1.0, 0.13)
m_screen = mat("M_Screen", (0.006, 0.007, 0.010, 1), 0.05, 0.14, (0.09, 0.13, 0.20, 1), 0.30)
m_gold = mat("M_Gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)
m_alu = mat("M_Alu", (0.50, 0.52, 0.55, 1), 1.0, 0.32)

def box(name, size, loc, m, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = size
    o.data.materials.append(m)
    if bevel > 0:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers["Bevel"].width = bevel
        o.modifiers["Bevel"].segments = 3
    return o

W, H, T = 0.600, 0.340, 0.010
box("MON_Panel", (W, T, H), (MON_X, 0, TZ), m_body, 0.004)
box("MON_Screen", (W - 0.018, 0.0012, H - 0.016), (MON_X, -T/2 - 0.0004, TZ), m_screen, 0.0008)
box("MON_EdgeT", (W, T, 0.0032), (MON_X, 0, TZ + H/2 - 0.0016), m_edge, 0.0008)
box("MON_EdgeB", (W, T, 0.0032), (MON_X, 0, TZ - H/2 + 0.0016), m_edge, 0.0008)
box("MON_EdgeL", (0.0032, T, H), (MON_X - W/2 + 0.0016, 0, TZ), m_edge, 0.0008)
box("MON_EdgeR", (0.0032, T, H), (MON_X + W/2 - 0.0016, 0, TZ), m_edge, 0.0008)
box("MON_Stand", (0.060, 0.018, 0.185), (MON_X, 0.004, 0.108), m_body, 0.005)
box("MON_Base", (0.230, 0.150, 0.011), (MON_X, 0.010, 0.0055), m_body, 0.004)
dock_plate = Vector((MON_X - 0.067, T/2 + 0.0016, TZ + 0.0497))
box("MON_DockPlate", (0.062, 0.0035, 0.014), dock_plate, m_gold, 0.0008)
for sx in (-0.026, 0.026):
    for sz in (-0.004, 0.004):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=0.0016,
                                            location=(dock_plate.x + sx, dock_plate.y + 0.0024, dock_plate.z + sz))
        bpy.context.object.rotation_euler = (math.radians(90), 0, 0)
        bpy.context.object.data.materials.append(m_alu)

# ---------- e-GPU links ----------
gpu_c = Vector((-0.52, -0.02, 0.031))
box("GPU_Body", (0.200, 0.115, 0.042), gpu_c, m_body, 0.006)
box("GPU_Edge", (0.202, 0.117, 0.003), (gpu_c.x, gpu_c.y, gpu_c.z + 0.0215), m_edge, 0.001)
for i in range(2):
    x = gpu_c.x - 0.048 + i * 0.096
    bpy.ops.mesh.primitive_cylinder_add(radius=0.036, depth=0.005, location=(x, gpu_c.y, gpu_c.z + 0.0212))
    bpy.context.object.data.materials.append(mat("GPU_Fan%d" % i, (0.012, 0.013, 0.016, 1), 0.2, 0.6))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.010, depth=0.006, location=(x, gpu_c.y, gpu_c.z + 0.0216))
    bpy.context.object.data.materials.append(m_alu)

# ---------- Boden + Licht ----------
bpy.ops.mesh.primitive_plane_add(size=12, location=(0.1, 0, -0.0008))
bpy.context.object.data.materials.append(mat("Floor", (0.010, 0.011, 0.013, 1), 0.0, 0.30))

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0.15, 0, 0.30)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((0.75, -1.05, 1.35), 70, 2.0)
area((-0.95, -0.65, 1.05), 32, 2.4)
area((0.20, 1.05, 1.15), 36, 2.4)
area((0.10, -0.10, -0.60), 10, 2.2)

# ---------- Deckel fuer die Kuehlungs-Szene ausblendbar machen ----------
LID = ("gehaeuse__body", "gehaeuse__chamfer", "gehaeuse__band", "cube__body", "cube__chamfer",
       "cube__band", "gehaeuse__druck", "cube__druck", "gehaeuse__steel", "gehaeuse__black",
       "gehaeuse__gold", "gehaeuse__ledw", "gehaeuse__glow", "gehaeuse__button", "gehaeuse__chip",
       "gehaeuse__flex", "gehaeuse__linktop")
lid = [o for o in scene.objects if o.type == "MESH" and any(k in o.name.lower() for k in LID)]
print("Deckel-Objekte:", len(lid))

# ---------- Titel + Spec-Texte ----------
title = text3d("SLAB", 0.032, (0.0, -0.02, 0.62))
sub = text3d("NODE 1", 0.012, (0.0, -0.02, 0.585), (0.72, 0.75, 0.82, 1), 0.8)
spec = text3d("35-45 W  ·  8 LAGEN HDI  ·  2x DDR5  ·  2x M.2", 0.0105, (MON_X, -0.02, 0.62),
              (0.85, 0.88, 0.95, 1), 1.0)
spec2 = text3d("USB4  ·  OCuLink  ·  HDMI  ·  3x USB-A", 0.0105, (MON_X, -0.02, 0.598),
               (0.65, 0.68, 0.75, 1), 0.8)

for ob, on, off in ((title, 1, 150), (sub, 1, 150), (spec, 712, 800), (spec2, 712, 800)):
    ob.scale = (0.001, 0.001, 0.001)
    ob.keyframe_insert("scale", frame=off)
    ob.scale = (1, 1, 1)
    ob.keyframe_insert("scale", frame=on)

# ---------- Slab-Flug ----------
TARGET = dock_plate + Vector((0, 0.016, 0))          # Andockpunkt am Monitor
rig.location = slab_c
rig.rotation_euler = (0, 0, 0)
rig.keyframe_insert("location", frame=1)
rig.keyframe_insert("location", frame=300)
# Flugbogen zum Monitor
rig.location = slab_c.lerp(TARGET, 0.4) + Vector((0.10, -0.16, 0.16))
rig.rotation_euler = (0, math.radians(-12), math.radians(8))
rig.keyframe_insert("location", frame=360)
rig.keyframe_insert("rotation_euler", frame=360)
rig.location = TARGET + Vector((0.004, -0.006, 0.003))
rig.rotation_euler = (math.radians(-90), 0, 0)
rig.keyframe_insert("location", frame=430)
rig.keyframe_insert("rotation_euler", frame=430)
rig.location = TARGET
rig.keyframe_insert("location", frame=455)

# ---------- Kameras ----------
def cam_add(loc, target, lens=50):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object; c.data.lens = lens
    c.rotation_euler = (Vector(target) - c.location).to_track_quat('-Z', 'Y').to_euler()
    return c

c_title = cam_add((0.0, -0.95, 0.62), (0.0, -0.02, 0.62), 60)
c_orbit = cam_add((0.36, -0.42, 0.30), (0.0, 0.0, 0.05), 55)
c_fly = cam_add((0.30, -1.05, 0.55), (0.28, 0.0, 0.28), 50)
c_docked = cam_add((MON_X + 0.42, 0.55, 0.62), (MON_X - 0.05, 0.05, 0.36), 52)
c_specs = cam_add((MON_X + 0.05, -0.95, 0.52), (MON_X, 0.0, 0.45), 50)
c_end = cam_add((0.55, -0.85, 0.45), (0.12, 0.0, 0.30), 50)

c_cool = cam_add((MON_X + 0.30, -0.22, 0.62), (MON_X - 0.05, 0.06, 0.40), 55)

# Deckel: sichtbar bis 588, aus 590-708, wieder an ab 710
for o in lid:
    o.hide_render = False
    o.keyframe_insert("hide_render", frame=588)
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=592)
    o.keyframe_insert("hide_render", frame=706)
    o.hide_render = False
    o.keyframe_insert("hide_render", frame=710)

for nm, fr, cam in (("Titel", 1, c_title), ("Orbit", 150, c_orbit), ("Flug", 300, c_fly),
                    ("Gedockt", 450, c_docked), ("Kuehlung", 592, c_cool),
                    ("Specs", 710, c_specs), ("Ende", 810, c_end)):
    scene.timeline_markers.new(nm, frame=fr).camera = cam

# Orbit-Bewegung fuer c_orbit
piv = bpy.data.objects.new("Piv", None)
scene.collection.objects.link(piv)
piv.location = (0, 0, 0.02)
c_orbit.parent = piv
c_orbit.matrix_parent_inverse = piv.matrix_world.inverted()
piv.rotation_euler = (0, 0, math.radians(-25))
piv.keyframe_insert("rotation_euler", frame=150)
piv.rotation_euler = (0, 0, math.radians(115))
piv.keyframe_insert("rotation_euler", frame=300)

# Fades
ex = scene.view_settings
for f, v in ((1, -7.0), (30, 0.0), (880, 0.0), (900, -7.0)):
    ex.exposure = v
    ex.keyframe_insert("exposure", frame=f)

scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.filepath = os.path.join(OUT, "promo_komplett.mp4")
bpy.ops.render.render(animation=True)
print("fertig: promo_komplett.mp4")
