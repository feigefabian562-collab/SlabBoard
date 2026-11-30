# -*- coding: utf-8 -*-
"""Produkt-Renderings des Slab: Gehaeuse mit LED-Ring, Zier-Rille, Logo-Platte.
Studio-Setup mit 3-Punkt-Licht, Bloom und vier Ansichten.
"""
import bpy, math, os
from mathutils import Vector

ROOT = r"."
GLB = os.path.join(ROOT, "blender", "Slab_V7.glb")
OUT = os.path.join(ROOT, "blender", "out")
os.makedirs(OUT, exist_ok=True)
MM = 0.001

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.film_transparent = False
scene.render.resolution_x, scene.render.resolution_y = 2400, 1600

try:
    scene.eevee.use_bloom = True
    scene.eevee.bloom_intensity = 0.06
    scene.eevee.bloom_threshold = 0.8
except Exception:
    pass

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.015, 0.017, 0.022, 1)
bg.inputs[1].default_value = 0.30

# Bounding box des Slab (ohne Dock/Display)
meshes = [o for o in scene.objects if o.type == "MESH"]
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], w[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], w[i]) for i in range(3)))
center = (mins + maxs) / 2
size = maxs - mins
print("BBox mm:", tuple(round(v*1000, 1) for v in size))

# --- Material-Feinschliff: gebuerstetes Alu fuer 'body'
def tweak(name, base, metal, rough, noise=0.0):
    m = bpy.data.materials.get(name)
    if not m:
        return
    b = m.node_tree.nodes.get("Principled BSDF")
    if not b:
        return
    b.inputs["Base Color"].default_value = base
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if noise > 0:
        tex = m.node_tree.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 900.0
        tex.inputs["Detail"].default_value = 2.0
        bump = m.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = noise
        m.node_tree.links.new(bump.inputs["Height"], tex.outputs["Fac"])
        m.node_tree.links.new(b.inputs["Normal"], bump.outputs["Normal"])

tweak("body", (0.020, 0.021, 0.025, 1), 0.65, 0.38, 0.04)
tweak("chamfer", (0.75, 0.77, 0.80, 1), 1.0, 0.12)
tweak("gold", (0.72, 0.44, 0.09, 1), 1.0, 0.22)
tweak("black", (0.008, 0.008, 0.010, 1), 0.05, 0.70)
tweak("steel", (0.45, 0.47, 0.50, 1), 1.0, 0.25)

# --- Zusatz-Details: LED-Ring vorn, Zier-Rille, Kante
# LED-Streifen an der Vorderkante (unter der Fase)
led_mat = bpy.data.materials.new("LED_White")
led_mat.use_nodes = True
lb = led_mat.node_tree.nodes["Principled BSDF"]
lb.inputs["Base Color"].default_value = (0.9, 0.95, 1.0, 1)
lb.inputs["Emission Color"].default_value = (0.75, 0.88, 1.0, 1)
lb.inputs["Emission Strength"].default_value = 6.0

def bar(name, sx, sy, sz, loc, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.dimensions = (sx, sy, sz)
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = 0.0004
    o.modifiers["Bevel"].segments = 2
    return o

# LED-Linie entlang der Vorderkante (y minimal)
bar("LED_Strip", 0.150, 0.0016, 0.0016, (center.x, mins.y + 0.0012, mins.z + 0.0045), led_mat)
# Zier-Rille (dunkler Streifen) ringsum knapp unter der Fase
groove = bpy.data.materials.new("Groove")
groove.use_nodes = True
gb = groove.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1)
gb.inputs["Roughness"].default_value = 0.9
z_g = maxs.z - 0.0032
bar("Groove_F", size[0] * 0.98, 0.0012, 0.0007, (center.x, mins.y + 0.0006, z_g), groove)
bar("Groove_B", size[0] * 0.98, 0.0012, 0.0007, (center.x, maxs.y - 0.0006, z_g), groove)

# --- Boden mit Reflexion
bpy.ops.mesh.primitive_plane_add(size=6, location=(center.x, center.y, mins.z - 0.0004))
fl = bpy.context.object
fm = bpy.data.materials.new("Floor")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1)
fb.inputs["Roughness"].default_value = 0.35
fl.data.materials.append(fm)

# --- Licht (Werte, die sich bewaehrt haben)
def area(loc, energy, size_):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.size = size_
    l.rotation_euler = (Vector(center) - l.location).to_track_quat('-Z', 'Y').to_euler()
    return l

area((0.42, -0.38, 0.50), 11.0, 1.0)
area((-0.50, -0.22, 0.32), 4.5, 1.3)
area((0.10, 0.48, 0.34), 6.0, 1.3)
area((0.0, -0.05, -0.40), 2.0, 1.5)

def shoot(name, loc, target=None, lens=72, res=(2400, 1600)):
    tgt = Vector(target) if target else Vector(center)
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.data.lens = lens
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", name)

# Vier Produktansichten
shoot("produkt_hero.png", (0.33, -0.35, 0.20), lens=68)
shoot("produkt_vorn.png", (0.02, -0.36, 0.05), lens=80)
shoot("produkt_seite.png", (0.38, 0.02, 0.06), lens=80)
shoot("produkt_detail.png", (0.02, -0.22, 0.14), (center.x, center.y - 0.02, center.z), lens=100)
print("fertig")
