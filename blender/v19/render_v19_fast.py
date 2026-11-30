# -*- coding: utf-8 -*-
"""
Fast Single-Process EEVEE Next Renderer for SlabBoard V19 Desk Showcase (Native 2560 x 1440 @ 30 fps!).
Loads Slab_V19_Desk_Film.blend ONCE (zero mesh build overhead, 1x shader compile) and renders
all 8 3D scenes (v19_S1.mp4 .. v19_S7B.mp4) sequentially in one fast Blender process!
"""
import os
import sys
import time
import bpy

V19_DIR = r".\blender\v19"
sc = bpy.context.scene
OBJ = bpy.data.objects

# Native 2560 x 1440 crisp 3D rendering with fast artifact-free EEVEE Next settings!
PCT = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else 100
SAMPLES = int(sys.argv[sys.argv.index("--") + 2]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 2 else 12

for ld in bpy.data.lights:
    try:
        ld.use_shadow_jitter = False
    except Exception:
        pass

ee = sc.eevee
ee.taa_render_samples = SAMPLES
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
r.resolution_percentage = PCT
r.fps = 30
r.image_settings.file_format = 'FFMPEG'
ff = r.ffmpeg
ff.format = 'MPEG4'
ff.codec = 'H264'
ff.constant_rate_factor = 'HIGH'
ff.ffmpeg_preset = 'GOOD'
ff.gopsize = 30
ff.audio_codec = 'NONE'

SCENE_TAGS = ("S1", "S2", "S3", "S4", "S5A", "S5B", "S6", "S7B")
HERO_GROUPS = {t: OBJ.get(f"HERO_{t}") for t in SCENE_TAGS}
LIGHT_AIM = OBJ.get("DESK_LIGHTS_AIM")
UW_MAT = bpy.data.materials.get("Ultrawide_Screen_Mat")

AIM_MAP = {
    "S1":  (0.25, -0.05, 0.06),
    "S2":  (0.42, -0.11, 0.02),
    "S3":  (0.42, -0.09, 0.06),
    "S4":  (0.46, -0.10, 0.04),
    "S5A": (0.49, -0.08, 0.05),
    "S5B": (0.46, -0.06, 0.16),
    "S6":  (0.25,  0.10, 0.18),
    "S7B": (0.30,  0.00, 0.10),
}

def activate_scene(tag):
    for k, grp in HERO_GROUPS.items():
        if grp is None:
            continue
        vis = (k == tag)
        grp.hide_render = not vis
        grp.hide_viewport = not vis
        for ch in grp.children_recursive:
            ch.hide_render = not vis
            ch.hide_viewport = not vis
    if UW_MAT and UW_MAT.use_nodes:
        bs = UW_MAT.node_tree.nodes.get("Principled BSDF")
        if bs:
            bs.inputs["Emission Strength"].default_value = 0.22 if tag == "S5B" else 1.50
    if LIGHT_AIM:
        LIGHT_AIM.location = AIM_MAP.get(tag, (0.20, -0.04, 0.06))
    sc.camera = OBJ[f"Cam_{tag}"]
    bpy.context.view_layer.update()

# Compact motion windows (post_v19.py appends tpad reading hold onto the crisp ease-out final frame!)
RANGES = [
    ("S1",     1,  130),   # 130f = 4.33s motion + 1.17s hold = 5.50s
    ("S2",   201,  365),   # 165f = 5.50s motion + 2.00s hold = 7.50s
    ("S3",   401,  565),   # 165f = 5.50s motion + 2.00s hold = 7.50s
    ("S4",   601,  735),   # 135f = 4.50s motion + 2.00s hold = 6.50s
    ("S5A",  801,  915),   # 115f = 3.83s motion + 1.67s hold = 5.50s
    ("S5B", 1001, 1140),   # 140f = 4.67s motion + 3.33s hold = 8.00s
    ("S6",  1201, 1410),   # 210f = 7.00s motion + 1.50s hold = 8.50s
    ("S7B", 1501, 1620),   # 120f = 4.00s motion + 2.50s hold = 6.50s
]

t_all = time.time()
print(f"[V19 RENDER] Starting 8 scenes @ {PCT}% of 2560x1440, {SAMPLES} spp ({sum(b-a+1 for _,a,b in RANGES)} total frames)", flush=True)

for tag, a, b in RANGES:
    target_mp4 = os.path.join(V19_DIR, f"v19_{tag}.mp4")
    sc.frame_start, sc.frame_end = a, b
    activate_scene(tag)
    for fn in os.listdir(V19_DIR):
        if fn.startswith(f"v19_{tag}_") and fn.endswith(".mp4"):
            os.remove(os.path.join(V19_DIR, fn))
    r.filepath = os.path.join(V19_DIR, f"v19_{tag}_")
    t1 = time.time()
    bpy.ops.render.render(animation=True)
    made = [fn for fn in os.listdir(V19_DIR) if fn.startswith(f"v19_{tag}_") and fn.endswith(".mp4")]
    if made:
        if os.path.exists(target_mp4):
            os.remove(target_mp4)
        os.replace(os.path.join(V19_DIR, made[0]), target_mp4)
        dt = time.time() - t1
        print(f"[V19 RENDER] Scene {tag:3s} DONE: {b-a+1} frames in {dt:.1f}s ({dt/(b-a+1):.2f}s/f) -> {target_mp4}", flush=True)
    else:
        raise RuntimeError(f"Scene {tag} produced no MP4!")

print(f"[V19 RENDER] ALL 8 SCENES COMPLETE in {time.time() - t_all:.1f}s!", flush=True)
