# -*- coding: utf-8 -*-
# Schneller Single-Process EEVEE-Next-Renderer fuer Slab_V17_Film.blend:
# Laedt Slab_V17_Film.blend EINMAL (0s Mesh-Build-Overhead, 1x Shader-Compile),
# deaktiviert langsames Shadow-Jittering/Fast-GI (behält HDRI + 6 Area-Lights + Screen-Trace-Reflections + AgX),
# passt die End-Keyframes auf die kompakten Ease-Out-Bereiche an und rendert alle 9 Szenen (v17_A.mp4 .. v17_K.mp4)
# in einem einzigen Durchlauf (~3.5 Minuten Gesamtzeit).

import bpy, os, sys, time

OUT = r".\blender\v17"
sc = bpy.context.scene
OBJ = bpy.data.objects

# 1. Schnelle, artefaktfreie EEVEE-Next-Settings
for d in bpy.data.lights:
    try: d.use_shadow_jitter = False
    except Exception: pass

ee = sc.eevee
ee.taa_render_samples = 8
ee.use_raytracing = True
ee.shadow_ray_count = 1
ee.shadow_step_count = 6
ee.use_fast_gi = False
try:
    ee.ray_tracing_options.resolution_scale = '4'
    ee.ray_tracing_options.trace_max_roughness = 0.45
except Exception:
    pass

r = sc.render
r.resolution_x, r.resolution_y = 2560, 1440
r.resolution_percentage = 75   # 1920x1080 3D-Render -> in post_v17.py per Lanczos auf 2560x1440 mit nativen 1440p-Titeln/Callouts!
r.image_settings.file_format = 'FFMPEG'
ff = r.ffmpeg
ff.format = 'MPEG4'
ff.codec = 'H264'
ff.constant_rate_factor = 'HIGH'
ff.ffmpeg_preset = 'GOOD'
ff.gopsize = 30
ff.audio_codec = 'NONE'

# 2. Kamera- & Dreh-Endkeyframes von A, B, F, K sanft auf das Ende des aktiven Motion-Fensters ziehen (Ease-Out vor Lese-Hold)
def retarget_keyframe(ob, old_f, new_f):
    if not ob or not ob.animation_data or not ob.animation_data.action:
        return
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if abs(kp.co[0] - old_f) < 0.5:
                kp.co[0] = new_f
                kp.handle_left[0] = new_f - 15.0
                kp.handle_right[0] = new_f + 15.0
        fc.update()

retarget_keyframe(OBJ.get("Kamera_A"), 135, 100)
retarget_keyframe(OBJ.get("Ziel_A"),   135, 100)
retarget_keyframe(OBJ.get("Kamera_B"), 285, 235)
retarget_keyframe(OBJ.get("Ziel_B"),   285, 235)
retarget_keyframe(OBJ.get("B_Slab"),   285, 235)
retarget_keyframe(OBJ.get("Kamera_C"), 450, 360)
retarget_keyframe(OBJ.get("Ziel_C"),   450, 360)
retarget_keyframe(OBJ.get("Kamera_E"), 810, 745)
retarget_keyframe(OBJ.get("Ziel_E"),   810, 745)
retarget_keyframe(OBJ.get("E_SlabLink_Hero"), 810, 745)
retarget_keyframe(OBJ.get("Kamera_F"), 990, 910)
retarget_keyframe(OBJ.get("Ziel_F"),   990, 910)
retarget_keyframe(OBJ.get("Kamera_K"), 1530, 1435)
retarget_keyframe(OBJ.get("Ziel_K"),   1530, 1435)
retarget_keyframe(OBJ.get("Kamera_K"), 1440, 1395)
retarget_keyframe(OBJ.get("Ziel_K"),   1440, 1395)

# 3. Zuordnung der Objekte je Set (wie in slab_v17_film.py)
SET = {"A": 0.0, "B": 6.0, "C": 12.0, "D": 18.0, "E": 24.0, "F": 32.0, "G": 40.0, "H": 48.0, "K": 60.0}
INNER_N = {o.name for o in sc.objects if o.name.split("__")[0] in ("Platine", "Kuehlung", "Luefter") and o.parent is None}
SET_OF = {}
for ob in sc.objects:
    if ob.type != 'MESH' or ob.name == "Studioboden" or ob.name in INNER_N:
        continue
    x_ = ob.matrix_world.translation.x
    SET_OF[ob.name] = min(SET, key=lambda k: abs(SET[k] - x_))

def show_only(k_):
    for ob in sc.objects:
        s_ = SET_OF.get(ob.name)
        if s_ is not None:
            ob.hide_render = (s_ != k_)

# 4. Aktive 3D-Motion-Ranges (am Ende jedes Clips steht die Bewegung im Ease-Out und post_v17.py haelt das Bild fuer die Lesedauer)
RANGES = [
    ("A", 1,    100),   # 100 Frames (3.33 s Motion + 1.17 s Hold = 4.50 s)
    ("B", 136,  235),   # 100 Frames (3.33 s Motion + 1.67 s Hold = 5.00 s)
    ("C", 286,  360),   #  75 Frames (2.50 s Deckel ab + 3.00 s Hold offen = 5.50 s)
    ("D", 451,  535),   #  85 Frames (2.83 s Explosion + 3.17 s Hold fuer 8 Callouts = 6.00 s)
    ("E", 631,  745),   # 115 Frames (3.83 s Slab-Stapeln + 2.17 s Hold = 6.00 s)
    ("F", 811,  910),   # 100 Frames (3.33 s SXM2-Docks Fahrt + 2.67 s Hold = 6.00 s)
    ("G", 991,  1100),  # 110 Frames (3.67 s Dual-SXM2 Explosion + 3.33 s Hold fuer 7 Callouts = 7.00 s)
    ("H", 1201, 1340),  # 140 Frames (4.67 s Display & Slab-Dock + 0.53 s Hold = 5.20 s)
    ("K", 1351, 1435),  #  85 Frames (2.83 s Familien-Fahrt + 3.17 s Hold fuer Preistafel = 6.00 s)
]

t_all = time.time()
for k_, a, b in RANGES:
    target_mp4 = os.path.join(OUT, f"v17_{k_}.mp4")
    sc.frame_start, sc.frame_end = a, b
    sc.camera = OBJ["Kamera_" + k_]
    show_only(k_)
    for fn in os.listdir(OUT):
        if fn.startswith(f"v17_{k_}_") and fn.endswith(".mp4"):
            os.remove(os.path.join(OUT, fn))
    r.filepath = os.path.join(OUT, f"v17_{k_}_")
    t1 = time.time()
    bpy.ops.render.render(animation=True)
    made = [fn for fn in os.listdir(OUT) if fn.startswith(f"v17_{k_}_") and fn.endswith(".mp4")]
    if made:
        if os.path.exists(target_mp4):
            os.remove(target_mp4)
        os.replace(os.path.join(OUT, made[0]), target_mp4)
        print(f"[V17] Szene {k_} fertig: {b - a + 1} Frames in {time.time() - t1:.1f} s -> {target_mp4}", flush=True)
    else:
        raise RuntimeError(f"Szene {k_} hat keine MP4 erzeugt!")

print(f"[V17] ALLE 9 SZENEN GERENDERT in {time.time() - t_all:.1f} s!", flush=True)
