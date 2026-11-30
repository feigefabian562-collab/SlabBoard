# SlabBoard V18 – SlabGPU_V100_SXM2_Dual (195 x 175 mm, 6 Lagen, 2 oz Power/GND, schwarz)
# V18: 4x 400-Pin SXM2 MEG-Array-Konnektoren um 90 Grad gedreht (14x52 mm an beiden Schmalseiten),
#      versteckte interne OCuLink-Anschluesse fuer oben aufliegenden Slab (keine externen Kabel!).
# Aufruf: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe build_slabgpu_v100_sxm2_dual.py
import os, sys, json
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from sxm2_common import Builder6L, LIB_STD, SB
from sxm2_unit import build_sxm2_unit, build_buck_3v3, padpos, set_ref_size

BOARD = "SlabGPU_V100_SXM2_Dual"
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

B = Builder6L(BOARD, 195, 175, layers=6)
B.outline_rect(-97.5, -87.5, 97.5, 87.5)
# 6x M3-Durchgangs-Montageloecher (4 Ecken + 2 Seitenmitten fuer stabile Gehaeuseverschraubung ohne Klick-Clips!)
for hi, (hx, hy) in enumerate(((-91.5, 81.5), (91.5, 81.5), (-91.5, -81.5), (91.5, -81.5), (-91.5, 0.0), (91.5, 68.0)), 1):
    h = B.place(f"H{hi}", LIB_STD + r"\MountingHole.pretty", M3, hx, hy, 0, "M3", ref_offset=(0.0, -3.6))
    set_ref_size(h, 0.8)

# ---------- Zwei 140x78 mm V100 SXM2 Module (mx=-18, my=+-43, 90°-gedrehte Konnektoren, versteckte OCuLinks) ----------
u0 = build_sxm2_unit(B, -18.0, -43.0, 0, ocu_x=61.0, ocu_y=-47.5, link_label="INTERNAL HIDDEN TOP SLAB 0")
u1 = build_sxm2_unit(B, -18.0, +43.0, 1, ocu_x=61.0, ocu_y=+38.5, link_label="INTERNAL HIDDEN TOP SLAB 1")

# ---------- 12V-Hochstrom-Eingang (50A): XT90 (90A) + 2x EPS-8-Pin + 6x 470uF/25V Bulk-Elkos ----------
j_xt = B.place("J_XT90", LIB_STD + r"\Connector_Amass.pretty", XT90, 71.0, -14.0, 270, "XT90_12V_IN",
               ref_offset=(14.0, -9.2), mpn="XT90PW-M", shop="Reichelt/LCSC", comment="12V Main Input 90A")
B.pads_net(j_xt, {"1": "+12V", "2": "GND", "MP": "GND"})

for ei, ey in ((0, -44.0), (1, +26.0)):
    j_eps = B.place(f"J_EPS{ei}", LIB_STD + r"\Connector_Molex.pretty", MINIFIT, 86.0, ey, 90, "EPS-8-PIN",
                    ref_offset=(-8.0, 0.0), mpn="39-28-1083", shop="Mouser 538-39-28-1083",
                    comment=f"GPU{ei} EPS-8-Pin 12V CPU")
    B.pads_net(j_eps, {"1": "GND", "2": "GND", "3": "GND", "4": "GND",
                       "5": "+12V", "6": "+12V", "7": "+12V", "8": "+12V"})

# 6x 470uF/25V Bulk-Elkos (alle >=13 mm Abstand, 100% frei von J_XT90 [x=67.5..96, y=-20..+2.5]!)
bulk_pos = [(58.5, -24.0), (58.5, -10.0), (58.5, +4.0),
            (74.0, +10.0), (60.0, +58.0), (74.0, +58.0)]
for ci, (bx_c, by_c) in enumerate(bulk_pos, 1):
    c = B.place(f"CB{ci}", LIB_STD + r"\Capacitor_THT.pretty", BULK, bx_c, by_c, 0, "470uF/25V",
                ref_offset=(0.0, -6.5), mpn="EEU-FR1E471", shop="Mouser 667-EEU-FR1E471",
                comment="12V Low-ESR Bulk Cap 470uF 25V")
    B.pads_net(c, {"1": "+12V", "2": "GND"})

# ---------- 12V -> 3,3V / 3A Synchron-Buck (TPS563201DDCR) sauber oben rechts bei (62, +73.5) ----------
v33_buck = build_buck_3v3(B, 62.0, +73.5)
v33_bus_x = u0["v33_anchor"][0]  # 52.5
B.track([v33_buck, (v33_buck[0], 66.0), (v33_bus_x, 66.0)], "+3V3", 0.80, pcbnew.In4_Cu)
B.track([(v33_bus_x, -83.5), (v33_bus_x, 66.0)], "+3V3", 0.80, pcbnew.In4_Cu)

