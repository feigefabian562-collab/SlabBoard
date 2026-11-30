# SlabBoard V19 – SlabMax_V100_SXM2 (188 x 110 mm, 6 Lagen, 2 oz Power/GND, schwarz)
# Kompakte SXM2-Traegerplatine fuer den Slab Max (206 x 125 mm Grundflaeche, buendig OBEN AUF dem Slab stapelbar!):
#   - 1x V100 SXM2 (140x78 mm) mit EXAKTER realer Mechanik (Amphenol GS-20-033 56,80x17,34 mm, 65,89 mm Abstand, 8x 4,4 mm + 2x Guide!)
#   - M3-Eckbohrungen EXAKT (+-88,0, +-49,0 mm) -> 0,00 mm Sync mit cad/v19/Slab_Max_V19!
#   - Versteckter interner OCuLink-4i-Uebergang zum darunterliegenden Slab (keine externen Kabel!)
#   - Interner Blind-Mate Stack-Sense-Header (SLAB_DET#, PWR_SYNC#) fuer automatisches Aufwachen beim Stapeln
#   - XT90 (90A) + EPS-8-Pin + 4x 470uF/25V Bulk-Polymer + TPS563201 3.3V/3A Buck + 2x 4-Pin PWM-Luefter (chromax.black)
# Aufruf: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe build_slabmax_v100_sxm2.py
import os, sys, json
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from sxm2_common import Builder6L, LIB_STD, SB
from sxm2_unit import build_sxm2_unit, build_buck_3v3, padpos, set_ref_size

BOARD = "SlabMax_V100_SXM2"
BASE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(BASE, BOARD)
FAB = os.path.join(DIR, "fab")
os.makedirs(FAB, exist_ok=True)

XT90 = "AMASS_XT90PW-M_1x02_P10.90mm_Horizontal"
MINIFIT = "Molex_Mini-Fit_Jr_5566-08A2_2x04_P4.20mm_Vertical"
BULK = "CP_Radial_D10.0mm_P5.00mm"
PH4 = "PinHeader_1x04_P2.54mm_Vertical"
D0805 = "D_0805_2012Metric"
R0402 = "R_0402_1005Metric"
TP = "TestPoint_Pad_D1.0mm"
M3 = "MountingHole_3.2mm_M3"

B = Builder6L(BOARD, 188, 110, layers=6)
B.outline_rect(-94.0, -55.0, 94.0, 55.0)
for hi, (hx, hy) in enumerate(((-88.0, 49.0), (88.0, 49.0), (-88.0, -49.0), (88.0, -49.0)), 1):
    h = B.place(f"H{hi}", LIB_STD + r"\MountingHole.pretty", M3, hx, hy, 0, "M3", ref_offset=(0.0, -3.6))
    set_ref_size(h, 0.8)

# ---------- SXM2 GPU 0 (140x78 mm bei (-18, +8.5 -> y:-30.5..+47.5, frei von H1/H2 bei +50.5!)) ----------
u0 = build_sxm2_unit(B, -18.0, 8.5, 0, ocu_x=62.0, ocu_y=4.0, link_label="INTERNAL BLIND-MATE TO BOTTOM SLAB")

# ---------- 12V-Hochstrom-Eingang: XT90 (90A) + EPS-8-Pin (25A) + 4x 470uF/25V Bulk-Polymer ----------
j_xt = B.place("J_XT90", LIB_STD + r"\Connector_Amass.pretty", XT90, -76.0, -48.0, 270, "XT90_12V_IN",
               ref_offset=(27.0, 4.0), mpn="XT90PW-M", shop="Reichelt/LCSC", comment="12V Main Input 90A")
B.pads_net(j_xt, {"1": "+12V", "2": "GND", "MP": "GND"})

j_eps = B.place("J_EPS0", LIB_STD + r"\Connector_Molex.pretty", MINIFIT, -36.0, -43.0, 0, "EPS-8-PIN",
                ref_offset=(0.0, -7.8), mpn="39-28-1083", shop="Mouser 538-39-28-1083", comment="EPS-8-Pin 12V CPU")
