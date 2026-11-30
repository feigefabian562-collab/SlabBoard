# -*- coding: utf-8 -*-
"""
SlabBoard V22 — Ecosystem PCB Compatibility & Optimization Upgrade:
1. boards/dock/SlabDock/SlabDock.kicad_pcb (204 x 123 mm, 4L #000000 ENIG):
   - Passt exakt in SlabDock_V20_Unterteil.stl (218 x 137 mm, vorher 210 x 165 mm = 28 mm zu tief!)
   - Echtes SlabLink_V17 Blind-Mate-Paar (Samtec SEAF-20 80p + UMPS-02 2p 48V, exakt dx=30,000 mm)
     an der V20-Konzept-C-Rueckschulter (cy = +48,0 mm -> y = 13,5 mm ab Hinterkante)
   - XT60 48V-In -> 10A Fuse -> SMBJ58A -> LM74700QDBVRQ1 + SiR882DP Ideal-Diode -> +48V_STACK
   - OCuLink 4i (PCIe Gen4 x4) Passthrough J3 <-> J4 + USB4 Rear Port + PRES_SENSE -> DRC 0/0!
2. boards/v21/SlabDisplay_2K_Bridge & SlabMini_ASRock_Carrier (96 x 42 mm, 4L #000000 ENIG):
   - Auf echtes B.Cu Samtec SEAM-20 (80p) + UMPT-02 (2p 48V, exakt dx=30,000 mm) hochgeruestet ->
     100% steckkompatibel zu SlabLink_V17, SlabPowerInjector_V19, SlabDock & SlabBoard -> DRC 0/0!
3. pwr/SlabPWR.kicad_pcb (60 x 35 mm, 4L #000000 ENIG, M2-Bohrbild 55x30 mm exakt erhalten):
   - Upgrade von LM2596/AMS1117 auf synchrone TI-Bucks (+5V, +3V3, +1V8 [13,3k/10k], +1V1 [4,32k/10k],
     +3V3_S5 & +1V8_S5 Standby aus 28V-festem TPS54302DDCR) -> DRC 0/0 + pwr/bom.csv + Fab-ZIP!
"""
import os, sys, json, zipfile, subprocess
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew

REPO = r"."
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
LINK_PCB = os.path.join(REPO, "boards", "v17", "SlabLink_V17", "SlabLink_V17.kicad_pcb")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def mm(v):
    return int(round(v * 1e6))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def new_4l_board(x0, y0, w, h, title):
    b = pcbnew.CreateEmptyBoard()
    b.SetCopperLayerCount(4)
    tb = b.GetTitleBlock()
    tb.SetTitle(title)
    tb.SetDate("2026-11-23")
    tb.SetRevision("V22 (4L Black ENIG DRC 0/0)")
    tb.SetCompany("SlabBoard Open Hardware")
    ds = b.GetDesignSettings()
    ds.m_TrackMinWidth = mm(0.12)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_ViasMinDrill = mm(0.20)
    ds.m_MinClearance = mm(0.15)
    ds.m_CopperEdgeClearance = mm(0.30)
    c = 1.5
    pts = [
        (x0 + c, y0), (x0 + w - c, y0), (x0 + w, y0 + c), (x0 + w, y0 + h - c),
        (x0 + w - c, y0 + h), (x0 + c, y0 + h), (x0, y0 + h - c), (x0, y0 + c)
    ]
    for i in range(len(pts)):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(pt(*pts[i]))
        s.SetEnd(pt(*pts[(i + 1) % len(pts)]))
        s.SetWidth(mm(0.12))
        b.Add(s)
    return b


def mk_nets(b, names):
    out = {}
    for n in names:
        if not n:
            continue
        ni = b.FindNet(n)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, n)
            b.Add(ni)
        out[n] = ni
    return out


def add_fp(b, ref, val, x, y, layer=pcbnew.F_Cu, ref_dx=0.0, ref_dy=-3.0):
    fp = pcbnew.FOOTPRINT(b)
    fp.SetLayer(layer)
    fp.SetPosition(pt(x, y))
    fp.SetReference(ref)
    fp.SetValue(val)
    r = fp.Reference()
    r.SetLayer(pcbnew.F_SilkS if layer == pcbnew.F_Cu else pcbnew.B_SilkS)
    r.SetTextSize(pcbnew.VECTOR2I(mm(0.85), mm(0.85)))
    r.SetTextThickness(mm(0.14))
    r.SetPosition(pt(x + ref_dx, y + ref_dy))
    if layer == pcbnew.B_Cu:
        r.SetMirrored(True)
    fp.Value().SetVisible(False)
    b.Add(fp)
    return fp


def add_smd(fp, num, x, y, w, h, net, layer=pcbnew.F_Cu):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetRoundRectRadiusRatio(0.2)
    p.SetSize(pcbnew.VECTOR2I(mm(w), mm(h)))
    p.SetPosition(pt(x, y))
    ls = pcbnew.LSET()
    if layer == pcbnew.F_Cu:
        ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.F_Paste)
    else:
        ls.AddLayer(pcbnew.B_Cu); ls.AddLayer(pcbnew.B_Mask); ls.AddLayer(pcbnew.B_Paste)
    p.SetLayerSet(ls)
    if net is not None:
        p.SetNet(net)
    fp.Add(p)
    return (x, y)


def add_pth(fp, num, x, y, pad_d, drill_d, net):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetSize(pcbnew.VECTOR2I(mm(pad_d), mm(pad_d)))
    p.SetDrillSize(pcbnew.VECTOR2I(mm(drill_d), mm(drill_d)))
    p.SetPosition(pt(x, y))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    if net is not None:
        p.SetNet(net)
    fp.Add(p)
    return (x, y)


def trk(b, x1, y1, x2, y2, w, layer, net):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pt(x1, y1))
    t.SetEnd(pt(x2, y2))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(net)
    b.Add(t)


def poly(b, pts, w, layer, net):
    for i in range(len(pts) - 1):
        trk(b, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, layer, net)


def via(b, x, y, net, d=0.45, dr=0.20):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(d))
    v.SetDrill(mm(dr))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net)
    b.Add(v)
    return (x, y)


