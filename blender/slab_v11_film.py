# Blender 4.4: Slab V11 – Film in 1440p (privater Nachbau, Gehäuse MJF-gedruckt, Platinen schwarz): Wechselakku (Slab, Dock, Monitor), versteckte Kontakte, Noctua, GPU-Dock und Slab Max mit V100,
# Slab Display mit Slab auf dem Rücken, alle Geräte normal und flach. Innenleben aus Slab_V7.glb, Gehäuse hier neu.
# Aufruf: blender.exe -b --factory-startup -P slab_v11_film.py -- <Slab_V7.glb> <Ausgabe> <stills|anim|blend> <Bilder oder Szenen> <Prozent> <Samples> [save] [neu]
import bpy, bmesh, sys, os, math, time, traceback, json
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = argv[0], argv[1], argv[2]
EXTRA = argv[3] if len(argv) > 3 and argv[3] != "-" else ""
PCT = int(argv[4]) if len(argv) > 4 else 100
SAMPLES = int(argv[5]) if len(argv) > 5 else 32
SAVE = "save" in argv[6:]
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "v11_log.txt"), "a", encoding="utf-8")
def log(m): LOG.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOG.flush()
MM = 0.001
try:
    log("Blender " + bpy.app.version_string + " | V11 " + MODE + " " + EXTRA)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Slab V10"
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
    bpy.ops.import_scene.gltf(filepath=GLB)
    imp = [o for o in sc.objects if o.type == 'MESH']
    KEEP = ("Platine", "Kuehlung", "Luefter", "Kabel_Luefter")
    inner = []
    for o in imp:
        g = o.name.split("__")[0]
        if g in KEEP: o["gruppe"] = g; inner.append(o)
        else: bpy.data.objects.remove(o, do_unlink=True)
    log("Innenleben: %d Teile (Akku aus V7 entfernt, ersetzt durch SlabPack)" % len(inner))
    # ---------------- Materialien ----------------
    def mat(name, color, metal=0.0, rough=0.5, emis=None, spec=None, grain=0.0, coat=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
        if spec is not None: b.inputs["Specular IOR Level"].default_value = spec
        if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.25
        if emis: b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = 0.0
        if grain:   # gestrahlte Oberfläche: feines Rauschen als Relief und leicht schwankende Rauheit
            tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); bp = nt.nodes.new("ShaderNodeBump")
            nz.inputs["Scale"].default_value = 5200.0; nz.inputs["Detail"].default_value = 3.0
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            bp.inputs["Strength"].default_value = grain; bp.inputs["Distance"].default_value = 0.00004
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = rough - 0.06; mr.inputs["To Max"].default_value = rough + 0.06
            nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
        return m
    M = {
        "graphit": mat("V11_PA12_MJF", (0.0105, 0.0105, 0.0115), metal=0.0, rough=0.6, grain=0.55, spec=0.36),   # MJF PA12 schwarz, gestrahlt
        "facette": mat("V11_PA12_geglaettet", (0.014, 0.0145, 0.016), metal=0.0, rough=0.3, spec=0.5),  # dampfgeglättete Fase
        "fuge": mat("V9_Fuge", (0.006, 0.006, 0.007), rough=0.55),
        "glas": mat("V9_Schwarzglas", (0.003, 0.003, 0.004), rough=0.06, spec=0.6),
        "gold": mat("V9_Gold", (1.0, 0.76, 0.36), metal=1.0, rough=0.24),
        "magnet": mat("V9_Magnet", (0.25, 0.25, 0.27), metal=1.0, rough=0.35),
        "gummi": mat("V9_Gummi", (0.008, 0.008, 0.009), rough=0.9),
        "gravur": mat("V9_Gravur", (0.16, 0.165, 0.175), metal=0.3, rough=0.75),
        "port": mat("V9_Buchse", (0.004, 0.004, 0.005), rough=0.7),
        "stahl": mat("V9_Stahl", (0.62, 0.63, 0.65), metal=1.0, rough=0.3),
        "pcb": mat("V11_Platine_schwarz", (0.006, 0.0065, 0.007), rough=0.3, spec=0.5, coat=0.35),
        "sxm": mat("V11_SXM2_Modul", (0.008, 0.011, 0.01), rough=0.32, coat=0.3),
        "silizium": mat("V9_Silizium", (0.10, 0.11, 0.14), metal=0.7, rough=0.16),
        "hbm": mat("V9_HBM", (0.05, 0.05, 0.055), metal=0.4, rough=0.3),
        "substrat": mat("V9_Substrat", (0.035, 0.03, 0.02), rough=0.45),
        "kupfer": mat("V9_Kupfer", (0.95, 0.55, 0.38), metal=1.0, rough=0.25),
        "alu": mat("V9_Alu_Lamelle", (0.72, 0.73, 0.75), metal=1.0, rough=0.33),
        "luefter": mat("V9_Luefter", (0.02, 0.02, 0.022), rough=0.55),
        "beige": mat("V9_Stecker", (0.55, 0.50, 0.42), rough=0.6),
        "chip": mat("V9_Chip", (0.02, 0.02, 0.022), rough=0.45),
        "netzteil": mat("V9_Netzteil", (0.10, 0.10, 0.11), metal=0.8, rough=0.45),
        "licht": mat("V11_Linse_aus", (0.012, 0.012, 0.013), rough=0.2, spec=0.6),
    }
    LEDS = {}
    def led_mat(key):   # eigenes Leuchtmaterial je Gerät, damit es einzeln animiert werden kann
        m = M["licht"].copy(); m.name = "V11_Linse_" + key; LEDS[key] = m; return m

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
    def legend(prefix, items, face_y, zrow, parent, size=1.5, back=True):
        """Gravierte Anschlussbeschriftung über den Buchsen (Rückseite: Blick von +y)."""
        for txt_, x_ in items:
            text(txt_, size * MM, (x_ * MM, face_y * MM + (0.00003 if back else -0.00003), zrow * MM), M["gravur"], parent, spacing=1.15,
                 rot=(math.radians(90), 0, math.radians(180) if back else 0))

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
    def link_bar(prefix, cx, cy, parent, rows=12, pitch=1.6, top=False, ztop=22.0):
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
            bm = bmesh.new(); prism_bm(bm, stadium(rows * pitch + 6.5, 6.5, 10, cx, cy), ztop - 0.08, ztop + 0.02); mk(prefix + "_Oben_Glas", bm, M["glas"], parent)
            bm = bmesh.new()
            for i in range(rows):
                x = cx + (i - (rows - 1) / 2) * pitch
                for dy in (-1.3, 1.3): disc_on(bm, x, cy + dy, ztop, ztop + 0.16, 0.45, 12)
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

    def v100(prefix, parent, z0, fin_h, hs_parent, carrier=(180, 100), fans=3, fan_size=60.0, fan_y=-70.0, fin_y=(-48, 52), fan_z=None,
             fin_w=136.0, nfins=50, fin_t=0.5, vc=False, fin_mat=None):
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
        zf = zh + 6.0
        if vc:   # Vapor Chamber verteilt die Wärme auf das ganze Lamellenpaket
            bm = bmesh.new(); box_bm(bm, -fin_w / 2 - 1, fin_w / 2 + 1, fin_y[0] - 1, fin_y[1] + 1, zh + 6.0, zh + 9.0); mk(prefix + "_Vapor_Chamber", bm, M["kupfer"], hs_parent); zf = zh + 9.0
        bm = bmesh.new()
        for i in range(nfins):
            x = -fin_w / 2 + i * (fin_w / (nfins - 1)); box_bm(bm, x - fin_t / 2, x + fin_t / 2, fin_y[0], fin_y[1], zf, zh + 6.0 + fin_h)
        mk(prefix + "_Kuehler_Lamellen", bm, fin_mat or M["alu"], hs_parent)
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
    # ================= V10: Produkte (alle am Ursprung gebaut, danach in ihre Sets verschoben) =================
    from mathutils import Matrix, Vector, Euler
    SW, SD, SK = 206.0, 125.0, 3.5
    FRONT = [("rund", -87.0, 6.4, 6.4, 0), ("usbc", -76.0, 9.0, 3.4, 1.6), ("rund", -64.0, 6.2, 6.2, 0), ("usba", -49.0, 13.2, 5.8, 0.5)]
    REAR = [("usba", -79.7, 13.2, 5.8, 0.5), ("usba", -63.95, 13.2, 5.8, 0.5), ("usba", -48.2, 13.2, 5.8, 0.5), ("usbc", -30.0, 9.0, 3.4, 1.6),
            ("hdmi", 3.0, 15.4, 6.2, 0.8), ("rj45", 24.0, 16.4, 13.8, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]
    REAR_SLIM = REAR[:5] + [("rj45", 24.0, 16.4, 8.4, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]
    M["nb"] = mat("Noctua_Rahmen", (0.56, 0.45, 0.34), rough=0.62)
    M["nbr"] = mat("Noctua_Fluegel", (0.20, 0.105, 0.065), rough=0.5)
    M["gummi2"] = mat("V10_Gummi_satin", (0.012, 0.012, 0.013), rough=0.72, spec=0.35)
    M["pack"] = mat("V10_Pack", (0.03, 0.031, 0.034), metal=0.2, rough=0.45)
    M["schrift"] = mat("V10_Schrift", (0.55, 0.56, 0.58), rough=0.6)
    M["feder"] = mat("V10_Feder", (0.7, 0.7, 0.72), metal=1.0, rough=0.25)
    M["schnitt"] = mat("V10_Schnittflaeche", (0.22, 0.225, 0.24), metal=0.0, rough=0.5)
    M["gruen"] = M["pcb"]
    for o in inner:   # Lüfter im Slab: Noctua NF-A4x10 5V PWM (beige Rahmen, braune Flügel)
        g = o.name.split("__")[-1]
        if o.name.startswith("Luefter__") and g in ("fan", "dark"): o.data.materials[0] = M["nb"]
        if o.name.startswith("Luefter__") and g == "blade": o.data.materials[0] = M["nbr"]
    n_pcb = 0
    for o in inner:
        for i_, ms in enumerate(o.material_slots):
            m_ = ms.material
            b_ = m_.node_tree.nodes.get("Principled BSDF") if (m_ and m_.use_nodes) else None
            if b_ is None: continue
            c_ = b_.inputs["Base Color"].default_value
            if c_[1] > c_[0] * 1.3 and c_[1] > c_[2] * 1.05 and c_[1] > 0.01: o.material_slots[i_].material = M["pcb"]; n_pcb += 1
    log("Platinen schwarz: %d Materialplätze ersetzt" % n_pcb)
    ITEMS = {}
    def root(name):
        r_ = empty(name); ITEMS[name] = r_; return r_
    def set_led(key_, v):
        return   # V11: keine Leuchten
    def lichtlinie(prefix, parent, half=17.0, y=None, z=2.5):
        y = -SD / 2 if y is None else y
        bm = bmesh.new(); prism_bm(bm, [(-half, -0.4), (half, -0.4), (half, 0.4), (-half, 0.4)], y + 0.55, y + 0.85, 'Y', (0, 0, z))
        mk(prefix + "_Lichtlinie", bm, led_mat(prefix), parent)
    def clone_inner(parent):
        bpy.context.view_layer.update()
        for o in inner:
            c_ = o.copy(); sc.collection.objects.link(c_); c_.hide_render = False; c_.hide_viewport = False
            c_.parent = parent; c_.matrix_parent_inverse = Matrix.Identity(4); c_.matrix_world = o.matrix_world.copy()
    def attach(child, parent, loc_mm=(0, 0, 0), rot=(0, 0, 0)):
        child.parent = parent; child.matrix_parent_inverse = Matrix.Identity(4)
        child.location = tuple(v * MM for v in loc_mm); child.rotation_euler = rot

    # ---------- Noctua-Lüfter (Rahmen beige, 9 Flügel braun, Ecken braun), Luft entlang Y ----------
    def noctua(prefix, parent, cx, cy, cz, size, depth):
        out = rround(size, size, size * 0.09, 10)
        inn = [((size / 2 - size * 0.045) * math.cos(math.atan2(v, u)), (size / 2 - size * 0.045) * math.sin(math.atan2(v, u))) for u, v in out]
        bm = bmesh.new(); frame_bm(bm, out, inn, cy - depth / 2, cy + depth / 2, 'Y', (cx, 0, cz)); mk(prefix + "_Rahmen", bm, M["nb"], parent)
        bm = bmesh.new(); prism_bm(bm, circle(size * 0.2, 28), cy - depth * 0.42, cy + depth * 0.42, 'Y', (cx, 0, cz))
        for b_ in range(9):
            a = 2 * math.pi * b_ / 9; r0, r1 = size * 0.19, size * 0.45; w0, w1 = size * 0.05, size * 0.15
            pts = [(math.cos(a) * r0 - math.sin(a) * w0, math.sin(a) * r0 + math.cos(a) * w0), (math.cos(a + 0.35) * r1 - math.sin(a + 0.35) * w1 * 0.4, math.sin(a + 0.35) * r1 + math.cos(a + 0.35) * w1 * 0.4),
                   (math.cos(a + 0.12) * r1, math.sin(a + 0.12) * r1), (math.cos(a) * r0 + math.sin(a) * w0, math.sin(a) * r0 - math.cos(a) * w0)]
            prism_bm(bm, pts, cy - depth * 0.22, cy + depth * 0.22, 'Y', (cx, 0, cz))
        mk(prefix + "_Fluegel", bm, M["nbr"], parent)
        bm = bmesh.new()
        for sx in (-1, 1):
            for sz in (-1, 1):
                for yy in (cy - depth / 2 - 0.6, cy + depth / 2):
                    box_bm(bm, cx + sx * size * 0.42 - 2.2, cx + sx * size * 0.42 + 2.2, yy, yy + 0.6, cz + sz * size * 0.42 - 2.2, cz + sz * size * 0.42 + 2.2)
        mk(prefix + "_Ecken", bm, M["nbr"], parent)

    # ---------- Kontakte V10: unten gummiert, Kontaktflächen versenkt; oben bündige Gummileiste ----------
    def foot10_round(prefix, cx, cy, parent, power=False):
        bm = bmesh.new(); disc_on(bm, cx, cy, -4.6, 0.0, 6.0, 32); mk(prefix + "_Fuss", bm, M["graphit"], parent)
        bm = bmesh.new(); disc_on(bm, cx, cy, -5.0, -4.6, 5.9, 32); mk(prefix + "_Fuss_Gummi", bm, M["gummi2"], parent)
        if power:   # 48 V koaxial: Mitte +48 V, Ring Masse, 0,25 mm versenkt in einem dunklen Ring
            bm = bmesh.new(); frame_bm(bm, circle(4.3, 32, cx, cy), circle(1.9, 32, cx, cy), -5.02, -4.99); mk(prefix + "_Fuss_Ring", bm, M["port"], parent)
            bm = bmesh.new(); disc_on(bm, cx, cy, -4.9, -4.8, 1.2, 16); frame_bm(bm, circle(3.6, 32, cx, cy), circle(3.2, 32, cx, cy), -4.9, -4.8); mk(prefix + "_Fuss_48V", bm, M["gold"], parent)
    def foot10_bar(prefix, cx, cy, parent, rows=12, pitch=2.2):
        bm = bmesh.new(); prism_bm(bm, stadium(52, 9, 10, cx, cy), -4.6, 0.0); mk(prefix + "_Leiste", bm, M["graphit"], parent)
        bm = bmesh.new(); prism_bm(bm, stadium(51.6, 8.6, 10, cx, cy), -5.0, -4.6); mk(prefix + "_Leiste_Gummi", bm, M["gummi2"], parent)
        bm = bmesh.new()
        for dy in (-1.3, 1.3): prism_bm(bm, stadium(rows * pitch + 1.0, 1.1, 4, cx, cy + dy), -5.02, -4.99)
        mk(prefix + "_Leiste_Schlitz", bm, M["port"], parent)
        bm = bmesh.new()
        for i in range(rows):
            x = cx + (i - (rows - 1) / 2) * pitch
            for dy in (-1.3, 1.3): box_bm(bm, x - 0.3, x + 0.3, cy + dy - 0.4, cy + dy + 0.4, -4.82, -4.78)
        mk(prefix + "_Leiste_Pads", bm, M["gold"], parent)
    def top_strip(prefix, cx, cy, ztop, parent, rows=12, pitch=2.2):
        bm = bmesh.new(); prism_bm(bm, stadium(rows * pitch + 6.5, 6.5, 10, cx, cy), ztop - 0.06, ztop + 0.012); mk(prefix + "_Kontaktleiste_oben", bm, M["gummi2"], parent)
    def top_power(prefix, cx, cy, ztop, parent):
        bm = bmesh.new(); disc_on(bm, cx, cy, ztop - 0.06, ztop + 0.012, 5.5, 32); mk(prefix + "_48V_oben", bm, M["gummi2"], parent)
    def feet10(prefix, parent, lx=0.0, mini=False):
        if mini:
            foot10_round(prefix + "_vl", -50.0, -53.5, parent, power=True); foot10_round(prefix + "_vr", 50.0, -53.5, parent); foot10_round(prefix + "_hr", 50.0, 54.0, parent)
            foot10_bar(prefix + "_SlabLink", -29.0, 54.0, parent); return
        foot10_round(prefix + "_vl", -89.0, -53.5, parent, power=True); foot10_round(prefix + "_vr", 55.0, -53.5, parent)
        foot10_bar(prefix + "_SlabLink", -68.0, 54.0, parent); foot10_bar(prefix + "_ELink", 68.0, 54.0, parent, rows=15, pitch=2.2)

    # ---------- Taschen mit gefederter Gummiplatte (Gegenstück zu den Füßen, Stifte darunter versteckt) ----------
    POCKETS = [("rund", -89.0, -53.5), ("rund", 55.0, -53.5), ("leiste", -68.0, 54.0), ("leiste", 68.0, 54.0)]
    def pocket_cut(bm, ztop, ox=0.0, oy=0.0):
        for kind, x, y in POCKETS:
            sh0 = circle(6.35, 32, x + ox, y + oy) if kind == "rund" else stadium(53.2, 9.8, 10, x + ox, y + oy)
            sh1 = circle(6.85, 32, x + ox, y + oy) if kind == "rund" else stadium(54.2, 10.8, 10, x + ox, y + oy)
            loft_bm(bm, [(sh0, ztop - 4.2), (sh0, ztop - 0.5), (sh1, ztop + 0.002), (sh1, ztop + 1.0)])
    def pocket_plates(prefix, parent, ztop, ox=0.0, oy=0.0):
        bm = bmesh.new()
        for kind, x, y in POCKETS:
            sh = circle(6.2, 32, x + ox, y + oy) if kind == "rund" else stadium(52.9, 9.5, 10, x + ox, y + oy)
            prism_bm(bm, sh, ztop - 4.2, ztop - 3.2)
        return mk(prefix + "_Gummiplatten", bm, M["gummi2"], parent)

    # ---------- SlabPack (Wechselakku): Kappe bei y = 0 (bündig mit der Gehäusefront), Körper nach +y ----------
    PACK_W, PACK_D = 75.0, 62.4
    def build_pack(name, slim=False):
        R = root(name); t = 5.8 if slim else 8.8
        bm = bmesh.new(); prism_bm(bm, rcham(PACK_W - 0.6, PACK_D, 1.2, 0, 1.6 + PACK_D / 2), 0.0, t); mk(name + "_Koerper", bm, M["pack"], R)
        bm = bmesh.new(); prism_bm(bm, rcham(PACK_W, 1.6, 0.3, 0, 0.8), 0.0, t); mk(name + "_Kappe", bm, M["graphit"], R)
        led = bpy.data.materials.new(name + "_LED"); led.use_nodes = True; bb = led.node_tree.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1); bb.inputs["Emission Color"].default_value = (0.75, 0.95, 1.0, 1); bb.inputs["Emission Strength"].default_value = 0.0; bb.inputs["Roughness"].default_value = 0.2
        bm = bmesh.new()
        for i in range(4): prism_bm(bm, circle(0.45, 12, 26.0 + i * 2.2, t / 2), -0.03, 0.2, 'Y', (0, 0, 0))
        mk(name + "_Ladeanzeige", bm, led, R)
        bm = bmesh.new(); prism_bm(bm, rround(9.0, 1.2 if slim else 2.0, 0.5, 4, -27.0, t / 2), -0.02, 0.15, 'Y'); mk(name + "_Griffmulde", bm, M["fuge"], R)
        bm = bmesh.new()   # Kontaktkamm hinten (6 Federkontakte im Schacht, am Pack 6 Goldflächen)
        for i in range(6): box_bm(bm, -7.5 + i * 3.0 - 0.9, -7.5 + i * 3.0 + 0.9, 1.6 + PACK_D - 0.05, 1.6 + PACK_D + 0.02, t * 0.3, t * 0.7)
        mk(name + "_Kontakte", bm, M["gold"], R)
        text("SLABPACK  " + ("9 Wh" if slim else "15 Wh"), 0.0034, (0.0, 0.034, t * MM + 0.00003), M["schrift"], R, spacing=1.3)
        return R

    def build_shaft(name, slim=False):
        R = root(name); t = 5.8 if slim else 8.8; hw = PACK_W / 2 + 0.45
        bm = bmesh.new()
        box_bm(bm, -hw, hw, 1.4, PACK_D + 2.6, -0.6, -0.3); box_bm(bm, -hw, hw, PACK_D + 2.3, PACK_D + 2.6, -0.6, t + 0.3)
        box_bm(bm, -hw - 0.3, -hw, 1.4, PACK_D + 2.6, -0.6, t + 0.3); box_bm(bm, hw, hw + 0.3, 1.4, PACK_D + 2.6, -0.6, t + 0.3)
        mk(name + "_Waende", bm, M["port"], R)
        return R

    # ---------- Slab V10 (22 / 18 mm), Wechselakku vorn rechts ----------
    def pack_slot(bm, slim, face_y, ox=11.75, z0=None, axis='Y'):
        t = 5.8 if slim else 8.8; z0 = (10.4 if slim else 11.0) if z0 is None else z0
        prism_bm(bm, rcham(PACK_W + 0.3, t + 0.3, 0.4, 0, 0), face_y - 3.0, face_y + 3.0, 'Y', (ox, 0, z0 + t / 2))
    def build_slab(name, slim=False, open_=False, with_pack=True, logo="SLAB"):
        R = root(name); LG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        z_top = 18.0 if slim else 22.0; zc = 4 + (z_top - 4) * 0.4944; vh = 8.0 if slim else 11.0; rear = REAR_SLIM if slim else REAR
        plate(name + "_Bodenplatte", SW, SD, SK, R); band(name + "_Fuge", SW, SD, SK, 1.0, 4.0, R); lichtlinie(name, R)
        L = lid(name + "_Deckel", SW, SD, SK, 4.0, z_top, 1.6 if slim else 2.0, LG, hollow_to=z_top - 1.2)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, rear, SD / 2, 3.0, zc); pack_slot(c, slim, -SD / 2)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        boolean(L, c)
        port_inserts(name + "_vorn", FRONT, -SD / 2, 1, zc, LG); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, LG)
        lab = {"usba": "USB", "usbc": "USB4", "hdmi": "HDMI", "rj45": "2.5G", "ocu": "OCuLink"}; ls_ = 1.3 if slim else 1.5
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in rear if k_ != "rj45"], SD / 2, zc + 3.3 + 1.5, LG, size=ls_)
        for k_, x_, w_, h_, r_ in rear:
            if k_ == "rj45": legend(name, [("2.5G", x_)], SD / 2, max(zc - h_ / 2 - 1.4, 4.0 + ls_ / 2 + 0.3), LG, size=ls_)
        bm = bmesh.new()
        for sx_, sy_ in ((-99, -57), (99, -57), (-99, 57), (99, 57), (0, -57), (0, 57)):
            disc_on(bm, sx_, sy_, -0.03, 0.0, 2.3, 20)
        mk(name + "_Schrauben", bm, M["stahl"], R)
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (11.75, -SD / 2, 10.4 if slim else 11.0))
        bm = bmesh.new(); prism_bm(bm, circle(2.75, 28), -SD / 2 + 0.25, -SD / 2 + 2.2, 'Y', (-87.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], LG)
        bm = bmesh.new(); frame_bm(bm, circle(3.15, 28), circle(2.85, 28), -SD / 2 + 0.3, -SD / 2 + 1.0, 'Y', (-87.0, 0, zc)); mk(name + "_Tastenring", bm, LEDS[name], LG)
        if not open_:
            bm = bmesh.new()
            for i in range(24): box_bm(bm, SW / 2 - 4.5, SW / 2 - 3.2, -47 + i * 4.0 - 0.15, -47 + i * 4.0 + 0.15, zc - vh / 2 - 0.2, zc + vh / 2 + 0.4)
            mk(name + "_Lamellen_sichtbar", bm, M["kupfer"], R)
        top_strip(name, -68.0, 54.0, z_top, LG); top_power(name, -89.0, -53.5, z_top, LG)
        text(logo, 0.0065, (0.062, -0.038, z_top * MM + 0.00002), M["gravur"], LG, spacing=1.5)
        feet10(name, R)
        if with_pack:
            pk = build_pack(name + "_Pack", slim); attach(pk, R, (11.75, -SD / 2, 10.4 if slim else 11.0))
        if open_: clone_inner(R)
        set_led(name, 2.5)
        return R

    # ---------- Dock V10 „Sockel“: kantig wie der Slab, Taschen statt Mulde, Akkuschacht rechts ----------
    def build_dock(name, slim=False, with_pack=True):
        R = root(name); H = 10.0 if slim else 16.0; DW, DD, K = 218.0, 137.0, 6.0
        bm = bmesh.new(); prism_bm(bm, rcham(DW - 8, DD - 8, K - 2.3), 0.0, 1.0); mk(name + "_Gummifuss", bm, M["gummi"], R)
        B = lid(name + "_Korpus", DW, DD, K, 1.0, H, 1.5 if not slim else 1.2, R)
        c = bmesh.new(); pocket_cut(c, H)
        if slim:
            ports, zc = [("usbc", -70.0, 9.0, 3.4, 1.6), ("usbc", -50.0, 9.0, 3.4, 1.6), ("usbc", -36.0, 9.0, 3.4, 1.6), ("usbc", -22.0, 9.0, 3.4, 1.6)], 4.6
        else:
            ports, zc = [("usbc", -70.0, 9.0, 3.4, 1.6), ("rund", -56.0, 7.0, 7.0, 0), ("hdmi", -36.0, 15.4, 6.2, 0.8), ("usbc", -16.0, 9.0, 3.4, 1.6),
                         ("usbc", -2.0, 9.0, 3.4, 1.6), ("usba", 20.0, 13.2, 5.8, 0.5), ("usba", 38.0, 13.2, 5.8, 0.5)], 7.6
        port_cuts(c, ports, DD / 2, 3.0, zc)
        fz_ = 1.9 if slim else 3.1
        frame_bm(c, rcham(DW + 4, DD + 4, K + 1.2), rcham(DW - 1.0, DD - 1.0, K - 0.3), fz_, fz_ + 0.55)    # umlaufende Fuge
        frame_bm(c, rcham(SW + 2.6, SD + 2.6, SK + 0.8), rcham(SW + 1.8, SD + 1.8, SK + 0.5), H - 0.22, H + 1.0)   # Ablagekontur für den Slab
        nv = 19; vz = H * 0.52; vh_ = min(H * 0.42, 6.0)
        for i in range(nv): prism_bm(c, rround(1.6, vh_, 0.8, 3), -DW / 2 - 3, -DW / 2 + 2.4, 'X', (0, -36 + i * 4.0, vz))   # Luft für Lader links
        t = 5.8 if slim else 8.8; pz = (H - t) / 2
        prism_bm(c, rcham(PACK_W + 0.3, t + 0.3, 0.4, 0, 0), DW / 2 - 67, DW / 2 + 3, 'X', (0, 0, pz + t / 2))
        boolean(B, c)
        port_inserts(name + "_hinten", ports, DD / 2, -1, zc, R)
        bm = bmesh.new()
        for i in range(nv): box_bm(bm, -DW / 2 + 2.0, -DW / 2 + 2.4, -36 + i * 4.0 - 0.8, -36 + i * 4.0 + 0.8, vz - vh_ / 2, vz + vh_ / 2)
        mk(name + "_Schlitz_Grund", bm, M["port"], R)
        lab = {"usbc": "USB4", "rund": "48 V", "hdmi": "HDMI", "usba": "USB"}
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in ports], DD / 2, zc + 1.7 + (1.3 if slim else 3.4),
               R, size=1.25 if slim else 1.6)
        text("SLAB DOCK", 0.0021 if slim else 0.0026, (-0.082, -DD / 2 * MM - 0.00003, H * 0.5 * MM), M["gravur"], R, spacing=1.4, rot=(math.radians(90), 0, 0))
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (DW / 2, 0, pz), (0, 0, math.radians(90)))
        bm = bmesh.new(); box_bm(bm, -55.0, 55.0, -DD / 2 - 0.06, -DD / 2 + 0.3, H * 0.42 - 0.3, H * 0.42 + 0.3); mk(name + "_Lichtlinie", bm, led_mat(name), R)
        rb = 2.6 if slim else 3.0
        bm = bmesh.new(); prism_bm(bm, circle(rb, 28), -DD / 2 - 0.15, -DD / 2 + 1.0, 'Y', (88.0, 0, H * 0.42)); mk(name + "_Abhebetaste", bm, M["graphit"], R)
        bm = bmesh.new(); frame_bm(bm, circle(rb + 0.45, 28), circle(rb + 0.1, 28), -DD / 2 - 0.05, -DD / 2 + 0.6, 'Y', (88.0, 0, H * 0.42))
        mk(name + "_Abhebering", bm, led_mat(name + "_taste"), R)
        c2 = bmesh.new(); prism_bm(c2, circle(rb + 0.5, 28), -DD / 2 - 1, -DD / 2 + 1.2, 'Y', (88.0, 0, H * 0.42)); boolean(B, c2)
        pocket_plates(name, R, H)
        if with_pack:
            pk = build_pack(name + "_Pack", slim); attach(pk, R, (DW / 2, 0, pz), (0, 0, math.radians(90)))
        set_led(name, 5.0); set_led(name + "_taste", 1.6)
        R["H"] = H
        return R

    # ---------- Slab Mini V10 (32 / 25 mm) ----------
    def build_mini(name, slim=False):
        R = root(name); MW = 128.0; Hm = 25.0 if slim else 32.0; zc = 4 + (Hm - 4) * 0.385
        plate(name + "_Bodenplatte", MW, SD, SK, R); band(name + "_Fuge", MW, SD, SK, 1.0, 4.0, R)
        ml = lid(name + "_Deckel", MW, SD, SK, 4.0, Hm, 1.6 if slim else 2.0, R)
        MFRONT = [("rund", -50.0, 6.4, 6.4, 0), ("usbc", -38.0, 9.0, 3.4, 1.6)]
        MREAR = [("hdmi", -40.0, 15.4, 6.2, 0.8), ("usba", -20.0, 13.2, 5.8, 0.5), ("usbc", -2.0, 9.0, 3.4, 1.6), ("rj45", 18.0, 16.4, 8.4 if slim else 13.8, 0.6)]
        c = bmesh.new(); port_cuts(c, MFRONT, -SD / 2, 3.0, zc); port_cuts(c, MREAR, SD / 2, 3.0, zc)
        for i in range(13): prism_bm(c, rround(2.0, 70.0, 1.0, 3, 6 + i * 4.2, 4.0), Hm - 0.8, Hm + 1)
        boolean(ml, c)
        port_inserts(name + "_vorn", MFRONT, -SD / 2, 1, zc, R); port_inserts(name + "_hinten", MREAR, SD / 2, -1, zc, R)
        bm = bmesh.new()
        for i in range(13): box_bm(bm, 6 + i * 4.2 - 0.95, 6 + i * 4.2 + 0.95, -31, 39, Hm - 1.4, Hm - 0.75)
        mk(name + "_Gitter_Grund", bm, M["port"], R)
        lichtlinie(name, R, 9.0); feet10(name, R, mini=True)
        text("MINI", 0.0055, (0.032, -0.040, Hm * MM + 0.00002), M["gravur"], R, spacing=1.6)
        set_led(name, 3.0)
        return R

    # ---------- V100-Baugruppe verschiebbar (Hilfsgruppe VP), Noctua-Lüfter separat ----------
    def v100_group(name, R, z0, fin_h, carrier, fin_y, dy, **kw):
        VP = empty(name + "_V100", (0, 0, 0), R); HG = empty(name + "_Kuehlergruppe", (0, 0, 0), VP)
        v100(name, VP, z0, fin_h, HG, carrier=carrier, fans=0, fin_y=fin_y, **kw)
        VP.location.y = dy * MM
        return VP, HG

    # ---------- Slab Max V10 (70 / 64 mm): Slab-Teil unten mit Akkuschacht, oben V100 mit 4 × Noctua NF-A4x20 ----------
    def build_max(name, slim=False, open_=False, with_pack=True):
        R = root(name); TG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        zb = 18.0 if slim else 22.0; Hx = 70.0 if slim else 90.0
        zc = 4 + (zb - 4) * 0.4944; vh = 8.0 if slim else 11.0; rear = REAR_SLIM if slim else REAR
        plate(name + "_Bodenplatte", SW, SD, SK, R); band(name + "_Fuge", SW, SD, SK, 1.0, 4.0, R); lichtlinie(name, R)
        bm = bmesh.new(); frame_bm(bm, rcham(SW, SD, SK), rcham(SW - 3.0, SD - 3.0, SK - 0.88), 4.0, zb)
        low = mk(name + "_Unterteil", bm, M["graphit"], R)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, rear, SD / 2, 3.0, zc)
        pack_slot(c, slim, -SD / 2)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        boolean(low, c)
        port_inserts(name + "_vorn", FRONT, -SD / 2, 1, zc, R); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, R)
        bm = bmesh.new(); prism_bm(bm, circle(2.75, 28), -SD / 2 + 0.25, -SD / 2 + 2.2, 'Y', (-87.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], R)
        bm = bmesh.new(); frame_bm(bm, circle(3.15, 28), circle(2.85, 28), -SD / 2 + 0.3, -SD / 2 + 1.0, 'Y', (-87.0, 0, zc)); mk(name + "_Tastenring", bm, LEDS[name], R)
        band(name + "_Mittelfuge", SW, SD, SK, zb, zb + 2.5, R)
        zt = zb + 2.5; hh = Hx - zt
        top = lid(name + "_Oberteil", SW, SD, SK, zt, Hx, 2.0, TG, hollow_to=Hx - 1.2)
        c = bmesh.new(); gh = 50.0 if not slim else 36.0; zg = (zt + Hx) / 2 - 1.0
        for i in range(36):
            x = -78.75 + i * 4.5
            prism_bm(c, rround(1.8, gh, 0.9, 3), -SD / 2 - 3, -SD / 2 + 3, 'Y', (x, 0, zg)); prism_bm(c, rround(1.8, gh, 0.9, 3), SD / 2 - 3, SD / 2 + 3, 'Y', (x, 0, zg))
        boolean(top, c)
        if not open_:
            bm = bmesh.new()
            box_bm(bm, -82, 82, -SD / 2 + 2.2, -SD / 2 + 2.6, zg - gh / 2 - 1, zg + gh / 2 + 1); box_bm(bm, -82, 82, SD / 2 - 2.6, SD / 2 - 2.2, zg - gh / 2 - 1, zg + gh / 2 + 1)
            mk(name + "_Gitter_Grund", bm, M["port"], TG)
        top_strip(name, -68.0, 54.0, Hx, TG); top_power(name, -89.0, -53.5, Hx, TG)
        text("SLAB MAX", 0.0062, (0.05, -0.036, Hx * MM + 0.00002), M["gravur"], TG, spacing=1.5)
        feet10(name, R)
        bm = bmesh.new(); box_bm(bm, -101, 101, -60, 60, zt, zt + 0.8); mk(name + "_Zwischenboden", bm, M["netzteil"], R)
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (11.75, -SD / 2, 10.4 if slim else 11.0))
        if with_pack:
            pk = build_pack(name + "_Pack", slim); attach(pk, R, (11.75, -SD / 2, 10.4 if slim else 11.0))
        HG = None
        if open_:
            z0 = zt + 0.8; zm = z0 + 6.1; zh = zm + 3.5; fin_top = Hx - 2.6
            VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (184, 104), (-38, 38), 0.0, fin_w=198.0, nfins=99, fin_t=0.3, vc=True, fin_mat=M["kupfer"])
            fz_ = (zh + 9.0 + fin_top) / 2
            for i in range(5):
                noctua(name + "_NF-A4x20_vorn_%d" % i, R, (i - 2) * 40.0, -50.0, fz_, 40.0, 20.0)
                noctua(name + "_NF-A4x20_hinten_%d" % i, R, (i - 2) * 40.0, 50.0, fz_, 40.0, 20.0)
        set_led(name, 3.0)
        return R, TG, HG

    # ---------- GPU-Dock V10 (246 × 190 × 78 / 58 mm): kantig, Taschen oben, V100, Noctua, HDPLEX 500 W GaN ----------
    def build_gdock(name, slim=False, open_=False):
        R = root(name); TG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        GW, GD, K = 246.0, 250.0, 8.0; Hg = 58.0 if slim else 78.0; split = 32.0 if slim else 44.0
        bm = bmesh.new(); prism_bm(bm, rcham(GW - 10, GD - 10, K - 3), 0.0, 1.0); mk(name + "_Gummifuss", bm, M["gummi"], R)
        bm = bmesh.new(); frame_bm(bm, rcham(GW, GD, K), rcham(GW - 3.0, GD - 3.0, K - 0.9), 1.0, split)
        tub = mk(name + "_Unterteil", bm, M["graphit"], R)
        bm = bmesh.new(); prism_bm(bm, rcham(GW - 2.9, GD - 2.9, K - 0.88), 1.0, 3.0); mk(name + "_Boden", bm, M["graphit"], R)
        bm = bmesh.new(); frame_bm(bm, rcham(GW - 1.4, GD - 1.4, K - 0.41), rcham(GW - 3.0, GD - 3.0, K - 0.9), split, split + 0.8); mk(name + "_Fuge", bm, M["fuge"], R)
        cover = lid(name + "_Oberteil", GW, GD, K, split + 0.8, Hg, 2.0, TG, hollow_to=Hg - 6.0)
        c = bmesh.new()
        zs = [z for z in range(10, int(split) - 5, 5)]
        for zz in zs:
            prism_bm(c, rround(200, 2.4, 1.2, 3), -GD / 2 - 3, -GD / 2 + 3, 'Y', (0, 0, zz))
            if zz >= 15: prism_bm(c, rround(140, 2.4, 1.2, 3), GD / 2 - 3, GD / 2 + 3, 'Y', (32, 0, zz))
        GP = [("usbc", -40.0, 9.0, 3.4, 1.6), ("usbc", -26.0, 9.0, 3.4, 1.6), ("hdmi", -8.0, 15.4, 6.2, 0.8)]
        prism_bm(c, rround(27, 20, 2, 4), GD / 2 - 3, GD / 2 + 3, 'Y', (-90, 0, 16.0 if not slim else 15.0))
        port_cuts(c, GP, GD / 2, 3.0, 7.5)
        boolean(tub, c)
        c = bmesh.new(); pocket_cut(c, Hg)
        for zz in range(int(split) + 6, int(Hg) - 9, 5):
            prism_bm(c, rround(200, 2.4, 1.2, 3), -GD / 2 - 3, -GD / 2 + 3, 'Y', (0, 0, zz)); prism_bm(c, rround(200, 2.4, 1.2, 3), GD / 2 - 3, GD / 2 + 3, 'Y', (0, 0, zz))
        boolean(cover, c)
        pocket_plates(name, TG, Hg)
        port_inserts(name + "_hinten", GP, GD / 2, -1, 7.5, R)
        bm = bmesh.new(); prism_bm(bm, rround(26.6, 18.6, 2, 4), GD / 2 - 2.0, GD / 2 - 1.0, 'Y', (-90, 0, 16.0 if not slim else 15.0)); mk(name + "_Netzbuchse", bm, M["port"], R)
        bm = bmesh.new(); box_bm(bm, -60, 60, -GD / 2 + 0.6, -GD / 2 + 0.8, Hg - 9.0, Hg - 8.4); mk(name + "_Lichtlinie", bm, led_mat(name), TG)
        text("GPU", 0.006, (0.104, -GD / 2 * MM - 0.00002, (Hg - 8.7) * MM), M["gravur"], TG, spacing=1.6, rot=(math.radians(90), 0, 0))
        if not open_:
            bm = bmesh.new()
            box_bm(bm, -102, 102, -GD / 2 + 1.6, -GD / 2 + 2.0, 7.0, Hg - 8.0); box_bm(bm, -40, 104, GD / 2 - 2.0, GD / 2 - 1.6, 12.0, Hg - 8.0)
            mk(name + "_Gitter_Grund", bm, M["port"], R)
        HG = None
        if open_:
            fin_top = (48.0 if slim else 68.0); z0 = 4.0; zh = z0 + 6.1 + 3.5
            if slim:
                VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (190, 96), (-60, 60), -30.0, fin_w=234.0, nfins=117, fin_t=0.3, vc=True, fin_mat=M["kupfer"])
                for i in range(6):
                    noctua(name + "_NF-A4x20_vorn_%d" % i, R, (i - 2.5) * 40.0, -GD / 2 + 13.5, 27.0, 40.0, 20.0)
                    noctua(name + "_NF-A4x20_hinten_%d" % i, R, (i - 2.5) * 40.0, 43.0, 27.0, 40.0, 20.0)
            else:
                VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (190, 96), (-60, 60), -30.0, fin_w=228.0, nfins=76, fin_t=0.5, vc=True)
                for i in range(4):
                    noctua(name + "_NF-A6x25_vorn_%d" % i, R, (i - 1.5) * 60.0, -GD / 2 + 16.0, 36.0, 60.0, 25.0)
                    noctua(name + "_NF-A6x25_hinten_%d" % i, R, (i - 1.5) * 60.0, 45.5, 36.0, 60.0, 25.0)
            bm = bmesh.new(); box_bm(bm, -100.1, 100.1, 64.0, 119.0, 4.0, 44.0); mk(name + "_HDPLEX_500W_GaN", bm, M["netzteil"], R)
            bm = bmesh.new()
            for i in range(14): box_bm(bm, -96 + i * 13.8, -92 + i * 13.8, 63.6, 64.0, 8.0, 40.0)
            mk(name + "_HDPLEX_Rippen", bm, M["alu"], R)
            bm = bmesh.new(); box_bm(bm, -120.0, 120.0, 60.5, 62.0, 3.0, 46.0); mk(name + "_Trennwand", bm, M["graphit"], R)
        set_led(name, 3.0)
        R["H"] = Hg
        return R, TG, HG

    # ---------- Slab Display 27″ 4K: Slab hinten in vier Taschen, Akku im Monitor (2 / 1 SlabPack) ----------
    MON_W, MON_H, MON_Z = 614.0, 356.0, 330.0     # Außenmaß, Bildmitte über dem Tisch
    def build_monitor(name, slim=False):
        R = root(name); depth = 24.0 if slim else 34.0
        # Front: schwarzes Glas, Bild als Leuchtfläche (anfangs aus)
        bm = bmesh.new(); prism_bm(bm, rcham(MON_W, MON_H, 4.0), 0, 7.0, 'Y', (0, 0, MON_Z)); body = mk(name + "_Rahmen", bm, M["graphit"], R)
        bm = bmesh.new(); prism_bm(bm, rcham(MON_W - 1.0, MON_H - 1.0, 3.6), -0.6, 0.2, 'Y', (0, 0, MON_Z)); mk(name + "_Glas", bm, M["glas"], R)
        scr = bpy.data.materials.new(name + "_Bild"); scr.use_nodes = True; nt_ = scr.node_tree; bb = nt_.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1); bb.inputs["Roughness"].default_value = 0.08
        tc = nt_.nodes.new("ShaderNodeTexCoord"); sp = nt_.nodes.new("ShaderNodeSeparateXYZ"); cr = nt_.nodes.new("ShaderNodeValToRGB")
        nt_.links.new(tc.outputs["Generated"], sp.inputs[0]); nt_.links.new(sp.outputs["Z"], cr.inputs[0])
        cr.color_ramp.elements[0].color = (0.010, 0.016, 0.030, 1); cr.color_ramp.elements[1].color = (0.10, 0.12, 0.17, 1)
        nt_.links.new(cr.outputs[0], bb.inputs["Emission Color"]); bb.inputs["Emission Strength"].default_value = 0.0
        LEDS[name + "_Bild"] = scr
        bm = bmesh.new(); prism_bm(bm, rcham(596.7, 335.7, 0.5), -0.7, -0.62, 'Y', (0, 0, MON_Z + 6.0)); mk(name + "_Bildflaeche", bm, scr, R)
        # Rücken: kantiger Buckel mit Taschen für den Slab und Akkuschächten unten
        rings = [(rcham(404, 250, 12), 7.0), (rcham(404, 250, 12), depth - 2.0), (rcham(400, 246, 10.3), depth)]
        bm = bmesh.new(); faces = loft_bm(bm, rings, 'Y', (0, 0, MON_Z - 10.0)); nside = len(rings[0][0])
        for i in range(nside, 2 * nside): faces[i].material_index = 1
        for i in range(nside):
            if i % 2 == 1: faces[i].material_index = 1
        hump = mk(name + "_Ruecken", bm, [M["graphit"], M["facette"]], R)
        c = bmesh.new()
        sz = MON_Z + 40.0           # Slab-Mitte auf dem Rücken (obere Hälfte)
        for kind, lx, ly in POCKETS:      # Slab gedreht: Front nach unten, Rückseite nach oben, Füße zum Monitor
            wx, wz = -lx, sz + ly
            sh0 = circle(6.35, 32) if kind == "rund" else stadium(53.2, 9.8, 10)
            sh1 = circle(6.85, 32) if kind == "rund" else stadium(54.2, 10.8, 10)
            loft_bm(c, [(sh0, depth - 4.2), (sh0, depth - 0.5), (sh1, depth + 0.002), (sh1, depth + 1.0)], 'Y', (wx, 0, wz))
        nb = 1 if slim else 2; t = 5.8 if slim else 8.8
        zb_ = MON_Z - 10.0 - 125.0
        for i in range(nb):
            bx = (i - (nb - 1) / 2) * 90.0
            box_bm(c, bx - (PACK_W + 1.0) / 2, bx + (PACK_W + 1.0) / 2, depth - 3.0 - t - 0.8, depth - 3.0 + 0.5, zb_ - 3.0, zb_ + 66.0)
        yc = (7.0 + depth - 2.0) / 2
        for kind, zz, w_, h_, r_ in (("usbc", zb_ + 22.0, 9.0, 3.4, 1.6), ("usbc", zb_ + 34.0, 9.0, 3.4, 1.6), ("rund", zb_ + 47.0, 6.0, 6.0, 0)):
            prism_bm(c, circle(w_ / 2, 24) if kind == "rund" else rround(w_, h_, r_, 4), 199.0, 205.0, 'X', (0, yc, zz))
        boolean(hump, c)
        for i in range(nb):
            bx = (i - (nb - 1) / 2) * 90.0
            sh_ = build_shaft(name + "_Schacht_%d" % i, slim); attach(sh_, R, (bx, depth - 3.0, zb_), (math.radians(90), 0, 0))
        bm = bmesh.new()
        for kind, lx, ly in POCKETS:
            wx, wz = -lx, sz + ly
            sh = circle(6.2, 32) if kind == "rund" else stadium(52.9, 9.5, 10)
            prism_bm(bm, sh, depth - 4.2, depth - 3.2, 'Y', (wx, 0, wz))
        mk(name + "_Gummiplatten", bm, M["gummi2"], R)
        packs = []
        for i in range(nb):
            bx = (i - (nb - 1) / 2) * 90.0
            pk = build_pack(name + "_Pack_%d" % i, slim)
            attach(pk, R, (bx, depth - 3.0, MON_Z - 10.0 - 125.0), (math.radians(90), 0, 0)); packs.append(pk)
        # Fuß: flache Platte und schmale Säule hinter dem Buckel (unter dem Slab)
        bm = bmesh.new(); loft_bm(bm, [(rcham(250, 180, 10, 0, 40), 0.0), (rcham(250, 180, 10, 0, 40), 6.0), (rcham(246, 176, 9, 0, 40), 7.0)]); mk(name + "_Fussplatte", bm, M["graphit"], R)
        bm = bmesh.new(); prism_bm(bm, rcham(56, 20, 3, 0, depth + 10.0), 7.0, MON_Z - 60.0); mk(name + "_Saeule", bm, M["graphit"], R)
        bm = bmesh.new(); box_bm(bm, -30, 30, depth - 1.0, depth + 20.0, MON_Z - 95.0, MON_Z - 60.0); mk(name + "_Gelenk", bm, M["facette"], R)
        R["depth"] = depth; R["sz"] = sz
        return R, packs

    # ---------- Schnittmodell: Tasche im Dock und Fußleiste des Slab (Makro) ----------
    def build_section(name):
        R = root(name)
        bm = bmesh.new()
        box_bm(bm, -42, 42, 0, 22, 1.0, 5.6)
        for x0, x1 in ((-42, -30), (30, 42)): box_bm(bm, x0, x1, 0, 22, 5.6, 10.4)
        box_bm(bm, -30, 30, 14, 22, 5.6, 10.4)
        for x0, x1 in ((-42, -26.6), (26.6, 42)): box_bm(bm, x0, x1, 0, 22, 10.4, 16.0)
        box_bm(bm, -26.6, 26.6, 4.9, 22, 10.4, 16.0)
        mk(name + "_Gehaeuse", bm, M["graphit"], R)
        bm = bmesh.new()
        box_bm(bm, -42, 42, -0.02, 0.0, 1.0, 5.6)
        for x0, x1 in ((-42, -30), (30, 42)): box_bm(bm, x0, x1, -0.02, 0.0, 5.6, 10.4)
        for x0, x1 in ((-42, -26.6), (26.6, 42)): box_bm(bm, x0, x1, -0.02, 0.0, 10.4, 16.0)
        mk(name + "_Schnitt", bm, M["schnitt"], R)
        bm = bmesh.new(); box_bm(bm, -42, 42, 0, 22, 0.0, 1.0); mk(name + "_Gummifuss", bm, M["gummi"], R)
        bm = bmesh.new(); box_bm(bm, -30, 30, 0.0, 14, 5.6, 7.2); mk(name + "_Platine", bm, M["gruen"], R)
        bm = bmesh.new()
        for i in range(12):
            x = (i - 5.5) * 2.2; disc_on(bm, x, 1.3, 7.2, 9.4, 0.55, 16); disc_on(bm, x, 3.9, 7.2, 9.4, 0.55, 16)
        for i in range(12):
            x = (i - 5.5) * 2.2; disc_on(bm, x, 1.3, 9.2, 9.45, 0.72, 16); disc_on(bm, x, 3.9, 9.2, 9.45, 0.72, 16)
        mk(name + "_Huelsen", bm, M["gold"], R)
        PL = empty(name + "_Stoessel", (0, 0, 0), R)
        bm = bmesh.new()
        for i in range(12):
            x = (i - 5.5) * 2.2
            for yy in (1.3, 3.9):
                disc_on(bm, x, yy, 9.0, 12.05, 0.32, 14); disc_on(bm, x, yy, 12.05, 12.15, 0.27, 14); disc_on(bm, x, yy, 12.15, 12.22, 0.17, 12)
        mk(name + "_Stoessel_Gold", bm, M["gold"], PL)
        PT = empty(name + "_Platte", (0, 0, 0), R)
        bm = bmesh.new(); box_bm(bm, -26.3, 26.3, 0.0, 4.75, 11.8, 12.8); plate_o = mk(name + "_Gummiplatte", bm, M["gummi2"], PT)
        c = bmesh.new()
        for i in range(12):
            x = (i - 5.5) * 2.2; disc_on(c, x, 1.3, 11.0, 13.5, 0.38, 12); disc_on(c, x, 3.9, 11.0, 13.5, 0.38, 12)
        boolean(plate_o, c)
        bm = bmesh.new()
        for sx in (-22.5, 22.5):
            for k_ in range(9):
                zz = k_ * 0.5; frame_bm(bm, circle(1.6, 16, sx, 2.4), circle(1.25, 16, sx, 2.4), zz, zz + 0.22)
            box_bm(bm, sx - 0.2, sx + 0.2, 0.75, 1.1, 0.0, 4.4)
        SP_ = mk(name + "_Federn", bm, M["feder"], R); SP_.location.z = 7.4 * MM; SP_.scale.z = 4.4 / 4.22
        FT = empty(name + "_Fuss", (0, 0, 0), R)
        bm = bmesh.new(); box_bm(bm, -26.0, 26.0, 0.0, 4.5, 0.4, 5.0); mk(name + "_Fuss_Leiste", bm, M["graphit"], FT)
        bm = bmesh.new(); box_bm(bm, -25.8, 25.8, 0.0, 4.3, 0.0, 0.4); mk(name + "_Fuss_Gummi", bm, M["gummi2"], FT)
        bm = bmesh.new()
        for i in range(12):
            x = (i - 5.5) * 2.2; box_bm(bm, x - 0.3, x + 0.3, 0.9, 1.7, -0.01, 0.18); box_bm(bm, x - 0.3, x + 0.3, 3.5, 4.3, -0.01, 0.18)
        mk(name + "_Fuss_Pads", bm, M["gold"], FT)
        bm = bmesh.new(); box_bm(bm, -12, -4, 0.0, 3.2, 1.2, 4.2); box_bm(bm, 4, 12, 0.0, 3.2, 1.2, 4.2); mk(name + "_Fuss_Magnete", bm, M["magnet"], FT)
        bm = bmesh.new(); box_bm(bm, -42, 42, 0.0, 22, 5.0, 6.0); box_bm(bm, -42, 42, 0.0, 22, 6.0, 9.0); mk(name + "_Slab_Boden", bm, M["graphit"], FT)
        bm = bmesh.new(); box_bm(bm, -42.0, 42.0, -0.02, 0.0, 0.4, 9.0); mk(name + "_Slab_Schnitt", bm, M["schnitt"], FT)
        return R, PL, PT, FT, SP_

    t0 = time.time()
    log("Bauteile V10 bereit")

    # ================= Sets bauen und platzieren (x in Metern je Szene) =================
    SET = {"A": 0.0, "B": 6.0, "C": 12.0, "D": 18.0, "E": 24.0, "F": 30.0, "G": 36.0, "H": 42.0, "I": 50.0, "J": 62.0, "K": 78.0}
    def put(o, sx, x=0.0, y=0.0, z=0.0, rot=(0, 0, 0)):
        o.location = (sx + x * MM, y * MM, z * MM); o.rotation_euler = rot
    OBJ = bpy.data.objects
    # A: Dock + Slab
    A_d = build_dock("A_Dock"); A_s = build_slab("A_Slab"); put(A_d, SET["A"]); put(A_s, SET["A"], z=16.6)
    # B: Slab allein
    B_s = build_slab("B_Slab"); put(B_s, SET["B"], z=5.0)
    # C: Wechselakku
    C_s = build_slab("C_Slab", with_pack=False); C_d = build_dock("C_Dock", with_pack=False)
    C_p1 = build_pack("C_Pack1"); C_p2 = build_pack("C_Pack2")
    put(C_s, SET["C"], x=140.0, z=5.0); put(C_d, SET["C"], x=-200.0)
    # D: Slab offen
    D_s = build_slab("D_Slab", open_=True); put(D_s, SET["D"], z=5.0); D_lid = OBJ["D_Slab_Deckelgruppe"]
    # E: Schnitt
    E_r, E_pl, E_pt, E_ft, E_sp = build_section("E_Schnitt"); put(E_r, SET["E"])
    # F: Dock + Slab + Mini
    F_d = build_dock("F_Dock"); F_s = build_slab("F_Slab"); F_m = build_mini("F_Mini"); put(F_d, SET["F"])
    # G: GPU-Dock offen + Slab
    G_g, G_tg, G_hg = build_gdock("G_GDock", open_=True); G_s = build_slab("G_Slab"); put(G_g, SET["G"])
    # H: Slab Max offen
    H_x, H_tg, H_hg = build_max("H_Max", open_=True); put(H_x, SET["H"], z=5.0)
    # I: Monitor normal und flach
    I_m, I_packs = build_monitor("I_Mon"); I_ms, I_packs_s = build_monitor("I_MonS", slim=True)
    I_s = build_slab("I_Slab"); I_ss = build_slab("I_SlabS", slim=True)
    put(I_m, SET["I"], x=-340.0); put(I_ms, SET["I"], x=340.0)
    SLAB_ROT = (math.radians(-90), math.radians(180), 0)
    put(I_ss, SET["I"], x=340.0, y=I_ms["depth"] + 0.6, z=I_ms["sz"], rot=SLAB_ROT)
    log("Sets A–I gebaut (%.0f s)" % (time.time() - t0))
    # J: alle Geräte normal und flach als Paare (vorn bündig bei y = -95 mm)
    J_GROUPS = []
    def jpair(tag, w, d, mk_n, mk_s):
        J_GROUPS.append((tag, w, d, mk_n, mk_s))
    def j_slab(n, slim): r_ = build_slab(n, slim=slim); return [(r_, 5.0)]
    def j_dock(n, slim):
        d_ = build_dock(n, slim=slim); s_ = build_slab(n + "_S", slim=slim); return [(d_, 0.0), (s_, d_["H"] + 0.6)]
    def j_mini(n, slim): return [(build_mini(n, slim=slim), 5.0)]
    def j_max(n, slim): return [(build_max(n, slim=slim)[0], 5.0)]
    def j_gd(n, slim):
        g_ = build_gdock(n, slim=slim)[0]; s_ = build_slab(n + "_S", slim=slim); return [(g_, 0.0), (s_, g_["H"] + 0.6)]
    jpair("Slab", 206, 125, j_slab, j_slab); jpair("Dock", 218, 137, j_dock, j_dock); jpair("Mini", 128, 125, j_mini, j_mini)
    jpair("Max", 206, 125, j_max, j_max); jpair("GPU-Dock", 246, 250, j_gd, j_gd)
    gap = 100.0
    total = sum(g[1] for g in J_GROUPS) + gap * (len(J_GROUPS) - 1)
    xj = -total / 2; J_SPOTS = []
    for tag, w, d, mk_n, mk_s in J_GROUPS:
        cx = xj + w / 2
        for fn, slim, yfront in ((mk_n, False, -95.0), (mk_s, True, 200.0)):
            for o, z in fn("J_%s_%s" % (tag.replace("-", ""), "S" if slim else "N"), slim): put(o, SET["J"], x=cx, y=yfront + d / 2, z=z)
        J_SPOTS.append((tag, False, cx, -95.0, w)); xj += w + gap
    log("Set J gebaut (%.0f s)" % (time.time() - t0))
    # K: Familie zum Schluss
    K_m, _ = build_monitor("K_Mon"); K_ms = build_slab("K_SlabMon"); put(K_m, SET["K"], x=-60.0, y=120.0)
    put(K_ms, SET["K"], x=-60.0, y=120.0 + K_m["depth"] + 0.6, z=K_m["sz"], rot=SLAB_ROT)
    K_d = build_dock("K_Dock"); K_s = build_slab("K_Slab"); K_mi = build_mini("K_Mini")
    put(K_d, SET["K"], x=-470.0, y=-150.0); put(K_s, SET["K"], x=-470.0, y=-150.0, z=16.6); put(K_mi, SET["K"], x=-509.0, y=-150.0, z=43.6)
    K_g = build_gdock("K_GDock")[0]; K_gs = build_slab("K_SlabG"); put(K_g, SET["K"], x=370.0, y=-120.0); put(K_gs, SET["K"], x=370.0, y=-120.0, z=78.6)
    K_x = build_max("K_Max")[0]; put(K_x, SET["K"], x=-60.0, y=-215.0, z=5.0)
    K_p1 = build_pack("K_Pack1"); K_p2 = build_pack("K_Pack2", slim=True)
    put(K_p1, SET["K"], x=-215.0, y=-300.0, rot=(0, 0, math.radians(-18))); put(K_p2, SET["K"], x=-130.0, y=-310.0, rot=(0, 0, math.radians(12)))
    log("Alle Sets gebaut (%.0f s), %d Objekte" % (time.time() - t0, len(sc.objects)))
    for o in inner: o.hide_render = True; o.hide_viewport = True
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); n_txt = 0
    for ob in [o for o in sc.objects if o.type == 'FONT']:
        me_ = bpy.data.meshes.new_from_object(ob.evaluated_get(dg_), preserve_all_data_layers=False, depsgraph=dg_)
        mo = bpy.data.objects.new(ob.name + "_Netz", me_); sc.collection.objects.link(mo)
        mo.parent = ob.parent; mo.matrix_parent_inverse = ob.matrix_parent_inverse.copy(); mo.matrix_basis = ob.matrix_basis.copy()
        bpy.data.objects.remove(ob, do_unlink=True); n_txt += 1
    bpy.context.view_layer.update()
    INNER_N = {o.name for o in inner}; SET_OF = {}
    for ob in sc.objects:
        if ob.type != 'MESH' or ob.name == "Studioboden" or ob.name in INNER_N: continue
        x_ = ob.matrix_world.translation.x
        SET_OF[ob.name] = min(SET, key=lambda k: abs(SET[k] - x_))
    def show_only(k_):
        for ob in sc.objects:
            s_ = SET_OF.get(ob.name)
            if s_ is not None: ob.hide_render = (s_ != k_)
    log("Schrift in Netze: %d; %d Objekte je Szene zugeordnet" % (n_txt, len(SET_OF)))
    for k_, m_ in LEDS.items():
        if k_.endswith("_Bild"): continue
        b_ = m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        b_.default_value = 0.0

    # ================= Studio =================
    me = bpy.data.meshes.new("Studioboden"); bm = bmesh.new()
    prof = [(-12.0, 0.0), (2.5, 0.0)] + [(2.5 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5) for a in range(6, 91, 6)] + [(4.0, 6.0)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-8.0, 95.0)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("Studioboden", me); sc.collection.objects.link(cyc)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat("Studioboden", (0.0075, 0.0078, 0.0086), rough=0.66, spec=0.15))
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = 0.07
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = bpy.data.images.load(hdr); nt.links.new(tex.outputs[0], bg.inputs[0])
    except Exception as e:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1); log("HDRI fehlt: " + repr(e))
    RIG = empty("Lichtrig"); ORIG = empty("Lichtziel", (0, 0, 0.03), RIG)
    LIGHTS = []
    def area(name, rel, size, power, shape='SQUARE', size_y=None):
        d = bpy.data.lights.new(name, 'AREA'); d.shape = shape; d.size = size; d.energy = power
        if size_y: d.size_y = size_y
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.parent = RIG; o.location = rel
        c = o.constraints.new('TRACK_TO'); c.target = ORIG; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        LIGHTS.append((d, power)); return o
    area("Licht_Haupt", (0.5, -0.6, 0.7), 0.6, 24 * 0.45)
    area("Licht_Oben", (0.0, -0.1, 1.0), 1.4, 28 * 0.13, 'RECTANGLE', 0.5)
    area("Licht_Kante_hinten", (0.0, 0.8, 0.45), 1.8, 20 * 0.6, 'RECTANGLE', 0.35)
    area("Licht_Kante_links", (-0.8, 0.2, 0.3), 0.9, 12 * 0.8, 'RECTANGLE', 0.2)
    area("Licht_Kante_rechts", (0.8, 0.25, 0.3), 0.9, 10 * 0.8, 'RECTANGLE', 0.2)
    area("Licht_Fuell", (-0.7, -0.4, 0.35), 0.8, 5 * 0.5)
    sweep_d = bpy.data.lights.new("Licht_Streifen", 'AREA'); sweep_d.shape = 'RECTANGLE'; sweep_d.size = 0.04; sweep_d.size_y = 0.8; sweep_d.energy = 0.0
    sweep = bpy.data.objects.new("Licht_Streifen", sweep_d); sc.collection.objects.link(sweep)
    c_ = sweep.constraints.new('TRACK_TO'); c_.target = ORIG; c_.track_axis = 'TRACK_NEGATIVE_Z'; c_.up_axis = 'UP_Y'

    # ================= Animation =================
    def key(obj, p, frame, value): setattr(obj, p, value); obj.keyframe_insert(p, frame=frame)
    CONST = []
    def key_const(obj, p, frame, value): setattr(obj, p, value); obj.keyframe_insert(p, frame=frame); CONST.append((obj, p, frame))
    def V(sx, x, y, z): return (sx + x, y, z)
    SHOTS = [("A", 1, 150), ("B", 151, 300), ("C", 301, 480), ("D", 481, 630), ("E", 631, 810), ("F", 811, 990),
             ("G", 991, 1230), ("H", 1231, 1410), ("I", 1411, 1650), ("J", 1651, 1950), ("K", 1951, 2250)]
    sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]; sc.render.fps = 30
    # Lichtrig je Szene (Lage und Größe); Energie mit dem Quadrat der Größe
    RIGS = {"A": 1.0, "B": 1.0, "C": 1.4, "D": 1.0, "E": 0.6, "F": 1.0, "G": 1.4, "H": 1.2, "I": 2.4, "J": 2.8, "K": 2.4}
    for k_, a, b in SHOTS:
        s_ = RIGS[k_]
        key_const(RIG, "location", a, (SET[k_], 0, 0)); key_const(RIG, "scale", a, (s_, s_, s_))
        for d, pw in LIGHTS: key_const(d, "energy", a, pw * s_ * s_)
    key_const(sweep_d, "energy", 1, 12.0); key_const(sweep_d, "energy", 151, 0.0)
    key(sweep, "location", 1, (-0.8, -0.5, 0.25)); key(sweep, "location", 150, (0.8, -0.5, 0.25))
    # B: Slab dreht sich langsam
    key(B_s, "rotation_euler", 151, (0, 0, 0)); key(B_s, "rotation_euler", 300, (0, 0, math.radians(-28)))
    # C: Akku aus dem Slab ins Dock, zweiter Akku in den Slab
    S0 = (SET["C"] + 0.140 + 0.01175, -0.0625, 0.016); D0 = (SET["C"] - 0.200 + 0.109, 0.0, 0.0036)
    R0, R90 = (0, 0, 0), (0, 0, math.radians(90))
    for f, loc, rot in ((301, S0, R0), (320, S0, R0), (352, (S0[0], S0[1] - 0.078, S0[2]), R0), (374, (S0[0] - 0.03, -0.17, 0.065), R0),
                        (400, (D0[0] + 0.085, 0.0, 0.055), R90), (420, (D0[0] + 0.085, 0.0, D0[2]), R90), (452, D0, R90)):
        key(C_p1, "location", f, loc); key(C_p1, "rotation_euler", f, rot)
    key_const(C_p2, "location", 301, (SET["C"], 0.0, -2.0)); key(C_p2, "location", 446, (S0[0], S0[1] - 0.11, S0[2])); key(C_p2, "location", 478, S0)
    # D: Deckel hebt ab
    key(D_lid, "location", 481, (0, 0, 0)); key(D_lid, "location", 498, (0, 0, 0)); key(D_lid, "location", 545, (0, 0.025, 0.085)); key(D_lid, "location", 630, (0, 0.027, 0.088))
    # E: Fuß senkt sich, Platte gibt 1,2 mm nach, erst dann berühren die Stifte
    for f, fz in ((631, 37.8), (652, 37.8), (712, 12.8), (748, 11.6), (810, 11.6)): key(E_ft, "location", f, (0, 0, fz * MM))
    for f, pz in ((631, 0.0), (712, 0.0), (748, -1.2)): key(E_pt, "location", f, (0, 0, pz * MM))
    for f, sz_ in ((631, 4.4), (712, 4.4), (748, 3.2)): key(E_sp, "scale", f, (1, 1, sz_ / 4.22))
    for f, qz in ((631, 0.0), (730, 0.0), (748, -0.6)): key(E_pl, "location", f, (0, 0, qz * MM))
    # F: Slab ins Dock, dann Mini obendrauf
    for f, z in ((811, 16.6 + 90), (828, 16.6 + 90), (866, 16.6 + 7), (880, 16.6), (990, 16.6)): key(F_s, "location", f, V(SET["F"], 0, 0, z * MM))
    for f, z in ((811, 43.6 + 130), (892, 43.6 + 130), (936, 43.6 + 6), (948, 43.6), (990, 43.6)): key(F_m, "location", f, V(SET["F"], -0.039, 0, z * MM))
    # G: GPU-Dock öffnen, schließen, Slab legt sich auf
    for f, v in ((991, (0, 0, 0)), (1008, (0, 0, 0)), (1052, (0, 0.20, 0.13)), (1118, (0, 0.20, 0.13)), (1160, (0, 0, 0))): key(G_tg, "location", f, v)
    for f, v in ((991, (0, 0, 0)), (1016, (0, 0, 0)), (1058, (0, 0.07, 0.085)), (1112, (0, 0.07, 0.085)), (1156, (0, 0, 0))): key(G_hg, "location", f, v)
    key_const(G_s, "location", 991, V(SET["G"], 0, 0, 5.0)); key(G_s, "location", 1160, V(SET["G"], 0, 0, (78.6 + 130) * MM))
    key(G_s, "location", 1198, V(SET["G"], 0, 0, (78.6 + 6) * MM)); key(G_s, "location", 1210, V(SET["G"], 0, 0, 78.6 * MM))
    # H: Slab Max öffnen
    for f, v in ((1231, (0, 0, 0)), (1252, (0, 0, 0)), (1296, (0, 0, 0.085)), (1410, (0, 0, 0.088))): key(H_tg, "location", f, v)
    for f, v in ((1231, (0, 0, 0)), (1262, (0, 0, 0)), (1304, (0, 0, 0.042)), (1410, (0, 0, 0.044))): key(H_hg, "location", f, v)
    # I: Slab an den Monitorrücken, Akku von unten einschieben, Bildschirme an
    yI = I_m["depth"] + 0.6
    for f, y in ((1411, yI + 190), (1432, yI + 190), (1472, yI + 8), (1482, yI)): key(I_s, "location", f, V(SET["I"], -0.340, y * MM, I_m["sz"] * MM))
    I_s.rotation_euler = SLAB_ROT
    zb_I = MON_Z - 10.0 - 125.0
    p0 = I_packs[0]; p0x = p0.location.x
    for f, z in ((1411, zb_I - 80), (1492, zb_I - 80), (1512, zb_I - 6), (1522, zb_I)): key(p0, "location", f, (p0x, (I_m["depth"] - 3.0) * MM, z * MM))
    for k_ in ("I_Mon_Bild", "I_MonS_Bild"):
        b_ = LEDS[k_].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for f, v in ((1411, 0.0), (1575, 0.0), (1612, 1.0)): b_.default_value = v; b_.keyframe_insert("default_value", frame=f)
    LEDS["K_Mon_Bild"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0

    # ================= Kameras =================
    CAMS = {}
    def camera(k_, lens, fstop, keys, sx=None):
        sx = SET[k_] if sx is None else sx
        cd = bpy.data.cameras.new("Kamera_" + k_); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.005; cd.clip_end = 60
        cam = bpy.data.objects.new("Kamera_" + k_, cd); sc.collection.objects.link(cam)
        tgt = empty("Ziel_" + k_); tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
        cd.dof.use_dof = fstop > 0; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = max(fstop, 1.0)
        for item in keys:
            f, loc, tg = item[0], item[1], item[2]
            kf = key_const if (len(item) > 3 and item[3]) else key
            kf(cam, "location", f, V(sx, *loc)); kf(tgt, "location", f, V(sx, *tg))
        CAMS[k_] = cam; return cam
    camera("A", 60, 8.0, [(1, (-0.42, -0.50, 0.09), (0.0, 0.0, 0.022)), (80, (-0.64, -0.10, 0.10), (0.0, 0.0, 0.02)), (150, (-0.50, 0.40, 0.11), (0.0, 0.02, 0.02))])
    camera("B", 85, 5.6, [(151, (0.34, -0.40, 0.075), (0.03, -0.035, 0.013)), (300, (0.42, -0.30, 0.09), (0.0, -0.03, 0.013))])
    camera("C", 50, 8.0, [(301, (0.0, -0.86, 0.37), (-0.03, -0.02, 0.01)), (480, (-0.06, -0.78, 0.33), (-0.03, -0.015, 0.012))])
    camera("D", 50, 8.0, [(481, (0.30, -0.40, 0.46), (0.0, 0.0, 0.02)), (630, (0.22, -0.34, 0.40), (0.0, -0.01, 0.02))])
    camera("E", 85, 11.0, [(631, (-0.03, -0.19, 0.055), (0.0, 0.004, 0.012)), (810, (0.02, -0.17, 0.048), (0.0, 0.004, 0.011))])
    camera("F", 50, 6.3, [(811, (-0.40, -0.50, 0.26), (-0.01, 0.0, 0.05)), (990, (-0.34, -0.43, 0.22), (-0.01, 0.0, 0.045))])
    camera("G", 45, 8.0, [(991, (0.46, -0.56, 0.52), (0.0, 0.0, 0.05)), (1075, (0.26, -0.40, 0.66), (0.0, 0.0, 0.04)), (1130, (0.28, -0.42, 0.64), (0.0, 0.0, 0.045)), (1230, (0.46, -0.56, 0.38), (0.0, 0.0, 0.07))])
    camera("H", 48, 8.0, [(1231, (-0.46, -0.52, 0.34), (0.0, 0.0, 0.05)), (1410, (-0.38, -0.45, 0.30), (0.0, 0.0, 0.06))])
    camera("I", 40, 0, [(1411, (0.70, 1.10, 0.55), (-0.12, 0.02, 0.34)), (1500, (1.05, 0.55, 0.50), (-0.12, 0.02, 0.34)),
                        (1560, (1.10, -0.45, 0.48), (0.0, 0.0, 0.32)), (1650, (0.20, -1.35, 0.45), (0.0, 0.0, 0.30))])
    camera("J", 50, 0, [(1651, (0.0, -2.05, 1.05), (0.0, 0.07, 0.03)), (1800, (0.0, -2.0, 1.02), (0.0, 0.07, 0.03))])
    camera("J2", 50, 0, [(1801, (-0.80, -0.64, 0.30), (-0.55, 0.06, 0.03)), (1950, (0.80, -0.64, 0.33), (0.55, 0.06, 0.05))], sx=SET["J"])
    camera("K", 40, 0, [(1951, (0.0, -1.30, 0.50), (-0.05, 0.0, 0.17)), (2060, (0.20, -1.78, 0.68), (0.18, 0.0, 0.17)), (2250, (0.40, -2.20, 0.85), (0.40, 0.0, 0.17))])
    for k_, a, b in SHOTS:
        m_ = sc.timeline_markers.new("Szene_" + k_, frame=a); m_.camera = CAMS[k_]
    m_ = sc.timeline_markers.new("Szene_J2", frame=1801); m_.camera = CAMS["J2"]
    sc.camera = CAMS["A"]
    CAMOBJ = set(CAMS.values()) | {OBJ["Ziel_" + k_] for k_ in CAMS}
    for ob in list(bpy.data.objects) + list(bpy.data.lights) + list(bpy.data.materials):
        ad = getattr(ob, "animation_data", None)
        if ob.__class__.__name__ == "Material": ad = ob.node_tree.animation_data if ob.node_tree else None
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                for kp in c_.keyframe_points:
                    if ob in CAMOBJ or ob is sweep: kp.interpolation = 'BEZIER'
                    else: kp.interpolation = 'SINE'; kp.easing = 'EASE_IN_OUT'
    for obj, p, frame in CONST:
        ad = obj.animation_data
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                if c_.data_path == p:
                    for kp in c_.keyframe_points:
                        if int(round(kp.co[0])) == frame: kp.interpolation = 'CONSTANT'

    # ================= Rendern =================
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 2560, 1440, PCT
    for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: r.engine = e; break
        except Exception: pass
    ee = sc.eevee
    for k_, v in (("taa_render_samples", SAMPLES), ("use_raytracing", True), ("ray_tracing_method", 'SCREEN'), ("use_shadows", True),
                  ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", True)):
        try: setattr(ee, k_, v)
        except Exception as e: log(f"eevee.{k_}: {e!r}")
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = 0.15
    # Beschriftungspunkte für J (stehende Kamera) und K
    from bpy_extras.object_utils import world_to_camera_view
    LAB = {"J": [], "K": []}
    sc.frame_set(1700); sc.camera = CAMS["J"]; bpy.context.view_layer.update()
    for tag, slim, cx, yf, wdt in J_SPOTS:
        u = world_to_camera_view(sc, CAMS["J"], Vector((SET["J"] + cx * MM, yf * MM, 0)))
        LAB["J"].append({"tag": tag, "slim": slim, "x": u.x, "y": 1 - u.y})
    json.dump(LAB, open(os.path.join(OUT, "v11_labels.json"), "w"), indent=1)
    if SAVE: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Slab_V11_Film.blend")); log("blend gespeichert")
    if MODE == "stills":
        r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
        for f in [int(x) for x in EXTRA.split(",")]:
            sc.frame_set(f)
            for k_, a, b in SHOTS:
                if a <= f <= b: sc.camera = CAMS["J2" if (k_ == "J" and f > 1800) else k_]; show_only(k_)
            r.filepath = os.path.join(OUT, f"v11_{f:04d}.png"); t1 = time.time()
            bpy.ops.render.render(write_still=True); log(f"Standbild {f}: {time.time() - t1:.1f} s")
    elif MODE == "anim":
        ONLY = EXTRA.split(",") if EXTRA else None
        r.image_settings.file_format = 'FFMPEG'
        ff = r.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'; ff.ffmpeg_preset = 'GOOD'; ff.gopsize = 30; ff.audio_codec = 'NONE'
        for k_, a, b in SHOTS:
            if ONLY and k_ not in ONLY: continue
            if os.path.exists(os.path.join(OUT, f"v11_{k_}.mp4")) and "neu" not in sys.argv: log(f"Szene {k_} schon da"); continue
            sc.frame_start, sc.frame_end = a, b; sc.camera = CAMS[k_]; show_only(k_)   # J2 übernimmt per Marker ab 1801
            for fn in os.listdir(OUT):
                if fn.startswith(f"v11_{k_}_") and fn.endswith(".mp4"): os.remove(os.path.join(OUT, fn))
            r.filepath = os.path.join(OUT, f"v11_{k_}_")
            t1 = time.time(); bpy.ops.render.render(animation=True)
            made = [fn for fn in os.listdir(OUT) if fn.startswith(f"v11_{k_}_") and fn.endswith(".mp4")]
            if made: os.replace(os.path.join(OUT, made[0]), os.path.join(OUT, f"v11_{k_}.mp4")); log(f"Szene {k_}: {b - a + 1} Bilder in {time.time() - t1:.0f} s")
            else: log(f"Szene {k_}: keine Datei")
except Exception:
    log("FEHLER\n" + traceback.format_exc())
log("Ende"); LOG.close()
