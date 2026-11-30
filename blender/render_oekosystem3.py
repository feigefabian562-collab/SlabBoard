# -*- coding: utf-8 -*-
"""Oekosystem-Render v3: Slab auf dem Docking-Panel (flach, natuerliche Modellposition),
e-GPU daneben, OCuLink-Kabel, Studio-Licht."""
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
scene.render.resolution_x, scene.render.resolution_y = 2400, 1400
scene.view_settings.exposure = 0.0

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.022, 0.024, 0.030, 1)
bg.inputs[1].default_value = 0.30

def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

m_body = mat("E_Body", (0.022, 0.023, 0.027, 1), 0.55, 0.40)
m_edge = mat("E_Edge", (0.70, 0.72, 0.76, 1), 1.0, 0.15)
m_alu = mat("E_Alu", (0.50, 0.52, 0.55, 1), 1.0, 0.32)
m_dark = mat("E_Dark", (0.012, 0.013, 0.016, 1), 0.2, 0.6)

def box(name, size, loc, m, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = size
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = bevel
    o.modifiers["Bevel"].segments = 3
    return o

# Position des Slab-Panels bestimmen (Dock-Objekte = Panel)
dock = [o for o in scene.objects if o.type == "MESH" and o.name.lower().startswith("dock")]
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in dock:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
pc = (mn + mx) / 2
psize = mx - mn
print("Panel-BBox mm:", tuple(round(v*1000, 1) for v in psize), "Mitte:", tuple(round(v*1000, 1) for v in pc))

# ---- e-GPU rechts neben dem Panel ----
gpu_c = Vector((pc.x + psize.x/2 + 0.085, pc.y - 0.01, mn.z + 0.021))
box("GpuBody", (0.115, 0.200, 0.042), gpu_c, m_body, 0.006)
box("GpuEdge", (0.117, 0.202, 0.003), (gpu_c.x, gpu_c.y, gpu_c.z + 0.0215), m_edge, 0.001)
for i in range(2):
    y = -0.048 + i * 0.096
    bpy.ops.mesh.primitive_cylinder_add(radius=0.036, depth=0.005, location=(gpu_c.x, gpu_c.y + y, gpu_c.z + 0.0212))
    fan = bpy.context.object; fan.rotation_euler = (math.radians(90), 0, 0)
    fan.data.materials.append(m_dark)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.010, depth=0.006, location=(gpu_c.x, gpu_c.y + y, gpu_c.z + 0.0218))
    hub = bpy.context.object; hub.rotation_euler = (math.radians(90), 0, 0)
    hub.data.materials.append(m_alu)
# Statuslinie
box("GpuLed", (0.0018, 0.17, 0.0018), (gpu_c.x, gpu_c.y, gpu_c.z - 0.0215), mat("E_LED", (0.8, 0.9, 1.0, 1), 0.0, 0.2), 0.0002)

# ---- OCuLink-Kabel vom Panel zur e-GPU ----
bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0))
cu = bpy.context.object
cu.name = "OCuLink"
cu.data.bevel_depth = 0.0024
cu.data.bevel_resolution = 4
sp = cu.data.splines[0]
a = Vector((pc.x + psize.x/2 - 0.02, pc.y + 0.02, mn.z + 0.012))
b = Vector((gpu_c.x - 0.03, gpu_c.y + 0.02, gpu_c.z))
sp.bezier_points[0].co = a
sp.bezier_points[0].handle_right = a + Vector((0.06, 0.01, 0.01))
sp.bezier_points[1].co = b
sp.bezier_points[1].handle_left = b + Vector((-0.06, 0.0, 0.02))
cu.data.materials.append(m_dark)

# ---- Boden ----
bpy.ops.mesh.primitive_plane_add(size=8, location=(pc.x + 0.1, pc.y, mn.z - 0.0008))
fl = bpy.context.object
fl.data.materials.append(mat("E_Floor", (0.012, 0.013, 0.016, 1), 0.0, 0.30))

# ---- Licht ----
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((pc.x, pc.y, 0.05)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((pc.x + 0.42, pc.y - 0.62, 0.85), 26, 1.2)
area((pc.x - 0.60, pc.y - 0.40, 0.70), 11, 1.5)
area((pc.x + 0.12, pc.y + 0.62, 0.72), 13, 1.5)
area((pc.x, pc.y - 0.10, -0.45), 4, 1.8)

def shoot(name, loc, target, lens=50, res=(2400, 1400)):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

cx, cy, cz = pc.x + 0.10, pc.y, mn.z + 0.03
shoot("oeko_hero.png", (cx + 0.45, cy - 0.85, cz + 0.55), (cx, cy, cz), lens=52)
shoot("oeko_detail.png", (cx + 0.10, cy - 0.45, cz + 0.22), (cx + 0.05, cy, cz), lens=70)
print("fertig")