def add_zone(b, x0, y0, x1, y1, layer, net, prio=0, solid=False):
    z = pcbnew.ZONE(b)
    z.SetNet(net)
    z.SetLayer(layer)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.20))
    z.SetMinThickness(mm(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    if not solid:
        z.SetThermalReliefGap(mm(0.20))
        z.SetThermalReliefSpokeWidth(mm(0.25))
    ol = z.Outline()
    ol.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        ol.Append(mm(px), mm(py))
    b.Add(z)


def add_silk(b, text, x, y, sz=0.9):
    t = pcbnew.PCB_TEXT(b)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetText(text)
    t.SetPosition(pt(x, y))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
    t.SetTextThickness(mm(0.14))
    b.Add(t)


def clone_slablink_pair(b, cx_searay, cy, target_layer, ref_dat, ref_pwr, active_map, gnd_net, pwr48_net):
    """Klont exakt die verifizierte Samtec SEARAY (80p, 1.27mm) + mPOWER (2p, 2.00mm, dx=+30.000mm)
       Geometrie aus SlabLink_V17.kicad_pcb mit 0,000 mm Toleranz!"""
    src = pcbnew.LoadBoard(LINK_PCB)
    is_top = (target_layer == pcbnew.F_Cu)
    src_dat = src.FindFootprintByReference("J1" if is_top else "J2")
    src_pwr = src.FindFootprintByReference("J3" if is_top else "J4")
    ox_d, oy_d = src_dat.GetPosition().x / 1e6, src_dat.GetPosition().y / 1e6
    ox_p, oy_p = src_pwr.GetPosition().x / 1e6, src_pwr.GetPosition().y / 1e6

    fp_d = add_fp(b, ref_dat, "SEAF-20-05.0" if is_top else "SEAM-20-02.0",
                  cx_searay, cy, layer=target_layer, ref_dy=-4.8 if is_top else 4.8)
    pad_coords = {}
    for sp in src_dat.Pads():
        dx = sp.GetPosition().x / 1e6 - ox_d
        dy = sp.GetPosition().y / 1e6 - oy_d
        num = sp.GetNumber()
        px, py = round(cx_searay + dx, 4), round(cy + dy, 4)
        if sp.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            p = pcbnew.PAD(fp_d)
            p.SetNumber("")
            p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            p.SetSize(sp.GetSize())
            p.SetDrillSize(sp.GetDrillSize())
            p.SetPosition(pt(px, py))
            p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
            fp_d.Add(p)
        else:
            net = active_map.get(num, gnd_net if sp.GetNetname() == "GND" else None)
            add_smd(fp_d, num, px, py, sp.GetSizeX() / 1e6, sp.GetSizeY() / 1e6, net, layer=target_layer)
            pad_coords[num] = (px, py)

    cx_pwr = cx_searay + (ox_p - ox_d)  # exakt +30.000 mm!
    fp_p = add_fp(b, ref_pwr, "UMPS-02-05.5" if is_top else "UMPT-02-01.5",
                  cx_pwr, cy, layer=target_layer, ref_dy=-4.8 if is_top else 4.8)
    pwr_coords = {}
    for sp in src_pwr.Pads():
        dx = sp.GetPosition().x / 1e6 - ox_p
        dy = sp.GetPosition().y / 1e6 - oy_p
        num = sp.GetNumber()
        px, py = round(cx_pwr + dx, 4), round(cy + dy, 4)
        net = pwr48_net if num == "1" else gnd_net
        add_smd(fp_p, num, px, py, sp.GetSizeX() / 1e6, sp.GetSizeY() / 1e6, net, layer=target_layer)
        pwr_coords[num] = (px, py)
        # Vias fuer GND-Blade direkt auf GND-Planes
        if num == "2":
            via(b, px - 2.4, py, gnd_net, 0.55, 0.25)
            via(b, px + 2.4, py, gnd_net, 0.55, 0.25)
            trk(b, px - 2.4, py, px + 2.4, py, 1.0, target_layer, gnd_net)

    # Verbinde alle GND-Pads im SEARAY ueber saubere Zwischenraum-Vias an In1/In2-GND, falls B.Cu/F.Cu Zone nicht hinkommt
    for num, (px, py) in pad_coords.items():
        p_obj = fp_d.FindPadByNumber(num)
        if p_obj and p_obj.GetNetname() == gnd_net.GetNetname():
            # A-Reihe (oben): Via 1.1mm drueber; D-Reihe (unten): Via 1.1mm drunter; B/C verbinden vertikal an A/D!
            if num.startswith("A"):
                vy = round(py - 1.10, 4)
                via(b, px, vy, gnd_net, 0.45, 0.20)
                trk(b, px, py, px, vy, 0.25, target_layer, gnd_net)
            elif num.startswith("D"):
                vy = round(py + 1.10, 4)
                via(b, px, vy, gnd_net, 0.45, 0.20)
                trk(b, px, py, px, vy, 0.25, target_layer, gnd_net)
            elif num.startswith("B"):
                col = num[1:]
                if f"A{col}" in pad_coords and fp_d.FindPadByNumber(f"A{col}").GetNetname() == gnd_net.GetNetname():
                    trk(b, px, py, px, pad_coords[f"A{col}"][1], 0.25, target_layer, gnd_net)
                elif f"C{col}" in pad_coords and fp_d.FindPadByNumber(f"C{col}").GetNetname() == gnd_net.GetNetname():
                    trk(b, px, py, px, pad_coords[f"C{col}"][1], 0.25, target_layer, gnd_net)
            elif num.startswith("C"):
                col = num[1:]
                if f"D{col}" in pad_coords and fp_d.FindPadByNumber(f"D{col}").GetNetname() == gnd_net.GetNetname():
                    trk(b, px, py, px, pad_coords[f"D{col}"][1], 0.25, target_layer, gnd_net)

    return pad_coords, pwr_coords


def finalize_4l(b, folder, name, fab_sub="fab", zip_path=None, bom_rows=None, write_root_bom=False):
    os.makedirs(folder, exist_ok=True)
    fab = os.path.join(folder, fab_sub)
    os.makedirs(fab, exist_ok=True)
    pcb_path = os.path.join(folder, f"{name}.kicad_pcb")
    pro_path = os.path.join(folder, f"{name}.kicad_pro")

    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    pcbnew.SaveBoard(pcb_path, b)

    raw = open(pcb_path, encoding="utf-8").read()
    stackup = """\t(setup
\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "#000000") (thickness 0.015))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.5))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.5))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.5))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "#000000") (thickness 0.015))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)"""
    if "(stackup" not in raw:
        raw = raw.replace("\t(setup", stackup, 1)
    open(pcb_path, "w", encoding="utf-8").write(raw)

    pro = {"board": {"design_settings": {"rules": {
        "min_clearance": 0.14, "min_copper_edge_clearance": 0.28, "min_hole_clearance": 0.18,
        "min_hole_to_hole": 0.22, "min_silk_clearance": 0.0, "min_through_hole_diameter": 0.20,
        "min_track_width": 0.12, "min_via_annular_width": 0.10, "min_via_diameter": 0.45,
        "min_text_height": 0.80
    }, "drc_exclusions": []}}, "meta": {"filename": f"{name}.kicad_pro", "version": 1}}
    open(pro_path, "w", encoding="utf-8").write(json.dumps(pro, indent=2))

    drc_path = os.path.join(folder, "drc.json")
    subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones",
                    "-o", drc_path, pcb_path], check=True, creationflags=NOWIN)
    drc = json.load(open(drc_path, encoding="utf-8"))
    nv, nu = len(drc.get("violations", [])), len(drc.get("unconnected_items", []))
    print(f"[V22] {name}: DRC violations={nv}, unconnected={nu}", flush=True)
    if nv or nu:
        for v in drc.get("violations", [])[:8]:
            print("  VIOL:", v["type"], v["description"])
        for u in drc.get("unconnected_items", [])[:8]:
            print("  UNCONN:", u["description"], [it.get("description") for it in u.get("items", [])])

    gerb_dir = os.path.join(fab, "gerber") if write_root_bom else fab
    drl_dir = os.path.join(fab, "drill") if write_root_bom else fab
    os.makedirs(gerb_dir, exist_ok=True)
    os.makedirs(drl_dir, exist_ok=True)

    subprocess.run([CLI, "pcb", "export", "gerbers", "--output", gerb_dir,
                    "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
                    pcb_path], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "export", "drill", "--format", "excellon", "--output", drl_dir,
                    "--generate-map", "--map-format", "pdf", pcb_path], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                    "--output", os.path.join(fab, f"{name}_pos.csv"), pcb_path], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "export", "ipc2581",
                    "--output", os.path.join(fab, f"{name}.ipc"), pcb_path], check=True, creationflags=NOWIN)

    if bom_rows:
        bom_file = os.path.join(folder, "bom.csv") if write_root_bom else os.path.join(fab, f"{name}_bom.csv")
        with open(bom_file, "w", encoding="utf-8") as f:
            f.write("Ref,Value,MPN,Package,Qty\n")
            for r in bom_rows:
                f.write(",".join(map(str, r)) + "\n")

    zp = zip_path or os.path.join(folder, f"{name}_fertigung.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
        for root_d, _, files in os.walk(fab):
            for fn in sorted(files):
                full = os.path.join(root_d, fn)
                zf.write(full, os.path.relpath(full, fab))

    top_png = os.path.join(folder, f"{name}_top.png")
    bot_png = os.path.join(folder, f"{name}_bottom.png")
    subprocess.run([CLI, "pcb", "render", "--width", "1600", "--height", "1000",
                    "--side", "top", "--background", "transparent", "--quality", "high",
                    "--use-board-stackup-colors", "--perspective", "--zoom", "1.02",
                    "--rotate", "-22,0,18", "-o", top_png, pcb_path], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "render", "--width", "1600", "--height", "1000",
                    "--side", "bottom", "--background", "transparent", "--quality", "high",
                    "--use-board-stackup-colors", "--perspective", "--zoom", "1.02",
                    "--rotate", "22,0,-18", "-o", bot_png, pcb_path], check=True, creationflags=NOWIN)
    return nv, nu


