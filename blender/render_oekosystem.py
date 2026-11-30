# -*- coding: utf-8 -*-
"""Oekosystem-Render: Monitor mit Docking-Platte, Slab angedockt, e-GPU daneben.
Der Slab kommt aus Slab_V7.glb (Dock-Objekt wird ausgeblendet, Monitor ist neu modelliert).
"""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")
MM = 0.001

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
bg.inputs[0].default_value = (0.02, 0.022, 0.028, 1)
bg.inputs[1].default_value = 0.28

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

m_body = mat("P_Body", (0.022, 0.023, 0.027, 1), 0.6, 0.38)
m_edge = mat("P_Edge", (0.72, 0.74, 0.78, 1), 1.0, 0.14)
m_screen = mat("P_Screen", (0.004, 0.005, 0.007, 1), 0.1, 0.12, (0.10, 0.14, 0.22, 1), 0.35)
m_gold = mat("P_Gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)
m_alu = mat("P_Alu", (0.55, 0.57, 0.60, 1), 1.0, 0.30)
m_dark = mat("P_Dark", (0.015, 0.016, 0.019, 1), 0.2, 0.6)

def box(name, size, loc, m, bevel=0.002, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.dimensions = size
    o.data.materials.append(m)
    if rot:
        o.rotation_euler = rot
    if bevel > 0:
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers["Bevel"].width = bevel
        o.modifiers["Bevel"].segments = 3
    return o

# ---- Monitor (600 x 340 x 10 mm, 16:9) ----
MON_W, MON_H, MON_T = 0.600, 0.340, 0.010
mon_c = Vector((0.0, 0.0, 0.36))
box("MonBody", (MON_W, MON_H, MON_T), mon_c, m_body, 0.004,
    rot=(math.radians(90), 0, 0))
box("MonScreen", (MON_W - 0.020, MON_H - 0.018, 0.001), (mon_c.x, mon_c.y - 0.0052, mon_c.z),
    m_screen, 0.001, rot=(math.radians(90), 0, 0))
box("MonEdge", (MON_W, 0.0035, MON_T), (mon_c.x, mon_c.y + 0.0055, mon_c.z + MON_H/2 - 0.0018), m_edge, 0.0008)
box("MonEdge2", (MON_W, 0.0035, MON_T), (mon_c.x, mon_c.y + 0.0055, mon_c.z - MON_H/2 + 0.0018), m_edge, 0.0008)
# Standfuss
box("Stand", (0.070, 0.020, 0.240), (0.0, -0.005, 0.12), m_body, 0.006)
box("StandBase", (0.230, 0.160, 0.012), (0.0, -0.005, 0.006), m_body, 0.005)
box("StandEdge", (0.0705, 0.0210, 0.006), (0.0, -0.005, 0.238), m_edge, 0.001)

# ---- Dock-Platte auf der Monitor-Rueckseite ----
box("DockPlate", (0.062, 0.014, 0.004), (-0.067, 0.0095, mon_c.z + 0.0497), m_gold, 0.001)
for sx in (-0.026, 0.026):
    for sz in (-0.004, 0.004):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.0015,
                                            location=(-0.067 + sx, 0.0108, mon_c.z + 0.0497 + sz))
        c = bpy.context.object
        c.data.materials.append(m_alu)

# ---- Slab: Dock-Objekte ausblenden, Rest = Slab ----
slab_objs = []
for o in list(scene.objects):
    if o.type == "MESH" and (o.name.lower().startswith("dock")):
        o.hide_render = True
    elif o.type == "MESH":
        slab_objs.append(o)

# Slab-Bounding Box
smn = Vector((1e9,)*3); smx = Vector((-1e9,)*3)
for o in slab_objs:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        smn = Vector((min(smn[i], w[i]) for i in range(3)))
        smx = Vector((max(smx[i], w[i]) for i in range(3)))
sc = (smn + smx) / 2
print("Slab BBox mm:", tuple(round(v*1000, 1) for v in (smx - smn)))

# Slab an die Monitor-Rueckseite setzen (flach, mit der Dock-Platte verbunden)
off = Vector((-0.067, 0.030, mon_c.z + 0.0497)) - Vector((sc.x, sc.y, sc.z))
for o in slab_objs:
    o.location += off

# ---- e-GPU (300 x 130 x 45 mm) ----
gpu_c = Vector((0.40, 0.02, 0.075))
box("GpuBody", (0.130, 0.300, 0.045), gpu_c, m_body, 0.006)
box("GpuEdge", (0.132, 0.302, 0.003), (gpu_c.x, gpu_c.y, gpu_c.z + 0.023), m_edge, 0.001)
for i in range(2):
    y = -0.070 + i * 0.145
    bpy.ops.mesh.primitive_cylinder_add(radius=0.048, depth=0.006, location=(gpu_c.x - 0.066, gpu_c.y + y, gpu_c.z))
    fan = bpy.context.object
    fan.rotation_euler = (0, math.radians(90), 0)
    fan.data.materials.append(m_dark)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=0.007, location=(gpu_c.x - 0.068, gpu_c.y + y, gpu_c.z))
    hub = bpy.context.object
    hub.rotation_euler = (0, math.radians(90), 0)
    hub.data.materials.append(m_alu)
box("GpuLed", (0.002, 0.240, 0.002), (gpu_c.x, gpu_c.y, gpu_c.z - 0.023), m_gold, 0.0004)

# OCuLink-Kabel Slab -> e-GPU (Bezier)
bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0))
cu = bpy.context.object
cu.data.bevel_depth = 0.0022
cu.data.bevel_resolution = 3
pts = [(-0.010, 0.085, mon_c.z - 0.05), (0.10, 0.13, 0.20), (0.30, 0.10, 0.10), (gpu_c.x - 0.04, gpu_c.y, gpu_c.z + 0.02)]
sp = cu.data.splines[0]
sp.bezier_points[0].co = Vector(pts[0])
sp.bezier_points[0].handle_right = Vector(pts[0]) + Vector((0.03, 0.02, -0.02))
sp.bezier_points[1].co = Vector(pts[3])
sp.bezier_points[1].handle_left = Vector(pts[3]) + Vector((-0.05, -0.02, 0.01))
cu.data.materials.append(m_dark)

# Boden
bpy.ops.mesh.primitive_plane_add(size=6, location=(0.1, 0, -0.001))
fl = bpy.context.object
fm = mat("Floor", (0.010, 0.011, 0.013, 1), 0.0, 0.32)
fl.data.materials.append(fm)

# Licht
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0, 0, 0.25)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((0.55, -0.55, 0.95), 55, 1.2)
area((-0.65, -0.35, 0.70), 22, 1.5)
area((0.20, 0.65, 0.80), 26, 1.5)
area((0.10, -0.10, -0.60), 8, 1.6)

def shoot(name, loc, target, lens=55, res=(2400, 1500)):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

shoot("oeko_hero.png", (0.30, -1.05, 0.62), (0.18, 0.05, 0.28), lens=50)
shoot("oeko_dock.png", (-0.42, -0.55, 0.55), (-0.08, 0.03, 0.42), lens=60)
print("fertig")
