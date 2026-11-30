# -*- coding: utf-8 -*-
# Blender 4.4: SlabBoard V17 – Master Showcase Film in 1440p (2560 x 1440 @ 30 fps)
# Baut auf tools V12-Designsprache auf (MJF PA12 schwarz gestrahlt, dampfgeglaettete Fasen,
# schwarze Platinen, warme Studiobuehne mit Hohlkehle, AgX Color Management) und zeigt alle V17-Highlights:
# - Szene A: Intro – Slab V17 auf neuem 4L-SlabDock V17 mit SlabLink-V17-Top-Fenster
# - Szene B: Slab V17 Compute Node (206 x 125 x 22 mm, Ryzen 7 PRO 8700GE, OCuLink 4.0 x4, USB4 40G)
# - Szene C: Vereinfachter interner Failsafe V17 (OHNE Supercaps / LTC3350: feste 3S1P-LiPo SlabBatt_3S + TI BQ25792)
# - Szene D: Slab V17 Explosionsansicht (mit exakt getrackten 3D->2D Callout-Punkten in v17_labels.json)
# - Szene E: SlabLink V17 (Samtec SEARAY 80p USB4 40G P2P + 48V/18A mPOWER) – Makro & direktes Slab-auf-Slab-Stapeln
# - Szene F: Kompaktes Dual-V100-SXM2-Chip-Dock (215x195x68 mm, 2,85 L) & Single-V100-SXM2-Chip-Dock (185x125x60 mm)
# - Szene G: Explosionsansicht Dual-V100-SXM2-Chip-Dock (7 Ebenen: Wanne+Ruthex, 6L-Carrier-PCB, 2x V100 SXM2,
#            2x Kupfer-Server-Kuehler, Venturi-Shroud, 120-mm-Noctua-Luefter, Deckel – mit 3D->2D Callouts!)
# - Szene H: Slab Display 27" 4K (Klappstaender, Slab dockt hinten an) + Dual-V100-SXM2 KI-/Render-Cluster
# - Szene K: Komplette Slab-V17-Familie (mit gestapelten Slabs, SXM2-Docks, Display, Mini & Max) fuer die V17-Preistafel
#
# Aufruf:
#   blender.exe -b --factory-startup -P blender/v17/slab_v17_film.py -- <Slab_V7.glb> <Ausgabeordner> <stills|anim|blend> <Frames_oder_Szenen> <Prozent> <Samples> [save] [neu]

import bpy, bmesh, sys, os, math, time, traceback, json
from mathutils import Matrix, Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = argv[0], argv[1], argv[2]
EXTRA = argv[3] if len(argv) > 3 and argv[3] != "-" else ""
PCT = int(argv[4]) if len(argv) > 4 else 100
SAMPLES = int(argv[5]) if len(argv) > 5 else 24
SAVE = "save" in argv[6:]
WALL = os.path.join(os.path.dirname(os.path.abspath(GLB)), "slab_v12_bildschirm.jpg")