# ---------- 2x 4-Pin PWM-Luefter-Header (chromax.black Luefter) ----------
for fi, fy in ((0, -75.0), (1, +48.0)):
    fx = 88.0
    jfan = B.place(f"J_FAN{fi}", LIB_STD + r"\Connector_PinHeader_2.54mm.pretty", PH4, fx, fy, 0,
                   "FAN_PWM_4P", ref_offset=(0.0, -3.5), mpn="22-23-2041", shop="Mouser 538-22-23-2041",
                   comment=f"GPU{fi} 4-Pin PWM Fan Header")
    B.pads_net(jfan, {"1": "GND", "2": "+12V", "3": f"FAN{fi}_TACH", "4": f"FAN{fi}_PWM"})
    rtach = B.place(f"RT{fi}", LIB_STD + r"\Resistor_SMD.pretty", R0402, fx - 5.5, fy + 4.5, 180, "10k",
                    ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="Fan TACH Pull-up")
    rpwm = B.place(f"RP{fi}", LIB_STD + r"\Resistor_SMD.pretty", R0402, fx - 5.5, fy + 8.0, 180, "10k",
                   ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="Fan PWM Pull-up")
    B.pads_net(rtach, {"1": f"FAN{fi}_TACH", "2": "+3V3"})
    B.pads_net(rpwm, {"1": f"FAN{fi}_PWM", "2": "+3V3"})
    f3, f4 = padpos(jfan, "3"), padpos(jfan, "4")
    rt1, rt2 = padpos(rtach, "1"), padpos(rtach, "2")
    rp1, rp2 = padpos(rpwm, "1"), padpos(rpwm, "2")
    B.track([f3, (rt1[0], f3[1]), rt1], f"FAN{fi}_TACH", 0.25)
    B.track([f4, (rp1[0], f4[1]), rp1], f"FAN{fi}_PWM", 0.25)
    route_y = -76.0 if fi == 0 else 66.0
    for p2 in (rt2, rp2):
        vpt = (p2[0] - 1.0, p2[1])
        B.track([p2, vpt], "+3V3", 0.25)
        B.via(vpt[0], vpt[1], "+3V3", 0.45, 0.2)
        B.track([vpt, (vpt[0], route_y), (v33_bus_x, route_y)], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- Status-LEDs (12V & 3V3) + Testpunkte unten rechts bei y = -77..-83 (unterhalb GPU0 TX!) ----------
d12 = B.place("D_12V", LIB_STD + r"\Diode_SMD.pretty", D0805, 58.0, -77.5, 0, "LED_12V",
              ref_offset=(0.0, -1.8), mpn="19-217/GHC-YR1S2/3T", shop="LCSC C72043", comment="12V Power LED")
r12 = B.place("R_LED12", LIB_STD + r"\Resistor_SMD.pretty", R0402, 64.0, -77.5, 180, "4.7k",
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

d33 = B.place("D_3V3", LIB_STD + r"\Diode_SMD.pretty", D0805, 58.0, -82.0, 0, "LED_3V3",
              ref_offset=(0.0, -1.8), mpn="19-217/GHC-YR1S2/3T", shop="LCSC C72043", comment="3.3V Buck OK LED")
r33 = B.place("R_LED33", LIB_STD + r"\Resistor_SMD.pretty", R0402, 64.0, -82.0, 180, "1k",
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
B.track([v_r33, (v_r33[0], -83.5), (v33_bus_x, -83.5)], "+3V3", 0.50, pcbnew.In4_Cu)

for ref, tx, net in (("TP1", 70.0, "GND"), ("TP2", 75.0, "+12V"), ("TP3", 80.0, "+3V3")):
    t = B.place(ref, LIB_STD + r"\TestPoint.pretty", TP, tx, -82.0, 0, net, ref_offset=(0.0, -2.0))
    set_ref_size(t, 0.8)
    B.pads_net(t, {"1": net})
    B.track([(tx, -82.0), (tx, -80.5)], net, 0.25)
    B.via(tx, -80.5, net, 0.45, 0.2)
    if net == "+3V3":
        B.track([(tx, -80.5), (tx, -76.0), (v33_bus_x, -76.0)], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- 6-Lagen-Kupferflaechen (In1 GND | In2 2oz +12V 50A | In3 2oz GND | In4 GND + 3V3) ----------
box = [(-97.0, -87.0), (97.0, -87.0), (97.0, 87.0), (-97.0, 87.0)]
B.zone(box, "GND",  pcbnew.In1_Cu, clearance=0.20, priority=0)
B.zone(box, "+12V", pcbnew.In2_Cu, clearance=0.25, priority=0)
B.zone(box, "GND",  pcbnew.In3_Cu, clearance=0.20, priority=0)
B.zone(box, "GND",  pcbnew.In4_Cu, clearance=0.25, priority=0)

# ---------- Silkscreen ----------
B.text("SlabGPU V100 SXM2 DUAL - 6L 2oz Real SXM2 (195x175 mm, 2x 300W, V19)", 0, 85.2, size=1.1)
B.text("HIDDEN LINK 0", 55.5, -47.5, size=0.8, rot=90)
B.text("HIDDEN LINK 1", 55.5, +38.5, size=0.8, rot=90)
B.text("12V 90A XT90", 85.0, +4.0, size=0.85)
B.text("EPS0 12V", 86.0, -32.0, size=0.85)
B.text("EPS1 12V", 75.5, +26.0, size=0.85, rot=90)
B.text("SlabBoard V19 - Real V100 SXM2 Dual (65.89mm)", 0, -85.2, size=0.95)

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