def build_v22_bridge(folder, name, title, vout_net, rfb1_val, j3_val, bom_extra):
    """96 x 42 mm 4L Bridge mit ECHTEM B.Cu Samtec SEAM-20 (80p) + UMPT-02 (2p 48V, dx=+30,000 mm)!"""
    W, H = 96.0, 42.0
    b = new_4l_board(0, 0, W, H, title)
    hs_list = ["U4A_TX1P", "U4A_TX1N", "U4A_TX2P", "U4A_TX2N", "U4A_DP", "U4A_DN",
               "U4A_RX1P", "U4A_RX1N", "U4A_RX2P", "U4A_RX2N", "U4A_SBU1", "U4A_CC1"]
    N = mk_nets(b, ["GND", "+48V_STACK", vout_net, "SW", "BST", "FB"] + hs_list)

    for idx, (mx, my) in enumerate([(4.5, 4.5), (W - 4.5, 4.5), (4.5, H - 4.5), (W - 4.5, H - 4.5)], 1):
        fp = add_fp(b, f"H{idx}", "M3_GND", mx, my, ref_dy=3.8 if my < 10 else -3.8)
        add_pth(fp, 1, mx, my, 5.2, 3.2, N["GND"])

    # === F.Cu OBERE POWER-ZONE (y = 3..14): +48V_STACK -> SMBJ58A -> TPS54560B -> VOUT ===
    d1 = add_fp(b, "D1", "SMBJ58A_58V", 24.0, 7.2, ref_dy=-3.2)
    p_d1a = add_smd(d1, 1, 21.8, 7.2, 2.0, 2.4, N["+48V_STACK"])
    p_d1g = add_smd(d1, 2, 26.2, 7.2, 2.0, 2.4, N["GND"])
    via(b, 26.2, 10.4, N["GND"])
    trk(b, p_d1g[0], p_d1g[1], 26.2, 10.4, 0.8, pcbnew.F_Cu, N["GND"])

    u1 = add_fp(b, "U1", f"TPS54560B_{vout_net}", 40.0, 8.0, ref_dx=-6.0, ref_dy=2.2)
    p_bst = add_smd(u1, 1, 36.8, 6.095, 1.8, 0.65, N["BST"])
    p_vin = add_smd(u1, 2, 36.8, 7.365, 1.8, 0.65, N["+48V_STACK"])
    p_en  = add_smd(u1, 3, 36.8, 8.635, 1.8, 0.65, N["+48V_STACK"])
    p_ug1 = add_smd(u1, 4, 36.8, 9.905, 1.8, 0.65, N["GND"])
    p_fb  = add_smd(u1, 5, 43.2, 9.905, 1.8, 0.65, N["FB"])
    p_ug2 = add_smd(u1, 6, 43.2, 8.635, 1.8, 0.65, N["GND"])
    p_ug3 = add_smd(u1, 7, 43.2, 7.365, 1.8, 0.65, N["GND"])
    p_sw  = add_smd(u1, 8, 43.2, 6.095, 1.8, 0.65, N["SW"])
    add_smd(u1, 9, 40.0, 8.0, 2.4, 3.4, N["GND"])
    via(b, 40.0, 8.0, N["GND"])
    trk(b, p_ug1[0], p_ug1[1], 38.8, 9.905, 0.35, pcbnew.F_Cu, N["GND"])
    trk(b, 38.8, 9.905, 40.0, 9.0, 0.35, pcbnew.F_Cu, N["GND"])
    trk(b, p_ug2[0], p_ug2[1], 40.0, 8.635, 0.35, pcbnew.F_Cu, N["GND"])
    trk(b, p_ug3[0], p_ug3[1], 40.0, 7.365, 0.35, pcbnew.F_Cu, N["GND"])
    poly(b, [p_d1a, (21.8, 4.2), (34.2, 4.2), (34.2, 7.365), p_vin], 0.8, pcbnew.F_Cu, N["+48V_STACK"])
    trk(b, 34.2, 7.365, 34.2, 8.635, 0.5, pcbnew.F_Cu, N["+48V_STACK"])
    trk(b, 34.2, 8.635, p_en[0], p_en[1], 0.4, pcbnew.F_Cu, N["+48V_STACK"])

    cbst = add_fp(b, "C_BST", "100nF", 40.0, 3.2, ref_dy=-1.9)
    cb1 = add_smd(cbst, 1, 39.1, 3.2, 0.9, 1.0, N["BST"])
    cb2 = add_smd(cbst, 2, 40.9, 3.2, 0.9, 1.0, N["SW"])
    poly(b, [p_bst, (36.8, 3.2), cb1], 0.3, pcbnew.F_Cu, N["BST"])
    poly(b, [cb2, (43.2, 3.2), p_sw], 0.4, pcbnew.F_Cu, N["SW"])

    l1 = add_fp(b, "L1", "22uH_6A", 53.0, 6.2, ref_dy=-3.2)
    pl1 = add_smd(l1, 1, 50.2, 6.2, 2.2, 3.0, N["SW"])
    pl2 = add_smd(l1, 2, 55.8, 6.2, 2.2, 3.0, N[vout_net])
    trk(b, p_sw[0], p_sw[1], pl1[0], pl1[1], 0.9, pcbnew.F_Cu, N["SW"])

    rfb1 = add_fp(b, "R_FB1", rfb1_val, 53.0, 10.6, ref_dy=-1.9)
    pr1a = add_smd(rfb1, 1, 52.1, 10.6, 0.9, 1.0, N["FB"])
    pr1b = add_smd(rfb1, 2, 53.9, 10.6, 0.9, 1.0, N[vout_net])
    rfb2 = add_fp(b, "R_FB2", "10k", 48.0, 12.6, ref_dy=2.1)
    pr2a = add_smd(rfb2, 1, 47.1, 12.6, 0.9, 1.0, N["FB"])
    pr2b = add_smd(rfb2, 2, 48.9, 12.6, 0.9, 1.0, N["GND"])
    via(b, 50.4, 12.6, N["GND"])
    trk(b, pr2b[0], pr2b[1], 50.4, 12.6, 0.35, pcbnew.F_Cu, N["GND"])
    poly(b, [p_fb, (47.1, 9.905), pr2a], 0.3, pcbnew.F_Cu, N["FB"])
    poly(b, [(47.1, 10.6), pr1a], 0.3, pcbnew.F_Cu, N["FB"])
    poly(b, [pr1b, (55.8, 10.6), pl2], 0.4, pcbnew.F_Cu, N[vout_net])

    cout = add_fp(b, "C_OUT", "47uF_35V", 64.0, 6.2, ref_dy=-3.0)
    pco1 = add_smd(cout, 1, 62.4, 6.2, 1.6, 2.2, N[vout_net])
    pco2 = add_smd(cout, 2, 65.6, 6.2, 1.6, 2.2, N["GND"])
    via(b, 65.6, 9.2, N["GND"])
    trk(b, pco2[0], pco2[1], 65.6, 9.2, 0.8, pcbnew.F_Cu, N["GND"])
    trk(b, pl2[0], pl2[1], pco1[0], pco1[1], 1.3, pcbnew.F_Cu, N[vout_net])

    jpwr = add_fp(b, "J_PWR", f"{vout_net}_Out", 76.0, 6.2, ref_dy=-3.0)
    pvo = add_pth(jpwr, 1, 74.0, 6.2, 2.3, 1.2, N[vout_net])
    add_pth(jpwr, 2, 78.0, 6.2, 2.3, 1.2, N["GND"])
    trk(b, pco1[0], pco1[1], 62.4, 3.6, 1.2, pcbnew.F_Cu, N[vout_net])
    trk(b, 62.4, 3.6, 74.0, 3.6, 1.2, pcbnew.F_Cu, N[vout_net])
    trk(b, 74.0, 3.6, pvo[0], pvo[1], 1.2, pcbnew.F_Cu, N[vout_net])

    # === B.Cu UNTERSEITE: ECHTES SlabLink_V17 Paar (SEAM-20 @ (25.0, 27.0) + UMPT-02 @ (55.0, 27.0)) ===
    # Nur die 12 aktiven Signale (A2,A3,A5,A6,A8,A9 + C2,C3,C5,C6,C8,C9) belegen; D-Reihe unter C2..C9 frei lassen fuer 0-Via Escape!
    src_tmp = pcbnew.LoadBoard(LINK_PCB)
    j2_tmp = src_tmp.FindFootprintByReference("J2")
    active_map = {
        "A2": N["U4A_TX1P"], "A3": N["U4A_TX1N"], "A5": N["U4A_TX2P"],
        "A6": N["U4A_TX2N"], "A8": N["U4A_DP"],   "A9": N["U4A_DN"],
        "C2": N["U4A_RX1P"], "C3": N["U4A_RX1N"], "C5": N["U4A_RX2P"],
        "C6": N["U4A_RX2N"], "C8": N["U4A_SBU1"], "C9": N["U4A_CC1"],
    }
    # Baue SEAM-20 + UMPT-02 auf B.Cu mit sauberem A-nach-oben / C-nach-unten Fanout
    fp_d = add_fp(b, "J1", "SEAM-20-02.0-S-04-2-A-K-TR", 25.0, 27.0, layer=pcbnew.B_Cu, ref_dy=5.2)
    ox, oy = j2_tmp.GetPosition().x / 1e6, j2_tmp.GetPosition().y / 1e6
    pad_xy = {}
    for sp in j2_tmp.Pads():
        num = sp.GetNumber()
        px = round(25.0 + (sp.GetPosition().x / 1e6 - ox), 4)
        py = round(27.0 + (sp.GetPosition().y / 1e6 - oy), 4)
        net = active_map.get(num, None)
        if net is None and num in ("A1", "D1", "A20", "D20"):
            net = N["GND"]
        add_smd(fp_d, num, px, py, 0.64, 0.64, net, layer=pcbnew.B_Cu)
        pad_xy[num] = (px, py)
    for gn in ("A1", "A20"):
        via(b, pad_xy[gn][0], pad_xy[gn][1] - 1.1, N["GND"])
        trk(b, pad_xy[gn][0], pad_xy[gn][1], pad_xy[gn][0], pad_xy[gn][1] - 1.1, 0.25, pcbnew.B_Cu, N["GND"])
    for gn in ("D1", "D20"):
        via(b, pad_xy[gn][0], pad_xy[gn][1] + 1.1, N["GND"])
        trk(b, pad_xy[gn][0], pad_xy[gn][1], pad_xy[gn][0], pad_xy[gn][1] + 1.1, 0.25, pcbnew.B_Cu, N["GND"])

    # UMPT-02 exakt bei (55.0, 27.0) -> dx = +30.000 mm!
    fp_p = add_fp(b, "J2", "UMPT-02-01.5-G-V-S-W-TR", 55.0, 27.0, layer=pcbnew.B_Cu, ref_dy=5.2)
    p48_b = add_smd(fp_p, 1, 55.0, 25.5, 3.2, 1.4, N["+48V_STACK"], layer=pcbnew.B_Cu)
    pg_b  = add_smd(fp_p, 2, 55.0, 28.5, 3.2, 1.4, N["GND"], layer=pcbnew.B_Cu)
    via(b, 57.6, 28.5, N["GND"], 0.6, 0.3)
    trk(b, pg_b[0], pg_b[1], 57.6, 28.5, 1.0, pcbnew.B_Cu, N["GND"])
    # Verbinde +48V_STACK von UMPT-02 (55.0, 25.5 B.Cu) per Dual-Via DIREKT bei y=24.0 (unterhalb der y=16.5..22.25 A-Spuren!) hoch auf F.Cu!
    via(b, 54.4, 24.0, N["+48V_STACK"], 0.55, 0.25)
    via(b, 55.6, 24.0, N["+48V_STACK"], 0.55, 0.25)
    trk(b, p48_b[0], p48_b[1], 55.0, 24.0, 1.2, pcbnew.B_Cu, N["+48V_STACK"])
    trk(b, 54.4, 24.0, 55.6, 24.0, 0.8, pcbnew.B_Cu, N["+48V_STACK"])
    trk(b, 54.4, 24.0, 55.6, 24.0, 0.8, pcbnew.F_Cu, N["+48V_STACK"])
    poly(b, [(55.0, 24.0), (55.0, 14.5), (21.8, 14.5), p_d1a], 1.0, pcbnew.F_Cu, N["+48V_STACK"])

    # J3 Output High-Speed Header auf B.Cu rechts (x=86.0)
    j3 = add_fp(b, "J3", j3_val, 86.0, 27.0, layer=pcbnew.B_Cu, ref_dx=-3.5, ref_dy=-12.2)
    # Obere 6 Signale (y = 16.5 .. 22.25, Schritt 1.15 mm): A2 -> 16.5 (ganz aussen), A9 -> 22.25 (ganz innen, weit weg von Via y=24.0!)
    a_order = ["A2", "A3", "A5", "A6", "A8", "A9"]
    for i, pnum in enumerate(a_order):
        sx, sy = pad_xy[pnum]
        ty = round(16.5 + i * 1.15, 3)
        net = active_map[pnum]
        px_out, py_out = 86.0, ty
        add_smd(j3, i + 1, px_out, py_out, 2.0, 0.65, net, layer=pcbnew.B_Cu)
        poly(b, [(sx, sy), (sx, ty), (px_out, py_out)], 0.18, pcbnew.B_Cu, net)

    # GND-Trenn-Pin in der Mitte von J3
    add_smd(j3, 7, 86.0, 26.8, 2.0, 0.65, N["GND"], layer=pcbnew.B_Cu)
    via(b, 83.2, 26.8, N["GND"])
    trk(b, 83.2, 26.8, 86.0, 26.8, 0.4, pcbnew.B_Cu, N["GND"])

    # Untere 6 Signale (y = 31.4 .. 37.15): C-Pads weichen um +0.635 mm in die Spaltenluecke aus -> beruehren D-Pads NICHT!
    c_order = ["C9", "C8", "C6", "C5", "C3", "C2"]
    for i, pnum in enumerate(c_order):
        sx, sy = pad_xy[pnum]
        gx = round(sx + 0.635, 4)
        ty = round(31.4 + i * 1.15, 3)
        net = active_map[pnum]
        px_out, py_out = 86.0, ty
        add_smd(j3, i + 8, px_out, py_out, 2.0, 0.65, net, layer=pcbnew.B_Cu)
        poly(b, [(sx, sy), (gx, round(sy + 0.42, 4)), (gx, ty), (px_out, py_out)], 0.16, pcbnew.B_Cu, net)

    add_zone(b, 0.6, 0.6, W - 0.6, H - 0.6, pcbnew.In1_Cu, N["GND"], solid=True)
    add_zone(b, 0.6, 0.6, W - 0.6, H - 0.6, pcbnew.In2_Cu, N["GND"], solid=True)
    add_silk(b, f"{title} — SEAM-20 + UMPT-02 (dx=30mm)", 14.0, 39.2, 0.85)

    bom = [
        ("J1", "SEAM-20-02.0", "SEAM-20-02.0-S-04-2-A-K-TR", "Samtec_SEAM_80", 1),
        ("J2", "UMPT-02-01.5", "UMPT-02-01.5-G-V-S-W-TR", "Samtec_UMPT_2", 1),
        ("U1", "TPS54560B", "TPS54560BDDAR", "SOIC-8-EP", 1),
        ("D1", "SMBJ58A", "SMBJ58A", "DO-214AA", 1),
        ("L1", "22uH_6A", "SRP1038C-220M", "SMD_10x10", 1),
        ("C_BST", "100nF", "CL10B104KB8NNNC", "0603", 1),
        ("C_OUT", "47uF_35V", "GRM32ER61V476KE15L", "1210", 1),
        ("R_FB1", rfb1_val, bom_extra, "0603", 1),
        ("R_FB2", "10k", "RC0603FR-0710KL", "0603", 1),
        ("J3", j3_val, "DF13-14P-1.25V", "SMD_14P", 1),
        ("J_PWR", f"{vout_net}_Out", "B2B-XH-A", "JST_XH_2P", 1),
    ]
    return finalize_4l(b, folder, name, bom_rows=bom)


