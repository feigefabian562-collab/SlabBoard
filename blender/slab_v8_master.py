# -*- coding: utf-8 -*-
"""SLAB V8 Master-Animation (Blender 4.4, EEVEE).

Inhalt:
  - V7-Modell importieren, Powerbank-Block (Akku) entfernen
  - Slab im Zentrum, Compute-Cubes und Desktop-Dock auf dem Tisch
  - Monitor (15,6") steht zentral; der Slab dockt per Magnet + Pogo-Pins
    an dessen Rueckseite (kein Stand, nicht klappbar)
  - GPU-Dock (OCuLink) mit Kabel
  - Kamerafahrt + Snap-Docking + Turntable, Studio-Licht, Bloom/SSR
Ausgabe: blender/out/slab_v8_animation.mp4 (1920x1080, 30 fps, 300 Frames)
Aufruf: blender -b --python slab_v8_master.py
"""
import bpy
import math
import mathutils

OUT = r".\blender\out"
GLB = r".\blender\Slab_V7.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------- Import
bpy.ops.import_scene.gltf(filepath=GLB)
depsgraph = bpy.context.evaluated_depsgraph_get()

def world_bbox(o):
    ev = o.evaluated_get(depsgraph)
    pts = [ev.matrix_world @ mathutils.Vector(c) for c in ev.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

# Interne Batterie bleibt im Slab (Sleep-Modus/kurzer Akkubetrieb) – NICHT entfernen.
print("Akku bleibt im Modell (interne 3S1P-Batterie)")

# Gruppen
def group(name):
    return [o for o in bpy.data.objects if o.name.split("__")[0] == name]

slab = []
for g in ("Gehaeuse", "Bodenplatte", "Platine", "Kuehlung", "Luefter", "Kabel_Luefter", "Akku"):
    slab += group(g)
cubes = group("Cube") + group("Cube_Boden") + group("Kabel_Antennen")
dock = group("Dock")

# ---------------------------------------------------------------- Slab-Rig
rig = bpy.data.objects.new("SLAB_RIG", None)
bpy.context.collection.objects.link(rig)
for o in slab:
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()

xs, ys, zs = [], [], []
for o in slab:
    x0, x1, y0, y1, z0, z1 = world_bbox(o)
    xs += [x0, x1]; ys += [y0, y1]; zs += [z0, z1]
print("Slab-BBox: x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
slab_z_max = max(zs)

# Cubes/Dock auf dem Tisch verteilen
def move_group(obs, dx, dy):
    for o in obs:
        o.location.x += dx
        o.location.y += dy
move_group(cubes, 0.45, -0.30)
move_group(dock, -0.42, -0.28)

# ---------------------------------------------------------------- Monitor
def mat(name, color, rough=0.35, metal=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = emit[0]
        bsdf.inputs["Emission Strength"].default_value = emit[1]
    return m, bsdf

alu_dark, _ = mat("AluDark", (0.045, 0.047, 0.055, 1), 0.30, 0.6)
gold, _ = mat("Gold", (0.85, 0.62, 0.18, 1), 0.25, 1.0)
gold_flash, gold_flash_bsdf = mat("GoldFlash", (0.85, 0.62, 0.18, 1), 0.25, 1.0, emit=((1.0, 0.85, 0.4, 1), 0.0))
magnet, _ = mat("Magnet", (0.20, 0.20, 0.22, 1), 0.45, 0.9)
screen, screen_bsdf = mat("Screen", (0.01, 0.02, 0.05, 1), 0.05, 0.0, emit=((0.02, 0.08, 0.22, 1), 1.2))
table_m, _ = mat("Table", (0.016, 0.017, 0.021, 1), 0.15, 0.0)
cable_m, _ = mat("Cable", (0.02, 0.02, 0.02, 1), 0.5, 0.0)
gpu_body, _ = mat("GpuBody", (0.05, 0.05, 0.06, 1), 0.3, 0.7)
gpu_accent, _ = mat("GpuAccent", (0.85, 0.62, 0.18, 1), 0.3, 1.0)
gpu_fan, _ = mat("GpuFan", (0.03, 0.03, 0.035, 1), 0.6, 0.2)

MW, MH, MT = 0.336, 0.226, 0.007   # Monitor 15,6" 16:10

mon = bpy.data.objects.new("Monitor", None)
bpy.context.collection.objects.link(mon)
mon.location = (0, 0, 0)
mon.rotation_euler = (0, 0, 0)

def box(parent, name, size, pos, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    o.data.materials.append(m)
    o.parent = parent
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = 0.004
    o.modifiers["Bevel"].segments = 4
    return o

panel = box(mon, "Panel", (MW, MH, MT), (0, MH / 2, 0), alu_dark)
scr = box(mon, "Screen", (MW - 0.018, MH - 0.018, 0.0012), (0, MH / 2, MT / 2 + 0.0006), screen)
# Dock-Kontaktplatte MUSS zu J22 passen:
# J22 real (106, 37,5) -> V7-Modellkoordinaten (106-173, 92,5-37,5) = (-67, 55) mm.
# Nach dem Andocken (Rig-Rotation -90 Grad X) landet J22 beim Monitor lokal bei
# x = -0,067 m, y = 0,0502 m (Rechnung siehe STATUS.md/Animation).
PLATE_X, PLATE_Y = -0.067, 0.0497
pogo = box(mon, "PogoPlatte", (0.062, 0.014, 0.0015), (PLATE_X, PLATE_Y, -0.001), gold_flash)

for i in range(4):
    mx = PLATE_X + (-0.026 + (i % 2) * 0.052)
    my = PLATE_Y + (0.004 if i < 2 else -0.004)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0032, depth=0.002, location=(mx, my, -0.0015))
    c = bpy.context.object
    c.name = "Magnet%d" % i
    c.data.materials.append(magnet)
    c.parent = mon
for i in range(25):
    px = PLATE_X + (-0.030 + i * 0.0025)
    py = PLATE_Y + (0.003 if i % 2 == 0 else -0.003)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0006, depth=0.0012, location=(px, py, -0.0015))
    p = bpy.context.object
    p.name = "Pogo%d" % i
    p.data.materials.append(gold)
    p.parent = mon

# Monitor steht auf dem Tisch: Unterkante auf z=0, leicht nach hinten geneigt
mon.location = (0, 0.06, 0.0)
mon.rotation_euler = (math.radians(88), 0, 0)

# ---------------------------------------------------------------- WLAN-Karte (M.2 2230)
# Reale Board-Position: (175, 97) auf F.Cu -> V7-Modellkoordinaten: (175-173, 92.5-97) mm
wl = bpy.data.objects.new("WLAN_CARD", None)
bpy.context.collection.objects.link(wl)
wl.parent = rig
wl.location = (0.0020, -0.0045, 0.0094)   # Meter, lokal zum Rig
wl.rotation_euler = (0, 0, 0)

def wbox(name, size, pos, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    o.data.materials.append(m)
    o.parent = wl
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = 0.0004
    o.modifiers["Bevel"].segments = 2
    return o

pcb_green = mat("PcbGreen", (0.05, 0.20, 0.09, 1), 0.45, 0.1)[0]
shield = mat("Shield", (0.72, 0.73, 0.75, 1), 0.30, 0.9)[0]
dark_chip = mat("ChipDark", (0.08, 0.08, 0.09, 1), 0.5, 0.2)[0]

wbox("WL_PCB", (0.030, 0.022, 0.0008), (0, 0, 0.0004), pcb_green)
wbox("WL_EDGE", (0.0008, 0.016, 0.00005), (-0.0146, 0, 0.00082), gold)
wbox("WL_SHIELD", (0.018, 0.014, 0.0009), (0.001, 0, 0.00125), shield)
bpy.ops.mesh.primitive_cylinder_add(radius=0.0006, depth=0.0008, location=(0.0115, -0.0038, 0.0012))
_ant = bpy.context.object
_ant.name = "WL_ANT1"
_ant.data.materials.append(shield)
_ant.parent = wl
bpy.ops.mesh.primitive_cylinder_add(radius=0.0006, depth=0.0008, location=(0.0115, 0.0038, 0.0012))
_ant2 = bpy.context.object
_ant2.name = "WL_ANT2"
_ant2.data.materials.append(shield)
_ant2.parent = wl
print("WLAN-Karte hinzugefuegt")

# ---------------------------------------------------------------- GPU-Dock
gpu = bpy.data.objects.new("GPU_DOCK", None)
bpy.context.collection.objects.link(gpu)
gpu.location = (0.55, -0.10, 0)
body = box(gpu, "GpuCase", (0.30, 0.12, 0.045), (0, 0, 0.0225), gpu_body)
card = box(gpu, "GpuCard", (0.26, 0.10, 0.008), (0, 0, 0.050), gpu_accent)
fan1 = box(gpu, "GpuFan1", (0.075, 0.075, 0.006), (-0.07, 0, 0.050), gpu_fan)
fan2 = box(gpu, "GpuFan2", (0.075, 0.075, 0.006), (0.07, 0, 0.050), gpu_fan)

# Kabel (OCuLink) vom GPU-Dock zum Slab
def cable(p0, p1):
    bpy.ops.curve.primitive_bezier_curve_add()
    cu = bpy.context.object
    cu.name = "OcuCable"
    cu.data.dimensions = "3D"
    cu.data.resolution_u = 24
    cu.data.bevel_depth = 0.0018
    cu.data.materials.append(cable_m)
    s = cu.data.splines[0]
    s.bezier_points[0].co = mathutils.Vector(p0)
    s.bezier_points[0].handle_right = mathutils.Vector((p0[0], p0[1], p0[2] + 0.08))
    s.bezier_points[1].co = mathutils.Vector(p1)
    s.bezier_points[1].handle_left = mathutils.Vector((p1[0], p1[1], p1[2] + 0.08))
    return cu

cu = cable((0.55, -0.10, 0.045), (0.05, 0.072, 0.10))
cu.hide_viewport = True
cu.hide_render = True

# ---------------------------------------------------------------- Tisch
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -0.001))
table = bpy.context.object
table.name = "Table"
table.dimensions = (3.2, 2.2, 1)
table.data.materials.append(table_m)

# ---------------------------------------------------------------- Licht
def area(name, loc, size, energy, color, rot=(0, 0, 0)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.name = name
    l.data.energy = energy
    l.data.color = color
    l.data.size = size
    l.rotation_euler = rot
    return l

if bpy.context.scene.world is None:
    bpy.context.scene.world = bpy.data.worlds.new("World")
world = bpy.context.scene.world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.008, 0.009, 0.014, 1)
bg.inputs[1].default_value = 0.6

area("Key", (0.7, -0.7, 0.75), 0.5, 600, (1.0, 0.96, 0.88), (math.radians(-45), 0, math.radians(40)))
area("Rim", (-0.8, 0.5, 0.6), 0.4, 350, (1.0, 0.75, 0.42), (math.radians(55), 0, math.radians(-35)))
area("Fill", (-0.5, -0.6, 0.35), 0.5, 120, (0.7, 0.8, 1.0), (math.radians(60), 0, 0))
area("Top", (0, 0, 0.9), 0.8, 250, (0.9, 0.92, 1.0), (math.radians(-90), 0, 0))

# ---------------------------------------------------------------- Kamera
bpy.ops.object.camera_add(location=(0.0, -0.85, 0.42))
cam = bpy.context.object
cam.name = "Cam"
bpy.context.scene.camera = cam
cam.rotation_euler = (math.radians(64), 0, 0)

# ---------------------------------------------------------------- Animation
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 300
scene.render.fps = 30

def kf(o, attr, frame, value, interp="BEZIER"):
    setattr(o, attr, value)
    o.keyframe_insert(data_path=attr, frame=frame)
    for fcurve in o.animation_data.action.fcurves:
        if fcurve.data_path == attr:
            for k in fcurve.keyframe_points:
                if abs(k.co[0] - frame) < 0.5:
                    k.interpolation = interp

# Slab fliegt ein und dockt an der Monitorrueckseite.
# Dock-Ebene = Gehaeuse-RUECKSEITE (V7-Modell z = -5 mm), nicht die Platine (z 7,8):
# Panel-Rueckseite liegt bei y ~= 0,067 m -> Rig-y = 0,067 - (-0,005) = 0,072 m.
rig_start = mathutils.Vector((0.85, 0.15, 0.45))
rig_hover = mathutils.Vector((0.0, 0.105, 0.105))
rig_dock = mathutils.Vector((0.0, 0.072, 0.105))
rig.location = rig_start
rig.rotation_euler = (math.radians(-90), 0, math.radians(14))
rig.keyframe_insert(data_path="location", frame=1)
rig.keyframe_insert(data_path="rotation_euler", frame=1)

rig.location = rig_hover
rig.rotation_euler = (math.radians(-90), 0, math.radians(4))
rig.keyframe_insert(data_path="location", frame=80)
rig.keyframe_insert(data_path="rotation_euler", frame=80)

rig.location = rig_dock
rig.rotation_euler = (math.radians(-90), 0, 0)
rig.keyframe_insert(data_path="location", frame=115)
rig.keyframe_insert(data_path="rotation_euler", frame=115)

# Snap: minimales Ueberschwingen
rig.location = rig_dock + mathutils.Vector((-0.0015, 0, 0))
rig.keyframe_insert(data_path="location", frame=122)
rig.location = rig_dock
rig.keyframe_insert(data_path="location", frame=132)

# Kabel erscheint nach dem Docken
cu.hide_viewport = True
cu.hide_render = True
cu.keyframe_insert(data_path="hide_render", frame=1)
cu.hide_render = False
cu.keyframe_insert(data_path="hide_render", frame=150)

# Kamera: Anfahrt, Push-In, Orbit
cam.location = (0.0, -0.95, 0.55)
cam.rotation_euler = (math.radians(62), 0, 0)
cam.keyframe_insert(data_path="location", frame=1)
cam.keyframe_insert(data_path="rotation_euler", frame=1)
cam.location = (0.0, -0.80, 0.42)
cam.rotation_euler = (math.radians(66), 0, 0)
cam.keyframe_insert(data_path="location", frame=60)
cam.keyframe_insert(data_path="rotation_euler", frame=60)
cam.location = (0.0, -0.72, 0.38)
cam.keyframe_insert(data_path="location", frame=140)
cam.keyframe_insert(data_path="rotation_euler", frame=140)
# Orbit
cam.location = (0.20, -0.72, 0.42)
cam.rotation_euler = (math.radians(63), 0, math.radians(-16))
cam.keyframe_insert(data_path="location", frame=220)
cam.keyframe_insert(data_path="rotation_euler", frame=220)
cam.location = (0.34, -0.70, 0.46)
cam.rotation_euler = (math.radians(60), 0, math.radians(-30))
cam.keyframe_insert(data_path="location", frame=300)
cam.keyframe_insert(data_path="rotation_euler", frame=300)

# Easing weich
for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "BEZIER"
for fc in rig.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "BEZIER"

# ---------------------------------------------------------------- Glow-Effekte
# Dock-Flash (Goldblitz am Pogo-Kontakt)
e = gold_flash_bsdf.inputs["Emission Strength"]
for fr, v in ((1, 0.0), (116, 0.0), (121, 12.0), (128, 4.0), (138, 0.0)):
    e.default_value = v
    e.keyframe_insert("default_value", frame=fr)
# Screen-On: Der Monitor erwacht nach dem Andocken
s = screen_bsdf.inputs["Emission Strength"]
for fr, v in ((1, 0.4), (140, 0.4), (160, 2.6), (300, 2.2)):
    s.default_value = v
    s.keyframe_insert("default_value", frame=fr)

# ---------------------------------------------------------------- PWR-Modul (V8.1)
# 60 x 35 mm Netzteil-Board, liegt neben dem Slab am Tisch (Verkabelung ueber TP5/6/8/9)
pw = bpy.data.objects.new("PWR_MODULE", None)
bpy.context.collection.objects.link(pw)
pw.location = (-0.205, 0.075, 0.0)
pw.rotation_euler = (0, 0, math.radians(-12))

def pbox(name, size, pos, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    o.data.materials.append(m)
    o.parent = pw
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = 0.0006
    o.modifiers["Bevel"].segments = 2
    return o

pbox("PWR_PCB", (0.060, 0.035, 0.0016), (0, 0, 0.0008), pcb_green)
pbox("PWR_LM", (0.010, 0.010, 0.0045), (-0.018, 0.008, 0.0030), dark_chip)
pbox("PWR_L", (0.010, 0.010, 0.0055), (0.000, 0.008, 0.0035), dark_chip)
pbox("PWR_D", (0.004, 0.003, 0.002), (-0.008, -0.006, 0.0018), shield)
pbox("PWR_C1", (0.008, 0.008, 0.0105), (-0.024, -0.008, 0.0060), alu_dark)
pbox("PWR_U2", (0.006, 0.0035, 0.0018), (0.020, -0.009, 0.0017), dark_chip)
pbox("PWR_J1", (0.022, 0.006, 0.004), (-0.026, 0.014, 0.0020), alu_dark)

# Verbindungskabel zum Slab (4-adrig, flach)
cu2 = cable((-0.185, 0.070, 0.008), (-0.115, 0.055, 0.020))
cu2.name = "PwrCable"
cu2.data.bevel_depth = 0.0012
cu2.hide_render = True
cu2.keyframe_insert(data_path="hide_render", frame=1)
cu2.hide_render = False
cu2.keyframe_insert(data_path="hide_render", frame=70)

# ---------------------------------------------------------------- Showcase-Callouts
def callout(text, loc, size=0.013, color=(1.0, 0.86, 0.55, 1.0)):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object
    t.data.body = text
    t.data.size = size
    t.data.align_x = "CENTER"
    t.rotation_euler = (math.radians(90), 0, 0)
    m = bpy.data.materials.new("Callout_" + str(len(bpy.data.materials)))
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Alpha"].default_value = 0.0
    try:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = 1.4
    except Exception:
        pass
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    t.data.materials.append(m)
    return bsdf


def fade(bsdf, fr_in, fr_out):
    a = bsdf.inputs["Alpha"]
    for fr, v in ((fr_in, 0.0), (fr_in + 9, 1.0), (fr_out - 9, 1.0), (fr_out, 0.0)):
        a.default_value = v
        a.keyframe_insert("default_value", frame=fr)


b1 = callout("SLAB V8   ·   8-LAYER   ·   BLACK PCB", (0.0, -0.12, 0.225), 0.0135)
fade(b1, 22, 72)
b2 = callout("MAGNETIC POGO DOCK   ·   25 PINS", (0.0, -0.12, 0.170), 0.0125)
fade(b2, 126, 174)
b3 = callout("INTERNAL 3S1P BATTERY   ·   SLEEP-SAFE", (0.0, -0.12, 0.115), 0.0115)
fade(b3, 228, 294)

# ---------------------------------------------------------------- Render
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.film_transparent = False
scene.eevee.taa_render_samples = 64
for attr, val in (("use_bloom", True), ("bloom_intensity", 0.05),
                  ("use_ssr", True), ("use_shadows", True),
                  ("use_raytracing", True)):
    try:
        setattr(scene.eevee, attr, val)
    except Exception:
        pass
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = OUT + r"\slab_v8_animation.mp4"

import os
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=r".\blender\Slab_V8_Master.blend")
print("RENDERE ...")
bpy.ops.render.render(animation=True)
print("FERTIG:", scene.render.filepath)
