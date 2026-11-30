# -*- coding: utf-8 -*-
"""Monitor-Design v2: Slab haengt korrekt an der Rueckseite (globale Matrix-Transformation,
kein Parent-Rig). Zwei Ansichten: Front (Screen) und Ruecken (Dock + Slab)."""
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
    o.scale = size
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = bevel
    o.modifiers["Bevel"].segments = 3
    return o

# Monitor
W, H, T = 0.600, 0.340, 0.010
zc = 0.20 + H/2
box("Panel", (W, T, H), (0, 0, zc), m_body, 0.004)
box("Screen", (W - 0.018, 0.0012, H - 0.016), (0, -T/2 - 0.0004, zc), m_screen, 0.0008)
box("EdgeT", (W, T, 0.0032), (0, 0, zc + H/2 - 0.0016), m_edge, 0.0008)
box("EdgeB", (W, T, 0.0032), (0, 0, zc - H/2 + 0.0016), m_edge, 0.0008)
box("EdgeL", (0.0032, T, H), (-W/2 + 0.0016, 0, zc), m_edge, 0.0008)
box("EdgeR", (0.0032, T, H), (W/2 - 0.0016, 0, zc), m_edge, 0.0008)
box("Stand", (0.060, 0.018, 0.185), (0, 0.004, 0.108), m_body, 0.005)
box("Base", (0.230, 0.150, 0.011), (0, 0.010, 0.0055), m_body, 0.004)

# Dock-Platte
plate = Vector((-0.067, T/2 + 0.0016, zc + 0.0497))
box("DockPlate", (0.062, 0.0035, 0.014), plate, m_gold, 0.0008)
for sx in (-0.026, 0.026):
    for sz in (-0.004, 0.004):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=0.0016,
                                            location=(plate.x + sx, plate.y + 0.0024, plate.z + sz))
        o = bpy.context.object
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.materials.append(m_alu)

# Slab-Objekte: Dock ausblenden, Rest per globaler Matrix an die Rueckseite haengen
objs = [o for o in scene.objects if o.type == "MESH"]
for o in objs:
    if o.name.lower().startswith("dock"):
        o.hide_render = True
slab = [o for o in objs if not o.name.lower().startswith("dock")]
gh = [o for o in slab if o.name.lower().startswith(("gehaeuse", "platine"))]
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in gh:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
sc = (mn + mx) / 2
print("Slab-Mitte:", tuple(round(v*1000, 1) for v in sc), "Groesse mm:", tuple(round(v*1000, 1) for v in (mx-mn)))

# Globale Transformation: um X um -90 Grad drehen (Dicke nach +Y), Mitte auf die Dock-Platte
target = plate + Vector((0.0, 0.016, 0.0))
M = Matrix.Translation(target) @ Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Translation(-sc)
for o in slab:
    o.matrix_world = M @ o.matrix_world
# Korrektur: gemessene Slab-Mitte exakt auf das Ziel legen
cmn = Vector((1e9,)*3); cmx = Vector((-1e9,)*3)
for o in slab:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        cmn = Vector((min(cmn[i], w[i]) for i in range(3)))
        cmx = Vector((max(cmx[i], w[i]) for i in range(3)))
delta = target - (cmn + cmx) / 2
for o in slab:
    o.matrix_world = Matrix.Translation(delta) @ o.matrix_world
print("Korrektur-Delta mm:", tuple(round(v*1000, 1) for v in delta))

# Boden
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -0.0008))
fl = bpy.context.object
fl.data.materials.append(mat("M_Floor", (0.011, 0.012, 0.015, 1), 0.0, 0.30))

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0, 0, 0.32)) - l.location).to_track_quat('-Z', 'Y').to_euler()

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

mon = bpy.data.objects.get("Panel")
if mon:
    bb = [mon.matrix_world @ Vector(c) for c in mon.bound_box]
    mn2 = Vector((min(v[i] for v in bb) for i in range(3)))
    mx2 = Vector((max(v[i] for v in bb) for i in range(3)))
    print("Panel-BBox:", tuple(round(v,3) for v in mn2), tuple(round(v,3) for v in mx2))
for o in slab[:3]:
    print("Slab-Objekt", o.name, tuple(round(v,3) for v in o.matrix_world.translation))
shoot("monitor_vorn.png", (0.0, -0.78, zc), (0.0, 0.0, zc), lens=50)
shoot("monitor_hinten.png", (0.62, 0.62, 0.62), (-0.05, 0.04, 0.36), lens=55)
print("fertig")
