# Blender 4.4: Promo-Animation "Slab V7" aus Slab_V7.glb (Web-Modell, mm -> m).
# Aufruf: blender.exe -b --factory-startup -P slab_v7_promo.py -- <Slab_V7.glb> <Ausgabeordner> <stills|anim> [Szenen, z. B. A,B]
# stills: Testbilder in voller Groesse an den vollsten Stellen; anim: je Szene eine MP4 (gleiche Einstellungen, 30 fps).
import bpy, sys, os, math, time, traceback
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = argv[0], argv[1], argv[2]
ONLY = argv[3].split(",") if len(argv) > 3 and argv[3] else None
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "promo_log.txt"), "a", encoding="utf-8")
def log(m): LOG.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOG.flush()
W, H, FPS = 2560, 1440, 30
SHOTS = [("A", 1, 120), ("B", 121, 240), ("C", 241, 390), ("D", 391, 510), ("E", 511, 660), ("F", 661, 780), ("G", 781, 930)]
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
try:
    log("Blender " + bpy.app.version_string + " | Modus " + MODE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Slab V7 Promo"
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
    sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]
    bpy.ops.import_scene.gltf(filepath=GLB)
    meshes = [o for o in sc.objects if o.type == 'MESH']
    log("Import: %d Meshes" % len(meshes))
    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.02
        sc.collection.objects.link(e); e.location = loc
        if parent: e.parent = parent
        return e
    SLAB = empty("SLAB", (0, 0, 0)); DOCK = empty("DOCK", (0, 0, 0)); CUBE = empty("CUBE", (0, 0, 0))
    # Gelenke wie im Web-Modell: Oberschale klappt hinten auf, Kuehlung +42 mm, Platine +12 mm, Luefter +3 mm
    P_SHELL = empty("Gelenk_Oberschale", (0, 0.0625, 0.022), SLAB); P_COOL = empty("Hub_Kuehlung", (0, 0, 0), SLAB)
    P_BOARD = empty("Hub_Platine", (0, 0, 0), SLAB); P_FAN = empty("Hub_Luefter", (0, 0, 0), SLAB)
    bpy.context.view_layer.update()
    PIV = {"Gehaeuse": P_SHELL, "Akku": P_SHELL, "Kabel_Antennen": P_SHELL, "Kuehlung": P_COOL, "Platine": P_BOARD,
           "Luefter": P_FAN, "Kabel_Luefter": P_FAN, "Bodenplatte": SLAB, "Innen": SLAB, "Dock": DOCK, "Cube": CUBE, "Cube_Boden": CUBE}
    groups = {}
    for o in meshes:
        g = o.name.split("__")[0]; o["gruppe"] = g; groups.setdefault(g, []).append(o)
        p = PIV.get(g, SLAB)
        mw = o.matrix_world.copy(); o.parent = p; o.matrix_world = mw
    log("Gruppen: " + ", ".join(f"{k}:{len(v)}" for k, v in sorted(groups.items())))
    # Lage: Slab steht mit Fuessen auf dem Boden (Unterkante Gehaeuse 5 mm), Dock-Boden bei Z 0, Cube versteckt
    DOCK.location = (0, 0, 0.005); CUBE.location = (0, 0, -0.021)
    for o in groups.get("Cube", []) + groups.get("Cube_Boden", []): o.hide_render = o.hide_viewport = True

    # ---------- Materialien ----------
    def bsdf(m):
        if not m or not m.use_nodes: return None
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': return n
        return None
    def setp(m, **kw):
        b = bsdf(m)
        if not b: return
        for k, v in kw.items():
            try: b.inputs[k].default_value = v
            except Exception as e: log(f"Material {m.name}.{k}: {e!r}")
    MATS = {m.name: m for m in bpy.data.materials}
    for name in ("body", "solid"): setp(MATS.get(name), Metallic=0.85, Roughness=0.37)
    setp(MATS.get("chamfer"), Metallic=1.0, Roughness=0.1)
    setp(MATS.get("linkTop"), Metallic=0.15, Roughness=0.08); setp(MATS.get("linkFoot"), Metallic=0.05, Roughness=0.3)
    setp(MATS.get("copper"), Metallic=1.0, Roughness=0.2); setp(MATS.get("gold"), Metallic=1.0, Roughness=0.22)
    # Dock-Licht: eigenes Material, damit es beim Andocken aufleuchtet
    led = None
    for o in groups.get("Dock", []):
        if o.active_material and o.active_material.name.startswith("ledW"):
            led = o.active_material.copy(); led.name = "Dock_LED"; o.active_material = led
            setp(led, **{"Base Color": (0.04, 0.04, 0.045, 1), "Emission Color": (0.95, 0.97, 1.0, 1)})
    # Cube-Lichtring: eigenes Material, leuchtet nach dem Aufsetzen auf
    cled = None
    for o in groups.get("Cube", []):
        if o.active_material and o.active_material.name.startswith("ledW"):
            cled = o.active_material.copy(); cled.name = "Cube_LED"; o.active_material = cled
            setp(cled, **{"Base Color": (0.04, 0.04, 0.045, 1), "Emission Color": (0.95, 0.97, 1.0, 1)})
    # ---------- Studio: Hohlkehle, Licht, Welt ----------
    import bmesh
    me = bpy.data.meshes.new("Hohlkehle"); bm = bmesh.new()
    prof = [(-6.0, 0.0), (1.2, 0.0)] + [(1.2 + math.sin(math.radians(a)) * 1.2, 1.2 - math.cos(math.radians(a)) * 1.2) for a in range(6, 91, 6)] + [(2.4, 4.0)]
    rows = []
    for x in (-8.0, 8.0): rows.append([bm.verts.new((x, y, z)) for (y, z) in prof])
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("Hohlkehle", me); sc.collection.objects.link(cyc)
    for p in me.polygons: p.use_smooth = True
    fm = bpy.data.materials.new("Studioboden"); fm.use_nodes = True; fb = fm.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value = (0.016, 0.017, 0.019, 1); fb.inputs["Roughness"].default_value = 0.5
    try: fb.inputs["Specular IOR Level"].default_value = 0.32
    except Exception: pass
    me.materials.append(fm)
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = 0.06
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = bpy.data.images.load(hdr); nt.links.new(tex.outputs[0], bg.inputs[0])
        log("HDRI: " + hdr)
    except Exception as e:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1); log("HDRI fehlt: " + repr(e))
    ORIG = empty("Lichtziel", (0, 0, 0.01))
    def area(name, loc, size, power, shape='SQUARE', size_y=None, target=ORIG):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.shape = shape; d.size = size
        if size_y: d.size_y = size_y
        o = bpy.data.objects.new(name, d); o.location = loc; sc.collection.objects.link(o)
        c = o.constraints.new('TRACK_TO'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        return o
    area("Licht_Haupt", (0.45, -0.55, 0.65), 0.5, 18)
    area("Licht_Oben", (0.0, -0.1, 0.95), 1.4, 25, 'RECTANGLE', 0.5)
    area("Licht_Kante", (0.0, 0.75, 0.42), 1.6, 14, 'RECTANGLE', 0.35)
    area("Licht_Fuell", (-0.7, -0.3, 0.35), 0.8, 4)
    sweep = area("Licht_Streifen", (-0.8, -0.5, 0.25), 0.04, 10, 'RECTANGLE', 0.8)
    # ---------- Kameras je Szene (Marker binden die Kamera an die Szene) ----------
    CAMS = {}
    def camera(key, lens, fstop):
        cd = bpy.data.cameras.new("Kamera_" + key); cd.lens = lens; cd.sensor_width = 36
        cam = bpy.data.objects.new("Kamera_" + key, cd); sc.collection.objects.link(cam)
        tgt = empty("Ziel_" + key); tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
        cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
        CAMS[key] = (cam, tgt); return cam, tgt
    def path(obj, keys):   # keys: [(frame, (x, y, z))], weich interpoliert
        for f, v in keys:
            obj.location = v; obj.keyframe_insert("location", frame=f)
    S = {k: (a, b) for k, a, b in SHOTS}
    cA, tA = camera("A", 85, 4.0); path(cA, [(1, (-0.44, -0.44, 0.06)), (120, (0.10, -0.48, 0.065))]); path(tA, [(1, (-0.05, -0.06, 0.016)), (120, (0.03, -0.06, 0.016))])
    cB, tB = camera("B", 55, 5.6)
    for f in range(121, 241, 10):
        a = math.radians(230 + 70 * smooth((f - 121) / 119)); cB.location = (0.48 * math.cos(a), 0.48 * math.sin(a), 0.2); cB.keyframe_insert("location", frame=f)
    path(tB, [(121, (0, 0, 0.012)), (240, (0, 0, 0.012))])
    cC, tC = camera("C", 45, 8.0); path(cC, [(241, (0.34, -0.42, 0.40)), (390, (0.28, -0.34, 0.34))]); path(tC, [(241, (0, 0.015, 0.03)), (390, (0, 0.015, 0.035))])
    cD, tD = camera("D", 60, 4.0); path(cD, [(391, (0.02, -0.46, 0.12)), (510, (-0.02, -0.36, 0.10))]); path(tD, [(391, (0, -0.01, 0.06)), (470, (-0.03, -0.02, 0.075)), (510, (-0.045, -0.02, 0.07))])
    cE, tE = camera("E", 50, 5.6); path(cE, [(511, (0.40, -0.46, 0.16)), (660, (0.33, -0.39, 0.125))]); path(tE, [(511, (0, 0, 0.04)), (600, (0, 0, 0.02)), (660, (0, 0, 0.02))])
    cF, tF = camera("F", 40, 8.0); path(cF, [(661, (-0.30, -0.42, 0.16)), (780, (-0.37, -0.51, 0.19))]); path(tF, [(661, (0, 0, 0.02)), (780, (0, 0.02, 0.03))])
    cG, tG = camera("G", 50, 5.6); path(cG, [(781, (-0.42, -0.48, 0.25)), (930, (-0.34, -0.41, 0.215))]); path(tG, [(781, (0, 0, 0.06)), (850, (0, 0, 0.045)), (930, (0, 0, 0.045))])
    for k, a, b in SHOTS:
        m = sc.timeline_markers.new("Szene_" + k, frame=a); m.camera = CAMS[k][0]
    sc.camera = cA
    # ---------- Bewegungen ----------
    def key(obj, path_, frame, value, interp=None):
        setattr(obj, path_, value); obj.keyframe_insert(path_, frame=frame)
    def key_const(obj, path_, frame, value):
        setattr(obj, path_, value); obj.keyframe_insert(path_, frame=frame)
        fc = obj.animation_data.action.fcurves if obj.animation_data and obj.animation_data.action else []
        for c in fc:
            if c.data_path == path_:
                for kp in c.keyframe_points:
                    if int(round(kp.co[0])) == frame: kp.interpolation = 'CONSTANT'
    # Streiflicht A
    path(sweep, [(1, (-0.8, -0.5, 0.25)), (120, (0.8, -0.5, 0.25))])
    key(sweep.data, "energy", 120, 10.0); key_const(sweep.data, "energy", 121, 0.0)
    # Oeffnen C: e 0 -> 1 zwischen 255 und 345, ab 391 wieder zu
    def explode(frame, e, const=False):
        k = key_const if const else key
        k(P_SHELL, "rotation_euler", frame, (-1.75 * e, 0, 0)); k(P_SHELL, "location", frame, (0, 0.0625 + 0.004 * e, 0.022 + 0.004 * e))
        k(P_COOL, "location", frame, (0, 0, 0.042 * e)); k(P_BOARD, "location", frame, (0, 0, 0.012 * e)); k(P_FAN, "location", frame, (0, 0, 0.003 * e))
    explode(1, 0); explode(255, 0); explode(345, 1); explode(390, 1); explode(391, 0, const=True)
    for o in groups.get("Kabel_Antennen", []) + groups.get("Kabel_Luefter", []):
        key_const(o, "hide_render", 1, False); key_const(o, "hide_render", 256, True); key_const(o, "hide_render", 391, False)
    # D: Slab hebt ab und dreht die Unterseite mit dem SlabLink-Fuss zur Kamera
    key(SLAB, "location", 1, (0, 0, 0.005)); key(SLAB, "rotation_euler", 1, (0, 0, 0))
    key(SLAB, "location", 390, (0, 0, 0.005)); key(SLAB, "rotation_euler", 390, (0, 0, 0))
    key(SLAB, "location", 391, (0, 0, 0.005)); key(SLAB, "location", 420, (0, 0, 0.075)); key(SLAB, "location", 470, (0, 0, 0.10)); key(SLAB, "location", 510, (0, 0, 0.10))
    key(SLAB, "rotation_euler", 420, (0, 0, 0)); key(SLAB, "rotation_euler", 470, (math.radians(-115), 0, 0)); key(SLAB, "rotation_euler", 510, (math.radians(-118), 0, 0))
    # E: Dock erscheint, Slab schwebt ein und rastet magnetisch ein
    key(SLAB, "rotation_euler", 511, (0, 0, 0)); key(SLAB, "location", 511, (0, 0, 0.10))
    key(SLAB, "location", 590, (0, 0, 0.022)); key(SLAB, "location", 600, (0, 0, 0.013)); key(SLAB, "location", 780, (0, 0, 0.013))
    for o in groups.get("Dock", []):
        key_const(o, "hide_render", 1, True); key_const(o, "hide_render", 511, False)
    if led:
        b = bsdf(led)
        if b:
            s_in = b.inputs.get("Emission Strength")
            if s_in:
                s_in.default_value = 0.0; s_in.keyframe_insert("default_value", frame=600)
                s_in.default_value = 9.0; s_in.keyframe_insert("default_value", frame=608)
    # G: ein Compute-Cube setzt sich auf den Slab im Dock (SlabLink oben), sein Lichtring geht an
    for o in groups.get("Cube", []) + groups.get("Cube_Boden", []):
        key_const(o, "hide_render", 1, True); key_const(o, "hide_render", 781, False)
    key(CUBE, "location", 781, (0, 0, 0.105)); key(CUBE, "location", 792, (0, 0, 0.105)); key(CUBE, "location", 838, (0, 0, 0.021))
    key(CUBE, "location", 846, (0, 0, 0.013)); key(CUBE, "location", 930, (0, 0, 0.013))
    if cled:
        b = bsdf(cled)
        if b and b.inputs.get("Emission Strength"):
            s_in = b.inputs["Emission Strength"]; s_in.default_value = 0.0; s_in.keyframe_insert("default_value", frame=846)
            s_in.default_value = 7.0; s_in.keyframe_insert("default_value", frame=856)
    # F und G: Titel (am Kamerahalter, blenden ein)
    def title(body, size, y, frame0, frame1, bold=True, cam=None):
        bpy.ops.object.text_add(location=(0, 0, 0)); t = bpy.context.object; t.data.body = body; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
        t.data.size = size; t.parent = cam or cF; t.location = (0, y, -0.55); t.rotation_euler = (0, 0, 0)
        m = bpy.data.materials.new("Titel_" + body[:6]); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.92, 0.94, 0.97, 1); b.inputs["Emission Color"].default_value = (0.92, 0.94, 0.97, 1)
        b.inputs["Emission Strength"].default_value = 1.2
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
        a = b.inputs["Alpha"]; a.default_value = 0.0; a.keyframe_insert("default_value", frame=frame0); a.default_value = 1.0; a.keyframe_insert("default_value", frame=frame1)
        t.data.materials.append(m); return t
    tF1 = title("SLAB", 0.05, 0.085, 690, 720); tF2 = title("22 mm · AM5 · SlabLink · USB4", 0.0105, 0.05, 705, 735)
    tG1 = title("SlabLink", 0.034, 0.088, 860, 885, cam=cG); tG2 = title("auflegen · stapeln · zusammen rechnen", 0.0105, 0.058, 872, 897, cam=cG)
    for t in (tF1, tF2): key_const(t, "hide_render", 1, False); key_const(t, "hide_render", 781, True)   # Titel F nur in Szene F
    for t in (tG1, tG2): key_const(t, "hide_render", 1, True); key_const(t, "hide_render", 781, False)   # Titel G nur in Szene G
    # weiche Kurven
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad and ad.action:
            for c in ad.action.fcurves:
                for kp in c.keyframe_points:
                    if kp.interpolation != 'CONSTANT': kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
    # ---------- Rendern ----------
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    eng = None
    for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: r.engine = e; eng = e; break
        except Exception: pass
    ee = sc.eevee
    for k, v in (("taa_render_samples", 64), ("use_raytracing", True), ("ray_tracing_method", 'SCREEN'), ("use_shadows", True),
                 ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", True)):
        try: setattr(ee, k, v)
        except Exception as e: log(f"eevee.{k}: {e!r}")
    try: ee.ray_tracing_options.resolution_scale = '1'
    except Exception as e: log("rt-scale: " + repr(e))
    try: r.use_motion_blur = True; r.motion_blur_shutter = 0.4
    except Exception as e: log("Bewegungsunschaerfe: " + repr(e))
    r.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e: log("Look: " + repr(e))
    sc.view_settings.exposure = 0.0
    log(f"Engine {eng}, {W}x{H}, {FPS} fps")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Slab_V7_Promo.blend"))
    log("Gespeichert: Slab_V7_Promo.blend")
    if MODE == "stills":
        r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
        for f in (60, 200, 360, 480, 596, 760, 820, 900):
            sc.frame_set(f); r.filepath = os.path.join(OUT, f"still_{f:04d}.png"); t0 = time.time()
            bpy.ops.render.render(write_still=True); log(f"Standbild {f}: {time.time() - t0:.1f} s")
    else:
        r.image_settings.file_format = 'FFMPEG'
        ff = r.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'; ff.ffmpeg_preset = 'GOOD'; ff.gopsize = 30; ff.audio_codec = 'NONE'
        for k, a, b in SHOTS:
            if ONLY and k not in ONLY: continue
            sc.frame_start, sc.frame_end = a, b; tmp = os.path.join(OUT, f"promo_{k}_")
            t0 = time.time(); bpy.ops.render.render(animation=True)
            made = [f for f in os.listdir(OUT) if f.startswith(f"promo_{k}_") and f.endswith(".mp4")]
            if made:
                os.replace(os.path.join(OUT, made[0]), os.path.join(OUT, f"promo_{k}.mp4")); log(f"Szene {k}: {b - a + 1} Bilder in {time.time() - t0:.0f} s -> promo_{k}.mp4")
            else:
                log(f"Szene {k}: keine Datei gefunden")
except Exception:
    log("FEHLER\n" + traceback.format_exc())
log("Ende"); LOG.close()
