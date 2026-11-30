# -*- coding: utf-8 -*-
"""Verifiziert die Dock-Geometrie im gespeicherten Blender-Szenenzustand (Frame 150)."""
import bpy
import mathutils

bpy.ops.wm.open_mainfile(filepath=r".\blender\Slab_V8_Master.blend")
bpy.context.scene.frame_set(150)
dg = bpy.context.evaluated_depsgraph_get()

rig = bpy.data.objects.get("SLAB_RIG")
mon = bpy.data.objects.get("Monitor")
pogo = bpy.data.objects.get("PogoPlatte")
print("Rig:", rig, "| Monitor:", mon, "| PogoPlatte:", pogo)
if not (rig and mon and pogo):
    raise SystemExit("Objekte fehlen")

rig_m = rig.evaluated_get(dg).matrix_world
print("Rig world:", [round(v, 4) for v in rig_m.translation])

# Gehaeuse-Rueckseite (V7-Modell z=-5mm) in Weltkoordinaten
back = rig_m @ mathutils.Vector((0.0, 0.0, -0.005))
# J22 auf der Platine (Modellkoordinaten, z=7.8mm)
j22 = rig_m @ mathutils.Vector((-0.067, 0.055, 0.0078))
print("Gehaeuse-Rueckseite (Welt): %.4f %.4f %.4f" % (back.x, back.y, back.z))
print("J22-Punkt         (Welt): %.4f %.4f %.4f" % (j22.x, j22.y, j22.z))

# Pogo-Platte Weltposition
pogo_w = pogo.evaluated_get(dg).matrix_world.translation
print("Pogo-Platte       (Welt): %.4f %.4f %.4f" % (pogo_w.x, pogo_w.y, pogo_w.z))

# Erwartung: Platte auf gleicher x/z wie J22 (Dock-Flaeche), y an der Gehaeuserueckseite
print("Delta Platte zu J22: dx=%.1f mm, dz=%.1f mm" % ((pogo_w.x - j22.x) * 1000, (pogo_w.z - j22.z) * 1000))
print("Abstand Rueckseite zu Platte: %.1f mm" % ((pogo_w.y - back.y) * 1000))
