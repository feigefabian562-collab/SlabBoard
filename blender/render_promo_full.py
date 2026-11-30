# -*- coding: utf-8 -*-
"""Komplettes Promo-Video in einer Szene: Titel -> Orbit -> Detail -> Familie -> Endcard.
720 Frames (30 s bei 24 fps), vier Kameras ueber Timeline-Marker, Belichtungs-Fades.
"""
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
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 720

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.012, 0.014, 0.018, 1)
bg.inputs[1].default_value = 0.28

def tw(name, base, metal, rough):
    m = bpy.data.materials.get(name)
    if not m: return
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = base
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough

tw("body", (0.020, 0.021, 0.025, 1), 0.65, 0.38)
tw("chamfer", (0.75, 0.77, 0.80, 1), 1.0, 0.12)
tw("gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)

# Panel-/Slab-Zentrum
dock = [o for o in scene.objects if o.type == "MESH" and o.name.lower().startswith("dock")]
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in dock:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
pc = (mn + mx) / 2
ps = mx - mn
print("Panel:", tuple(round(v*1000,1) for v in ps))

# Boden
bpy.ops.mesh.primitive_plane_add(size=10, location=(pc.x, pc.y, mn.z - 0.0006))
fl = bpy.context.object
fm = bpy.data.materials.new("Floor"); fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1)
fb.inputs["Roughness"].default_value = 0.30
fl.data.materials.append(fm)

# Titel
def text3d(body, size, loc, col=(0.92, 0.94, 1.0, 1), strength=1.2):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object
    t.data.body = body; t.data.size = size
    t.data.align_x = "CENTER"
    t.rotation_euler = (math.radians(90), 0, 0)
    m = bpy.data.materials.new("T"+body[:5]); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Emission Color"].default_value = col
    b.inputs["Emission Strength"].default_value = strength
    t.data.materials.append(m)
    return t

title = text3d("SLAB", 0.030, (pc.x, pc.y, mx.z + 0.060))
sub = text3d("NODE 1", 0.011, (pc.x, pc.y, mx.z + 0.040), (0.72, 0.75, 0.82, 1), 0.7)

# Licht
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((pc.x, pc.y, 0.05)) - l.location).to_track_quat('-Z', 'Y').to_euler()
    return l

area((0.42, -0.40, 0.62), 26, 1.0)
area((-0.55, -0.28, 0.42), 11, 1.4)
area((0.10, 0.52, 0.45), 13, 1.4)
area((0.0, -0.05, -0.45), 4, 1.6)

# Kameras
def cam_add(loc, target, lens=62):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens = lens
    c.rotation_euler = (Vector(target) - c.location).to_track_quat('-Z', 'Y').to_euler()
    return c

tgt = (pc.x, pc.y, mn.z + 0.03)
c1 = cam_add((pc.x + 0.02, pc.y - 0.55, mn.z + 0.30), (pc.x, pc.y, mn.z + 0.06), 70)   # Titel
c2 = cam_add((pc.x + 0.34, pc.y - 0.36, mn.z + 0.20), tgt, 60)                         # Orbit
c3 = cam_add((pc.x - 0.12, pc.y - 0.30, mn.z + 0.06), (pc.x - 0.12, pc.y - 0.02, mn.z + 0.03), 90)  # Detail Kante
c4 = cam_add((pc.x + 0.62, pc.y - 0.75, mn.z + 0.45), (pc.x + 0.12, pc.y, mn.z + 0.03), 52)         # Familie
c5 = cam_add((pc.x, pc.y - 0.50, mn.z + 0.22), (pc.x, pc.y, mn.z + 0.12), 80)          # Endcard

for name, frame, cam in (("Titel", 1, c1), ("Orbit", 121, c2), ("Detail", 301, c3),
                         ("Familie", 421, c4), ("Ende", 601, c5)):
    mk = scene.timeline_markers.new(name, frame=frame)
    mk.camera = cam

# Orbit: Pivot um das Produkt, Kamera 2 haengt daran
piv = bpy.data.objects.new("Piv", None)
scene.collection.objects.link(piv)
piv.location = (pc.x, pc.y, mn.z)
c2.parent = piv
c2.matrix_parent_inverse = piv.matrix_world.inverted()
piv.rotation_euler = (0, 0, math.radians(-30))
piv.keyframe_insert("rotation_euler", frame=121)
piv.rotation_euler = (0, 0, math.radians(150))
piv.keyframe_insert("rotation_euler", frame=300)

# Titel: erscheint und verschwindet
for ob in (title, sub):
    ob.scale = (0.001, 0.001, 0.001)
    ob.keyframe_insert("scale", frame=1)
    ob.scale = (1, 1, 1)
    ob.keyframe_insert("scale", frame=45)
    ob.keyframe_insert("scale", frame=560)
    ob.scale = (0.001, 0.001, 0.001)
    ob.keyframe_insert("scale", frame=600)

# Belichtungs-Fades
ex = scene.view_settings
for f, v in ((1, -6.0), (35, 0.0), (690, 0.0), (720, -6.0)):
    ex.exposure = v
    ex.keyframe_insert("exposure", frame=f)

# Ausgabe
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.filepath = os.path.join(OUT, "promo_full.mp4")
bpy.ops.render.render(animation=True)
print("fertig: promo_full.mp4")