B.pads_net(j_eps, {"1": "GND", "2": "GND", "3": "GND", "4": "GND",
                   "5": "+12V", "6": "+12V", "7": "+12V", "8": "+12V"})

for ci, bx_c in enumerate((-14.0, -2.0, 10.0, 22.0), 1):
    c = B.place(f"CB{ci}", LIB_STD + r"\Capacitor_THT.pretty", BULK, bx_c, -43.0, 0, "470uF/25V",
                ref_offset=(0.0, -6.8), mpn="EEU-FR1E471", shop="Mouser 667-EEU-FR1E471",
                comment="12V Low-ESR Bulk Cap 470uF 25V")
    B.pads_net(c, {"1": "+12V", "2": "GND"})

# ---------- 12V -> 3,3V / 3A Synchron-Buck (TPS563201DDCR) ----------
v33_buck = build_buck_3v3(B, 42.0, -43.0)
v33_trunk_x = u0["v33_anchor"][0]  # 52.5 (direkt rechts neben SXM2-Rahmen x=52, links von J1O x=62!)
B.track([v33_buck, (v33_buck[0], -35.0), (v33_trunk_x, -35.0), (v33_trunk_x, 47.0)], "+3V3", 0.75, pcbnew.In4_Cu)

# ---------- Interner Blind-Mate Stack-Sense-Header zum darunterliegenden Slab (J_STACK) ----------
jstk = B.place("J_STACK", LIB_STD + r"\Connector_PinHeader_2.54mm.pretty", PH4, 84.0, -38.0, 0, "SLAB_STACK_4P",
               ref_offset=(0.0, -3.5), mpn="22-23-2041", shop="Mouser 538-22-23-2041",
               comment="Internal Bottom-Slab Dock Sense & Sync")
B.pads_net(jstk, {"1": "GND", "2": "+3V3", "3": "SLAB_DET#", "4": "PWR_SYNC#"})
rdet = B.place("R_DET", LIB_STD + r"\Resistor_SMD.pretty", R0402, 78.0, -33.5, 180, "10k",
               ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="SLAB_DET# Pull-up")
rsync = B.place("R_SYNC", LIB_STD + r"\Resistor_SMD.pretty", R0402, 78.0, -30.0, 180, "10k",
                ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="PWR_SYNC# Pull-up")
