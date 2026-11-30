# -*- coding: utf-8 -*-
"""Zusatz-Ansichten: Innenleben von oben (Deckel aus) und Dock-Rueckseite von unten."""
import bpy, os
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
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.03, 0.033, 0.04, 1)
bg.inputs[1].default_value = 0.35

meshes = [o for o in scene.objects if o.type == "MESH"]
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], w[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], w[i]) for i in range(3)))
center = (mins + maxs) / 2
print("BBox z:", round(mins.z, 4), round(maxs.z, 4))

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (center - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area((0.20, -0.20, 0.45), 22, 1.0)
area((-0.25, -0.10, 0.35), 10, 1.2)

def shoot(name, loc, target, lens=60, res=(2000, 1500)):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

# 1) Innenleben: Deckel-Objekte ausblenden, von oben schraeg
cover = [o for o in scene.objects if o.type == "MESH" and
         any(k in o.name.lower() for k in ("gehaeuse__body", "gehaeuse__chamfer", "gehaeuse__band",
                                           "cube__body", "cube__chamfer", "cube__band"))]
# zusaetzlich die grossen hellen Platten ueber dem Board (Pad-Steel) ausblenden
extra = [o for o in scene.objects if o.type == "MESH" and o.name in ("Platine__pad", "Platine__steel")]
for o in cover + extra:
    o.hide_render = True
print("ausgeblendet:", [o.name for o in cover + extra])
bpy.context.view_layer.update()
shoot("ziel3_innen_oben.png", (0.10, -0.22, 0.34), (center.x, center.y, center.z), lens=55)

# 2) Rueckseite/Dock von unten
for o in cover + extra:
    o.hide_render = False
bpy.context.view_layer.update()
area((0.0, 0.10, -0.40), 12, 1.2)
shoot("ziel3_dock.png", (0.06, 0.30, -0.32), center, lens=55)
print("fertig")
