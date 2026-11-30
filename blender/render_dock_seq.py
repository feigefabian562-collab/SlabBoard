# -*- coding: utf-8 -*-
"""Dock-Sequenz: Der Slab schwebt vor dem Monitor und dockt magnetisch an.
Ablauf: 0-3 s Slab schwebt, 3-6 s Andocken mit leichtem Ueberschwingen, 6-12 s Orbit um das Dock.
240 Frames, 24 fps, 1920x1080, H.264.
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
scene.frame_start, scene.frame_end = 1, 240

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.018, 0.020, 0.026, 1)
bg.inputs[1].default_value = 0.28

# ---------- 1) Slab platzieren ----------
objs = [o for o in scene.objects if o.type == "MESH"]
for o in objs:
    if o.name.lower().startswith("dock"):
        o.hide_render = True
slab = [o for o in objs if not o.name.lower().startswith("dock")]

mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in slab:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
sc = (mn + mx) / 2
TARGET = Vector((0.0, 0.030, 0.37))
M = Matrix.Translation(TARGET) @ Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Translation(-sc)
for o in slab:
    o.matrix_world = M @ o.matrix_world

# Rig fuer die Flugbewegung
bpy.ops.object.empty_add(location=TARGET)
rig = bpy.context.object; rig.name = "SlabRig"
rig.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
for o in slab:
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()

# ---------- 2) Monitor bauen ----------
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

m_body = mat("M_Body", (0.022, 0.023, 0.027, 1), 0.55, 0.40)
m_edge = mat("M_Edge", (0.72, 0.74, 0.78, 1), 1.0, 0.13)
m_screen = mat("M_Screen", (0.006, 0.007, 0.010, 1), 0.05, 0.14, (0.09, 0.13, 0.20, 1), 0.30)
m_gold = mat("M_Gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)
m_alu = mat("M_Alu", (0.50, 0.52, 0.55, 1), 1.0, 0.32)

def box(name, size, loc, m, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = "MON_" + name
    o.scale = size
    o.data.materials.append(m)
    if bevel > 0:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers["Bevel"].width = bevel
        o.modifiers["Bevel"].segments = 3
    return o

W, H, T = 0.600, 0.340, 0.010
box("Panel", (W, T, H), (0, 0, TARGET.z), m_body, 0.004)
box("Screen", (W - 0.018, 0.0012, H - 0.016), (0, -T/2 - 0.0004, TARGET.z), m_screen, 0.0008)
box("EdgeT", (W, T, 0.0032), (0, 0, TARGET.z + H/2 - 0.0016), m_edge, 0.0008)
box("EdgeB", (W, T, 0.0032), (0, 0, TARGET.z - H/2 + 0.0016), m_edge, 0.0008)
box("EdgeL", (0.0032, T, H), (-W/2 + 0.0016, 0, TARGET.z), m_edge, 0.0008)
box("EdgeR", (0.0032, T, H), (W/2 - 0.0016, 0, TARGET.z), m_edge, 0.0008)
box("Stand", (0.060, 0.018, 0.185), (0, 0.004, 0.108), m_body, 0.005)
box("Base", (0.230, 0.150, 0.011), (0, 0.010, 0.0055), m_body, 0.004)
plate = Vector((-0.067, T/2 + 0.0016, TARGET.z + 0.0497))
box("DockPlate", (0.062, 0.0035, 0.014), plate, m_gold, 0.0008)
for sx in (-0.026, 0.026):
    for sz in (-0.004, 0.004):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=0.0016,
                                            location=(plate.x + sx, plate.y + 0.0024, plate.z + sz))
        o = bpy.context.object
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.materials.append(m_alu)

# Boden
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -0.0008))
bpy.context.object.data.materials.append(mat("M_Floor", (0.011, 0.012, 0.015, 1), 0.0, 0.30))

# Licht
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0, 0, TARGET.z)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((0.55, -0.85, 1.05), 30, 1.6)
area((-0.75, -0.55, 0.85), 14, 2.0)
area((0.15, 0.85, 0.95), 16, 2.0)
area((0.0, -0.10, -0.55), 5, 2.0)

# ---------- 3) Animation ----------
START = Vector((0.22, -0.42, -0.16))
rig.location = TARGET + START
rig.rotation_euler = (math.radians(6), math.radians(-10), 0)
rig.keyframe_insert("location", frame=1)
rig.keyframe_insert("rotation_euler", frame=1)
# Andocken mit Ueberschwingen
rig.location = TARGET + Vector((0.004, -0.006, 0.003))
rig.rotation_euler = (0, 0, 0)
rig.keyframe_insert("location", frame=80)
rig.keyframe_insert("rotation_euler", frame=80)
rig.location = TARGET
rig.keyframe_insert("location", frame=100)
rig.keyframe_insert("rotation_euler", frame=100)

# Kameras + Marker
def cam_add(loc, target, lens=50):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens = lens
    c.rotation_euler = (Vector(target) - c.location).to_track_quat('-Z', 'Y').to_euler()
    return c

c1 = cam_add((0.55, -0.85, 0.62), (0.10, 0.0, 0.36), 45)     # weit, Flug sichtbar
c2 = cam_add((0.35, -0.55, 0.48), (0.0, 0.03, 0.37), 60)     # Andocken
c3 = cam_add((0.72, 0.62, 0.60), (-0.02, 0.05, 0.37), 55)    # Rueckseite gedockt
for nm, fr, cam in (("Weit", 1, c1), ("Dock", 60, c2), ("Hinten", 150, c3)):
    scene.timeline_markers.new(nm, frame=fr).camera = cam

scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.filepath = os.path.join(OUT, "promo_dock.mp4")
bpy.ops.render.render(animation=True)
print("fertig: promo_dock.mp4")