B.pads_net(rdet, {"1": "SLAB_DET#", "2": "+3V3"})
B.pads_net(rsync, {"1": "PWR_SYNC#", "2": "+3V3"})
s2, s3, s4 = padpos(jstk, "2"), padpos(jstk, "3"), padpos(jstk, "4")
B.track([s3, (padpos(rdet, "1")[0], s3[1]), padpos(rdet, "1")], "SLAB_DET#", 0.25)
B.track([s4, (padpos(rsync, "1")[0], s4[1]), padpos(rsync, "1")], "PWR_SYNC#", 0.25)
B.track([s2, (v33_trunk_x, s2[1])], "+3V3", 0.50, pcbnew.In4_Cu)
for rfp in (rdet, rsync):
    p2 = padpos(rfp, "2")
    vpt = (p2[0] - 1.0, p2[1])
    B.track([p2, vpt], "+3V3", 0.25)
    B.via(vpt[0], vpt[1], "+3V3", 0.45, 0.2)
    B.track([vpt, (v33_trunk_x, vpt[1])], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- 2x 4-Pin PWM-Luefter-Header (Dual chromax.black Louver-Kuehlung) ----------
for fi, fy in ((0, -6.0), (1, +22.0)):
    jfan = B.place(f"J_FAN{fi}", LIB_STD + r"\Connector_PinHeader_2.54mm.pretty", PH4, 86.0, fy, 0, "FAN_PWM_4P",
                   ref_offset=(0.0, -3.5), mpn="22-23-2041", shop="Mouser 538-22-23-2041",
                   comment=f"SlabMax chromax.black Fan {fi}")
    B.pads_net(jfan, {"1": "GND", "2": "+12V", "3": f"FAN{fi}_TACH", "4": f"FAN{fi}_PWM"})
    rtach = B.place(f"RT{fi}", LIB_STD + r"\Resistor_SMD.pretty", R0402, 80.0, fy + 4.5, 180, "10k",
                    ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="Fan TACH Pull-up")
    rpwm = B.place(f"RP{fi}", LIB_STD + r"\Resistor_SMD.pretty", R0402, 80.0, fy + 8.0, 180, "10k",
                   ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="Fan PWM Pull-up")
    B.pads_net(rtach, {"1": f"FAN{fi}_TACH", "2": "+3V3"})
    B.pads_net(rpwm, {"1": f"FAN{fi}_PWM", "2": "+3V3"})
    f3, f4 = padpos(jfan, "3"), padpos(jfan, "4")
    rt1, rt2 = padpos(rtach, "1"), padpos(rtach, "2")
    rp1, rp2 = padpos(rpwm, "1"), padpos(rpwm, "2")
    B.track([f3, (rt1[0], f3[1]), rt1], f"FAN{fi}_TACH", 0.25)
    B.track([f4, (rp1[0], f4[1]), rp1], f"FAN{fi}_PWM", 0.25)
    route_y = 20.0 if fi == 0 else 33.0
    for p2 in (rt2, rp2):
        vpt = (p2[0] - 1.0, p2[1])
        B.track([p2, vpt], "+3V3", 0.25)
        B.via(vpt[0], vpt[1], "+3V3", 0.45, 0.2)
        B.track([vpt, (vpt[0], route_y), (v33_trunk_x, route_y)], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- Status-LEDs (12V & 3V3) + Testpunkte oben rechts ----------
d12 = B.place("D_12V", LIB_STD + r"\Diode_SMD.pretty", D0805, 62.0, 38.0, 0, "LED_12V",
              ref_offset=(0.0, -1.8), mpn="19-217/GHC-YR1S2/3T", shop="LCSC C72043", comment="12V Power LED")
r12 = B.place("R_LED12", LIB_STD + r"\Resistor_SMD.pretty", R0402, 68.0, 38.0, 180, "4.7k",
              ref_offset=(0.0, -1.6), mpn="0402WGF4701TCE", shop="LCSC C25900", comment="12V LED Resistor")
B.pads_net(d12, {"1": "GND", "2": "LED12_A"})
B.pads_net(r12, {"1": "+12V", "2": "LED12_A"})
B.track([padpos(d12, "2"), padpos(r12, "2")], "LED12_A", 0.25)
d12_1 = padpos(d12, "1")
B.track([d12_1, (d12_1[0] - 1.2, d12_1[1])], "GND", 0.25)
B.via(d12_1[0] - 1.2, d12_1[1], "GND", 0.45, 0.2)
r12_1 = padpos(r12, "1")
B.track([r12_1, (r12_1[0] + 1.0, r12_1[1])], "+12V", 0.25)
B.via(r12_1[0] + 1.0, r12_1[1], "+12V", 0.45, 0.2)

d33 = B.place("D_3V3", LIB_STD + r"\Diode_SMD.pretty", D0805, 62.0, 42.5, 0, "LED_3V3",
              ref_offset=(0.0, -1.8), mpn="19-217/GHC-YR1S2/3T", shop="LCSC C72043", comment="3.3V Buck OK LED")
r33 = B.place("R_LED33", LIB_STD + r"\Resistor_SMD.pretty", R0402, 68.0, 42.5, 180, "1k",
              ref_offset=(0.0, -1.6), mpn="0402WGF1001TCE", shop="LCSC C11702", comment="3.3V LED Resistor")
B.pads_net(d33, {"1": "GND", "2": "LED33_A"})
B.pads_net(r33, {"1": "+3V3", "2": "LED33_A"})
B.track([padpos(d33, "2"), padpos(r33, "2")], "LED33_A", 0.25)
d33_1 = padpos(d33, "1")
B.track([d33_1, (d33_1[0] - 1.2, d33_1[1])], "GND", 0.25)
B.via(d33_1[0] - 1.2, d33_1[1], "GND", 0.45, 0.2)
r33_1 = padpos(r33, "1")
v_r33 = (r33_1[0] + 1.0, r33_1[1])
B.track([r33_1, v_r33], "+3V3", 0.25)
B.via(v_r33[0], v_r33[1], "+3V3", 0.45, 0.2)
B.track([v_r33, (v_r33[0], 40.5), (v33_trunk_x, 40.5)], "+3V3", 0.50, pcbnew.In4_Cu)

for ref, tx, net in (("TP1", 62.0, "GND"), ("TP2", 67.0, "+12V"), ("TP3", 72.0, "+3V3")):
    t = B.place(ref, LIB_STD + r"\TestPoint.pretty", TP, tx, 48.0, 0, net, ref_offset=(0.0, 1.8))
    set_ref_size(t, 0.8)
    B.pads_net(t, {"1": net})
    B.track([(tx, 48.0), (tx, 46.6)], net, 0.25)
    B.via(tx, 46.6, net, 0.45, 0.2)
    if net == "+3V3":
        B.track([(tx, 46.6), (tx, 49.5), (v33_trunk_x, 49.5), (v33_trunk_x, 47.0)], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- 6-Lagen-Kupferflaechen (In1 GND | In2 2oz +12V | In3 2oz GND | In4 GND + 3V3) ----------
box = [(-93.5, -54.5), (93.5, -54.5), (93.5, 54.5), (-93.5, 54.5)]
B.zone(box, "GND",  pcbnew.In1_Cu, clearance=0.20, priority=0)
B.zone(box, "+12V", pcbnew.In2_Cu, clearance=0.25, priority=0)
B.zone(box, "GND",  pcbnew.In3_Cu, clearance=0.20, priority=0)
B.zone(box, "GND",  pcbnew.In4_Cu, clearance=0.25, priority=0)

# ---------- Silkscreen ----------
B.text("SlabMax V100 SXM2 - 6L 2oz Real SXM2 Carrier (188x110 mm, V19)", 0, 53.0, size=1.1)
B.text("HIDDEN LINK -> SLAB", 55.5, 6.5, size=0.8, rot=90)
B.text("12V IN (XT90)", -83.0, -32.0, size=0.85)
B.text("EPS-8-PIN (CPU 12V)", -36.0, -32.0, size=0.85)
B.text("3.3V/3A BUCK", 46.0, -32.0, size=0.85)
B.text("SlabBoard V19 - Real V100 SXM2 (65.89mm)", 0, -53.0, size=0.9)

# ---------- Speichern + BOM + Projektdatei ----------
pcb_path = os.path.join(DIR, BOARD + ".kicad_pcb")
B.fill_and_save(pcb_path)
B.write_bom(os.path.join(FAB, BOARD + "_bom.csv"))

pro = json.load(open(os.path.join(SB, "boards", "v100", "SlabGPU_V100", "SlabGPU_V100.kicad_pro"), encoding="utf-8"))
pro["meta"]["filename"] = BOARD + ".kicad_pro"
json.dump(pro, open(os.path.join(DIR, BOARD + ".kicad_pro"), "w", encoding="utf-8"), indent=1)

fpl = ('(fp_lib_table\n\t(version 7)\n'
       '\t(lib (name "Slab")(type "KiCad")(uri "./lib/Slab.pretty")(options "")(descr "Slab-eigene Footprints"))\n'
       '\t(lib (name "SXM2")(type "KiCad")(uri "./boards/v100_sxm2/sxm2.pretty")(options "")(descr "SXM2 MEG-Array"))\n'
       '\t(lib (name "KiCad") (type "Table") (uri "<HOME>/AppData/Local/Programs/KiCad/10.0/share/kicad/template/fp-lib-table") (options "") (descr "KiCad Standard-Bibliotheken"))\n'
       ')\n')
open(os.path.join(DIR, "fp-lib-table"), "w", encoding="utf-8").write(fpl)
print("FERTIG:", BOARD)
