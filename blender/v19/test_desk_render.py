# -*- coding: utf-8 -*-
"""Quick standalone test render of the V19 luxury walnut desk environment."""
import math
import os
import sys
import time
import bpy

V19_DIR = r".\blender\v19"
if V19_DIR not in sys.path:
    sys.path.insert(0, V19_DIR)

import desk_env_v19 as desk

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

env = desk.build_desk_environment(sc)
desk.configure_eevee_v19(sc, width=1920, height=1080, pct=100, samples=16, fast_anim=False)

cam_d = bpy.data.cameras.new("TestCam")
cam_d.lens = 38.0
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.01
cam_d.clip_end = 50.0
cam = bpy.data.objects.new("TestCam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

tgt = desk.mk_empty(sc, "TestAim", (40.0, 20.0, 120.0))
cam.location = (0.48, -1.18, 0.44)
tr = cam.constraints.new('TRACK_TO')
tr.target = tgt
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'

cam_d.dof.use_dof = True
cam_d.dof.focus_object = tgt
cam_d.dof.aperture_fstop = 4.5

out_png = os.path.join(V19_DIR, "test_desk_env.png")
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = out_png
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"Test desk render complete in {time.time()-t0:.2f}s -> {out_png}", flush=True)
