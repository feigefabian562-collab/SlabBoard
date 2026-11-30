import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r".\blender\Slab_V7.glb")
big = []
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    dim = o.dimensions
    vol = dim.x * dim.y * dim.z
    big.append((vol, o.name, tuple(round(d, 3) for d in dim), [m.name if m else None for m in o.data.materials]))
big.sort(reverse=True)
for vol, name, dim, mats in big[:12]:
    print("%-26s dim=%s mats=%s" % (name, dim, mats))
