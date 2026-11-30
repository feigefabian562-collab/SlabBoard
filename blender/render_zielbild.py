# -*- coding: utf-8 -*-
"""Zielbild-Renderings: Slab mit Gehaeuse, Kuehlung und Board.
Erzeugt drei Ansichten: Hero (zusammengebaut), Innenleben (Deckel aus), Dock-Rueckseite.
"""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")
os.makedirs(OUT, exist_ok=True)

# Szene leeren
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 2000
scene.render.resolution_y = 1500
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"

# Welt
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.04, 0.045, 0.055, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

# Objekte sammeln
objs = [o for o in scene.objects if o.type in ("MESH", "EMPTY")]
mesh_objs = [o for o in scene.objects if o.type == "MESH"]
print("Objekte:", [o.name for o in objs][:20])

# Bounding Box der Meshes
mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
for o in mesh_objs:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], w[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], w[i]) for i in range(3)))
center = (mins + maxs) / 2
size = (maxs - mins)
print("BBox:", tuple(round(v, 3) for v in mins), tuple(round(v, 3) for v in maxs))
print("Groesse [mm]:", tuple(round(v * 1000, 1) for v in size))

# Lichter
def area(loc, energy, size_=1.0):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.size = size_
    d = (center - Vector(loc))
    l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return l

area((0.25, -0.25, 0.45), 260, 0.6)
area((-0.30, -0.15, 0.30), 120, 0.8)
area((0.0, 0.35, 0.25), 90, 1.0)

# Kamera-Helfer
def shoot(name, loc, target=None, lens=60, res=(2000, 1500)):
    tgt = Vector(target) if target else center
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.data.lens = lens
    d = tgt - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

# 1) Hero: 3/4 von schraeg oben
shoot("ziel_hero.png", (0.30, -0.34, 0.26), lens=55)

# 2) Innenleben: Deckel (Gehaeuse) ausblenden, Draufsicht schraeg
hidden = []
for o in scene.objects:
    n = o.name.lower()
    if "gehaeuse" in n or "gehause" in n or "case" in n or "deckel" in n:
        hidden.append(o)
print("ausgeblendet:", [o.name for o in hidden])
for o in hidden:
    o.hide_render = True
shoot("ziel_innen.png", (0.26, -0.30, 0.34), lens=55)

# 3) Rueckseite mit Dock-Platte
for o in hidden:
    o.hide_render = False
shoot("ziel_rueck.png", (0.0, -0.30, -0.30), lens=60)

print("fertig")
