# -*- coding: utf-8 -*-
"""Innenraum-Visualisierung des Slab, massstabsgetreu aus den Board-Koordinaten.
Grundriss (Draufsicht, Deckel aus) + Schnitt (Hoehenstapel).
Board-lokale Koordinaten (x nach rechts, y nach unten) -> Blender (x, y aufwaerts).
"""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
OUT = os.path.join(ROOT, "blender", "out")
os.makedirs(OUT, exist_ok=True)

# ---- Masse in mm ----
BOARD_W, BOARD_H = 157.1, 119.1
CASE_W, CASE_H, CASE_Z = 206.0, 125.0, 22.0
CX = CASE_W / 2          # Case-Mitte
CY = CASE_H / 2
bx = CX - BOARD_W / 2    # Board-Ursprung (linke obere Ecke) im Case
by = CY - BOARD_H / 2

def P(xl, yl):
    """Board-lokale mm -> Case-mm (Ursprung Case-Mitte, y nach oben)."""
    return (bx + xl - CX, CY - (by + yl))

MM = 0.001
def V3(xmm, ymm, zmm):
    return (xmm * MM, ymm * MM, zmm * MM)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0
scene.render.resolution_x, scene.render.resolution_y = 2200, 1500
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.06, 0.065, 0.075, 1)
bg.inputs[1].default_value = 0.6

def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

m_case = mat("Case", (0.035, 0.038, 0.045, 1), 0.6, 0.40)
m_pcb = mat("PCB", (0.010, 0.012, 0.015, 1), 0.05, 0.62)
m_chip = mat("Chip", (0.025, 0.027, 0.031, 1), 0.20, 0.42)
m_alu = mat("Alu", (0.60, 0.62, 0.65, 1), 1.0, 0.28)
m_copper = mat("Copper", (0.56, 0.23, 0.09, 1), 1.0, 0.26)
m_gold = mat("Gold", (0.62, 0.37, 0.07, 1), 1.0, 0.24)
m_fan = mat("Fan", (0.02, 0.022, 0.026, 1), 0.1, 0.55)
m_conn = mat("Conn", (0.30, 0.31, 0.33, 1), 0.9, 0.30)

def box(name, size_mm, pos_mm, m, bevel=0.15):
    bpy.ops.mesh.primitive_cube_add(size=1, location=V3(*pos_mm))
    o = bpy.context.object
    o.name = name
    o.dimensions = (size_mm[0] * MM, size_mm[1] * MM, size_mm[2] * MM)
    o.data.materials.append(m)
    if bevel > 0:
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers["Bevel"].width = bevel * MM
        o.modifiers["Bevel"].segments = 2
    return o

def label(txt, xmm, ymm, zmm, size=3.0, color=(1.0, 0.86, 0.55, 1), rotz=0):
    bpy.ops.object.text_add(location=V3(xmm, ymm, zmm))
    t = bpy.context.object
    t.data.body = txt
    t.data.size = size * MM
    t.data.align_x = "CENTER"
    t.rotation_euler = (0, 0, rotz)
    mm = bpy.data.materials.new("T" + txt[:6]); mm.use_nodes = True
    b = mm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Emission Color"].default_value = color
    b.inputs["Emission Strength"].default_value = 2.2
    t.data.materials.append(mm)
    return t

# ------------------------------------------------------------------ Gehaeuse
z_floor = 1.0
box("CaseFloor", (CASE_W, CASE_H, 2.0), (0, 0, z_floor), m_case, bevel=2.0)
wt = 2.5
box("WallTop", (CASE_W, wt, CASE_Z), (0, CY - wt/2, CASE_Z/2), m_case)
box("WallBot", (CASE_W, wt, CASE_Z), (0, -CY + wt/2, CASE_Z/2), m_case)
box("WallL", (wt, CASE_H, CASE_Z), (-CX + wt/2, 0, CASE_Z/2), m_case)
box("WallR", (wt, CASE_H, CASE_Z), (CX - wt/2, 0, CASE_Z/2), m_case)

# ------------------------------------------------------------------ Board
z_pcb = 2.0 + 0.775
box("PCB", (BOARD_W, BOARD_H, 1.55), (0, 0, z_pcb), m_pcb, bevel=0.5)

def comp(name, xl, yl, w, h, z0, z1, m, bevel=0.2):
    x, y = P(xl, yl)
    return box(name, (w, h, z1 - z0), (x, y, (z0 + z1) / 2), m, bevel)

# Sockel + Heatspreader
comp("Socket", 36.0, 60.0, 56.0, 56.0, 3.6, 9.5, m_chip, bevel=0.8)
comp("IHS", 36.0, 60.0, 40.0, 40.0, 9.5, 11.5, m_alu, bevel=0.4)
# Kuehler: Vapor Chamber + Lamellen (ueber Sockel, Richtung Abluft)
comp("VapourChamber", 36.0, 60.0, 84.0, 84.0, 11.6, 15.0, m_alu, bevel=0.6)
for i in range(11):
    yl = 60.0 - 40.0 + i * 8.0
    comp("Fin%d" % i, 36.0, yl, 84.0, 1.2, 15.0, 20.2, m_copper, bevel=0.05)

# VRM (Induktoren + Controller) links oben
for i in range(6):
    comp("L%d" % (i+1), 17.0 + i * 7.5, 20.2, 6.5, 6.5, 3.6, 8.0, m_chip, bevel=0.3)
