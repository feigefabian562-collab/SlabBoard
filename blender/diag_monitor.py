# -*- coding: utf-8 -*-
"""Diagnose des Monitor-Aufbaus: Seitenansicht + harte Bounding-Box-Ausgabe.
Zeigt, ob der Slab wirklich HINTER dem Panel sitzt."""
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

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.25, 0.28, 0.34, 1)
bg.inputs[1].default_value = 1.0

def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

m_panel = mat("D_Panel", (0.85, 0.10, 0.10, 1), 0.0, 0.6)   # ROT = Monitor
m_slab = mat("D_Slab", (0.10, 0.35, 0.90, 1), 0.0, 0.6)     # BLAU = Slab

def box(name, size, loc, m, bevel=0.002):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = size
    o.data.materials.append(m)
    return o

# Monitor: 600 x 340 x 10, vertikal
W, H, T = 0.600, 0.340, 0.010
zc = 0.20 + H/2
panel = box("MON_Panel", (W, T, H), (0, 0, zc), m_panel)
print("MON-Panel loc:", tuple(round(v, 3) for v in panel.location), "dim:", tuple(round(v, 3) for v in panel.dimensions))

# Slab-Objekte einfaerben und hinter das Panel setzen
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
print("Slab-Mitte vorher:", tuple(round(v, 3) for v in sc), "Groesse:", tuple(round(v, 3) for v in (mx-mn)))

target = Vector((0.0, 0.030, zc))     # 30 mm hinter der Panel-Mitte
M = Matrix.Translation(target) @ Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Translation(-sc)
for o in slab:
    o.matrix_world = M @ o.matrix_world
    for mslot in o.material_slots:
        if mslot.material:
            mslot.material = m_slab

# Nachmessen
cmn = Vector((1e9,)*3); cmx = Vector((-1e9,)*3)
for o in slab:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        cmn = Vector((min(cmn[i], w[i]) for i in range(3)))
        cmx = Vector((max(cmx[i], w[i]) for i in range(3)))
print("Slab-BBox nachher:", tuple(round(v, 3) for v in cmn), tuple(round(v, 3) for v in cmx))
print("  -> Slab y-Mitte %.3f  vs  Panel y-Mitte 0.000 (Panel-Dicke %.3f)" % ((cmn.y+cmx.y)/2, T))

# Boden + Licht
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -0.001))
fl = bpy.context.object
fl.data.materials.append(mat("D_Floor", (0.3, 0.32, 0.36, 1), 0.0, 0.5))

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0, 0, 0.3)) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((1.2, -1.2, 1.5), 120, 2.0)
area((-1.2, -0.8, 1.2), 60, 2.0)

def shoot(name, loc, target, lens=50, res=(1600, 1000)):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

# Seitenansicht (von +X)
shoot("diag_seite.png", (1.30, 0.02, 0.40), (0.0, 0.02, 0.37), lens=60)
# Schraeg von hinten
shoot("diag_hinten.png", (0.75, 0.95, 0.55), (0.0, 0.03, 0.37), lens=50)
# Front
shoot("diag_vorn.png", (0.0, -1.05, 0.37), (0.0, 0.03, 0.37), lens=50)
print("fertig")