os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "v17_log.txt"), "a", encoding="utf-8")
def log(m):
    msg = time.strftime("%H:%M:%S ") + str(m)
    print(msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()

MM = 0.001

try:
    t0 = time.time()
    log(f"Blender {bpy.app.version_string} | V17 {MODE} {EXTRA} | {PCT}% | {SAMPLES} spp")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "Slab V17"
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.length_unit = 'MILLIMETERS'

    # Innenleben aus Slab_V7.glb importieren (Platine, Kuehlung, Luefter)
    bpy.ops.import_scene.gltf(filepath=GLB)
    imp = [o for o in sc.objects if o.type == 'MESH']
    KEEP = ("Platine", "Kuehlung", "Luefter")
    inner = []
    for o in imp:
        g = o.name.split("__")[0]
        if g in KEEP:
            o["gruppe"] = g
            inner.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    log(f"Innenleben aus GLB geladen: {len(inner)} Teile")

    # ---------------- Materialien (V12/V17 Designsprache) ----------------
    def mat(name, color, metal=0.0, rough=0.5, emis=None, spec=None, grain=0.0, coat=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if spec is not None and "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = spec
        if coat and "Coat Weight" in b.inputs:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Coat Roughness"].default_value = 0.25
        if emis:
            b.inputs["Emission Color"].default_value = (*emis, 1.0)
            b.inputs["Emission Strength"].default_value = 0.0
        if grain:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nz = nt.nodes.new("ShaderNodeTexNoise")
            bp = nt.nodes.new("ShaderNodeBump")
            nz.inputs["Scale"].default_value = 5200.0
            nz.inputs["Detail"].default_value = 3.0
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            bp.inputs["Strength"].default_value = grain
            bp.inputs["Distance"].default_value = 0.00004
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = max(0.05, rough - 0.06)
            mr.inputs["To Max"].default_value = min(0.95, rough + 0.06)
            nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
        return m

    M = {
        "graphit":  mat("V17_PA12_MJF", (0.0155, 0.0157, 0.0172), rough=0.55, grain=0.48, spec=0.40),
        "facette":  mat("V17_PA12_Fase", (0.022, 0.023, 0.025), rough=0.26, spec=0.52),
        "shroud":   mat("V17_PA12_Shroud", (0.026, 0.027, 0.030), rough=0.52, grain=0.30, spec=0.38),
        "fuge":     mat("V17_Fuge", (0.005, 0.005, 0.006), rough=0.55),
        "glas":     mat("V17_Schwarzglas", (0.003, 0.003, 0.004), rough=0.10, spec=0.45),
        "gold":     mat("V17_ENIG_Gold", (1.0, 0.77, 0.35), metal=1.0, rough=0.22),
        "messing":  mat("V17_Ruthex_Messing", (0.95, 0.72, 0.26), metal=1.0, rough=0.24),
        "magnet":   mat("V17_Magnet", (0.55, 0.56, 0.58), metal=1.0, rough=0.30),
        "gummi":    mat("V17_Gummi", (0.010, 0.010, 0.011), rough=0.88),
        "gummi2":   mat("V17_Gummi_Satin", (0.012, 0.012, 0.013), rough=0.72, spec=0.35),
        "gravur":   mat("V17_Gravur", (0.20, 0.205, 0.22), metal=0.3, rough=0.65),
        "port":     mat("V17_Buchse", (0.004, 0.004, 0.005), rough=0.70),
        "stahl":    mat("V17_Stahl", (0.62, 0.63, 0.65), metal=1.0, rough=0.28),
        "pcb":      mat("V17_Platine_Schwarz", (0.003, 0.0035, 0.004), rough=0.44, spec=0.24, coat=0.05),
        "sxm":      mat("V17_SXM2_Substrat", (0.005, 0.011, 0.008), rough=0.38, spec=0.28, coat=0.08),
        "silizium": mat("V17_GV100_Die", (0.12, 0.14, 0.18), metal=0.82, rough=0.12),
        "hbm":      mat("V17_HBM2", (0.05, 0.05, 0.058), metal=0.45, rough=0.26),
        "substrat": mat("V17_Interposer", (0.035, 0.030, 0.022), rough=0.44),
        "kupfer":   mat("V17_Kupfer", (0.95, 0.54, 0.36), metal=1.0, rough=0.24),
        "alu":      mat("V17_Alu", (0.72, 0.73, 0.75), metal=1.0, rough=0.32),
        "elko_blau":mat("V17_Polymer_Elko", (0.08, 0.28, 0.68), metal=0.25, rough=0.30),
        "xt90":     mat("V17_XT90_Gelb", (0.90, 0.62, 0.04), rough=0.38),
        "beige":    mat("V17_MEGArray_LCP", (0.55, 0.50, 0.42), rough=0.55),
        "chip":     mat("V17_IC_Chip", (0.018, 0.018, 0.020), rough=0.42),
        "searay":   mat("V17_Samtec_SEARAY", (0.015, 0.015, 0.017), rough=0.36),
        "nb":       mat("Noctua_Rahmen", (0.56, 0.45, 0.34), rough=0.60),
        "nbr":      mat("Noctua_Fluegel", (0.20, 0.105, 0.065), rough=0.48),
        "lipo":     mat("V17_LiPo_Pouch", (0.026, 0.028, 0.032), metal=0.22, rough=0.38),
        "etikett":  mat("V17_Etikett", (0.048, 0.050, 0.055), rough=0.75),
        "schrift":  mat("V17_Schrift", (0.66, 0.68, 0.72), rough=0.55),
        "kapton":   mat("V17_Kapton_Gold", (0.85, 0.48, 0.05), rough=0.30),
        "dichtung": mat("V17_Dichtung", (0.020, 0.020, 0.022), rough=0.92),
        "staender": mat("V17_Staender_Alu_Schwarz", (0.022, 0.022, 0.024), metal=0.85, rough=0.35),
        "silk":     mat("V17_Silkscreen_Weiss", (0.82, 0.84, 0.86), rough=0.50),
    }
    LEDS = {}

    # ---------------- Geometrie-Helfer (mm) ----------------
    def rcham(w, d, k, cx=0.0, cy=0.0):
        hw, hd = w / 2.0, d / 2.0
        k = max(0.05, min(k, hw - 0.01, hd - 0.01))
        p = [(-hw + k, -hd), (hw - k, -hd), (hw, -hd + k), (hw, hd - k),
             (hw - k, hd), (-hw + k, hd), (-hw, hd - k), (-hw, -hd + k)]
        return [(x + cx, y + cy) for x, y in p]

    def rround(w, d, r, n=8, cx=0.0, cy=0.0):
        hw, hd = w / 2.0, d / 2.0
        r = max(0.05, min(r, hw - 0.01, hd - 0.01))
        p = []
        for qx, qy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)):
            for i in range(n + 1):
                a = math.radians(a0 + 90.0 * i / n)
                p.append((qx + r * math.cos(a) + cx, qy + r * math.sin(a) + cy))
        return p

    def circle(r, n=32, cx=0.0, cy=0.0):
        return [(cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]

    def stadium(l, w, n=10, cx=0.0, cy=0.0):
        return rround(l, w, w / 2.0 - 0.001, n, cx, cy)

    def to3(axis, u, v, a, c=(0.0, 0.0, 0.0)):
        if axis == 'Z': return ((c[0] + u) * MM, (c[1] + v) * MM, a * MM)
        if axis == 'Y': return ((c[0] + u) * MM, a * MM, (c[2] + v) * MM)
        return (a * MM, (c[1] + u) * MM, (c[2] + v) * MM)

    def loft_bm(bm, rings, axis='Z', c=(0.0, 0.0, 0.0), caps=(True, True)):
        vs = [[bm.verts.new(to3(axis, u, v, a, c)) for (u, v) in pts] for pts, a in rings]
        n = len(rings[0][0])
        faces = []
        for A, B in zip(vs, vs[1:]):
            for i in range(n):
                j = (i + 1) % n
                faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
        if caps[0]: faces.append(bm.faces.new(list(reversed(vs[0]))))
        if caps[1]: faces.append(bm.faces.new(vs[-1]))
        return faces

    def prism_bm(bm, pts, a0, a1, axis='Z', c=(0.0, 0.0, 0.0)):
        return loft_bm(bm, [(pts, a0), (pts, a1)], axis, c)

    def box_bm(bm, x0, x1, y0, y1, z0, z1):
        return prism_bm(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

    def disc_on(bm, cx, cy, z0, z1, r, n=24):
        return prism_bm(bm, circle(r, n, cx, cy), z0, z1)

    def frame_bm(bm, outer, inner, a0, a1, axis='Z', c=(0.0, 0.0, 0.0)):
        O0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in outer]
        O1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in outer]
        I0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in inner]
        I1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in inner]
        n = len(outer)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((O0[i], O0[j], O1[j], O1[i]))
            bm.faces.new((I0[j], I0[i], I1[i], I1[j]))
            bm.faces.new((O0[j], O0[i], I0[i], I0[j]))
            bm.faces.new((O1[i], O1[j], I1[j], I1[i]))

    def mk(name, bm, mats, parent=None, smooth_=False):
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        if smooth_:
            for p in me.polygons:
                p.use_smooth = (len(p.vertices) == 4)
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
            me.materials.append(m)
        if parent:
            ob.parent = parent
            ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob

    def boolean(target, cutter_bm, op='DIFFERENCE'):
        if len(cutter_bm.verts) == 0:
            cutter_bm.free()
            return
        cut = mk(target.name + "_cut", cutter_bm, M["graphit"])
        cut.matrix_world = target.matrix_world.copy()
        mo = target.modifiers.new("bool", 'BOOLEAN')
        mo.operation = op
        mo.object = cut
        mo.solver = 'EXACT'
        with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
            bpy.ops.object.modifier_apply(modifier=mo.name)
        bpy.data.objects.remove(cut, do_unlink=True)

    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = 'ARROWS'
        e.empty_display_size = 0.02
        sc.collection.objects.link(e)
        e.location = loc
        if parent:
            e.parent = parent
        bpy.context.view_layer.update()
        return e

    def text(body, size, loc, mat_, parent=None, spacing=1.0, rot=(0, 0, 0), extrude=0.00004):
        cu = bpy.data.curves.new("Text_" + body[:12], 'FONT')
        cu.body = body
        cu.size = size
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.space_character = spacing
        cu.extrude = extrude
        ob = bpy.data.objects.new("Text_" + body[:12], cu)
        sc.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rot
        if mat_:
            cu.materials.append(mat_)
        if parent:
            ob.parent = parent
            ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob

    def legend(prefix, items, face_y, zrow, parent, size=1.5, back=True):
        for txt_, x_ in items:
            text(txt_, size * MM, (x_ * MM, face_y * MM + (0.00003 if back else -0.00003), zrow * MM),
                 M["gravur"], parent, spacing=1.15,
                 rot=(math.radians(90), 0, math.radians(180) if back else 0))

    def lid(name, w, d, k, z0, z1, cham, parent, hollow_to=None):
        bm = bmesh.new()
        rings = [
            (rcham(w, d, k), z0),
            (rcham(w, d, k), z1 - cham),
            (rcham(w - 2 * cham, d - 2 * cham, max(0.3, k - cham * 0.586)), z1)
        ]
        faces = loft_bm(bm, rings)
        nside = len(rings[0][0])
        for f in faces: f.material_index = 0
        for i in range(nside):
            if i % 2 == 1: faces[i].material_index = 1
        for i in range(nside, 2 * nside):
            faces[i].material_index = 1
        ob = mk(name, bm, [M["graphit"], M["facette"]], parent)
        if hollow_to is not None:
            c = bmesh.new()
            prism_bm(c, rcham(w - 5.0, d - 5.0, max(0.3, k - 1.4)), z0 - 0.2, hollow_to)
            boolean(ob, c)
        return ob

    def band(name, w, d, k, z0, z1, parent, inset=0.7):
        bm = bmesh.new()
        prism_bm(bm, rcham(w - 2 * inset, d - 2 * inset, max(0.3, k - inset * 0.586)), z0, z1)
        return mk(name, bm, M["fuge"], parent)

    def plate(name, w, d, k, parent, z0=0.0, z1=1.4):
        bm = bmesh.new()
        loft_bm(bm, [(rcham(w - 1.2, d - 1.2, max(0.3, k - 0.25)), z0), (rcham(w, d, k), z1)])
        return mk(name, bm, M["graphit"], parent)

    def port_cuts(bm, spec, face_y, depth, zc):
        for kind, x, w_, h_, r_ in spec:
            shape = circle(w_ / 2, 28) if kind == "rund" else rround(w_, h_, r_, 4)
            prism_bm(bm, shape, face_y - depth, face_y + depth, 'Y', (x, 0, zc))

    def port_inserts(prefix, spec, face_y, inward, zc, parent):
        bm_d = bmesh.new()
        bm_s = bmesh.new()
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
        mk(prefix + "_Buchsen_Grund", bm_d, M["port"], parent)
        mk(prefix + "_Buchsen_Metall", bm_s, M["stahl"], parent)

    def add_fan_grill_cuts(bm, cx, cy, z0, z1, fan_size, hole_span, rings_count=4):
        r_max = fan_size * 0.46
        r_hub = fan_size * 0.17
        dr = (r_max - r_hub) / rings_count
        rib = 2.4
        for ri in range(rings_count):
            ra = r_hub + ri * dr + 1.0
            rb = r_hub + (ri + 1) * dr - 1.0
            if rb <= ra + 1.2: continue
            rmid = 0.5 * (ra + rb)
            n_seg = 4 if ri == 0 else 6
            for si in range(n_seg):
                a_step = 2.0 * math.pi / n_seg
                da = (rib / 2.0) / rmid
                a0 = si * a_step + da
                a1 = (si + 1) * a_step - da
                if a1 <= a0 + 0.08: continue
                steps = 7
                pts = []
                for k_ in range(steps + 1):
                    a = a0 + (a1 - a0) * k_ / steps
                    pts.append((cx + ra * math.cos(a), cy + ra * math.sin(a)))
                for k_ in range(steps, -1, -1):
                    a = a0 + (a1 - a0) * k_ / steps
                    pts.append((cx + rb * math.cos(a), cy + rb * math.sin(a)))
                prism_bm(bm, pts, z0, z1, 'Z')
        hs = hole_span / 2.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                disc_on(bm, cx + sx * hs, cy + sy * hs, z0, z1, 1.7, 20)

    # ---------- GLB Innenleben vorbereiten (Platinen schwarz, Noctua-Farben) ----------
    for o in inner:
        g = o.name.split("__")[-1]
        if o.name.startswith("Luefter__") and g in ("fan", "dark"): o.data.materials[0] = M["nb"]
        if o.name.startswith("Luefter__") and g == "blade": o.data.materials[0] = M["nbr"]
    for o in inner:
        for i_, ms in enumerate(o.material_slots):
            m_ = ms.material
            b_ = m_.node_tree.nodes.get("Principled BSDF") if (m_ and m_.use_nodes) else None
            if b_ is None: continue
            c_ = b_.inputs["Base Color"].default_value
            if c_[1] > c_[0] * 1.3 and c_[1] > c_[2] * 1.05 and c_[1] > 0.01:
                o.material_slots[i_].material = M["pcb"]

    ITEMS = {}; PARTS = {}; MON = {}
    def root(name):
        r_ = empty(name)
        ITEMS[name] = r_
        return r_

    def clone_inner(parent, name):
        bpy.context.view_layer.update()
        grp = {g: empty(name + "_" + g, (0, 0, 0), parent) for g in KEEP}
        for o in inner:
            c_ = o.copy()
            sc.collection.objects.link(c_)
            c_.hide_render = False
            c_.hide_viewport = False
            c_.parent = grp[o["gruppe"]]
            c_.matrix_parent_inverse = Matrix.Identity(4)
            c_.matrix_world = o.matrix_world.copy()
        return grp

    def attach(child, parent, loc_mm=(0, 0, 0), rot=(0, 0, 0)):
        child.parent = parent
        child.matrix_parent_inverse = Matrix.Identity(4)
        child.location = tuple(v * MM for v in loc_mm)
        child.rotation_euler = rot

    # ---------- Noctua-Luefter (vertikal entlang Y oder horizontal entlang Z) ----------
    def noctua_y(prefix, parent, cx, cy, cz, size, depth):
        out = rround(size, size, size * 0.09, 8)
        inn = [((size / 2 - size * 0.045) * math.cos(math.atan2(v, u)), (size / 2 - size * 0.045) * math.sin(math.atan2(v, u))) for u, v in out]
        bm = bmesh.new()
        frame_bm(bm, out, inn, cy - depth / 2, cy + depth / 2, 'Y', (cx, 0, cz))
        mk(prefix + "_Rahmen", bm, M["nb"], parent)
        bm = bmesh.new()
        prism_bm(bm, circle(size * 0.2, 24), cy - depth * 0.42, cy + depth * 0.42, 'Y', (cx, 0, cz))
        for b_ in range(9):
            a = 2 * math.pi * b_ / 9
            r0, r1 = size * 0.19, size * 0.45
            w0, w1 = size * 0.05, size * 0.15
            pts = [
                (math.cos(a) * r0 - math.sin(a) * w0, math.sin(a) * r0 + math.cos(a) * w0),
                (math.cos(a + 0.35) * r1 - math.sin(a + 0.35) * w1 * 0.4, math.sin(a + 0.35) * r1 + math.cos(a + 0.35) * w1 * 0.4),
                (math.cos(a + 0.12) * r1, math.sin(a + 0.12) * r1),
                (math.cos(a) * r0 + math.sin(a) * w0, math.sin(a) * r0 - math.cos(a) * w0)
            ]
            prism_bm(bm, pts, cy - depth * 0.22, cy + depth * 0.22, 'Y', (cx, 0, cz))
        mk(prefix + "_Fluegel", bm, M["nbr"], parent)

    def noctua_z(prefix, parent, cx, cy, z0, size, thickness):
        bm_fr = bmesh.new()
        outer = rround(size, size, size * 0.08, 8, cx, cy)
        inner = circle(size * 0.47, len(outer), cx, cy)
        frame_bm(bm_fr, outer, inner, z0, z0 + thickness, 'Z')
        mk(prefix + "_Frame", bm_fr, M["nb"], parent)
        bm_bl = bmesh.new()
        disc_on(bm_bl, cx, cy, z0 + 1.5, z0 + thickness - 1.5, size * 0.19, 28)
        for b_ in range(9):
            a = 2.0 * math.pi * b_ / 9.0
            r0, r1 = size * 0.18, size * 0.455
            w0, w1 = size * 0.045, size * 0.12
            pts = [
                (cx + math.cos(a) * r0 - math.sin(a) * w0, cy + math.sin(a) * r0 + math.cos(a) * w0),
                (cx + math.cos(a + 0.32) * r1 - math.sin(a + 0.32) * w1 * 0.4, cy + math.sin(a + 0.32) * r1 + math.cos(a + 0.32) * w1 * 0.4),
                (cx + math.cos(a + 0.10) * r1, cy + math.sin(a + 0.10) * r1),
                (cx + math.cos(a) * r0 + math.sin(a) * w0, cy + math.sin(a) * r0 - math.cos(a) * w0),
            ]
            prism_bm(bm_bl, pts, z0 + thickness * 0.28, z0 + thickness * 0.72, 'Z')
        mk(prefix + "_Rotor", bm_bl, M["nbr"], parent)
        bm_c = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                box_bm(bm_c, cx + sx * size * 0.43 - 3.5, cx + sx * size * 0.43 + 3.5,
                       cy + sy * size * 0.43 - 3.5, cy + sy * size * 0.43 + 3.5, z0 - 0.3, z0 + thickness + 0.3)
        mk(prefix + "_Ecken", bm_c, M["nbr"], parent)

    # ---------- NEU V17: SlabLink V17 Stapelmodul (60 x 28 mm, 4L schwarz, SEARAY 80p + 48V mPOWER) ----------
    SL_X, SL_Y = -58.0, 36.0

    def build_slablink_module(prefix, parent, cx=0.0, cy=0.0, z0=0.0, detailed=False):
        """Baut das schwarze 4-Lagen SlabLink_V17 Modul (60 x 28 x 1.6 mm) mit Samtec SEAF-20 (80p) & UMPS-02 (48V)."""
        G = empty(prefix + "_Grp", (cx * MM, cy * MM, z0 * MM), parent)
        bm_p = bmesh.new()
        prism_bm(bm_p, rcham(60.0, 28.0, 1.5), 0.0, 1.6)
        mk(prefix + "_PCB_4L", bm_p, M["pcb"], G)

        # 4x M2.5 Montagepads in den Ecken (ENIG Gold)
        bm_g = bmesh.new()
        for sx in (-26.0, 26.0):
            for sy in (-10.5, 10.5):
                frame_bm(bm_g, circle(2.6, 20, sx, sy), circle(1.3, 20, sx, sy), -0.05, 1.65)
        # Samtec SEARAY 80-Pin (4x20, 1.27 mm Raster) bei x = -10.0
        bm_sea = bmesh.new()
        box_bm(bm_sea, -24.5, 4.5, -4.2, 4.2, 1.6, 4.4)
        box_bm(bm_sea, -24.5, 4.5, -4.2, 4.2, -2.2, 0.0)
        mk(prefix + "_SEARAY_Body", bm_sea, M["searay"], G)

        for row in range(4):
            ry = (row - 1.5) * 1.27
            for col in range(20):
                rx = -10.0 + (col - 9.5) * 1.27
                box_bm(bm_g, rx - 0.28, rx + 0.28, ry - 0.28, ry + 0.28, 4.35, 4.65)
                if detailed:
                    box_bm(bm_g, rx - 0.25, rx + 0.25, ry - 0.25, ry + 0.25, -2.45, -2.15)
        # Ausrichtstifte (-A Alignment Pins)
        bm_st = bmesh.new()
        for ax in (-23.2, 3.2):
            disc_on(bm_st, ax, 0.0, 4.4, 5.4, 0.75, 16)
        mk(prefix + "_Alignment_Pins", bm_st, M["stahl"], G)

        # Samtec Ultra Micro Power UMPS-02 / UMPT-02 (48V / 18A, >11.7 mm Kriechstrecke getrennt bei x = +20.0)
        bm_pwr = bmesh.new()
        box_bm(bm_pwr, 15.8, 24.2, -3.6, 3.6, 1.6, 4.5)
        box_bm(bm_pwr, 15.8, 24.2, -3.6, 3.6, -2.2, 0.0)
        mk(prefix + "_mPOWER_Body", bm_pwr, M["searay"], G)
        for py in (-1.2, 1.2):
            box_bm(bm_g, 17.2, 22.8, py - 0.45, py + 0.45, 4.4, 4.8)
            if detailed:
                box_bm(bm_g, 17.2, 22.8, py - 0.45, py + 0.45, -2.5, -2.1)
        mk(prefix + "_ENIG_Gold_Pins", bm_g, M["gold"], G)

        # SMBJ58A TVS-Diode (DO-214AA) + Keramik-Cs + weisse Trennlinie (Silkscreen)
        bm_ic = bmesh.new()
        box_bm(bm_ic, 14.5, 19.2, 5.2, 8.8, 1.6, 3.9)  # D1 SMBJ58A
        box_bm(bm_ic, -11.5, -9.5, 5.5, 6.7, 1.6, 2.4) # C2
        box_bm(bm_ic, 18.5, 20.5, -7.2, -6.0, 1.6, 2.4) # C1
        mk(prefix + "_SMBJ58A_TVS", bm_ic, M["chip"], G)

        bm_sk = bmesh.new()
        box_bm(bm_sk, 9.2, 9.6, -12.0, 12.0, 1.6, 1.64)  # Isolations-Silkscreen-Linie (>11.7 mm Creepage)
        mk(prefix + "_Creepage_Line", bm_sk, M["silk"], G)
        if detailed:
            text("SLABLINK V17 (4L)", 0.0024, (-10.0 * MM, 9.5 * MM, 1.65 * MM), M["silk"], G, spacing=1.15)
            text("USB4 40G P2P (SEARAY 80P)", 0.0019, (-10.0 * MM, -9.8 * MM, 1.65 * MM), M["silk"], G, spacing=1.1)
            text("48V 18A", 0.0020, (20.0 * MM, 10.5 * MM, 1.65 * MM), M["silk"], G, spacing=1.1)
        return G

    # ---------- NEU V17: Interner 3S1P-LiPo Failsafe (SlabBatt_3S + TI BQ25792, OHNE Supercaps!) ----------
    def build_internal_failsafe_v17(prefix, parent):
        """Baut die feste interne 3S1P-LiPo-Pouch-Zelle (14 Wh) + schwarze SlabBatt_3S Schutz-/Ladeplatine mit TI BQ25792."""
        G = empty(prefix + "_Failsafe_V17", (0, 0, 0), parent)
        px, py, pz = 14.0, -56.0, 9.8
        W_CELL, D_CELL, T_CELL = 66.0, 56.0, 7.6
        bm_c = bmesh.new()
        cy = py + D_CELL / 2.0
        loft_bm(bm_c, [
            (rcham(W_CELL - 1.0, D_CELL - 1.0, 1.2, px, cy), pz),
            (rcham(W_CELL, D_CELL, 1.6, px, cy), pz + 0.6),
            (rcham(W_CELL, D_CELL, 1.6, px, cy), pz + T_CELL - 0.6),
            (rcham(W_CELL - 1.0, D_CELL - 1.0, 1.2, px, cy), pz + T_CELL),
        ])
        mk(prefix + "_LiPo_3S1P_Pouch", bm_c, M["lipo"], G)

        # Etikett + Beschriftung auf der festen 3S1P-Zelle
        bm_e = bmesh.new()
        prism_bm(bm_e, rcham(W_CELL - 8.0, 32.0, 1.0, px, cy), pz + T_CELL, pz + T_CELL + 0.05)
        mk(prefix + "_LiPo_Etikett", bm_e, M["etikett"], G)
        text("SLABBATT 3S1P", 0.0038, (px * MM, (cy + 5.5) * MM, (pz + T_CELL + 0.07) * MM), M["schrift"], G, spacing=1.25)
        text("14 Wh · TI BQ25792 FAILSAFE", 0.0023, (px * MM, (cy - 3.5) * MM, (pz + T_CELL + 0.07) * MM), M["schrift"], G, spacing=1.15)

        # Kapton-Schutzband am Zellkopf
        bm_k = bmesh.new()
        box_bm(bm_k, px - W_CELL / 2 + 2.0, px + W_CELL / 2 - 2.0, py + D_CELL - 4.0, py + D_CELL + 0.5, pz + 0.3, pz + T_CELL + 0.08)
        mk(prefix + "_Kapton", bm_k, M["kapton"], G)

        # Schwarze SlabBatt_3S Platine (68 x 18 mm, 2L, DRC 0/0) direkt hinter der Zelle
        by0 = py + D_CELL + 1.0
        bm_p = bmesh.new()
        box_bm(bm_p, px - 34.0, px + 34.0, by0, by0 + 18.0, pz, pz + 1.6)
        mk(prefix + "_SlabBatt_3S_PCB", bm_p, M["pcb"], G)

        # TI BQ25792RQMR QFN + 4.7uH Speicherdrossel + Bourns SF-1206F500-2 (5A) Sicherung + Goldpads
        bm_ic = bmesh.new()
        box_bm(bm_ic, px - 6.0, px + 2.0, by0 + 5.0, by0 + 13.0, pz + 1.6, pz + 4.2)   # Spule 4.7uH
        box_bm(bm_ic, px - 16.0, px - 11.0, by0 + 6.5, by0 + 11.5, pz + 1.6, pz + 2.6) # TI BQ25792
        box_bm(bm_ic, px + 8.0, px + 13.0, by0 + 7.0, by0 + 12.0, pz + 1.6, pz + 2.5)  # BMS IC
        mk(prefix + "_BQ25792_ICs", bm_ic, M["chip"], G)

        bm_f = bmesh.new()
        box_bm(bm_f, px + 18.0, px + 21.2, by0 + 7.5, by0 + 9.2, pz + 1.6, pz + 2.4)   # Bourns SF-1206F500-2 (5A)
        for i in range(4):
            box_bm(bm_f, px - 30.0 + i * 3.5, px - 28.0 + i * 3.5, by0 + 2.0, by0 + 5.0, pz + 1.6, pz + 1.75)
        mk(prefix + "_SF1206F500_Gold", bm_f, M["gold"], G)
        return G

    # ---------- Slab V17 Compute Node (206 x 125 x 22 mm) ----------
    SW, SD, SK, SH = 206.0, 125.0, 3.5, 22.0
    FRONT = [("rund", -87.0, 6.4, 6.4, 0), ("usbc", -76.0, 9.0, 3.4, 1.6), ("rund", -64.0, 6.2, 6.2, 0), ("usba", -49.0, 13.2, 5.8, 0.5)]
    REAR = [("usba", -79.7, 13.2, 5.8, 0.5), ("usba", -63.95, 13.2, 5.8, 0.5), ("usba", -48.2, 13.2, 5.8, 0.5), ("usbc", -30.0, 9.0, 3.4, 1.6),
            ("hdmi", 3.0, 15.4, 6.2, 0.8), ("rj45", 24.0, 16.4, 13.8, 0.6), ("ocu", 43.0, 12.4, 6.6, 0.8)]

    def build_slab_v17(name, inside=False, logo="SLAB V17"):
        R = root(name)
        LG = empty(name + "_Deckelgruppe", (0, 0, 0), R)
        BG = empty(name + "_Bodengruppe", (0, 0, 0), R)
        zc = 12.9
        vh = 11.0

        # Bodenplatte mit Ansauggitter + Ruthex-Schraubpunkten + SlabLink-V17-Unterseiten-Aussparung
        bp = plate(name + "_Bodenplatte", SW, SD, SK, BG, z0=0.0, z1=1.4)
        c = bmesh.new()
        for i in range(9):
            prism_bm(c, rround(2.0, 102.0, 1.0, 3, 61.0 + i * 4.25, 0.0), -0.5, 2.0)
        boolean(bp, c)

        bm = bmesh.new()
        frame_bm(bm, rcham(SW - 1.4, SD - 1.4, SK - 0.41), rcham(SW - 4.8, SD - 4.8, max(0.3, SK - 1.35)), 1.4, 4.0)
        mk(name + "_Fuge", bm, M["fuge"], BG)

        # 4 Gummifuesse + unterer SlabLink-V17 SEAM-20 / UMPT-02 Stecker
        bm_f = bmesh.new()
        for sx_ in (-88.0, 88.0):
            for sy_ in (-52.0, 52.0):
                disc_on(bm_f, sx_, sy_, -1.2, 0.0, 6.5, 32)
        mk(name + "_Gummifuesse", bm_f, M["gummi2"], BG)

        bm_sc = bmesh.new()
        for sx_, sy_ in ((-96, -55.5), (96, -55.5), (-96, 55.5), (96, 55.5)):
            disc_on(bm_sc, sx_, sy_, -0.05, 0.02, 2.4, 20)
        mk(name + "_M3_Schrauben", bm_sc, M["stahl"], BG)

        if not inside:
            bm = bmesh.new()
            box_bm(bm, 58.0, 99.0, -56.0, 56.0, 1.4, 1.8)
            mk(name + "_Gitter_dunkel", bm, M["port"], BG)

        # Unibody-Deckel (2,5 mm Wand) mit Port-Durchbruechen, Abluftschlitzen rechts & SlabLink-V17-Top-Fenster
        L = lid(name + "_Deckel", SW, SD, SK, 4.0, SH, 2.0, LG, hollow_to=SH - 1.8)
        c = bmesh.new()
        port_cuts(c, FRONT, -SD / 2, 3.5, zc)
        port_cuts(c, REAR, SD / 2, 3.5, zc)
        for i in range(24):
            prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3.5, SW / 2 + 3.5, 'X', (0, -46 + i * 4.0, zc + 0.1))
        # SlabLink V17 Top-Fenster (SEAF-20 80p + getrenntes UMPS-02 48V-Fenster)
        prism_bm(c, rround(31.0, 9.6, 1.5, 5, SL_X - 10.0, SL_Y), SH - 3.0, SH + 1.0)
        prism_bm(c, rround(10.5, 8.6, 1.5, 5, SL_X + 20.0, SL_Y), SH - 3.0, SH + 1.0)
        boolean(L, c)

        # Top SlabLink V17 Buchsen-Einsatz buendig im Deckelfenster (SEAF-20 80p Gold + UMPS-02 48V Gold)
        bm_top_sl = bmesh.new()
        box_bm(bm_top_sl, SL_X - 25.5, SL_X + 5.5, SL_Y - 4.8, SL_Y + 4.8, SH - 1.8, SH - 0.15)
        box_bm(bm_top_sl, SL_X + 14.8, SL_X + 25.2, SL_Y - 4.3, SL_Y + 4.3, SH - 1.8, SH - 0.15)
        mk(name + "_SlabLink_TopHousing", bm_top_sl, M["searay"], LG)
        bm_top_g = bmesh.new()
        for row in range(4):
            ry = SL_Y + (row - 1.5) * 1.27
            for col in range(20):
                rx = SL_X - 10.0 + (col - 9.5) * 1.27
                box_bm(bm_top_g, rx - 0.28, rx + 0.28, ry - 0.28, ry + 0.28, SH - 0.18, SH - 0.04)
        for py in (-1.2, 1.2):
            box_bm(bm_top_g, SL_X + 17.2, SL_X + 22.8, SL_Y + py - 0.45, SL_Y + py + 0.45, SH - 0.18, SH - 0.04)
        mk(name + "_SlabLink_TopGold", bm_top_g, M["gold"], LG)

        SL_GRP = build_slablink_module(name + "_SlabLink_V17", R if inside else LG, cx=SL_X, cy=SL_Y, z0=SH - 5.2, detailed=False)

        port_inserts(name + "_vorn", FRONT[1:], -SD / 2, 1, zc, R)
        port_inserts(name + "_hinten", REAR, SD / 2, -1, zc, R)
        lab = {"usba": "USB", "usbc": "USB4", "hdmi": "HDMI", "rj45": "2.5G", "ocu": "OCuLink"}
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in REAR if k_ != "rj45"], SD / 2, zc + 4.8, LG, size=1.5)
        for k_, x_, w_, h_, r_ in REAR:
            if k_ == "rj45":
                legend(name, [("2.5G", x_)], SD / 2, zc - h_ / 2 - 1.3, LG, size=1.5)

        bm = bmesh.new()
        prism_bm(bm, circle(2.85, 32), -SD / 2 + 0.15, -SD / 2 + 2.4, 'Y', (-87.0, 0, zc))
        mk(name + "_Taste", bm, M["graphit"], LG)
        bm = bmesh.new()
        prism_bm(bm, circle(3.3, 32), -SD / 2 + 2.4, -SD / 2 + 2.7, 'Y', (-87.0, 0, zc))
        mk(name + "_Taste_Grund", bm, M["port"], LG)

        if not inside:
            bm = bmesh.new()
            for i in range(24):
                box_bm(bm, SW / 2 - 4.5, SW / 2 - 3.0, -47 + i * 4.0 - 0.18, -47 + i * 4.0 + 0.18, zc - vh / 2 - 0.2, zc + vh / 2 + 0.4)
            mk(name + "_Lamellen_sichtbar", bm, M["kupfer"], R)

        text(logo, 0.0062, (0.056, -0.038, SH * MM + 0.00003), M["gravur"], LG, spacing=1.45)

        parts = dict(R=R, LG=LG, BG=BG, slablink=SL_GRP)
        if inside:
            G = clone_inner(R, name)
            parts.update(G)
            # Schaumdichtung auf dem Kupfer-Lamellenblock
            bm = bmesh.new()
            frame_bm(bm, rcham(42.6, 119.6, 0.6, 78.8, 0.6), rcham(39.6, 116.6, 0.4, 78.8, 0.6), 18.0, SH - 1.2)
            mk(name + "_Kanal_Dichtung", bm, M["dichtung"], G["Kuehlung"])
            # NEU V17: Fester interner 3S1P-LiPo Failsafe (SlabBatt_3S + TI BQ25792, KEINE Supercaps!)
            fs = build_internal_failsafe_v17(name, R)
            parts["lipo"] = fs
        PARTS[name] = parts
        return R

    # ---------- SlabDock V17 (226 x 181 x 18 mm, 4L SlabDock PCB innen, SlabLink V17 oben) ----------
    def build_slabdock_v17(name):
        R = root(name)
        DW, DD, K, H = 226.0, 165.0, 6.0, 18.0
        bm = bmesh.new()
        prism_bm(bm, rcham(DW - 8, DD - 8, K - 2.2), 0.0, 1.2)
        mk(name + "_Gummifuss", bm, M["gummi"], R)

        B = lid(name + "_Korpus", DW, DD, K, 1.2, H, 1.6, R)
        ports = [
            ("usbc", -75.0, 9.0, 3.4, 1.6),
            ("rund", -58.0, 7.4, 7.4, 0),
            ("hdmi", -36.0, 15.4, 6.2, 0.8),
            ("usbc", -14.0, 9.0, 3.4, 1.6),
            ("ocu",   10.0, 12.8, 6.8, 0.8),
            ("usba",  34.0, 13.2, 5.8, 0.5),
            ("usba",  52.0, 13.2, 5.8, 0.5),
        ]
        zc = 8.6
        c = bmesh.new()
        port_cuts(c, ports, DD / 2, 3.5, zc)
        # Umlaufende Fuge + Zentrierfalz (206.6 x 125.6 mm, 0.30 mm Spiel) + SlabLink-V17-Fenster
        frame_bm(c, rcham(DW + 4, DD + 4, K + 1.2), rcham(DW - 1.2, DD - 1.2, K - 0.3), 3.4, 4.0)
        frame_bm(c, rcham(SW + 2.4, SD + 2.4, SK + 0.7), rcham(SW + 0.6, SD + 0.6, SK + 0.2), H - 0.35, H + 1.0)
        prism_bm(c, rround(31.0, 9.6, 1.5, 5, SL_X - 10.0, SL_Y), H - 3.5, H + 1.0)
        prism_bm(c, rround(10.5, 8.6, 1.5, 5, SL_X + 20.0, SL_Y), H - 3.5, H + 1.0)
        boolean(B, c)

        build_slablink_module(name + "_SlabLink", R, cx=SL_X, cy=SL_Y, z0=H - 4.4, detailed=False)
        port_inserts(name + "_hinten", ports, DD / 2, -1, zc, R)
        lab = {"usbc": "USB4", "rund": "48 V", "hdmi": "HDMI", "ocu": "OCuLink", "usba": "USB"}
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in ports], DD / 2, zc + 5.0, R, size=1.55)
        text("SLAB DOCK V17", 0.0026, (0.0, -DD / 2 * MM - 0.00003, H * 0.52 * MM), M["gravur"], R, spacing=1.55, rot=(math.radians(90), 0, 0))
        R["H"] = H
        return R

    # ---------- NEU V17: SXM2-Modul (140 x 78 mm, GV100 + 4x HBM2) & 1U/2U-Kupfer-Server-Kuehlkoerper ----------
    def build_sxm2_chip(prefix, s_parent, h_parent, mx, my, z_pcb_top, fin_h=22.0):
        # 1) 2x 400-Pin Amphenol MEG-Array Buchsen (74221-101LF) auf dem Carrier-PCB
        bm_meg = bmesh.new()
        for dy in (-23.0, 23.0):
            box_bm(bm_meg, mx - 26.5, mx + 26.5, my + dy - 7.0, my + dy + 7.0, z_pcb_top, z_pcb_top + 4.0)
        mk(prefix + "_MEGArray_400P", bm_meg, M["beige"], s_parent)

        # 2) V100 SXM2 Modul-Substrat (140 x 78 mm)
        z_sxm = z_pcb_top + 4.0
        bm_sub = bmesh.new()
        prism_bm(bm_sub, rcham(140.0, 78.0, 2.0, mx, my), z_sxm, z_sxm + 1.5)
        mk(prefix + "_SXM2_Board", bm_sub, M["sxm"], s_parent)

        # Gold-Kontaktrand & 4x M3-Montageaugen auf dem SXM2-Modul
        bm_g = bmesh.new()
        for dx in (-36.0, 36.0):
            for dy in (-24.0, 24.0):
                frame_bm(bm_g, circle(3.4, 20, mx + dx, my + dy), circle(1.6, 20, mx + dx, my + dy), z_sxm - 0.05, z_sxm + 1.55)
        mk(prefix + "_SXM2_GoldPads", bm_g, M["gold"], s_parent)

        # VRM-Powerstages links & rechts auf dem SXM2-Modul
        bm_vrm = bmesh.new()
        for sx in (-1, 1):
            for i in range(8):
                vy = my - 28.0 + i * 8.0
                box_bm(bm_vrm, mx + sx * 52.0 - 4.5, mx + sx * 52.0 + 4.5, vy - 2.8, vy + 2.8, z_sxm + 1.5, z_sxm + 3.3)
        mk(prefix + "_SXM2_VRM", bm_vrm, M["chip"], s_parent)

        # GV100 Package-Substrat (55 x 55 mm) + Spiegel-Silizium-Die (815 mm²) + 4x HBM2-Stacks
        bm_pkg = bmesh.new()
        box_bm(bm_pkg, mx - 27.5, mx + 27.5, my - 27.5, my + 27.5, z_sxm + 1.5, z_sxm + 2.7)
        mk(prefix + "_GV100_Interposer", bm_pkg, M["substrat"], s_parent)

        bm_die = bmesh.new()
        box_bm(bm_die, mx - 13.2, mx + 13.2, my - 15.6, my + 15.6, z_sxm + 2.7, z_sxm + 3.7)
        mk(prefix + "_GV100_Silicon", bm_die, M["silizium"], s_parent)

        bm_hbm = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                hx0 = mx + sx * 17.5 - 3.8
                hy0 = my + sy * 8.2 - 5.8
                box_bm(bm_hbm, hx0, hx0 + 7.6, hy0, hy0 + 11.6, z_sxm + 2.7, z_sxm + 3.65)
        mk(prefix + "_HBM2_Stacks", bm_hbm, M["hbm"], s_parent)

        # 3) 1U/2U Kupfer-Server-Kuehlkoerper (140 x 78 mm, Vapor-Chamber-Boden + 48 Kupferlamellen + 4x M3-Federschrauben)
        z_hs = z_sxm + 3.8
        bm_base = bmesh.new()
        box_bm(bm_base, mx - 70.0, mx + 70.0, my - 39.0, my + 39.0, z_hs, z_hs + 5.0)
        mk(prefix + "_Heatsink_Base", bm_base, M["kupfer"], h_parent)

        bm_fins = bmesh.new()
        n_fins = 48
        for i in range(n_fins):
            fx = (mx - 68.0) + i * (136.0 / (n_fins - 1))
            box_bm(bm_fins, fx - 0.35, fx + 0.35, my - 38.5, my + 38.5, z_hs + 5.0, z_hs + 5.0 + fin_h)
        mk(prefix + "_Heatsink_Fins", bm_fins, M["kupfer"], h_parent)

        bm_bol = bmesh.new()
        for dx in (-36.0, 36.0):
            for dy in (-24.0, 24.0):
                disc_on(bm_bol, mx + dx, my + dy, z_hs + 5.0, z_hs + 5.0 + fin_h + 1.0, 2.7, 20)
        mk(prefix + "_Heatsink_Bolts", bm_bol, M["stahl"], h_parent)

    # ---------- NEU V17: Kompaktes Dual-V100-SXM2-Chip-Dock (215 x 195 x 68 mm, 2,85 Liter!) ----------
    def build_dual_sxm2_dock(name):
        R = root(name)
        W, D, K, H = 215.0, 195.0, 8.0, 68.0
        Z_SPLIT = 44.0
        WALL = 3.0

        G_TUB    = empty(name + "_Wanne", (0, 0, 0), R)
        G_PCB    = empty(name + "_CarrierPCB", (0, 0, 0), R)
        G_SXM    = empty(name + "_SXM2_Chips", (0, 0, 0), R)
        G_HS     = empty(name + "_Kuehler", (0, 0, 0), R)
        G_SHROUD = empty(name + "_Shroud", (0, 0, 0), R)
        G_FAN    = empty(name + "_Luefter", (0, 0, 0), R)
        G_LID    = empty(name + "_Deckel", (0, 0, 0), R)

        # Gummifuesse + Unterteil (Wanne 215 x 195 x 44 mm)
        bm_gf = bmesh.new()
        for sx in (-88.0, 88.0):
            for sy in (-78.0, 78.0):
                disc_on(bm_gf, sx, sy, 0.0, 1.2, 8.5, 32)
        mk(name + "_Gummifuesse", bm_gf, M["gummi2"], G_TUB)

        bm_t = bmesh.new()
        rings_t = [
            (rcham(W - 1.6, D - 1.6, K - 0.5), 1.2),
            (rcham(W, D, K), 2.0),
            (rcham(W, D, K), Z_SPLIT),
        ]
        faces_t = loft_bm(bm_t, rings_t)
        for f in faces_t: f.material_index = 0
        tub = mk(name + "_Unterteil", bm_t, [M["graphit"], M["facette"]], G_TUB)

        c_h = bmesh.new()
        prism_bm(c_h, rcham(W - 2 * WALL, D - 2 * WALL, K - WALL * 0.586), 4.2, Z_SPLIT + 2.0)
        # Buchsen-Durchbrueche rechts (+X) & Abluftschlitze links/vorn/hinten
        x_w0, x_w1 = W / 2 - WALL - 2.0, W / 2 + 2.0
        for y_ocu in (58.0, -28.0):
            prism_bm(c_h, rround(16.0, 8.5, 1.5, 5), x_w0, x_w1, 'X', (0, y_ocu, 14.0))
        prism_bm(c_h, rround(24.0, 13.0, 2.5, 5), x_w0, x_w1, 'X', (0, 11.55, 16.0))
        for y_eps in (41.0, -45.0):
            prism_bm(c_h, rround(20.0, 13.0, 2.0, 5), x_w0, x_w1, 'X', (0, y_eps, 26.5))
        xl0, xl1 = -W / 2 - 2.0, -W / 2 + WALL + 2.0
        for my_bl in (43.0, -43.0):
            for i in range(11):
                prism_bm(c_h, rround(3.0, 21.0, 1.4, 4), xl0, xl1, 'X', (0, my_bl - 30.0 + i * 6.0, 29.0))
        for sy in (-1, 1):
            ya = sy * (D / 2 - WALL - 2.0)
            yb = sy * (D / 2 + 2.0)
            for i in range(22):
                prism_bm(c_h, rround(3.0, 21.0, 1.4, 4), min(ya, yb), max(ya, yb), 'Y', (-82.0 + i * 6.0, 0, 29.0))
        boolean(tub, c_h)

        # 16x Messing-Gewindeeinsaetze (Ruthex M3x5.7) im Unterteil
        PCB_M3 = [(-91.0, 81.0), (91.0, 81.0), (-91.0, -81.0), (91.0, -81.0)]
        HS_M3 = [(-18.0 + dx, my_bl + dy) for my_bl in (43.0, -43.0) for dx in (-36.0, 36.0) for dy in (-24.0, 24.0)]
        LID_M3 = [(-101.0, 89.0), (101.0, 89.0), (-101.0, -89.0), (101.0, -89.0)]
        bm_dom = bmesh.new()
        bm_rtx = bmesh.new()
        for (bx, by) in PCB_M3 + HS_M3:
            disc_on(bm_dom, bx, by, 4.2, 8.8, 3.9, 20)
            frame_bm(bm_rtx, circle(2.4, 20, bx, by), circle(1.5, 20, bx, by), 8.8 - 5.0, 8.85)
        for (bx, by) in LID_M3:
            disc_on(bm_dom, bx, by, 4.2, Z_SPLIT, 4.2, 20)
            frame_bm(bm_rtx, circle(2.4, 20, bx, by), circle(1.5, 20, bx, by), Z_SPLIT - 5.5, Z_SPLIT + 0.02)
        mk(name + "_Standoff_Dome", bm_dom, M["graphit"], G_TUB)
        mk(name + "_Ruthex_M3_Inserts", bm_rtx, M["messing"], G_TUB)

        # Schwarzes 6-Lagen Carrier-PCB: SlabGPU_V100_SXM2_Dual (195 x 175 x 1.6 mm, 2 oz, DRC 0/0)
        z_pcb = 8.8
        bm_pcb = bmesh.new()
        prism_bm(bm_pcb, rcham(195.0, 175.0, 2.0), z_pcb, z_pcb + 1.6)
        mk(name + "_SlabGPU_V100_SXM2_Dual_PCB", bm_pcb, M["pcb"], G_PCB)

        # Gold-Pads, 4x MEG-Array-Sockel auf PCB, 2x OCuLink 4i, XT90 90A, 2x EPS-8-Pin, 6x 470uF Polymer-Elkos, TPS563201 Buck
        bm_pg = bmesh.new()
        for (bx, by) in PCB_M3 + HS_M3:
            frame_bm(bm_pg, circle(3.4, 20, bx, by), circle(1.6, 20, bx, by), z_pcb - 0.04, z_pcb + 1.64)
        for my_bl in (43.0, -43.0):
            for dy in (-23.0, 23.0):
                box_bm(bm_pg, -18.0 - 27.0, -18.0 + 27.0, my_bl + dy - 7.4, my_bl + dy + 7.4, z_pcb + 1.58, z_pcb + 1.72)
        mk(name + "_PCB_ENIG_Gold", bm_pg, M["gold"], G_PCB)

        # Weisser Silkscreen-Rahmen fuer beide SXM2-Slots auf dem Carrier-PCB
        bm_sk = bmesh.new()
        for my_bl in (43.0, -43.0):
            frame_bm(bm_sk, rcham(141.2, 79.2, 1.5, -18.0, my_bl), rcham(140.4, 78.4, 1.2, -18.0, my_bl), z_pcb + 1.6, z_pcb + 1.64)
        mk(name + "_PCB_Silkscreen", bm_sk, M["silk"], G_PCB)

        bm_ocu = bmesh.new()
        for y_ocu in (58.0, -28.0):
            box_bm(bm_ocu, 58.0, 74.0, y_ocu - 6.2, y_ocu + 6.2, z_pcb + 1.6, z_pcb + 7.4)
        mk(name + "_OCuLink_4i_Dual", bm_ocu, M["stahl"], G_PCB)

        bm_xt = bmesh.new()
        box_bm(bm_xt, 69.0, 96.0, 1.1, 22.0, z_pcb + 1.6, z_pcb + 12.0)
        mk(name + "_XT90_12V_90A", bm_xt, M["xt90"], G_PCB)

        bm_eps = bmesh.new()
        for y_eps in (41.0, -45.0):
            box_bm(bm_eps, 79.5, 92.5, y_eps - 9.2, y_eps + 9.2, z_pcb + 1.6, z_pcb + 14.2)
        mk(name + "_EPS_8Pin_Dual", bm_eps, M["beige"], G_PCB)

        bm_cap_top = bmesh.new()
        bm_cap_body = bmesh.new()
        for (bx_c, by_c) in [(58.0, 18.0), (72.0, 34.0), (58.0, 4.0), (59.0, -46.0), (72.0, -46.0), (58.0, 32.0)]:
            disc_on(bm_cap_body, bx_c, by_c, z_pcb + 1.6, z_pcb + 13.6, 5.0, 24)
            disc_on(bm_cap_top, bx_c, by_c, z_pcb + 13.6, z_pcb + 14.2, 4.8, 24)
        mk(name + "_Polymer_Elkos_470uF", bm_cap_body, M["elko_blau"], G_PCB)
        mk(name + "_Polymer_Elkos_AluTop", bm_cap_top, M["alu"], G_PCB)

        bm_buck = bmesh.new()
        box_bm(bm_buck, 64.0, 71.0, -68.0, -61.0, z_pcb + 1.6, z_pcb + 4.8)  # TPS563201 3.3V Sync-Buck Induktor
        box_bm(bm_buck, 56.0, 61.0, -67.0, -63.0, z_pcb + 1.6, z_pcb + 2.8)
        mk(name + "_TPS563201_Buck", bm_buck, M["chip"], G_PCB)

        # 2x Tesla V100 SXM2 (140 x 78 mm, 300 W) + 2x 1U/2U-Kupfer-Server-Kuehlkoerper
        build_sxm2_chip(name + "_GPU0", G_SXM, G_HS, -18.0, 43.0, z_pcb + 1.6, fin_h=22.0)
        build_sxm2_chip(name + "_GPU1", G_SXM, G_HS, -18.0, -43.0, z_pcb + 1.6, fin_h=22.0)

        # Venturi-Airflow-Shroud (145.6 x 168.6 x 18.5 mm, PA12 mit 4x Ruthex M3)
        sh_cx, sh_cy = -18.0, 0.0
        sh_w, sh_d = 145.6, 168.6
        z_sh0, z_sh1 = 42.5, 61.0
        bm_sh = bmesh.new()
        prism_bm(bm_sh, rround(sh_w, sh_d, 6.0, 8, sh_cx, sh_cy), z_sh0, z_sh1, 'Z')
        shroud = mk(name + "_Venturi_Shroud", bm_sh, M["shroud"], G_SHROUD)
        c_sh = bmesh.new()
        prism_bm(c_sh, rround(sh_w - 4.8, sh_d - 4.8, 4.0, 8, sh_cx, sh_cy), z_sh0 - 1.0, z_sh1 - 2.6, 'Z')
        disc_on(c_sh, sh_cx, sh_cy, z_sh0 - 1.0, z_sh1 + 1.0, 57.5, 48)
        boolean(shroud, c_sh)

        bm_shr = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                frame_bm(bm_shr, circle(2.4, 20, sh_cx + sx * 52.5, sh_cy + sy * 52.5),
                         circle(1.5, 20, sh_cx + sx * 52.5, sh_cy + sy * 52.5), z_sh1 - 4.0, z_sh1 + 0.05)
        mk(name + "_Shroud_Ruthex", bm_shr, M["messing"], G_SHROUD)

        # 120-mm-High-Static-Pressure-PWM-Luefter (Noctua NF-A12, 120 x 120 x 15 mm)
        noctua_z(name + "_Noctua_120mm", G_FAN, -18.0, 0.0, 47.0, 120.0, 15.0)

        # Oberteil (Deckel 215 x 195 x 24 mm, Gesamthoehe 68.0 mm) mit 120-mm-Gitter & M3-Senkkopf
        top = lid(name + "_Oberteil", W, D, K, Z_SPLIT + 0.6, H, 2.5, G_LID, hollow_to=H - 3.0)
        c_l = bmesh.new()
        add_fan_grill_cuts(c_l, -18.0, 0.0, H - 5.0, H + 2.0, 118.0, 105.0, rings_count=4)
        for (bx, by) in LID_M3:
            disc_on(c_l, bx, by, Z_SPLIT - 1.0, H + 1.0, 1.7, 20)
            disc_on(c_l, bx, by, H - 1.8, H + 1.0, 3.1, 20)
        for sy in (-1, 1):
            ya = sy * (D / 2 - WALL - 2.0)
            yb = sy * (D / 2 + 2.0)
            for i in range(22):
                prism_bm(c_l, rround(3.0, 9.0, 1.4, 4), min(ya, yb), max(ya, yb), 'Y', (-82.0 + i * 6.0, 0, 55.5))
        boolean(top, c_l)

        bm_fuge = bmesh.new()
        frame_bm(bm_fuge, rcham(W - 1.2, D - 1.2, K - 0.35), rcham(W - 3.0, D - 3.0, K - 0.9), Z_SPLIT, Z_SPLIT + 0.6)
        mk(name + "_Mittelfuge", bm_fuge, M["fuge"], G_TUB)

        text("DUAL V100 SXM2 · 64 GB", 0.0038, (0.048, -D / 2 * MM - 0.00003, (H - 8.5) * MM),
             M["gravur"], G_LID, spacing=1.35, rot=(math.radians(90), 0, 0))

        PARTS[name] = dict(R=R, tub=G_TUB, pcb=G_PCB, sxm=G_SXM, hs=G_HS, shroud=G_SHROUD, fan=G_FAN, lid=G_LID)
        R["H"] = H
        return R

    # ---------- NEU V17: Kompaktes Single-V100-SXM2-Chip-Dock (185 x 125 x 60 mm, 1,39 Liter!) ----------
    def build_single_sxm2_dock(name):
        R = root(name)
        W, D, K, H = 185.0, 125.0, 6.0, 60.0
        Z_SPLIT = 38.0
        WALL = 3.0
        MX, MY_BL = -9.0, -10.0

        bm_gf = bmesh.new()
        for sx in (-75.0, 75.0):
            for sy in (-48.0, 48.0):
                disc_on(bm_gf, sx, sy, 0.0, 1.2, 7.0, 28)
        mk(name + "_Gummifuesse", bm_gf, M["gummi2"], R)

        bm_t = bmesh.new()
        rings_t = [(rcham(W - 1.4, D - 1.4, K - 0.4), 1.2), (rcham(W, D, K), 2.0), (rcham(W, D, K), Z_SPLIT)]
        loft_bm(bm_t, rings_t)
        tub = mk(name + "_Unterteil", bm_t, [M["graphit"], M["facette"]], R)

        c_h = bmesh.new()
        prism_bm(c_h, rcham(W - 2 * WALL, D - 2 * WALL, K - WALL * 0.586), 4.2, Z_SPLIT + 2.0)
        prism_bm(c_h, rround(15.5, 8.2, 1.5, 5), W / 2 - WALL - 2.0, W / 2 + 2.0, 'X', (0, 6.0, 13.0))
        for i in range(21):
            prism_bm(c_h, rround(3.0, 18.0, 1.4, 4), -D / 2 - 2.0, -D / 2 + WALL + 2.0, 'Y', (-69.0 + i * 6.0, 0, 25.5))
        for i in range(11):
            prism_bm(c_h, rround(3.0, 18.0, 1.4, 4), -W / 2 - 2.0, -W / 2 + WALL + 2.0, 'X', (0, -40.0 + i * 6.0, 25.5))
        boolean(tub, c_h)

        z_pcb = 7.8
        bm_pcb = bmesh.new()
        prism_bm(bm_pcb, rcham(165.0, 105.0, 1.8), z_pcb, z_pcb + 1.6)
        mk(name + "_Single_PCB", bm_pcb, M["pcb"], R)
        build_sxm2_chip(name + "_GPU0", R, R, MX, MY_BL, z_pcb + 1.6, fin_h=20.0)
        noctua_z(name + "_Noctua_92mm", R, MX, MY_BL, 41.5, 92.0, 14.0)

        top = lid(name + "_Oberteil", W, D, K, Z_SPLIT + 0.5, H, 2.0, R, hollow_to=H - 3.0)
        c_l = bmesh.new()
        add_fan_grill_cuts(c_l, MX, MY_BL, H - 5.0, H + 2.0, 90.0, 82.5, rings_count=3)
        for (bx, by) in [(-86.5, 56.5), (86.5, 56.5), (-86.5, -56.5), (86.5, -56.5)]:
            disc_on(c_l, bx, by, Z_SPLIT - 1.0, H + 1.0, 1.7, 20)
            disc_on(c_l, bx, by, H - 1.6, H + 1.0, 3.0, 20)
        boolean(top, c_l)

        bm_fuge = bmesh.new()
        frame_bm(bm_fuge, rcham(W - 1.2, D - 1.2, K - 0.35), rcham(W - 3.0, D - 3.0, K - 0.9), Z_SPLIT, Z_SPLIT + 0.5)
        mk(name + "_Mittelfuge", bm_fuge, M["fuge"], R)

        text("V100 SXM2 · 300 W", 0.0035, (0.042, -D / 2 * MM - 0.00003, (H - 7.5) * MM),
             M["gravur"], R, spacing=1.35, rot=(math.radians(90), 0, 0))
        R["H"] = H
        return R

    # ---------- Slab Mini (128 x 125 x 32 mm) & Slab Max (206 x 125 x 76 mm) ----------
    def build_mini(name):
        R = root(name); MW = 128.0; Hm = 30.0; zc = 13.5
        plate(name + "_Bodenplatte", MW, SD, SK, R)
        band(name + "_Fuge", MW, SD, SK, 1.4, 4.0, R)
        ml = lid(name + "_Deckel", MW, SD, SK, 4.0, Hm, 1.8, R)
        MFRONT = [("rund", -50.0, 6.4, 6.4, 0), ("usbc", -38.0, 9.0, 3.4, 1.6)]
        MREAR = [("hdmi", -40.0, 15.4, 6.2, 0.8), ("usba", -20.0, 13.2, 5.8, 0.5), ("usbc", -2.0, 9.0, 3.4, 1.6), ("rj45", 18.0, 16.4, 13.8, 0.6)]
        c = bmesh.new(); port_cuts(c, MFRONT, -SD / 2, 3.0, zc); port_cuts(c, MREAR, SD / 2, 3.0, zc)
        for i in range(13): prism_bm(c, rround(2.0, 70.0, 1.0, 3, 6 + i * 4.2, 4.0), Hm - 0.8, Hm + 1)
        boolean(ml, c)
        port_inserts(name + "_vorn", MFRONT[1:], -SD / 2, 1, zc, R); port_inserts(name + "_hinten", MREAR, SD / 2, -1, zc, R)
        bm = bmesh.new(); prism_bm(bm, circle(2.85, 32), -SD / 2 + 0.15, -SD / 2 + 2.4, 'Y', (-50.0, 0, zc)); mk(name + "_Taste", bm, M["graphit"], R)
        bm = bmesh.new()
        for i in range(13): box_bm(bm, 6 + i * 4.2 - 0.95, 6 + i * 4.2 + 0.95, -31, 39, Hm - 1.4, Hm - 0.75)
        mk(name + "_Gitter_Grund", bm, M["port"], R)
        text("MINI", 0.0052, (0.032, -0.040, Hm * MM + 0.00002), M["gravur"], R, spacing=1.5)
        return R

    def build_max(name):
        R = root(name)
        zb = 22.0; Hx = 78.0; zc = 12.9; vh = 11.0
        plate(name + "_Bodenplatte", SW, SD, SK, R); band(name + "_Fuge", SW, SD, SK, 1.4, 4.0, R)
        bm = bmesh.new(); frame_bm(bm, rcham(SW, SD, SK), rcham(SW - 3.0, SD - 3.0, SK - 0.88), 4.0, zb)
        low = mk(name + "_Unterteil", bm, M["graphit"], R)
        c = bmesh.new(); port_cuts(c, FRONT, -SD / 2, 3.0, zc); port_cuts(c, REAR, SD / 2, 3.0, zc)
        for i in range(24): prism_bm(c, rround(1.8, vh, 0.9, 3), SW / 2 - 3, SW / 2 + 3, 'X', (0, -46 + i * 4.0, zc + 0.1))
        boolean(low, c)
        port_inserts(name + "_vorn", FRONT[1:], -SD / 2, 1, zc, R); port_inserts(name + "_hinten", REAR, SD / 2, -1, zc, R)
        band(name + "_Mittelfuge", SW, SD, SK, zb, zb + 2.2, R)
        zt = zb + 2.2
        top = lid(name + "_Oberteil", SW, SD, SK, zt, Hx, 2.0, R, hollow_to=Hx - 1.6)
        c = bmesh.new(); gh = 42.0; zg = (zt + Hx) / 2 - 1.0
        for i in range(36):
            x = -78.75 + i * 4.5
            prism_bm(c, rround(1.8, gh, 0.9, 3), -SD / 2 - 3, -SD / 2 + 3, 'Y', (x, 0, zg))
            prism_bm(c, rround(1.8, gh, 0.9, 3), SD / 2 - 3, SD / 2 + 3, 'Y', (x, 0, zg))
        boolean(top, c)
        bm = bmesh.new()
        box_bm(bm, -82, 82, -SD / 2 + 2.2, -SD / 2 + 2.6, zg - gh / 2 - 1, zg + gh / 2 + 1)
        box_bm(bm, -82, 82, SD / 2 - 2.6, SD / 2 - 2.2, zg - gh / 2 - 1, zg + gh / 2 + 1)
        mk(name + "_Gitter_Grund", bm, M["port"], R)
        text("SLAB MAX", 0.0060, (0.050, -0.036, Hx * MM + 0.00002), M["gravur"], R, spacing=1.5)
        return R

    # ---------- Slab Display 27" 4K (Klappstaender hinten, Slab dockt via SlabLink V17 an) ----------
    MON_W, MON_H = 614.0, 356.0
    MON_TILT = 20.0
    MON_PIV = (6.8, -2.0)
    KS_HINGE = (11.0, 348.0)
    KS_LEN = 339.0
    def ks_angle(theta_deg):
        th = math.radians(theta_deg); hy = KS_HINGE[0] - MON_PIV[0]; hz = KS_HINGE[1] - MON_PIV[1]
        val = (hz * math.cos(th) - hy * math.sin(th)) / KS_LEN
        return math.degrees(th + math.acos(max(-1.0, min(1.0, val))))
    KS_OPEN = ks_angle(MON_TILT)

    WALL_IMG = None
    if os.path.exists(WALL):
        try: WALL_IMG = bpy.data.images.load(WALL)
        except Exception as e: log("Bildschirmbild: " + repr(e))

    def build_monitor(name):
        R = root(name)
        MB = empty(name + "_Koerper", (0, 0, 0), R)
        depth = 30.0
        ZC = MON_H / 2
        bm = bmesh.new(); prism_bm(bm, rcham(MON_W, MON_H, 4.0), 0, 7.0, 'Y', (0, 0, ZC)); mk(name + "_Rahmen", bm, M["graphit"], MB)
        bm = bmesh.new(); prism_bm(bm, rcham(MON_W - 1.0, MON_H - 1.0, 3.6), -0.6, 0.2, 'Y', (0, 0, ZC)); mk(name + "_Glas", bm, M["glas"], MB)

        scr = bpy.data.materials.new(name + "_Bild")
        scr.use_nodes = True
        nt_ = scr.node_tree
        bb = nt_.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1)
        bb.inputs["Roughness"].default_value = 0.08
        tc = nt_.nodes.new("ShaderNodeTexCoord")
        sp = nt_.nodes.new("ShaderNodeSeparateXYZ")
        nt_.links.new(tc.outputs["Generated"], sp.inputs[0])
        if WALL_IMG is not None:
            cb = nt_.nodes.new("ShaderNodeCombineXYZ")
            nt_.links.new(sp.outputs["X"], cb.inputs["X"])
            nt_.links.new(sp.outputs["Z"], cb.inputs["Y"])
            ti = nt_.nodes.new("ShaderNodeTexImage")
            ti.image = WALL_IMG
            ti.extension = 'EXTEND'
            nt_.links.new(cb.outputs[0], ti.inputs["Vector"])
            col_ = ti.outputs["Color"]
        else:
            cr = nt_.nodes.new("ShaderNodeValToRGB")
            nt_.links.new(sp.outputs["Z"], cr.inputs[0])
            cr.color_ramp.elements[0].color = (0.010, 0.016, 0.030, 1)
            cr.color_ramp.elements[1].color = (0.10, 0.12, 0.17, 1)
            col_ = cr.outputs[0]
        nt_.links.new(col_, bb.inputs["Emission Color"])
        bb.inputs["Emission Strength"].default_value = 0.0
        LEDS[name + "_Bild"] = scr

        bm = bmesh.new(); prism_bm(bm, rcham(596.7, 335.7, 0.5), -0.7, -0.62, 'Y', (0, 0, ZC + 6.0)); mk(name + "_Bildflaeche", bm, scr, MB)

        rings = [(rcham(404, 250, 12), 7.0), (rcham(404, 250, 12), depth - 2.0), (rcham(400, 246, 10.3), depth)]
        bm = bmesh.new(); faces = loft_bm(bm, rings, 'Y', (0, 0, ZC - 10.0)); nside = len(rings[0][0])
        for i in range(nside, 2 * nside): faces[i].material_index = 1
        for i in range(nside):
            if i % 2 == 1: faces[i].material_index = 1
        mk(name + "_Ruecken", bm, [M["graphit"], M["facette"]], MB)

        sz = ZC + 40.0
        bm = bmesh.new()
        for sx_ in (-1, 1): prism_bm(bm, rround(50, 6.0, 2.5, 6, sx_ * 215.0, 3.8), -2.0, 0.0)
        mk(name + "_Fuesse", bm, M["gummi"], MB)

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
        for sx_ in (-1, 1):
            box_bm(bm, sx_ * 220.0 - 13.0, sx_ * 220.0 - 8.4, 7.0, 15.0, hz - 7.0, hz + 7.0)
            box_bm(bm, sx_ * 220.0 + 8.4, sx_ * 220.0 + 13.0, 7.0, 15.0, hz - 7.0, hz + 7.0)
        mk(name + "_Gelenkboecke", bm, [M["facette"]], MB)
        MB.location = (0, -MON_PIV[0] * MM, -MON_PIV[1] * MM)
        R["depth"] = depth; R["sz"] = sz
        MON[name] = (MB, KS)
        return R

    # ================= Sets bauen und platzieren (x in Metern je Szene) =================
    SET = {
        "A": 0.0,
        "B": 6.0,
        "C": 12.0,
        "D": 18.0,
        "E": 24.0,
        "F": 32.0,
        "G": 40.0,
        "H": 48.0,
        "K": 60.0,
    }
    def put(o, sx, x=0.0, y=0.0, z=0.0, rot=(0, 0, 0)):
        o.location = (sx + x * MM, y * MM, z * MM)
        o.rotation_euler = rot

    OBJ = bpy.data.objects
    SLAB_ROT = (math.radians(-90), math.radians(180), 0)
    TILT = (-math.radians(MON_TILT), 0, 0)

    # A: Intro – SlabDock V17 + Slab V17
    A_d = build_slabdock_v17("A_Dock")
    A_s = build_slab_v17("A_Slab")
    put(A_d, SET["A"])
    put(A_s, SET["A"], z=18.2)

    # B: Slab V17 Compute Node (Drehteller, leicht links versetzt fuer die rechte Gaming-/LSFG-Tafel!)
    B_s = build_slab_v17("B_Slab")
    put(B_s, SET["B"], x=-45.0, z=1.2)

    # C: Vereinfachter Failsafe V17 (Deckel hebt ab -> zeigt festen 3S1P-LiPo SlabBatt_3S + TI BQ25792, KEINE Supercaps!)
    C_s = build_slab_v17("C_Slab", inside=True)
    put(C_s, SET["C"], x=-48.0, z=1.2)

    # D: Slab V17 Explosionsansicht (mittig zwischen linken und rechten Callout-Spalten)
    D_s = build_slab_v17("D_Slab", inside=True)
    put(D_s, SET["D"], z=5.0)

    # E: SlabLink V17 (Samtec SEARAY 80p USB4 40G P2P + 48V/18A mPOWER) – Makro links & Slab-auf-Slab-Stapel Mitte
    E_d  = build_slabdock_v17("E_Dock")
    E_s1 = build_slab_v17("E_Slab1", logo="SLAB 1")
    E_s2 = build_slab_v17("E_Slab2", logo="SLAB 2")
    put(E_d,  SET["E"], x=-10.0, y=20.0, z=0.0)
    put(E_s1, SET["E"], x=-10.0, y=20.0, z=95.0)
    put(E_s2, SET["E"], x=-10.0, y=20.0, z=210.0)
    # Detailliertes vergroessertes SlabLink_V17 Praesentations-Board vorne links im Bild
    E_sl = build_slablink_module("E_SlabLink_Hero", None, cx=0.0, cy=0.0, z0=0.0, detailed=True)
    E_sl.scale = (1.75, 1.75, 1.75)
    put(E_sl, SET["E"], x=-155.0, y=-75.0, z=48.0, rot=(math.radians(42), math.radians(-6), math.radians(16)))

    # F: Kompaktes Dual-V100-SXM2-Chip-Dock (215x195x68 mm, 2,85 L) & Single-V100-SXM2-Chip-Dock (185x125x60 mm)
    F_dual   = build_dual_sxm2_dock("F_Dual_SXM2")
    F_single = build_single_sxm2_dock("F_Single_SXM2")
    F_dock   = build_slabdock_v17("F_Dock")
    F_slab   = build_slab_v17("F_Slab")
    put(F_dual,   SET["F"], x=-175.0, y=10.0, z=0.0)
    put(F_single, SET["F"], x=45.0,   y=-15.0, z=0.0)
    put(F_dock,   SET["F"], x=-30.0,  y=175.0, z=0.0)
    put(F_slab,   SET["F"], x=-30.0,  y=175.0, z=18.2)

    # G: Explosionsansicht des kompakten Dual-V100-SXM2-Chip-Docks (7 Ebenen!)
    G_dual = build_dual_sxm2_dock("G_Dual_SXM2")
    put(G_dual, SET["G"], x=0.0, y=0.0, z=0.0)

    # H: Slab Display 27" 4K (Klappstaender klappt aus, Slab dockt hinten an) + Dual-V100-SXM2-Cluster
    H_mon  = build_monitor("H_Mon")
    H_slab = build_slab_v17("H_Slab")
    H_dual = build_dual_sxm2_dock("H_Dual_SXM2")
    put(H_mon,  SET["H"], x=-130.0, y=30.0, z=0.0)
    attach(H_slab, MON["H_Mon"][0], (0, H_mon["depth"] + 0.6, H_mon["sz"]), SLAB_ROT)
    put(H_dual, SET["H"], x=255.0, y=-55.0, z=0.0, rot=(0, 0, math.radians(-16)))

    # K: Komplette Slab V17 Familie (links/mittig in 3 sauberen Spalten, rechts Platz fuer die V17-Privat-Preistafel!)
    K_mon  = build_monitor("K_Mon")
    K_ms   = build_slab_v17("K_SlabMon")
    put(K_mon, SET["K"], x=-210.0, y=180.0, rot=TILT)
    MON["K_Mon"][1].rotation_euler.x = math.radians(KS_OPEN)
    attach(K_ms, MON["K_Mon"][0], (0, K_mon["depth"] + 0.6, K_mon["sz"]), SLAB_ROT)

    # Spalte 1 (links): SlabDock V17 + 2 gestapelte Slabs (SlabLink V17 Stack!) + Slab Mini davor
    K_dock = build_slabdock_v17("K_Dock")
    K_s1   = build_slab_v17("K_Slab1", logo="SLAB 1")
    K_s2   = build_slab_v17("K_Slab2", logo="SLAB 2")
    K_mini = build_mini("K_Mini")
    put(K_dock, SET["K"], x=-500.0, y=-90.0, z=0.0)
    put(K_s1,   SET["K"], x=-500.0, y=-90.0, z=18.2)
    put(K_s2,   SET["K"], x=-500.0, y=-90.0, z=41.4)
    put(K_mini, SET["K"], x=-500.0, y=-265.0, z=1.2)

    # Spalte 2 (Mitte, komplett frei sichtbar!): Dual-V100-SXM2-Chip-Dock (215x195x68 mm)
    # Spalte 3 (rechts-Mitte): Single-V100-SXM2-Chip-Dock hinten + Slab Max davor
    K_dual   = build_dual_sxm2_dock("K_Dual_SXM2")
    K_single = build_single_sxm2_dock("K_Single_SXM2")
    K_max    = build_max("K_Max")
    put(K_dual,   SET["K"], x=-235.0, y=-135.0, z=0.0)
    put(K_single, SET["K"], x=15.0,   y=-80.0,  z=0.0)
    put(K_max,    SET["K"], x=15.0,   y=-255.0, z=1.2)

    log(f"Alle V17-Sets A..K gebaut ({time.time() - t0:.1f} s), {len(sc.objects)} Objekte")

    # Ursprungs-GLB-Meshes ausblenden & alle FONT-Objekte in Meshes umwandeln
    for o in inner:
        o.hide_render = True
        o.hide_viewport = True
    bpy.context.view_layer.update()
    dg_ = bpy.context.evaluated_depsgraph_get()
    n_txt = 0
    for ob in [o for o in sc.objects if o.type == 'FONT']:
        me_ = bpy.data.meshes.new_from_object(ob.evaluated_get(dg_), preserve_all_data_layers=False, depsgraph=dg_)
        mo = bpy.data.objects.new(ob.name + "_Netz", me_)
        sc.collection.objects.link(mo)
        mo.parent = ob.parent
        mo.matrix_parent_inverse = ob.matrix_parent_inverse.copy()
        mo.matrix_basis = ob.matrix_basis.copy()
        bpy.data.objects.remove(ob, do_unlink=True)
        n_txt += 1
    bpy.context.view_layer.update()

    INNER_N = {o.name for o in inner}
    SET_OF = {}
    for ob in sc.objects:
        if ob.type != 'MESH' or ob.name == "Studioboden" or ob.name in INNER_N:
            continue
        x_ = ob.matrix_world.translation.x
        SET_OF[ob.name] = min(SET, key=lambda k: abs(SET[k] - x_))

    def show_only(k_):
        for ob in sc.objects:
            s_ = SET_OF.get(ob.name)
            if s_ is not None:
                ob.hide_render = (s_ != k_)

    log(f"Schrift in Netze: {n_txt}; {len(SET_OF)} Objekte je Szene zugeordnet")

    # ================= Studio: helle, warmgraue Hohlkehle (wie V12) =================
    me = bpy.data.meshes.new("Studioboden")
    bm = bmesh.new()
    prof = [(-12.0, 0.0), (2.5, 0.0)] + [
        (2.5 + math.sin(math.radians(a)) * 1.5, 1.5 - math.cos(math.radians(a)) * 1.5) for a in range(6, 91, 6)
    ] + [(4.0, 6.0)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-8.0, 80.0)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me)
    bm.free()
    cyc = bpy.data.objects.new("Studioboden", me)
    sc.collection.objects.link(cyc)
    for p in me.polygons:
        p.use_smooth = True
    fm = mat("Studioboden", (0.088, 0.087, 0.085), rough=0.70, spec=0.10)
    me.materials.append(fm)
    try:
        nt_ = fm.node_tree
        bb_ = nt_.nodes["Principled BSDF"]
        geo = nt_.nodes.new("ShaderNodeNewGeometry")
        sp_ = nt_.nodes.new("ShaderNodeSeparateXYZ")
        ab = nt_.nodes.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'
        mr_ = nt_.nodes.new("ShaderNodeMapRange"); mr_.interpolation_type = 'SMOOTHERSTEP'
        mr_.inputs["From Min"].default_value = 0.7
        mr_.inputs["From Max"].default_value = 2.7
        mr_.inputs["To Min"].default_value = 1.0
        mr_.inputs["To Max"].default_value = 0.22
        mul = nt_.nodes.new("ShaderNodeVectorMath"); mul.operation = 'SCALE'
        mul.inputs[0].default_value = (0.088, 0.087, 0.085)
        nt_.links.new(geo.outputs["Position"], sp_.inputs[0])
        nt_.links.new(sp_.outputs["Y"], ab.inputs[0])
        nt_.links.new(ab.outputs[0], mr_.inputs["Value"])
        nt_.links.new(mr_.outputs["Result"], mul.inputs["Scale"])
        nt_.links.new(mul.outputs["Vector"], bb_.inputs["Base Color"])
    except Exception as e:
        log("Bodenverlauf: " + repr(e))

    w = bpy.data.worlds.new("Studio")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs[1].default_value = 0.12
    try:
        hdr = os.path.join(bpy.utils.system_resource('DATAFILES'), "studiolights", "world", "studio.exr")
        tex = nt.nodes.new("ShaderNodeTexEnvironment")
        tex.image = bpy.data.images.load(hdr)
        nt.links.new(tex.outputs[0], bg.inputs[0])
        lp = nt.nodes.new("ShaderNodeLightPath")
        bg2 = nt.nodes.new("ShaderNodeBackground")
        bg2.inputs[0].default_value = (0.016, 0.016, 0.017, 1)
        bg2.inputs[1].default_value = 1.0
        mx = nt.nodes.new("ShaderNodeMixShader")
        outw = nt.nodes["World Output"]
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(bg.outputs[0], mx.inputs[1])
        nt.links.new(bg2.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], outw.inputs["Surface"])
    except Exception as e:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1)
        log("HDRI fehlt: " + repr(e))

    RIG = empty("Lichtrig")
    ORIG = empty("Lichtziel", (0, 0, 0.03), RIG)
    LIGHTS = []
    def area(name, rel, size, power, shape='SQUARE', size_y=None):
        d = bpy.data.lights.new(name, 'AREA')
        d.shape = shape
        d.size = size
        d.energy = power
        if size_y: d.size_y = size_y
        for k_, v_ in (("use_shadow_jitter", True), ("shadow_jitter_overblur", 10.0)):
            try: setattr(d, k_, v_)
            except Exception: pass
        o = bpy.data.objects.new(name, d)
        sc.collection.objects.link(o)
        o.parent = RIG
        o.location = rel
        c = o.constraints.new('TRACK_TO')
        c.target = ORIG
        c.track_axis = 'TRACK_NEGATIVE_Z'
        c.up_axis = 'UP_Y'
        LIGHTS.append((d, power))
        return o

    area("Licht_Haupt", (0.45, -0.65, 0.75), 0.7, 9.5)
    area("Licht_Oben", (0.0, -0.05, 1.05), 1.4, 4.5, 'RECTANGLE', 0.6)
    area("Licht_Kante_hinten", (0.0, 0.85, 0.45), 1.8, 11.5, 'RECTANGLE', 0.35)
    area("Licht_Kante_links", (-0.85, 0.25, 0.28), 0.9, 8.5, 'RECTANGLE', 0.22)
    area("Licht_Kante_rechts", (0.85, 0.3, 0.28), 0.9, 7.5, 'RECTANGLE', 0.22)
    area("Licht_Fuell", (-0.7, -0.5, 0.35), 0.9, 3.0)

    # ================= Animation (9 3D-Szenen A..K, zusammen 1530 Frames = 51.0 s + Szene P 9.0 s + Ende 4.0 s = 64.0 s) =================
    def key(obj, p, frame, value):
        setattr(obj, p, value)
        obj.keyframe_insert(p, frame=frame)

    CONST = []
    def key_const(obj, p, frame, value):
        setattr(obj, p, value)
        obj.keyframe_insert(p, frame=frame)
        CONST.append((obj, p, frame))

    def V(sx, x, y, z):
        return (sx + x, y, z)

    SHOTS = [
        ("A", 1,    135),   # 4.5 s: Intro – Slab V17 auf SlabDock V17
        ("B", 136,  285),   # 5.0 s: Slab V17 Compute Node & Multi-GPU Gaming (LSFG 3.1)
        ("C", 286,  450),   # 5.5 s: Vereinfachter interner Failsafe (SlabBatt_3S + TI BQ25792, ohne Supercaps)
        ("D", 451,  630),   # 6.0 s: Slab V17 Explosionsansicht (mit 8 Callouts)
        ("E", 631,  810),   # 6.0 s: SlabLink V17 (Samtec SEARAY 80p USB4 40G P2P) Makro & Slab-auf-Slab-Stapeln
        ("F", 811,  990),   # 6.0 s: Kompaktes Dual- & Single-V100-SXM2-Chip-Dock (Geschlossen & Vergleich)
        ("G", 991,  1200),  # 7.0 s: Explosionsansicht Dual-V100-SXM2-Chip-Dock (7 Ebenen + Callouts!)
        ("H", 1201, 1350),  # 5.0 s: Slab Display 27" 4K + Dual-V100-SXM2 KI-/Render-Cluster
        ("K", 1351, 1530),  # 6.0 s: Komplette Slab-V17-Familie + Privat-Bestellpreise
    ]
    sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]
    sc.render.fps = 30

    RIGS = {"A": 1.0, "B": 1.05, "C": 1.2, "D": 1.35, "E": 1.15, "F": 1.45, "G": 1.45, "H": 2.3, "K": 2.45}
    for k_, a, b in SHOTS:
        s_ = RIGS[k_]
        key_const(RIG, "location", a, (SET[k_], 0, 0))
        key_const(RIG, "scale", a, (s_, s_, s_))
        for d, pw in LIGHTS:
            key_const(d, "energy", a, pw * s_ * s_)
            spec_ = {"H": {"Licht_Haupt": 0.30, "Licht_Oben": 0.5}, "K": {"Licht_Haupt": 0.45}}.get(k_, {}).get(d.name, 1.0)
            try: key_const(d, "specular_factor", a, spec_)
            except Exception: pass

    # B: Slab V17 dreht sich auf dem Studiotisch (zeigt Front, Abluft-Lamellen, Rueckseite & SlabLink-Top-Fenster)
    key(B_s, "rotation_euler", 136, (0, 0, math.radians(28)))
    key(B_s, "rotation_euler", 285, (0, 0, math.radians(-145)))

    # C: Deckel hebt ab und gibt den Blick auf den vereinfachten internen 3S1P-LiPo Failsafe (ohne Supercaps!) frei
    CP = PARTS["C_Slab"]
    C_lg = CP["LG"]
    for f, v in ((286, (0, 0, 0)), (305, (0, 0, 0)), (345, (0, 0.080, 0.068)), (415, (0, 0.080, 0.068)), (442, (0, 0, 0))):
        key(C_lg, "location", f, v)

    # D: Slab V17 Explosionsansicht (Boden, Luefter, Platine, LiPo-Failsafe, SlabLink V17, Kuehler, Deckel)
    DP = PARTS["D_Slab"]
    EXP_D = [
        ("BG",       -34.0, 468, 510),
        ("Luefter",  -16.0, 474, 516),
        ("lipo",      28.0, 478, 520),
        ("slablink",  46.0, 482, 524),
        ("Kuehlung",  64.0, 486, 528),
        ("LG",       104.0, 490, 534),
    ]
    for k_, dz, f0, f1 in EXP_D:
        ob = DP[k_]
        base = tuple(ob.location)
        key(ob, "location", 451, base)
        key(ob, "location", f0, base)
        key(ob, "location", f1, (base[0], base[1], base[2] + dz * MM))
    D_LIFT = 45.0
    for f, z in ((451, 5.0), (465, 5.0), (510, D_LIFT)):
        key(D_s, "location", f, (SET["D"], 0, z * MM))

    # E: Slab #1 senkt sich auf SlabDock V17, danach stapelt sich Slab #2 direkt auf Slab #1 via SlabLink V17!
    for f, z in ((631, 95.0), (645, 95.0), (685, 18.2), (810, 18.2)):
        key(E_s1, "location", f, V(SET["E"], -10.0 * MM, 20.0 * MM, z * MM))
    for f, z in ((631, 210.0), (695, 210.0), (745, 41.4), (810, 41.4)):
        key(E_s2, "location", f, V(SET["E"], -10.0 * MM, 20.0 * MM, z * MM))
    # Das vergrößerte SlabLink_V17 Hero-Modul vorne links dreht sich leicht, damit die 80p SEARAY Goldpins schimmern
    key(E_sl, "rotation_euler", 631, (math.radians(42), math.radians(-8), math.radians(10)))
    key(E_sl, "rotation_euler", 810, (math.radians(38), math.radians(4), math.radians(22)))

    # G: Explosionsansicht des kompakten Dual-V100-SXM2-Chip-Docks (7 Ebenen!)
    GP = PARTS["G_Dual_SXM2"]
    EXP_G = [
        ("pcb",     36.0, 1012, 1060),
        ("sxm",     72.0, 1018, 1068),
        ("hs",     110.0, 1024, 1076),
        ("shroud", 150.0, 1030, 1084),
        ("fan",    184.0, 1036, 1092),
        ("lid",    220.0, 1042, 1100),
    ]
    for k_, dz, f0, f1 in EXP_G:
        ob = GP[k_]
        base = tuple(ob.location)
        key(ob, "location", 991, base)
        key(ob, "location", f0, base)
        key(ob, "location", f1, (base[0], base[1], base[2] + dz * MM))

    # H: Slab Display 27" 4K – Klappstaender klappt aus, Display neigt sich, Slab dockt hinten an, Bildschirm leuchtet auf
    MB_H, KS_H = MON["H_Mon"]
    for f, a_ in ((1201, 0.0), (1220, 0.0), (1250, KS_OPEN)):
        key(KS_H, "rotation_euler", f, (math.radians(a_), 0, 0))
    for f, a_ in ((1201, 0.0), (1250, 0.0), (1280, -MON_TILT)):
        key(H_mon, "rotation_euler", f, (math.radians(a_), 0, 0))
    y0_h = (H_mon["depth"] + 0.6) * MM
    z0_h = H_mon["sz"] * MM
    for f, dy_, dz_ in ((1201, 0.055, 0.420), (1278, 0.055, 0.420), (1304, 0.045, 0.0), (1318, 0.0, 0.0)):
        key(H_slab, "location", f, (0, y0_h + dy_, z0_h + dz_))
    b_h = LEDS["H_Mon_Bild"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v in ((1201, 0.0), (1316, 0.0), (1338, 2.0)):
        b_h.default_value = v
        b_h.keyframe_insert("default_value", frame=f)

    LEDS["K_Mon_Bild"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0

    # ================= Kameras =================
    CAMS = {}
    def camera(k_, lens, fstop, keys, sx=None):
        sx = SET[k_] if sx is None else sx
        cd = bpy.data.cameras.new("Kamera_" + k_)
        cd.lens = lens
        cd.sensor_width = 36
        cd.clip_start = 0.005
        cd.clip_end = 60
        cam = bpy.data.objects.new("Kamera_" + k_, cd)
        sc.collection.objects.link(cam)
        tgt = empty("Ziel_" + k_)
        tr = cam.constraints.new('TRACK_TO')
        tr.target = tgt
        tr.track_axis = 'TRACK_NEGATIVE_Z'
        tr.up_axis = 'UP_Y'
        cd.dof.use_dof = fstop > 0
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = max(fstop, 1.0)
        for item in keys:
            f, loc, tg = item[0], item[1], item[2]
            kf = key_const if (len(item) > 3 and item[3]) else key
            kf(cam, "location", f, V(sx, *loc))
            kf(tgt, "location", f, V(sx, *tg))
        CAMS[k_] = cam
        return cam

    # A: Intro – Slab V17 auf SlabDock V17
    camera("A", 62, 5.6, [
        (1,   (-0.34, -0.50, 0.115), (0.0, 0.0, 0.020)),
        (135, (0.24,  -0.52, 0.145), (0.01, 0.0, 0.022)),
    ])
    # B: Slab V17 Compute Node (Ziel leicht rechts -> Slab links/mittig, rechts Platz fuer Gaming-/LSFG-Tafel!)
    camera("B", 68, 5.6, [
        (136, (0.02, -0.62, 0.165), (0.015, 0.0, 0.012)),
        (285, (0.00, -0.60, 0.175), (0.015, 0.0, 0.012)),
    ])
    # C: Vereinfachter interner Failsafe V17 (Ziel leicht rechts -> offener Slab links/mittig, rechts Tafel C2!)
    camera("C", 44, 8.0, [
        (286, (0.10, -0.48, 0.39), (0.020, 0.01, 0.024)),
        (450, (0.02, -0.46, 0.41), (0.020, 0.01, 0.026)),
    ])
    # D: Slab V17 Explosionsansicht (Kamera steht ab Frame 534 fuer exakte Callout-Linien!)
    camera("D", 45, 0, [
        (451, (0.36, -0.45, 0.20), (0.0, 0.0, 0.030)),
        (534, (0.42, -0.52, 0.30), (0.005, 0.0, 0.092)),
        (630, (0.42, -0.52, 0.30), (0.005, 0.0, 0.092)),
    ])
    # E: SlabLink V17 Makro & direktes Slab-auf-Slab-Stapeln (Rechts Platz fuer Tafel E2!)
    camera("E", 45, 0, [
        (631, (-0.34, -0.60, 0.25), (0.015, -0.01, 0.048)),
        (745, (-0.28, -0.56, 0.21), (0.020, -0.01, 0.042)),
        (810, (-0.24, -0.55, 0.20), (0.020, -0.01, 0.040)),
    ])
    # F: Kompakte Dual- & Single-V100-SXM2-Chip-Docks (Links/Mitte, rechts Platz fuer Tafel F2!)
    camera("F", 46, 6.3, [
        (811, (-0.38, -0.66, 0.30), (0.04, 0.03, 0.038)),
        (990, (0.28,  -0.66, 0.32), (0.02, 0.02, 0.038)),
    ])
    # G: Explosionsansicht Dual-V100-SXM2-Chip-Dock (Kamera steht ab Frame 1100 fuer exakte Callout-Linien!)
    camera("G", 44, 0, [
        (991,  (0.42, -0.56, 0.22), (0.0, 0.0, 0.038)),
        (1100, (0.54, -0.68, 0.38), (0.0, 0.0, 0.132)),
        (1200, (0.54, -0.68, 0.38), (0.0, 0.0, 0.132)),
    ])
    # H: Slab Display 27" 4K + Dual-V100-SXM2-Dock (von hinten/seitlich beim Andocken nach vorn!)
    camera("H", 40, 0, [
        (1201, (-0.95, 1.05, 0.42), (-0.08, 0.05, 0.16)),
        (1285, (-0.75, 1.15, 0.48), (-0.05, 0.08, 0.17)),
        (1320, (0.95,  0.10, 0.42), (0.08,  0.02, 0.16)),
        (1350, (0.12, -1.45, 0.40), (0.14,  0.0,  0.16)),
    ])
    # K: Komplette Slab-V17-Familie (Familie links/mittig, rechts Platz fuer die V17-Preistafel!)
    camera("K", 40, 0, [
        (1351, (-0.18, -1.48, 0.44), (-0.02, -0.02, 0.11)),
        (1440, (-0.08, -1.50, 0.48), (0.00,  -0.02, 0.115)),
        (1530, (0.00,  -1.54, 0.50), (0.02,  -0.02, 0.12)),
    ])

    for k_, a, b in SHOTS:
        m_ = sc.timeline_markers.new("Szene_" + k_, frame=a)
        m_.camera = CAMS[k_]
    sc.camera = CAMS["A"]

    CAMOBJ = set(CAMS.values()) | {OBJ["Ziel_" + k_] for k_ in CAMS}
    for ob in list(bpy.data.objects) + list(bpy.data.lights) + list(bpy.data.materials):
        ad = getattr(ob, "animation_data", None)
        if ob.__class__.__name__ == "Material":
            ad = ob.node_tree.animation_data if ob.node_tree else None
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                for kp in c_.keyframe_points:
                    if ob in CAMOBJ:
                        kp.interpolation = 'BEZIER'
                    else:
                        kp.interpolation = 'SINE'
                        kp.easing = 'EASE_IN_OUT'
    for obj, p, frame in CONST:
        ad = obj.animation_data
        if ad and ad.action:
            for c_ in ad.action.fcurves:
                if c_.data_path == p:
                    for kp in c_.keyframe_points:
                        if int(round(kp.co[0])) == frame:
                            kp.interpolation = 'CONSTANT'

    # ================= Render-Einstellungen (Blender 4.4 EEVEE Next, 2560 x 1440, AgX) =================
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 2560, 1440, PCT
    for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            r.engine = e
            break
        except Exception:
            pass
    try: r.filter_size = 1.25
    except Exception: pass

    ee = sc.eevee
    for k_, v in (
        ("taa_render_samples", SAMPLES),
        ("use_raytracing", True),
        ("ray_tracing_method", 'SCREEN'),
        ("use_shadows", True),
        ("shadow_ray_count", 3),
        ("shadow_step_count", 10),
        ("use_fast_gi", True),
        ("fast_gi_method", 'GLOBAL_ILLUMINATION'),
        ("fast_gi_resolution", '2'),
        ("fast_gi_step_count", 8),
    ):
        try: setattr(ee, k_, v)
        except Exception as e: log(f"eevee.{k_}: {e!r}")
    try:
        ee.ray_tracing_options.resolution_scale = '2'
        ee.ray_tracing_options.trace_max_roughness = 0.5
    except Exception as e:
        log(f"raytracing: {e!r}")

    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = 0.28

    # ================= 3D->2D Callout-Koordinaten fuer Szene D (Slab V17) & Szene G (Dual-V100-SXM2) =================
    LAB = {"D": [], "G": []}

    # Szene D bei Frame 580 (Kamera steht ab 534)
    sc.frame_set(580)
    sc.camera = CAMS["D"]
    bpy.context.view_layer.update()
    DOFF = {k_: dz for k_, dz, f0, f1 in EXP_D}
    D_ANCH = [
        ("deckel",   72.0, -30.0, 22.0, "LG"),
        ("kuehler",  80.0,  20.0, 18.5, "Kuehlung"),
        ("vc",      -62.0,  -6.0, 20.4, "Kuehlung"),
        ("slablink",-58.0,  36.0, 18.5, "slablink"),
        ("lipo",     14.0, -28.0, 17.4, "lipo"),
        ("platine", -64.0, -30.0, 17.0, None),
        ("luefter",  80.0, -40.0, 10.5, "Luefter"),
        ("boden",    30.0, -55.0,  1.0, "BG"),
    ]
    for key_, x_, y_, z_, g_ in D_ANCH:
        zz = D_LIFT + z_ + (DOFF[g_] if g_ else 0.0)
        u = world_to_camera_view(sc, CAMS["D"], Vector((SET["D"] + x_ * MM, y_ * MM, zz * MM)))
        LAB["D"].append({"key": key_, "x": float(u.x), "y": float(1.0 - u.y)})

    # Szene G bei Frame 1150 (Kamera steht ab 1100)
    sc.frame_set(1150)
    sc.camera = CAMS["G"]
    bpy.context.view_layer.update()
    GOFF = {k_: dz for k_, dz, f0, f1 in EXP_G}
    G_ANCH = [
        ("g_deckel",   45.0, -55.0, 66.0 + GOFF["lid"]),
        ("g_luefter", -18.0, -45.0, 54.0 + GOFF["fan"]),
        ("g_shroud",  -65.0, -35.0, 52.0 + GOFF["shroud"]),
        ("g_kuehler",  35.0, -43.0, 32.0 + GOFF["hs"]),
        ("g_sxm",     -55.0, -43.0, 16.5 + GOFF["sxm"]),
        ("g_carrier",  72.0, -35.0, 10.4 + GOFF["pcb"]),
        ("g_wanne",   -70.0, -75.0, 22.0),
    ]
    for key_, x_, y_, zz in G_ANCH:
        u = world_to_camera_view(sc, CAMS["G"], Vector((SET["G"] + x_ * MM, y_ * MM, zz * MM)))
        LAB["G"].append({"key": key_, "x": float(u.x), "y": float(1.0 - u.y)})

    json.dump(LAB, open(os.path.join(OUT, "v17_labels.json"), "w", encoding="utf-8"), indent=2)
    log("v17_labels.json geschrieben (D: %d Punkte, G: %d Punkte)" % (len(LAB["D"]), len(LAB["G"])))

    if SAVE:
        blend_path = os.path.join(OUT, "Slab_V17_Film.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        log("Blend gespeichert: " + blend_path)

    if MODE == "stills":
        r.image_settings.file_format = 'PNG'
        r.image_settings.color_depth = '8'
        for f in [int(x) for x in EXTRA.split(",") if x.strip()]:
            sc.frame_set(f)
            for k_, a, b in SHOTS:
                if a <= f <= b:
                    sc.camera = CAMS[k_]
                    show_only(k_)
            out_png = os.path.join(OUT, f"v17_{f:04d}.png")
            r.filepath = out_png
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            log(f"Standbild {f:04d} ({sc.camera.name}): {time.time() - t1:.1f} s -> {out_png}")

    elif MODE == "anim":
        ONLY = [x.strip() for x in EXTRA.split(",") if x.strip()] if EXTRA else None
        r.image_settings.file_format = 'FFMPEG'
        ff = r.ffmpeg
        ff.format = 'MPEG4'
        ff.codec = 'H264'
        ff.constant_rate_factor = 'PERC_LOSSLESS'
        ff.ffmpeg_preset = 'GOOD'
        ff.gopsize = 30
        ff.audio_codec = 'NONE'
        for k_, a, b in SHOTS:
            if ONLY and k_ not in ONLY:
                continue
            target_mp4 = os.path.join(OUT, f"v17_{k_}.mp4")
            if os.path.exists(target_mp4) and "neu" not in sys.argv:
                log(f"Szene {k_} schon vorhanden: {target_mp4}")
                continue
            sc.frame_start, sc.frame_end = a, b
            sc.camera = CAMS[k_]
            show_only(k_)
            for fn in os.listdir(OUT):
                if fn.startswith(f"v17_{k_}_") and fn.endswith(".mp4"):
                    os.remove(os.path.join(OUT, fn))
            r.filepath = os.path.join(OUT, f"v17_{k_}_")
            t1 = time.time()
            bpy.ops.render.render(animation=True)
            made = [fn for fn in os.listdir(OUT) if fn.startswith(f"v17_{k_}_") and fn.endswith(".mp4")]
            if made:
                os.replace(os.path.join(OUT, made[0]), target_mp4)
                log(f"Szene {k_}: {b - a + 1} Frames in {time.time() - t1:.1f} s -> {target_mp4}")
            else:
                log(f"Szene {k_}: FEHLER - keine MP4-Datei erzeugt")

except Exception:
    log("FEHLER\n" + traceback.format_exc())
    sys.exit(1)

log("Ende")
LOG.close()