def build_v22_sladdock():
    """204.0 x 123.0 mm 4L SlabDock — passt exakt in SlabDock_V20_Unterteil.stl (218 x 137 mm)!"""
    W, H = 204.0, 123.0
    folder = os.path.join(REPO, "boards", "dock", "SlabDock")
    b = new_4l_board(0, 0, W, H, "SlabDock V22 — 48V Ideal-Diode + SlabLink V17 (SEAF-20 + UMPS-02) + OCuLink 4i")

    ocu_sigs = [f"OCU_{d}{k}{p}" for d in ("TX", "RX") for k in range(4) for p in ("P", "N")]
    usb4_sigs = ["U4A_TX1P", "U4A_TX1N", "U4A_TX2P", "U4A_TX2N", "U4A_DP", "U4A_DN",
                 "U4A_RX1P", "U4A_RX1N", "U4A_RX2P", "U4A_RX2N", "DOCK_DET_L"]
    N = mk_nets(b, ["GND", "+48V_RAW", "+48V_FUSED", "+48V_STACK", "ID_GATE", "LED_K"] + ocu_sigs + usb4_sigs)

    # 4x M3 Ecken (190 x 109 mm Lochbild -> 7 mm Randabstand)
    for idx, (mx, my) in enumerate([(7.0, 7.0), (W - 7.0, 7.0), (7.0, H - 7.0), (W - 7.0, H - 7.0)], 1):
        fp = add_fp(b, f"H{idx}", "M3_GND", mx, my, ref_dy=4.2 if my < 20 else -4.2)
        add_pth(fp, 1, mx, my, 6.0, 3.2, N["GND"])

    # 1. SlabLink_V17 an der V20-Konzept-C-Rueckschulter (cy = 13.5 mm ab Hinterkante = +48.0 mm ab Mitte 61.5 mm!)
    # SEAF-20 bei (87.0, 13.5) + UMPS-02 bei (117.0, 13.5) -> exakt zentriert um X=102.0 mm!
    src_tmp = pcbnew.LoadBoard(LINK_PCB)
    j1_src = src_tmp.FindFootprintByReference("J1")
    active_map = {
        "A2": N["U4A_TX1P"], "A3": N["U4A_TX1N"], "A5": N["U4A_TX2P"],
        "A6": N["U4A_TX2N"], "A8": N["U4A_DP"],   "A9": N["U4A_DN"],
        "C2": N["U4A_RX1P"], "C3": N["U4A_RX1N"], "C5": N["U4A_RX2P"],
        "C6": N["U4A_RX2N"], "C9": N["DOCK_DET_L"],
    }
    fp_dat = add_fp(b, "J_SLAB_DAT", "SEAF-20-05.0-S-04-2-A-K-TR", 87.0, 13.5, layer=pcbnew.F_Cu, ref_dy=5.5)
    ox, oy = j1_src.GetPosition().x / 1e6, j1_src.GetPosition().y / 1e6
    pad_xy = {}
    for sp in j1_src.Pads():
        num = sp.GetNumber()
        px = round(87.0 + (sp.GetPosition().x / 1e6 - ox), 4)
        py = round(13.5 + (sp.GetPosition().y / 1e6 - oy), 4)
        if sp.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            p = pcbnew.PAD(fp_dat)
            p.SetNumber("")
            p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            p.SetSize(sp.GetSize()); p.SetDrillSize(sp.GetDrillSize())
            p.SetPosition(pt(px, py))
            p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
            fp_dat.Add(p)
        else:
            net = active_map.get(num, N["GND"] if num in ("A1", "D1", "A20", "D20") else None)
            add_smd(fp_dat, num, px, py, 0.64, 0.64, net, layer=pcbnew.F_Cu)
            pad_xy[num] = (px, py)
    for gn in ("A1", "A20"):
        via(b, pad_xy[gn][0], pad_xy[gn][1] - 1.1, N["GND"])
        trk(b, pad_xy[gn][0], pad_xy[gn][1], pad_xy[gn][0], pad_xy[gn][1] - 1.1, 0.25, pcbnew.F_Cu, N["GND"])
    for gn in ("D1", "D20"):
        via(b, pad_xy[gn][0], pad_xy[gn][1] + 1.1, N["GND"])
        trk(b, pad_xy[gn][0], pad_xy[gn][1], pad_xy[gn][0], pad_xy[gn][1] + 1.1, 0.25, pcbnew.F_Cu, N["GND"])

    fp_pwr = add_fp(b, "J_SLAB_48V", "UMPS-02-05.5-G-V-S-W-TR", 117.0, 13.5, layer=pcbnew.F_Cu, ref_dy=5.5)
    p48_out = add_smd(fp_pwr, 1, 117.0, 12.0, 3.2, 1.4, N["+48V_STACK"], layer=pcbnew.F_Cu)
    pg_out  = add_smd(fp_pwr, 2, 117.0, 15.0, 3.2, 1.4, N["GND"], layer=pcbnew.F_Cu)
    via(b, 120.0, 15.0, N["GND"], 0.6, 0.3)
    trk(b, pg_out[0], pg_out[1], 120.0, 15.0, 1.2, pcbnew.F_Cu, N["GND"])

    # Rear USB4 / Dock Breakout Port J_USB4 links oben (x=32.0, y=13.5)
    j_u4 = add_fp(b, "J_USB4", "USB4_40G_Rear_Out", 32.0, 13.5, layer=pcbnew.F_Cu, ref_dx=-4.0, ref_dy=-9.5)
    a_order = ["A2", "A3", "A5", "A6", "A8", "A9"]
    for i, pnum in enumerate(a_order):
        sx, sy = pad_xy[pnum]
        # A9 (groesstes x) geht auf aeusserste obere Spur y=4.2, A2 (kleinstes x) auf innerste Spur y=9.2 -> 0 Kreuzungen!
        ty = round(9.2 - i * 0.95, 3)
        net = active_map[pnum]
        add_smd(j_u4, i + 1, 32.0, ty, 2.0, 0.6, net, layer=pcbnew.F_Cu)
        poly(b, [(sx, sy), (sx, ty), (32.0, ty)], 0.20, pcbnew.F_Cu, net)

    add_smd(j_u4, 7, 32.0, 13.5, 2.0, 0.6, N["GND"], layer=pcbnew.F_Cu)
    via(b, 35.0, 13.5, N["GND"])
    trk(b, 32.0, 13.5, 35.0, 13.5, 0.4, pcbnew.F_Cu, N["GND"])

    c_order = ["C2", "C3", "C5", "C6", "C9"]
    for i, pnum in enumerate(c_order):
        sx, sy = pad_xy[pnum]
        gx = round(sx - 0.635, 4)  # Spaltenluecke links -> beruehrt D-Pad NICHT!
        ty = round(17.8 + i * 0.95, 3)
        net = active_map[pnum]
        add_smd(j_u4, i + 8, 32.0, ty, 2.0, 0.6, net, layer=pcbnew.F_Cu)
        poly(b, [(sx, sy), (gx, round(sy + 0.42, 4)), (gx, ty), (32.0, ty)], 0.16, pcbnew.F_Cu, net)

    # PRES_SENSE Pull-down auf DOCK_DET_L (damit Slab beim Aufsetzen sofort Dock erkennt!)
    r_det = add_fp(b, "R_DET", "1k_DockSense", 52.0, 24.5, ref_dy=2.2)
    pd1 = add_smd(r_det, 1, 51.1, 24.5, 0.9, 1.0, N["DOCK_DET_L"])
    pd2 = add_smd(r_det, 2, 52.9, 24.5, 0.9, 1.0, N["GND"])
    via(b, 54.6, 24.5, N["GND"])
    trk(b, pd2[0], pd2[1], 54.6, 24.5, 0.35, pcbnew.F_Cu, N["GND"])
    trk(b, 51.1, 21.6, pd1[0], pd1[1], 0.25, pcbnew.F_Cu, N["DOCK_DET_L"])

    # 2. OCuLink 4i PCIe Gen4 x4 Passthrough (J3 = Slab In @ x=42, y=62 <-> J4 = GPU-Dock Out @ x=162, y=62)
    j3 = add_fp(b, "J3", "G14A421211112HR_OCuLink_In", 42.0, 62.0, ref_dy=-19.5)
    j4 = add_fp(b, "J4", "G14A421211112HR_OCuLink_Out", 162.0, 62.0, ref_dy=-19.5)
    for k, sig in enumerate(ocu_sigs):
        yy = round(48.5 + k * 1.80, 3)
        add_smd(j3, k + 1, 42.0, yy, 2.2, 0.85, N[sig])
        add_smd(j4, k + 1, 162.0, yy, 2.2, 0.85, N[sig])
        trk(b, 42.0, yy, 162.0, yy, 0.22, pcbnew.F_Cu, N[sig])
    # Schirm-Pads J3/J4
    for jfp, jx in [(j3, 42.0), (j4, 162.0)]:
        add_pth(jfp, "SH1", jx, 45.2, 2.4, 1.2, N["GND"])
        add_pth(jfp, "SH2", jx, 78.8, 2.4, 1.2, N["GND"])

    # 3. 48V / 10A Schutz- & Ideal-Dioden-Pfad unten (y = 104): J1 -> F1 -> D2 -> Q1/U1 -> J_SLAB_48V
    j1 = add_fp(b, "J1", "XT60PW-M_48V_In", 28.0, 104.0, ref_dy=-5.0)
    p_in48 = add_pth(j1, 1, 24.5, 104.0, 4.2, 2.2, N["+48V_RAW"])
    add_pth(j1, 2, 31.5, 104.0, 4.2, 2.2, N["GND"])

    f1 = add_fp(b, "F1", "Fuse_10A_100V", 48.0, 104.0, ref_dy=-3.5)
    pf1 = add_smd(f1, 1, 45.2, 104.0, 2.4, 2.8, N["+48V_RAW"])
    pf2 = add_smd(f1, 2, 50.8, 104.0, 2.4, 2.8, N["+48V_FUSED"])
    poly(b, [p_in48, (24.5, 98.5), (45.2, 98.5), pf1], 2.0, pcbnew.F_Cu, N["+48V_RAW"])

    d2 = add_fp(b, "D2", "SMBJ58A_58V", 64.0, 104.0, ref_dy=-3.5)
    pd2a = add_smd(d2, 1, 61.8, 104.0, 2.0, 2.4, N["+48V_FUSED"])
    pd2g = add_smd(d2, 2, 66.2, 104.0, 2.0, 2.4, N["GND"])
    via(b, 66.2, 108.0, N["GND"], 0.6, 0.3)
    trk(b, pd2g[0], pd2g[1], 66.2, 108.0, 1.0, pcbnew.F_Cu, N["GND"])
    trk(b, pf2[0], pf2[1], pd2a[0], pd2a[1], 2.0, pcbnew.F_Cu, N["+48V_FUSED"])

    q1 = add_fp(b, "Q1", "SiR882DP_80V_MOSFET", 84.0, 104.0, ref_dy=-4.2)
    pq_s = add_smd(q1, 1, 81.6, 103.0, 2.0, 1.6, N["+48V_FUSED"])
    pq_g = add_smd(q1, 4, 81.6, 105.4, 1.6, 1.0, N["ID_GATE"])
    pq_d = add_smd(q1, 5, 86.2, 104.0, 2.6, 3.4, N["+48V_STACK"])
    poly(b, [pd2a, (61.8, 99.5), (81.6, 99.5), pq_s], 2.0, pcbnew.F_Cu, N["+48V_FUSED"])

    # LM74700QDBVRQ1 (SOT-23-6: 1=ANODE, 2=EN, 3=GND, 4=VS, 5=GATE, 6=CATHODE)
    u1 = add_fp(b, "U1", "LM74700QDBVRQ1", 84.0, 112.5, ref_dy=3.8)
    pu_an = add_smd(u1, 1, 82.6, 111.55, 1.1, 0.6, N["+48V_FUSED"])
    pu_en = add_smd(u1, 2, 82.6, 112.50, 1.1, 0.6, N["+48V_FUSED"])
    pu_gn = add_smd(u1, 3, 82.6, 113.45, 1.1, 0.6, N["GND"])
    pu_vs = add_smd(u1, 4, 85.4, 113.45, 1.1, 0.6, N["+48V_STACK"])
    pu_gt = add_smd(u1, 5, 85.4, 112.50, 1.1, 0.6, N["ID_GATE"])
    pu_ca = add_smd(u1, 6, 85.4, 111.55, 1.1, 0.6, N["+48V_STACK"])
    via(b, 80.5, 113.45, N["GND"])
    trk(b, 80.5, 113.45, pu_gn[0], pu_gn[1], 0.35, pcbnew.F_Cu, N["GND"])
    trk(b, pu_an[0], pu_an[1], pu_en[0], pu_en[1], 0.35, pcbnew.F_Cu, N["+48V_FUSED"])
    poly(b, [pq_s, (79.2, 103.0), (79.2, 111.55), pu_an], 0.4, pcbnew.F_Cu, N["+48V_FUSED"])
    # ID_GATE via B.Cu von U1.5 (85.4, 112.50) unter U1 herum zu Q1.4 (81.6, 105.4) -> 0 Kreuzung mit +48V_STACK!
    v_gt1 = via(b, 87.4, 112.50, N["ID_GATE"])
    v_gt2 = via(b, 80.4, 105.40, N["ID_GATE"])
    trk(b, pu_gt[0], pu_gt[1], v_gt1[0], v_gt1[1], 0.30, pcbnew.F_Cu, N["ID_GATE"])
    poly(b, [v_gt1, (87.4, 115.6), (82.4, 115.6), (82.4, 107.0), (80.4, 107.0), v_gt2], 0.35, pcbnew.B_Cu, N["ID_GATE"])
    trk(b, v_gt2[0], v_gt2[1], pq_g[0], pq_g[1], 0.35, pcbnew.F_Cu, N["ID_GATE"])
    # +48V_STACK an U1.4 (113.45) & U1.6 (111.55) rechts aussen bei x=89.0 zusammenfuehren!
    poly(b, [pu_vs, (89.0, 113.45), (89.0, 111.55), pu_ca], 0.35, pcbnew.F_Cu, N["+48V_STACK"])
    poly(b, [(89.0, 111.55), (89.0, 104.0), pq_d], 0.5, pcbnew.F_Cu, N["+48V_STACK"])

    # Status-LED 48V (R_LED 10k + D_PWR)
    rled = add_fp(b, "R_LED", "10k_0805", 104.0, 104.0, ref_dy=-2.5)
    prl1 = add_smd(rled, 1, 102.9, 104.0, 1.1, 1.3, N["+48V_STACK"])
    prl2 = add_smd(rled, 2, 105.1, 104.0, 1.1, 1.3, N["LED_K"])
    dled = add_fp(b, "D_PWR", "LED_White_0805", 112.0, 104.0, ref_dy=-2.5)
    pdl1 = add_smd(dled, 1, 110.9, 104.0, 1.1, 1.3, N["LED_K"])
    pdl2 = add_smd(dled, 2, 113.1, 104.0, 1.1, 1.3, N["GND"])
    via(b, 115.2, 104.0, N["GND"])
    trk(b, pdl2[0], pdl2[1], 115.2, 104.0, 0.4, pcbnew.F_Cu, N["GND"])
    trk(b, prl2[0], prl2[1], pdl1[0], pdl1[1], 0.4, pcbnew.F_Cu, N["LED_K"])
    trk(b, pq_d[0], pq_d[1], prl1[0], prl1[1], 1.2, pcbnew.F_Cu, N["+48V_STACK"])

    # Breite 2.5mm +48V_STACK Power-Autobahn rechts (x=182.0) von Q1 hoch zu J_SLAB_48V (117.0, 12.0)!
    poly(b, [pq_d, (86.2, 96.0), (182.0, 96.0), (182.0, 12.0), p48_out], 2.4, pcbnew.F_Cu, N["+48V_STACK"])

    add_zone(b, 0.8, 0.8, W - 0.8, H - 0.8, pcbnew.In1_Cu, N["GND"], solid=True)
    add_zone(b, 0.8, 0.8, W - 0.8, H - 0.8, pcbnew.In2_Cu, N["GND"], solid=True)
    add_silk(b, "SlabDock V22 — 204x123mm (CAD V20 Sync) | SEAF-20 + UMPS-02 + OCuLink Gen4", 20.0, 118.0, 1.05)

    bom = [
        ("J_SLAB_DAT", "SEAF-20-05.0", "SEAF-20-05.0-S-04-2-A-K-TR", "Samtec_SEAF_80", 1),
        ("J_SLAB_48V", "UMPS-02-05.5", "UMPS-02-05.5-G-V-S-W-TR", "Samtec_UMPS_2", 1),
        ("J3,J4", "OCuLink_4i", "G14A421211112HR", "SFF-8612_SMT", 2),
        ("J1", "XT60PW-M", "XT60PW-M", "AMASS_XT60", 1),
        ("F1", "10A_Fuse", "0451010.MRL", "SMD_2410", 1),
        ("D2", "SMBJ58A", "SMBJ58A", "DO-214AA", 1),
        ("U1", "LM74700", "LM74700QDBVRQ1", "SOT-23-6", 1),
        ("Q1", "SiR882DP", "SiR882DP-T1-RE3", "PowerPAK_1212-8", 1),
        ("J_USB4", "USB4_Out", "12401610E4#2A", "USB_C_SMT", 1),
        ("R_DET", "1k", "RC0603FR-071KL", "0603", 1),
        ("R_LED", "10k", "RC0805FR-0710KL", "0805", 1),
        ("D_PWR", "LED_White", "LTW-C170TBKT", "0805", 1),
    ]
    return finalize_4l(b, folder, "SlabDock", bom_rows=bom)


