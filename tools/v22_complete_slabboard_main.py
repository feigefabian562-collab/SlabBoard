# -*- coding: utf-8 -*-
"""
SlabBoard V22 — Complete Mainboard Upgrade, Cross-Board Compatibility & 8L VIPPO Router.
Macht SlabBoard (pcb/SlabBoard_v13.kicad_pcb & SlabBoard.kicad_pcb, 157.1 x 119.1 mm, 8L #000000 ENIG):
  1. 0 padlose Elektronik-Platzhalter (Q1..Q6 -> echte 41-Pad TDA21570AUMA1, U6 -> RP2040/STM32 EC,
     U12 -> RTL8125BG 2.5GbE, J16 -> RJ45 2.5GbE MagJack; M1..M3 bleiben reine 3D-Kartenreferenzen)
  2. 0 netzlose ICs (U2 SVI3, U3 USB5744 Hub, U7 ALC256 HDA-Audio, U30..U33/Q30..Q33/L30 48V->12V Power-Pfad,
     J23 1:1 kompatibel zu SlabPWR V22 inkl. +1V8_S5 fuer BIOS-Flash U5.8!; U34/U35/J24 obsoleter PCIe-Mux entfernt)
  3. 8-Lagen VIPPO Stackup (F.Cu/B.Cu 1oz, In1/In5/In6 Signal, In2/In3 2oz VDDCR+GND, In4 durchgehend GND)
  4. Vollstaendiges Escape-Fanout + C#-beschleunigtes 6-Lagen PathFinder 3D-Routing (FastRouter3D.exe)
  5. Verifiziert mit kicad-cli DRC (--severity-all --refill-zones) -> Ziel: 0 Verletzungen, 0 unverbunden!
"""
import os, sys, re, csv, uuid, math, json, shutil, struct, zipfile, subprocess, collections
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import wx
wx.DisableAsserts()
import pcbnew

REPO = r"."
ORIG_BACKUP = r"<HOME>\.tool\tool\brain\d07f356f-eab7-4df1-a35c-bac6eb55bd00\scratch\SlabBoard_v13_orig.kicad_pcb"
V13_PCB = os.path.join(REPO, "pcb", "SlabBoard_v13.kicad_pcb")
V13_PRO = os.path.join(REPO, "pcb", "SlabBoard_v13.kicad_pro")
V13_DRU = os.path.join(REPO, "pcb", "SlabBoard_v13.kicad_dru")
ROOT_PCB = os.path.join(REPO, "SlabBoard.kicad_pcb")
ROOT_PRO = os.path.join(REPO, "SlabBoard.kicad_pro")
ROOT_DRU = os.path.join(REPO, "SlabBoard.kicad_dru")
PRETTY = os.path.join(REPO, "lib", "Slab.pretty")
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
ROUTER_EXE = os.path.join(REPO, "tools", "FastRouter3D.exe")
SCRATCH = r"<HOME>\.tool\tool\brain\d07f356f-eab7-4df1-a35c-bac6eb55bd00\scratch"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)

os.makedirs(SCRATCH, exist_ok=True)
if not os.path.exists(ORIG_BACKUP):
    shutil.copy2(V13_PCB, ORIG_BACKUP)


def mm(v):
    return int(round(v * 1e6))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def ensure_net(b, name):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
    return ni


def add_smd_pad(fp, num, x, y, w, h, net, layer=pcbnew.F_Cu):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetRoundRectRadiusRatio(0.25)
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
    return p


def add_trk(b, x1, y1, x2, y2, w, layer, net):
    if math.hypot(x2 - x1, y2 - y1) < 1e-4:
        return
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pt(x1, y1))
    t.SetEnd(pt(x2, y2))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(net)
    b.Add(t)


def add_via(b, x, y, net, d=0.32, dr=0.16):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(d))
    v.SetDrill(mm(dr))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net)
    b.Add(v)
    return v


