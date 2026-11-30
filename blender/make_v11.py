# Erzeugt slab_v11_film.py aus slab_v10_film.py: 1440p, 3D-Druck-Material (MJF PA12), schwarze Platinen,
# kein Leuchten, Dock und Slab detaillierter, realistischere Federstifte.
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"{n}x statt {count}x: {old[:70]!r}"
    s = s.replace(old, new)

s = s.replace("v10_", "v11_").replace("Slab_V10_Film", "Slab_V11_Film")
rep("# Blender 4.4: Slab V10 – Film in 4K:", "# Blender 4.4: Slab V11 – Film in 1440p (privater Nachbau, Gehäuse MJF-gedruckt, Platinen schwarz):")
rep('log("Blender " + bpy.app.version_string + " | V10 " + MODE + " " + EXTRA)', 'log("Blender " + bpy.app.version_string + " | V11 " + MODE + " " + EXTRA)')
rep("nz.inputs[\"Scale\"].default_value = 2600.0", "nz.inputs[\"Scale\"].default_value = 5200.0")
# Materialien: Gehäuse aus MJF-PA12 (schwarz gefärbt, kugelgestrahlt), Kanten dampfgeglättet statt Metall
rep('"graphit": mat("V9_Graphit", (0.019, 0.0195, 0.021), metal=0.35, rough=0.58, grain=0.35),      # grauschwarz, matt gestrahlt',
    '"graphit": mat("V11_PA12_MJF", (0.0105, 0.0105, 0.0115), metal=0.0, rough=0.6, grain=0.55, spec=0.36),   # MJF PA12 schwarz, gestrahlt')
rep('"facette": mat("V9_Facette", (0.07, 0.072, 0.077), metal=0.95, rough=0.2),                  # diamantgefräste Kante, dunkel',
    '"facette": mat("V11_PA12_geglaettet", (0.014, 0.0145, 0.016), metal=0.0, rough=0.3, spec=0.5),  # dampfgeglättete Fase')
rep('"pcb": mat("V9_Platine_schwarz", (0.012, 0.013, 0.014), rough=0.38, spec=0.5),',
    '"pcb": mat("V11_Platine_schwarz", (0.006, 0.0065, 0.007), rough=0.3, spec=0.5, coat=0.35),')
rep('"sxm": mat("V9_SXM2_Modul", (0.016, 0.045, 0.026), rough=0.4),', '"sxm": mat("V11_SXM2_Modul", (0.008, 0.011, 0.01), rough=0.32, coat=0.3),')
rep('"licht": mat("V9_Licht", (0.02, 0.02, 0.02), emis=(0.92, 0.95, 1.0)),', '"licht": mat("V11_Linse_aus", (0.012, 0.012, 0.013), rough=0.2, spec=0.6),')
rep('M["gruen"] = mat("V10_Platine_gruen", (0.02, 0.09, 0.05), rough=0.4)', 'M["gruen"] = M["pcb"]')
# keine Leuchtlinien: Linien bleiben als dunkle Fuge, nichts leuchtet
rep("""        m = M["licht"].copy(); m.name = "V9_Licht_" + key; LEDS[key] = m; return m""",
    """        m = M["licht"].copy(); m.name = "V11_Linse_" + key; LEDS[key] = m; return m""")
rep("""        m = LEDS.get(key_)
        if m: m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v""", """        return   # V11: keine Leuchten""")
rep("""        if b_.default_value == 0.0: b_.default_value = 2.0""", """        b_.default_value = 0.0""")
rep("""bb.inputs["Emission Strength"].default_value = 3.0
        bm = bmesh.new()
        for i in range(4): prism_bm(bm, circle(0.45, 12, 26.0 + i * 2.2, t / 2), -0.03, 0.2, 'Y', (0, 0, 0))""",
    """bb.inputs["Emission Strength"].default_value = 0.0; bb.inputs["Roughness"].default_value = 0.2
        bm = bmesh.new()
        for i in range(4): prism_bm(bm, circle(0.45, 12, 26.0 + i * 2.2, t / 2), -0.03, 0.2, 'Y', (0, 0, 0))""")
