# SlabBoard V19 – Exakte reale V100-SXM2-Carrier-Einheit (6 Lagen, 2 oz Power/GND)
# Verifizierte reale NVIDIA Tesla V100 SXM2 Mechanik (bbenchoff/SXM2toPCIe + Amphenol GS-20-033, #65):
#   - Modul-Umriss: 140,0 x 78,0 mm
#   - Connector A (J*A, PWR+PCIe+Sidebands): (mx + 32,945, my), rot = 90° (Gehaeuse 17,34 x 56,80 mm)
#   - Connector B (J*B, NVLink 2.0):         (mx - 32,945, my), rot = 90° (Gehaeuse 17,34 x 56,80 mm)
#   - Mittenabstand A <-> B = EXAKT 65,89 mm (Freiraum 48,55 mm fuer GV100-Unterseite!)
#   - 8x SXM2-Standoff-/Heatsink-Bohrungen (Ø 4,4 mm / Pad Ø 7,4 mm GND):
#       4x Innere (auf Konnektor-X-Achsen): (mx +- 32,945, my +- 34,48) -> Raster 65,89 x 68,96 mm
#       4x Aeussere Ecken:                  (mx +- 65,500, my +- 34,03) -> Raster 131,00 x 68,06 mm
#   - 2x SXM2-Alignment-Guide-Bohrungen (180°-gespiegelt passend zu Conn A rechts / Conn B links):
#       Rund Ø 4,25 mm NPTH:      (mx + 61,93, my + 5,97)
#       Langloch 6,78x4,20 NPTH:  (mx - 63,66, my + 5,97)
#   - Korrigierte OCuLink-Polaritaet (Hidden Internal Link zum Slab):
#       OCuLink A (Host-TX -> Endpoint-RX) -> SXM2 Conn A Reihe K (PCIE_RX0..3, 100% planar F.Cu!)
#       SXM2 Conn A Reihe A (PCIE_TX0..3)  -> OCuLink B (Endpoint-TX -> Host-RX, 100% planar B.Cu!)
import os, sys
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew
from sxm2_common import LIB_SLAB, LIB_STD, LIB_SXM2, mm

OCU_A = "Slab_OCuLink_4i_Amphenol_G14A421211112HR"
SXM2_CONN = "Slab_Amphenol_74221_101LF_400P"
SXM2_STANDOFF = "Slab_SXM2_Standoff_4p4mm"
SXM2_GUIDE_PIN = "Slab_SXM2_GuidePin_4p25mm"
SXM2_GUIDE_SLOT = "Slab_SXM2_GuideSlot_4p20x6p78mm"
SOT23_6 = "SOT-23-6"
IND_6X6 = "L_6.3x6.3_H3"
R0402 = "R_0402_1005Metric"
C0402 = "C_0402_1005Metric"
C0805 = "C_0805_2012Metric"
M3 = "MountingHole_3.2mm_M3"

# Exakte reale V100-SXM2-Konstanten (#65: bbenchoff/SXM2toPCIe + Amphenol GS-20-033)
SXM2_CONN_DX = 32.945        # A <-> B Mittenabstand = exakt 65.890 mm
SXM2_HS_INNER_DX = 32.945    # Innere Standoffs exakt auf Konnektor-X-Achse
SXM2_HS_INNER_DY = 34.48
SXM2_HS_OUTER_DX = 65.50
SXM2_HS_OUTER_DY = 34.03
SXM2_GUIDE_PIN_XY = (+61.93, +5.97)    # Rund Ø 4.25 mm (180°-orientiert mit Conn A rechts)
SXM2_GUIDE_SLOT_XY = (-63.66, +5.97)   # Langloch 6.78 x 4.20 mm (180°-orientiert mit Conn B links)


def padpos(fp, name):
    p = fp.FindPadByNumber(name)
    if p is None:
        raise RuntimeError("Pad %s nicht in %s" % (name, fp.GetReference()))
    return (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)


