# -*- coding: utf-8 -*-
"""
SlabBoard V21 — Photorealistischer 4K Cycles Path-Tracing Hero-Render (3840 x 2160)
des realen 1:1 maßgetreuen Slab V20 (Konzept C — Sculpted Rear-Step Shoulder) auf einem
realistischen dunklen Walnuss-Architektur-Schreibtisch + anthrazitfarbener Filz-Deskmat.
WICHTIG: Veraendert KEINE Koordinaten der S01_SlabClosed_*-Baugruppe (0,000 mm Drift!).
Stattdessen werden Tisch, Licht und 85-mm-f/8-Kamera exakt relativ zur Baugruppe platziert.
"""
import os, time
import bpy
from mathutils import Vector

REPO = r"."
SRC_BLEND = os.path.join(REPO, "blender", "v20_cases", "Slab_V20_ConceptC.blend")
OUT_PNG = os.path.join(REPO, "out", "v21", "Slab_V21_4K_Photorealistic_Hero.png")
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
sc = bpy.context.scene

# 1. Gesamten Objekt-Baum unter S01_SlabClosed_Root (inkl. Slab_V20_Deckel, Bodenplatte, Gravur_SLAB!) behalten!
root = bpy.data.objects.get("S01_SlabClosed_Root")
assert root is not None, "S01_SlabClosed_Root nicht gefunden!"

def collect_descendants(obj, out_set):
    out_set.add(obj)
    for ch in obj.children:
        collect_descendants(ch, out_set)

keep_set = set()
collect_descendants(root, keep_set)
# Ancestor-Empty behalten, damit World-Matrix 100,000% identisch bleibt!
p = root.parent
while p is not None:
    keep_set.add(p)
    p = p.parent

keep_objs = [o for o in keep_set if o.type in ("MESH", "FONT")]
for ob in list(bpy.data.objects):
    if ob not in keep_set:
        bpy.data.objects.remove(ob, do_unlink=True)

bpy.context.view_layer.update()
min_v = Vector((1e9, 1e9, 1e9))
max_v = Vector((-1e9, -1e9, -1e9))
for ob in keep_objs:
    if ob.type not in ("MESH", "FONT"):
        continue
    for corner in ob.bound_box:
        wc = ob.matrix_world @ Vector(corner)
        for i in range(3):
            min_v[i] = min(min_v[i], wc[i])
            max_v[i] = max(max_v[i], wc[i])

center = (min_v + max_v) * 0.5
size = max_v - min_v
z_floor = min_v.z
print(f"[4K HERO] Slab V20 bounds: {size.x*1000:.1f} x {size.y*1000:.1f} x {size.z*1000:.1f} mm | center=({center.x:.4f},{center.y:.4f},{center.z:.4f}) z_min={z_floor:.4f}", flush=True)

