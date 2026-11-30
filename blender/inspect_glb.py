import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r".\blender\Slab_V7.glb")
print("=== Objekte mit Materialien ===")
seen = set()
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    for m in o.data.materials:
        if not m or m.name in seen:
            continue
        seen.add(m.name)
        bsdf = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        col = tuple(round(c, 3) for c in bsdf.inputs["Base Color"].default_value) if bsdf else None
        print("%-28s base=%s metal=%.2f rough=%.2f" % (m.name, col,
              bsdf.inputs["Metallic"].default_value if bsdf else -1,
              bsdf.inputs["Roughness"].default_value if bsdf else -1))
print("\n=== Objektnamen (Auswahl) ===")
names = sorted(o.name for o in bpy.context.scene.objects if o.type == "MESH")
for n in names[:40]:
    print("  ", n)
print("gesamt:", len(names))
