# -*- coding: utf-8 -*-
"""Design-Studie: Schnitt durch den Slab mit Board, Kuehlung, Lueftern und Beschriftung."""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
OUT = os.path.join(ROOT, "blender", "out")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -2.2
scene.render.resolution_x, scene.render.resolution_y = 2200, 1500

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.05, 0.055, 0.065, 1)
bg.inputs[1].default_value = 0.5

def mat(name, col, metal=0.0, rough=0.5, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = 1.5
    return m

m_case = mat("Case", (0.03, 0.032, 0.038, 1), 0.55, 0.42)
m_pcb = mat("PCB", (0.012, 0.014, 0.017, 1), 0.05, 0.60)       # schwarz
m_chip = mat("Chip", (0.02, 0.021, 0.024, 1), 0.15, 0.45)
m_alu = mat("Alu", (0.62, 0.64, 0.67, 1), 1.0, 0.30)
m_copper = mat("Copper", (0.58, 0.24, 0.09, 1), 1.0, 0.28)
m_gold = mat("Gold", (0.64, 0.38, 0.07, 1), 1.0, 0.25)
m_fan = mat("Fan", (0.02, 0.022, 0.026, 1), 0.1, 0.55)
m_glass = mat("Glass", (0.10, 0.12, 0.15, 1), 0.0, 0.08)

def box(name, size, loc, m, parent=None, bevel=0.0006):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = bevel
    o.modifiers["Bevel"].segments = 2
    if parent:
        o.parent = parent
    return o

def text(body, loc, size=0.006, rot=(math.radians(90), 0, 0), color=(1, 0.85, 0.55, 1)):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object
    t.data.body = body
    t.data.size = size
    t.data.align_x = "CENTER"
    t.rotation_euler = rot
    mm = bpy.data.materials.new("Txt")
    mm.use_nodes = True
    b = mm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Emission Color"].default_value = color
    b.inputs["Emission Strength"].default_value = 2.0
    t.data.materials.append(mm)
    return t

# ---- Gehaeuse (untere Schale, offen nach oben) ----
case_len, case_dep, case_h = 0.206, 0.125, 0.022
floor = box("CaseFloor", (case_len, case_dep, 0.002), (0, 0, 0.001), m_case)
wall_t = 0.0025
box("WallL", (wall_t, case_dep, case_h), (-case_len/2 + wall_t/2, 0, case_h/2), m_case)
box("WallR", (wall_t, case_dep, case_h), (case_len/2 - wall_t/2, 0, case_h/2), m_case)
box("WallF", (case_len, wall_t, case_h), (0, -case_dep/2 + wall_t/2, case_h/2), m_case)
box("WallB", (case_len, wall_t, case_h), (0, case_dep/2 - wall_t/2, case_h/2), m_case)

# ---- Board 157 x 119, 1,55 mm, schwarz ----
board = box("PCB", (0.157, 0.119, 0.00155), (0.0, 0.0, 0.0055), m_pcb)

# Sockel + Heatspreader
box("Socket", (0.042, 0.042, 0.004), (-0.045, 0.005, 0.0083), m_chip)
box("IHS", (0.040, 0.040, 0.001), (-0.045, 0.005, 0.0108), m_alu)

# Kuehler: Vapor Chamber + Lamellen
box("VaporChamber", (0.090, 0.090, 0.004), (-0.045, 0.005, 0.0133), m_alu)
for i in range(9):
    y = -0.040 + i * 0.010
    box("Fin%d" % i, (0.086, 0.0012, 0.0055), (-0.045, y, 0.0176), m_copper)

# 3 Luefter (40x40x10) an der Rueckseite
for i in range(3):
    x = -0.050 + i * 0.048
    box("Fan%d" % i, (0.040, 0.040, 0.010), (x, 0.038, 0.011), m_fan)
    box("FanHub%d" % i, (0.014, 0.014, 0.0102), (x, 0.038, 0.011), m_alu)

# Spannungswandler (VRM) links
for i in range(6):
    x = -0.078 + i * 0.008
    box("Vrm%d" % i, (0.007, 0.007, 0.004), (x, -0.040, 0.0083), m_chip)
# SO-DIMMs rechts
box("DimmA", (0.070, 0.006, 0.004), (0.050, -0.030, 0.0083), m_chip)
box("DimmB", (0.070, 0.006, 0.004), (0.050, -0.018, 0.0083), m_chip)
# M.2
box("M2_A", (0.060, 0.006, 0.002), (0.055, 0.020, 0.0073), m_chip)
box("M2_B", (0.060, 0.006, 0.002), (0.055, 0.030, 0.0073), m_chip)
# Akku
box("Battery", (0.060, 0.045, 0.006), (-0.060, -0.035, 0.0055), m_case)
# PWR-Modul (Netzteil)
box("PWR", (0.070, 0.040, 0.008), (0.055, -0.040, 0.006), m_pcb)
box("PWR_LM", (0.010, 0.010, 0.0045), (0.030, -0.040, 0.0122), m_chip)

# ---- Beschriftung ----
text("AM5-Sockel + Vapor-Chamber-Kuehler", (-0.045, 0.005, 0.026), 0.0045)
text("3x Noctua NF-A4x10 (Abluft hinten)", (0.010, 0.055, 0.020), 0.0045)
text("Board 157 x 119 mm, 8 Lagen, schwarz", (0.0, -0.060, 0.004), 0.0042)
text("VRM", (-0.075, -0.055, 0.010), 0.0038)
text("2x DDR5 SO-DIMM", (0.052, -0.045, 0.010), 0.0038)
text("PWR-Modul 5V/3V3/1V8", (0.055, -0.062, 0.010), 0.0038)
text("Gehaeuse 206 x 125 x 22 mm", (0.0, 0.070, 0.024), 0.0045)

# ---- Licht + Kamera ----
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_
    l.rotation_euler = (Vector((0, 0, 0.01)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area((0.20, -0.25, 0.40), 40, 0.8)
area((-0.25, -0.15, 0.30), 18, 1.0)
area((0.05, 0.25, 0.28), 22, 1.0)

bpy.ops.object.camera_add(location=(0.16, -0.24, 0.20))
cam = bpy.context.object
cam.data.lens = 55
cam.rotation_euler = (Vector((0, 0, 0.008)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.filepath = os.path.join(OUT, "ziel4_schnitt.png")
bpy.ops.render.render(write_still=True)
print("gerendert: ziel4_schnitt.png")

bpy.ops.object.camera_add(location=(0.0, -0.02, 0.36))
cam2 = bpy.context.object
cam2.data.lens = 50
cam2.rotation_euler = (Vector((0, 0, 0.01)) - Vector(cam2.location)).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam2
scene.render.filepath = os.path.join(OUT, "ziel4_draufsicht.png")
bpy.ops.render.render(write_still=True)
print("gerendert: ziel4_draufsicht.png")
