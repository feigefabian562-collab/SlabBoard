# -*- coding: utf-8 -*-
"""Zielbild-Renderings Slab: Hero, Innenleben (Deckel aus), Rueckseite/Dock, Ports.
Korrigierte Belichtung (die erste Serie war ueberbelichtet)."""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -1.2

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.02, 0.022, 0.028, 1)
bg.inputs[1].default_value = 0.12

meshes = [o for o in scene.objects if o.type == "MESH"]
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], w[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], w[i]) for i in range(3)))
center = (mins + maxs) / 2
print("BBox:", tuple(round(v, 3) for v in mins), tuple(round(v, 3) for v in maxs))

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.size = size_
    l.rotation_euler = (center - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return l

area((0.45, -0.40, 0.55), 9, 1.2)      # Key, weit weg
area((-0.55, -0.25, 0.35), 4, 1.5)     # Fill
area((0.15, 0.55, 0.40), 5, 1.5)       # Rim
area((0.0, -0.10, -0.55), 2.5, 1.5)      # von unten (Dock sichtbar)

# Boden (weiche Reflexion)
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0.02, mins.z - 0.001))
floor = bpy.context.object
m = bpy.data.materials.new("Floor")
m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.012, 0.013, 0.016, 1)
b.inputs["Roughness"].default_value = 0.55
floor.data.materials.append(m)

def shoot(name, loc, target=None, lens=65, res=(2000, 1500)):
    tgt = Vector(target) if target else center
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.data.lens = lens
    cam.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

# 1) Hero 3/4
shoot("ziel2_hero.png", (0.34, -0.36, 0.24), lens=60)
# 2) Front/Ports
shoot("ziel2_ports.png", (0.02, -0.40, 0.14), lens=45)
# 3) Innenleben: Deckel weg
hidden = []
for o in scene.objects:
    if o.type == "MESH" and any(k in o.name.lower() for k in ("gehaeuse__body", "gehaeuse__chamfer", "cube__body", "cube__chamfer", "gehaeuse__band", "cube__band")):
        hidden.append(o)
for o in hidden:
    o.hide_render = True
bpy.ops.object.light_add(type="POINT", location=(0.02, -0.02, 0.22))
ilen = bpy.context.object
ilen.data.energy = 12
ilen.data.shadow_soft_size = 0.08
bpy.context.view_layer.update()
print("ausgeblendet:", [o.name for o in hidden])
shoot("ziel2_innen.png", (0.22, -0.26, 0.42), lens=50)
# 4) Rueckseite mit Dock
for o in hidden:
    o.hide_render = False
bpy.context.view_layer.update()
shoot("ziel2_rueck.png", (0.10, 0.40, -0.30), lens=60)
print("fertig")