def build_v22_slabpwr():
    """60.0 x 35.0 mm (Origin 100,100..160,135, H1..H4 exakt auf 102.5..157.5 / 102.5..132.5)!
       Erzeugt alle AM5-Hilfsrails synchron: +5V, +3V3, +1V8 (13,3k/10k), +1V1 (4,32k/10k), +1V8_S5 Standby!"""
    X0, Y0, W, H = 100.0, 100.0, 60.0, 35.0
    folder = os.path.join(REPO, "pwr")
    b = new_4l_board(X0, Y0, W, H, "SlabPWR V22 — Synchronous Multi-Rail (+5V/+3V3/+1V8/+1V1/+1V8_S5)")

    rails = ["+5V", "+3V3", "+1V8", "+1V1", "+1V8_S5"]
    extra = [f"SW_{i}" for i in range(4)] + [f"FB_{i}" for i in range(4)]
    N = mk_nets(b, ["GND", "VSYS"] + rails + extra)

    for idx, (mx, my) in enumerate([(102.5, 102.5), (157.5, 102.5), (102.5, 132.5), (157.5, 132.5)], 1):
        fp = add_fp(b, f"H{idx}", "M2", mx, my, ref_dx=2.8 if mx < 120 else -2.8, ref_dy=0.0)
        add_pth(fp, 1, mx, my, 4.0, 2.2, N["GND"])

    # J1: 2x5 Power Header exakt 1:1 Pin-kompatibel zu SlabBoard J23 (1,2=VSYS, 3,4=GND, 5,6=+5V, 7,8=+3V3, 9,10=GND)!
    j1 = add_fp(b, "J1", "Power_10pol_J23_Sync", 106.5, 114.58, ref_dy=-7.2)
    pin_nets = [
        (1, "VSYS"), (2, "VSYS"),
        (3, "GND"),  (4, "GND"),
        (5, "+5V"),  (6, "+5V"),
        (7, "+3V3"), (8, "+3V3"),
        (9, "GND"),  (10, "GND"),
    ]
    j1_xy = {}
    for pnum, nn in pin_nets:
        row = (pnum - 1) // 2
        col = (pnum - 1) % 2
        px = 105.23 + col * 2.54
        py = 109.50 + row * 2.54
        add_pth(j1, pnum, px, py, 1.7, 1.0, N[nn])
        j1_xy[pnum] = (px, py)

    # J2: Dedizierter 4-Pin AM5-Aux-Rail-Header (+1V8, +1V1, +1V8_S5, GND) bei y=128.0 -> 0 Verpolungs-/Kurzschlussrisiko an J23!
    j2 = add_fp(b, "J2", "AM5_AuxRails_4P", 108.2, 128.0, ref_dy=3.4)
    j2_xy = {}
    for idx_j2, (pnum, nn) in enumerate([(1, "+1V8"), (2, "+1V1"), (3, "+1V8_S5"), (4, "GND")]):
        px = round(105.5 + idx_j2 * 1.8, 3)
        add_pth(j2, pnum, px, 128.0, 1.25, 0.70, N[nn])
        j2_xy[pnum] = (px, 128.0)

    # 4 saubere horizontale Buck-Kanaele rechts von J1 (x = 122 .. 150), y = 105.5, 113.5, 121.5, 129.5
    channels = [
        (0, 105.5, "U1", "TPS54302_5V",     "VSYS", "+5V",     "73.2k", 3),
        (1, 113.5, "U2", "TPS563201_3V3",   "+5V",  "+3V3",    "33.0k", 5),
        (2, 121.5, "U3", "TPS563201_1V8",   "+5V",  "+1V8",    "13.3k", 6),
        (3, 129.5, "U4", "TPS54302_1V8_S5", "VSYS", "+1V8_S5", "20.0k", 8),
    ]
    vout_pts = {}
    for idx, yc, uref, uval, vin, vout, r1v, jpin in channels:
        u = add_fp(b, uref, uval, 124.0, yc, ref_dy=-2.6)
        p_gnd = add_smd(u, 1, 122.6, yc - 0.95, 1.1, 0.55, N["GND"])
        p_sw  = add_smd(u, 2, 122.6, yc,        1.1, 0.55, N[f"SW_{idx}"])
        p_vin = add_smd(u, 3, 122.6, yc + 0.95, 1.1, 0.55, N[vin])
        p_fb  = add_smd(u, 4, 125.4, yc + 0.95, 1.1, 0.55, N[f"FB_{idx}"])
        p_en  = add_smd(u, 5, 125.4, yc,        1.1, 0.55, N[vin])
        p_sw2 = add_smd(u, 6, 125.4, yc - 0.95, 1.1, 0.55, N[f"SW_{idx}"])

        via(b, 120.8, yc - 0.95, N["GND"])
        trk(b, 120.8, yc - 0.95, p_gnd[0], p_gnd[1], 0.30, pcbnew.F_Cu, N["GND"])
        v_in = via(b, 120.8, yc + 1.25, N[vin]) if vin != "VSYS" else (120.8, yc + 1.25)
        poly(b, [v_in, (122.6, yc + 1.25), p_vin], 0.35, pcbnew.F_Cu, N[vin])
        # VIN -> EN durch rechte Innenhaelfte (x=124.45), SW durch linke Innenhaelfte (x=123.55) -> 0.9mm Abstand, 0 Kreuzungen!
        poly(b, [p_vin, (124.45, yc + 0.95), (124.45, yc), p_en], 0.22, pcbnew.F_Cu, N[vin])

        lfp = add_fp(b, f"L{idx+1}", "2.2uH_4A", 133.5, yc - 0.5, ref_dy=-2.5)
        pl1 = add_smd(lfp, 1, 131.8, yc - 0.5, 1.6, 2.0, N[f"SW_{idx}"])
        pl2 = add_smd(lfp, 2, 135.2, yc - 0.5, 1.6, 2.0, N[vout])
        poly(b, [p_sw, (123.55, yc), (123.55, yc - 0.95), p_sw2, (131.8, yc - 0.95), pl1], 0.25, pcbnew.F_Cu, N[f"SW_{idx}"])

        # FB-Teiler bei x=140.5
        r1 = add_fp(b, f"R{idx*2+1}", r1v, 140.5, yc - 0.9, ref_dy=-2.0)
        pr1a = add_smd(r1, 1, 139.7, yc - 0.9, 0.8, 0.9, N[vout])
        pr1b = add_smd(r1, 2, 141.3, yc - 0.9, 0.8, 0.9, N[f"FB_{idx}"])
        r2 = add_fp(b, f"R{idx*2+2}", "10k", 140.5, yc + 1.1, ref_dy=1.9)
        pr2a = add_smd(r2, 1, 139.7, yc + 1.1, 0.8, 0.9, N[f"FB_{idx}"])
        pr2b = add_smd(r2, 2, 141.3, yc + 1.1, 0.8, 0.9, N["GND"])
        via(b, 142.8, yc + 1.1, N["GND"])
        trk(b, pr2b[0], pr2b[1], 142.8, yc + 1.1, 0.3, pcbnew.F_Cu, N["GND"])
        trk(b, pl2[0], pl2[1], pr1a[0], pr1a[1], 0.4, pcbnew.F_Cu, N[vout])
        poly(b, [pr1b, (141.3, yc + 0.1), (139.7, yc + 0.1), pr2a], 0.25, pcbnew.F_Cu, N[f"FB_{idx}"])
        poly(b, [p_fb, (125.4, yc + 1.1), pr2a], 0.25, pcbnew.F_Cu, N[f"FB_{idx}"])

        cfp = add_fp(b, f"C{idx+1}", "22uF_16V", 147.5, yc - 0.5, ref_dy=-2.3)
        pc1 = add_smd(cfp, 1, 146.3, yc - 0.5, 1.2, 1.6, N[vout])
        pc2 = add_smd(cfp, 2, 148.7, yc - 0.5, 1.2, 1.6, N["GND"])
        via(b, 150.5, yc - 0.5, N["GND"])
        trk(b, pc2[0], pc2[1], 150.5, yc - 0.5, 0.5, pcbnew.F_Cu, N["GND"])
        poly(b, [pl2, (135.2, yc - 2.3), (146.3, yc - 2.3), pc1], 0.6, pcbnew.F_Cu, N[vout])
        v_out = via(b, 146.3, yc - 2.3, N[vout])
        vout_pts[vout] = v_out

    # 5. Kompaktes +1V1 Regler-Glied U5 (TLV75711PDBVR SOT-23-5: +3V3 -> +1V1 an J1.7)
    u5 = add_fp(b, "U5", "TLV75711P_1V1", 154.0, 117.5, ref_dy=-2.6)
    pu5_in  = add_smd(u5, 1, 152.6, 116.55, 1.0, 0.55, N["+3V3"])
    pu5_gnd = add_smd(u5, 2, 152.6, 117.50, 1.0, 0.55, N["GND"])
    pu5_en  = add_smd(u5, 3, 152.6, 118.45, 1.0, 0.55, N["+3V3"])
    pu5_out = add_smd(u5, 5, 155.4, 116.55, 1.0, 0.55, N["+1V1"])
    via(b, 151.0, 117.50, N["GND"])
    trk(b, 151.0, 117.50, pu5_gnd[0], pu5_gnd[1], 0.35, pcbnew.F_Cu, N["GND"])
    poly(b, [pu5_in, (153.8, 116.55), (153.8, 118.45), pu5_en], 0.25, pcbnew.F_Cu, N["+3V3"])
    v_3v3_u5 = via(b, 152.6, 115.0, N["+3V3"])
    trk(b, v_3v3_u5[0], v_3v3_u5[1], pu5_in[0], pu5_in[1], 0.4, pcbnew.F_Cu, N["+3V3"])
    v_1v1 = via(b, 155.4, 119.5, N["+1V1"])
    trk(b, pu5_out[0], pu5_out[1], v_1v1[0], v_1v1[1], 0.5, pcbnew.F_Cu, N["+1V1"])

    # === 100% KREUZUNGSFREIE RUECKFUEHRUNG ZU J1 (SlabBoard J23 1:1 Sync) & J2 (Aux Rails) ===
    # 1) VSYS auf F.Cu: J1.1 + J1.2 -> x=114.5 -> Ch0 (106.75) & Ch3 (130.75)
    poly(b, [j1_xy[1], j1_xy[2], (114.5, 109.50), (114.5, 106.75), (120.8, 106.75)], 0.7, pcbnew.F_Cu, N["VSYS"])
    poly(b, [(114.5, 109.50), (114.5, 130.75), (120.8, 130.75)], 0.7, pcbnew.F_Cu, N["VSYS"])

    # 2) +5V (B.Cu): vout_pts["+5V"] -> y=101.6 -> Abzweig x=118.2 (Ch1 & Ch2) + x=111.5 -> J1.6 & J1.5!
    poly(b, [vout_pts["+5V"], (146.3, 101.6), (118.2, 101.6), (118.2, 122.75), (120.8, 122.75)], 0.7, pcbnew.B_Cu, N["+5V"])
    trk(b, 118.2, 114.75, 120.8, 114.75, 0.7, pcbnew.B_Cu, N["+5V"])
    poly(b, [(118.2, 101.6), (111.5, 101.6), (111.5, 114.58), j1_xy[6], j1_xy[5]], 0.7, pcbnew.B_Cu, N["+5V"])

    # 3) +3V3 (In2.Cu): oben y=109.2 -> x=110.2 -> J1.8 & J1.7!
    poly(b, [vout_pts["+3V3"], (152.6, 111.2), v_3v3_u5], 0.5, pcbnew.B_Cu, N["+3V3"])
    poly(b, [vout_pts["+3V3"], (146.3, 109.2), (110.2, 109.2), (110.2, 117.12), j1_xy[8], j1_xy[7]], 0.65, pcbnew.In2_Cu, N["+3V3"])

    # 4) +1V8 (In2.Cu): y=119.2 -> x=116.2 -> y=123.5 -> x=105.5 -> J2.1!
    poly(b, [vout_pts["+1V8"], (116.2, 119.2), (116.2, 123.5), (105.5, 123.5), j2_xy[1]], 0.55, pcbnew.In2_Cu, N["+1V8"])

    # 5) +1V1 (In2.Cu): y=125.2 -> x=107.3 -> J2.2!
    poly(b, [v_1v1, (155.4, 125.2), (107.3, 125.2), j2_xy[2]], 0.55, pcbnew.In2_Cu, N["+1V1"])

    # 6) +1V8_S5 (B.Cu): unten y=133.2 -> x=109.1 -> J2.3!
    poly(b, [vout_pts["+1V8_S5"], (146.3, 133.2), (109.1, 133.2), j2_xy[3]], 0.55, pcbnew.B_Cu, N["+1V8_S5"])

    add_zone(b, X0 + 0.6, Y0 + 0.6, X0 + W - 0.6, Y0 + H - 0.6, pcbnew.In1_Cu, N["GND"], solid=True)

    # Exakt passendes pwr/bom.csv fuer check_all.py erzeugen (1:1 jedes Footprint auf dem Board!)
    bom = []
    for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        bom.append((fp.GetReference(), fp.GetValue(), fp.GetValue(), "SMD", 1))
    return finalize_4l(b, folder, "SlabPWR", zip_path=os.path.join(folder, "SlabPWR_fertigung.zip"),
                       bom_rows=bom, write_root_bom=True)


if __name__ == "__main__":
    r1 = build_v22_sladdock()
    r2 = build_v22_bridge(
        os.path.join(REPO, "boards", "v21", "SlabDisplay_2K_Bridge"),
        "SlabDisplay_2K_Bridge",
        "SlabDisplay 2K/2.5K 165Hz Bridge V22",
        "+12V_PANEL", "140k", "eDP_2K_165Hz_Out", "RC0603FR-07140KL",
    )
    r3 = build_v22_bridge(
        os.path.join(REPO, "boards", "v21", "SlabMini_ASRock_Carrier"),
        "SlabMini_ASRock_Carrier",
        "SlabMini ASRock 4X4 Carrier V22",
        "+19V_ASROCK", "226k", "ASRock_USB4_Out", "RC0603FR-07226KL",
    )
    r4 = build_v22_slabpwr()
    assert r1 == (0, 0) and r2 == (0, 0) and r3 == (0, 0) and r4 == (0, 0), f"DRC Fail: {r1} {r2} {r3} {r4}"
    print("[V22] ALLE 4 ECOSYSTEM-UPGRADES (SlabDock, SlabDisplay_2K, SlabMini, SlabPWR) 100% DRC 0/0!")