# 2. Feine perlgestrahlte Eloxal-Mikrostruktur als subtiler Normal-Bump (Base Color & Look 100% original!)
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        continue
    mname = mat.name.lower()
    if any(k in mname for k in ("obsidian", "body", "shell", "dark", "case", "satin", "gunmetal", "shield", "anod", "alu")):
        if not bsdf.inputs["Normal"].is_linked:
            texcoord = nt.nodes.new("ShaderNodeTexCoord")
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 1400.0
            noise.inputs["Detail"].default_value = 6.0
            noise.inputs["Roughness"].default_value = 0.62
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.018
            bump.inputs["Distance"].default_value = 0.00025
            nt.links.new(texcoord.outputs["Object"], noise.inputs["Vector"])
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# 3. Realistischer dunkler amerikanischer Walnuss-Tisch + feine Merino-Filz-Deskmat (exakt auf z_floor!)
def make_walnut_mat():
    m = bpy.data.materials.new("Real_Walnut_Desk")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 14.0, 1.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 6.8
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Scale"].default_value = 2.2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.022, 0.011, 0.006, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.072, 0.038, 0.019, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.0008
    bsdf.inputs["Roughness"].default_value = 0.48
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.06
        bsdf.inputs["Coat Roughness"].default_value = 0.38
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_felt_mat():
    m = bpy.data.materials.new("Real_Charcoal_Felt_Mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 900.0
    n1.inputs["Detail"].default_value = 10.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.008, 0.009, 0.012, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.018, 0.020, 0.024, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0006
    bsdf.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.06
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.30
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

# Walnuss-Schreibtischplatte direkt unter der 2,4 mm dicken Filz-Unterlage (so sitzt der Slab exakt auf z_floor!)
bpy.ops.mesh.primitive_plane_add(size=3.2, location=(center.x, center.y + 0.15, z_floor - 0.0024))
desk = bpy.context.active_object
desk.name = "Walnut_Desk"
desk.data.materials.append(make_walnut_mat())

# Filz-Unterlage (rechts & leicht dahinter ragt die warme Walnuss-Holzmaserung ins Bild!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x - 0.08, center.y - 0.03, z_floor - 0.0012))
mat_pad = bpy.context.active_object
mat_pad.name = "Felt_Desk_Mat"
mat_pad.scale = (0.46, 0.25, 0.0024)
bpy.ops.object.transform_apply(scale=True)
bev = mat_pad.modifiers.new("Bevel", "BEVEL")
bev.width = 0.0008
bev.segments = 3
mat_pad.data.materials.append(make_felt_mat())

# 4. Leica / Apple Pro Dark-Studio Beleuchtung (KEIN flacher Spiegel-Hotspot auf dem Obsidian-Deckel!)
world = bpy.data.worlds.new("V21_4K_Studio")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wn.clear()
wout = wn.new("ShaderNodeOutputWorld")
wbg = wn.new("ShaderNodeBackground")
wbg.inputs["Color"].default_value = (0.012, 0.014, 0.018, 1.0)
wbg.inputs["Strength"].default_value = 0.50
world.node_tree.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

def add_area(name, rel_loc, rel_target, energy, sx, sy, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = center + Vector(rel_loc)
    direction = (center + Vector(rel_target)) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob

# Soft Side-Left Key (ausserhalb des direkten Spiegelwinkels -> sattes tiefschwarzes Perlgestrahlt-Eloxal + klare SLAB-Gravur!)
add_area("Key_SideLeftSoft",  (-0.82,  0.10, 0.62), (0.0,  0.00, 0.0), 22.0, 0.85, 0.42, (0.95, 0.97, 1.00))
# Flaches warmes Streiflicht von tief hinten-rechts -> bringt NUR 45-Grad-Fasen, Schulterkante & Flush-Shield zum Leuchten!
add_area("Rim_LowWarmEdge",   ( 0.58,  0.76, 0.14), (0.0,  0.04, 0.01), 16.0, 0.80, 0.10, (1.00, 0.84, 0.64))
# Weicher Front-Links Fill -> macht Power-Button, USB4, 3.5mm, USB-A & Stealth-Lamellen plastisch lesbar!
add_area("Fill_FrontLeft",    (-0.55, -0.68, 0.24), (-0.04, -0.06, 0.01), 11.0, 0.55, 0.22, (0.86, 0.92, 1.00))
# Sanftes Rechts-Streiflicht -> zeichnet die seitlichen Mikro-Lamellen-Luftkaestchen auf der rechten Flanke sauber heraus!
add_area("Side_RightLouvers", ( 0.72, -0.25, 0.18), ( 0.08,  0.00, 0.01),  9.0, 0.48, 0.18, (0.88, 0.93, 1.00))

# 5. Kamera: 85 mm Vollformat-Produktfotografie, leicht mehr von rechts-vorn-links (zeigt Front-Ports + Seitenlamellen + Rueckschulter!)
cam_d = bpy.data.cameras.new("Cam_4K_Hero")
cam_d.lens = 85.0
cam_d.sensor_width = 36.0
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 8.0
cam = bpy.data.objects.new("Cam_4K_Hero", cam_d)
sc.collection.objects.link(cam)
cam.location = center + Vector((-0.26, -0.52, 0.25))
focus_pt = center + Vector((0.004, 0.004, 0.002))
cam.rotation_euler = (focus_pt - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.focus_distance = (focus_pt - cam.location).length
sc.camera = cam

# 6. Cycles Path-Tracing in NATIVE 4K (3840 x 2160) auf Intel Arc B580 (ONEAPI) + OpenImageDenoise!
sc.render.engine = "CYCLES"
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.012
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 4
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 4

prefs = bpy.context.preferences.addons["cycles"].preferences
gpu_found = False
for backend in ("ONEAPI", "OPTIX", "CUDA", "HIP"):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            for d in prefs.devices:
                d.use = (d.type == backend)
            sc.cycles.device = "GPU"
            sc.cycles.samples = 160
            gpu_found = True
            print(f"[4K HERO] Cycles GPU aktiv: {backend} ({[g.name for g in gpus]}) @ 160 Samples", flush=True)
            break
    except Exception:
        pass

if not gpu_found:
    sc.cycles.device = "CPU"
    sc.cycles.samples = 96
    print("[4K HERO] Cycles CPU + OpenImageDenoise @ 96 Samples", flush=True)

sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
sc.view_settings.exposure = -0.10

sc.render.resolution_x = 3840
sc.render.resolution_y = 2160
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "8"
sc.render.filepath = OUT_PNG

t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"[4K HERO] Fertig in {time.time() - t0:.1f} s -> {OUT_PNG}", flush=True)