# Platine aus dem GLB: grüne Lötstoppmaske -> schwarz
rep("""    ITEMS = {}
    def root(name):""", """    n_pcb = 0
    for o in inner:
        for i_, ms in enumerate(o.material_slots):
            m_ = ms.material
            b_ = m_.node_tree.nodes.get("Principled BSDF") if (m_ and m_.use_nodes) else None
            if b_ is None: continue
            c_ = b_.inputs["Base Color"].default_value
            if c_[1] > c_[0] * 1.3 and c_[1] > c_[2] * 1.05 and c_[1] > 0.01: o.material_slots[i_].material = M["pcb"]; n_pcb += 1
    log("Platinen schwarz: %d Materialplätze ersetzt" % n_pcb)
    ITEMS = {}
    def root(name):""")
# Beschriftung (gravierte Schrift) an Rückseiten
rep("""    def disc_on(bm, cx, cy, z0, z1, r, n=24): return prism_bm(bm, circle(r, n, cx, cy), z0, z1)""",
    """    def disc_on(bm, cx, cy, z0, z1, r, n=24): return prism_bm(bm, circle(r, n, cx, cy), z0, z1)
    def legend(prefix, items, face_y, zrow, parent, size=1.5, back=True):
        \"\"\"Gravierte Anschlussbeschriftung über den Buchsen (Rückseite: Blick von +y).\"\"\"
        for txt_, x_ in items:
            text(txt_, size * MM, (x_ * MM, face_y * MM + (0.00003 if back else -0.00003), zrow * MM), M["gravur"], parent, spacing=1.15,
                 rot=(math.radians(90), 0, math.radians(180) if back else 0))""")
# Dock: Fuge, Ablagekontur, Lüftungsschlitze, Beschriftung, Taste ohne Glas
rep("""        port_cuts(c, ports, DD / 2, 3.0, zc)
        t = 5.8 if slim else 8.8; pz = (H - t) / 2""", """        port_cuts(c, ports, DD / 2, 3.0, zc)
        fz_ = 1.9 if slim else 3.1
        frame_bm(c, rcham(DW + 4, DD + 4, K + 1.2), rcham(DW - 1.0, DD - 1.0, K - 0.3), fz_, fz_ + 0.55)    # umlaufende Fuge
        frame_bm(c, rcham(SW + 2.6, SD + 2.6, SK + 0.8), rcham(SW + 1.8, SD + 1.8, SK + 0.5), H - 0.22, H + 1.0)   # Ablagekontur für den Slab
        nv = 19; vz = H * 0.52; vh_ = min(H * 0.42, 6.0)
        for i in range(nv): prism_bm(c, rround(1.6, vh_, 0.8, 3), -DW / 2 - 3, -DW / 2 + 2.4, 'X', (0, -36 + i * 4.0, vz))   # Luft für Lader links
        t = 5.8 if slim else 8.8; pz = (H - t) / 2""")
rep("""        port_inserts(name + "_hinten", ports, DD / 2, -1, zc, R)
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (DW / 2, 0, pz), (0, 0, math.radians(90)))""",
    """        port_inserts(name + "_hinten", ports, DD / 2, -1, zc, R)
        bm = bmesh.new()
        for i in range(nv): box_bm(bm, -DW / 2 + 2.0, -DW / 2 + 2.4, -36 + i * 4.0 - 0.8, -36 + i * 4.0 + 0.8, vz - vh_ / 2, vz + vh_ / 2)
        mk(name + "_Schlitz_Grund", bm, M["port"], R)
        lab = {"usbc": "USB4", "rund": "48 V", "hdmi": "HDMI", "usba": "USB"}
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in ports], DD / 2, zc + 1.7 + (1.3 if slim else 3.4),
               R, size=1.25 if slim else 1.6)
        text("SLAB DOCK", 0.0021 if slim else 0.0026, (-0.082, -DD / 2 * MM - 0.00003, H * 0.5 * MM), M["gravur"], R, spacing=1.4, rot=(math.radians(90), 0, 0))
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (DW / 2, 0, pz), (0, 0, math.radians(90)))""")
rep("""mk(name + "_Abhebetaste", bm, M["glas"], R)""", """mk(name + "_Abhebetaste", bm, M["graphit"], R)""")
rep("""camera("A", 60, 8.0, [(1, (-0.42, -0.50, 0.09), (0.0, 0.0, 0.022)), (150, (-0.16, -0.58, 0.12), (0.02, 0.0, 0.025))])""",
    """camera("A", 60, 8.0, [(1, (-0.42, -0.50, 0.09), (0.0, 0.0, 0.022)), (80, (-0.64, -0.10, 0.10), (0.0, 0.0, 0.02)), (150, (-0.50, 0.40, 0.11), (0.0, 0.02, 0.02))])""")
