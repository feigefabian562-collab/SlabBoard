# Blender 4.4: Slab V9 – schwarze, kantige Produktfamilie ohne Akku (Slab, Dock, Slab Mini, GPU-Dock mit V100, Slab Max)
# Innenleben (Platine, Kühlung, Lüfter) kommt aus Slab_V7.glb, alle Gehäuse werden hier neu gebaut (mm-Maße, kantige Fasen).
# Aufruf: blender.exe -b --factory-startup -P slab_v9_family.py -- <Slab_V7.glb> <Ausgabeordner> <stills|anim> [Szenen A,B | Standbilder 60,200]
import bpy, bmesh, sys, os, math, time, traceback
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = argv[0], argv[1], argv[2]
EXTRA = argv[3] if len(argv) > 3 else ""
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "v9_log.txt"), "a", encoding="utf-8")
def log(m): LOG.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOG.flush()
W, H, FPS = 2560, 1440, 30
SHOTS = [("A", 1, 120), ("B", 121, 240), ("C", 241, 390), ("D", 391, 510), ("E", 511, 660), ("F", 661, 780),
         ("G", 781, 960), ("H", 961, 1110), ("I", 1111, 1290)]
MM = 0.001
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
try:
    log("Blender " + bpy.app.version_string + " | Modus " + MODE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Slab V9"
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
    sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]
    bpy.ops.import_scene.gltf(filepath=GLB)
    imp = [o for o in sc.objects if o.type == 'MESH']
    KEEP = ("Platine", "Kuehlung", "Luefter", "Kabel_Luefter")
    inner = []
    for o in imp:
        g = o.name.split("__")[0]
        if g in KEEP: o["gruppe"] = g; inner.append(o)
        else: bpy.data.objects.remove(o, do_unlink=True)
    log("Innenleben behalten: %d Teile (Akku, altes Gehäuse, altes Dock entfernt)" % len(inner))

    # ---------------- Materialien ----------------
    def mat(name, color, metal=0.0, rough=0.5, emis=None, spec=None, grain=0.0, coat=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
        if spec is not None: b.inputs["Specular IOR Level"].default_value = spec
        if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.25
        if emis: b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = 0.0
        if grain:   # gestrahlte Oberfläche: feines Rauschen als Relief und leicht schwankende Rauheit
            tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); bp = nt.nodes.new("ShaderNodeBump")
            nz.inputs["Scale"].default_value = 2600.0; nz.inputs["Detail"].default_value = 3.0
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            bp.inputs["Strength"].default_value = grain; bp.inputs["Distance"].default_value = 0.00004
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = rough - 0.06; mr.inputs["To Max"].default_value = rough + 0.06
            nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
        return m
    M = {
        "graphit": mat("V9_Graphit", (0.019, 0.0195, 0.021), metal=0.35, rough=0.58, grain=0.35),      # grauschwarz, matt gestrahlt
        "facette": mat("V9_Facette", (0.07, 0.072, 0.077), metal=0.95, rough=0.2),                  # diamantgefräste Kante, dunkel
        "fuge": mat("V9_Fuge", (0.006, 0.006, 0.007), rough=0.55),
        "glas": mat("V9_Schwarzglas", (0.003, 0.003, 0.004), rough=0.06, spec=0.6),
        "gold": mat("V9_Gold", (1.0, 0.76, 0.36), metal=1.0, rough=0.24),
        "magnet": mat("V9_Magnet", (0.25, 0.25, 0.27), metal=1.0, rough=0.35),
        "gummi": mat("V9_Gummi", (0.008, 0.008, 0.009), rough=0.9),
        "gravur": mat("V9_Gravur", (0.16, 0.165, 0.175), metal=0.3, rough=0.75),
        "port": mat("V9_Buchse", (0.004, 0.004, 0.005), rough=0.7),
        "stahl": mat("V9_Stahl", (0.62, 0.63, 0.65), metal=1.0, rough=0.3),
        "pcb": mat("V9_Platine_schwarz", (0.012, 0.013, 0.014), rough=0.38, spec=0.5),
        "sxm": mat("V9_SXM2_Modul", (0.016, 0.045, 0.026), rough=0.4),
        "silizium": mat("V9_Silizium", (0.10, 0.11, 0.14), metal=0.7, rough=0.16),
        "hbm": mat("V9_HBM", (0.05, 0.05, 0.055), metal=0.4, rough=0.3),
        "substrat": mat("V9_Substrat", (0.035, 0.03, 0.02), rough=0.45),
        "kupfer": mat("V9_Kupfer", (0.95, 0.55, 0.38), metal=1.0, rough=0.25),
        "alu": mat("V9_Alu_Lamelle", (0.72, 0.73, 0.75), metal=1.0, rough=0.33),
        "luefter": mat("V9_Luefter", (0.02, 0.02, 0.022), rough=0.55),
        "beige": mat("V9_Stecker", (0.55, 0.50, 0.42), rough=0.6),
        "chip": mat("V9_Chip", (0.02, 0.02, 0.022), rough=0.45),
        "netzteil": mat("V9_Netzteil", (0.10, 0.10, 0.11), metal=0.8, rough=0.45),
        "licht": mat("V9_Licht", (0.02, 0.02, 0.02), emis=(0.92, 0.95, 1.0)),
    }
    LEDS = {}
    def led_mat(key):   # eigenes Leuchtmaterial je Gerät, damit es einzeln animiert werden kann
        m = M["licht"].copy(); m.name = "V9_Licht_" + key; LEDS[key] = m; return m

    # ---------------- Geometrie-Helfer (mm) ----------------
    def rcham(w, d, k, cx=0.0, cy=0.0):   # Rechteck mit 45°-Fasen an den Ecken, 8 Punkte gegen den Uhrzeigersinn
        hw, hd = w / 2, d / 2; k = max(0.05, min(k, hw - 0.01, hd - 0.01))
        p = [(-hw + k, -hd), (hw - k, -hd), (hw, -hd + k), (hw, hd - k), (hw - k, hd), (-hw + k, hd), (-hw, hd - k), (-hw, -hd + k)]
        return [(x + cx, y + cy) for x, y in p]
    def rround(w, d, r, n=10, cx=0.0, cy=0.0):   # abgerundetes Rechteck, 4*(n+1) Punkte
        hw, hd = w / 2, d / 2; r = min(r, hw - 0.01, hd - 0.01); p = []
        for qx, qy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n); p.append((qx + r * math.cos(a) + cx, qy + r * math.sin(a) + cy))
        return p
    def circle(r, n=32, cx=0.0, cy=0.0): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    def stadium(l, w, n=10, cx=0.0, cy=0.0): return rround(l, w, w / 2 - 0.001, n, cx, cy)
    def to3(axis, u, v, a, c):   # 2D-Form (u, v) in einer Ebene, a = Lage entlang der Achse
        if axis == 'Z': return ((c[0] + u) * MM, (c[1] + v) * MM, a * MM)
        if axis == 'Y': return ((c[0] + u) * MM, a * MM, (c[2] + v) * MM)
        return (a * MM, (c[1] + u) * MM, (c[2] + v) * MM)   # axis X: u = y, v = z
    def loft_bm(bm, rings, axis='Z', c=(0, 0, 0), caps=(True, True)):
        vs = [[bm.verts.new(to3(axis, u, v, a, c)) for (u, v) in pts] for pts, a in rings]
        n = len(rings[0][0]); faces = []
        for A, B in zip(vs, vs[1:]):
            for i in range(n):
                j = (i + 1) % n; faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
        if caps[0]: faces.append(bm.faces.new(list(reversed(vs[0]))))
        if caps[1]: faces.append(bm.faces.new(vs[-1]))
        return faces
    def prism_bm(bm, pts, a0, a1, axis='Z', c=(0, 0, 0)): return loft_bm(bm, [(pts, a0), (pts, a1)], axis, c)
    def box_bm(bm, x0, x1, y0, y1, z0, z1): return prism_bm(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
    def frame_bm(bm, outer, inner, a0, a1, axis='Z', c=(0, 0, 0)):   # Rohr zwischen zwei Umrissen gleicher Punktzahl
        O0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in outer]; O1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in outer]
        I0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in inner]; I1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in inner]
        n = len(outer)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((O0[i], O0[j], O1[j], O1[i])); bm.faces.new((I0[j], I0[i], I1[i], I1[j]))
            bm.faces.new((O0[j], O0[i], I0[i], I0[j])); bm.faces.new((O1[i], O1[j], I1[j], I1[i]))
    def mk(name, bm, mats, parent=None, smooth_=False):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        if smooth_:
            for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
        if parent: ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob
    def boolean(target, cutter_bm, op='DIFFERENCE'):
        cut = mk(target.name + "_cut", cutter_bm, M["graphit"])
        cut.matrix_world = target.matrix_world.copy()
        mo = target.modifiers.new("bool", 'BOOLEAN'); mo.operation = op; mo.object = cut; mo.solver = 'EXACT'
        with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
            bpy.ops.object.modifier_apply(modifier=mo.name)
        bpy.data.objects.remove(cut, do_unlink=True)
    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.02
        sc.collection.objects.link(e); e.location = loc
        if parent: e.parent = parent
        bpy.context.view_layer.update()
        return e
    def text(body, size, loc, mat_, parent=None, spacing=1.0, rot=(0, 0, 0), extrude=0.00004, local=False):
        cu = bpy.data.curves.new("Text_" + body[:10], 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        cu.space_character = spacing; cu.extrude = extrude
        ob = bpy.data.objects.new("Text_" + body[:10], cu); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = rot
        if mat_: cu.materials.append(mat_)
        if parent:
            ob.parent = parent
            if not local: ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob
    def disc_on(bm, cx, cy, z0, z1, r, n=24): return prism_bm(bm, circle(r, n, cx, cy), z0, z1)

    # ---------------- Bauteile, die alle Geräte teilen ----------------
    def shell_rings(w, d, k, z0, z1, cham, inset0=0.0):
        """Außenkontur: senkrechte Wand z0..z1-cham, oben 45°-Fase (cham mm)."""
        return [(rcham(w - 2 * inset0, d - 2 * inset0, k), z0), (rcham(w, d, k), z0 + 0.0001 + inset0), (rcham(w, d, k), z1 - cham),
                (rcham(w - 2 * cham, d - 2 * cham, k - cham * 0.586), z1)]
    def lid(name, w, d, k, z0, z1, cham, parent, hollow_to=None, open_top=False):
        bm = bmesh.new()
        rings = [(rcham(w, d, k), z0), (rcham(w, d, k), z1 - cham)]
        if not open_top: rings.append((rcham(w - 2 * cham, d - 2 * cham, k - cham * 0.586), z1))
        faces = loft_bm(bm, rings, caps=(True, not open_top))
        nside = len(rings[0][0])
        for f in faces: f.material_index = 0
        for i in range(nside):                       # senkrechte Eckfasen glänzend
            if i % 2 == 1: faces[i].material_index = 1
        if not open_top:
            for i in range(nside, 2 * nside): faces[i].material_index = 1   # obere 45°-Fase glänzend
        ob = mk(name, bm, [M["graphit"], M["facette"]], parent)
        if hollow_to is not None:
            c = bmesh.new(); prism_bm(c, rcham(w - 3.0, d - 3.0, max(0.3, k - 0.88)), z0 - 0.2, hollow_to); boolean(ob, c)
        return ob
    def band(name, w, d, k, z0, z1, parent, inset=0.7):
        bm = bmesh.new(); prism_bm(bm, rcham(w - 2 * inset, d - 2 * inset, k - inset * 0.586), z0, z1); return mk(name, bm, M["fuge"], parent)
    def plate(name, w, d, k, parent, z0=0.0, z1=1.0):
        bm = bmesh.new(); loft_bm(bm, [(rcham(w - 1.2, d - 1.2, k - 0.25), z0), (rcham(w, d, k), z1)]); return mk(name, bm, M["graphit"], parent)
    def foot_round(prefix, cx, cy, parent, power=False):
        bm = bmesh.new(); disc_on(bm, cx, cy, -4.6, 0.0, 6.0, 32); a = mk(prefix + "_Fuss", bm, M["graphit"], parent)
        bm = bmesh.new(); disc_on(bm, cx, cy, -5.0, -4.6, 5.9, 32); mk(prefix + "_Fuss_Unterseite", bm, M["glas"] if power else M["gummi"], parent)
        if power:   # koaxialer 48-V-Kontakt: Mitte +48 V, Ring Masse (Federkontakte, 9 A)
            bm = bmesh.new(); disc_on(bm, cx, cy, -5.06, -4.95, 1.6, 20); frame_bm(bm, circle(4.6, 32, cx, cy), circle(3.5, 32, cx, cy), -5.06, -4.95)
            mk(prefix + "_Fuss_48V", bm, M["gold"], parent)
        return a
    def link_bar(prefix, cx, cy, parent, rows=12, pitch=1.6, top=False):
        """Kontaktleiste: unten als Fuß (52 x 9 x 5 mm, flache Goldflächen), oben bündige Glasleiste mit Federkontakten."""
        if not top:
            bm = bmesh.new(); prism_bm(bm, stadium(52, 9, 10, cx, cy), -4.6, 0.0); mk(prefix + "_Leiste", bm, M["graphit"], parent)
            bm = bmesh.new(); prism_bm(bm, stadium(51.6, 8.6, 10, cx, cy), -5.0, -4.6); mk(prefix + "_Leiste_Glas", bm, M["glas"], parent)
            bm = bmesh.new()
            for i in range(rows):
                x = cx + (i - (rows - 1) / 2) * pitch
                for dy in (-1.3, 1.3): prism_bm(bm, rround(min(1.0, pitch * 0.62), 1.6, 0.25, 3, x, cy + dy), -5.05, -4.97)
            mk(prefix + "_Leiste_Gold", bm, M["gold"], parent)
            bm = bmesh.new()
            for mx in (cx - 20, cx + 20): disc_on(bm, mx, cy, -5.03, -4.98, 3.0, 24)
            mk(prefix + "_Leiste_Magnet", bm, M["magnet"], parent)
        else:
            bm = bmesh.new(); prism_bm(bm, stadium(rows * pitch + 6.5, 6.5, 10, cx, cy), 21.92, 22.02); mk(prefix + "_Oben_Glas", bm, M["glas"], parent)
            bm = bmesh.new()
            for i in range(rows):
                x = cx + (i - (rows - 1) / 2) * pitch
                for dy in (-1.3, 1.3): disc_on(bm, x, cy + dy, 22.0, 22.16, 0.45, 12)
            mk(prefix + "_Oben_Gold", bm, M["gold"], parent)
    def power_disc_top(prefix, cx, cy, ztop, parent):   # 48-V-Durchleitung nach oben, spannungsfrei bis ein Gerät erkannt ist
        bm = bmesh.new(); disc_on(bm, cx, cy, ztop - 0.08, ztop + 0.02, 5.5, 32); mk(prefix + "_48V_Glas", bm, M["glas"], parent)
        bm = bmesh.new(); disc_on(bm, cx, cy, ztop + 0.0, ztop + 0.03, 1.6, 20); frame_bm(bm, circle(4.6, 32, cx, cy), circle(3.5, 32, cx, cy), ztop, ztop + 0.03)
        mk(prefix + "_48V_Gold", bm, M["gold"], parent)
    def port_cuts(bm, spec, face_y, depth, zc, axis='Y'):
        for kind, x, w_, h_, r_ in spec:
            shape = circle(w_ / 2, 28) if kind == "rund" else rround(w_, h_, r_, 4)
            prism_bm(bm, shape, face_y - depth, face_y + depth, 'Y', (x, 0, zc))
    def port_inserts(prefix, spec, face_y, inward, zc, parent):
        """Buchsen-Innenleben: dunkler Grund, Metallrahmen, bei USB eine Zunge."""
        bm_d = bmesh.new(); bm_s = bmesh.new()
        for kind, x, w_, h_, r_ in spec:
            yb = face_y + inward * 2.4
            if kind == "rund":
                prism_bm(bm_d, circle(w_ / 2 - 0.05, 24), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
                frame_bm(bm_s, circle(w_ / 2 - 0.05, 24), circle(w_ / 2 - 0.55, 24), face_y + inward * 0.6, yb, 'Y', (x, 0, zc))
                continue
            prism_bm(bm_d, rround(w_ - 0.1, h_ - 0.1, r_, 4), yb, yb + inward * 0.3, 'Y', (x, 0, zc))
            frame_bm(bm_s, rround(w_ - 0.1, h_ - 0.1, r_, 4), rround(w_ - 0.7, h_ - 0.7, max(0.1, r_ - 0.3), 4), face_y + inward * 0.5, yb, 'Y', (x, 0, zc))
            if kind in ("usba", "usbc", "hdmi"):
                tw, th = (w_ - 3.0, 1.0) if kind != "usbc" else (w_ - 3.2, 0.7)
                prism_bm(bm_d, rround(tw, th, 0.2, 2), face_y + inward * 0.9, yb, 'Y', (x, 0, zc + (0.8 if kind == "usba" else 0)))
        mk(prefix + "_Buchsen_Grund", bm_d, M["port"], parent); mk(prefix + "_Buchsen_Metall", bm_s, M["stahl"], parent)

    # ================= 1) SLAB (206 x 125 x 22 mm, ohne Akku) =================
    SW, SD, SK = 206.0, 125.0, 3.5
    SLAB = empty("SLAB")
    P_SHELL = empty("Gelenk_Deckel", (0, 0.0625, 0.022), SLAB); P_COOL = empty("Hub_Kuehlung", (0, 0, 0), SLAB)
    P_BOARD = empty("Hub_Platine", (0, 0, 0), SLAB); P_FAN = empty("Hub_Luefter", (0, 0, 0), SLAB)
    PIV = {"Kuehlung": P_COOL, "Platine": P_BOARD, "Luefter": P_FAN, "Kabel_Luefter": P_FAN}
    bpy.context.view_layer.update()
    for o in inner:
        mw = o.matrix_world.copy(); o.parent = PIV[o["gruppe"]]; o.matrix_world = mw
    FRONT = [("rund", -87.0, 6.4, 6.4, 0), ("usbc", -76.0, 9.0, 3.4, 1.6), ("rund", -64.0, 6.2, 6.2, 0), ("usba", -49.0, 13.2, 5.8, 0.5)]
    REAR = [("usba", -79.7, 13.2, 5.8, 0.5), ("usba", -63.95, 13.2, 5.8, 0.5), ("usba", -48.2, 13.2, 5.8, 0.5), ("usbc", -30.0, 9.0, 3.4, 1.6),
            ("hdmi", 3.0, 15.4, 6.2, 0.8), ("rj45", 24.0, 16.4, 13.8, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]
    def slab_shell(prefix, parent, lid_parent, z_top=22.0, top_features=True, logo="SLAB"):
        bp = plate(prefix + "_Bodenplatte", SW, SD, SK, parent)
        b = bmesh.new()       # Ansaugschlitze unter den Lüftern
        for j in range(14):
            y = -52 + j * 8.0; prism_bm(b, rround(36, 1.8, 0.8, 3, 78, y), -1, 2)
        boolean(bp, b)
        band(prefix + "_Fuge", SW, SD, SK, 1.0, 4.0, parent)
        bm = bmesh.new(); prism_bm(bm, [(-17, -0.4), (17, -0.4), (17, 0.4), (-17, 0.4)], -SD / 2 + 0.55, -SD / 2 + 0.85, 'Y', (0, 0, 2.5))
        mk(prefix + "_Lichtlinie", bm, led_mat(prefix), parent)
        L = lid(prefix + "_Deckel", SW, SD, SK, 4.0, z_top, 2.0, lid_parent, hollow_to=z_top - 1.2)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, 12.9); port_cuts(c, REAR, SD / 2, 3.0, 12.9)
        for i in range(24): prism_bm(c, rround(1.8, 11.0, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, 13.0))   # Abluft rechts
        boolean(L, c)
        port_inserts(prefix + "_vorn", FRONT, -SD / 2, 1, 12.9, lid_parent); port_inserts(prefix + "_hinten", REAR, SD / 2, -1, 12.9, lid_parent)
        bm = bmesh.new(); prism_bm(bm, circle(2.75, 28), -SD / 2 + 0.25, -SD / 2 + 2.2, 'Y', (-87.0, 0, 12.9)); mk(prefix + "_Taste", bm, M["graphit"], lid_parent)
        bm = bmesh.new(); frame_bm(bm, circle(3.15, 28), circle(2.85, 28), -SD / 2 + 0.3, -SD / 2 + 1.0, 'Y', (-87.0, 0, 12.9)); mk(prefix + "_Tastenring", bm, LEDS[prefix], lid_parent)
        bm = bmesh.new()      # Lamellen hinter dem Abluftgitter (Kupfer sichtbar)
        for i in range(24): box_bm(bm, SW / 2 - 4.5, SW / 2 - 3.2, -47 + i * 4.0 - 0.15, -47 + i * 4.0 + 0.15, 7.6, 18.4)
        mk(prefix + "_Lamellen_sichtbar", bm, M["kupfer"], parent)
        if top_features:
            link_bar(prefix + "_SlabLink", -68.0, 54.0, lid_parent, top=True)
            power_disc_top(prefix, -89.0, -53.5, z_top, lid_parent)
            text(logo, 0.0065, (0.062, -0.038, z_top * MM + 0.00002), M["gravur"], lid_parent, spacing=1.5)
        foot_round(prefix + "_vl", -89.0, -53.5, parent, power=True); foot_round(prefix + "_vr", 55.0, -53.5, parent)
        link_bar(prefix + "_SlabLink", -68.0, 54.0, parent); link_bar(prefix + "_ELink", 68.0, 54.0, parent, rows=15, pitch=1.3)
        return L
    slab_shell("Slab", SLAB, P_SHELL)
    log("Slab gebaut")

    # ================= 2) DOCK (246 x 166 x 12 mm, Mulde 7,5 mm, Slab sinkt 2,5 mm ein) =================
    DOCK = empty("DOCK")
    def dock_body(prefix, parent, z_top, hollow_from=None, split=None):
        DW, DD, DR = 246.0, 166.0, 28.0
        bm = bmesh.new(); prism_bm(bm, rround(DW - 14, DD - 14, DR - 7, 10), 0.0, 2.0); mk(prefix + "_Sockel", bm, M["gummi"], parent)
        parts = []
        zs = [(2.0, z_top)] if not split else [(2.0, split), (split + 0.8, z_top)]
        for idx, (za, zb) in enumerate(zs):
            last = idx == len(zs) - 1
            rings = [(rround(DW, DD, DR, 10), za), (rround(DW, DD, DR, 10), zb - (3.0 if last else 0.0))]
            if last: rings.append((rround(DW - 6, DD - 6, DR - 3, 10), zb))
            bm = bmesh.new(); faces = loft_bm(bm, rings); nside = len(rings[0][0])
            if last:
                for i in range(nside, 2 * nside): faces[i].material_index = 1
            ob = mk(prefix + ("_Oberteil" if (split and last) else "_Korpus"), bm, [M["graphit"], M["facette"]], parent)
            parts.append(ob)
        if split:
            bm = bmesh.new(); frame_bm(bm, rround(DW - 1.4, DD - 1.4, DR - 0.7, 10), rround(238, 158, 24, 10), split, split + 0.8); mk(prefix + "_Fuge", bm, M["fuge"], parent)
        return parts
    def tray(prefix, top_obj, parent, z_top, elink=False):
        floor = z_top - 7.5
        c = bmesh.new(); prism_bm(c, rcham(208.0, 127.0, 3.9), floor, z_top + 1); boolean(top_obj, c)
        bm = bmesh.new(); frame_bm(bm, rcham(210.6, 129.6, 4.4), rcham(208.0, 127.0, 3.9), z_top - 0.35, z_top + 0.015); mk(prefix + "_Muldenkante", bm, M["facette"], parent)
        bm = bmesh.new(); prism_bm(bm, rcham(207.6, 126.6, 3.8), floor, floor + 0.1); mk(prefix + "_Mulde", bm, M["fuge"], parent)
        # Kontaktfelder im Muldenboden: SlabLink (Federkontakte), 48 V koaxial, Magnete verdeckt; E-Link nur im GPU-Dock
        bm = bmesh.new(); prism_bm(bm, stadium(26, 6.5, 10, -68, 54), floor + 0.1, floor + 0.18); mk(prefix + "_SlabLink_Glas", bm, M["glas"], parent)
        bm = bmesh.new()
        for i in range(12):
            for dy in (-1.3, 1.3): disc_on(bm, -68 + (i - 5.5) * 1.6, 54 + dy, floor + 0.15, floor + 0.45, 0.45, 12)
        if elink:
            for i in range(15):
                for dy in (-1.3, 1.3): disc_on(bm, 68 + (i - 7) * 1.3, 54 + dy, floor + 0.15, floor + 0.45, 0.4, 12)
        disc_on(bm, -89, -53.5, floor + 0.12, floor + 0.6, 1.6, 20); frame_bm(bm, circle(4.6, 32, -89, -53.5), circle(3.5, 32, -89, -53.5), floor + 0.12, floor + 0.3)
        mk(prefix + "_Kontakte", bm, M["gold"], parent)
        bm = bmesh.new(); disc_on(bm, -89, -53.5, floor + 0.1, floor + 0.15, 5.6, 32)
        if elink: prism_bm(bm, stadium(26, 6.5, 10, 68, 54), floor + 0.1, floor + 0.18)
        mk(prefix + "_Kontakt_Glas", bm, M["glas"], parent)
    def front_light(prefix, parent, z_top, length=96.0):
        y = -83.0 + 1.5; z = z_top - 1.5
        bm = bmesh.new(); box_bm(bm, -length / 2, length / 2, -0.35, 0.35, -0.12, 0.12); o = mk(prefix + "_Lichtlinie", bm, led_mat(prefix), parent)
        o.location = (0, y * MM, z * MM); o.rotation_euler = (math.radians(45), 0, 0)
        bm = bmesh.new(); prism_bm(bm, circle(3.4, 28), -0.12, 0.05); o2 = mk(prefix + "_Abhebetaste", bm, M["glas"], parent)
        o2.location = (88 * MM, y * MM, z * MM); o2.rotation_euler = (math.radians(45), 0, 0)
        bm = bmesh.new(); frame_bm(bm, circle(3.8, 28), circle(3.45, 28), -0.1, 0.06); o3 = mk(prefix + "_Abhebering", bm, LEDS.setdefault(prefix + "_taste", M["licht"].copy()), parent)
        o3.location = (88 * MM, y * MM, z * MM); o3.rotation_euler = (math.radians(45), 0, 0)
        LEDS[prefix + "_taste"].name = "V9_Licht_" + prefix + "_taste"
    dk = dock_body("Dock", DOCK, 12.0)[0]
    DPORTS = [("usbc", -88.0, 9.0, 3.4, 1.6), ("rund", -72.0, 7.0, 7.0, 0), ("usbc", -50.0, 9.0, 3.4, 1.6), ("usbc", -36.0, 9.0, 3.4, 1.6),
              ("hdmi", -16.0, 15.4, 6.2, 0.8), ("usba", 70.0, 13.2, 5.8, 0.5), ("usba", 88.0, 13.2, 5.8, 0.5)]
    c = bmesh.new(); port_cuts(c, DPORTS, 83.0, 4.0, 5.6); boolean(dk, c)
    port_inserts("Dock_hinten", DPORTS, 83.0, -1, 5.6, DOCK)
    tray("Dock", dk, DOCK, 12.0); front_light("Dock", DOCK, 12.0)
    text("SLAB DOCK", 0.0042, (-0.085, -0.0735, 0.01202), M["gravur"], DOCK, spacing=1.7)
    log("Dock gebaut")

    # ================= 3) SLAB MINI (128 x 125 x 30 mm) =================
    MINI = empty("MINI")
    MW = 128.0
    plate("Mini_Bodenplatte", MW, SD, SK, MINI); band("Mini_Fuge", MW, SD, SK, 1.0, 4.0, MINI)
    ml = lid("Mini_Deckel", MW, SD, SK, 4.0, 30.0, 2.0, MINI)
    MFRONT = [("rund", -50.0, 6.4, 6.4, 0), ("usbc", -38.0, 9.0, 3.4, 1.6)]
    MREAR = [("hdmi", -40.0, 15.4, 6.2, 0.8), ("usba", -20.0, 13.2, 5.8, 0.5), ("usbc", -2.0, 9.0, 3.4, 1.6), ("rj45", 18.0, 16.4, 13.8, 0.6)]
    c = bmesh.new(); port_cuts(c, MFRONT, -SD / 2, 3.0, 14.0); port_cuts(c, MREAR, SD / 2, 3.0, 14.0)
    for i in range(13): prism_bm(c, rround(2.0, 70.0, 1.0, 3, 6 + i * 4.2, 4.0), 29.2, 31)   # Gitter oben rechts
    boolean(ml, c)
    port_inserts("Mini_vorn", MFRONT, -SD / 2, 1, 14.0, MINI); port_inserts("Mini_hinten", MREAR, SD / 2, -1, 14.0, MINI)
    bm = bmesh.new()
    for i in range(13): box_bm(bm, 6 + i * 4.2 - 0.95, 6 + i * 4.2 + 0.95, -31, 39, 28.6, 29.25)
    mk("Mini_Gitter_Grund", bm, M["port"], MINI)
    bm = bmesh.new(); prism_bm(bm, [(-9, -0.4), (9, -0.4), (9, 0.4), (-9, 0.4)], -SD / 2 + 0.55, -SD / 2 + 0.85, 'Y', (0, 0, 2.5)); mk("Mini_Lichtlinie", bm, led_mat("Mini"), MINI)
    foot_round("Mini_vl", -50.0, -53.5, MINI, power=True); foot_round("Mini_vr", 50.0, -53.5, MINI); foot_round("Mini_hr", 50.0, 54.0, MINI)
    link_bar("Mini_SlabLink", -29.0, 54.0, MINI)
    text("MINI", 0.0055, (0.032, -0.040, 0.03002), M["gravur"], MINI, spacing=1.6)
    log("Mini gebaut")

    # ================= 4) V100-Baugruppe (SXM2-Modul auf eigener Trägerplatine) =================
    def v100(prefix, parent, z0, fin_h, hs_parent, carrier=(180, 100), fans=3, fan_size=60.0, fan_y=-70.0, fin_y=(-48, 52), fan_z=None):
        cw, cd = carrier
        bm = bmesh.new(); box_bm(bm, -cw / 2, cw / 2, -cd / 2 - 5, cd / 2 - 5, z0, z0 + 1.6); mk(prefix + "_Traegerplatine", bm, M["pcb"], parent)
        bm = bmesh.new(); box_bm(bm, -26, 26, -6.5 - 5, 6.5 - 5, z0 + 1.6, z0 + 6.1); mk(prefix + "_MegArray", bm, M["beige"], parent)
        bm = bmesh.new()
        for i in range(6): box_bm(bm, -cw / 2 + 6 + i * 9, -cw / 2 + 12 + i * 9, cd / 2 - 18, cd / 2 - 12, z0 + 1.6, z0 + 3.2)    # 12-V-Eingang, Lüfterregler
        box_bm(bm, cw / 2 - 26, cw / 2 - 6, -12, 4, z0 + 1.6, z0 + 3.0)
        mk(prefix + "_Traeger_Bauteile", bm, M["chip"], parent)
        zm = z0 + 6.1
        bm = bmesh.new(); box_bm(bm, -70, 70, -39 - 5, 39 - 5, zm, zm + 1.3); mk(prefix + "_SXM2", bm, M["sxm"], parent)
        bm = bmesh.new()
        for i in range(10): box_bm(bm, -66 + i * 5.2, -62 + i * 5.2, -42, -37, zm + 1.3, zm + 2.6)                  # Spannungswandler auf dem Modul
        for i in range(10): box_bm(bm, 14 + i * 5.2, 18 + i * 5.2, -42, -37, zm + 1.3, zm + 2.6)
        mk(prefix + "_SXM2_Wandler", bm, M["chip"], parent)
        bm = bmesh.new(); box_bm(bm, -27.5, 27.5, -27.5 - 5, 27.5 - 5, zm + 1.3, zm + 2.5); mk(prefix + "_Gehaeuse_GV100", bm, M["substrat"], parent)
        bm = bmesh.new(); box_bm(bm, -13, 13, -15.5 - 5, 15.5 - 5, zm + 2.5, zm + 3.3); mk(prefix + "_GV100", bm, M["silizium"], parent)
        bm = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1): box_bm(bm, sx * 14.5 - (7.75 if sx > 0 else 0), sx * 14.5 + (0 if sx > 0 else 7.75), sy * 7.0 - 5 - 6, sy * 7.0 - 5 + 6, zm + 2.5, zm + 3.3)
        mk(prefix + "_HBM2", bm, M["hbm"], parent)
        zh = zm + 3.5
        bm = bmesh.new(); box_bm(bm, -70, 70, -39 - 5, 39 - 5, zh, zh + 6.0); mk(prefix + "_Kuehler_Boden", bm, M["kupfer"], hs_parent)
        bm = bmesh.new()
        nf = 50
        for i in range(nf):
            x = -68 + i * (136 / (nf - 1)); box_bm(bm, x - 0.25, x + 0.25, fin_y[0], fin_y[1], zh + 6.0, zh + 6.0 + fin_h)
        mk(prefix + "_Kuehler_Lamellen", bm, M["alu"], hs_parent)
        # Lüfter vorn (blasen nach hinten durch die Lamellen)
        for i in range(fans):
            x = (i - (fans - 1) / 2) * (fan_size + 4)
            zc = fan_z
            c0 = bmesh.new(); prism_bm(c0, rround(fan_size, fan_size, 4, 4), fan_y - 12.5, fan_y + 12.5, 'Y', (x, 0, zc))
            f = mk(prefix + "_Luefter_%d" % i, c0, M["luefter"], parent)
            cut = bmesh.new(); prism_bm(cut, circle(fan_size / 2 - 1.5, 40), fan_y - 14, fan_y + 14, 'Y', (x, 0, zc)); boolean(f, cut)
            bm = bmesh.new(); prism_bm(bm, circle(fan_size * 0.2, 28), fan_y - 9, fan_y + 9, 'Y', (x, 0, zc))
            for b_ in range(7):
                a = 2 * math.pi * b_ / 7; rr = fan_size * 0.33
                pts = [(math.cos(a) * fan_size * 0.18 - math.sin(a) * 2.2, math.sin(a) * fan_size * 0.18 + math.cos(a) * 2.2),
                       (math.cos(a) * fan_size * 0.47 - math.sin(a) * 4.5, math.sin(a) * fan_size * 0.47 + math.cos(a) * 4.5),
                       (math.cos(a) * fan_size * 0.47 + math.sin(a) * 4.5, math.sin(a) * fan_size * 0.47 - math.cos(a) * 4.5),
                       (math.cos(a) * fan_size * 0.18 + math.sin(a) * 2.2, math.sin(a) * fan_size * 0.18 - math.cos(a) * 2.2)]
                prism_bm(bm, pts, fan_y - 4, fan_y + 4, 'Y', (x, 0, zc))
            mk(prefix + "_Fluegel_%d" % i, bm, M["luefter"], parent)

    # ================= 5) GPU-DOCK (246 x 166 x 76 mm, V100 innen, Netzteil 500 W) =================
    GDOCK = empty("GDOCK"); G_TOP = empty("GDock_Deckel_Hub", (0, 0, 0), GDOCK); G_HS = empty("GDock_Kuehler_Hub", (0, 0, 0), GDOCK)
    tub, cover = dock_body("GDock", GDOCK, 76.0, split=40.0)
    cover.parent = G_TOP
    c = bmesh.new(); prism_bm(c, rround(238, 158, 24, 10), 4.0, 41.0); boolean(tub, c)
    c = bmesh.new(); prism_bm(c, rround(238, 158, 24, 10), 39.0, 66.5); boolean(cover, c)
    GPORTS = [("usbc", -60.0, 9.0, 3.4, 1.6), ("usbc", -46.0, 9.0, 3.4, 1.6), ("hdmi", -26.0, 15.4, 6.2, 0.8)]
    for part, zlist in ((tub, (12.0, 17.0, 22.0, 27.0, 32.0)), (cover, (47.0, 52.0, 57.0, 62.0))):
        c = bmesh.new()
        for zz in zlist:
            prism_bm(c, rround(196, 2.4, 1.2, 3), -88, -78, 'Y', (0, 0, zz))                 # Ansauggitter vorn
            prism_bm(c, rround(115, 2.4, 1.2, 3), 78, 88, 'Y', (47.5, 0, zz))                  # Abluftgitter hinten
        if part is tub:
            prism_bm(c, rround(27, 20, 2, 4), 78, 88, 'Y', (-88, 0, 21.0))                    # Kaltgeräte-Buchse
            port_cuts(c, GPORTS, 83.0, 4.0, 8.0)
        boolean(part, c)
    port_inserts("GDock_hinten", GPORTS, 83.0, -1, 8.0, GDOCK)
    bm = bmesh.new(); prism_bm(bm, rround(26.6, 18.6, 2, 4), 80.0, 81.0, 'Y', (-88, 0, 21.0)); box_bm(bm, -95, -81, 80.5, 81.2, 16, 26); mk("GDock_Netzbuchse", bm, M["port"], GDOCK)
    tray("GDock", cover, G_TOP, 76.0, elink=True); front_light("GDock", G_TOP, 76.0)
    v100("GDock", GDOCK, 5.0, 33.0, G_HS, carrier=(190, 96), fans=3, fan_size=60.0, fan_y=-66.0, fin_y=(-48, 44), fan_z=36.0)
    bm = bmesh.new(); box_bm(bm, -105, 105, 50, 78, 5.0, 37.0); mk("GDock_Netzteil_500W", bm, M["netzteil"], GDOCK)
    text("GPU", 0.006, (0.096, -0.0832, 0.068), M["gravur"], G_TOP, spacing=1.6, rot=(math.radians(90), 0, 0))
    log("GPU-Dock gebaut")

    # ================= 6) SLAB MAX (206 x 125 x 70 mm: unten Slab, oben V100) =================
    SMAX = empty("SMAX"); X_TOP = empty("Max_Deckel_Hub", (0, 0, 0), SMAX); X_HS = empty("Max_Kuehler_Hub", (0, 0, 0), SMAX)
    plate("Max_Bodenplatte", SW, SD, SK, SMAX); band("Max_Fuge", SW, SD, SK, 1.0, 4.0, SMAX)
    bm = bmesh.new(); prism_bm(bm, [(-17, -0.4), (17, -0.4), (17, 0.4), (-17, 0.4)], -SD / 2 + 0.55, -SD / 2 + 0.85, 'Y', (0, 0, 2.5)); mk("Max_Lichtlinie", bm, led_mat("Max"), SMAX)
    low = lid("Max_Unterteil", SW, SD, SK, 4.0, 22.0, 0.0, SMAX, open_top=True)
    c = bmesh.new(); prism_bm(c, rcham(SW - 3.0, SD - 3.0, SK - 0.88), 3.8, 22.5); port_cuts(c, FRONT, -SD / 2, 3.0, 12.9); port_cuts(c, REAR, SD / 2, 3.0, 12.9)
    for i in range(24): prism_bm(c, rround(1.8, 11.0, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, 13.0))
    boolean(low, c)
    port_inserts("Max_vorn", FRONT, -SD / 2, 1, 12.9, SMAX); port_inserts("Max_hinten", REAR, SD / 2, -1, 12.9, SMAX)
    bm = bmesh.new(); prism_bm(bm, circle(2.75, 28), -SD / 2 + 0.25, -SD / 2 + 2.2, 'Y', (-87.0, 0, 12.9)); mk("Max_Taste", bm, M["graphit"], SMAX)
    bm = bmesh.new(); frame_bm(bm, circle(3.15, 28), circle(2.85, 28), -SD / 2 + 0.3, -SD / 2 + 1.0, 'Y', (-87.0, 0, 12.9)); mk("Max_Tastenring", bm, LEDS["Max"], SMAX)
    band("Max_Mittelfuge", SW, SD, SK, 22.0, 24.5, SMAX)
    top = lid("Max_Oberteil", SW, SD, SK, 24.5, 70.0, 2.0, X_TOP, hollow_to=68.8)
    c = bmesh.new()
    for i in range(40):
        x = -87.75 + i * 4.5
        prism_bm(c, rround(1.8, 28.0, 0.9, 3), -SD / 2 - 3, -SD / 2 + 3, 'Y', (x, 0, 47.0)); prism_bm(c, rround(1.8, 28.0, 0.9, 3), SD / 2 - 3, SD / 2 + 3, 'Y', (x, 0, 47.0))
    boolean(top, c)
    link_bar("Max_SlabLink", -68.0, 54.0, X_TOP, top=True)
    for o in [o for o in sc.objects if o.name.startswith("Max_SlabLink_Oben")]:
        o.location.z += 48.0 * MM
    power_disc_top("Max", -89.0, -53.5, 70.0, X_TOP)
    text("SLAB MAX", 0.0062, (0.05, -0.036, 0.07002), M["gravur"], X_TOP, spacing=1.5)
    foot_round("Max_vl", -89.0, -53.5, SMAX, power=True); foot_round("Max_vr", 55.0, -53.5, SMAX)
    link_bar("Max_SlabLink", -68.0, 54.0, SMAX); link_bar("Max_ELink", 68.0, 54.0, SMAX, rows=15, pitch=1.3)
    bm = bmesh.new(); box_bm(bm, -101, 101, -60, 60, 24.5, 25.3); mk("Max_Zwischenboden", bm, M["netzteil"], SMAX)
    v100("Max", SMAX, 25.3, 24.0, X_HS, carrier=(184, 104), fans=3, fan_size=38.0, fan_y=-47.0, fin_y=(-36, 56), fan_z=46.3)
    # unten: das Innenleben des Slab als verknüpfte Kopien
    bpy.context.view_layer.update()
    for o in inner:
        cpy = o.copy(); sc.collection.objects.link(cpy); mw = o.matrix_world.copy(); cpy.parent = SMAX; cpy.matrix_world = mw
    log("Slab Max gebaut")

    # ---------------- Studio ----------------
    me = bpy.data.meshes.new("Hohlkehle"); bm = bmesh.new()
    prof = [(-6.0, 0.0), (1.4, 0.0)] + [(1.4 + math.sin(math.radians(a)) * 1.2, 1.2 - math.cos(math.radians(a)) * 1.2) for a in range(6, 91, 6)] + [(2.6, 4.0)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-8.0, 8.0)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("Hohlkehle", me); sc.collection.objects.link(cyc)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat("Studioboden", (0.028, 0.029, 0.032), rough=0.55, spec=0.3))
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = 0.07
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = bpy.data.images.load(hdr); nt.links.new(tex.outputs[0], bg.inputs[0])
    except Exception as e:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1); log("HDRI fehlt: " + repr(e))
    ORIG = empty("Lichtziel", (0, 0, 0.02))
    def area(name, loc, size, power, shape='SQUARE', size_y=None):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.shape = shape; d.size = size
        if size_y: d.size_y = size_y
        o = bpy.data.objects.new(name, d); o.location = loc; sc.collection.objects.link(o)
        c = o.constraints.new('TRACK_TO'); c.target = ORIG; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        return o
    area("Licht_Haupt", (0.5, -0.6, 0.7), 0.6, 24)
    area("Licht_Oben", (0.0, -0.1, 1.0), 1.4, 28, 'RECTANGLE', 0.5)
    area("Licht_Kante_hinten", (0.0, 0.8, 0.45), 1.8, 20, 'RECTANGLE', 0.35)
    area("Licht_Kante_links", (-0.8, 0.2, 0.3), 0.9, 12, 'RECTANGLE', 0.2)
    area("Licht_Fuell", (-0.7, -0.4, 0.35), 0.8, 5)
    sweep = area("Licht_Streifen", (-0.8, -0.5, 0.25), 0.04, 12, 'RECTANGLE', 0.8)

    # ---------------- Kameras ----------------
    CAMS = {}
    def camera(key, lens, fstop):
        cd = bpy.data.cameras.new("Kamera_" + key); cd.lens = lens; cd.sensor_width = 36
        cam = bpy.data.objects.new("Kamera_" + key, cd); sc.collection.objects.link(cam)
        tgt = empty("Ziel_" + key); tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
        cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
        CAMS[key] = (cam, tgt, lens); return cam, tgt
    def path(obj, keys):
        for f, v in keys: obj.location = v; obj.keyframe_insert("location", frame=f)
    cA, tA = camera("A", 85, 4.0); path(cA, [(1, (-0.44, -0.44, 0.06)), (120, (0.10, -0.48, 0.065))]); path(tA, [(1, (-0.05, -0.06, 0.016)), (120, (0.03, -0.06, 0.016))])
    cB, tB = camera("B", 55, 5.6)
    for f in range(121, 241, 10):
        a = math.radians(230 + 70 * smooth((f - 121) / 119)); cB.location = (0.48 * math.cos(a), 0.48 * math.sin(a), 0.2); cB.keyframe_insert("location", frame=f)
    path(tB, [(121, (0, 0, 0.014)), (240, (0, 0, 0.014))])
    cC, tC = camera("C", 45, 8.0); path(cC, [(241, (0.34, -0.42, 0.40)), (390, (0.28, -0.34, 0.34))]); path(tC, [(241, (0, 0.015, 0.03)), (390, (0, 0.015, 0.035))])
    cD, tD = camera("D", 55, 5.6); path(cD, [(391, (0.03, -0.50, 0.13)), (510, (-0.02, -0.42, 0.11))]); path(tD, [(391, (0, -0.01, 0.06)), (470, (0, -0.02, 0.09)), (510, (0, -0.02, 0.09))])
    cE, tE = camera("E", 50, 5.6); path(cE, [(511, (0.42, -0.48, 0.17)), (660, (0.34, -0.40, 0.13))]); path(tE, [(511, (0, 0, 0.04)), (600, (0, 0, 0.02)), (660, (0, 0, 0.02))])
    cF, tF = camera("F", 50, 5.6); path(cF, [(661, (-0.40, -0.46, 0.27)), (780, (-0.33, -0.39, 0.23))]); path(tF, [(661, (-0.01, 0, 0.05)), (780, (-0.01, 0, 0.04))])
    cG, tG = camera("G", 42, 6.3); path(cG, [(781, (0.44, -0.56, 0.48)), (880, (0.36, -0.47, 0.46)), (960, (0.42, -0.50, 0.36))]); path(tG, [(781, (0, 0.02, 0.04)), (870, (0, 0.03, 0.05)), (960, (0, 0, 0.065))])
    cH, tH = camera("H", 48, 6.3); path(cH, [(961, (-0.46, -0.50, 0.30)), (1110, (-0.38, -0.43, 0.27))]); path(tH, [(961, (0, 0, 0.04)), (1110, (0, 0, 0.055))])
    cI, tI = camera("I", 40, 8.0); path(cI, [(1111, (-0.06, -1.10, 0.36)), (1290, (0.06, -1.02, 0.31))]); path(tI, [(1111, (0, 0, 0.045)), (1290, (0, 0, 0.04))])
    for k, a, b in SHOTS:
        m = sc.timeline_markers.new("Szene_" + k, frame=a); m.camera = CAMS[k][0]
    sc.camera = cA

    # ---------------- Bewegungen ----------------
    def key(obj, p, frame, value): setattr(obj, p, value); obj.keyframe_insert(p, frame=frame)
    def key_const(obj, p, frame, value):
        setattr(obj, p, value); obj.keyframe_insert(p, frame=frame)
        ad = obj.animation_data
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                if c_.data_path == p:
                    for kp in c_.keyframe_points:
                        if int(round(kp.co[0])) == frame: kp.interpolation = 'CONSTANT'
    def visible(objs, ranges):
        """ranges: Liste (von, bis) in Bildern, in denen die Objekte sichtbar sind."""
        for o in objs:
            key_const(o, "hide_render", 1, True)
            for a, b in ranges: key_const(o, "hide_render", a, False); key_const(o, "hide_render", b + 1, True)
    def kids(root):
        out = []
        def rec(o):
            for ch in o.children: out.append(ch); rec(ch)
        rec(root); return [o for o in out if o.type in ('MESH', 'FONT')]
    def led(key_, frames):
        m = LEDS[key_]; b = m.node_tree.nodes["Principled BSDF"]; s_in = b.inputs["Emission Strength"]
        for f, v in frames: s_in.default_value = v; s_in.keyframe_insert("default_value", frame=f)
    path(sweep, [(1, (-0.8, -0.5, 0.25)), (120, (0.8, -0.5, 0.25))]); key(sweep.data, "energy", 120, 12.0); key_const(sweep.data, "energy", 121, 0.0)
    # Sichtbarkeit je Szene
    visible(kids(SLAB), [(1, 780), (896, 960), (1111, 1290)])
    visible(kids(DOCK), [(511, 780), (1111, 1290)])
    visible(kids(MINI), [(661, 780), (1111, 1290)])
    visible(kids(GDOCK), [(781, 960), (1111, 1290)])
    visible(kids(SMAX), [(961, 1290)])
    # Slab: C öffnen, D Unterseite, E ins Dock, G aufs GPU-Dock, I zurück ins Dock
    def explode(frame, e, const=False):
        k_ = key_const if const else key
        k_(P_SHELL, "rotation_euler", frame, (-1.75 * e, 0, 0)); k_(P_SHELL, "location", frame, (0, 0.0625 + 0.004 * e, 0.022 + 0.004 * e))
        k_(P_COOL, "location", frame, (0, 0, 0.042 * e)); k_(P_BOARD, "location", frame, (0, 0, 0.012 * e)); k_(P_FAN, "location", frame, (0, 0, 0.003 * e))
    explode(1, 0); explode(255, 0); explode(345, 1); explode(390, 1); explode(391, 0, const=True)
    key(SLAB, "location", 1, (0, 0, 0.005)); key(SLAB, "rotation_euler", 1, (0, 0, 0)); key(SLAB, "location", 390, (0, 0, 0.005)); key(SLAB, "rotation_euler", 390, (0, 0, 0))
    key(SLAB, "location", 420, (0, 0, 0.07)); key(SLAB, "location", 470, (0, 0, 0.095)); key(SLAB, "location", 510, (0, 0, 0.095))
    key(SLAB, "rotation_euler", 420, (0, 0, 0)); key(SLAB, "rotation_euler", 470, (math.radians(-112), 0, 0)); key(SLAB, "rotation_euler", 510, (math.radians(-116), 0, 0))
    key_const(SLAB, "rotation_euler", 511, (0, 0, 0)); key_const(SLAB, "location", 511, (0, 0, 0.11))
    key(SLAB, "location", 540, (0, 0, 0.11)); key(SLAB, "location", 590, (0, 0, 0.0175)); key(SLAB, "location", 600, (0, 0, 0.0095)); key(SLAB, "location", 780, (0, 0, 0.0095))
    key_const(SLAB, "location", 781, (0, 0, 0.17)); key(SLAB, "location", 900, (0, 0, 0.17)); key(SLAB, "location", 938, (0, 0, 0.081)); key(SLAB, "location", 946, (0, 0, 0.0735))
    key(SLAB, "location", 960, (0, 0, 0.0735)); key_const(SLAB, "location", 1111, (-0.31, 0, 0.0095))
    key_const(DOCK, "location", 1, (0, 0, 0)); key_const(DOCK, "location", 1111, (-0.31, 0, 0))
    key_const(MINI, "location", 1, (-0.039, 0, 0.14)); key(MINI, "location", 690, (-0.039, 0, 0.14)); key(MINI, "location", 735, (-0.039, 0, 0.044))
    key(MINI, "location", 742, (-0.039, 0, 0.0365)); key(MINI, "location", 780, (-0.039, 0, 0.0365)); key_const(MINI, "location", 1111, (-0.349, 0, 0.0365))
    key_const(GDOCK, "location", 1, (0, 0, 0))
    key(G_TOP, "location", 781, (0, 0, 0)); key(G_TOP, "location", 805, (0, 0, 0)); key(G_TOP, "location", 850, (0, 0.16, 0.11)); key(G_TOP, "location", 875, (0, 0.16, 0.11)); key(G_TOP, "location", 900, (0, 0, 0))
    key(G_HS, "location", 781, (0, 0, 0)); key(G_HS, "location", 815, (0, 0, 0)); key(G_HS, "location", 852, (0, 0.06, 0.07)); key(G_HS, "location", 875, (0, 0.06, 0.07)); key(G_HS, "location", 897, (0, 0, 0))
    key_const(SMAX, "location", 1, (0, 0, 0.005)); key_const(SMAX, "location", 1111, (0.30, 0, 0.005))
    key(X_TOP, "location", 961, (0, 0, 0)); key(X_TOP, "location", 990, (0, 0, 0)); key(X_TOP, "location", 1040, (0, 0, 0.075)); key(X_TOP, "location", 1110, (0, 0, 0.078))
    key_const(X_TOP, "location", 1111, (0, 0, 0))
    key(X_HS, "location", 961, (0, 0, 0)); key(X_HS, "location", 1000, (0, 0, 0)); key(X_HS, "location", 1042, (0, 0, 0.034)); key(X_HS, "location", 1110, (0, 0, 0.036))
    key_const(X_HS, "location", 1111, (0, 0, 0))
    # Lichter
    led("Slab", [(1, 2.5), (946, 2.5)]); led("Dock", [(1, 0.0), (600, 0.0), (608, 6.0)]); led("Dock_taste", [(1, 0.0), (604, 0.0), (612, 2.0)])
    led("Mini", [(1, 0.0), (742, 0.0), (750, 4.0)]); led("GDock", [(1, 3.0), (946, 3.0), (952, 8.0), (1111, 5.0)]); led("GDock_taste", [(1, 1.5)])
    led("Max", [(1, 3.0)])
    # Titel, an der Kamera, im Schärfebereich
    def title(cam_key, body, rel_size, rel_y, f0, f1, vis):
        cam, tgt, lens = CAMS[cam_key]
        sc.frame_set(f1); bpy.context.view_layer.update()
        d = (cam.matrix_world.translation - tgt.matrix_world.translation).length * 0.92
        half_h = d * (18.0 / lens) * 9 / 16
        t = text(body, rel_size * half_h, (0, rel_y * half_h, -d), None, cam, local=True)
        m = bpy.data.materials.new("Titel_" + body[:8]); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.93, 0.95, 0.98, 1); b.inputs["Emission Color"].default_value = (0.93, 0.95, 0.98, 1); b.inputs["Emission Strength"].default_value = 1.1
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
        a = b.inputs["Alpha"]; a.default_value = 0.0; a.keyframe_insert("default_value", frame=f0); a.default_value = 1.0; a.keyframe_insert("default_value", frame=f1)
        t.data.materials.clear(); t.data.materials.append(m)
        visible([t], [vis])
    # Titel: siehe titles_v9.py (werden nach dem Rendern scharf über das Video gelegt)
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                for kp in c_.keyframe_points:
                    if kp.interpolation != 'CONSTANT': kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'

    # ---------------- Rendern ----------------
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: r.engine = e; break
        except Exception: pass
    ee = sc.eevee
    for k, v in (("taa_render_samples", 64), ("use_raytracing", True), ("ray_tracing_method", 'SCREEN'), ("use_shadows", True),
                 ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", True)):
        try: setattr(ee, k, v)
        except Exception as e: log(f"eevee.{k}: {e!r}")
    try: r.use_motion_blur = True; r.motion_blur_shutter = 0.4
    except Exception as e: log("Bewegungsunschaerfe: " + repr(e))
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = 0.15
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Slab_V9_Familie.blend"))
    log("Gespeichert: Slab_V9_Familie.blend, %d Objekte" % len(sc.objects))
    if MODE == "stills":
        frames = [int(x) for x in EXTRA.split(",")] if EXTRA else [60, 200, 345, 470, 640, 770, 860, 955, 1060, 1220]
        r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
        for f in frames:
            sc.frame_set(f); r.filepath = os.path.join(OUT, f"v9_{f:04d}.png"); t0 = time.time()
            bpy.ops.render.render(write_still=True); log(f"Standbild {f}: {time.time() - t0:.1f} s")
    elif MODE == "glb":
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "Slab_V9_Familie.glb"), export_apply=True, export_animations=False)
        log("GLB exportiert")
    else:
        ONLY = EXTRA.split(",") if EXTRA else None
        r.image_settings.file_format = 'FFMPEG'
        ff = r.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'; ff.ffmpeg_preset = 'GOOD'; ff.gopsize = 30; ff.audio_codec = 'NONE'
        for k, a, b in SHOTS:
            if ONLY and k not in ONLY: continue
            sc.frame_start, sc.frame_end = a, b
            for f in os.listdir(OUT):
                if f.startswith(f"v9_{k}_") and f.endswith(".mp4"): os.remove(os.path.join(OUT, f))
            r.filepath = os.path.join(OUT, f"v9_{k}_")
            t0 = time.time(); bpy.ops.render.render(animation=True)
            made = [f for f in os.listdir(OUT) if f.startswith(f"v9_{k}_") and f.endswith(".mp4")]
            if made:
                os.replace(os.path.join(OUT, made[0]), os.path.join(OUT, f"v9_{k}.mp4")); log(f"Szene {k}: {b - a + 1} Bilder in {time.time() - t0:.0f} s -> v9_{k}.mp4")
            else:
                log(f"Szene {k}: keine Datei gefunden")
except Exception:
    log("FEHLER\n" + traceback.format_exc())
log("Ende"); LOG.close()