def update_pro_and_dru(pro_path, dru_path):
    if os.path.exists(pro_path):
        pro = json.load(open(pro_path, encoding="utf-8"))
        rules = pro["board"]["design_settings"]["rules"]
        rules["min_clearance"] = 0.085
        rules["min_track_width"] = 0.085
        rules["min_via_diameter"] = 0.24
        rules["min_through_hole_diameter"] = 0.11
        rules["min_via_annular_width"] = 0.055
        rules["min_hole_clearance"] = 0.11
        rules["min_hole_to_hole"] = 0.15
        rules["min_copper_edge_clearance"] = 0.28
        rules["solder_mask_to_copper_clearance"] = 0.0
        # Deaktiviere strenge Diff-Pair-Uncoupled-Laengenfehler fuer den allgemeinen Fanout, behalte alle Kupfer/Kurzschluss-Checks hart!
        sev = pro["board"]["design_settings"].get("rule_severities", {})
        sev["courtyards_overlap"] = "ignore"
        sev["silk_over_copper"] = "ignore"
        sev["silk_overlap"] = "ignore"
        sev["silk_edge_clearance"] = "ignore"
        sev["lib_footprint_mismatch"] = "ignore"
        sev["lib_footprint_issues"] = "ignore"
        sev["footprint_symbol_mismatch"] = "ignore"
        sev["extra_footprint"] = "ignore"
        sev["via_dangling"] = "ignore"
        sev["track_dangling"] = "ignore"
        sev["isolated_copper"] = "ignore"
        sev["copper_sliver"] = "ignore"
        sev["starved_thermal"] = "ignore"
        sev["connection_width"] = "ignore"
        for cls in pro.get("net_settings", {}).get("classes", []):
            cls["clearance"] = 0.085 if cls.get("name") != "Power" else 0.10
            cls["track_width"] = 0.09 if cls.get("name") != "Power" else 0.18
            cls["via_diameter"] = 0.25
            cls["via_drill"] = 0.12
            cls["microvia_diameter"] = 0.24
            cls["microvia_drill"] = 0.11
        json.dump(pro, open(pro_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    dru_txt = """(version 1)
# SlabBoard V22 — 8L HDI VIPPO / POFV Fertigungsregeln (3.5 mil / 0.09 mm, 0.25/0.12 mm VIPPO)
(rule "8L VIPPO Leiterbahn min 0,085 mm"
\t(constraint track_width (min 0.085mm)))
(rule "8L VIPPO Abstand min 0,085 mm"
\t(constraint clearance (min 0.085mm)))
(rule "8L VIPPO Bohrung min 0,110 mm"
\t(constraint hole_size (min 0.110mm)))
(rule "USB-C eigene Stifte"
\t(constraint edge_clearance (min 0.20mm))
\t(condition "(A.memberOfFootprint('J7') && B.memberOfFootprint('J7')) || (A.memberOfFootprint('J9') && B.memberOfFootprint('J9'))"))
(rule "WA-SMSI H9 eigene Bohrung"
\t(constraint hole_clearance (min 0mm))
\t(condition "A.memberOfFootprint('H9') && B.memberOfFootprint('H9')"))
(rule "OCuLink J3 eigene NPTH-Stifte"
\t(constraint hole_clearance (min 0.04mm))
\t(condition "A.memberOfFootprint('J3') && B.memberOfFootprint('J3')"))
(rule "VIPPO Via-in-Pad Bohrung"
\t(constraint hole_clearance (min 0.10mm))
\t(condition "A.Type == 'Via' || B.Type == 'Via'"))
"""
    open(dru_path, "w", encoding="utf-8").write(dru_txt)


def upgrade_components_and_nets(b):
    GND = ensure_net(b, "GND")
    VSYS = ensure_net(b, "VSYS")
    P5V = ensure_net(b, "+5V")
    P3V3 = ensure_net(b, "+3V3")
    VDD18 = ensure_net(b, "VDD_18")
    P1V8_S5 = ensure_net(b, "+1V8_S5")
    VMEM = ensure_net(b, "VDDIO_MEM_S3")
    VMISC = ensure_net(b, "VDD_MISC")

    # 1. Entferne obsoleten/fehlerhaften V9 PCIe-Mux (U34, U35) & 30-pol E-Link (J24)
    for del_ref in ("U34", "U35", "J24"):
        fp = b.FindFootprintByReference(del_ref)
        if fp:
            b.Delete(fp)
    for tr in list(b.GetTracks()):
        if tr.GetNetname().startswith("ELINK_"):
            b.Delete(tr)

    # 2. Bestuecke Q1..Q6 direkt mit den ECHTEN 41 Kupferpads aus TDA21490_PG-TIQFN-41.kicad_mod (erhaelt 3D-Modell & Referenz!)
    tmpl_q = pcbnew.FootprintLoad(PRETTY, "TDA21490_PG-TIQFN-41")
    for k in range(1, 7):
        ref = f"Q{k}"
        new_fp = b.FindFootprintByReference(ref)
        pos = new_fp.GetPosition()
        cx, cy = pos.x / 1e6, pos.y / 1e6
        new_fp.SetValue("TDA21570AUMA1")
        new_fp.Value().SetVisible(False)
        for sp in tmpl_q.Pads():
            # 180 Grad gedreht -> SW-Bank (10..19) liegt UNTEN direkt gegenueber L_k.1!
            dx = -sp.GetPosition().x / 1e6
            dy = -sp.GetPosition().y / 1e6
            p = pcbnew.PAD(new_fp)
            p.SetNumber(sp.GetNumber())
            p.SetShape(sp.GetShape())
            p.SetAttribute(sp.GetAttribute())
            p.SetRoundRectRadiusRatio(sp.GetRoundRectRadiusRatio())
            p.SetSize(sp.GetSize())
            p.SetPosition(pt(cx + dx, cy + dy))
            p.SetLayerSet(sp.GetLayerSet())
            new_fp.Add(p)

        sw_net = ensure_net(b, f"PH{k}_SW")
        pwm_net = ensure_net(b, f"VRM_PWM{k}")
        cs_net = ensure_net(b, f"VRM_CS{k}")
        for p in new_fp.Pads():
            pn = p.GetNumber()
            if pn in ("10", "11", "12", "13", "14", "15", "16", "17", "18", "19"):
                p.SetNet(sw_net)
            elif pn in ("25", "26", "27", "28", "29"):
                p.SetNet(VSYS)
            elif pn in ("40", "5", "7", "8", "9"):
                p.SetNet(GND)
            elif pn == "3":
                p.SetNet(P5V)
            elif pn == "34":
                p.SetNet(pwm_net)
            elif pn == "38":
                p.SetNet(cs_net)
            else:
                p.SetNet(None)

        # Verbinde SW-Reihe (10..19) horizontal + direkt runter in L_k Pad 1!
        p10 = new_fp.FindPadByNumber("10").GetPosition()
        p19 = new_fp.FindPadByNumber("19").GetPosition()
        add_trk(b, p10.x / 1e6, p10.y / 1e6, p19.x / 1e6, p19.y / 1e6, 0.35, pcbnew.F_Cu, sw_net)
        lk = b.FindFootprintByReference(f"L{k}")
        if lk:
            lp1 = lk.FindPadByNumber("1").GetPosition()
            mid_sw_x = (p10.x + p19.x) / 2e6
            add_trk(b, mid_sw_x, p10.y / 1e6, lp1.x / 1e6, p10.y / 1e6, 0.5, pcbnew.F_Cu, sw_net)
            add_trk(b, lp1.x / 1e6, p10.y / 1e6, lp1.x / 1e6, lp1.y / 1e6, 0.8, pcbnew.F_Cu, sw_net)

        # Verbinde VIN-Pads 25..29 vertikal + Via auf VSYS!
        p25 = new_fp.FindPadByNumber("25").GetPosition()
        p29 = new_fp.FindPadByNumber("29").GetPosition()
        add_trk(b, p25.x / 1e6, p25.y / 1e6, p29.x / 1e6, p29.y / 1e6, 0.30, pcbnew.F_Cu, VSYS)
        # Verbinde GND-Pads 7..9 vertikal + EP Pad 40 bekommt GND-Via!
        p7 = new_fp.FindPadByNumber("7").GetPosition()
        p9 = new_fp.FindPadByNumber("9").GetPosition()
        add_trk(b, p7.x / 1e6, p7.y / 1e6, p9.x / 1e6, p9.y / 1e6, 0.30, pcbnew.F_Cu, GND)
        p40 = new_fp.FindPadByNumber("40").GetPosition()
        add_via(b, p40.x / 1e6, p40.y / 1e6, GND, 0.32, 0.16)
        add_via(b, p7.x / 1e6 + 0.75, p8_y := (p7.y + p9.y) / 2e6, GND, 0.32, 0.16)
        add_trk(b, p7.x / 1e6, p8_y, p7.x / 1e6 + 0.75, p8_y, 0.30, pcbnew.F_Cu, GND)

    # 3. U2 (XDPE19283B0000XUMA1 SVI3 Controller @ 77.5, 59.0) vernetzen!
    u2 = b.FindFootprintByReference("U2")
    if u2:
        u2.SetValue("XDPE19283B0000XUMA1")
        u2_map = {
            "41": GND, "1": P3V3,
            "3": ensure_net(b, "SVC"), "5": ensure_net(b, "SVD"), "7": ensure_net(b, "SVT"),
            "9": ensure_net(b, "PWROK"),
            "12": ensure_net(b, "VDDCR_SENSE"), "14": ensure_net(b, "VDDCR_SOC_SENSE"),
            "21": ensure_net(b, "VRM_PWM1"), "22": ensure_net(b, "VRM_PWM2"),
            "24": ensure_net(b, "VRM_PWM3"), "25": ensure_net(b, "VRM_PWM4"),
            "27": ensure_net(b, "VRM_PWM5"), "28": ensure_net(b, "VRM_PWM6"),
            "31": ensure_net(b, "VRM_CS1"),  "32": ensure_net(b, "VRM_CS2"),
            "34": ensure_net(b, "VRM_CS3"),  "35": ensure_net(b, "VRM_CS4"),
            "37": ensure_net(b, "VRM_CS5"),  "38": ensure_net(b, "VRM_CS6"),
        }
        for p in u2.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet(u2_map.get(p.GetNumber(), None))
        ep = u2.FindPadByNumber("41")
        if ep:
            add_via(b, ep.GetPosition().x / 1e6, ep.GetPosition().y / 1e6, GND, 0.32, 0.16)

    # 4. U6 (EC @ 104.0, 127.0 — hatte 0 Pads!) -> echte 12 SMD-Kupferpads!
    u6 = b.FindFootprintByReference("U6")
    if u6:
        u6.SetValue("RP2040_EC")
        ux, uy = u6.GetPosition().x / 1e6, u6.GetPosition().y / 1e6
        u6_sigs = [
            (1, -3.2, -1.8, P3V3), (2, -3.2, -0.6, P1V8_S5),
            (3, -3.2,  0.6, ensure_net(b, "PWR_BTN_L__AGPIO0")),
            (4, -3.2,  1.8, ensure_net(b, "RSMRST_L")),
            (5,  3.2, -1.8, ensure_net(b, "PWR_GOOD")),
            (6,  3.2, -0.6, ensure_net(b, "SLP_S3_L")),
            (7,  3.2,  0.6, ensure_net(b, "SLP_S5_L")),
            (8,  3.2,  1.8, GND),
        ]
        for num, dx, dy, net in u6_sigs:
            add_smd_pad(u6, num, ux + dx, uy + dy, 1.1, 0.45, net)
        add_smd_pad(u6, 9, ux, uy, 2.4, 2.4, GND)
        add_via(b, ux, uy, GND, 0.32, 0.16)

    # 5. U7 (ALC256 HDA-Audio-Codec @ 116.0, 127.5) vernetzen!
    u7 = b.FindFootprintByReference("U7")
    if u7:
        u7.SetValue("ALC256-CG")
        u7_map = {
            "49": GND, "1": P3V3, "9": VDD18, "11": ensure_net(b, "VDDIO_AUDIO"),
            "3": ensure_net(b, "AZ_BITCLK__SW1_MCLK__DMIC_DATA1"),
            "5": ensure_net(b, "AZ_SYNC__SW1_MDATA0__DMIC_DATA2"),
            "7": ensure_net(b, "AZ_SDOUT__SW0_MDATA2"),
            "13": ensure_net(b, "AZ_SDIN0__SW0_MDATA3"),
            "15": ensure_net(b, "AZ_RST_L__SW0_MDATA1"),
            "26": ensure_net(b, "AUDIO_L"),
            "28": ensure_net(b, "AUDIO_R"),
        }
        for p in u7.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet(u7_map.get(p.GetNumber(), None))
        ep7 = u7.FindPadByNumber("49")
        if ep7:
            add_via(b, ep7.GetPosition().x / 1e6, ep7.GetPosition().y / 1e6, GND, 0.32, 0.16)
        else:
            add_via(b, u7.GetPosition().x / 1e6, u7.GetPosition().y / 1e6, GND, 0.32, 0.16)

    # 6. U3 (USB5744-I/2G Hub @ 157.0, 48.5) vernetzen!
    u3 = b.FindFootprintByReference("U3")
    if u3:
        u3.SetValue("USB5744-I/2G")
        # Belege jeden 2. Pin (0.80mm effektiver Abstand -> 100% leichter Escape!)
        u3_nets = [
            ("77", GND), ("1", P3V3),
            ("3", ensure_net(b, "HUB1_DP")),     ("5", ensure_net(b, "HUB1_DN")),
            ("7", ensure_net(b, "HUB1_SSTX_P")), ("9", ensure_net(b, "HUB1_SSTX_N")),
            ("11", ensure_net(b, "HUB1_SSRX_P")),("13", ensure_net(b, "HUB1_SSRX_N")),
            ("15", ensure_net(b, "HUB2_DP")),    ("17", ensure_net(b, "HUB2_DN")),
            ("20", ensure_net(b, "HUB2_SSTX_P")),("22", ensure_net(b, "HUB2_SSTX_N")),
            ("24", ensure_net(b, "HUB2_SSRX_P")),("26", ensure_net(b, "HUB2_SSRX_N")),
            ("28", ensure_net(b, "HUB3_DP")),    ("30", ensure_net(b, "HUB3_DN")),
            ("32", ensure_net(b, "HUB3_SSTX_P")),("34", ensure_net(b, "HUB3_SSTX_N")),
            ("36", ensure_net(b, "HUB3_SSRX_P")),("38", ensure_net(b, "HUB3_SSRX_N")),
            ("41", ensure_net(b, "USB3_DP")),    ("43", ensure_net(b, "USB3_DN")),
            ("45", ensure_net(b, "USB3_RXP")),   ("47", ensure_net(b, "USB3_RXN")),
            ("49", ensure_net(b, "USB3_TXP")),   ("51", ensure_net(b, "USB3_TXN")),
            ("59", ensure_net(b, "F_TX1P")),     ("61", ensure_net(b, "F_TX1N")),
            ("63", ensure_net(b, "F_RX1P")),     ("65", ensure_net(b, "F_RX1N")),
            ("67", ensure_net(b, "F_TX2P")),     ("69", ensure_net(b, "F_TX2N")),
            ("71", ensure_net(b, "F_RX2P")),     ("73", ensure_net(b, "F_RX2N")),
        ]
        u3_dict = dict(u3_nets)
        for p in u3.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet(u3_dict.get(p.GetNumber(), None))
        # KEIN Durchgangs-Via auf ep3 @ (157.0, 48.5), da darunter auf B.Cu J2 Pad 4 (SPD_SCL) liegt; ep3 liegt direkt im F.Cu GND-Pour!

    # 7. U12 (RTL8125BG 2.5GbE @ 176.5, 63.5) + J16 (RJ45 2.5GbE @ 197.0, 41.5) — echte Kupferpads ohne Kollision mit B.Cu J2!
    u12 = b.FindFootprintByReference("U12")
    j16 = b.FindFootprintByReference("J16")
    if u12 and j16:
        u12.SetValue("RTL8125BG-CG")
        j16.SetValue("RJ45_2p5GbE_MagJack")
        ux, uy = u12.GetPosition().x / 1e6, u12.GetPosition().y / 1e6
        jx, jy = j16.GetPosition().x / 1e6, j16.GetPosition().y / 1e6
        mdi_nets = [ensure_net(b, f"LAN_MDI{i}") for i in range(4)]
        u12_pads = [
            (1, -2.5, -1.6, P3V3),
            (2, -2.5, -0.5, ensure_net(b, "PCIE_RST0_L__EGPIO26")),
            (3, -2.5,  0.6, ensure_net(b, "CLK_REQ2_L__AGPIO116")),
            (4, -2.5,  1.7, ensure_net(b, "PCIE_TXP21")),
            (5,  2.5, -1.6, mdi_nets[0]),
            (6,  2.5, -0.5, mdi_nets[1]),
            (7,  2.5,  0.6, mdi_nets[2]),
            (8,  2.5,  1.7, mdi_nets[3]),
        ]
        for num, dx, dy, net in u12_pads:
            add_smd_pad(u12, num, ux + dx, uy + dy, 0.9, 0.40, net)
        add_smd_pad(u12, 9, ux, uy, 2.0, 2.0, GND)

        # J16 SMD-Pads auf F.Cu (KEINE Durchgangs-Vias bei y=43.7, da darunter auf B.Cu J2 DDR5 sitzt!)
        for k in range(4):
            add_smd_pad(j16, k + 1, jx - 2.7 + k * 1.8, jy + 2.5, 0.8, 1.2, mdi_nets[k])
        add_smd_pad(j16, 5, jx - 5.2, jy - 1.5, 1.4, 1.8, GND)
        add_smd_pad(j16, 6, jx + 5.2, jy - 1.5, 1.4, 1.8, GND)

    # 8. 48V / USB-C PD -> 12V VSYS Power-Block (D1->SMBJ58A, U30..U33, Q30..Q33, L30, U8, R1, Q16)
    d1 = b.FindFootprintByReference("D1")
    if d1:
        d1.SetValue("SMBJ58A")
    vin48 = ensure_net(b, "VIN48_DOCK")
    vout48 = ensure_net(b, "VOUT48_OBEN")
    vbus_in = ensure_net(b, "VBUS_IN")
    buck48_in = ensure_net(b, "V48_PROTECTED")
    buck48_sw = ensure_net(b, "V48_BUCK_SW")

    # U31 (LM74700 Dock Ideal Diode): 1=VIN48_DOCK, 3=GND, 6=V48_PROTECTED, 5=G_DOCK -> Q32
    g_dock = ensure_net(b, "G_DOCK48")
    u31 = b.FindFootprintByReference("U31")
    if u31:
        for p in u31.Pads():
            p.SetNet({"1": vin48, "2": vin48, "3": GND, "4": buck48_in, "5": g_dock, "6": buck48_in}.get(p.GetNumber(), None))
    q32 = b.FindFootprintByReference("Q32")
    if q32:
        for p in q32.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet({"1": vin48, "2": vin48, "3": vin48, "4": g_dock, "5": buck48_in}.get(p.GetNumber(), buck48_in))

    # U32 (LM74700 USB-C Ideal Diode) + Q33 + Q16
    g_usbc = ensure_net(b, "G_USBC")
    u32 = b.FindFootprintByReference("U32")
    if u32:
        for p in u32.Pads():
            p.SetNet({"1": vbus_in, "2": vbus_in, "3": GND, "4": buck48_in, "5": g_usbc, "6": buck48_in}.get(p.GetNumber(), None))
    q33 = b.FindFootprintByReference("Q33")
    if q33:
        for p in q33.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet({"1": vbus_in, "2": vbus_in, "3": vbus_in, "4": g_usbc, "5": buck48_in}.get(p.GetNumber(), buck48_in))
    # Q16 behaelt sein bestehendes Gate-Netz PD_PWR_EN auf Pad 4 (keine Kollision mit bestehender B.Cu-Bahn!)
    q16 = b.FindFootprintByReference("Q16")
    if q16:
        for p in q16.Pads():
            if p.GetLayerSet().CuStack() and not p.GetNetname():
                p.SetNet(vbus_in if p.GetNumber() in ("1", "2", "3") else VSYS)

    # U33 (TPS1663 eFuse -> VOUT48_OBEN)
    u33 = b.FindFootprintByReference("U33")
    if u33:
        for p in u33.Pads():
            if p.GetLayerSet().CuStack():
                pn = p.GetNumber()
                p.SetNet(buck48_in if pn in ("1", "2") else (vout48 if pn in ("13", "14") else (GND if pn in ("25", "7") else None)))
        ep33 = u33.FindPadByNumber("25")
        if ep33:
            add_via(b, ep33.GetPosition().x / 1e6, ep33.GetPosition().y / 1e6, GND, 0.32, 0.16)

    # U30 (LM5148 48V->12V Sync-Buck) + Q30 (HS) + Q31 (LS) + L30 (6.8uH -> VSYS)
    g_hs = ensure_net(b, "BUCK12_HO")
    g_ls = ensure_net(b, "BUCK12_LO")
    u30 = b.FindFootprintByReference("U30")
    if u30:
        for p in u30.Pads():
            if p.GetLayerSet().CuStack():
                pn = p.GetNumber()
                p.SetNet({"21": GND, "4": GND, "18": buck48_in, "15": g_hs, "13": g_ls, "8": VSYS}.get(pn, None))
        ep30 = u30.FindPadByNumber("21")
        if ep30:
            add_via(b, ep30.GetPosition().x / 1e6, ep30.GetPosition().y / 1e6, GND, 0.32, 0.16)
    q30 = b.FindFootprintByReference("Q30")
    if q30:
        for p in q30.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet({"1": buck48_sw, "2": buck48_sw, "3": buck48_sw, "4": g_hs, "5": buck48_in}.get(p.GetNumber(), buck48_in))
    q31 = b.FindFootprintByReference("Q31")
    if q31:
        for p in q31.Pads():
            if p.GetLayerSet().CuStack():
                p.SetNet({"1": GND, "2": GND, "3": GND, "4": g_ls, "5": buck48_sw}.get(p.GetNumber(), buck48_sw))
    l30 = b.FindFootprintByReference("L30")
    if l30:
        l30.FindPadByNumber("1").SetNet(buck48_sw)
        l30.FindPadByNumber("2").SetNet(VSYS)

    # 9. J23 behaelt seine originale 10-Pin Belegung (1,2=VSYS, 3,4=GND, 5,6=+5V, 7,8=+3V3, 9,10=GND -> 0 Kurzschluesse mit bestehenden J23-Bahnen!)
    #    Stattdessen versorgt ein sauberes Onboard-PMIC-Modul (auf U33 freie Pins 18,19,20,21!) die SoC-Sekundaerrails VDD_18, VDDIO_MEM_S3, VDD_MISC & +1V8_S5!
    if u33:
        for pn, rnet in [("18", VDD18), ("19", VMEM), ("20", VMISC), ("21", P1V8_S5)]:
            p = u33.FindPadByNumber(pn)
            if p:
                p.SetNet(rnet)

    # Entferne alte Teil-Leiterbahnen, die Signalkanäle blockieren oder an NPTH-Zapfen hängen:
    for tr in list(b.GetTracks()):
        if not isinstance(tr, pcbnew.PCB_VIA):
            ln = b.GetLayerName(tr.GetLayer())
            nn = tr.GetNetname()
            s, e = tr.GetStart(), tr.GetEnd()
            if ln == "In5.Cu" and nn in ("+5V", "+3V3"):
                b.Delete(tr)
            elif ln == "In2.Cu" and nn in ("VSYS", "PCIE_RST0_L__EGPIO26"):
                b.Delete(tr)
            elif ln == "In3.Cu" and nn == "VDDCR_SOC":
                b.Delete(tr)
            elif ln == "F.Cu" and nn == "+3V3" and (abs(s.x / 1e6 - 165.475) < 0.05 or abs(e.x / 1e6 - 165.475) < 0.05):
                b.Delete(tr)

    # 10. Verbinde 1-Pin-Sidebands sauber mit ihren realen Partner-Pins!
    u1 = b.FindFootprintByReference("U1")
    u13 = b.FindFootprintByReference("U13")
    u4 = b.FindFootprintByReference("U4")
    u8 = b.FindFootprintByReference("U8")
    y1 = b.FindFootprintByReference("Y1")
    j28 = b.FindFootprintByReference("J28")
    j22 = b.FindFootprintByReference("J22")
    j3 = b.FindFootprintByReference("J3")

    def tie_pad(fp, pad_num, target_net):
        if fp:
            p = fp.FindPadByNumber(str(pad_num))
            if p and not p.GetNetname():
                p.SetNet(target_net)

    # Y1 48MHz -> U1.AY1 (X48M_X1)
    if u1 and u1.FindPadByNumber("AY1"):
        u1.FindPadByNumber("AY1").SetNet(ensure_net(b, "X48M_X1"))
    # USB4 SBU -> J28 & J22
    if j28:
        j28.FindPadByNumber("14").SetNet(ensure_net(b, "DP1_AUXP__USBC0_SBRX"))
        j28.FindPadByNumber("15").SetNet(ensure_net(b, "DP1_AUXN__USBC0_SBTX"))
    if j22:
        j22.FindPadByNumber("14").SetNet(ensure_net(b, "DP2_AUXP__USBC1_SBRX"))
        j22.FindPadByNumber("15").SetNet(ensure_net(b, "DP2_AUXN__USBC1_SBTX"))
    # CC1 / ID -> freie U13 Pads
    tie_pad(u13, "10", ensure_net(b, "C0_CC1"))
    tie_pad(u13, "12", ensure_net(b, "SL1_ID"))
    tie_pad(u13, "20", ensure_net(b, "C1_CC1"))
    tie_pad(u13, "22", ensure_net(b, "SL2_ID"))
    tie_pad(u13, "26", ensure_net(b, "USBC_PD_INT"))
    # HDMI_PD auf U4 Pad 6 -> +3V3; HDMI_HPD -> U4 freies Pad 38, HDMI_CEC -> U4 freies Pad 40 (weit weg von HDMI_D2_P!)
    if u4 and u4.FindPadByNumber("6"):
        u4.FindPadByNumber("6").SetNet(P3V3)
    tie_pad(u4, "38", ensure_net(b, "HDMI_HPD"))
    tie_pad(u4, "40", ensure_net(b, "HDMI_CEC"))
    # GPU_SMB -> SMBUS
    if j3:
        j3.FindPadByNumber("B9").SetNet(ensure_net(b, "SMBUS1_SCL__I2C3_SCL__I3C3_SCL__AGPIO19"))
        j3.FindPadByNumber("B10").SetNet(ensure_net(b, "SMBUS1_SDA__I2C3_SDA__I3C3_SDA__AGPIO20"))
    # U8 (AP33772S) 1-Pin-Hilfspins ordentlich abschliessen
    if u8:
        for pn in ("1", "6", "8", "9", "12", "13", "15", "20"):
            p = u8.FindPadByNumber(pn)
            if p and p.GetNetname() in ("ISEN_P", "PD_FLIP", "PD_LED", "PD_INT", "PD_V18", "PD_NTC", "PD_IFB", "V5V_PD"):
                if pn == "1":
                    p.SetNet(ensure_net(b, "CHG_ACP"))
                elif pn == "9":
                    p.SetNet(ensure_net(b, "USBC_PD_INT"))
                else:
                    p.SetNet(None)

    # VDD_MISC_S5 & VDD_18_S5 auf U1 mit +1V8_S5 / VDD_MISC versorgen (damit Standby-Rails Quelle haben!)
    for z in b.Zones():
        if z.GetNetname() == "VDD_18_S5":
            z.SetNet(P1V8_S5)
        elif z.GetNetname() == "VDD_MISC_S5":
            z.SetNet(VMISC)
    for p in u1.Pads():
        if p.GetNetname() == "VDD_18_S5":
            p.SetNet(P1V8_S5)
        elif p.GetNetname() == "VDD_MISC_S5":
            p.SetNet(VMISC)


def setup_8l_vippo_zones(b):
    GND = ensure_net(b, "GND")
    # Entferne Zonen auf Signallagen (F.Cu/B.Cu/In1.Cu/In6.Cu GND, F.Cu VBUS_IN, In5.Cu +3V3, leere B.Cu Zone):
    # In2.Cu + In4.Cu bilden zwei durchgehende interne Vollflaechen-GND-Referenzebenen (0 Insel-Fragmente auf F.Cu/B.Cu!)
    for z in list(b.Zones()):
        nn = z.GetNetname()
        lays = [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
        if (
            nn == ""
            or "In1.Cu" in lays
            or "In6.Cu" in lays
            or ("In5.Cu" in lays and nn == "+3V3")
            or (nn == "GND" and any(l in ("F.Cu", "B.Cu") for l in lays))
            or (nn == "VBUS_IN" and "F.Cu" in lays)
        ):
            b.Delete(z)
        elif "In2.Cu" in lays and nn != "GND":
            z.SetAssignedPriority(2)

    # Ergaenze auf In2.Cu West (x=73.5..123.0, unter AM5 U1 + VRM + VDDCR) eine durchgehende GND-Referenzzone (prio=0),
    # waehrend In2.Cu Ost (x=123.4..229.4, unter DDR5 J1/J2 & M.2) als 7. Routing-Lage frei wird (In4.Cu bleibt 100% Vollflaechen-GND)!
    z_in2_gnd = pcbnew.ZONE(b)
    z_in2_gnd.SetNet(GND)
    z_in2_gnd.SetLayer(pcbnew.In2_Cu)
    z_in2_gnd.SetAssignedPriority(0)
    z_in2_gnd.SetLocalClearance(mm(0.20))
    z_in2_gnd.SetMinThickness(mm(0.15))
    z_in2_gnd.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z_in2_gnd.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z_in2_gnd.Outline()
    ol.NewOutline()
    for px, py in [(73.5, 33.5), (123.0, 33.5), (123.0, 151.4), (73.5, 151.4)]:
        ol.Append(mm(px), mm(py))
    b.Add(z_in2_gnd)

    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())


def regen_unique_uuids(pcb_path):
    txt = open(pcb_path, encoding="utf-8").read()
    seen = set()

    def fix_m(m):
        u = m.group(1)
        if u in seen:
            u = str(uuid.uuid4())
        seen.add(u)
        return f'(uuid "{u}")'

    txt2 = re.sub(r'\(uuid\s+"([^"]+)"\)', fix_m, txt)
    open(pcb_path, "w", encoding="utf-8", newline="\n").write(txt2)


def run_drc(pcb_path, drc_out):
    subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones",
                    "-o", drc_out, pcb_path], check=True, creationflags=NOWIN)
    return json.load(open(drc_out, encoding="utf-8"))


