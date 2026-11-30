# -*- coding: utf-8 -*-
import bpy
import mathutils
from collections import defaultdict

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r".\blender\Slab_V7.glb")
depsgraph = bpy.context.evaluated_depsgraph_get()

def world_bbox(o):
    ev = o.evaluated_get(depsgraph)
    pts = [ev.matrix_world @ mathutils.Vector(c) for c in ev.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

groups = defaultdict(list)
for o in bpy.data.objects:
    groups[o.name.split("__")[0]].append(o)

for g, obs in sorted(groups.items()):
    xs, ys, zs = [], [], []
    for o in obs:
        if o.type != "MESH":
            continue
        x0, x1, y0, y1, z0, z1 = world_bbox(o)
        xs += [x0, x1]; ys += [y0, y1]; zs += [z0, z1]
    print("GROUP %-16s x %7.1f..%7.1f  y %7.1f..%7.1f  z %7.1f..%7.1f" % (
        g, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
