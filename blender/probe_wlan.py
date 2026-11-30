# -*- coding: utf-8 -*-
import bpy
import mathutils

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r".\blender\Slab_V7.glb")
depsgraph = bpy.context.evaluated_depsgraph_get()

def wb(o):
    ev = o.evaluated_get(depsgraph)
    pts = [ev.matrix_world @ mathutils.Vector(c) for c in ev.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    n = o.name
    if n.startswith("Platine__") or n.startswith("Kabel_Antennen"):
        x0, x1, y0, y1, z0, z1 = wb(o)
        print("%-40s x %7.1f..%7.1f y %7.1f..%7.1f z %6.1f..%6.1f mm" % (
            n, x0*1000, x1*1000, y0*1000, y1*1000, z0*1000, z1*1000))