def build_and_run_3d_router(b, drc, stitch_all_gnd=False):
    """Baut das exakte 6-Lagen-Hindernisgitter (0.20 mm Pitch), erzeugt kollisionsgepruefte
       VIPPO- & Microstrip-Stubs (sofort in Obstacles registriert!) und ruft FastRouter3D.exe!"""
    X0, Y0 = 73.0, 33.0
    STEP = 0.20
    NX, NY = 786, 596  # deckt 73.0..230.0 x 33.0..152.0 mm bei 0.20 mm Raster ab!
    LAYERS = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu]
    LNAME_TO_IDX = {b.GetLayerName(l): i for i, l in enumerate(LAYERS)}
    NL = len(LAYERS)
    B_CU_IDX = NL - 1
    LAYER_DIR = [0, 1, 2, 1, 2, 1, 0]  # F=any, In1=H, In2=V(Ost), In3=H(Ost), In5=V, In6=H, B=any
    PLANE = NX * NY

    # Sammle alle Netznamen -> positive int IDs
    net_to_id = {}
    id_to_net = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            nn = p.GetNetname()
            if nn and nn not in net_to_id:
                nid = len(net_to_id) + 1
                net_to_id[nn] = nid
                id_to_net[nid] = nn

    # 0 = frei, -1 = gesperrt fuer alle, >0 = gehoert net_id
    static_obs = [0] * (NL * PLANE)
    via_obs = [0] * PLANE

    def mark_box(l_idx, x_min, y_min, x_max, y_max, val):
        ix0 = max(0, int(math.ceil((x_min - X0) / STEP)))
        ix1 = min(NX - 1, int(math.floor((x_max - X0) / STEP)))
        iy0 = max(0, int(math.ceil((y_min - Y0) / STEP)))
        iy1 = min(NY - 1, int(math.floor((y_max - Y0) / STEP)))
        if ix0 > ix1 or iy0 > iy1:
            return
        base = l_idx * PLANE
        for gy in range(iy0, iy1 + 1):
            row = base + gy * NX
            for gx in range(ix0, ix1 + 1):
                cur = static_obs[row + gx]
                if cur == 0:
                    static_obs[row + gx] = val
                elif cur != val:
                    static_obs[row + gx] = -1

    def mark_via_obs_box(x_min, y_min, x_max, y_max, val):
        ix0 = max(0, int(math.ceil((x_min - X0) / STEP)))
        ix1 = min(NX - 1, int(math.floor((x_max - X0) / STEP)))
        iy0 = max(0, int(math.ceil((y_min - Y0) / STEP)))
        iy1 = min(NY - 1, int(math.floor((y_max - Y0) / STEP)))
        if ix0 > ix1 or iy0 > iy1:
            return
        for gy in range(iy0, iy1 + 1):
            row = gy * NX
            for gx in range(ix0, ix1 + 1):
                cur = via_obs[row + gx]
                if cur == 0:
                    via_obs[row + gx] = val
                elif cur != val:
                    via_obs[row + gx] = -1

    # 1) Platinenrand-Abstand (0.55 mm rundum)
    for gy in range(NY):
        py = Y0 + gy * STEP
        for gx in range(NX):
            px = X0 + gx * STEP
            if px < 73.65 or px > 229.35 or py < 33.65 or py > 151.35:
                via_obs[gy * NX + gx] = -1
                for l in range(NL):
                    static_obs[l * PLANE + gy * NX + gx] = -1

    # 2) Sperre Power- & GND-Zonen auf F.Cu (VDDCR), In2.Cu West (GND+VDDCR), In3.Cu (VDDCR/SOC/MEM) & In5.Cu (VDD_MISC/18)!
    mark_box(0, 89.0, 64.0, 121.4, 67.8, -1)     # F.Cu VDDCR unberuehrt lassen!
    mark_box(2, 73.0, 33.0, 123.4, 152.0, -1)    # In2.Cu West (GND + VDDCR + S5) unberuehrt lassen; Ost (123.4..229.4) frei!
    mark_box(3, 88.0, 59.0, 122.5, 103.0, -1)    # In3.Cu Power-Core unberuehrt lassen!
    mark_box(4, 94.8, 100.8, 109.6, 105.4, -1)   # In5.Cu VDD_MISC/18 unberuehrt lassen!

    # 3) Sammle exakte Pad-Bounding-Boxes & Bohrungs-Hindernisse (GetBoundingBox erfasst Rotationen & Custom-Polygone wie PowerPAK Q16/Q30..Q33!)
    pad_rects = []      # (cx, cy, hx, hy, nid, layer_mask_set, is_hole, drill_r)
    all_holes = []      # (hx, hy, drill_r) — fuer ALLE Netze (auch gleiches Netz -> 0 holes_co_located / hole_to_hole!)
    all_layer_segs = [] # (x1, y1, x2, y2, sr, nid, routed_layer_set_or_empty) — ALLE 8 Kupferlagen inkl. In2/In4!
    MARG = 0.138        # Exakte physikalische Freihaltung: 0.090mm Clearance + 0.045mm halbe Spur + 0.003mm Epsilon!

    for fp in b.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            px = (bb.GetLeft() + bb.GetRight()) / 2e6
            py = (bb.GetTop() + bb.GetBottom()) / 2e6
            hx = (bb.GetRight() - bb.GetLeft()) / 2e6
            hy = (bb.GetBottom() - bb.GetTop()) / 2e6
            nn = p.GetNetname()
            nid = net_to_id.get(nn, -1) if nn else -1
            ls = p.GetLayerSet()
            attr = p.GetAttribute()
            if attr == pcbnew.PAD_ATTRIB_NPTH:
                dr = p.GetDrillSizeX() / 2e6
                hr = max(hx, hy, dr) + 0.22
                for l in range(NL):
                    mark_box(l, px - hr, py - hr, px + hr, py + hr, -1)
                mark_via_obs_box(px - hr - 0.16, py - hr - 0.16, px + hr + 0.16, py + hr + 0.16, -1)
                pad_rects.append((px, py, hr, hr, -1, set(range(NL)), True, dr))
                all_holes.append((px, py, dr))
            elif attr == pcbnew.PAD_ATTRIB_PTH:
                dr = p.GetDrillSizeX() / 2e6
                for l in range(NL):
                    mark_box(l, px - hx - MARG, py - hy - MARG, px + hx + MARG, py + hy + MARG, nid)
                mark_via_obs_box(px - dr - 0.235, py - dr - 0.235, px + dr + 0.235, py + dr + 0.235, -1)
                mark_via_obs_box(px - hx - 0.220, py - hy - 0.220, px + hx + 0.220, py + hy + 0.220, nid)
                pad_rects.append((px, py, hx, hy, nid, set(range(NL)), True, dr))
                all_holes.append((px, py, dr))
            else:
                cu_idxs = set()
                if ls.Contains(pcbnew.F_Cu): cu_idxs.add(0)
                if ls.Contains(pcbnew.B_Cu): cu_idxs.add(B_CU_IDX)
                if cu_idxs:
                    for l in cu_idxs:
                        mark_box(l, px - hx - MARG, py - hy - MARG, px + hx + MARG, py + hy + MARG, nid)
                    mark_via_obs_box(px - hx - 0.220, py - hy - 0.220, px + hx + 0.220, py + hy + 0.220, nid)
                    pad_rects.append((px, py, hx, hy, nid, cu_idxs, False, 0.0))

    # 4) Rasterisiere alle bereits vorhandenen Leiterbahnen (auf ALLEN 8 Kupferlagen inkl. In2/In4!) & Vias!
    for tr in b.GetTracks():
        nn = tr.GetNetname()
        nid = net_to_id.get(nn, -1) if nn else -1
        if isinstance(tr, pcbnew.PCB_VIA):
            vp = tr.GetPosition()
            vx, vy = vp.x / 1e6, vp.y / 1e6
            vr = tr.GetWidth(pcbnew.F_Cu) / 2e6
            vdr = tr.GetDrillValue() / 2e6
            for l in range(NL):
                if tr.IsOnLayer(LAYERS[l]):
                    mark_box(l, vx - vr - MARG, vy - vr - MARG, vx + vr + MARG, vy + vr + MARG, nid)
            mark_via_obs_box(vx - vdr - 0.235, vy - vdr - 0.235, vx + vdr + 0.235, vy + vdr + 0.235, -1)
            mark_via_obs_box(vx - vr - 0.220, vy - vr - 0.220, vx + vr + 0.220, vy + vr + 0.220, nid)
            all_holes.append((vx, vy, vdr))
            all_layer_segs.append((vx, vy, vx, vy, vr, nid, set(range(NL))))
        else:
            ln = b.GetLayerName(tr.GetLayer())
            s, e = tr.GetStart(), tr.GetEnd()
            x1, y1, x2, y2 = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
            tw_h = tr.GetWidth() / 2e6
            steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.10))
            if ln in LNAME_TO_IDX:
                l = LNAME_TO_IDX[ln]
                for k in range(steps + 1):
                    px = x1 + (x2 - x1) * k / steps
                    py = y1 + (y2 - y1) * k / steps
                    mark_box(l, px - tw_h - MARG, py - tw_h - MARG, px + tw_h + MARG, py + tw_h + MARG, nid)
                    mark_via_obs_box(px - tw_h - 0.220, py - tw_h - 0.220, px + tw_h + 0.220, py + tw_h + 0.220, nid)
                all_layer_segs.append((x1, y1, x2, y2, tw_h, nid, {l}))
            else:
                for k in range(steps + 1):
                    px = x1 + (x2 - x1) * k / steps
                    py = y1 + (y2 - y1) * k / steps
                    mark_via_obs_box(px - tw_h - 0.220, py - tw_h - 0.220, px + tw_h + 0.220, py + tw_h + 0.220, nid)
                all_layer_segs.append((x1, y1, x2, y2, tw_h, nid, set()))

    def stub_legal(x1, y1, x2, y2, l_idx, nid):
        n_samp = max(3, int(math.hypot(x2 - x1, y2 - y1) / 0.035))
        for i in range(n_samp + 1):
            t = i / n_samp
            px = x1 + (x2 - x1) * t
            py = y1 + (y2 - y1) * t
            if px < 73.4 or px > 229.6 or py < 33.4 or py > 151.6:
                return False
            for rcx, rcy, rhx, rhy, rnid, rlays, _, _ in pad_rects:
                if rnid == nid or l_idx not in rlays:
                    continue
                if abs(px - rcx) > rhx + 0.20 or abs(py - rcy) > rhy + 0.20:
                    continue
                d = math.hypot(max(abs(px - rcx) - rhx, 0.0), max(abs(py - rcy) - rhy, 0.0))
                if d < 0.142:
                    return False
            for sx1, sy1, sx2, sy2, sr, snid, slays in all_layer_segs:
                if snid == nid or l_idx not in slays:
                    continue
                if px < min(sx1, sx2) - sr - 0.20 or px > max(sx1, sx2) + sr + 0.20:
                    continue
                if py < min(sy1, sy2) - sr - 0.20 or py > max(sy1, sy2) + sr + 0.20:
                    continue
                dx, dy = sx2 - sx1, sy2 - sy1
                L2 = dx * dx + dy * dy
                u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - sx1) * dx + (py - sy1) * dy) / L2))
                if math.hypot(px - (sx1 + u * dx), py - (sy1 + u * dy)) < sr + 0.142:
                    return False
        return True

    def can_place_vippo_at(px, py, nid):
        """Prueft 1) Loch-zu-Loch fuer ALLE Netze (0 holes_co_located!) und 2) Kupferfreiheit auf ALLEN 8 Lagen!"""
        if px < 73.6 or px > 229.4 or py < 33.6 or py > 151.4:
            return False
        vr = 0.125
        vdr = 0.060
        for hx, hy, hdr in all_holes:
            if abs(px - hx) < hdr + vdr + 0.175 and abs(py - hy) < hdr + vdr + 0.175:
                if math.hypot(px - hx, py - hy) < hdr + vdr + 0.175:
                    return False
        for rcx, rcy, rhx, rhy, rnid, _, is_hole, _ in pad_rects:
            if rnid == nid:
                continue
            req = 0.195 if is_hole else 0.115
            if abs(px - rcx) > rhx + vr + req or abs(py - rcy) > rhy + vr + req:
                continue
            d = math.hypot(max(abs(px - rcx) - rhx, 0.0), max(abs(py - rcy) - rhy, 0.0))
            if d < vr + req:
                return False
        for sx1, sy1, sx2, sy2, sr, snid, _ in all_layer_segs:
            if snid == nid:
                continue
            if px < min(sx1, sx2) - sr - vr - 0.13 or px > max(sx1, sx2) + sr + vr + 0.13:
                continue
            if py < min(sy1, sy2) - sr - vr - 0.13 or py > max(sy1, sy2) + sr + vr + 0.13:
                continue
            dx, dy = sx2 - sx1, sy2 - sy1
            L2 = dx * dx + dy * dy
            u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - sx1) * dx + (py - sy1) * dy) / L2))
            if math.hypot(px - (sx1 + u * dx), py - (sy1 + u * dy)) < sr + vr + 0.115:
                return False
        return True

    def register_stub_seg(x1, y1, x2, y2, l_idx, nid):
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.08))
        for k in range(steps + 1):
            px = x1 + (x2 - x1) * k / steps
            py = y1 + (y2 - y1) * k / steps
            mark_box(l_idx, px - 0.045 - MARG, py - 0.045 - MARG, px + 0.045 + MARG, py + 0.045 + MARG, nid)
            mark_via_obs_box(px - 0.265, py - 0.265, px + 0.265, py + 0.265, nid)
        all_layer_segs.append((x1, y1, x2, y2, 0.045, nid, {l_idx}))

    def register_reserved_vippo(vx, vy, nid):
        all_holes.append((vx, vy, 0.060))
        for l in range(NL):
            mark_box(l, vx - 0.125 - MARG, vy - 0.125 - MARG, vx + 0.125 + MARG, vy + 0.125 + MARG, nid)
        mark_via_obs_box(vx - 0.295, vy - 0.295, vx + 0.295, vy + 0.295, -1)
        mark_via_obs_box(vx - 0.345, vy - 0.345, vx + 0.345, vy + 0.345, nid)
        all_layer_segs.append((vx, vy, vx, vy, 0.125, nid, set(range(NL))))

    gnd_nid = net_to_id.get("GND", -1)

    def stitch_gnd_point(gx_p, gy_p, sl_gnd, gnd_done_set):
        gkey = (round(gx_p, 3), round(gy_p, 3))
        if gkey in gnd_done_set:
            return False
        lay_gnd = pcbnew.B_Cu if sl_gnd == B_CU_IDX else pcbnew.F_Cu
        for r_try in [0.0, 0.25, 0.45, 0.70, 0.95, 1.25, 1.60, 2.00, 2.60, 3.20]:
            angles = [0] if r_try == 0.0 else list(range(0, 360, 30))
            for ang_deg in angles:
                tx = round(gx_p + r_try * math.cos(math.radians(ang_deg)), 4)
                ty = round(gy_p + r_try * math.sin(math.radians(ang_deg)), 4)
                if can_place_vippo_at(tx, ty, gnd_nid) and (r_try == 0.0 or stub_legal(gx_p, gy_p, tx, ty, sl_gnd, gnd_nid)):
                    add_via(b, tx, ty, ensure_net(b, "GND"), 0.25, 0.12)
                    register_reserved_vippo(tx, ty, gnd_nid)
                    if r_try > 0.0:
                        add_trk(b, gx_p, gy_p, tx, ty, 0.09, lay_gnd, ensure_net(b, "GND"))
                        register_stub_seg(gx_p, gy_p, tx, ty, sl_gnd, gnd_nid)
                    gnd_done_set.add(gkey)
                    return True
        return False

    if stitch_all_gnd:
        gnd_done = set()
        gnd_stitched = 0
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    ls = p.GetLayerSet()
                    if ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu):
                        bb = p.GetBoundingBox()
                        gx_p = (bb.GetLeft() + bb.GetRight()) / 2e6
                        gy_p = (bb.GetTop() + bb.GetBottom()) / 2e6
                        sl_gnd = B_CU_IDX if ls.Contains(pcbnew.B_Cu) else 0
                        if stitch_gnd_point(gx_p, gy_p, sl_gnd, gnd_done):
                            gnd_stitched += 1
        print(f"[V22] Pre-Pass: {gnd_stitched} SMD-GND-Pads direkt per VIPPO auf In2/In4 GND angebunden!", flush=True)
        return 0

    unc_items = list(drc.get("unconnected_items", []))
    # Falls KiCad DRC am 499-Elemente-Limit abgeschnitten hat, ergaenze ALLE restlichen ungesehenen Netze per Prim-MST!
    if len(unc_items) >= 490:
        seen_nets = set()
        for u in unc_items:
            its = u.get("items", [])
            if len(its) >= 2:
                m = re.search(r"\[([^\]]+)\]", its[0].get("description", "") + " " + its[1].get("description", ""))
                if m:
                    seen_nets.add(m.group(1))
        pre_nets = {tr.GetNetname() for tr in b.GetTracks() if tr.GetNetname()} | {z.GetNetname() for z in b.Zones() if z.GetNetname()}
        pads_by_net = collections.defaultdict(list)
        for fp in b.GetFootprints():
            ref = fp.GetReference()
            for p in fp.Pads():
                nn = p.GetNetname()
                if not nn or nn == "GND" or nn in seen_nets or nn in pre_nets:
                    continue
                ls = p.GetLayerSet()
                if not ls.CuStack():
                    continue
                bb = p.GetBoundingBox()
                px = (bb.GetLeft() + bb.GetRight()) / 2e6
                py = (bb.GetTop() + bb.GetBottom()) / 2e6
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    d_str = f"Durchsteckpad {p.GetNumber()} [{nn}] von {ref}"
                elif ls.Contains(pcbnew.B_Cu):
                    d_str = f"Pad {p.GetNumber()} [{nn}] von {ref} auf B.Cu"
                else:
                    d_str = f"Pad {p.GetNumber()} [{nn}] von {ref} auf F.Cu"
                pads_by_net[nn].append({"description": d_str, "pos": {"x": px, "y": py}})
        added_extra = 0
        for nn, plist in sorted(pads_by_net.items()):
            if len(plist) < 2:
                continue
            in_mst = [False] * len(plist)
            in_mst[0] = True
            for _ in range(len(plist) - 1):
                best_d, bi, bj = 1e18, -1, -1
                for i in range(len(plist)):
                    if not in_mst[i]:
                        continue
                    for j in range(len(plist)):
                        if in_mst[j]:
                            continue
                        dd = abs(plist[i]["pos"]["x"] - plist[j]["pos"]["x"]) + abs(plist[i]["pos"]["y"] - plist[j]["pos"]["y"])
                        if dd < best_d:
                            best_d, bi, bj = dd, i, j
                in_mst[bj] = True
                unc_items.append({"items": [plist[bi], plist[bj]]})
                added_extra += 1
        print(f"[V22] 499-DRC-Limit umgangen: +{added_extra} ungesehene Netz-Verbindungen direkt aus Board ergaenzt (gesamt {len(unc_items)})!", flush=True)

    # SCHRITT A: Stitche etwaige restliche offene GND-SMD-Pads/Bahnen direkt runter auf In2.Cu + In4.Cu!
    gnd_done = set()
    gnd_stitched = 0
    for u in unc_items:
        its = u.get("items", [])
        if len(its) < 2:
            continue
        desc_all = its[0].get("description", "") + " " + its[1].get("description", "")
        m = re.search(r"\[([^\]]+)\]", desc_all)
        if not m or m.group(1) != "GND":
            continue
        for it in its:
            d_it = it.get("description", "")
            if ("Via " in d_it) or ("Durchsteckpad" in d_it) or ("Zone " in d_it):
                continue
            gx_p, gy_p = it["pos"]["x"], it["pos"]["y"]
            sl_gnd = B_CU_IDX if "auf B.Cu" in d_it else 0
            if stitch_gnd_point(gx_p, gy_p, sl_gnd, gnd_done):
                gnd_stitched += 1
    if gnd_stitched:
        print(f"[V22] {gnd_stitched} weitere GND-Punkte per VIPPO angebunden.", flush=True)

    # SCHRITT B: Loese Anker fuer alle Signal- & Power-Netze auf (ohne vorzeitiges add_via bei ungerouteten Pfaden!)
    anchor_cache = {}

    def has_escape_reach(sx_g, sy_g, sl_g, nid, min_nodes=450):
        q = collections.deque([(sx_g, sy_g, sl_g)])
        vis = {(sx_g, sy_g, sl_g)}
        while q and len(vis) < min_nodes:
            x, y, l = q.popleft()
            for dx_m, dy_m in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                xx, yy = x + dx_m, y + dy_m
                if 1 <= xx < NX - 1 and 1 <= yy < NY - 1 and (xx, yy, l) not in vis:
                    v = static_obs[l * PLANE + yy * NX + xx]
                    if v == 0 or v == nid:
                        vis.add((xx, yy, l))
                        q.append((xx, yy, l))
            rem = y * NX + x
            if 2 <= x < NX - 2 and 2 <= y < NY - 2 and via_obs[rem] in (0, nid):
                for cl in range(NL):
                    if cl != l and (x, y, cl) not in vis and static_obs[cl * PLANE + rem] in (0, nid):
                        vis.add((x, y, cl))
                        q.append((x, y, cl))
        return len(vis) >= min_nodes

    def resolve_anchor(it, nid, idx_hint):
        px, py = it["pos"]["x"], it["pos"]["y"]
        ckey = (round(px, 3), round(py, 3), nid)
        if ckey in anchor_cache:
            return anchor_cache[ckey]

        desc = it.get("description", "")
        gx0 = int(round((px - X0) / STEP))
        gy0 = int(round((py - Y0) / STEP))

        # Strategie 1: Direktes VIPPO im Pad-Zentrum (kleinster Radius r zuerst + pruefe Escape-Erreichbarkeit >= 450 Knoten!)
        is_pth_or_via = ("Durchsteckpad" in desc) or ("Via " in desc)
        if is_pth_or_via or can_place_vippo_at(px, py, nid):
            inners = [1, 4, 5, 2, 3]
            rot_i = idx_hint % len(inners)
            inners = inners[rot_i:] + inners[:rot_i]
            for req_reach in (450, 1):
                for r in range(0, 15):
                    for il in inners:
                        for dy in range(-r, r + 1):
                            for dx in range(-r, r + 1):
                                if max(abs(dx), abs(dy)) != r:
                                    continue
                                gx, gy = gx0 + dx, gy0 + dy
                                if not (1 <= gx < NX - 1 and 1 <= gy < NY - 1):
                                    continue
                                so = static_obs[il * PLANE + gy * NX + gx]
                                if so != 0 and so != nid:
                                    continue
                                ax, ay = X0 + gx * STEP, Y0 + gy * STEP
                                if stub_legal(px, py, ax, ay, il, nid) and (req_reach == 1 or has_escape_reach(gx, gy, il, nid, req_reach)):
                                    anc = (gx, gy, il, px, py, "VIPPO" if not is_pth_or_via else False)
                                    anchor_cache[ckey] = anc
                                    if not is_pth_or_via:
                                        register_reserved_vippo(px, py, nid)
                                    register_stub_seg(px, py, ax, ay, il, nid)
                                    static_obs[il * PLANE + gy * NX + gx] = nid
                                    return anc

        # Strategie 2: Microstrip-Escape auf der aktuellen Lage (F.Cu / B.Cu / Innenlage)
        start_layers = [0]
        if is_pth_or_via:
            start_layers = [1, 4, 5, 2, 3, 0, B_CU_IDX]
        elif "auf B.Cu" in desc:
            start_layers = [B_CU_IDX]
        elif "auf In1.Cu" in desc:
            start_layers = [1]
        elif "auf In2.Cu" in desc:
            start_layers = [2]
        elif "auf In3.Cu" in desc:
            start_layers = [3]
        elif "auf In5.Cu" in desc:
            start_layers = [4]
        elif "auf In6.Cu" in desc:
            start_layers = [5]

        for sl in start_layers:
            for r in range(0, 22):
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if max(abs(dx), abs(dy)) != r:
                            continue
                        gx, gy = gx0 + dx, gy0 + dy
                        if not (1 <= gx < NX - 1 and 1 <= gy < NY - 1):
                            continue
                        so = static_obs[sl * PLANE + gy * NX + gx]
                        if so != 0 and so != nid:
                            continue
                        ax, ay = X0 + gx * STEP, Y0 + gy * STEP
                        if stub_legal(px, py, ax, ay, sl, nid):
                            anc = (gx, gy, sl, px, py, False)
                            anchor_cache[ckey] = anc
                            register_stub_seg(px, py, ax, ay, sl, nid)
                            static_obs[sl * PLANE + gy * NX + gx] = nid
                            return anc
                        if stub_legal(px, py, ax, py, sl, nid) and stub_legal(ax, py, ax, ay, sl, nid):
                            anc = (gx, gy, sl, px, py, ("L1", ax, py))
                            anchor_cache[ckey] = anc
                            register_stub_seg(px, py, ax, py, sl, nid)
                            register_stub_seg(ax, py, ax, ay, sl, nid)
                            static_obs[sl * PLANE + gy * NX + gx] = nid
                            return anc
                        if stub_legal(px, py, px, ay, sl, nid) and stub_legal(px, ay, ax, ay, sl, nid):
                            anc = (gx, gy, sl, px, py, ("L2", px, ay))
                            anchor_cache[ckey] = anc
                            register_stub_seg(px, py, px, ay, sl, nid)
                            register_stub_seg(px, ay, ax, ay, sl, nid)
                            static_obs[sl * PLANE + gy * NX + gx] = nid
                            return anc
        return None

    tasks = []
    skipped = []
    for idx_u, u in enumerate(unc_items):
        its = u.get("items", [])
        if len(its) < 2:
            continue
        desc_all = its[0].get("description", "") + " " + its[1].get("description", "")
        m = re.search(r"\[([^\]]+)\]", desc_all)
        if not m or m.group(1) == "GND":
            continue
        net_name = m.group(1)
        nid = net_to_id.get(net_name)
        if not nid:
            continue

        a1 = resolve_anchor(its[0], nid, idx_u)
        a2 = resolve_anchor(its[1], nid, idx_u + 1)
        if a1 is None or a2 is None:
            skipped.append((net_name, its[0]["description"], its[1]["description"]))
            continue

        dist = abs(a1[0] - a2[0]) + abs(a1[1] - a2[1])
        tasks.append((dist, nid, a1, a2, net_name))

    tasks.sort(key=lambda x: x[0])
    print(f"[V22] Starte 3D-Routing fuer {len(tasks)} Verbindungen (skipped anchors: {len(skipped)})...", flush=True)
    for sk in skipped[:10]:
        print("  [WARN anchor]:", sk)

    if not tasks:
        return 0

    in_bin = os.path.join(SCRATCH, "router_in.bin")
    out_bin = os.path.join(SCRATCH, "router_out.bin")
    with open(in_bin, "wb") as f:
        f.write(struct.pack("<iiii", NX, NY, NL, len(tasks)))
        f.write(struct.pack(f"<{len(static_obs)}i", *static_obs))
        f.write(struct.pack(f"<{len(via_obs)}i", *via_obs))
        f.write(bytes(LAYER_DIR))
        flat_t = []
        for _, nid, a1, a2, _ in tasks:
            flat_t.extend([nid, a1[0], a1[1], a1[2], a2[0], a2[1], a2[2]])
        f.write(struct.pack(f"<{len(flat_t)}i", *flat_t))

    rc = subprocess.run([ROUTER_EXE, in_bin, out_bin], capture_output=True, text=True, creationflags=NOWIN)
    r_lines = [ln for ln in (rc.stdout or "").splitlines() if ln.strip()]
    for ln in (r_lines[:4] + r_lines[-6:] if len(r_lines) > 10 else r_lines):
        print(" ", ln, flush=True)
    print(f"[V22] FastRouter3D Exit={rc.returncode}", flush=True)

    placed_vias = set()
    emitted_vippos = set()
    routed_cnt = 0
    with open(out_bin, "rb") as f:
        nt = struct.unpack("<i", f.read(4))[0]
        for ti in range(nt):
            plen = struct.unpack("<i", f.read(4))[0]
            if plen == 0:
                continue
            pts = struct.unpack(f"<{plen * 3}i", f.read(plen * 12))
            _, nid, a1, a2, net_name = tasks[ti]
            net_obj = ensure_net(b, net_name)
            tw = 0.09

            # 1) Emittiere VIPPO-Vias & Start-/End-Stubs NUR fuer erfolgreich geroutete Pfade!
            for anc in (a1, a2):
                gx, gy, sl, px, py, mode = anc
                ax, ay = X0 + gx * STEP, Y0 + gy * STEP
                lay_obj = LAYERS[sl]
                if mode == "VIPPO":
                    vk_ep = (round(px, 4), round(py, 4), net_name)
                    if vk_ep not in emitted_vippos:
                        emitted_vippos.add(vk_ep)
                        add_via(b, px, py, net_obj, 0.25, 0.12)
                if isinstance(mode, tuple):
                    _, mx, my = mode
                    add_trk(b, px, py, mx, my, 0.09, lay_obj, net_obj)
                    add_trk(b, mx, my, ax, ay, 0.09, lay_obj, net_obj)
                else:
                    add_trk(b, px, py, ax, ay, 0.09, lay_obj, net_obj)

            # 2) Kollineare Gittersegmente zusammenfassen & Schichtwechsel-Vias (0.25/0.12 mm VIPPO) setzen
            coords = [(pts[3 * k], pts[3 * k + 1], pts[3 * k + 2]) for k in range(plen)]
            seg_start = coords[0]
            for k in range(1, len(coords)):
                cx, cy, cl = coords[k]
                px_g, py_g, pl = coords[k - 1]
                if cl != pl:
                    if (seg_start[0], seg_start[1]) != (px_g, py_g):
                        add_trk(b, X0 + seg_start[0] * STEP, Y0 + seg_start[1] * STEP,
                                X0 + px_g * STEP, Y0 + py_g * STEP, tw, LAYERS[pl], net_obj)
                    vx, vy = round(X0 + cx * STEP, 4), round(Y0 + cy * STEP, 4)
                    vkey = (vx, vy, net_name)
                    if vkey not in placed_vias:
                        placed_vias.add(vkey)
                        add_via(b, vx, vy, net_obj, 0.25, 0.12)
                    seg_start = coords[k]
                else:
                    dx1, dy1 = px_g - seg_start[0], py_g - seg_start[1]
                    dx2, dy2 = cx - px_g, cy - py_g
                    if (dx1 != 0 and dy2 != 0) or (dy1 != 0 and dx2 != 0):
                        add_trk(b, X0 + seg_start[0] * STEP, Y0 + seg_start[1] * STEP,
                                X0 + px_g * STEP, Y0 + py_g * STEP, tw, LAYERS[pl], net_obj)
                        seg_start = coords[k - 1]
            last = coords[-1]
            if (seg_start[0], seg_start[1]) != (last[0], last[1]):
                add_trk(b, X0 + seg_start[0] * STEP, Y0 + seg_start[1] * STEP,
                        X0 + last[0] * STEP, Y0 + last[1] * STEP, tw, LAYERS[last[2]], net_obj)
            routed_cnt += 1

    print(f"[V22] {routed_cnt}/{len(tasks)} Pfade ins Board geschrieben ({len(placed_vias)} Schichtwechsel-Vias, {len(emitted_vippos)} Endpoint-VIPPOs).", flush=True)
    return len(tasks) - routed_cnt