# Slab: Rückseite beschriften, Schrauben im Boden
rep("""        port_inserts(name + "_vorn", FRONT, -SD / 2, 1, zc, LG); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, LG)
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (11.75, -SD / 2, 10.4 if slim else 11.0))""",
    """        port_inserts(name + "_vorn", FRONT, -SD / 2, 1, zc, LG); port_inserts(name + "_hinten", rear, SD / 2, -1, zc, LG)
        lab = {"usba": "USB", "usbc": "USB4", "hdmi": "HDMI", "rj45": "2.5G", "ocu": "OCuLink"}; ls_ = 1.3 if slim else 1.5
        legend(name, [(lab[k_], x_) for k_, x_, w_, h_, r_ in rear if k_ != "rj45"], SD / 2, zc + 3.3 + 1.5, LG, size=ls_)
        for k_, x_, w_, h_, r_ in rear:
            if k_ == "rj45": legend(name, [("2.5G", x_)], SD / 2, max(zc - h_ / 2 - 1.4, 4.0 + ls_ / 2 + 0.3), LG, size=ls_)
        bm = bmesh.new()
        for sx_, sy_ in ((-99, -57), (99, -57), (-99, 57), (99, 57), (0, -57), (0, 57)):
            disc_on(bm, sx_, sy_, -0.03, 0.0, 2.3, 20)
        mk(name + "_Schrauben", bm, M["stahl"], R)
        sh_ = build_shaft(name + "_Schacht", slim); attach(sh_, R, (11.75, -SD / 2, 10.4 if slim else 11.0))""")
# Federstifte: Hülse mit Bund, Stößel mit runder Spitze
rep("""        mk(name + "_Huelsen", bm, M["gold"], R)""", """        for i in range(12):
            x = (i - 5.5) * 1.6; disc_on(bm, x, 1.3, 9.2, 9.45, 0.72, 16); disc_on(bm, x, 3.9, 9.2, 9.45, 0.72, 16)
        mk(name + "_Huelsen", bm, M["gold"], R)""")
rep("""            x = (i - 5.5) * 1.6; disc_on(bm, x, 1.3, 9.0, 12.2, 0.32, 14); disc_on(bm, x, 3.9, 9.0, 12.2, 0.32, 14)
        mk(name + "_Stoessel_Gold", bm, M["gold"], PL)""", """            x = (i - 5.5) * 1.6
            for yy in (1.3, 3.9):
                disc_on(bm, x, yy, 9.0, 12.05, 0.32, 14); disc_on(bm, x, yy, 12.05, 12.15, 0.27, 14); disc_on(bm, x, yy, 12.15, 12.22, 0.17, 12)
        mk(name + "_Stoessel_Gold", bm, M["gold"], PL)""")
