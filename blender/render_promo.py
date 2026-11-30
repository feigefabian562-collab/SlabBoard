# -*- coding: utf-8 -*-
"""Promo-Animation: Slab auf Studio-Boden, Kamera-Orbit 180 Grad, 3D-Titel "SLAB".
Rendert direkt als H.264-MP4 (Blender-FFmpeg, kein externes ffmpeg noetig).
"""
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
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 24

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.012, 0.014, 0.018, 1)
bg.inputs[1].default_value = 0.25

meshes = [o for o in scene.objects if o.type == "MESH"]
mins = Vector((1e9,)*3); maxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], w[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], w[i]) for i in range(3)))
center = (mins + maxs) / 2

def tweak(name, base, metal, rough):
    m = bpy.data.materials.get(name)
    if not m:
        return
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = base
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough

tweak("body", (0.020, 0.021, 0.025, 1), 0.65, 0.38)
tweak("chamfer", (0.75, 0.77, 0.80, 1), 1.0, 0.12)
tweak("gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)

# Boden (Spiegel)
bpy.ops.mesh.primitive_plane_add(size=8, location=(center.x, center.y, mins.z - 0.0005))
fl = bpy.context.object
fm = bpy.data.materials.new("Floor")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1)
fb.inputs["Roughness"].default_value = 0.30
fl.data.materials.append(fm)

# 3D-Titel ueber dem Produkt
def text3d(body, size, loc, col=(0.92, 0.94, 1.0, 1), strength=1.0):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object
    t.data.body = body
    t.data.size = size
    t.data.align_x = "CENTER"
    t.rotation_euler = (math.radians(90), 0, 0)
    m = bpy.data.materials.new("T_" + body[:6])
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Emission Color"].default_value = col
    b.inputs["Emission Strength"].default_value = strength
    t.data.materials.append(m)
    return t

title = text3d("SLAB", 0.030, (center.x, center.y, maxs.z + 0.055))
sub = text3d("NODE 1", 0.011, (center.x, center.y, maxs.z + 0.035), (0.75, 0.78, 0.85, 1), 0.6)

# Licht
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.size = size_
    l.rotation_euler = (Vector(center) - l.location).to_track_quat('-Z', 'Y').to_euler()

area((0.45, -0.40, 0.55), 12.0, 1.0)
area((-0.55, -0.25, 0.35), 5.0, 1.3)
area((0.10, 0.50, 0.40), 6.5, 1.3)
area((0.0, -0.05, -0.45), 2.0, 1.6)

# Kamera + Orbit
bpy.ops.object.camera_add(location=(0.34, -0.36, 0.21))
cam = bpy.context.object
cam.data.lens = 62
scene.camera = cam

pivot = bpy.data.objects.new("Pivot", None)
scene.collection.objects.link(pivot)
pivot.location = (center.x, center.y, center.z)
cam.parent = pivot
cam.location = (0.34, -0.36, 0.21 - center.z)
cam.rotation_euler = (Vector(center) - cam.matrix_world.translation).to_track_quat('-Z', 'Y').to_euler()

# Frames: 240 (10 s), Orbit 200 Grad, Titel leicht rotierend
F0, F1 = 1, 240
pivot.rotation_euler = (0, 0, math.radians(-25))
pivot.keyframe_insert("rotation_euler", frame=F0)
pivot.rotation_euler = (0, 0, math.radians(175))
pivot.keyframe_insert("rotation_euler", frame=F1)
for ob in (title, sub):
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.keyframe_insert("rotation_euler", frame=F0)
    ob.rotation_euler = (math.radians(90), 0, math.radians(8))
    ob.keyframe_insert("rotation_euler", frame=F1)

scene.frame_start, scene.frame_end = F0, F1
# Ausgabe als MP4
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = os.path.join(OUT, "promo_slab.mp4")
bpy.ops.render.render(animation=True)
print("fertig: promo_slab.mp4")
