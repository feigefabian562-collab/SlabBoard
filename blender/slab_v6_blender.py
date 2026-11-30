# Blender 4.x: Slab V6 aus Slab_V6.glb aufbauen, ordnen, Öffnen-Animation, Licht, Kamera, Renderbilder, .blend speichern.
# Aufruf: blender.exe -b --factory-startup -P slab_v6_blender.py -- <Slab_V6.glb> <Ausgabeordner>
import bpy, sys, os, math, time, traceback
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "blender_log.txt"), "w", encoding="utf-8")
def log(m): LOG.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOG.flush()
try:
    log("Blender " + bpy.app.version_string)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Slab V6"
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
    bpy.ops.import_scene.gltf(filepath=GLB)
    log("Import: %d Objekte" % len(sc.objects))
    NAMES = {"Gehaeuse": "Gehäuse", "Akku": "Akku", "Kabel_Antennen": "Kabel", "Kabel_Luefter": "Kabel", "Bodenplatte": "Bodenplatte",
             "Platine": "Platine", "Kuehlung": "Kühlung", "Luefter": "Lüfter"}
    cols = {}
    for o in list(sc.objects):
        if o.type != 'MESH': continue
        g = o.name.split("__")[0]; cname = NAMES.get(g, "Sonstiges")
        if cname not in cols:
            c = bpy.data.collections.new(cname); sc.collection.children.link(c); cols[cname] = c
        for c in list(o.users_collection): c.objects.unlink(o)
        cols[cname].objects.link(o); o["gruppe"] = g
    # Gelenke für das Öffnen (wie im Web-Modell): Oberschale klappt hinten auf, Kühlung +42 mm, Platine +12 mm, Lüfter +3 mm
    def pivot(name, loc):
        e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.01; e.location = loc
        sc.collection.objects.link(e); return e
    P_SHELL = pivot("Gelenk_Oberschale", (0, 0.0625, 0.022)); P_COOL = pivot("Hub_Kuehlung", (0, 0, 0)); P_BOARD = pivot("Hub_Platine", (0, 0, 0)); P_FAN = pivot("Hub_Luefter", (0, 0, 0))
    bpy.context.view_layer.update()
    for o in sc.objects:
        if o.type != 'MESH': continue
        g = o.get("gruppe"); p = {"Gehaeuse": P_SHELL, "Akku": P_SHELL, "Kabel_Antennen": P_SHELL, "Kuehlung": P_COOL, "Platine": P_BOARD, "Luefter": P_FAN, "Kabel_Luefter": P_FAN}.get(g)
        if p: mw = o.matrix_world.copy(); o.parent = p; o.matrix_world = mw
    sc.frame_start, sc.frame_end = 1, 60
    for f, e in ((1, 0.0), (48, 1.0)):
        sc.frame_set(f)
        P_SHELL.rotation_euler = (-1.75 * e, 0, 0); P_SHELL.location = (0, 0.0625 + 0.004 * e, 0.022 + 0.004 * e)
        P_COOL.location = (0, 0, 0.042 * e); P_BOARD.location = (0, 0, 0.012 * e); P_FAN.location = (0, 0, 0.003 * e)
        for ob in (P_SHELL, P_COOL, P_BOARD, P_FAN): ob.keyframe_insert("location"); ob.keyframe_insert("rotation_euler")
        for o in sc.objects:   # Kabel nur geschlossen zeigen, wie im Web-Modell
            if o.get("gruppe") in ("Kabel_Antennen", "Kabel_Luefter"):
                o.hide_render = o.hide_viewport = (e > 0); o.keyframe_insert("hide_render"); o.keyframe_insert("hide_viewport")
    # Boden, Licht, Welt
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, -0.0052)); fl = bpy.context.object; fl.name = "Boden"
    m = bpy.data.materials.new("Boden"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1); b.inputs["Roughness"].default_value = 0.7; fl.data.materials.append(m)
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.31, 0.33, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    def area(name, loc, rot, size, power):
        d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.energy = power
        o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o)
    area("Licht_Haupt", (0.25, -0.35, 0.45), (math.radians(40), 0, math.radians(35)), 0.35, 45)
    area("Licht_Fuell", (-0.4, -0.2, 0.3), (math.radians(55), 0, math.radians(-60)), 0.5, 18)
    area("Licht_Kante", (0.0, 0.45, 0.35), (math.radians(-50), 0, math.radians(180)), 0.4, 25)
    tgt = bpy.data.objects.new("Kameraziel", None); tgt.location = (0.0, 0.0, 0.012); sc.collection.objects.link(tgt)
    cd = bpy.data.cameras.new("Kamera"); cd.lens = 50; cam = bpy.data.objects.new("Kamera", cd); sc.collection.objects.link(cam); sc.camera = cam
    tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    # Render-Einstellungen
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.6
    for mat in bpy.data.materials:   # Gehäuse: dunkel eloxiertes Alu wie im Web-Modell
        if mat.name in ('body', 'solid') and mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Metallic'].default_value = 0.85; n.inputs['Roughness'].default_value = 0.42
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    dev = "CPU"
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                pr.compute_device_type = t; pr.get_devices()
                ds = [d for d in pr.devices if d.type == t]
                if ds:
                    for d in pr.devices: d.use = d.type == t
                    sc.cycles.device = 'GPU'; dev = t; break
            except Exception: pass
    except Exception as e: log("GPU-Suche: " + repr(e))
    log("Render-Geraet: " + dev)
    def shot(name, frame, loc, target=(0, 0, 0.012), lens=50):
        sc.frame_set(frame); cam.location = loc; tgt.location = target; cd.lens = lens
        sc.render.filepath = os.path.join(OUT, name + ".png"); t0 = time.time()
        bpy.ops.render.render(write_still=True); log("%s: %.0f s" % (name, time.time() - t0))
    shot("render_geschlossen", 1, (0.20, -0.26, 0.16), target=(0, 0, 0.008))
    shot("render_offen", 48, (0.22, -0.31, 0.25), target=(0, 0.012, 0.03))
    shot("render_offen_oben", 48, (0.0, -0.035, 0.46), target=(0, 0.01, 0.0), lens=45)
    sc.frame_set(1); cam.location = (0.20, -0.26, 0.16); tgt.location = (0, 0, 0.008)
    try: bpy.ops.file.pack_all()
    except Exception as e: log("pack_all: " + repr(e))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Slab_V6.blend"))
    log("Gespeichert: Slab_V6.blend")
except Exception:
    log("FEHLER\n" + traceback.format_exc())
log("Ende"); LOG.close()
