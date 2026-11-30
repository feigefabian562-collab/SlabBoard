import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r".\blender\Slab_V7.glb")
print("=== Gruppen-Positionen (mm, Welt) ===")
for o in sorted([o for o in bpy.context.scene.objects if o.type == "MESH"], key=lambda x: x.name):
    n = o.name.lower()
    if any(k in n for k in ("luefter", "kuehlung", "akku", "bodenplatte", "platine")):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = Vector((min(v[i] for v in bb) for i in range(3)))
        mx = Vector((max(v[i] for v in bb) for i in range(3)))
        c = (mn + mx) / 2
        print("%-28s c=(%6.1f,%6.1f,%6.1f) size=(%5.1f,%5.1f,%5.1f)" % (
            o.name, c.x*1000, c.y*1000, c.z*1000, (mx.x-mn.x)*1000, (mx.y-mn.y)*1000, (mx.z-mn.z)*1000))