def all_padpos(fp, name):
    return [(p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
            for p in fp.Pads() if p.GetPadName() == name]


def set_ref_size(fp, sz=0.8):
    rf = fp.Reference()
    rf.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
    rf.SetTextThickness(mm(0.12))


def build_buck_3v3(B, bx, by, idx=""):
    """Baut einen echten 12V -> 3,3V / 3A Synchron-Buck (TI TPS563201DDCR, SOT-23-6)."""
    s = idx
    u = B.place("U1" + s, LIB_STD + r"\Package_TO_SOT_SMD.pretty", SOT23_6, bx, by, 0,
                "TPS563201DDCR", ref_offset=(0.0, -2.5),
                mpn="TPS563201DDCR", shop="LCSC C116592", comment="12V->3.3V 3A Sync Buck")
    l1 = B.place("L1" + s, LIB_STD + r"\Inductor_SMD.pretty", IND_6X6, bx + 9.0, by, 0,
                 "4.7uH/4.5A", ref_offset=(0.0, -4.6),
                 mpn="SWPA6045S4R7MT", shop="LCSC C46041", comment="Shielded Power Inductor 4.7uH")
    cin = B.place("C_IN" + s, LIB_STD + r"\Capacitor_SMD.pretty", C0805, bx - 4.8, by + 0.5, 90,
                  "22uF/25V", ref_offset=(-2.4, 0.0),
                  mpn="CL21A226MAYNNNE", shop="LCSC C159801", comment="Buck Input Cap 22uF 25V")
    cbst = B.place("C_BST" + s, LIB_STD + r"\Capacitor_SMD.pretty", C0402, bx + 3.6, by - 3.6, 0,
                   "100nF", ref_offset=(0.0, -1.5),
                   mpn="CL05B104KO5NNNC", shop="LCSC C1525", comment="Bootstrap Cap 100nF")
    cout1 = B.place("C_O1" + s, LIB_STD + r"\Capacitor_SMD.pretty", C0805, bx + 15.0, by - 0.5, 90,
                    "22uF/10V", ref_offset=(0.0, -3.2),
                    mpn="CL21A226MAQNNNE", shop="LCSC C45783", comment="Buck Output Cap 22uF")
    cout2 = B.place("C_O2" + s, LIB_STD + r"\Capacitor_SMD.pretty", C0805, bx + 18.2, by - 0.5, 90,
                    "22uF/10V", ref_offset=(0.0, -3.2),
                    mpn="CL21A226MAQNNNE", shop="LCSC C45783", comment="Buck Output Cap 22uF")
    ren = B.place("R_EN" + s, LIB_STD + r"\Resistor_SMD.pretty", R0402, bx + 3.6, by + 3.6, 0,
                  "100k", ref_offset=(0.0, -1.5),
                  mpn="0402WGF1003TCE", shop="LCSC C25741", comment="Buck EN Pull-up 100k")
    rfb2 = B.place("R_FB2" + s, LIB_STD + r"\Resistor_SMD.pretty", R0402, bx + 3.6, by + 6.2, 0,
                   "10k", ref_offset=(0.0, 1.5),
                   mpn="0402WGF1002TCE", shop="LCSC C25744", comment="VFB Lower 10k")
    rfb1 = B.place("R_FB1" + s, LIB_STD + r"\Resistor_SMD.pretty", R0402, bx + 8.5, by + 6.2, 0,
                   "33.2k", ref_offset=(0.0, 1.5),
                   mpn="0402WGF3322TCE", shop="LCSC C25777", comment="VFB Upper 33.2k -> 3.32V")
    for fp in (u, l1, cin, cbst, cout1, cout2, ren, rfb1, rfb2):
        set_ref_size(fp, 0.8)

    B.pads_net(u, {"1": "GND", "2": "BUCK_SW" + s, "3": "+12V",
                   "4": "BUCK_FB" + s, "5": "BUCK_EN" + s, "6": "BUCK_BST" + s})
    B.pads_net(l1, {"1": "BUCK_SW" + s, "2": "+3V3"})
    B.pads_net(cin, {"1": "+12V", "2": "GND"})
    B.pads_net(cbst, {"1": "BUCK_BST" + s, "2": "BUCK_SW" + s})
    B.pads_net(cout1, {"1": "+3V3", "2": "GND"})
    B.pads_net(cout2, {"1": "+3V3", "2": "GND"})
    B.pads_net(rfb1, {"1": "BUCK_FB" + s, "2": "+3V3"})
    B.pads_net(rfb2, {"1": "GND", "2": "BUCK_FB" + s})
    B.pads_net(ren, {"1": "BUCK_EN" + s, "2": "+12V"})

    p1, p2, p3 = padpos(u, "1"), padpos(u, "2"), padpos(u, "3")
    p4, p5, p6 = padpos(u, "4"), padpos(u, "5"), padpos(u, "6")
    l1p1, l1p2 = padpos(l1, "1"), padpos(l1, "2")

    B.track([p1, (p1[0] - 1.2, p1[1]), (p1[0] - 1.2, p1[1] - 0.8)], "GND", 0.30)
    B.via(p1[0] - 1.2, p1[1] - 0.8, "GND", 0.45, 0.2)
    cin1, cin2 = padpos(cin, "1"), padpos(cin, "2")
    B.track([p3, (cin1[0], p3[1]), cin1], "+12V", 0.40)
    B.track([cin1, (cin1[0] - 1.1, cin1[1])], "+12V", 0.45)
    B.via(cin1[0] - 1.1, cin1[1], "+12V", 0.50, 0.25)
    B.track([cin2, (cin2[0] - 1.1, cin2[1])], "GND", 0.45)
    B.via(cin2[0] - 1.1, cin2[1], "GND", 0.50, 0.25)

    sw_v1 = (p2[0] - 1.1, p2[1])
    sw_v2 = (l1p1[0] - 1.4, l1p1[1])
    B.track([p2, sw_v1], "BUCK_SW" + s, 0.35)
    B.via(sw_v1[0], sw_v1[1], "BUCK_SW" + s, 0.45, 0.2)
    B.track([sw_v1, sw_v2], "BUCK_SW" + s, 0.45, pcbnew.B_Cu)
    B.via(sw_v2[0], sw_v2[1], "BUCK_SW" + s, 0.45, 0.2)
    B.track([sw_v2, l1p1], "BUCK_SW" + s, 0.45)

    cb1, cb2 = padpos(cbst, "1"), padpos(cbst, "2")
    B.track([p6, (p6[0] + 0.8, p6[1]), (p6[0] + 0.8, cb1[1]), cb1], "BUCK_BST" + s, 0.20)
    B.track([cb2, (l1p1[0], cb2[1]), l1p1], "BUCK_SW" + s, 0.25)

    ren1, ren2 = padpos(ren, "1"), padpos(ren, "2")
    B.track([p5, (p5[0] + 1.4, p5[1]), (p5[0] + 1.4, ren1[1]), ren1], "BUCK_EN" + s, 0.20)
    B.track([ren2, (ren2[0] + 1.0, ren2[1])], "+12V", 0.25)
    B.via(ren2[0] + 1.0, ren2[1], "+12V", 0.45, 0.2)

    fb1_1, fb1_2 = padpos(rfb1, "1"), padpos(rfb1, "2")
    fb2_1, fb2_2 = padpos(rfb2, "1"), padpos(rfb2, "2")
    B.track([p4, (p4[0] + 0.6, p4[1]), (p4[0] + 0.6, fb2_2[1] - 1.1), (fb2_2[0], fb2_2[1] - 1.1), fb2_2, fb1_1],
            "BUCK_FB" + s, 0.20)
    B.track([fb2_1, (fb2_1[0] - 1.0, fb2_1[1])], "GND", 0.25)
    B.via(fb2_1[0] - 1.0, fb2_1[1], "GND", 0.45, 0.2)

    co1_1, co1_2 = padpos(cout1, "1"), padpos(cout1, "2")
    co2_1, co2_2 = padpos(cout2, "1"), padpos(cout2, "2")
    B.track([l1p2, (co1_1[0], l1p2[1]), co1_1, co2_1], "+3V3", 0.80)
    B.track([fb1_2, (co1_1[0], fb1_2[1]), co1_1], "+3V3", 0.25)
    v33_out = (co2_1[0] + 1.4, co2_1[1])
    B.track([co2_1, v33_out], "+3V3", 0.80)
    B.via(v33_out[0], v33_out[1], "+3V3", 0.55, 0.25)
    for gpad in (co1_2, co2_2):
        B.track([gpad, (gpad[0], gpad[1] - 1.2)], "GND", 0.45)
        B.via(gpad[0], gpad[1] - 1.2, "GND", 0.50, 0.25)

    return v33_out


def build_sxm2_unit(B, mx, my, idx, ocu_x, ocu_y, link_label="INTERNAL OCULINK (HIDDEN)"):
    """Baut eine vollstaendige, 100 % maßgetreue V100-SXM2-Einheit (140x78 mm) nach bbenchoff/SXM2toPCIe + Amphenol GS-20-033."""
    p = idx + 1

    def N(n):
        return f"GPU{idx}_{n}"

    # ---------- 140 x 78 mm SXM2-Modul-Umriss (F.Fab vollstaendig, F.SilkS mit 4,5 mm Eck-Freisparung fuer M3) ----------
    c_gap = 4.5
    xL, xR, yT, yB = mx - 70.0, mx + 70.0, my - 39.0, my + 39.0
    B.seg(xL + c_gap, yT, xR - c_gap, yT, pcbnew.F_SilkS, 0.18)
    B.seg(xL + c_gap, yB, xR - c_gap, yB, pcbnew.F_SilkS, 0.18)
    B.seg(xL, yT + c_gap, xL, yB - c_gap, pcbnew.F_SilkS, 0.18)
    B.seg(xR, yT + c_gap, xR, yB - c_gap, pcbnew.F_SilkS, 0.18)
    B.rect(xL, yT, xR, yB, pcbnew.F_Fab, 0.12)
    B.rect(mx - 15.0, my - 16.0, mx + 15.0, my + 16.0, pcbnew.F_SilkS, 0.12)
    B.text(f"V100 SXM2 GPU {idx}", mx, my - 6.0, size=1.1)
    B.text("140 x 78 mm (300 W)", mx, my, size=0.95)
    B.text("PITCH 65.89 mm (REAL)", mx, my + 6.0, size=0.85)
    B.text("NVLINK (B)", mx - 52.0, my - 12.0, size=0.85, rot=90)
    B.text("PWR+PCIe (A)", mx + 50.5, my + 24.0, size=0.85)

    # ---------- 8x EXAKTE reale SXM2-Standoff-Bohrungen (Ø 4,4 mm / Pad Ø 7,4 mm GND) ----------
    # 4x Innere exakt auf Konnektor-X-Achsen (±32.945, ±34.48) + 4x Aeussere Ecken (±65.50, ±34.03)
    standoff_coords = [
        (-SXM2_HS_INNER_DX, -SXM2_HS_INNER_DY),
        (+SXM2_HS_INNER_DX, -SXM2_HS_INNER_DY),
        (-SXM2_HS_INNER_DX, +SXM2_HS_INNER_DY),
        (+SXM2_HS_INNER_DX, +SXM2_HS_INNER_DY),
        (-SXM2_HS_OUTER_DX, -SXM2_HS_OUTER_DY),
        (+SXM2_HS_OUTER_DX, -SXM2_HS_OUTER_DY),
        (-SXM2_HS_OUTER_DX, +SXM2_HS_OUTER_DY),
        (+SXM2_HS_OUTER_DX, +SXM2_HS_OUTER_DY),
    ]
    for hi, (dx, dy) in enumerate(standoff_coords, 1):
        ref_y = -4.9 if dy > 0 else +4.9
        if hi <= 4:
            # Innere Standoffs: Reference seitlich neben dem Pad (frei von Konnektor-Kante!)
            ref_off = (-5.8 if dx < 0 else +5.8, 0.0)
        else:
            ref_off = (0.0, ref_y)
        h = B.place(f"HS{p}{hi}", LIB_SXM2, SXM2_STANDOFF, mx + dx, my + dy, 0,
                    "SXM2_4.4mm", ref_offset=ref_off)
        set_ref_size(h, 0.8)
        B.pads_net(h, {"1": "GND"})

    # ---------- 2x EXAKTE reale SXM2-Alignment-Guide-Bohrungen (180°-Verpolschutz) ----------
    gp1 = B.place(f"GP{p}1", LIB_SXM2, SXM2_GUIDE_PIN,
                  mx + SXM2_GUIDE_PIN_XY[0], my + SXM2_GUIDE_PIN_XY[1], 0,
                  "SXM2_GUIDE_4.25", ref_offset=(0.0, +3.6))
    gp2 = B.place(f"GP{p}2", LIB_SXM2, SXM2_GUIDE_SLOT,
                  mx + SXM2_GUIDE_SLOT_XY[0], my + SXM2_GUIDE_SLOT_XY[1], 0,
                  "SXM2_SLOT_4.2x6.78", ref_offset=(0.0, +3.6))
    set_ref_size(gp1, 0.8)
    set_ref_size(gp2, 0.8)

    # ---------- 2x 400-Pin Amphenol MEG-Array (74221-101LF, 56,80 x 17,34 mm), rot = 90°, Abstand 65,89 mm! ----------
    jb = B.place(f"J{p}B", LIB_SXM2, SXM2_CONN, mx - SXM2_CONN_DX, my, 90,
                 "74221-101LF (NVLink)", ref_offset=(-10.8, 0.0),
                 mpn="74221-101LF", shop="Mouser 649-74221-101LF",
                 comment="Amphenol MEG-Array 400-Pin SXM2 Conn B (GS-20-033, 65.89mm pitch)")
    ja = B.place(f"J{p}A", LIB_SXM2, SXM2_CONN, mx + SXM2_CONN_DX, my, 90,
                 "74221-101LF (PWR+PCIe)", ref_offset=(-10.8, -10.0),
                 mpn="74221-101LF", shop="Mouser 649-74221-101LF",
                 comment="Amphenol MEG-Array 400-Pin SXM2 Conn A (GS-20-033, 65.89mm pitch)")

    # ---------- Verdeckter interner OCuLink 4i (G14A421211112HR) rechts neben Modul (rot=270: A links!) ----------
    jocu = B.place(f"J{p}O", LIB_SLAB, OCU_A, ocu_x, ocu_y, 270,
                   "G14A421211112HR", ref_offset=(2.0, -9.8),
                   mpn="G14A421211112HR", shop="DigiKey 609-5208-1-ND",
                   comment=f"Amphenol OCuLink 4i ({link_label})")
    for fp in (ja, jb, jocu):
        set_ref_size(fp, 0.85)

    # ---------- Connector A (rot=90): Power (+12V 80 Pads, GND 115+ Pads, +3V3 8 Pads) ----------
    rows_12v = ("A", "C", "E", "G", "J")
    rows_gnd = ("B", "D", "F", "H", "K")
    p12_pads = [f"{r}{c}" for c in range(1, 17) for r in rows_12v]
    gnd_a_pwr = [f"{r}{c}" for c in range(1, 17) for r in rows_gnd]
    gnd_a_sh_a = [f"A{c}" for c in (18, 21, 24, 27, 30, 31)]
    gnd_a_sh_b = [f"B{c}" for c in range(18, 32)]
    gnd_a_sh_j = [f"J{c}" for c in range(18, 32)]
    gnd_a_sh_k = [f"K{c}" for c in (18, 21, 24, 27, 30, 31, 34)]
    v33_pads = [f"{r}{c}" for c in (33, 34) for r in ("C", "E", "G", "H")]

    B.pads_net(ja, [(p_, "+12V") for p_ in p12_pads])
    B.pads_net(ja, [(p_, "GND") for p_ in gnd_a_pwr + gnd_a_sh_a + gnd_a_sh_b + gnd_a_sh_j + gnd_a_sh_k])
    B.pads_net(ja, [(p_, "+3V3") for p_ in v33_pads])

    # Connector B: 40 GND-Referenzpads (Reihe A & K, gerade Spalten)
    gnd_b_a = [f"A{c}" for c in range(2, 41, 2)]
    gnd_b_k = [f"K{c}" for c in range(2, 41, 2)]
    B.pads_net(jb, [(p_, "GND") for p_ in gnd_b_a + gnd_b_k])

    # BGA-Dogbone-Vias (rot=90: 0,348 mm Rand-zu-Rand-Luft!)
    for p_ in p12_pads:
        px, py = padpos(ja, p_)
        B.track([(px, py), (px + 0.635, py - 0.635)], "+12V", 0.25)
        B.via(px + 0.635, py - 0.635, "+12V", 0.45, 0.2)
    for p_ in gnd_a_pwr + gnd_a_sh_a + gnd_a_sh_b:
        px, py = padpos(ja, p_)
        B.track([(px, py), (px + 0.635, py - 0.635)], "GND", 0.25)
        B.via(px + 0.635, py - 0.635, "GND", 0.45, 0.2)
    for p_ in gnd_a_sh_j + gnd_a_sh_k:
        px, py = padpos(ja, p_)
        B.track([(px, py), (px - 0.635, py - 0.635)], "GND", 0.25)
        B.via(px - 0.635, py - 0.635, "GND", 0.45, 0.2)
    for p_ in gnd_b_a:
        px, py = padpos(jb, p_)
        B.track([(px, py), (px + 0.635, py - 0.635)], "GND", 0.25)
        B.via(px + 0.635, py - 0.635, "GND", 0.45, 0.2)
    for p_ in gnd_b_k:
        px, py = padpos(jb, p_)
        B.track([(px, py), (px - 0.635, py - 0.635)], "GND", 0.25)
        B.via(px - 0.635, py - 0.635, "GND", 0.45, 0.2)

    v33_via_pts = []
    for p_ in v33_pads:
        px, py = padpos(ja, p_)
        vx, vy = px + 0.635, py - 0.635
        B.track([(px, py), (vx, vy)], "+3V3", 0.25)
        B.via(vx, vy, "+3V3", 0.45, 0.2)
        v33_via_pts.append((vx, vy))
    for i in range(len(v33_via_pts) - 1):
        B.track([v33_via_pts[i], (v33_via_pts[i + 1][0], v33_via_pts[i][1]), v33_via_pts[i + 1]],
                "+3V3", 0.45, pcbnew.In4_Cu)

    # ---------- PCIe Gen 3 x4 & Sidebands an Connector A ----------
    B.pads_net(ja, {
        "K19": N("PCIE_RX3-"), "K20": N("PCIE_RX3+"),
        "K22": N("PCIE_RX2-"), "K23": N("PCIE_RX2+"),
        "K25": N("PCIE_RX1-"), "K26": N("PCIE_RX1+"),
        "K28": N("PCIE_RX0-"), "K29": N("PCIE_RX0+"),
        "A19": N("PCIE_TX3-"), "A20": N("PCIE_TX3+"),
        "A22": N("PCIE_TX2-"), "A23": N("PCIE_TX2+"),
        "A25": N("PCIE_TX1-"), "A26": N("PCIE_TX1+"),
        "A28": N("PCIE_TX0-"), "A29": N("PCIE_TX0+"),
        "K32": N("PERST#"),    "K33": N("SCL"),
        "K35": N("SDA"),       "K36": N("WAKE#"),
        "K37": N("REFCLK-"),   "K38": N("REFCLK+"),
        "K39": N("CLKREQ#"),   "K40": N("PWRGD"),
    })

    # ---------- OCuLink 4i Netze ----------
    j2_gnd_a = ["A2", "A5", "A8", "A11", "A14", "A17", "A20"]
    j2_gnd_b = ["B2", "B5", "B8", "B11", "B14", "B17", "B20"]
    B.pads_net(jocu, [(p_, "GND") for p_ in j2_gnd_a + j2_gnd_b] + [("SH", "GND")])
    B.pads_net(jocu, {
        "A3": N("PCIE_RX0+"),  "A4": N("PCIE_RX0-"),
        "A6": N("PCIE_RX1+"),  "A7": N("PCIE_RX1-"),
        "A15": N("PCIE_RX2+"), "A16": N("PCIE_RX2-"),
        "A18": N("PCIE_RX3+"), "A19": N("PCIE_RX3-"),
        "B3": N("PCIE_TX0+"),  "B4": N("PCIE_TX0-"),
        "B6": N("PCIE_TX1+"),  "B7": N("PCIE_TX1-"),
        "B15": N("PCIE_TX2+"), "B16": N("PCIE_TX2-"),
        "B18": N("PCIE_TX3+"), "B19": N("PCIE_TX3-"),
        "B12": N("REFCLK+"),   "B13": N("REFCLK-"),
        "A12": N("PERST#"),    "B10": N("WAKE#"),
        "A9": N("SCL"),        "A10": N("SDA"),
        "A13": N("CPRSNT#"),
    })

    for pa, pb in zip(j2_gnd_a, j2_gnd_b):
        xa, ya = padpos(jocu, pa)
        xb, yb = padpos(jocu, pb)
        vx, vy = 0.5 * (xa + xb), 0.5 * (ya + yb)
        B.via(vx, vy, "GND", 0.45, 0.2)
        B.track([(xa, ya), (vx, ya), (vx, vy)], "GND", 0.20)
        B.track([(xb, yb), (vx, yb), (vx, vy)], "GND", 0.20)
    for sx_, sy_ in all_padpos(jocu, "SH"):
        vx_sh = sx_ - 0.55 if abs(sx_ - (ocu_x - 0.805)) < 0.3 else sx_
        B.via(vx_sh, sy_, "GND", 0.45, 0.2)

    # ---------- RX0..3: 100% PLANAR auf F.Cu ueber In1.Cu GND (0 Vias, 0 Kreuzungen!) ----------
    # Conn A Reihe K liegt bei x = mx + 38.66; Gehaeusekante rechts bei mx + 41.62
    rx_pairs = [("PCIE_RX3-", "K19", "A19"), ("PCIE_RX3+", "K20", "A18"),
                ("PCIE_RX2-", "K22", "A16"), ("PCIE_RX2+", "K23", "A15"),
                ("PCIE_RX1-", "K25", "A7"),  ("PCIE_RX1+", "K26", "A6"),
                ("PCIE_RX0-", "K28", "A4"),  ("PCIE_RX0+", "K29", "A3")]
    downs = [(k, item) for k, item in enumerate(rx_pairs) if padpos(jocu, item[2])[1] < padpos(ja, item[1])[1]]
    ups   = [(k, item) for k, item in enumerate(rx_pairs) if padpos(jocu, item[2])[1] >= padpos(ja, item[1])[1]]
    x_mid_start = mx + 44.0
    for rank, (k, (net, sp, op)) in enumerate(reversed(downs)):
        x0, y0 = padpos(ja, sp)
        x1, y1 = padpos(jocu, op)
        tx = x_mid_start + rank * 0.65
        B.track([(x0, y0), (tx, y0), (tx, y1), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)
    for rank, (k, (net, sp, op)) in enumerate(ups):
        x0, y0 = padpos(ja, sp)
        x1, y1 = padpos(jocu, op)
        tx = x_mid_start + rank * 0.65
        B.track([(x0, y0), (tx, y0), (tx, y1), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)

    # ---------- REFCLK+/- & Sidebands (K32..K38 -> OCuLink auf B.Cu, 100% planar, 0 Kreuzungen!) ----------
    sb_routes = [
        ("PERST#",  "K32", "A12", -2.55, "10k",  "GND"),
        ("SCL",     "K33", "A9",  -1.85, "2.2k", "+3V3"),
        ("SDA",     "K35", "A10", -1.15, "2.2k", "+3V3"),
        ("WAKE#",   "K36", "B10", +1.15, "10k",  "+3V3"),
        ("REFCLK-", "K37", "B13", +1.85, None,   None),
        ("REFCLK+", "K38", "B12", +2.55, None,   None),
    ]
    v33_sb_vias = []
    for ri, (net, sp, op, ovx_dx, pval, pnet) in enumerate(sb_routes):
        x0, y0 = padpos(ja, sp)
        x1, y1 = padpos(jocu, op)
        svx = x0 + 1.45
        ovx = x1 + ovx_dx
        B.track([(x0, y0), (svx, y0)], N(net), 0.20, pcbnew.F_Cu)
        B.via(svx, y0, N(net), 0.45, 0.2)
        B.track([(svx, y0), (ovx, y0), (ovx, y1)], N(net), 0.20, pcbnew.B_Cu)
        B.via(ovx, y1, N(net), 0.45, 0.2)
        B.track([(ovx, y1), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)

        # Pull-up / Pull-down Widerstaende sauber rechts von J{p}A bei x = mx + 47.0..55.4, y = my - 23.4 (frei von TX0+!)
        if pval is not None:
            rx = mx + 47.0 + ri * 2.8
            ry = my - 23.4
            rfp = B.place(f"R{p}{ri+1}", LIB_STD + r"\Resistor_SMD.pretty", R0402, rx, ry, 90,
                          pval, ref_offset=(0.0, -2.0),
                          mpn="0402WGF1002TCE" if pval == "10k" else "0402WGF2201TCE",
                          shop="LCSC C25744" if pval == "10k" else "LCSC C25879",
                          comment=f"GPU{idx} {net} Pull-{pnet}")
            set_ref_size(rfp, 0.8)
            B.pads_net(rfp, {"1": N(net), "2": pnet})
            rp1, rp2 = padpos(rfp, "1"), padpos(rfp, "2")
            B.track([rp1, (rp1[0], y0)], N(net), 0.20, pcbnew.F_Cu)
            B.via(rp1[0], y0, N(net), 0.45, 0.2)
            p2v = (rp2[0], rp2[1] - 0.95)
            B.track([rp2, p2v], pnet, 0.25, pcbnew.F_Cu)
            B.via(p2v[0], p2v[1], pnet, 0.45, 0.2)
            if pnet == "+3V3":
                v33_sb_vias.append(p2v)

    # ---------- CLKREQ# (K39 -> 10k GND) & PWRGD (K40 -> 10k +3V3) sauber rechts neben J{p}A (x = mx + 43.4) ----------
    ckx, cky = padpos(ja, "K39")
    rclk = B.place(f"R{p}C", LIB_STD + r"\Resistor_SMD.pretty", R0402, mx + 43.4, cky, 0,
                   "10k", ref_offset=(0.0, 1.4), mpn="0402WGF1002TCE", shop="LCSC C25744",
                   comment=f"GPU{idx} CLKREQ# Pull-down")
    set_ref_size(rclk, 0.8)
    B.pads_net(rclk, {"1": N("CLKREQ#"), "2": "GND"})
    p1, p2 = padpos(rclk, "1"), padpos(rclk, "2")
    B.track([(ckx, cky), p1], N("CLKREQ#"), 0.20, pcbnew.F_Cu)
    B.track([p2, (p2[0] + 0.95, p2[1])], "GND", 0.25, pcbnew.F_Cu)
    B.via(p2[0] + 0.95, p2[1], "GND", 0.45, 0.2)

    pgx, pgy = padpos(ja, "K40")
    rpg = B.place(f"R{p}P", LIB_STD + r"\Resistor_SMD.pretty", R0402, mx + 43.4, pgy - 0.35, 0,
                  "10k", ref_offset=(0.0, -1.5), mpn="0402WGF1002TCE", shop="LCSC C25744",
                  comment=f"GPU{idx} PWRGD Pull-up to +3V3")
    set_ref_size(rpg, 0.8)
    B.pads_net(rpg, {"1": N("PWRGD"), "2": "+3V3"})
    p1, p2 = padpos(rpg, "1"), padpos(rpg, "2")
    B.track([(pgx, pgy), (p1[0] - 0.6, pgy), (p1[0] - 0.6, p1[1]), p1], N("PWRGD"), 0.20, pcbnew.F_Cu)
    v_pg = (p2[0] + 0.95, p2[1] - 0.25)
    B.track([p2, (v_pg[0], p2[1]), v_pg], "+3V3", 0.25, pcbnew.F_Cu)
    B.via(v_pg[0], v_pg[1], "+3V3", 0.45, 0.2)
    v33_sb_vias.append(v_pg)

    # ---------- TX0..3: Reihe A links (A29..A19) -> B.Cu im Korridor y = my-26.65..my-29.80 (0,88 mm Abstand zu HS*2!) -> OCuLink B ----------
    tx_pairs = [("PCIE_TX0+", "A29", "B3"),  ("PCIE_TX0-", "A28", "B4"),
                ("PCIE_TX1+", "A26", "B6"),  ("PCIE_TX1-", "A25", "B7"),
                ("PCIE_TX2+", "A23", "B15"), ("PCIE_TX2-", "A22", "B16"),
                ("PCIE_TX3+", "A20", "B18"), ("PCIE_TX3-", "A19", "B19")]
    for k, (net, sp, op) in enumerate(tx_pairs):
        x0, y0 = padpos(ja, sp)
        x1, y1 = padpos(jocu, op)
        svx = x0 - 1.35 - k * 0.50
        lane_y = (my - 26.65) - k * 0.45
        col_x = x1 + 3.10 + k * 0.48
        B.track([(x0, y0), (svx, y0)], N(net), 0.20, pcbnew.F_Cu)
        B.via(svx, y0, N(net), 0.45, 0.2)
        B.track([(svx, y0), (svx, lane_y), (col_x, lane_y), (col_x, y1)], N(net), 0.20, pcbnew.B_Cu)
        B.via(col_x, y1, N(net), 0.45, 0.2)
        B.track([(col_x, y1), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)

    # ---------- CPRSNT# (OCuLink A13) -> 0R auf GND oberhalb OCuLink ----------
    cx0, cy0 = padpos(jocu, "A13")
    rcpr = B.place(f"R{p}R", LIB_STD + r"\Resistor_SMD.pretty", R0402, ocu_x - 2.0, ocu_y + 9.2, 0,
                   "0R", ref_offset=(2.2, 1.5), mpn="0402WGF0000TCE", shop="LCSC C17168",
                   comment=f"GPU{idx} OCuLink CPRSNT# -> GND")
    set_ref_size(rcpr, 0.8)
    B.pads_net(rcpr, {"1": N("CPRSNT#"), "2": "GND"})
    cp1, cp2 = padpos(rcpr, "1"), padpos(rcpr, "2")
    cvx = cx0 - 4.45
    B.track([(cx0, cy0), (cvx, cy0)], N("CPRSNT#"), 0.20, pcbnew.F_Cu)
    B.via(cvx, cy0, N("CPRSNT#"), 0.45, 0.2)
    B.track([(cvx, cy0), (cvx, cp1[1] - 1.1), (cp1[0], cp1[1] - 1.1)], N("CPRSNT#"), 0.20, pcbnew.In4_Cu)
    B.via(cp1[0], cp1[1] - 1.1, N("CPRSNT#"), 0.45, 0.2)
    B.track([(cp1[0], cp1[1] - 1.1), cp1], N("CPRSNT#"), 0.20, pcbnew.F_Cu)
    B.track([cp2, (cp2[0] + 1.0, cp2[1])], "GND", 0.25, pcbnew.F_Cu)
    B.via(cp2[0] + 1.0, cp2[1], "GND", 0.45, 0.2)

    # ---------- Lokale 12V-Entkopplung (4x 10uF/25V 0805) im freien 48,55-mm-Mittelkanal links neben Conn A ----------
    for ci in range(4):
        cx_c = mx + 20.5
        cy_c = my + 23.0 - ci * 5.0
        cfp = B.place(f"C{p}{ci+1}", LIB_STD + r"\Capacitor_SMD.pretty", C0805, cx_c, cy_c, 90,
                      "10uF/25V", ref_offset=(-2.4, 0.0),
                      mpn="CL21A106KAYNNNE", shop="LCSC C15850", comment=f"GPU{idx} 12V MLCC Decoupling")
        set_ref_size(cfp, 0.8)
        B.pads_net(cfp, {"1": "+12V", "2": "GND"})
        p1, p2 = padpos(cfp, "1"), padpos(cfp, "2")
        B.track([p1, (p1[0] - 1.1, p1[1])], "+12V", 0.40)
        B.via(p1[0] - 1.1, p1[1], "+12V", 0.50, 0.25)
        B.track([p2, (p2[0] - 1.1, p2[1])], "GND", 0.40)
        B.via(p2[0] - 1.1, p2[1], "GND", 0.50, 0.25)

    # ---------- Lokale 3.3V-Entkopplung (2x 100nF 0402) links neben Conn A +3V3-Block ----------
    for ci in range(2):
        cx_c = mx + 18.5
        cy_c = my - 15.0 - ci * 4.0
        cfp = B.place(f"C{p}{ci+5}", LIB_STD + r"\Capacitor_SMD.pretty", C0402, cx_c, cy_c, 90,
                      "100nF", ref_offset=(-2.2, 0.0),
                      mpn="CL05B104KO5NNNC", shop="LCSC C1525", comment=f"GPU{idx} 3.3V Decoupling")
        set_ref_size(cfp, 0.8)
        B.pads_net(cfp, {"1": "+3V3", "2": "GND"})
        p1, p2 = padpos(cfp, "1"), padpos(cfp, "2")
        v33_c = (p1[0] - 1.0, p1[1])
        B.track([p1, v33_c], "+3V3", 0.25)
        B.via(v33_c[0], v33_c[1], "+3V3", 0.45, 0.2)
        v33_sb_vias.append(v33_c)
        B.track([p2, (p2[0] + 1.0, p2[1])], "GND", 0.25)
        B.via(p2[0] + 1.0, p2[1], "GND", 0.45, 0.2)

    # ---------- +3V3-Sammelschiene dieser Einheit auf In4.Cu ueber y = my - 27.6 (3,1 mm suedlich von HS*2!) ----------
    anchor = v33_via_pts[0]
    bus_y = my - 27.6
    bus_x_out = mx + 71.0
    B.track([anchor, (anchor[0], bus_y), (bus_x_out, bus_y)], "+3V3", 0.55, pcbnew.In4_Cu)
    for pt_v in v33_sb_vias:
        if pt_v[0] < mx + 25.0:
            B.track([pt_v, (pt_v[0], bus_y), (anchor[0], bus_y)], "+3V3", 0.45, pcbnew.In4_Cu)
        else:
            B.track([pt_v, (pt_v[0], bus_y)], "+3V3", 0.45, pcbnew.In4_Cu)

    return {"conn_a": ja, "conn_b": jb, "oculink": jocu,
            "v33_anchor": (bus_x_out, bus_y), "v33_vias": v33_sb_vias}
