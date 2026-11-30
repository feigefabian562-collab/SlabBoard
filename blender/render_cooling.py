# -*- coding: utf-8 -*-
"""Kuehlungs-Showcase: Deckel weg, Blick auf Board, Lamellen und Luefter.
Erst ein Testbild, dann (bei Gefallen) die Sequenz."""
import bpy, math, os, sys
from mathutils import Vector

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")
SEQ = "--seq" in sys.argv

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 24

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.016, 0.018, 0.023, 1)
bg.inputs[1].default_value = 0.30

# Nur den Innenraum zeigen: alles aus, dann Whitelist an
SHOW = ("kuehlung", "luefter", "platine", "akku", "kabel_luefter")
hidden = 0
for o in scene.objects:
    if o.type != "MESH":
        continue
    keep = any(k in o.name.lower() for k in SHOW)
    o.hide_render = not keep
    if not keep:
        hidden += 1
print("ausgeblendet:", hidden)

# Sichtbare Objekte: Bounding Box
vis = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in vis:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
c = (mn + mx) / 2
print("Innenraum-BBox mm:", tuple(round(v*1000, 1) for v in (mx-mn)))

# Boden + Licht (hell von oben fuer das Innere)
bpy.ops.mesh.primitive_plane_add(size=10, location=(c.x, c.y, mn.z - 0.001))
fl = bpy.context.object
m = bpy.data.materials.new("Floor"); m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.010, 0.011, 0.014, 1)
m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35
fl.data.materials.append(m)

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector(c) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((c.x + 0.28, c.y - 0.30, c.z + 0.45), 22, 0.7)     # hell von oben
area((c.x - 0.30, c.y - 0.20, c.z + 0.30), 9, 0.9)
area((c.x, c.y + 0.35, c.z + 0.25), 8, 0.9)

# Kamera: schraeg von oben
bpy.ops.object.camera_add(location=(c.x + 0.16, c.y - 0.26, c.z + 0.26))
cam = bpy.context.object
cam.data.lens = 55
cam.rotation_euler = (Vector((c.x, c.y, c.z)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

if SEQ:
    # langsamer Orbit fuer die Sequenz
    piv = bpy.data.objects.new("Piv", None)
    scene.collection.objects.link(piv)
    piv.location = (c.x, c.y, c.z)
    cam.parent = piv
    cam.matrix_parent_inverse = piv.matrix_world.inverted()
    piv.rotation_euler = (0, 0, math.radians(-20))
    piv.keyframe_insert("rotation_euler", frame=1)
    piv.rotation_euler = (0, 0, math.radians(60))
    piv.keyframe_insert("rotation_euler", frame=144)
    scene.frame_start, scene.frame_end = 1, 144
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = os.path.join(OUT, "promo_cooling.mp4")
    bpy.ops.render.render(animation=True)
    print("fertig: promo_cooling.mp4")
else:
    scene.render.filepath = os.path.join(OUT, "cooling_test.png")
    bpy.ops.render.render(write_still=True)
    print("gerendert: cooling_test.png")