# Kontaktraster 2,2 mm statt 1,6/1,3 mm: Mill-Max 0906 hat 1,83 mm Bund (Datenblatt), engeres Raster geht nicht
s = s.replace("(i - 5.5) * 1.6", "(i - 5.5) * 2.2")
rep("def foot10_bar(prefix, cx, cy, parent, rows=12, pitch=1.6):", "def foot10_bar(prefix, cx, cy, parent, rows=12, pitch=2.2):")
rep("def top_strip(prefix, cx, cy, ztop, parent, rows=12, pitch=1.6):", "def top_strip(prefix, cx, cy, ztop, parent, rows=12, pitch=2.2):")
rep('foot10_bar(prefix + "_ELink", 68.0, 54.0, parent, rows=15, pitch=1.3)', 'foot10_bar(prefix + "_ELink", 68.0, 54.0, parent, rows=15, pitch=2.2)')
# Tempo: Schrift in Netze wandeln, je Szene nur das eigene Set rendern
rep("""    for o in inner: o.hide_render = True; o.hide_viewport = True""", """    for o in inner: o.hide_render = True; o.hide_viewport = True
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
    log("Schrift in Netze: %d; %d Objekte je Szene zugeordnet" % (n_txt, len(SET_OF)))""")
rep("""                if a <= f <= b: sc.camera = CAMS["J2" if (k_ == "J" and f > 1800) else k_]""",
    """                if a <= f <= b: sc.camera = CAMS["J2" if (k_ == "J" and f > 1800) else k_]; show_only(k_)""")
rep("""            sc.frame_start, sc.frame_end = a, b; sc.camera = CAMS[k_]   # J2 übernimmt per Marker ab 1801""",
    """            sc.frame_start, sc.frame_end = a, b; sc.camera = CAMS[k_]; show_only(k_)   # J2 übernimmt per Marker ab 1801""")
# V11.1: V100 ohne Drosseln – Vapor Chamber, Push-Pull, GPU-Dock 250 mm tief, Max 90/70 mm
rep("""    def v100(prefix, parent, z0, fin_h, hs_parent, carrier=(180, 100), fans=3, fan_size=60.0, fan_y=-70.0, fin_y=(-48, 52), fan_z=None):""",
    """    def v100(prefix, parent, z0, fin_h, hs_parent, carrier=(180, 100), fans=3, fan_size=60.0, fan_y=-70.0, fin_y=(-48, 52), fan_z=None,
             fin_w=136.0, nfins=50, fin_t=0.5, vc=False, fin_mat=None):""")
rep("""        bm = bmesh.new()
        nf = 50
        for i in range(nf):
            x = -68 + i * (136 / (nf - 1)); box_bm(bm, x - 0.25, x + 0.25, fin_y[0], fin_y[1], zh + 6.0, zh + 6.0 + fin_h)
        mk(prefix + "_Kuehler_Lamellen", bm, M["alu"], hs_parent)""",
    """        zf = zh + 6.0
        if vc:   # Vapor Chamber verteilt die Wärme auf das ganze Lamellenpaket
            bm = bmesh.new(); box_bm(bm, -fin_w / 2 - 1, fin_w / 2 + 1, fin_y[0] - 1, fin_y[1] + 1, zh + 6.0, zh + 9.0); mk(prefix + "_Vapor_Chamber", bm, M["kupfer"], hs_parent); zf = zh + 9.0
        bm = bmesh.new()
        for i in range(nfins):
            x = -fin_w / 2 + i * (fin_w / (nfins - 1)); box_bm(bm, x - fin_t / 2, x + fin_t / 2, fin_y[0], fin_y[1], zf, zh + 6.0 + fin_h)
        mk(prefix + "_Kuehler_Lamellen", bm, fin_mat or M["alu"], hs_parent)""")
rep("""    def v100_group(name, R, z0, fin_h, carrier, fin_y, dy):
        VP = empty(name + "_V100", (0, 0, 0), R); HG = empty(name + "_Kuehlergruppe", (0, 0, 0), VP)
        v100(name, VP, z0, fin_h, HG, carrier=carrier, fans=0, fin_y=fin_y)""",
    """    def v100_group(name, R, z0, fin_h, carrier, fin_y, dy, **kw):
        VP = empty(name + "_V100", (0, 0, 0), R); HG = empty(name + "_Kuehlergruppe", (0, 0, 0), VP)
        v100(name, VP, z0, fin_h, HG, carrier=carrier, fans=0, fin_y=fin_y, **kw)""")