comp("U2", 4.5, 26.0, 6.3, 6.3, 3.6, 4.6, m_chip, bevel=0.2)
# DDR5-SO-DIMMs
comp("DIMM_A", 115.0, 39.0, 80.0, 8.0, 3.6, 8.0, m_conn, bevel=0.3)
comp("DIMM_B", 115.0, 18.2, 80.0, 8.0, 3.6, 8.0, m_conn, bevel=0.3)
# M.2 + WLAN
comp("M2_1", 74.5, 107.5, 10.0, 23.0, 3.6, 5.4, m_conn, bevel=0.2)
comp("M2_2", 74.5, 84.0, 10.0, 23.0, 3.6, 5.4, m_conn, bevel=0.2)
comp("WLAN", 90.0, 64.0, 10.0, 23.0, 3.6, 5.4, m_conn, bevel=0.2)
# Stecker an den Kanten
comp("USB_C_140W", 70.0, 4.1, 12.0, 10.0, 3.6, 10.0, m_conn, bevel=0.3)
comp("HDMI", 103.0, 6.6, 17.0, 10.0, 3.6, 10.0, m_conn, bevel=0.3)
comp("OCuLink", 143.1, 6.5, 16.5, 8.0, 3.6, 9.0, m_conn, bevel=0.3)
for i, xl in enumerate((20.3, 36.1, 51.8)):
    comp("USBA_%d" % i, xl, 5.7, 15.0, 13.0, 3.6, 9.0, m_conn, bevel=0.3)
comp("USB_C_front", 24.0, 114.8, 11.0, 10.0, 3.6, 9.5, m_conn, bevel=0.3)
comp("USBA_front", 51.0, 112.9, 15.0, 12.0, 3.6, 9.0, m_conn, bevel=0.3)
comp("Audio", 36.0, 111.5, 11.0, 10.0, 3.6, 9.0, m_conn, bevel=0.3)
comp("Power23", 131.1, 49.0, 6.0, 14.0, 3.6, 7.0, m_conn, bevel=0.2)
# Akku (Pouch unter dem Deckel, ueber dem Board-Rand hinaus)
box("Battery", (22.0, 108.0, 7.0), (-CX + 15.0, 0, 12.5), m_case, bevel=1.2)

# 3 Luefter als Abluft an der oberen Case-Kante
for i in range(3):
    x = -60.0 + i * 44.0
    box("Fan%d" % i, (40.0, 40.0, 10.0), (x, CY - 24.0, 15.5), m_fan, bevel=0.4)
    box("Hub%d" % i, (14.0, 14.0, 10.2), (x, CY - 24.0, 15.5), m_alu, bevel=0.3)

# Beschriftung
label("Gehaeuse 206 x 125 x 22 mm", 0, CY - 6.0, 23.5, 4.2)
label("AM5-Sockel + Vapour-Chamber-Kuehler (85 Lamellen)", 36.0 - CX + 8, 0, 21.0, 3.4)
label("3x Noctua NF-A4x10 (Abluft)", 0, CY - 46.0, 21.5, 3.6)
label("2x DDR5 SO-DIMM", P(115, 39)[0], P(115, 39)[1] + 14.0, 9.0, 3.2)
label("M.2 SSD + WLAN", P(80, 96)[0], P(80, 96)[1] - 6.0, 6.5, 3.2)
label("USB-C 140W", P(70, 4.1)[0], P(70, 4.1)[1] - 9.0, 10.5, 2.8)
label("HDMI", P(103, 6.6)[0], P(103, 6.6)[1] - 9.0, 10.5, 2.8)
label("OCuLink", P(143.1, 6.5)[0], P(143.1, 6.5)[1] - 8.0, 10.0, 2.8)
label("USB-A", P(36, 5.7)[0], P(36, 5.7)[1] - 10.0, 10.0, 2.8)
label("USB-C vorn / USB-A vorn / Audio", P(40, 118)[0], P(40, 118)[1] + 6.0, 10.0, 2.8)
label("Akku (Streifen links, unter dem Deckel)", -CX + 15.0, 0, 17.5, 3.0)
label("Board 157 x 119 mm, 8 Lagen, schwarz", 0, -CY + 9.0, 5.5, 3.4)

# Licht
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=V3(*loc))
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_ * MM
    l.rotation_euler = (Vector(V3(0, 0, 6)) - Vector(V3(*loc))).to_track_quat('-Z', 'Y').to_euler()

area((40, -60, 260), 3.0, 80)
area((-90, 20, 200), 1.4, 90)
area((120, 90, 180), 1.0, 90)

# Kamera: Grundriss schraeg von oben
bpy.ops.object.camera_add(location=V3(55, -95, 300))
cam = bpy.context.object
cam.data.lens = 45
cam.rotation_euler = (Vector(V3(0, 6, 8)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.filepath = os.path.join(OUT, "innen_grundriss.png")
bpy.ops.render.render(write_still=True)
print("gerendert: innen_grundriss.png")

# Kamera: Draufsicht orthografisch
bpy.ops.object.camera_add(location=V3(0, 0, 400))
cam2 = bpy.context.object
cam2.data.type = "ORTHO"
cam2.data.ortho_scale = 0.235
cam2.rotation_euler = (0, 0, 0)
scene.camera = cam2
scene.render.filepath = os.path.join(OUT, "innen_draufsicht.png")
bpy.ops.render.render(write_still=True)
print("gerendert: innen_draufsicht.png")
