# -*- coding: utf-8 -*-
"""Innenraum des Slab, massstabsgetreu aus Board- und Modellkoordinaten (R110).
Case 206x125x22, Board 157x119 bei x=-95.5..60.5, Luefter 3x40 rechts, Lamellen davor,
Kuehlerblock ueber dem Sockel, Akku unter dem Deckel.
"""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
OUT = os.path.join(ROOT, "blender", "out")
os.makedirs(OUT, exist_ok=True)
MM = 0.001

CASE_W, CASE_H, CASE_Z = 206.0, 125.0, 22.0
BX0 = -95.5          # Board linke Kante (case-x)
BY0 = 59.5           # Board obere Kante (case-y, y nach unten)
BW, BH = 157.1, 119.1

def P(xl, yl):
    return (BX0 + xl, BY0 - yl)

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
bg.inputs[0].default_value = (0.05, 0.055, 0.065, 1)
bg.inputs[1].default_value = 0.35

def mat(n, c, m=0.0, r=0.5, e=None):
    mm = bpy.data.materials.new(n); mm.use_nodes = True
    b = mm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = c
    b.inputs["Metallic"].default_value = m
    b.inputs["Roughness"].default_value = r
    if e:
        b.inputs["Emission Color"].default_value = e
        b.inputs["Emission Strength"].default_value = 1.8
    return mm

m_case = mat("Case", (0.03, 0.032, 0.038, 1), 0.6, 0.42)
m_pcb = mat("PCB", (0.012, 0.014, 0.017, 1), 0.05, 0.60)
m_chip = mat("Chip", (0.03, 0.032, 0.036, 1), 0.2, 0.45)
m_alu = mat("Alu", (0.58, 0.60, 0.63, 1), 1.0, 0.30)
m_cu = mat("Cu", (0.55, 0.22, 0.08, 1), 1.0, 0.26)
m_fan = mat("Fan", (0.05, 0.052, 0.058, 1), 0.2, 0.5)
m_conn = mat("Conn", (0.25, 0.26, 0.28, 1), 0.85, 0.32)
m_bat = mat("Bat", (0.10, 0.10, 0.11, 1), 0.1, 0.7)

def box(name, sx, sy, sz, cx, cy, cz, m, bevel=0.3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx*MM, cy*MM, cz*MM))
    o = bpy.context.object; o.name = name
    o.dimensions = (sx*MM, sy*MM, sz*MM)
    o.data.materials.append(m)
    if bevel > 0:
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers["Bevel"].width = bevel*MM
        o.modifiers["Bevel"].segments = 2
    return o

# Gehaeuse
box("Floor", CASE_W, CASE_H, 2.0, 0, 0, 1.0, m_case, 2.0)
wt = 2.5
box("W_N", CASE_W, wt, CASE_Z, 0, CASE_H/2 - wt/2, CASE_Z/2, m_case)
box("W_S", CASE_W, wt, CASE_Z, 0, -CASE_H/2 + wt/2, CASE_Z/2, m_case)
box("W_W", wt, CASE_H, CASE_Z, -CASE_W/2 + wt/2, 0, CASE_Z/2, m_case)
box("W_E", wt, CASE_H, CASE_Z, CASE_W/2 - wt/2, 0, CASE_Z/2, m_case)

# Board
box("PCB", BW, BH, 1.55, BX0 + BW/2, BY0 - BH/2, 2.78, m_pcb, 0.5)

def comp(name, xl, yl, w, h, z0, z1, m, bev=0.3):
    x, y = P(xl, yl)
    return box(name, w, h, z1 - z0, x, y, (z0+z1)/2, m, bev)

# Sockel + Kuehlerblock (Modellwerte: Steel-Block 60x96 bei (-64,-0.5))
comp("Socket", 36.0, 60.0, 56.0, 56.0, 3.6, 9.5, m_chip, 0.8)
comp("IHS", 36.0, 60.0, 40.0, 40.0, 9.5, 11.5, m_alu, 0.4)
box("CoolerBlock", 60.4, 96.4, 5.0, -64.0, -0.5, 16.5, m_alu, 0.8)
# Vapor-Chamber-Platte (Modell: 186x119 bei (6,3,0,5))
box("VapourPlate", 186.5, 118.8, 3.4, 6.3, 0.5, 18.7, m_alu, 0.6)
# Lamellen rechts (Modell: 41,5x118 bei (78,7,0,6))
for i in range(26):
    y = -58.0 + i * 4.7
    box("Fin%d" % i, 41.5, 1.6, 7.1, 78.7, y, 14.4, m_cu, 0.1)
# 3 Luefter (Modell: 40x120 bei (78,0,5) -> drei 40er)
for i in range(3):
    y = -40.0 + i * 40.0
    box("Fan%d" % i, 40.0, 40.0, 10.0, 78.0, y, 5.5, m_fan, 0.6)
    box("FanHub%d" % i, 14.0, 14.0, 10.2, 78.0, y, 5.5, m_alu, 0.4)
# Akku unter dem Deckel (Modell: 74x57 bei (11,8,-28))
box("Battery", 74.4, 57.0, 9.0, 11.8, -28.0, 15.8, m_bat, 1.5)

# Board-Bauteile an ihren echten Positionen
for i in range(6):
    comp("L%d" % (i+1), 17.0 + i*7.5, 20.2, 6.5, 6.5, 3.6, 8.0, m_chip, 0.3)