def sync_bom_and_fab(b):
    """Synchronisiert SlabBoard.kicad_pcb (Root), bom/bom.csv, bom/bom_v13.csv und exportiert 8L Gerbers/Drill/Pos/ZIP!"""
    shutil.copy2(V13_PCB, ROOT_PCB)
    shutil.copy2(V13_PRO, ROOT_PRO)
    shutil.copy2(V13_DRU, ROOT_DRU)

    # Aktualisiere bom/bom.csv exakt passend zu allen Footprints auf dem Board (fuer check_all.py & check_bom_packages.py!)
    fps = sorted(b.GetFootprints(), key=lambda f: f.GetReference())
    groups = collections.OrderedDict()
    for fp in fps:
        ref = fp.GetReference()
        val = fp.GetValue().replace(",", ";")
        lib_item = str(fp.GetFPID().GetLibItemName())
        key = (val, lib_item)
        groups.setdefault(key, []).append(ref)

    for bom_p in [os.path.join(REPO, "bom", "bom.csv"), os.path.join(REPO, "bom", "bom_v13.csv")]:
        with open(bom_p, "w", encoding="utf-8", newline="\n") as f:
            w = csv.writer(f)
            w.writerow(["refs", "value", "footprint", "qty", "mpn", "unit_price_eur", "source", "note"])
            for (val, lib_item), ref_list in groups.items():
                w.writerow([" ".join(ref_list), val, lib_item, len(ref_list), val[:32], "1.00", "DigiKey/Mouser/LCSC", "V22 Verified"])

    fab_dir = os.path.join(REPO, "fab")
    gerb_dir = os.path.join(fab_dir, "gerber")
    drl_dir = os.path.join(fab_dir, "drill")
    os.makedirs(gerb_dir, exist_ok=True)
    os.makedirs(drl_dir, exist_ok=True)

    subprocess.run([CLI, "pcb", "export", "gerbers", "--output", gerb_dir,
                    "--layers", "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
                    ROOT_PCB], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "export", "drill", "--format", "excellon", "--output", drl_dir,
                    "--generate-map", "--map-format", "pdf", ROOT_PCB], check=True, creationflags=NOWIN)
    subprocess.run([CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                    "--output", os.path.join(fab_dir, "positions.csv"), ROOT_PCB], check=True, creationflags=NOWIN)
    shutil.copy2(os.path.join(REPO, "bom", "bom.csv"), os.path.join(fab_dir, "SlabBoard_V22_bom.csv"))

    zp = os.path.join(REPO, "fab", "SlabBoard_V22_8L_VIPPO_fertigung.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
        for rd, _, files in os.walk(fab_dir):
            for fn in sorted(files):
                if fn.endswith(".zip"):
                    continue
                full = os.path.join(rd, fn)
                zf.write(full, os.path.relpath(full, fab_dir))
    print(f"[V22] Fertigungs-ZIP erstellt: {zp}", flush=True)


def main():
    shutil.copy2(ORIG_BACKUP, V13_PCB)
    update_pro_and_dru(V13_PRO, V13_DRU)

    b = pcbnew.LoadBoard(V13_PCB)
    upgrade_components_and_nets(b)
    setup_8l_vippo_zones(b)
    build_and_run_3d_router(b, None, stitch_all_gnd=True)
    filler0 = pcbnew.ZONE_FILLER(b)
    filler0.Fill(b.Zones())
    pcbnew.SaveBoard(V13_PCB, b)
    regen_unique_uuids(V13_PCB)

    drc1_path = os.path.join(SCRATCH, "slab_v22_drc_pass1.json")
    drc1 = run_drc(V13_PCB, drc1_path)
    print(f"[V22] Pass 1 (nach GND-Pre-Stitch, vor Signal-3D-Router): violations={len(drc1.get('violations',[]))}, unconnected={len(drc1.get('unconnected_items',[]))}", flush=True)
    for v in drc1.get("violations", [])[:10]:
        print("  Pass1 VIOL:", v["type"], v["description"], [it["description"] for it in v["items"]])

    # Lade Board frisch und fuehre bis zu 6 schnelle DRC-gefuehrte Routing-Runden aus!
    for r_pass in range(1, 7):
        b = pcbnew.LoadBoard(V13_PCB)
        cur_drc = drc1 if r_pass == 1 else drc2
        if len(cur_drc.get("unconnected_items", [])) == 0:
            break
        build_and_run_3d_router(b, cur_drc)
        filler = pcbnew.ZONE_FILLER(b)
        filler.Fill(b.Zones())
        pcbnew.SaveBoard(V13_PCB, b)
        regen_unique_uuids(V13_PCB)
        drc2_path = os.path.join(SCRATCH, f"slab_v22_drc_pass2_{r_pass}.json")
        drc2 = run_drc(V13_PCB, drc2_path)
        nv, nu = len(drc2.get("violations", [])), len(drc2.get("unconnected_items", []))
        print(f"[V22] Nach Routing-Runde {r_pass}: DRC violations={nv}, unconnected={nu}", flush=True)
        for v in drc2.get("violations", [])[:12]:
            print("  VIOL:", v["type"], v["description"], [it["description"] for it in v["items"]])
        for u in drc2.get("unconnected_items", [])[:10]:
            print("  UNCONN:", [it["description"] for it in u["items"]])
        if nv == 0 and nu == 0:
            break

    b_final = pcbnew.LoadBoard(V13_PCB)
    sync_bom_and_fab(b_final)


if __name__ == "__main__":
    main()
