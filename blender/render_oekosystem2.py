# -*- coding: utf-8 -*-
"""Oekosystem-Render v2: Monitor + Slab an der Rueckseite (Rig) + e-GPU.
Korrigiert: Slab-Rig mit Rotation, ausgewogene Beleuchtung, weite Rahmung.
"""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = 2400, 1500

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.025, 0.027, 0.033, 1)
bg.inputs[1].default_value = 0.35

def mat(name, col, metal=0.0, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = strength
    return m

m_body = mat("P_Body", (0.022, 0.023, 0.027, 1), 0.55, 0.40)
m_edge = mat("P_Edge", (0.70, 0.72, 0.76, 1), 1.0, 0.15)
m_screen = mat("P_Screen", (0.006, 0.007, 0.010, 1), 0.05, 0.15, (0.08, 0.11, 0.18, 1), 0.25)
m_gold = mat("P_Gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)
m_alu = mat("P_Alu", (0.50, 0.52, 0.55, 1), 1.0, 0.32)
m_dark = mat("P_Dark", (0.015, 0.016, 0.019, 1), 0.2, 0.55)

def box(name, size, loc, m, bevel=0.002, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.dimensions = size
    if rot:
        o.rotation_euler = rot
    o.data.materials.append(m)
    if bevel > 0:
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers["Bevel"].width = bevel
        o.modifiers["Bevel"].segments = 3
    return o

# ---- Monitor 600 x 340 mm, hoechste Kante 0.36 ----
MON_W, MON_H, MON_T = 0.600, 0.340, 0.010
zc = 0.37
box("MonBody", (MON_W, MON_T, MON_H), (0.0, 0.0, zc), m_body, 0.004)
box("MonScreen", (MON_W - 0.020, 0.001, MON_H - 0.018), (0.0, -0.0056, zc), m_screen, 0.0008)
box("MonEdgeT", (MON_W, MON_T, 0.0035), (0.0, 0.0, zc + MON_H/2 - 0.0018), m_edge, 0.0008)
box("MonEdgeB", (MON_W, MON_T, 0.0035), (0.0, 0.0, zc - MON_H/2 + 0.0018), m_edge, 0.0008)
box("Stand", (0.070, 0.020, 0.245), (0.0, 0.002, 0.122), m_body, 0.005)
box("StandBase", (0.240, 0.165, 0.012), (0.0, 0.010, 0.006), m_body, 0.005)

# ---- Dock-Platte auf der Rueckseite (y positiv) ----
plate_c = Vector((-0.067, MON_T/2 + 0.0015, zc + 0.0497))
box("DockPlate", (0.062, 0.004, 0.014), plate_c, m_gold, 0.0008)
for sx in (-0.026, 0.026):
    for sz in (-0.004, 0.004):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=0.0016,
                                            location=(plate_c.x + sx, plate_c.y + 0.0022, plate_c.z + sz))
        bpy.context.object.rotation_euler = (math.radians(90), 0, 0)
        bpy.context.object.data.materials.append(m_alu)

# ---- Slab-Objekte in ein Rig, senkrecht an die Rueckseite ----
slab = [o for o in scene.objects if o.type == "MESH" and not o.name.lower().startswith("dock")]
smn = Vector((1e9,)*3); smx = Vector((-1e9,)*3)
for o in slab:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        smn = Vector((min(smn[i], w[i]) for i in range(3)))
        smx = Vector((max(smx[i], w[i]) for i in range(3)))
sc = (smn + smx) / 2
print("Slab-BBox mm:", tuple(round(v*1000, 1) for v in (smx - smn)))

bpy.ops.object.empty_add(location=sc)
rig = bpy.context.object
rig.name = "SlabRig"
for o in slab:
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()
# Slab senkrecht stellen (Dicke nach +y), Mitte an die Dock-Platte
rig.rotation_euler = (math.radians(-90), 0, 0)
rig.location = plate_c + Vector((0, 0.012 + 0.0, 0))

# ---- e-GPU ----
gpu_c = Vector((0.42, -0.02, 0.075))
box("GpuBody", (0.130, 0.300, 0.048), gpu_c, m_body, 0.006)
box("GpuEdge", (0.132, 0.302, 0.003), (gpu_c.x, gpu_c.y, gpu_c.z + 0.0245), m_edge, 0.001)
for i in range(2):
    y = -0.070 + i * 0.145
    bpy.ops.mesh.primitive_cylinder_add(radius=0.047, depth=0.005, location=(gpu_c.x - 0.067, gpu_c.y + y, gpu_c.z))
    fan = bpy.context.object
    fan.rotation_euler = (0, math.radians(90), 0)
    fan.data.materials.append(m_dark)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.013, depth=0.006, location=(gpu_c.x - 0.069, gpu_c.y + y, gpu_c.z))
    hub = bpy.context.object
    hub.rotation_euler = (0, math.radians(90), 0)
    hub.data.materials.append(m_alu)

# ---- Boden ----
bpy.ops.mesh.primitive_plane_add(size=8, location=(0.15, 0.0, -0.001))
fl = bpy.context.object
fl.data.materials.append(mat("Floor", (0.012, 0.013, 0.016, 1), 0.0, 0.30))

# ---- Licht (weich, nicht ueberbelichtet) ----
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0.15, 0, 0.30)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((0.75, -0.85, 1.25), 90, 2.0)
area((-0.85, -0.55, 0.95), 40, 2.5)
area((0.25, 0.95, 1.05), 45, 2.5)
area((0.15, -0.10, -0.70), 10, 2.0)

def shoot(name, loc, target, lens=52, res=(2400, 1500)):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

shoot("oeko_hero.png", (0.55, -1.25, 0.75), (0.20, 0.02, 0.30), lens=50)
shoot("oeko_dock.png", (-0.35, -0.60, 0.50), (-0.07, 0.03, 0.42), lens=65)
print("fertig")