comp("DIMM_A", 115.0, 39.0, 80.0, 8.0, 3.6, 8.0, m_conn, 0.3)
comp("DIMM_B", 115.0, 18.2, 80.0, 8.0, 3.6, 8.0, m_conn, 0.3)
comp("M2_1", 74.5, 107.5, 10.0, 23.0, 3.6, 5.4, m_conn, 0.2)
comp("M2_2", 74.5, 84.0, 10.0, 23.0, 3.6, 5.4, m_conn, 0.2)
comp("WLAN", 90.0, 64.0, 10.0, 23.0, 3.6, 5.4, m_conn, 0.2)
comp("USB_C140", 70.0, 4.1, 12.0, 10.0, 3.6, 10.0, m_conn, 0.3)
comp("HDMI", 103.0, 6.6, 17.0, 10.0, 3.6, 10.0, m_conn, 0.3)
comp("OCuLink", 143.1, 6.5, 16.5, 8.0, 3.6, 9.0, m_conn, 0.3)
for i, xl in enumerate((20.3, 36.1, 51.8)):
    comp("USBA%d" % i, xl, 5.7, 15.0, 13.0, 3.6, 9.0, m_conn, 0.3)
comp("USBC_front", 24.0, 114.8, 11.0, 10.0, 3.6, 9.5, m_conn, 0.3)
comp("USBA_front", 51.0, 112.9, 15.0, 12.0, 3.6, 9.0, m_conn, 0.3)
comp("Audio", 36.0, 111.5, 11.0, 10.0, 3.6, 9.0, m_conn, 0.3)

def label(txt, x, y, z, size=3.4, col=(1.0, 0.85, 0.5, 1)):
    bpy.ops.object.text_add(location=(x*MM, y*MM, z*MM))
    t = bpy.context.object
    t.data.body = txt; t.data.size = size*MM; t.data.align_x = "CENTER"
    mm = bpy.data.materials.new("T"+txt[:5]); mm.use_nodes = True
    b = mm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Emission Color"].default_value = col
    b.inputs["Emission Strength"].default_value = 2.0
    t.data.materials.append(mm)

label("Gehaeuse 206 x 125 x 22 mm", 0, CASE_H/2 - 4, 24.0, 4.2)
label("Vapour-Chamber + Kupferlamellen", 30, 40, 21.0, 3.2)
label("3x Noctua NF-A4x10 (Abluft rechts)", 45, -50, 21.0, 3.2)
label("AM5-Sockel", P(36, 60)[0] - 10, P(36, 60)[1] - 30, 14.0, 3.0)
label("2x DDR5 SO-DIMM", P(115, 39)[0], P(115, 39)[1] + 14, 10.0, 3.0)
label("M.2 SSD + WLAN", P(80, 96)[0] - 6, P(80, 96)[1] - 8, 7.0, 3.0)
label("USB-C 140 W / HDMI / OCuLink", P(100, 6)[0], P(100, 6)[1] - 10, 11.5, 3.0)
label("USB-A", P(36, 5.7)[0], P(36, 5.7)[1] - 11, 10.5, 2.8)
label("USB-C / USB-A / Audio vorn", P(40, 116)[0], P(40, 116)[1] + 8, 10.5, 2.8)
label("Akku (unter dem Deckel)", 11.8, -28, 21.0, 3.0)
label("Board 157 x 119 mm, 8 Lagen, schwarz", -20, -58, 6.0, 3.2)

def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=(loc[0]*MM, loc[1]*MM, loc[2]*MM))
    l = bpy.context.object; l.data.energy = energy; l.data.size = size_*MM
    l.rotation_euler = (Vector((0, 0, 8*MM)) - Vector((loc[0]*MM, loc[1]*MM, loc[2]*MM))).to_track_quat('-Z', 'Y').to_euler()

area((30, -70, 300), 4.0, 90)
area((-90, 30, 220), 2.0, 90)
area((110, 60, 200), 1.4, 90)

cooling = [o for o in bpy.context.scene.objects if o.name.startswith(("Vapour", "Cooler", "Fin", "Fan"))]
print("Cooling-Objekte:", len(cooling))
for o in cooling:
    o.hide_render = True
bpy.context.view_layer.update()
bpy.ops.object.camera_add(location=(60*MM, -110*MM, 320*MM))
cam = bpy.context.object; cam.data.lens = 50
cam.rotation_euler = (Vector((0, 4*MM, 8*MM)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.filepath = os.path.join(OUT, "innen3_board.png")
bpy.ops.render.render(write_still=True)
print("gerendert: innen3_board.png")

for o in cooling:
    o.hide_render = False
for o in bpy.context.scene.objects:
    n = o.name
    if n.startswith(("L", "DIMM", "M2", "WLAN", "USB", "HDMI", "OCuLink", "Audio", "IHS", "Socket", "PCB", "Battery")) and o.type == "MESH":
        o.hide_render = True
bpy.context.view_layer.update()
bpy.ops.object.camera_add(location=(80*MM, -120*MM, 300*MM))
cam3 = bpy.context.object
cam3.data.lens = 50
cam3.rotation_euler = (Vector((0, 4*MM, 10*MM)) - cam3.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam3
scene.render.filepath = os.path.join(OUT, "innen3_kuehlung.png")
bpy.ops.render.render(write_still=True)
print("gerendert: innen3_kuehlung.png")

# Draufsicht orthografisch
bpy.ops.object.camera_add(location=(0, 0, 400*MM))
cam2 = bpy.context.object
cam2.data.type = "ORTHO"; cam2.data.ortho_scale = 0.230
cam2.rotation_euler = (0, 0, 0)
scene.camera = cam2
scene.render.filepath = os.path.join(OUT, "innen2_draufsicht.png")
bpy.ops.render.render(write_still=True)
print("gerendert: innen2_draufsicht.png")
