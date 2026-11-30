# Blender 4.4: Slab V9 – Übersicht aller Versionen (Standard, flach, Innenansichten) als Standbilder mit Beschriftungspunkten
# Aufruf: blender.exe -b --factory-startup -P slab_v9_lineup.py -- <Slab_V7.glb> <Ausgabeordner> [reihe_standard,reihe_flach,innen] [Prozent] [save]
# Erzeugt aus slab_v9_family.py (Materialien, Helfer, Dock, V100) – Gehäuse hier mit Parametern für die flachen Versionen.
import bpy, bmesh, sys, os, math, time, traceback, json
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = argv[0], argv[1]
ONLY = argv[2].split(",") if len(argv) > 2 and argv[2] not in ("", "-") else None
PCT = int(argv[3]) if len(argv) > 3 else 100
SAVE = len(argv) > 4 and argv[4] == "save"
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "lineup_log.txt"), "a", encoding="utf-8")
def log(m): LOG.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOG.flush()
W, H = 2560, 1440
MM = 0.001
try:
    log("Blender " + bpy.app.version_string + " | Reihe")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Slab V9 Reihe"
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
    bpy.ops.import_scene.gltf(filepath=GLB)
    imp = [o for o in sc.objects if o.type == 'MESH']
    KEEP = ("Platine", "Kuehlung", "Luefter", "Kabel_Luefter", "Akku")
    inner, akku = [], []
    for o in imp:
        g = o.name.split("__")[0]
        if g in KEEP: o["gruppe"] = g; (akku if g == "Akku" else inner).append(o)
        else: bpy.data.objects.remove(o, do_unlink=True)
    log("Innenleben: %d Teile, Akku: %d Teile" % (len(inner), len(akku)))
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

    def dock_body(prefix, parent, z_top, hollow_from=None, split=None, sock=2.0, cham=3.0):
        DW, DD, DR = 246.0, 166.0, 28.0
        bm = bmesh.new(); prism_bm(bm, rround(DW - 14, DD - 14, DR - 7, 10), 0.0, sock); mk(prefix + "_Sockel", bm, M["gummi"], parent)
        parts = []
        zs = [(sock, z_top)] if not split else [(sock, split), (split + 0.8, z_top)]
        for idx, (za, zb) in enumerate(zs):
            last = idx == len(zs) - 1
            rings = [(rround(DW, DD, DR, 10), za), (rround(DW, DD, DR, 10), zb - (cham if last else 0.0))]
            if last: rings.append((rround(DW - 2 * cham, DD - 2 * cham, DR - cham, 10), zb))
            bm = bmesh.new(); faces = loft_bm(bm, rings); nside = len(rings[0][0])
            if last:
                for i in range(nside, 2 * nside): faces[i].material_index = 1
            ob = mk(prefix + ("_Oberteil" if (split and last) else "_Korpus"), bm, [M["graphit"], M["facette"]], parent)
            parts.append(ob)
        if split:
            bm = bmesh.new(); frame_bm(bm, rround(DW - 1.4, DD - 1.4, DR - 0.7, 10), rround(238, 158, 24, 10), split, split + 0.8); mk(prefix + "_Fuge", bm, M["fuge"], parent)
        return parts
    def tray(prefix, top_obj, parent, z_top, elink=False, depth=7.5):
        floor = z_top - depth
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
    def front_light(prefix, parent, z_top, length=96.0, cham=3.0):
        y = -83.0 + cham / 2; z = z_top - cham / 2; rs = min(1.0, cham / 3.0) * (0.75 if cham < 3 else 1.0)
        bm = bmesh.new(); box_bm(bm, -length / 2, length / 2, -0.35, 0.35, -0.12, 0.12); o = mk(prefix + "_Lichtlinie", bm, led_mat(prefix), parent)
        o.location = (0, y * MM, z * MM); o.rotation_euler = (math.radians(45), 0, 0)
        bm = bmesh.new(); prism_bm(bm, circle(3.4 * rs, 28), -0.12, 0.05); o2 = mk(prefix + "_Abhebetaste", bm, M["glas"], parent)
        o2.location = (88 * MM, y * MM, z * MM); o2.rotation_euler = (math.radians(45), 0, 0)
        bm = bmesh.new(); frame_bm(bm, circle(3.8 * rs, 28), circle(3.45 * rs, 28), -0.1, 0.06); o3 = mk(prefix + "_Abhebering", bm, LEDS.setdefault(prefix + "_taste", M["licht"].copy()), parent)
        o3.location = (88 * MM, y * MM, z * MM); o3.rotation_euler = (math.radians(45), 0, 0)
        LEDS[prefix + "_taste"].name = "V9_Licht_" + prefix + "_taste"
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
    # ================= Produkte für die Übersicht (alle am Ursprung gebaut, danach verschoben) =================
    from mathutils import Matrix
    SW, SD, SK = 206.0, 125.0, 3.5
    FRONT = [("rund", -87.0, 6.4, 6.4, 0), ("usbc", -76.0, 9.0, 3.4, 1.6), ("rund", -64.0, 6.2, 6.2, 0), ("usba", -49.0, 13.2, 5.8, 0.5)]
    REAR = [("usba", -79.7, 13.2, 5.8, 0.5), ("usba", -63.95, 13.2, 5.8, 0.5), ("usba", -48.2, 13.2, 5.8, 0.5), ("usbc", -30.0, 9.0, 3.4, 1.6),
            ("hdmi", 3.0, 15.4, 6.2, 0.8), ("rj45", 24.0, 16.4, 13.8, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]
    REAR_SLIM = REAR[:5] + [("rj45", 24.0, 16.4, 8.4, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]   # RJ45 mit Klappe (8,4 mm statt 13,8 mm)
    ITEMS = {}
    def root(name):
        r_ = empty(name); ITEMS[name] = r_; return r_
    def set_led(prefix, v):
        m = LEDS.get(prefix)
        if m: m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v
    def lichtlinie(prefix, parent, half=17.0):
        bm = bmesh.new(); prism_bm(bm, [(-half, -0.4), (half, -0.4), (half, 0.4), (-half, 0.4)], -SD / 2 + 0.55, -SD / 2 + 0.85, 'Y', (0, 0, 2.5))
        mk(prefix + "_Lichtlinie", bm, led_mat(prefix), parent)
    def clone_inner(parent, with_akku):
        bpy.context.view_layer.update()
        for o in inner + (akku if with_akku else []):
            c_ = o.copy(); sc.collection.objects.link(c_); c_.hide_render = False
            c_.parent = parent; c_.matrix_parent_inverse = Matrix.Identity(4); c_.matrix_world = o.matrix_world.copy()

    def build_slab(name, slim=False, open_=False, with_akku=False, logo="SLAB"):
        R = root(name); LG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        z_top = 18.0 if slim else 22.0; zc = 4 + (z_top - 4) * 0.4944; vh = 8.0 if slim else 11.0
        rear = REAR_SLIM if slim else REAR
        plate(name + "_Bodenplatte", SW, SD, SK, R); band(name + "_Fuge", SW, SD, SK, 1.0, 4.0, R); lichtlinie(name, R)
        L = lid(name + "_Deckel", SW, SD, SK, 4.0, z_top, 1.6 if slim else 2.0, LG, hollow_to=z_top - 1.2)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, rear, SD / 2, 3.0, zc)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        boolean(L, c)
        port_inserts(name + "_vorn", FRONT, -SD / 2, 1, zc, LG); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, LG)
        bm = bmesh.new(); prism_bm(bm, circle(2.75, 28), -SD / 2 + 0.25, -SD / 2 + 2.2, 'Y', (-87.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], LG)
        bm = bmesh.new(); frame_bm(bm, circle(3.15, 28), circle(2.85, 28), -SD / 2 + 0.3, -SD / 2 + 1.0, 'Y', (-87.0, 0, zc)); mk(name + "_Tastenring", bm, LEDS[name], LG)
        bm = bmesh.new()
        for i in range(24): box_bm(bm, SW / 2 - 4.5, SW / 2 - 3.2, -47 + i * 4.0 - 0.15, -47 + i * 4.0 + 0.15, zc - vh / 2 - 0.2, zc + vh / 2 + 0.4)
        mk(name + "_Lamellen_sichtbar", bm, M["kupfer"], LG if open_ else R)
        link_bar(name + "_SlabLink", -68.0, 54.0, LG, top=True, ztop=z_top); power_disc_top(name, -89.0, -53.5, z_top, LG)
        text(logo, 0.0065, (0.062, -0.038, z_top * MM + 0.00002), M["gravur"], LG, spacing=1.5)
        foot_round(name + "_vl", -89.0, -53.5, R, power=True); foot_round(name + "_vr", 55.0, -53.5, R)
        link_bar(name + "_SlabLink", -68.0, 54.0, R); link_bar(name + "_ELink", 68.0, 54.0, R, rows=15, pitch=1.3)
        if open_:
            clone_inner(R, with_akku)
            for o in LG.children_recursive: o.hide_render = True
        set_led(name, 2.5)
        return R

    def build_mini(name, Hm):
        R = root(name); MW = 128.0; zc = 4 + (Hm - 4) * 0.385
        plate(name + "_Bodenplatte", MW, SD, SK, R); band(name + "_Fuge", MW, SD, SK, 1.0, 4.0, R)
        ml = lid(name + "_Deckel", MW, SD, SK, 4.0, Hm, 2.0 if Hm > 28 else 1.6, R)
        MFRONT = [("rund", -50.0, 6.4, 6.4, 0), ("usbc", -38.0, 9.0, 3.4, 1.6)]
        MREAR = [("hdmi", -40.0, 15.4, 6.2, 0.8), ("usba", -20.0, 13.2, 5.8, 0.5), ("usbc", -2.0, 9.0, 3.4, 1.6), ("rj45", 18.0, 16.4, 13.8 if Hm > 28 else 8.4, 0.6)]
        c = bmesh.new(); port_cuts(c, MFRONT, -SD / 2, 3.0, zc); port_cuts(c, MREAR, SD / 2, 3.0, zc)
        for i in range(13): prism_bm(c, rround(2.0, 70.0, 1.0, 3, 6 + i * 4.2, 4.0), Hm - 0.8, Hm + 1)
        boolean(ml, c)
        port_inserts(name + "_vorn", MFRONT, -SD / 2, 1, zc, R); port_inserts(name + "_hinten", MREAR, SD / 2, -1, zc, R)
        bm = bmesh.new()
        for i in range(13): box_bm(bm, 6 + i * 4.2 - 0.95, 6 + i * 4.2 + 0.95, -31, 39, Hm - 1.4, Hm - 0.75)
        mk(name + "_Gitter_Grund", bm, M["port"], R)
        lichtlinie(name, R, 9.0)
        foot_round(name + "_vl", -50.0, -53.5, R, power=True); foot_round(name + "_vr", 50.0, -53.5, R); foot_round(name + "_hr", 50.0, 54.0, R)
        link_bar(name + "_SlabLink", -29.0, 54.0, R)
        text("MINI", 0.0055, (0.032, -0.040, Hm * MM + 0.00002), M["gravur"], R, spacing=1.6)
        set_led(name, 3.0)
        return R

    def build_max(name, Hx, slim=False, open_=False):
        R = root(name); TG = empty(name + "_Deckelgruppe", (0, 0, 0), R); HG = empty(name + "_Kuehlergruppe", (0, 0, 0), R)
        zb = 18.0 if slim else 22.0; zc = 4 + (zb - 4) * 0.4944; vh = 8.0 if slim else 11.0; rear = REAR_SLIM if slim else REAR
        plate(name + "_Bodenplatte", SW, SD, SK, R); band(name + "_Fuge", SW, SD, SK, 1.0, 4.0, R); lichtlinie(name, R)
        low = lid(name + "_Unterteil", SW, SD, SK, 4.0, zb, 0.0, R, open_top=True)
        c = bmesh.new(); prism_bm(c, rcham(SW - 3.0, SD - 3.0, SK - 0.88), 3.8, zb + 0.5); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, rear, SD / 2, 3.0, zc)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        boolean(low, c)
        port_inserts(name + "_vorn", FRONT, -SD / 2, 1, zc, R); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, R)
        bm = bmesh.new(); prism_bm(bm, circle(2.75, 28), -SD / 2 + 0.25, -SD / 2 + 2.2, 'Y', (-87.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], R)
        bm = bmesh.new(); frame_bm(bm, circle(3.15, 28), circle(2.85, 28), -SD / 2 + 0.3, -SD / 2 + 1.0, 'Y', (-87.0, 0, zc)); mk(name + "_Tastenring", bm, LEDS[name], R)
        band(name + "_Mittelfuge", SW, SD, SK, zb, zb + 2.5, R)
        zt = zb + 2.5; hh = Hx - zt
        top = lid(name + "_Oberteil", SW, SD, SK, zt, Hx, 2.0, TG, hollow_to=Hx - 1.2)
        c = bmesh.new(); gh = hh * 0.6; zg = zt + hh * 0.49
        for i in range(40):
            x = -87.75 + i * 4.5
            prism_bm(c, rround(1.8, gh, 0.9, 3), -SD / 2 - 3, -SD / 2 + 3, 'Y', (x, 0, zg)); prism_bm(c, rround(1.8, gh, 0.9, 3), SD / 2 - 3, SD / 2 + 3, 'Y', (x, 0, zg))
        boolean(top, c)
        bm = bmesh.new()   # dunkler Grund hinter dem Gitter (geschlossenes Gerät)
        box_bm(bm, -92, 92, -SD / 2 + 2.2, -SD / 2 + 2.6, zg - gh / 2 - 1, zg + gh / 2 + 1); box_bm(bm, -92, 92, SD / 2 - 2.6, SD / 2 - 2.2, zg - gh / 2 - 1, zg + gh / 2 + 1)
        mk(name + "_Gitter_Grund", bm, M["port"], TG)
        link_bar(name + "_SlabLink", -68.0, 54.0, TG, top=True, ztop=Hx); power_disc_top(name, -89.0, -53.5, Hx, TG)
        text("SLAB MAX", 0.0062, (0.05, -0.036, Hx * MM + 0.00002), M["gravur"], TG, spacing=1.5)
        foot_round(name + "_vl", -89.0, -53.5, R, power=True); foot_round(name + "_vr", 55.0, -53.5, R)
        link_bar(name + "_SlabLink", -68.0, 54.0, R); link_bar(name + "_ELink", 68.0, 54.0, R, rows=15, pitch=1.3)
        bm = bmesh.new(); box_bm(bm, -101, 101, -60, 60, zt, zt + 0.8); mk(name + "_Zwischenboden", bm, M["netzteil"], R)
        if open_:
            v100(name, R, zt + 0.8, hh - 22.0, HG, carrier=(184, 104), fans=3, fan_size=38.0, fan_y=-47.0, fin_y=(-36, 56), fan_z=zt + 21.8)
            for o in TG.children_recursive: o.hide_render = True
        set_led(name, 3.0)
        return R

    def build_gdock(name, Hg, split, tray_d, open_=False):
        R = root(name); TG = empty(name + "_Deckelgruppe", (0, 0, 0), R); HG = empty(name + "_Kuehlergruppe", (0, 0, 0), R)
        tub, cover = dock_body(name, R, Hg, split=split)
        cover.parent = TG; cover.matrix_parent_inverse = Matrix.Identity(4)
        c = bmesh.new(); prism_bm(c, rround(238, 158, 24, 10), 4.0, split + 1.0); boolean(tub, c)
        c = bmesh.new(); prism_bm(c, rround(238, 158, 24, 10), split - 1.0, Hg - tray_d - 2.0); boolean(cover, c)
        GPORTS = [("usbc", -60.0, 9.0, 3.4, 1.6), ("usbc", -46.0, 9.0, 3.4, 1.6), ("hdmi", -26.0, 15.4, 6.2, 0.8)]
        zi = min(21.0, split - 11.0)
        for part, zlist in ((tub, [z for z in range(12, int(split) - 7, 5)]), (cover, [z for z in range(int(split) + 7, int(Hg) - 13, 5)])):
            c = bmesh.new()
            for zz in zlist:
                prism_bm(c, rround(196, 2.4, 1.2, 3), -88, -78, 'Y', (0, 0, zz))
                prism_bm(c, rround(115, 2.4, 1.2, 3), 78, 88, 'Y', (47.5, 0, zz))
            if part is tub:
                prism_bm(c, rround(27, 20, 2, 4), 78, 88, 'Y', (-88, 0, zi)); port_cuts(c, GPORTS, 83.0, 4.0, 8.0)
            boolean(part, c)
        port_inserts(name + "_hinten", GPORTS, 83.0, -1, 8.0, R)
        bm = bmesh.new(); prism_bm(bm, rround(26.6, 18.6, 2, 4), 80.0, 81.0, 'Y', (-88, 0, zi)); box_bm(bm, -95, -81, 80.5, 81.2, zi - 5, zi + 5); mk(name + "_Netzbuchse", bm, M["port"], R)
        for part_, za, zb_ in ((R, 8.0, split - 0.5), (TG, split + 1.5, Hg - 12.0)):   # dunkler Grund hinter den Gittern
            bm = bmesh.new()
            for y0, y1, x0, x1 in ((-79.5, -79.0, -99, 99), (79.0, 79.5, -11, 106)): box_bm(bm, x0, x1, y0, y1, za, zb_)
            mk(name + ("_Gitter_Grund_unten" if part_ is R else "_Gitter_Grund_oben"), bm, M["port"], part_)
        tray(name, cover, TG, Hg, elink=True, depth=tray_d); front_light(name, TG, Hg)
        text("GPU", 0.006, (0.096, -0.0832, (Hg - 8) * MM), M["gravur"], TG, spacing=1.6, rot=(math.radians(90), 0, 0))
        if open_:
            v100(name, R, 5.0, 33.0, HG, carrier=(190, 96), fans=3, fan_size=60.0, fan_y=-66.0, fin_y=(-48, 44), fan_z=36.0)
            bm = bmesh.new(); box_bm(bm, -105, 105, 46, 79, 5.0, 45.0); mk(name + "_Netzteil_500W", bm, M["netzteil"], R)
            for o in TG.children_recursive + HG.children_recursive: o.hide_render = True
        set_led(name, 3.0); set_led(name + "_taste", 1.5)
        return R

    def build_dock(name, Hd, tray_d, slim=False):
        R = root(name)
        dk = dock_body(name, R, Hd, sock=1.0 if slim else 2.0, cham=2.0 if slim else 3.0)[0]
        if slim:
            ports, zc = [("usbc", -88.0, 9.0, 3.4, 1.6), ("usbc", -60.0, 9.0, 3.4, 1.6), ("usbc", -46.0, 9.0, 3.4, 1.6), ("usbc", -32.0, 9.0, 3.4, 1.6)], 3.6
        else:
            ports, zc = [("usbc", -88.0, 9.0, 3.4, 1.6), ("rund", -72.0, 7.0, 7.0, 0), ("usbc", -50.0, 9.0, 3.4, 1.6), ("usbc", -36.0, 9.0, 3.4, 1.6),
                         ("hdmi", -16.0, 15.4, 6.2, 0.8), ("usba", 70.0, 13.2, 5.8, 0.5), ("usba", 88.0, 13.2, 5.8, 0.5)], 5.6
        c = bmesh.new(); port_cuts(c, ports, 83.0, 4.0, zc); boolean(dk, c)
        port_inserts(name + "_hinten", ports, 83.0, -1, zc, R)
        tray(name, dk, R, Hd, depth=tray_d); front_light(name, R, Hd, cham=2.0 if slim else 3.0)
        text("SLAB DOCK", 0.0042, (-0.085, -0.0735, Hd * MM + 0.00002), M["gravur"], R, spacing=1.7)
        set_led(name, 6.0); set_led(name + "_taste", 2.0)
        return R

    t0 = time.time()
    # Standard
    build_mini("S_Mini", 32.0); build_slab("S_Slab"); build_dock("S_Dock", 12.0, 7.5); build_slab("S_Slab_D")
    build_max("S_Max", 70.0); build_gdock("S_GDock", 76.0, 40.0, 7.5); build_slab("S_Slab_G")
    log("Reihe Standard gebaut (%.0f s)" % (time.time() - t0))
    # Flach
    build_mini("F_Mini", 25.0); build_slab("F_Slab", slim=True); build_dock("F_Dock", 8.0, 4.5, slim=True); build_slab("F_Slab_D", slim=True)
    build_max("F_Max", 56.0, slim=True); build_gdock("F_GDock", 58.0, 30.0, 4.5); build_slab("F_Slab_G", slim=True)
    log("Reihe flach gebaut (%.0f s)" % (time.time() - t0))
    # Innen
    build_slab("C_Slab_Akku", open_=True, with_akku=True); build_slab("C_Slab_ohne", open_=True)
    build_max("C_Max", 70.0, open_=True); build_gdock("C_GDock", 76.0, 40.0, 7.5, open_=True)
    log("Innenansichten gebaut (%.0f s)" % (time.time() - t0))
    for o in inner + akku: o.hide_render = True; o.hide_viewport = True

    # ---------------- Studio ----------------
    me = bpy.data.meshes.new("Hohlkehle"); bm = bmesh.new()
    prof = [(-9.0, 0.0), (2.0, 0.0)] + [(2.0 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5) for a in range(6, 91, 6)] + [(3.5, 5.0)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-10.0, 10.0)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("Hohlkehle", me); sc.collection.objects.link(cyc)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat("Studioboden", (0.014, 0.0145, 0.016), rough=0.5, spec=0.3))
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = 0.07
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = bpy.data.images.load(hdr); nt.links.new(tex.outputs[0], bg.inputs[0])
    except Exception as e:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1); log("HDRI fehlt: " + repr(e))
    ORIG = empty("Lichtziel", (0, 0, 0.03))
    LIGHTS = []
    def area(name, rel, size, power, shape='SQUARE', size_y=None):
        d = bpy.data.lights.new(name, 'AREA'); d.shape = shape
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
        c = o.constraints.new('TRACK_TO'); c.target = ORIG; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        LIGHTS.append((o, rel, size, size_y, power)); return o
    area("Licht_Haupt", (0.5, -0.6, 0.7), 0.6, 24 * 0.55)
    area("Licht_Oben", (0.0, -0.1, 1.0), 1.4, 28 * 0.22, 'RECTANGLE', 0.5)
    area("Licht_Kante_hinten", (0.0, 0.8, 0.45), 1.8, 20 * 0.9, 'RECTANGLE', 0.35)
    area("Licht_Kante_links", (-0.8, 0.2, 0.3), 0.9, 12 * 0.8, 'RECTANGLE', 0.2)
    area("Licht_Kante_rechts", (0.8, 0.25, 0.3), 0.9, 10 * 0.8, 'RECTANGLE', 0.2)
    area("Licht_Fuell", (-0.7, -0.4, 0.35), 0.8, 5 * 0.5)
    def rig(s, cx=0.0, k=1.0):
        ORIG.location = (cx, 0, 0.03)
        for o, rel, size, size_y, power in LIGHTS:
            o.location = (cx + rel[0] * s, rel[1] * s, rel[2] * s); o.data.size = size * s
            if size_y: o.data.size_y = size_y * s
            o.data.energy = power * s * s * k

    # ---------------- Kamera ----------------
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    cdat = bpy.data.cameras.new("Kamera"); cdat.sensor_width = 36; cdat.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new("Kamera", cdat); sc.collection.objects.link(cam); sc.camera = cam
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, PCT
    def look(loc, tgt):
        cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    def mesh_objs(names):
        return [o for n in names for o in ITEMS[n].children_recursive if o.type in ('MESH', 'FONT') and not o.hide_render]
    def pts_of(names):
        bpy.context.view_layer.update()
        return [o.matrix_world @ Vector(v) for o in mesh_objs(names) for v in o.bound_box]
    def uvs(pts):
        bpy.context.view_layer.update(); return [world_to_camera_view(sc, cam, p) for p in pts]
    def fit(names, el, az, lens, fill, vcenter):
        cdat.lens = lens; cdat.shift_x = cdat.shift_y = 0.0
        P = pts_of(names)
        T = Vector(((min(p.x for p in P) + max(p.x for p in P)) / 2, (min(p.y for p in P) + max(p.y for p in P)) / 2, 0.03))
        el, az = math.radians(el), math.radians(az); dirv = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        dist = 3.0
        for _ in range(8):
            look(T + dirv * dist, T); U = uvs(P)
            dist *= (max(u.x for u in U) - min(u.x for u in U)) / fill
        look(T + dirv * dist, T); U = uvs(P)
        cdat.shift_x = ((max(u.x for u in U) + min(u.x for u in U)) / 2 - 0.5)
        cdat.shift_y = -(vcenter - (max(u.y for u in U) + min(u.y for u in U)) / 2) * (H / W)
        return T, dist
    def show(names):
        for n, rt in ITEMS.items():
            for o in rt.children_recursive:
                if "base_hide" not in o: o["base_hide"] = bool(o.hide_render)
                o.hide_render = bool(o["base_hide"]) or n not in names
    def place(n, x, y, z):
        ITEMS[n].location = (x * MM, y * MM, z * MM)
    def row(groups, gap):
        """groups: [(Liste Namen, Breite, Tiefe, [z je Name])], vorn bündig bei y = -83 mm"""
        total = sum(g[1] for g in groups) + gap * (len(groups) - 1); x = -total / 2; out = []
        for names, wdt, dpt, zs in groups:
            cx = x + wdt / 2
            for n, z in zip(names, zs): place(n, cx, -83.0 + dpt / 2, z)
            out.append((names[0], cx, -83.0, wdt)); x += wdt + gap
        return out
    def anchors(spots):
        res = []
        for key, cx, yf, wdt in spots:
            pts = [Vector((cx * MM, yf * MM, 0)), Vector(((cx - wdt / 2) * MM, yf * MM, 0)), Vector(((cx + wdt / 2) * MM, yf * MM, 0))]
            U = uvs(pts)
            res.append({"key": key, "x": U[0].x * W, "y": (1 - U[0].y) * H, "xl": U[1].x * W, "xr": U[2].x * W})
        return res

    # ---------------- Render ----------------
    for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: r.engine = e; break
        except Exception: pass
    ee = sc.eevee
    for k, v in (("taa_render_samples", 64), ("use_raytracing", True), ("ray_tracing_method", 'SCREEN'), ("use_shadows", True),
                 ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", True)):
        try: setattr(ee, k, v)
        except Exception as e: log(f"eevee.{k}: {e!r}")
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = 0.15
    r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
    LAB = {}
    S_ROW = [(["S_Mini"], 128, 125, [5]), (["S_Slab"], 206, 125, [5]), (["S_Dock", "S_Slab_D"], 246, 166, [0, 9.5]),
             (["S_Max"], 206, 125, [5]), (["S_GDock", "S_Slab_G"], 246, 166, [0, 73.5])]
    F_ROW = [(["F_Mini"], 128, 125, [5]), (["F_Slab"], 206, 125, [5]), (["F_Dock", "F_Slab_D"], 246, 166, [0, 8.5]),
             (["F_Max"], 206, 125, [5]), (["F_GDock", "F_Slab_G"], 246, 166, [0, 58.5])]
    C_ROW = [(["C_Slab_Akku"], 206, 125, [5]), (["C_Slab_ohne"], 206, 125, [5]), (["C_Max"], 206, 125, [5]), (["C_GDock"], 246, 166, [0])]
    jobs = []
    sp_s = row(S_ROW, 85); sp_f = row(F_ROW, 85); sp_c = row(C_ROW, 95)
    # Standard und flach mit derselben Kamera, damit die Höhen direkt vergleichbar sind
    S_NAMES = [n for g in S_ROW for n in g[0]]; F_NAMES = [n for g in F_ROW for n in g[0]]; C_NAMES = [n for g in C_ROW for n in g[0]]
    for key, names, spots, cam_from in (("reihe_standard", S_NAMES, sp_s, "S"), ("reihe_flach", F_NAMES, sp_f, "S"), ("innen", C_NAMES, sp_c, "C")):
        if ONLY and key not in ONLY: continue
        if cam_from == "S": show(S_NAMES); fit(S_NAMES, 20.0, 7.0, 100.0, 0.92, 0.62)
        else: show(C_NAMES); fit(C_NAMES, 44.0, 6.0, 85.0, 0.92, 0.62)
        show(names); rig(2.6)
        LAB[key] = anchors(spots)
        r.filepath = os.path.join(OUT, f"lineup_{key}.png"); t1 = time.time()
        bpy.ops.render.render(write_still=True); log(f"{key}: {time.time() - t1:.1f} s")
        json.dump(LAB, open(os.path.join(OUT, "lineup_labels.json"), "w"), indent=1)
    if SAVE: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Slab_V9_Reihe.blend"))
except Exception:
    log("FEHLER\n" + traceback.format_exc())
log("Ende"); LOG.close()
