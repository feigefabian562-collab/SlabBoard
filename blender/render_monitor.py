# -*- coding: utf-8 -*-
"""Monitor-Design: 600x340x10-Panel, Standfuss, goldene Dock-Platte auf der Rueckseite,
Slab daran angedockt. Zwei Ansichten: Front und Rueckseite."""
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
scene.view_settings.exposure = 0.0
scene.render.resolution_x, scene.render.resolution_y = 2400, 1400

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.020, 0.022, 0.028, 1)
bg.inputs[1].default_value = 0.30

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
    o = bpy.context.object; o.name = name
    o.dimensions = size
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = bevel
    o.modifiers["Bevel"].segments = 3
    return o

# Panel 600 x 340 x 10, Unterkante 0.20
W, H, T = 0.600, 0.340, 0.010
zc = 0.20 + H/2
box("Panel", (W, T, H), (0, 0, zc), m_body, 0.004)
box("Screen", (W - 0.018, 0.0012, H - 0.016), (0, -T/2 - 0.0002, zc), m_screen, 0.0008)
box("EdgeT", (W, T, 0.0032), (0, 0, zc + H/2 - 0.0016), m_edge, 0.0008)
box("EdgeB", (W, T, 0.0032), (0, 0, zc - H/2 + 0.0016), m_edge, 0.0008)
box("EdgeL", (0.0032, T, H), (-W/2 + 0.0016, 0, zc), m_edge, 0.0008)
box("EdgeR", (0.0032, T, H), (W/2 - 0.0016, 0, zc), m_edge, 0.0008)
# Fuss
box("Stand", (0.060, 0.018, 0.185), (0, 0.004, 0.108), m_body, 0.005)
box("Base", (0.230, 0.150, 0.011), (0, 0.010, 0.0055), m_body, 0.004)
box("StandEdge", (0.061, 0.019, 0.004), (0, 0.004, 0.199), m_edge, 0.0008)

# Dock-Platte auf der Rueckseite
plate = Vector((-0.067, T/2 + 0.0016, zc + 0.0497))
box("DockPlate", (0.062, 0.0035, 0.014), plate, m_gold, 0.0008)
for sx in (-0.026, 0.026):
    for sz in (-0.004, 0.004):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=0.0016,
                                            location=(plate.x + sx, plate.y + 0.0022, plate.z + sz))
        o = bpy.context.object
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.materials.append(m_alu)

# Slab: Dock-Panel-Objekte ausblenden, Rest hinter den Monitor haengen
objs = [o for o in scene.objects if o.type == "MESH"]
slab = [o for o in objs if not o.name.lower().startswith("dock")]
for o in objs:
    if o.name.lower().startswith("dock"):
        o.hide_render = True
# Slab-Mitte aus den Gehaeuse-Objekten
gh = [o for o in slab if o.name.lower().startswith(("gehaeuse", "platine"))]
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in gh:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
sc = (mn + mx) / 2
print("Slab-Mitte:", tuple(round(v*1000,1) for v in sc))

bpy.ops.object.empty_add(location=sc)
rig = bpy.context.object; rig.name = "SlabRig"
for o in slab:
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()
# senkrecht an die Rueckseite
rig.rotation_euler = (math.radians(-90), 0, 0)
rig.location = plate + Vector((0.0, 0.017, 0.0))

# Boden
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -0.0008))
fl = bpy.context.object
fl.data.materials.append(mat("M_Floor", (0.011, 0.012, 0.015, 1), 0.0, 0.30))

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0, 0, 0.30)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((0.55, -0.85, 1.05), 30, 1.6)
area((-0.75, -0.55, 0.85), 14, 2.0)
area((0.15, 0.85, 0.95), 16, 2.0)
area((0.0, -0.10, -0.55), 5, 2.0)

def shoot(name, loc, target, lens=55, res=(2400, 1400)):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

shoot("monitor_vorn.png", (0.35, -0.85, 0.52), (0.0, 0.0, 0.33), lens=55)
shoot("monitor_hinten.png", (0.55, 0.70, 0.55), (-0.03, 0.03, 0.36), lens=55)
print("fertig")