# Slab Max: 90 / 70 mm, 5 + 5 NF-A4x20 Push-Pull, Kupferlamellen auf Vapor Chamber
rep("""        zb = 18.0 if slim else 22.0; Hx = 64.0 if slim else 70.0""", """        zb = 18.0 if slim else 22.0; Hx = 70.0 if slim else 90.0""")
rep("""        c = bmesh.new(); gh = 36.0 if not slim else 34.0; zg = zt + 1.5 + 20.0""", """        c = bmesh.new(); gh = 50.0 if not slim else 36.0; zg = (zt + Hx) / 2 - 1.0""")
rep("""            VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (184, 104), (-34, 52), 0.0)
            for i in range(4): noctua(name + "_NF-A4x20_%d" % i, R, -66 + i * 44, -50.0, zt + 1.4 + 20.5, 40.0, 20.0)""",
    """            VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (184, 104), (-38, 38), 0.0, fin_w=198.0, nfins=99, fin_t=0.3, vc=True, fin_mat=M["kupfer"])
            fz_ = (zh + 9.0 + fin_top) / 2
            for i in range(5):
                noctua(name + "_NF-A4x20_vorn_%d" % i, R, (i - 2) * 40.0, -50.0, fz_, 40.0, 20.0)
                noctua(name + "_NF-A4x20_hinten_%d" % i, R, (i - 2) * 40.0, 50.0, fz_, 40.0, 20.0)""")
# GPU-Dock: 250 mm tief, Netzteil in eigener Kammer hinten, 4 + 4 NF-A6x25 (Slim 6 + 6 NF-A4x20)
rep("""        GW, GD, K = 246.0, 190.0, 8.0; Hg = 58.0 if slim else 78.0; split = 32.0 if slim else 44.0""",
    """        GW, GD, K = 246.0, 250.0, 8.0; Hg = 58.0 if slim else 78.0; split = 32.0 if slim else 44.0""")
rep("""            VP, HG = v100_group(name, R, z0, fin_top - zh - 6.0, (190, 96), (-48, 44), -13.0)
            if slim:
                for i in range(5): noctua(name + "_NF-A4x20_%d" % i, R, (i - 2) * 44, -GD / 2 + 13.5, 27.0, 40.0, 20.0)
            else:
                for i in range(3): noctua(name + "_NF-A6x25_%d" % i, R, (i - 1) * 66, -GD / 2 + 16.0, 36.0, 60.0, 25.0)
            bm = bmesh.new(); box_bm(bm, -100.1, 100.1, 35.0, 90.0, 4.0, 44.0); mk(name + "_HDPLEX_500W_GaN", bm, M["netzteil"], R)
            bm = bmesh.new()
            for i in range(14): box_bm(bm, -96 + i * 13.8, -92 + i * 13.8, 34.6, 35.0, 8.0, 40.0)
            mk(name + "_HDPLEX_Rippen", bm, M["alu"], R)""",
    """            if slim:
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
            bm = bmesh.new(); box_bm(bm, -120.0, 120.0, 60.5, 62.0, 3.0, 46.0); mk(name + "_Trennwand", bm, M["graphit"], R)""")
rep("""    jpair("Max", 206, 125, j_max, j_max); jpair("GPU-Dock", 246, 190, j_gd, j_gd)""", """    jpair("Max", 206, 125, j_max, j_max); jpair("GPU-Dock", 246, 250, j_gd, j_gd)""")
rep("""        for fn, slim, yfront in ((mk_n, False, -95.0), (mk_s, True, 140.0)):""", """        for fn, slim, yfront in ((mk_n, False, -95.0), (mk_s, True, 200.0)):""")
# 1440p
rep("r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, PCT", "r.resolution_x, r.resolution_y, r.resolution_percentage = 2560, 1440, PCT")
open(dst, "w", encoding="utf-8").write(s)
print("ok", len(s.splitlines()), "Zeilen")
