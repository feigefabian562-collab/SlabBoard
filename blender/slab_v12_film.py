# Blender 4.4: Slab V12 – Film in 1440p (privater Nachbau: Gehäuse MJF PA12 schwarz, Platinen schwarz, nichts leuchtet).
# V12: SlabPack innen (Deckel abnehmen, Pack tauschen, keine Mulde mehr außen), Kontaktklappen bündig in Gehäusefarbe mit feiner Fuge,
# Fail-Safe 4 × 10 F sichtbar, Explosionsansicht, Schnitt der Kontaktklappe, Display mit Klappständer und kleinen Füßen statt Standfuß,
# dichte Luftkanäle, Ansauggitter unten, Slab Max Slim 76 mm, helle Studiobühne, Bildschirm mit Hintergrundbild.
# Innenleben aus Slab_V7.glb (Platine, Kühlung, Lüfter), Gehäuse und alles andere hier.
# Aufruf: blender.exe -b --factory-startup -P slab_v12_film.py -- <Slab_V7.glb> <Ausgabe> <stills|anim|blend> <Bilder oder Szenen> <Prozent> <Samples> [save] [neu]
import bpy, bmesh, sys, os, math, time, traceback, json
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = argv[0], argv[1], argv[2]
EXTRA = argv[3] if len(argv) > 3 and argv[3] != "-" else ""
PCT = int(argv[4]) if len(argv) > 4 else 100
SAMPLES = int(argv[5]) if len(argv) > 5 else 32
SAVE = "save" in argv[6:]
WALL = os.path.join(os.path.dirname(os.path.abspath(GLB)), "slab_v12_bildschirm.jpg")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "v12_log.txt"), "a", encoding="utf-8")
def log(m): LOG.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOG.flush()
MM = 0.001
try:
    log("Blender " + bpy.app.version_string + " | V12 " + MODE + " " + EXTRA)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Slab V12"
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
    bpy.ops.import_scene.gltf(filepath=GLB)
    imp = [o for o in sc.objects if o.type == 'MESH']
    KEEP = ("Platine", "Kuehlung", "Luefter")          # Lüfterkabel neu verlegt (unter dem Lamellenblock), V7-Akku ersetzt durch SlabPack
    inner = []
    for o in imp:
        g = o.name.split("__")[0]
        if g in KEEP: o["gruppe"] = g; inner.append(o)
        else: bpy.data.objects.remove(o, do_unlink=True)
    log("Innenleben: %d Teile" % len(inner))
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
        "graphit": mat("V12_PA12_MJF", (0.0155, 0.0157, 0.0172), rough=0.56, grain=0.5, spec=0.40),   # MJF PA12 schwarz, gestrahlt
        "facette": mat("V12_PA12_geglaettet", (0.019, 0.0195, 0.021), rough=0.27, spec=0.5),          # dampfgeglättete Fasen
        "fuge": mat("V12_Fuge", (0.006, 0.006, 0.007), rough=0.55),
        "glas": mat("V12_Schwarzglas", (0.003, 0.003, 0.004), rough=0.10, spec=0.45),
        "gold": mat("V12_Gold", (1.0, 0.76, 0.36), metal=1.0, rough=0.24),
        "magnet": mat("V12_Magnet", (0.55, 0.56, 0.58), metal=1.0, rough=0.3),
        "gummi": mat("V12_Gummi", (0.010, 0.010, 0.011), rough=0.9),
        "gravur": mat("V12_Gravur", (0.17, 0.175, 0.185), metal=0.3, rough=0.7),
        "port": mat("V12_Buchse", (0.004, 0.004, 0.005), rough=0.7),
        "stahl": mat("V12_Stahl", (0.62, 0.63, 0.65), metal=1.0, rough=0.3),
        "pcb": mat("V12_Platine_schwarz", (0.006, 0.0065, 0.007), rough=0.3, spec=0.5, coat=0.35),
        "sxm": mat("V12_SXM2_Modul", (0.008, 0.011, 0.01), rough=0.32, coat=0.3),
        "silizium": mat("V12_Silizium", (0.10, 0.11, 0.14), metal=0.7, rough=0.16),
        "hbm": mat("V12_HBM", (0.05, 0.05, 0.055), metal=0.4, rough=0.3),
        "substrat": mat("V12_Substrat", (0.035, 0.03, 0.02), rough=0.45),
        "kupfer": mat("V12_Kupfer", (0.95, 0.55, 0.38), metal=1.0, rough=0.25),
        "alu": mat("V12_Alu_Lamelle", (0.72, 0.73, 0.75), metal=1.0, rough=0.33),
        "luefter": mat("V12_Luefter", (0.02, 0.02, 0.022), rough=0.55),
        "beige": mat("V12_Stecker", (0.55, 0.50, 0.42), rough=0.6),
        "chip": mat("V12_Chip", (0.02, 0.02, 0.022), rough=0.45),
        "netzteil": mat("V12_Netzteil", (0.10, 0.10, 0.11), metal=0.8, rough=0.45),
        "nb": mat("Noctua_Rahmen", (0.56, 0.45, 0.34), rough=0.62),
        "nbr": mat("Noctua_Fluegel", (0.20, 0.105, 0.065), rough=0.5),
        "gummi2": mat("V12_Gummi_satin", (0.012, 0.012, 0.013), rough=0.72, spec=0.35),
        "pack": mat("V12_Pack", (0.030, 0.031, 0.034), metal=0.15, rough=0.42),
        "etikett": mat("V12_Etikett", (0.050, 0.051, 0.055), rough=0.8),
        "schrift": mat("V12_Schrift", (0.58, 0.59, 0.61), rough=0.6),
        "feder": mat("V12_Feder", (0.7, 0.7, 0.72), metal=1.0, rough=0.25),
        "schnitt": mat("V12_Schnitt_Dock", (0.16, 0.162, 0.17), rough=0.5),
        "schnitt_k": mat("V12_Schnitt_Klappe", (0.30, 0.30, 0.31), rough=0.5),
        "schnitt_s": mat("V12_Schnitt_Slab", (0.42, 0.44, 0.48), rough=0.5),
        "stoff": mat("V12_Zuglasche", (0.10, 0.10, 0.105), rough=0.95),
        "dichtung": mat("V12_Dichtung", (0.020, 0.020, 0.022), rough=0.95),
        "zelle": mat("V12_Superkondensator", (0.010, 0.022, 0.055), rough=0.35, spec=0.5),
        "becher": mat("V12_Becher", (0.75, 0.76, 0.78), metal=1.0, rough=0.35),
        "staender": mat("V12_Staender_Alu_schwarz", (0.022, 0.022, 0.024), metal=0.85, rough=0.36),
    }
    M["gruen"] = M["pcb"]
    LEDS = {}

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
        if smooth_:   # nur Mantelflächen glätten, Deckflächen bleiben scharf
            for p in me.polygons: p.use_smooth = (len(p.vertices) == 4)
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
    def text(body, size, loc, mat_, parent=None, spacing=1.0, rot=(0, 0, 0), extrude=0.00004):
        cu = bpy.data.curves.new("Text_" + body[:10], 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        cu.space_character = spacing; cu.extrude = extrude
        ob = bpy.data.objects.new("Text_" + body[:10], cu); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = rot
        if mat_: cu.materials.append(mat_)
        if parent: ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob
    def disc_on(bm, cx, cy, z0, z1, r, n=24): return prism_bm(bm, circle(r, n, cx, cy), z0, z1)
    def legend(prefix, items, face_y, zrow, parent, size=1.5, back=True):
        """Gravierte Anschlussbeschriftung über den Buchsen (Rückseite: Blick von +y)."""
        for txt_, x_ in items:
            text(txt_, size * MM, (x_ * MM, face_y * MM + (0.00003 if back else -0.00003), zrow * MM), M["gravur"], parent, spacing=1.15,
                 rot=(math.radians(90), 0, math.radians(180) if back else 0))

    # ---------------- Bauteile, die alle Geräte teilen ----------------
    def lid(name, w, d, k, z0, z1, cham, parent, hollow_to=None):
        bm = bmesh.new()
        rings = [(rcham(w, d, k), z0), (rcham(w, d, k), z1 - cham), (rcham(w - 2 * cham, d - 2 * cham, k - cham * 0.586), z1)]
        faces = loft_bm(bm, rings)
        nside = len(rings[0][0])
        for f in faces: f.material_index = 0
        for i in range(nside):                       # senkrechte Eckfasen glänzend
            if i % 2 == 1: faces[i].material_index = 1
        for i in range(nside, 2 * nside): faces[i].material_index = 1   # obere 45°-Fase glänzend
        ob = mk(name, bm, [M["graphit"], M["facette"]], parent)
        if hollow_to is not None:
            c = bmesh.new(); prism_bm(c, rcham(w - 3.0, d - 3.0, max(0.3, k - 0.88)), z0 - 0.2, hollow_to); boolean(ob, c)
        return ob
    def band(name, w, d, k, z0, z1, parent, inset=0.7):
        bm = bmesh.new(); prism_bm(bm, rcham(w - 2 * inset, d - 2 * inset, k - inset * 0.586), z0, z1); return mk(name, bm, M["fuge"], parent)
    def plate(name, w, d, k, parent, z0=0.0, z1=1.0):
        bm = bmesh.new(); loft_bm(bm, [(rcham(w - 1.2, d - 1.2, k - 0.25), z0), (rcham(w, d, k), z1)]); return mk(name, bm, M["graphit"], parent)
    def port_cuts(bm, spec, face_y, depth, zc):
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

    def v100(prefix, parent, z0, fin_h, hs_parent, carrier=(180, 100), fin_y=(-48, 52), fin_w=136.0, nfins=50, fin_t=0.5, vc=False, fin_mat=None):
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

    # ================= Produkte (alle am Ursprung gebaut, danach in ihre Sets verschoben) =================
    from mathutils import Matrix, Vector, Euler
    SW, SD, SK = 206.0, 125.0, 3.5
    FRONT = [("rund", -87.0, 6.4, 6.4, 0), ("usbc", -76.0, 9.0, 3.4, 1.6), ("rund", -64.0, 6.2, 6.2, 0), ("usba", -49.0, 13.2, 5.8, 0.5)]
    REAR = [("usba", -79.7, 13.2, 5.8, 0.5), ("usba", -63.95, 13.2, 5.8, 0.5), ("usba", -48.2, 13.2, 5.8, 0.5), ("usbc", -30.0, 9.0, 3.4, 1.6),
            ("hdmi", 3.0, 15.4, 6.2, 0.8), ("rj45", 24.0, 16.4, 13.8, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]
    REAR_SLIM = REAR[:5] + [("rj45", 24.0, 16.4, 8.4, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]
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
    ITEMS = {}; COVERS = {}; PARTS = {}; MON = {}
    def root(name):
        r_ = empty(name); ITEMS[name] = r_; return r_
    def clone_inner(parent, name):
        """Innenleben kopieren, nach Gruppen getrennt (für die Explosionsansicht)."""
        bpy.context.view_layer.update()
        grp = {g: empty(name + "_" + g, (0, 0, 0), parent) for g in KEEP}
        for o in inner:
            c_ = o.copy(); sc.collection.objects.link(c_); c_.hide_render = False; c_.hide_viewport = False
            c_.parent = grp[o["gruppe"]]; c_.matrix_parent_inverse = Matrix.Identity(4); c_.matrix_world = o.matrix_world.copy()
        return grp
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

    # ---------- Kontaktfüße (unten am Slab, Mini, Max): gummiert, Goldflächen bündig ----------
    def foot10_round(prefix, cx, cy, parent, power=False):
        bm = bmesh.new(); disc_on(bm, cx, cy, -4.6, 0.0, 6.0, 40); mk(prefix + "_Fuss", bm, M["graphit"], parent)
        bm = bmesh.new(); disc_on(bm, cx, cy, -5.0, -4.6, 5.9, 40); mk(prefix + "_Fuss_Gummi", bm, M["gummi2"], parent)
        if power:   # 48 V koaxial: Mitte +48 V, Ring Masse
            bm = bmesh.new(); frame_bm(bm, circle(4.3, 32, cx, cy), circle(1.9, 32, cx, cy), -5.02, -4.99); mk(prefix + "_Fuss_Ring", bm, M["port"], parent)
            bm = bmesh.new(); disc_on(bm, cx, cy, -4.9, -4.8, 1.2, 16); frame_bm(bm, circle(3.6, 32, cx, cy), circle(3.2, 32, cx, cy), -4.9, -4.8); mk(prefix + "_Fuss_48V", bm, M["gold"], parent)
    def foot10_bar(prefix, cx, cy, parent, rows=12, pitch=2.2):
        bm = bmesh.new(); prism_bm(bm, stadium(52, 9, 12, cx, cy), -4.6, 0.0); mk(prefix + "_Leiste", bm, M["graphit"], parent)
        bm = bmesh.new(); prism_bm(bm, stadium(51.6, 8.6, 12, cx, cy), -5.0, -4.6); mk(prefix + "_Leiste_Gummi", bm, M["gummi2"], parent)
        bm = bmesh.new()
        for dy in (-1.3, 1.3): prism_bm(bm, stadium(rows * pitch + 1.0, 1.1, 4, cx, cy + dy), -5.02, -4.99)
        mk(prefix + "_Leiste_Schlitz", bm, M["port"], parent)
        bm = bmesh.new()
        for i in range(rows):
            x = cx + (i - (rows - 1) / 2) * pitch
            for dy in (-1.3, 1.3): box_bm(bm, x - 0.3, x + 0.3, cy + dy - 0.4, cy + dy + 0.4, -4.82, -4.78)
        mk(prefix + "_Leiste_Pads", bm, M["gold"], parent)
    def feet10(prefix, parent, mini=False):
        if mini:
            foot10_round(prefix + "_vl", -50.0, -53.5, parent, power=True); foot10_round(prefix + "_vr", 50.0, -53.5, parent); foot10_round(prefix + "_hr", 50.0, 54.0, parent)
            foot10_bar(prefix + "_SlabLink", -29.0, 54.0, parent); return
        foot10_round(prefix + "_vl", -89.0, -53.5, parent, power=True); foot10_round(prefix + "_vr", 55.0, -53.5, parent)
        foot10_bar(prefix + "_SlabLink", -68.0, 54.0, parent); foot10_bar(prefix + "_ELink", 68.0, 54.0, parent, rows=15, pitch=2.2)

    # ---------- V12: Kontaktklappen bündig in Gehäusefarbe (0,3 mm Fuge, 0,25 mm Fase), gefedert, Stifte darunter ----------
    COVER_TRAVEL = 4.4
    POCKETS = [("rund", -89.0, -53.5), ("rund", 55.0, -53.5), ("leiste", -68.0, 54.0), ("leiste", 68.0, 54.0)]
    TOP_FIELDS = [("rund", -89.0, -53.5), ("leiste", -68.0, 54.0)]     # oben auf Slab und Max: Mini/Slab steht darauf (0,8 mm Hub)
    def outline(kind, grow, cx=0.0, cy=0.0):
        if kind == "rund": return circle(6.0 + grow, 48, cx, cy)
        return stadium(52.0 + 2 * grow, 9.0 + 2 * grow, 12, cx, cy)
    def dots_for(kind, x, y):
        """Löcher für die Federstifte in der Klappe (Ø 0,8 mm): Leiste 2 Reihen à 12 (SlabLink) bzw. 15 (E-Link), 48 V Mitte + 6 im Ring."""
        if kind == "leiste":
            n = 15 if x > 0 else 12
            return [((i - (n - 1) / 2) * 2.2, dy) for i in range(n) for dy in (-1.3, 1.3)]
        if kind == "rund" and x < 0:
            return [(0.0, 0.0)] + [(3.4 * math.cos(math.pi * k / 3), 3.4 * math.sin(math.pi * k / 3)) for k in range(6)]
        return []
    def cover_holes(bm, ztop, fields, depth):
        for kind, x, y in fields: prism_bm(bm, outline(kind, 0.3, x, y), ztop - depth, ztop + 1.0)
    def cover_set(prefix, parent, ztop, fields, depth=6.6, thick=1.0, pressed=0.0, floor=True):
        out = []
        if floor:
            bm = bmesh.new()
            for kind, x, y in fields: prism_bm(bm, outline(kind, 0.3, x, y), ztop - depth - 0.2, ztop - depth)
            mk(prefix + "_Taschenboden", bm, M["port"], parent)
        for i, (kind, x, y) in enumerate(fields):
            CE = empty(prefix + "_Klappe_%d" % i, (0, 0, 0), parent)
            bm = bmesh.new()
            loft_bm(bm, [(outline(kind, 0.0, x, y), ztop - thick), (outline(kind, 0.0, x, y), ztop - 0.27), (outline(kind, -0.25, x, y), ztop - 0.02)])
            mk(prefix + "_Klappe_%d_Platte" % i, bm, M["graphit"], CE)
            dd = dots_for(kind, x, y)
            if dd:
                bm = bmesh.new()
                for dx, dy in dd: disc_on(bm, x + dx, y + dy, ztop - 0.05, ztop - 0.012, 0.40, 10)
                mk(prefix + "_Klappe_%d_Loecher" % i, bm, M["port"], CE)
            CE.location.z = -pressed * MM
            out.append(CE)
        COVERS[prefix] = out
        return out

    # ---------- SlabPack V12: wird von oben eingelegt (Deckel ab), 6 Goldflächen unten hinten, Zuglasche vorn ----------
    PACK_W, PACK_D = 56.0, 62.4
    SLAB_PACK = (2.5, -59.6)          # Lage im Slab: Mitte x, Vorderkante y (mm)
    def build_pack(name, slim=False):
        R = root(name); t = 5.8 if slim else 8.8
        bm = bmesh.new(); cy = PACK_D / 2
        loft_bm(bm, [(rcham(PACK_W - 1.0, PACK_D - 1.0, 1.0, 0, cy), 0.0), (rcham(PACK_W, PACK_D, 1.4, 0, cy), 0.5),
                     (rcham(PACK_W, PACK_D, 1.4, 0, cy), t - 0.5), (rcham(PACK_W - 1.0, PACK_D - 1.0, 1.0, 0, cy), t)])
        mk(name + "_Koerper", bm, M["pack"], R)
        bm = bmesh.new(); prism_bm(bm, rcham(PACK_W - 8.0, 30.0, 1.0, 0, cy + 8.0), t, t + 0.04); mk(name + "_Etikett", bm, M["etikett"], R)
        text("SLABPACK", 0.0040, (0, (cy + 13.0) * MM, (t + 0.05) * MM), M["schrift"], R, spacing=1.3)
        text(("7 Wh" if slim else "11 Wh") + "  3S", 0.0027, (0, (cy + 4.5) * MM, (t + 0.05) * MM), M["schrift"], R, spacing=1.2)
        bm = bmesh.new(); box_bm(bm, -7.0, 7.0, 1.2, 9.5, t - 0.02, t + 0.35); box_bm(bm, -7.0, 7.0, 0.4, 1.2, t * 0.55, t + 0.35)
        mk(name + "_Zuglasche", bm, M["stoff"], R)
        bm = bmesh.new()
        for i in range(6): box_bm(bm, -7.5 + i * 3.0 - 0.9, -7.5 + i * 3.0 + 0.9, PACK_D - 4.6, PACK_D - 2.0, -0.03, 0.0)
        mk(name + "_Kontakte", bm, M["gold"], R)
        return R

    # ---------- Slab V12 (22 / 18 mm): Deckel abnehmbar (4 Magnete), Pack innen, keine Mulde außen ----------
    def build_slab(name, slim=False, inside=False, logo="SLAB", top_pressed=False):
        R = root(name); LG = empty(name + "_Deckelgruppe", (0, 0, 0), R); BG = empty(name + "_Bodengruppe", (0, 0, 0), R)
        z_top = 18.0 if slim else 22.0; zc = 4 + (z_top - 4) * 0.4944; vh = 8.0 if slim else 11.0; rear = REAR_SLIM if slim else REAR
        bp = plate(name + "_Bodenplatte", SW, SD, SK, BG)
        c = bmesh.new()
        for i in range(9): prism_bm(c, rround(2.0, 106.0, 1.0, 3, 61.0 + i * 4.25, 0.0), -0.5, 1.5)   # Ansauggitter unter den Lüftern
        boolean(bp, c)
        bm = bmesh.new(); frame_bm(bm, rcham(SW - 1.4, SD - 1.4, SK - 0.41), rcham(SW - 4.4, SD - 4.4, max(0.3, SK - 1.29)), 1.0, 4.0); mk(name + "_Fuge", bm, M["fuge"], BG)
        bm = bmesh.new()
        for sx_, sy_ in ((-99, -57), (99, -57), (-99, 57), (99, 57), (0, -57), (0, 57)): disc_on(bm, sx_, sy_, -0.03, 0.0, 2.3, 20)
        mk(name + "_Schrauben", bm, M["stahl"], BG)
        bm = bmesh.new(); bs = bmesh.new()
        for sx_ in (-1, 1):
            for sy_ in (-1, 1):
                cx_, cy_ = sx_ * 99.6, sy_ * 59.6
                box_bm(bm, cx_ - 2.2, cx_ + 2.2, cy_ - 2.2, cy_ + 2.2, 1.0, 3.96); disc_on(bs, cx_, cy_, 3.96, 4.0, 1.6, 20)
        mk(name + "_Eckpfosten", bm, M["graphit"], BG); mk(name + "_Haltebleche", bs, M["stahl"], BG)
        if not inside:
            bm = bmesh.new(); box_bm(bm, 58.0, 99.0, -59.5, 60.5, 1.0, 1.3); mk(name + "_Gitter_dunkel", bm, M["port"], BG)
        L = lid(name + "_Deckel", SW, SD, SK, 4.0, z_top, 1.6 if slim else 2.0, LG, hollow_to=z_top - 1.2)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, rear, SD / 2, 3.0, zc)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        cover_holes(c, z_top, TOP_FIELDS, 1.0)
        boolean(L, c)
        bm = bmesh.new(); bmg = bmesh.new()
        for sx_ in (-1, 1):
            for sy_ in (-1, 1):
                cx_, cy_ = sx_ * 99.6, sy_ * 59.6
                disc_on(bm, cx_, cy_, 4.6, 8.0, 1.9, 20); disc_on(bmg, cx_, cy_, 4.02, 4.6, 1.5, 20)
        mk(name + "_Deckel_Pfosten", bm, M["graphit"], LG); mk(name + "_Deckel_Magnete", bmg, M["magnet"], LG)
        port_inserts(name + "_vorn", FRONT[1:], -SD / 2, 1, zc, R); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, R)
        lab = {"usba": "USB", "usbc": "USB4", "hdmi": "HDMI", "rj45": "2.5G", "ocu": "OCuLink"}; ls_ = 1.3 if slim else 1.5
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in rear if k_ != "rj45"], SD / 2, zc + 3.3 + 1.5, LG, size=ls_)
        for k_, x_, w_, h_, r_ in rear:
            if k_ == "rj45": legend(name, [("2.5G", x_)], SD / 2, max(zc - h_ / 2 - 1.4, 4.0 + ls_ / 2 + 0.3), LG, size=ls_)
        bm = bmesh.new(); prism_bm(bm, circle(2.85, 36), -SD / 2 + 0.15, -SD / 2 + 2.4, 'Y', (-87.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], LG)
        bm = bmesh.new(); prism_bm(bm, circle(3.3, 36), -SD / 2 + 2.4, -SD / 2 + 2.7, 'Y', (-87.0, 0, zc)); mk(name + "_Taste_Grund", bm, M["port"], LG)
        if not inside:
            bm = bmesh.new()
            for i in range(24): box_bm(bm, SW / 2 - 4.5, SW / 2 - 3.2, -47 + i * 4.0 - 0.15, -47 + i * 4.0 + 0.15, zc - vh / 2 - 0.2, zc + vh / 2 + 0.4)
            mk(name + "_Lamellen_sichtbar", bm, M["kupfer"], R)
        cover_set(name + "_oben", LG, z_top, TOP_FIELDS, depth=1.0, thick=0.9, pressed=0.8 if top_pressed else 0.0, floor=False)
        text(logo, 0.0065, (0.062, -0.038, z_top * MM + 0.00002), M["gravur"], LG, spacing=1.5)
        feet10(name, BG)
        parts = dict(R=R, LG=LG, BG=BG)
        if inside:
            G = clone_inner(R, name); parts.update(G)
            P = G["Platine"]; px, py = SLAB_PACK; pz = 9.8 if slim else 10.6
            bm = bmesh.new(); box_bm(bm, px - PACK_W / 2 - 0.6, px + PACK_W / 2 + 0.6, py - 0.4, py + PACK_D + 0.6, 9.4, 10.4); mk(name + "_Wanne", bm, M["port"], P)
            bm = bmesh.new()
            for sx_ in (-1, 1):
                xc = px + sx_ * (PACK_W / 2 + 0.4)
                for yc, oy in ((py - 0.4, -1), (py + PACK_D + 0.4, 1)):
                    box_bm(bm, min(xc, xc + sx_ * 0.8), max(xc, xc + sx_ * 0.8), min(yc, yc - oy * 8), max(yc, yc - oy * 8), 10.4, 14.0)
                    box_bm(bm, min(xc, xc - sx_ * 8), max(xc, xc - sx_ * 8), min(yc, yc + oy * 0.8), max(yc, yc + oy * 0.8), 10.4, 14.0)
            mk(name + "_Wanne_Fuehrungen", bm, M["port"], P)
            bm = bmesh.new(); box_bm(bm, px - 10.0, px + 10.0, py + PACK_D - 5.2, py + PACK_D - 1.4, 10.4, 10.55); mk(name + "_Packkontakt", bm, M["chip"], P)
            bm = bmesh.new()
            for i in range(6): disc_on(bm, px - 7.5 + i * 3.0, py + PACK_D - 3.3, 10.55, 10.62, 0.7, 16)
            mk(name + "_Packkontakt_Stifte", bm, M["gold"], P)
            bm = bmesh.new(); bk = bmesh.new(); bd = bmesh.new()
            for cx_ in (37.0, 47.4):
                for y0, y1, can_front in ((-59.0, -34.0, True), (-32.0, -7.0, False)):
                    prism_bm(bm, circle(5.0, 32), y0 + 0.5, y1 - 0.5, 'Y', (cx_, 0, 14.75))
                    if can_front: prism_bm(bk, circle(4.6, 32), y0, y0 + 0.5, 'Y', (cx_, 0, 14.75)); prism_bm(bd, circle(4.4, 24), y1 - 0.5, y1, 'Y', (cx_, 0, 14.75))
                    else: prism_bm(bd, circle(4.4, 24), y0, y0 + 0.5, 'Y', (cx_, 0, 14.75)); prism_bm(bk, circle(4.6, 32), y1 - 0.5, y1, 'Y', (cx_, 0, 14.75))
            mk(name + "_Superkondensatoren", bm, M["zelle"], P, smooth_=True); mk(name + "_SK_Becher", bk, M["becher"], P, smooth_=True); mk(name + "_SK_Dichtung", bd, M["gummi"], P)
            bm = bmesh.new()
            for yy in (-47.5, -20.5): box_bm(bm, 31.6, 52.8, yy - 2.0, yy + 2.0, 19.75, 20.25)
            box_bm(bm, 40.0, 45.0, -4.5, 0.5, 9.4, 10.3)                   # LTC3350
            mk(name + "_SK_Halter", bm, M["chip"], P)
            bm = bmesh.new(); frame_bm(bm, rcham(42.6, 119.6, 0.6, 78.8, 0.6), rcham(39.6, 116.6, 0.4, 78.8, 0.6), 18.0, z_top - 1.2)   # Schaumdichtung auf dem Lamellenblock
            mk(name + "_Kanal_Dichtung", bm, M["dichtung"], G["Kuehlung"])
            pk = build_pack(name + "_Pack", slim); attach(pk, R, (px, py, pz)); parts["pack"] = pk
        PARTS[name] = parts
        return R

    # ---------- Dock V12 „Sockel“: kantig wie der Slab, bündige Klappen, keine Taste, keine Mulde ----------
    def build_dock(name, slim=False, pressed=False):
        R = root(name); H = 10.0 if slim else 16.0; DW, DD, K = 218.0, 137.0, 6.0
        bm = bmesh.new(); prism_bm(bm, rcham(DW - 8, DD - 8, K - 2.3), 0.0, 1.0); mk(name + "_Gummifuss", bm, M["gummi"], R)
        B = lid(name + "_Korpus", DW, DD, K, 1.0, H, 1.5 if not slim else 1.2, R)
        c = bmesh.new(); cover_holes(c, H, POCKETS, 6.6)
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
        for i in range(nv): prism_bm(c, rround(1.6, vh_, 0.8, 3), -DW / 2 - 3, -DW / 2 + 2.4, 'X', (0, -36 + i * 4.0, vz))   # Luft für den Lader links
        boolean(B, c)
        port_inserts(name + "_hinten", ports, DD / 2, -1, zc, R)
        bm = bmesh.new()
        for i in range(nv): box_bm(bm, -DW / 2 + 2.0, -DW / 2 + 2.4, -36 + i * 4.0 - 0.8, -36 + i * 4.0 + 0.8, vz - vh_ / 2, vz + vh_ / 2)
        mk(name + "_Schlitz_Grund", bm, M["port"], R)
        lab = {"usbc": "USB4", "rund": "48 V", "hdmi": "HDMI", "usba": "USB"}
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in ports], DD / 2, zc + 1.7 + (1.3 if slim else 3.4), R, size=1.25 if slim else 1.6)
        text("SLAB DOCK", 0.0021 if slim else 0.0026, (0.0, -DD / 2 * MM - 0.00003, H * 0.5 * MM), M["gravur"], R, spacing=1.6, rot=(math.radians(90), 0, 0))
        cover_set(name, R, H, POCKETS, pressed=COVER_TRAVEL if pressed else 0.0)
        R["H"] = H
        return R

    # ---------- Slab Mini (32 / 25 mm) ----------
    def build_mini(name, slim=False):
        R = root(name); MW = 128.0; Hm = 25.0 if slim else 32.0; zc = 4 + (Hm - 4) * 0.385
        plate(name + "_Bodenplatte", MW, SD, SK, R); band(name + "_Fuge", MW, SD, SK, 1.0, 4.0, R)
        ml = lid(name + "_Deckel", MW, SD, SK, 4.0, Hm, 1.6 if slim else 2.0, R)
        MFRONT = [("rund", -50.0, 6.4, 6.4, 0), ("usbc", -38.0, 9.0, 3.4, 1.6)]
        MREAR = [("hdmi", -40.0, 15.4, 6.2, 0.8), ("usba", -20.0, 13.2, 5.8, 0.5), ("usbc", -2.0, 9.0, 3.4, 1.6), ("rj45", 18.0, 16.4, 8.4 if slim else 13.8, 0.6)]
        c = bmesh.new(); port_cuts(c, MFRONT, -SD / 2, 3.0, zc); port_cuts(c, MREAR, SD / 2, 3.0, zc)
        for i in range(13): prism_bm(c, rround(2.0, 70.0, 1.0, 3, 6 + i * 4.2, 4.0), Hm - 0.8, Hm + 1)
        boolean(ml, c)
        port_inserts(name + "_vorn", MFRONT[1:], -SD / 2, 1, zc, R); port_inserts(name + "_hinten", MREAR, SD / 2, -1, zc, R)
        bm = bmesh.new(); prism_bm(bm, circle(2.85, 36), -SD / 2 + 0.15, -SD / 2 + 2.4, 'Y', (-50.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], R)
        bm = bmesh.new(); prism_bm(bm, circle(3.3, 36), -SD / 2 + 2.4, -SD / 2 + 2.7, 'Y', (-50.0, 0, zc)); mk(name + "_Taste_Grund", bm, M["port"], R)
        bm = bmesh.new()
        for i in range(13): box_bm(bm, 6 + i * 4.2 - 0.95, 6 + i * 4.2 + 0.95, -31, 39, Hm - 1.4, Hm - 0.75)
        mk(name + "_Gitter_Grund", bm, M["port"], R)
        feet10(name, R, mini=True)
        text("MINI", 0.0055, (0.032, -0.040, Hm * MM + 0.00002), M["gravur"], R, spacing=1.6)
        return R

    # ---------- V100-Baugruppe verschiebbar (Hilfsgruppe VP) ----------
    def v100_group(name, R, z0, fin_h, carrier, fin_y, dy, **kw):
        VP = empty(name + "_V100", (0, 0, 0), R); HG = empty(name + "_Kuehlergruppe", (0, 0, 0), VP)
        v100(name, VP, z0, fin_h, HG, carrier=carrier, fin_y=fin_y, **kw)
        VP.location.y = dy * MM
        return VP, HG

    # ---------- Slab Max V12 (90 / 76 mm): Slab-Teil unten, oben V100 mit 5 + 5 Noctua NF-A4x20 Push-Pull ----------
    def build_max(name, slim=False, open_=False):
        R = root(name); TG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        zb = 18.0 if slim else 22.0; Hx = 76.0 if slim else 90.0
        zc = 4 + (zb - 4) * 0.4944; vh = 8.0 if slim else 11.0; rear = REAR_SLIM if slim else REAR
        plate(name + "_Bodenplatte", SW, SD, SK, R); band(name + "_Fuge", SW, SD, SK, 1.0, 4.0, R)
        bm = bmesh.new(); frame_bm(bm, rcham(SW, SD, SK), rcham(SW - 3.0, SD - 3.0, SK - 0.88), 4.0, zb)
        low = mk(name + "_Unterteil", bm, M["graphit"], R)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, rear, SD / 2, 3.0, zc)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        boolean(low, c)
        port_inserts(name + "_vorn", FRONT[1:], -SD / 2, 1, zc, R); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, R)
        bm = bmesh.new(); prism_bm(bm, circle(2.85, 36), -SD / 2 + 0.15, -SD / 2 + 2.4, 'Y', (-87.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], R)
        bm = bmesh.new(); prism_bm(bm, circle(3.3, 36), -SD / 2 + 2.4, -SD / 2 + 2.7, 'Y', (-87.0, 0, zc)); mk(name + "_Taste_Grund", bm, M["port"], R)
        bm = bmesh.new()
        for i in range(24): box_bm(bm, SW / 2 - 4.5, SW / 2 - 3.2, -47 + i * 4.0 - 0.15, -47 + i * 4.0 + 0.15, zc - vh / 2 - 0.2, zc + vh / 2 + 0.4)
        mk(name + "_Lamellen_sichtbar", bm, M["kupfer"], R)
        band(name + "_Mittelfuge", SW, SD, SK, zb, zb + 2.5, R)
        zt = zb + 2.5
        top = lid(name + "_Oberteil", SW, SD, SK, zt, Hx, 2.0, TG, hollow_to=Hx - 1.2)
        c = bmesh.new(); gh = 50.0 if not slim else 40.0; zg = (zt + Hx) / 2 - 1.0
        for i in range(36):
            x = -78.75 + i * 4.5
            prism_bm(c, rround(1.8, gh, 0.9, 3), -SD / 2 - 3, -SD / 2 + 3, 'Y', (x, 0, zg)); prism_bm(c, rround(1.8, gh, 0.9, 3), SD / 2 - 3, SD / 2 + 3, 'Y', (x, 0, zg))
        cover_holes(c, Hx, TOP_FIELDS, 1.0)
        boolean(top, c)
        if not open_:
            bm = bmesh.new()
            box_bm(bm, -82, 82, -SD / 2 + 2.2, -SD / 2 + 2.6, zg - gh / 2 - 1, zg + gh / 2 + 1); box_bm(bm, -82, 82, SD / 2 - 2.6, SD / 2 - 2.2, zg - gh / 2 - 1, zg + gh / 2 + 1)
            mk(name + "_Gitter_Grund", bm, M["port"], TG)
        cover_set(name + "_oben", TG, Hx, TOP_FIELDS, depth=1.0, thick=0.9, floor=False)
        text("SLAB MAX", 0.0062, (0.05, -0.036, Hx * MM + 0.00002), M["gravur"], TG, spacing=1.5)
        feet10(name, R)
        bm = bmesh.new(); box_bm(bm, -101, 101, -60, 60, zt, zt + 0.8); mk(name + "_Zwischenboden", bm, M["netzteil"], R)
        HG = None
        if open_:
            z0 = zt + 0.8; zm = z0 + 6.1; zh = zm + 3.5; fin_top = Hx - 2.6
            VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (184, 104), (-38, 38), 0.0, fin_w=198.0, nfins=99, fin_t=0.3, vc=True, fin_mat=M["kupfer"])
            fz_ = min((zh + 9.0 + fin_top) / 2, Hx - 1.2 - 0.6 - 20.0)
            for i in range(5):
                noctua(name + "_NF-A4x20_vorn_%d" % i, R, (i - 2) * 40.0, -50.0, fz_, 40.0, 20.0)
                noctua(name + "_NF-A4x20_hinten_%d" % i, R, (i - 2) * 40.0, 50.0, fz_, 40.0, 20.0)
            bm = bmesh.new()
            ring_o = [(-100.5, zh), (100.5, zh), (100.5, fin_top + 1.4), (-100.5, fin_top + 1.4)]
            ring_i = [(-99.2, zh + 9.2), (99.2, zh + 9.2), (99.2, fin_top - 0.2), (-99.2, fin_top - 0.2)]
            for yy in (-40.6, 39.6): frame_bm(bm, ring_o, ring_i, yy, yy + 1.0, 'Y')      # Dichtrahmen zwischen Lüftern und Lamellen (offen für die Luft)
            ob_ = mk(name + "_Kanal_Dichtung", bm, M["dichtung"], HG); ob_.matrix_parent_inverse = Matrix.Identity(4)
        R["H"] = Hx
        return R, TG, HG

    # ---------- GPU-Dock V12 (246 × 250 × 78 / 58 mm): V100, Noctua Push-Pull, dichter Kanal, HDPLEX 500 W GaN ----------
    def build_gdock(name, slim=False, open_=False, pressed=False):
        R = root(name); TG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        GW, GD, K = 246.0, 250.0, 8.0; Hg = 58.0 if slim else 78.0; split = 32.0 if slim else 44.0
        bm = bmesh.new(); prism_bm(bm, rcham(GW - 10, GD - 10, K - 3), 0.0, 1.0); mk(name + "_Gummifuss", bm, M["gummi"], R)
        bm = bmesh.new(); frame_bm(bm, rcham(GW, GD, K), rcham(GW - 3.0, GD - 3.0, K - 0.9), 1.0, split)
        tub = mk(name + "_Unterteil", bm, M["graphit"], R)
        bm = bmesh.new(); prism_bm(bm, rcham(GW - 2.9, GD - 2.9, K - 0.88), 1.0, 3.0); mk(name + "_Boden", bm, M["graphit"], R)
        bm = bmesh.new(); frame_bm(bm, rcham(GW - 1.4, GD - 1.4, K - 0.41), rcham(GW - 3.0, GD - 3.0, K - 0.9), split, split + 0.8); mk(name + "_Fuge", bm, M["fuge"], R)
        cover = lid(name + "_Oberteil", GW, GD, K, split + 0.8, Hg, 2.0, TG, hollow_to=Hg - 6.0)
        c = bmesh.new()
        for zz in range(10, int(split) - 5, 5):
            prism_bm(c, rround(200, 2.4, 1.2, 3), -GD / 2 - 3, -GD / 2 + 3, 'Y', (0, 0, zz))
            if zz >= 15: prism_bm(c, rround(140, 2.4, 1.2, 3), GD / 2 - 3, GD / 2 + 3, 'Y', (32, 0, zz))
        GP = [("usbc", -40.0, 9.0, 3.4, 1.6), ("usbc", -26.0, 9.0, 3.4, 1.6), ("hdmi", -8.0, 15.4, 6.2, 0.8)]
        prism_bm(c, rround(27, 20, 2, 4), GD / 2 - 3, GD / 2 + 3, 'Y', (-90, 0, 16.0 if not slim else 15.0))
        port_cuts(c, GP, GD / 2, 3.0, 7.5)
        boolean(tub, c)
        c = bmesh.new(); cover_holes(c, Hg, POCKETS, 6.6)
        for zz in range(int(split) + 6, int(Hg) - 9, 5):
            prism_bm(c, rround(200, 2.4, 1.2, 3), -GD / 2 - 3, -GD / 2 + 3, 'Y', (0, 0, zz)); prism_bm(c, rround(200, 2.4, 1.2, 3), GD / 2 - 3, GD / 2 + 3, 'Y', (0, 0, zz))
        boolean(cover, c)
        cover_set(name, TG, Hg, POCKETS, pressed=COVER_TRAVEL if pressed else 0.0)
        port_inserts(name + "_hinten", GP, GD / 2, -1, 7.5, R)
        bm = bmesh.new(); prism_bm(bm, rround(26.6, 18.6, 2, 4), GD / 2 - 2.0, GD / 2 - 1.0, 'Y', (-90, 0, 16.0 if not slim else 15.0)); mk(name + "_Netzbuchse", bm, M["port"], R)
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
                wx_ = 118.5
            else:
                VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (190, 96), (-60, 60), -30.0, fin_w=228.0, nfins=76, fin_t=0.5, vc=True)
                for i in range(4):
                    noctua(name + "_NF-A6x25_vorn_%d" % i, R, (i - 1.5) * 60.0, -GD / 2 + 16.0, 36.0, 60.0, 25.0)
                    noctua(name + "_NF-A6x25_hinten_%d" % i, R, (i - 1.5) * 60.0, 45.5, 36.0, 60.0, 25.0)
                wx_ = 115.5
            bm = bmesh.new()
            for sx_ in (-1, 1): box_bm(bm, sx_ * wx_ - 0.6, sx_ * wx_ + 0.6, -60.0, 60.0, zh, fin_top + 2.0)    # Seitenwände des dichten Kanals
            ob_ = mk(name + "_Kanal_Waende", bm, M["dichtung"], HG); ob_.matrix_parent_inverse = Matrix.Identity(4)   # Lage wie die Lamellen (Gruppe ist um -30 mm verschoben)
            bm = bmesh.new(); box_bm(bm, -100.1, 100.1, 64.0, 119.0, 4.0, 44.0); mk(name + "_HDPLEX_500W_GaN", bm, M["netzteil"], R)
            bm = bmesh.new()
            for i in range(14): box_bm(bm, -96 + i * 13.8, -92 + i * 13.8, 63.6, 64.0, 8.0, 40.0)
            mk(name + "_HDPLEX_Rippen", bm, M["alu"], R)
            bm = bmesh.new(); box_bm(bm, -120.0, 120.0, 60.5, 62.0, 3.0, 46.0); mk(name + "_Trennwand", bm, M["graphit"], R)
        R["H"] = Hg
        return R, TG, HG

    # ---------- Slab Display 27″ 4K V12: kein Standfuß, zwei kleine Gummifüße unten, Klappständer hinten (U-Bügel, Alu schwarz) ----------
    MON_W, MON_H = 614.0, 356.0
    MON_TILT = 20.0                       # Neigung nach hinten, wenn der Ständer aufliegt
    MON_PIV = (6.8, -2.0)                 # Drehpunkt = hintere Unterkante der Gummifüße (y, z im Monitorkörper)
    KS_HINGE = (11.0, 348.0)              # Gelenkachse des Ständers (y, z im Monitorkörper)
    KS_LEN = 339.0                        # Gelenkachse bis Gummikante des Querstegs
    def ks_angle(theta_deg):
        th = math.radians(theta_deg); hy = KS_HINGE[0] - MON_PIV[0]; hz = KS_HINGE[1] - MON_PIV[1]
        val = (hz * math.cos(th) - hy * math.sin(th)) / KS_LEN
        return math.degrees(th + math.acos(max(-1.0, min(1.0, val))))
    KS_OPEN = ks_angle(MON_TILT)
    WALL_IMG = None
    if os.path.exists(WALL):
        try: WALL_IMG = bpy.data.images.load(WALL)
        except Exception as e: log("Bildschirmbild: " + repr(e))
    def build_monitor(name, slim=False, pressed=False):
        R = root(name); MB = empty(name + "_Koerper", (0, 0, 0), R)
        depth = 24.0 if slim else 34.0; ZC = MON_H / 2
        bm = bmesh.new(); prism_bm(bm, rcham(MON_W, MON_H, 4.0), 0, 7.0, 'Y', (0, 0, ZC)); mk(name + "_Rahmen", bm, M["graphit"], MB)
        bm = bmesh.new(); prism_bm(bm, rcham(MON_W - 1.0, MON_H - 1.0, 3.6), -0.6, 0.2, 'Y', (0, 0, ZC)); mk(name + "_Glas", bm, M["glas"], MB)
        scr = bpy.data.materials.new(name + "_Bild"); scr.use_nodes = True; nt_ = scr.node_tree; bb = nt_.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1); bb.inputs["Roughness"].default_value = 0.08
        tc = nt_.nodes.new("ShaderNodeTexCoord"); sp = nt_.nodes.new("ShaderNodeSeparateXYZ"); nt_.links.new(tc.outputs["Generated"], sp.inputs[0])
        if WALL_IMG is not None:
            cb = nt_.nodes.new("ShaderNodeCombineXYZ"); nt_.links.new(sp.outputs["X"], cb.inputs["X"]); nt_.links.new(sp.outputs["Z"], cb.inputs["Y"])
            ti = nt_.nodes.new("ShaderNodeTexImage"); ti.image = WALL_IMG; ti.extension = 'EXTEND'; nt_.links.new(cb.outputs[0], ti.inputs["Vector"]); col_ = ti.outputs["Color"]
        else:
            cr = nt_.nodes.new("ShaderNodeValToRGB"); nt_.links.new(sp.outputs["Z"], cr.inputs[0])
            cr.color_ramp.elements[0].color = (0.010, 0.016, 0.030, 1); cr.color_ramp.elements[1].color = (0.10, 0.12, 0.17, 1); col_ = cr.outputs[0]
        nt_.links.new(col_, bb.inputs["Emission Color"]); bb.inputs["Emission Strength"].default_value = 0.0
        LEDS[name + "_Bild"] = scr
        bm = bmesh.new(); prism_bm(bm, rcham(596.7, 335.7, 0.5), -0.7, -0.62, 'Y', (0, 0, ZC + 6.0)); mk(name + "_Bildflaeche", bm, scr, MB)
        # Rücken: kantiger Buckel mit Klappen für den Slab, Akkuklappe unten, Anschlüsse rechts
        rings = [(rcham(404, 250, 12), 7.0), (rcham(404, 250, 12), depth - 2.0), (rcham(400, 246, 10.3), depth)]
        bm = bmesh.new(); faces = loft_bm(bm, rings, 'Y', (0, 0, ZC - 10.0)); nside = len(rings[0][0])
        for i in range(nside, 2 * nside): faces[i].material_index = 1
        for i in range(nside):
            if i % 2 == 1: faces[i].material_index = 1
        hump = mk(name + "_Ruecken", bm, [M["graphit"], M["facette"]], MB)
        c = bmesh.new(); sz = ZC + 40.0; fields = []
        for kind, lx, ly in POCKETS:      # Slab gedreht: Front nach unten, Rückseite nach oben, Füße zum Monitor
            wx, wz = -lx, sz + ly
            prism_bm(c, outline(kind, 0.3), depth - 6.6, depth + 1.0, 'Y', (wx, 0, wz)); fields.append((kind, wx, wz, dots_for(kind, lx, ly)))
        zh_ = ZC - 10.0 - 125.0 + 42.0     # Mitte der Akkuklappe
        frame_bm(c, rround(170, 68, 5, 6), rround(169.2, 67.2, 4.6, 6), depth - 0.6, depth + 1.0, 'Y', (0, 0, zh_))
        yc = (7.0 + depth - 2.0) / 2; zb_ = ZC - 10.0 - 125.0
        for kind, zz, w_, h_, r_ in (("usbc", zb_ + 22.0, 9.0, 3.4, 1.6), ("usbc", zb_ + 34.0, 9.0, 3.4, 1.6), ("rund", zb_ + 47.0, 6.0, 6.0, 0)):
            prism_bm(c, circle(w_ / 2, 24) if kind == "rund" else rround(w_, h_, r_, 4), 199.0, 205.0, 'X', (0, yc, zz))
        boolean(hump, c)
        text("SLABPACK", 0.0036, (0.0, (depth + 0.03) * MM, zh_ * MM), M["gravur"], MB, spacing=1.6, rot=(math.radians(90), 0, math.radians(180)))
        bm = bmesh.new()
        for kind, wx, wz, dd in fields: prism_bm(bm, outline(kind, 0.3), depth - 6.8, depth - 6.6, 'Y', (wx, 0, wz))
        mk(name + "_Taschenboden", bm, M["port"], MB)
        CV = []
        for i, (kind, wx, wz, dd) in enumerate(fields):
            CE = empty(name + "_Klappe_%d" % i, (0, 0, 0), MB)
            bm = bmesh.new(); loft_bm(bm, [(outline(kind, 0.0), depth - 1.0), (outline(kind, 0.0), depth - 0.27), (outline(kind, -0.25), depth - 0.02)], 'Y', (wx, 0, wz))
            mk(name + "_Klappe_%d_Platte" % i, bm, M["graphit"], CE)
            if dd:
                bm = bmesh.new()
                for dx, dy in dd: prism_bm(bm, circle(0.40, 10, wx - dx, wz + dy), depth - 0.05, depth - 0.012, 'Y')
                mk(name + "_Klappe_%d_Loecher" % i, bm, M["port"], CE)
            CE.location.y = -(COVER_TRAVEL if pressed else 0.0) * MM; CV.append(CE)
        COVERS[name] = CV
        # kleine Gummifüße an der Unterkante
        bm = bmesh.new()
        for sx_ in (-1, 1): prism_bm(bm, rround(50, 6.0, 2.5, 6, sx_ * 215.0, 3.8), -2.0, 0.0)
        mk(name + "_Fuesse", bm, M["gummi"], MB)
        # Klappständer: U-Bügel 16 × 6 mm, Gelenk oben hinten, Gummikante unten
        hy, hz = KS_HINGE
        bm = bmesh.new()
        for sx_ in (-1, 1): box_bm(bm, sx_ * 220.0 - 8.0, sx_ * 220.0 + 8.0, 8.0, 14.0, 10.0, hz - 2.0)
        box_bm(bm, -228.0, 228.0, 8.0, 14.0, 10.0, 24.0)
        KS = empty(name + "_Staender", (0, hy * MM, hz * MM), MB)
        mk(name + "_Staender_Buegel", bm, M["staender"], KS)
        bm = bmesh.new()
        for sx_ in (-1, 1): prism_bm(bm, circle(4.2, 24), sx_ * 220.0 - 8.0, sx_ * 220.0 + 8.0, 'X', (0, hy, hz))
        mk(name + "_Staender_Gelenk", bm, M["staender"], KS, smooth_=True)
        bm = bmesh.new(); box_bm(bm, -200.0, 200.0, 8.6, 13.4, 9.0, 10.0); mk(name + "_Staender_Gummi", bm, M["gummi"], KS)
        bm = bmesh.new()
        for sx_ in (-1, 1): box_bm(bm, sx_ * 220.0 - 13.0, sx_ * 220.0 - 8.4, 7.0, 15.0, hz - 7.0, hz + 7.0); box_bm(bm, sx_ * 220.0 + 8.4, sx_ * 220.0 + 13.0, 7.0, 15.0, hz - 7.0, hz + 7.0)
        mk(name + "_Gelenkboecke", bm, [M["facette"]], MB)
        MB.location = (0, -MON_PIV[0] * MM, -MON_PIV[1] * MM)
        R["depth"] = depth; R["sz"] = sz
        MON[name] = (MB, KS)
        return R

    # ---------- Schnitt: Kontaktklappe im Dock und Fußleiste des Slab (Makro, mm) ----------
    def build_section(name):
        R = root(name); ZT = 16.0
        bm = bmesh.new()
        box_bm(bm, -42, 42, 0, 22, 1.0, 5.6)
        for x0, x1 in ((-42, -30.5), (30.5, 42)): box_bm(bm, x0, x1, 0, 22, 5.6, 9.4)
        box_bm(bm, -30.5, 30.5, 9.0, 22, 5.6, 9.4)
        for x0, x1 in ((-42, -26.3), (26.3, 42)): box_bm(bm, x0, x1, 0, 22, 9.4, ZT)
        box_bm(bm, -26.3, 26.3, 4.8, 22, 9.4, ZT)
        mk(name + "_Gehaeuse", bm, M["graphit"], R)
        bm = bmesh.new()
        box_bm(bm, -42, 42, -0.02, 0.0, 1.0, 5.6)
        for x0, x1 in ((-42, -30.5), (30.5, 42)): box_bm(bm, x0, x1, -0.02, 0.0, 5.6, 9.4)
        for x0, x1 in ((-42, -26.3), (26.3, 42)): box_bm(bm, x0, x1, -0.02, 0.0, 9.4, ZT)
        mk(name + "_Schnitt", bm, M["schnitt"], R)
        bm = bmesh.new(); box_bm(bm, -42, 42, 0, 22, 0.0, 1.0); mk(name + "_Gummifuss", bm, M["gummi"], R)
        bm = bmesh.new(); box_bm(bm, -30, 30, 0.0, 9.0, 5.6, 7.2); mk(name + "_Platine", bm, M["pcb"], R)
        bm = bmesh.new(); box_bm(bm, -30, 30, -0.02, 0.0, 5.6, 7.2); mk(name + "_Platine_Schnitt", bm, M["chip"], R)
        bm = bmesh.new()
        for i in range(12):
            x = (i - 5.5) * 2.2; disc_on(bm, x, 1.3, 7.2, 9.2, 0.55, 16); disc_on(bm, x, 1.3, 9.2, 9.45, 0.72, 16)
        mk(name + "_Huelsen", bm, M["gold"], R)
        PL = empty(name + "_Stoessel", (0, 0, 0), R)
        bm = bmesh.new()
        for i in range(12):
            x = (i - 5.5) * 2.2; disc_on(bm, x, 1.3, 9.0, 11.85, 0.32, 14); disc_on(bm, x, 1.3, 11.85, 12.05, 0.27, 14); disc_on(bm, x, 1.3, 12.05, 12.2, 0.17, 12)
        mk(name + "_Stoessel_Gold", bm, M["gold"], PL)
        PT = empty(name + "_Klappe", (0, 0, 0), R)
        bm = bmesh.new(); loft_bm(bm, [([(-26.0, 0.0), (26.0, 0.0), (26.0, 4.5), (-26.0, 4.5)], ZT - 1.0), ([(-26.0, 0.0), (26.0, 0.0), (26.0, 4.5), (-26.0, 4.5)], ZT - 0.27),
                                      ([(-25.75, 0.0), (25.75, 0.0), (25.75, 4.25), (-25.75, 4.25)], ZT - 0.02)])
        plate_o = mk(name + "_Klappe_Platte", bm, M["graphit"], PT)
        c = bmesh.new()
        for i in range(12): disc_on(c, (i - 5.5) * 2.2, 1.3, ZT - 2.0, ZT + 1.0, 0.42, 14)
        boolean(plate_o, c)
        bm = bmesh.new(); box_bm(bm, -26.0, 26.0, -0.02, 0.0, ZT - 1.0, ZT - 0.02); mk(name + "_Klappe_Schnitt", bm, M["schnitt_k"], PT)
        bm = bmesh.new()
        for sx in (-22.5, 22.5):
            for k_ in range(13):
                zz = k_ * 0.6; frame_bm(bm, circle(1.5, 16, sx, 2.6), circle(1.18, 16, sx, 2.6), zz, zz + 0.24)
            box_bm(bm, sx - 0.2, sx + 0.2, 1.0, 1.35, 0.0, 7.8)
        SP_ = mk(name + "_Federn", bm, M["feder"], R); SP_.location.z = 7.2 * MM
        FT = empty(name + "_Fuss", (0, 0, 0), R)
        bm = bmesh.new(); box_bm(bm, -26.0, 26.0, 0.0, 4.5, 0.4, 5.0); mk(name + "_Fuss_Leiste", bm, M["graphit"], FT)
        bm = bmesh.new(); box_bm(bm, -25.8, 25.8, 0.0, 4.3, 0.0, 0.4); mk(name + "_Fuss_Gummi", bm, M["gummi2"], FT)
        bm = bmesh.new()
        for i in range(12): x = (i - 5.5) * 2.2; box_bm(bm, x - 0.3, x + 0.3, 0.9, 1.7, -0.02, 0.0)
        mk(name + "_Fuss_Pads", bm, M["gold"], FT)
        bm = bmesh.new(); box_bm(bm, -12, -4, 0.0, 3.2, 1.2, 4.2); box_bm(bm, 4, 12, 0.0, 3.2, 1.2, 4.2); mk(name + "_Fuss_Magnete", bm, M["magnet"], FT)
        bm = bmesh.new(); box_bm(bm, -42, 42, 0.0, 22, 5.0, 6.0); box_bm(bm, -42, 42, 0.0, 22, 6.0, 9.0); mk(name + "_Slab_Boden", bm, M["graphit"], FT)
        bm = bmesh.new(); box_bm(bm, -26.0, 26.0, -0.02, 0.0, 0.4, 5.0); box_bm(bm, -42.0, 42.0, -0.02, 0.0, 5.0, 9.0); mk(name + "_Slab_Schnitt", bm, M["schnitt_s"], FT)
        return R, PL, PT, FT, SP_

    t0 = time.time()
    log("Bauteile V12 bereit, Ständerwinkel %.1f° bei %.0f° Neigung" % (KS_OPEN, MON_TILT))

    # ================= Sets bauen und platzieren (x in Metern je Szene) =================
    SET = {"A": 0.0, "B": 6.0, "C": 12.0, "D": 18.0, "E": 24.0, "F": 30.0, "G": 36.0, "H": 42.0, "I": 50.0, "J": 62.0, "K": 78.0}
    def put(o, sx, x=0.0, y=0.0, z=0.0, rot=(0, 0, 0)):
        o.location = (sx + x * MM, y * MM, z * MM); o.rotation_euler = rot
    OBJ = bpy.data.objects
    SLAB_ROT = (math.radians(-90), math.radians(180), 0)
    TILT = (-math.radians(MON_TILT), 0, 0)
    # A: Dock + Slab
    A_d = build_dock("A_Dock", pressed=True); A_s = build_slab("A_Slab"); put(A_d, SET["A"]); put(A_s, SET["A"], z=16.6)
    # B: Slab allein (Drehteller)
    B_s = build_slab("B_Slab"); put(B_s, SET["B"], z=5.0)
    # C: Akku tauschen (Deckel ab)
    C_s = build_slab("C_Slab", inside=True); put(C_s, SET["C"], z=5.0)
    C_p2 = build_pack("C_Pack2"); attach(C_p2, C_s, (168.0, -28.0, -5.0), (0, 0, math.radians(14)))
    # D: Explosionsansicht
    D_s = build_slab("D_Slab", inside=True); put(D_s, SET["D"], z=5.0)
    # E: Schnitt
    E_r, E_pl, E_pt, E_ft, E_sp = build_section("E_Schnitt"); put(E_r, SET["E"])
    # F: Dock + Slab + Mini
    F_d = build_dock("F_Dock"); F_s = build_slab("F_Slab"); F_m = build_mini("F_Mini"); put(F_d, SET["F"])
    # G: GPU-Dock offen + Slab
    G_g, G_tg, G_hg = build_gdock("G_GDock", open_=True); G_s = build_slab("G_Slab"); put(G_g, SET["G"])
    # H: Slab Max offen
    H_x, H_tg, H_hg = build_max("H_Max", open_=True); put(H_x, SET["H"], z=5.0)
    # I: Display normal und flach mit Klappständer
    I_m = build_monitor("I_Mon"); I_ms = build_monitor("I_MonS", slim=True)
    I_s = build_slab("I_Slab"); I_ss = build_slab("I_SlabS", slim=True)
    put(I_m, SET["I"], x=-340.0); put(I_ms, SET["I"], x=340.0)
    attach(I_s, MON["I_Mon"][0], (0, I_m["depth"] + 0.6, I_m["sz"]), SLAB_ROT); attach(I_ss, MON["I_MonS"][0], (0, I_ms["depth"] + 0.6, I_ms["sz"]), SLAB_ROT)
    log("Sets A–I gebaut (%.0f s)" % (time.time() - t0))
    # J: alle Geräte normal und flach als Paare (vorn bündig bei y = -95 mm)
    J_GROUPS = []
    def jpair(tag, w, d, mk_n, mk_s): J_GROUPS.append((tag, w, d, mk_n, mk_s))
    def j_slab(n, slim): return [(build_slab(n, slim=slim), 5.0)]
    def j_dock(n, slim):
        d_ = build_dock(n, slim=slim, pressed=True); s_ = build_slab(n + "_S", slim=slim); return [(d_, 0.0), (s_, d_["H"] + 0.6)]
    def j_mini(n, slim): return [(build_mini(n, slim=slim), 5.0)]
    def j_max(n, slim): return [(build_max(n, slim=slim)[0], 5.0)]
    def j_gd(n, slim):
        g_ = build_gdock(n, slim=slim, pressed=True)[0]; s_ = build_slab(n + "_S", slim=slim); return [(g_, 0.0), (s_, g_["H"] + 0.6)]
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
    K_m = build_monitor("K_Mon", pressed=True); K_ms = build_slab("K_SlabMon"); put(K_m, SET["K"], x=-50.0, y=150.0, rot=TILT)
    MON["K_Mon"][1].rotation_euler.x = math.radians(KS_OPEN); attach(K_ms, MON["K_Mon"][0], (0, K_m["depth"] + 0.6, K_m["sz"]), SLAB_ROT)
    K_d = build_dock("K_Dock", pressed=True); K_s = build_slab("K_Slab", top_pressed=True); K_mi = build_mini("K_Mini")
    put(K_d, SET["K"], x=-440.0, y=-150.0); put(K_s, SET["K"], x=-440.0, y=-150.0, z=16.6); put(K_mi, SET["K"], x=-479.0, y=-150.0, z=42.8)
    K_g = build_gdock("K_GDock", pressed=True)[0]; K_gs = build_slab("K_SlabG"); put(K_g, SET["K"], x=340.0, y=-120.0); put(K_gs, SET["K"], x=340.0, y=-120.0, z=78.6)
    K_x = build_max("K_Max")[0]; put(K_x, SET["K"], x=-50.0, y=-215.0, z=5.0)
    K_p1 = build_pack("K_Pack1"); K_p2 = build_pack("K_Pack2", slim=True)
    put(K_p1, SET["K"], x=-235.0, y=-335.0, rot=(0, 0, math.radians(-18))); put(K_p2, SET["K"], x=-150.0, y=-345.0, rot=(0, 0, math.radians(12)))
    # Geräte, deren Lage erst die Animation setzt, schon jetzt in ihr Set schieben (für die Zuordnung je Szene)
    put(F_s, SET["F"], z=106.6); put(F_m, SET["F"], x=-39.0, z=172.8); put(G_s, SET["G"], z=600.0)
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

    # ================= Studio: helle, warmgraue Hohlkehle =================
    me = bpy.data.meshes.new("Studioboden"); bm = bmesh.new()
    prof = [(-12.0, 0.0), (2.5, 0.0)] + [(2.5 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5) for a in range(6, 91, 6)] + [(4.0, 6.0)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-8.0, 95.0)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("Studioboden", me); sc.collection.objects.link(cyc)
    for p in me.polygons: p.use_smooth = True
    fm = mat("Studioboden", (0.085, 0.084, 0.082), rough=0.70, spec=0.10); me.materials.append(fm)
    try:   # Boden und Hohlkehle werden nach hinten (|y|) weich dunkler: kein harter Horizont
        nt_ = fm.node_tree; bb_ = nt_.nodes["Principled BSDF"]
        geo = nt_.nodes.new("ShaderNodeNewGeometry"); sp_ = nt_.nodes.new("ShaderNodeSeparateXYZ"); ab = nt_.nodes.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'
        mr_ = nt_.nodes.new("ShaderNodeMapRange"); mr_.interpolation_type = 'SMOOTHERSTEP'
        mr_.inputs["From Min"].default_value = 0.7; mr_.inputs["From Max"].default_value = 2.7; mr_.inputs["To Min"].default_value = 1.0; mr_.inputs["To Max"].default_value = 0.22
        mul = nt_.nodes.new("ShaderNodeVectorMath"); mul.operation = 'SCALE'; mul.inputs[0].default_value = (0.085, 0.084, 0.082)
        nt_.links.new(geo.outputs["Position"], sp_.inputs[0]); nt_.links.new(sp_.outputs["Y"], ab.inputs[0]); nt_.links.new(ab.outputs[0], mr_.inputs["Value"])
        nt_.links.new(mr_.outputs["Result"], mul.inputs["Scale"]); nt_.links.new(mul.outputs["Vector"], bb_.inputs["Base Color"])
    except Exception as e: log("Bodenverlauf: " + repr(e))
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = 0.10
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = bpy.data.images.load(hdr); nt.links.new(tex.outputs[0], bg.inputs[0])
        # Kamera sieht statt der HDRI-Lampen einen ruhigen dunklen Grund; Licht und Spiegelungen kommen weiter aus der HDRI
        lp = nt.nodes.new("ShaderNodeLightPath"); bg2 = nt.nodes.new("ShaderNodeBackground"); bg2.inputs[0].default_value = (0.016, 0.016, 0.017, 1); bg2.inputs[1].default_value = 1.0
        mx = nt.nodes.new("ShaderNodeMixShader"); outw = nt.nodes["World Output"]
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], outw.inputs["Surface"])
    except Exception as e:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1); log("HDRI fehlt: " + repr(e))
    RIG = empty("Lichtrig"); ORIG = empty("Lichtziel", (0, 0, 0.03), RIG)
    LIGHTS = []
    def area(name, rel, size, power, shape='SQUARE', size_y=None):
        d = bpy.data.lights.new(name, 'AREA'); d.shape = shape; d.size = size; d.energy = power
        if size_y: d.size_y = size_y
        for k_, v_ in (("use_shadow_jitter", True), ("shadow_jitter_overblur", 10.0)):
            try: setattr(d, k_, v_)
            except Exception: pass
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.parent = RIG; o.location = rel
        c = o.constraints.new('TRACK_TO'); c.target = ORIG; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        LIGHTS.append((d, power)); return o
    area("Licht_Haupt", (0.45, -0.65, 0.75), 0.7, 9.0)
    area("Licht_Oben", (0.0, -0.05, 1.05), 1.4, 4.2, 'RECTANGLE', 0.6)
    area("Licht_Kante_hinten", (0.0, 0.85, 0.45), 1.8, 11.0, 'RECTANGLE', 0.35)
    area("Licht_Kante_links", (-0.85, 0.25, 0.28), 0.9, 8.0, 'RECTANGLE', 0.22)
    area("Licht_Kante_rechts", (0.85, 0.3, 0.28), 0.9, 7.0, 'RECTANGLE', 0.22)
    area("Licht_Fuell", (-0.7, -0.5, 0.35), 0.9, 2.6)

    # ================= Animation =================
    def key(obj, p, frame, value): setattr(obj, p, value); obj.keyframe_insert(p, frame=frame)
    CONST = []
    def key_const(obj, p, frame, value): setattr(obj, p, value); obj.keyframe_insert(p, frame=frame); CONST.append((obj, p, frame))
    def V(sx, x, y, z): return (sx + x, y, z)
    def cover_keys(prefix, f0, f1, travel=COVER_TRAVEL, axis=2):
        for ce in COVERS[prefix]:
            for f, d_ in ((f0, 0.0), (f1, -travel * MM)):
                loc = list(ce.location); loc[axis] = d_; key(ce, "location", f, tuple(loc))
    SHOTS = [("A", 1, 150), ("B", 151, 360), ("C", 361, 630), ("D", 631, 870), ("E", 871, 1050), ("F", 1051, 1230),
             ("G", 1231, 1470), ("H", 1471, 1650), ("I", 1651, 1950), ("J", 1951, 2250), ("K", 2251, 2550)]
    sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]; sc.render.fps = 30
    RIGS = {"A": 1.0, "B": 1.0, "C": 1.2, "D": 1.3, "E": 0.6, "F": 1.0, "G": 1.4, "H": 1.2, "I": 2.4, "J": 2.8, "K": 2.4}
    for k_, a, b in SHOTS:
        s_ = RIGS[k_]
        key_const(RIG, "location", a, (SET[k_], 0, 0)); key_const(RIG, "scale", a, (s_, s_, s_))
        for d, pw in LIGHTS:
            key_const(d, "energy", a, pw * s_ * s_)
            spec_ = {"I": {"Licht_Haupt": 0.25, "Licht_Oben": 0.5}, "K": {"Licht_Haupt": 0.5}}.get(k_, {}).get(d.name, 1.0)   # weniger Lampenspiegelung im Displayglas
            try: key_const(d, "specular_factor", a, spec_)
            except Exception: pass
    # B: Slab dreht sich (Front, rechte Seite mit Auslass, Rückseite)
    key(B_s, "rotation_euler", 151, (0, 0, math.radians(30))); key(B_s, "rotation_euler", 360, (0, 0, math.radians(-150)))
    # C: Deckel ab, alter Pack raus, neuer Pack rein, Deckel drauf
    CP = PARTS["C_Slab"]; C_lg = CP["LG"]; C_p1 = CP["pack"]; P1 = tuple(C_p1.location); P1r = (0, 0, 0)
    for f, v in ((361, (0, 0, 0)), (382, (0, 0, 0)), (414, (0, 0, 0.050)), (440, (0, 0.085, 0.072)), (572, (0, 0.085, 0.072)), (598, (0, 0, 0.050)), (618, (0, 0, 0))):
        key(C_lg, "location", f, v)
    # alter Pack: an der Lasche anheben, hoch über dem Slab nach links, dann senkrecht auf den Tisch (kein Durchdringen)
    for f, loc, rot in ((361, P1, P1r), (446, P1, P1r), (462, (P1[0], P1[1] + 0.004, P1[2] + 0.024), (math.radians(-6), 0, 0)),
                        (484, (P1[0] - 0.155, P1[1] - 0.018, P1[2] + 0.030), (0, 0, math.radians(20))), (506, (P1[0] - 0.155, P1[1] - 0.018, -0.005), (0, 0, math.radians(20)))):
        key(C_p1, "location", f, loc); key(C_p1, "rotation_euler", f, rot)
    # neuer Pack: erst senkrecht hoch, dann über die Wanne, dann hinein
    Q0 = tuple(C_p2.location); Q0r = tuple(C_p2.rotation_euler)
    for f, loc, rot in ((361, Q0, Q0r), (500, Q0, Q0r), (514, (Q0[0], Q0[1], P1[2] + 0.036), (0, 0, math.radians(8))),
                        (532, (P1[0] + 0.020, P1[1] + 0.004, P1[2] + 0.036), (math.radians(-6), 0, 0)),
                        (550, (P1[0], P1[1] + 0.004, P1[2] + 0.018), (math.radians(-4), 0, 0)), (566, P1, P1r)):
        key(C_p2, "location", f, loc); key(C_p2, "rotation_euler", f, rot)
    # D: Explosionsansicht (Boden, Lüfter, Platine, Pack, Kühler, Deckel)
    DP = PARTS["D_Slab"]
    EXP = [("BG", -34.0, 652, 690), ("Luefter", -16.0, 660, 698), ("pack", 34.0, 664, 704), ("Kuehlung", 62.0, 668, 712), ("LG", 105.0, 672, 718)]
    for k_, dz, f0, f1 in EXP:
        ob = DP[k_]; base = tuple(ob.location)
        key(ob, "location", 631, base); key(ob, "location", f0, base); key(ob, "location", f1, (base[0], base[1], base[2] + dz * MM))
    D_LIFT = 45.0     # der ganze Slab schwebt hoch, damit der Boden über dem Tisch bleibt
    for f, z in ((631, 5.0), (646, 5.0), (690, D_LIFT)): key(D_s, "location", f, (SET["D"], 0, z * MM))
    # E: Fuß senkt sich, Klappe gibt 4,4 mm nach, erst unten treten die Stifte durch
    for f, fz in ((871, 70.0), (900, 70.0), (952, 16.0), (958, 16.0), (998, 11.6), (1050, 11.6)): key(E_ft, "location", f, (0, 0, fz * MM))
    for f, pz in ((871, 0.0), (958, 0.0), (998, -4.4)): key(E_pt, "location", f, (0, 0, pz * MM))
    for f, sl in ((871, 7.8), (958, 7.8), (998, 3.4)): key(E_sp, "scale", f, (1, 1, sl / 7.8))
    for f, qz in ((871, 0.0), (990, 0.0), (998, -0.4)): key(E_pl, "location", f, (0, 0, qz * MM))
    # F: Slab ins Dock (Klappen gehen mit), dann Mini obendrauf
    for f, z in ((1051, 16.6 + 90), (1068, 16.6 + 90), (1106, 16.6 + 7), (1120, 16.6), (1230, 16.6)): key(F_s, "location", f, V(SET["F"], 0, 0, z * MM))
    cover_keys("F_Dock", 1111, 1120)
    for f, z in ((1051, 42.8 + 260), (1132, 42.8 + 260), (1176, 42.8 + 6), (1188, 42.8), (1230, 42.8)): key(F_m, "location", f, V(SET["F"], -0.039, 0, z * MM))
    cover_keys("F_Slab_oben", 1184, 1188, travel=0.8)
    # G: GPU-Dock öffnen, schließen, Slab legt sich auf
    for f, v in ((1231, (0, 0, 0)), (1248, (0, 0, 0)), (1292, (0, 0.20, 0.13)), (1358, (0, 0.20, 0.13)), (1400, (0, 0, 0))): key(G_tg, "location", f, v)
    for f, v in ((1231, (0, 0, 0)), (1256, (0, 0, 0)), (1298, (0, 0.07, 0.085)), (1352, (0, 0.07, 0.085)), (1396, (0, 0, 0))): key(G_hg, "location", f, v)
    key_const(G_s, "location", 1231, V(SET["G"], 0, 0, 0.6)); key(G_s, "location", 1400, V(SET["G"], 0, 0, (78.6 + 130) * MM))
    key(G_s, "location", 1438, V(SET["G"], 0, 0, (78.6 + 6) * MM)); key(G_s, "location", 1450, V(SET["G"], 0, 0, 78.6 * MM))
    cover_keys("G_GDock", 1443, 1450)
    # H: Slab Max öffnen
    for f, v in ((1471, (0, 0, 0)), (1492, (0, 0, 0)), (1536, (0, 0, 0.085)), (1650, (0, 0, 0.088))): key(H_tg, "location", f, v)
    for f, v in ((1471, (0, 0, 0)), (1502, (0, 0, 0)), (1544, (0, 0, 0.042)), (1650, (0, 0, 0.044))): key(H_hg, "location", f, v)
    # I: Ständer klappt aus, Display neigt sich zurück, Slab dockt hinten an, Bildschirm an
    for mon_, slab_ in ((I_m, I_s), (I_ms, I_ss)):
        MB_, KS_ = MON[mon_.name]
        for f, a_ in ((1651, 0.0), (1682, 0.0), (1722, KS_OPEN)): key(KS_, "rotation_euler", f, (math.radians(a_), 0, 0))
        for f, a_ in ((1651, 0.0), (1722, 0.0), (1764, -MON_TILT)): key(mon_, "rotation_euler", f, (math.radians(a_), 0, 0))
        y0_ = (mon_["depth"] + 0.6) * MM; z0_ = mon_["sz"] * MM
        for f, dy_, dz_ in ((1651, 0.060, 0.560), (1768, 0.060, 0.560), (1800, 0.060, 0.0), (1814, 0.012, 0.0), (1824, 0.0, 0.0)): key(slab_, "location", f, (0, y0_ + dy_, z0_ + dz_))
        cover_keys(mon_.name, 1817, 1824, axis=1)
    for k_ in ("I_Mon_Bild", "I_MonS_Bild"):
        b_ = LEDS[k_].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for f, v in ((1651, 0.0), (1868, 0.0), (1900, 2.0)): b_.default_value = v; b_.keyframe_insert("default_value", frame=f)
    LEDS["K_Mon_Bild"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0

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
    camera("A", 65, 5.6, [(1, (-0.34, -0.50, 0.070), (0.0, 0.0, 0.020)), (150, (0.24, -0.54, 0.105), (0.01, 0.0, 0.022))])
    camera("B", 70, 5.6, [(151, (0.02, -0.62, 0.15), (0.0, 0.0, 0.011)), (360, (0.0, -0.60, 0.16), (0.0, 0.0, 0.011))])
    camera("C", 40, 8.0, [(361, (0.12, -0.50, 0.40), (-0.02, 0.02, 0.030)), (630, (0.03, -0.47, 0.42), (-0.02, 0.02, 0.032))])
    camera("D", 45, 0, [(631, (0.36, -0.44, 0.20), (0.0, 0.0, 0.030)), (718, (0.42, -0.50, 0.30), (0.005, 0.0, 0.095)), (870, (0.43, -0.51, 0.31), (0.005, 0.0, 0.096))])
    camera("E", 85, 11.0, [(871, (0.030, -0.115, 0.055), (0.0, 0.003, 0.016)), (935, (0.030, -0.140, 0.036), (0.0, 0.003, 0.013)), (1050, (0.045, -0.132, 0.040), (0.0, 0.004, 0.013))])
    camera("F", 50, 6.3, [(1051, (-0.40, -0.50, 0.26), (-0.01, 0.0, 0.05)), (1230, (-0.34, -0.43, 0.22), (-0.01, 0.0, 0.045))])
    camera("G", 45, 8.0, [(1231, (0.46, -0.56, 0.52), (0.0, 0.0, 0.05)), (1315, (0.26, -0.40, 0.66), (0.0, 0.0, 0.04)), (1370, (0.28, -0.42, 0.64), (0.0, 0.0, 0.045)), (1470, (0.46, -0.56, 0.38), (0.0, 0.0, 0.07))])
    camera("H", 48, 8.0, [(1471, (-0.46, -0.52, 0.34), (0.0, 0.0, 0.05)), (1650, (-0.38, -0.45, 0.30), (0.0, 0.0, 0.06))])
    camera("I", 40, 0, [(1651, (-1.05, 1.10, 0.42), (-0.25, 0.05, 0.16)), (1765, (-0.80, 1.25, 0.50), (-0.20, 0.10, 0.17)),
                        (1835, (1.30, 0.20, 0.45), (0.0, 0.05, 0.17)), (1950, (0.10, -1.62, 0.42), (0.0, 0.0, 0.17))])
    camera("J", 50, 0, [(1951, (0.0, -1.85, 0.95), (0.0, 0.07, 0.03)), (2100, (0.0, -1.80, 0.92), (0.0, 0.07, 0.03))])
    camera("J2", 50, 0, [(2101, (-0.80, -0.64, 0.30), (-0.55, 0.06, 0.03)), (2250, (0.80, -0.64, 0.33), (0.55, 0.06, 0.05))], sx=SET["J"])
    camera("K", 40, 0, [(2251, (-0.06, -1.40, 0.42), (-0.06, 0.0, 0.12)), (2400, (0.06, -1.42, 0.47), (-0.04, 0.0, 0.125)), (2550, (0.16, -1.52, 0.53), (-0.02, 0.0, 0.13))])
    for k_, a, b in SHOTS:
        m_ = sc.timeline_markers.new("Szene_" + k_, frame=a); m_.camera = CAMS[k_]
    m_ = sc.timeline_markers.new("Szene_J2", frame=2101); m_.camera = CAMS["J2"]
    sc.camera = CAMS["A"]
    CAMOBJ = set(CAMS.values()) | {OBJ["Ziel_" + k_] for k_ in CAMS}
    for ob in list(bpy.data.objects) + list(bpy.data.lights) + list(bpy.data.materials):
        ad = getattr(ob, "animation_data", None)
        if ob.__class__.__name__ == "Material": ad = ob.node_tree.animation_data if ob.node_tree else None
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                for kp in c_.keyframe_points:
                    if ob in CAMOBJ: kp.interpolation = 'BEZIER'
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
    try: r.filter_size = 1.25
    except Exception: pass
    ee = sc.eevee
    for k_, v in (("taa_render_samples", SAMPLES), ("use_raytracing", True), ("ray_tracing_method", 'SCREEN'), ("use_shadows", True),
                  ("shadow_ray_count", 3), ("shadow_step_count", 12), ("use_fast_gi", True), ("fast_gi_method", 'GLOBAL_ILLUMINATION'),
                  ("fast_gi_resolution", '2'), ("fast_gi_step_count", 8)):
        try: setattr(ee, k_, v)
        except Exception as e: log(f"eevee.{k_}: {e!r}")
    try:
        ee.ray_tracing_options.resolution_scale = '1'; ee.ray_tracing_options.trace_max_roughness = 0.5
    except Exception as e: log(f"raytracing: {e!r}")
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = 0.25
    # Beschriftungspunkte: J (stehende Kamera) und D (Explosionsansicht, Kamera steht ab 718)
    from bpy_extras.object_utils import world_to_camera_view
    LAB = {"J": [], "D": []}
    sc.frame_set(2000); sc.camera = CAMS["J"]; bpy.context.view_layer.update()
    for tag, slim, cx, yf, wdt in J_SPOTS:
        u = world_to_camera_view(sc, CAMS["J"], Vector((SET["J"] + cx * MM, yf * MM, 0)))
        LAB["J"].append({"tag": tag, "slim": slim, "x": u.x, "y": 1 - u.y})
    sc.frame_set(780); sc.camera = CAMS["D"]; bpy.context.view_layer.update()
    DOFF = {k_: dz for k_, dz, f0, f1 in EXP}
    D_ANCH = [("deckel", 72.0, -30.0, 22.0, "LG"), ("kuehler", 80.0, 20.0, 18.5, "Kuehlung"), ("vc", -62.0, -6.0, 20.4, "Kuehlung"),
              ("pack", 2.5, -22.0, 19.4, "pack"), ("caps", 42.2, -20.0, 19.7, None), ("platine", -64.0, -30.0, 17.0, None),
              ("luefter", 80.0, -40.0, 10.5, "Luefter"), ("boden", 30.0, -55.0, 1.0, "BG")]
    for key_, x_, y_, z_, g_ in D_ANCH:
        zz = D_LIFT + z_ + (DOFF[g_] if g_ else 0.0)
        u = world_to_camera_view(sc, CAMS["D"], Vector((SET["D"] + x_ * MM, y_ * MM, zz * MM)))
        LAB["D"].append({"key": key_, "x": u.x, "y": 1 - u.y})
    json.dump(LAB, open(os.path.join(OUT, "v12_labels.json"), "w"), indent=1)
    if SAVE: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Slab_V12_Film.blend")); log("blend gespeichert")
    if MODE == "stills":
        r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
        for f in [int(x) for x in EXTRA.split(",")]:
            sc.frame_set(f)
            for k_, a, b in SHOTS:
                if a <= f <= b: sc.camera = CAMS["J2" if (k_ == "J" and f > 2100) else k_]; show_only(k_)
            r.filepath = os.path.join(OUT, f"v12_{f:04d}.png"); t1 = time.time()
            bpy.ops.render.render(write_still=True); log(f"Standbild {f}: {time.time() - t1:.1f} s")
    elif MODE == "anim":
        ONLY = EXTRA.split(",") if EXTRA else None
        r.image_settings.file_format = 'FFMPEG'
        ff = r.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'PERC_LOSSLESS'; ff.ffmpeg_preset = 'GOOD'; ff.gopsize = 30; ff.audio_codec = 'NONE'
        for k_, a, b in SHOTS:
            if ONLY and k_ not in ONLY: continue
            if os.path.exists(os.path.join(OUT, f"v12_{k_}.mp4")) and "neu" not in sys.argv: log(f"Szene {k_} schon da"); continue
            sc.frame_start, sc.frame_end = a, b; sc.camera = CAMS[k_]; show_only(k_)   # J2 übernimmt per Marker ab 2101
            for fn in os.listdir(OUT):
                if fn.startswith(f"v12_{k_}_") and fn.endswith(".mp4"): os.remove(os.path.join(OUT, fn))
            r.filepath = os.path.join(OUT, f"v12_{k_}_")
            t1 = time.time(); bpy.ops.render.render(animation=True)
            made = [fn for fn in os.listdir(OUT) if fn.startswith(f"v12_{k_}_") and fn.endswith(".mp4")]
            if made: os.replace(os.path.join(OUT, made[0]), os.path.join(OUT, f"v12_{k_}.mp4")); log(f"Szene {k_}: {b - a + 1} Bilder in {time.time() - t1:.0f} s")
            else: log(f"Szene {k_}: keine Datei")
except Exception:
    log("FEHLER\n" + traceback.format_exc())
log("Ende"); LOG.close()
