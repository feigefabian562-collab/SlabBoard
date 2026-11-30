# SlabBoard V19 – SlabGPU_V100_SXM2_Single (165 x 105 mm, 6 Lagen, 2 oz Power/GND, schwarz)
# V19: EXAKTE reale V100 SXM2 Mechanik (Amphenol GS-20-033 56,80x17,34 mm, 65,89 mm Abstand +-32,945 mm,
#      rot=90°, 8x Ø4,4 mm SXM2-Standoffs + 2x Alignment-Guides) & M3-Sync (+-76,0, +-46,0 mm).
#      Modulzentrum bei (-3,5, +9,0) -> 100 % Kollisionsfreiheit zu H1 (-76,+46) & J_XT90!
# Aufruf: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe build_slabgpu_v100_sxm2_single.py
import os, sys, json
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from sxm2_common import Builder6L, LIB_STD, SB
from sxm2_unit import build_sxm2_unit, build_buck_3v3, padpos, set_ref_size

BOARD = "SlabGPU_V100_SXM2_Single"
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

B = Builder6L(BOARD, 165, 105, layers=6)
B.outline_rect(-82.5, -52.5, 82.5, 52.5)
for hi, (hx, hy) in enumerate(((-76.0, 46.0), (76.0, 46.0), (-76.0, -46.0), (76.0, -46.0)), 1):
    h = B.place(f"H{hi}", LIB_STD + r"\MountingHole.pretty", M3, hx, hy, 0, "M3", ref_offset=(0.0, -3.6))
    set_ref_size(h, 0.8)

# ---------- SXM2 GPU 0 (140x78 mm bei (-3.5, +9.0), exakt 65.89mm Pitch + 8x Standoffs + 2x Guides, OCuLink bei (+71.0, +4.5)) ----------
u0 = build_sxm2_unit(B, -3.5, 9.0, 0, ocu_x=71.0, ocu_y=4.5, link_label="INTERNAL HIDDEN TO TOP SLAB")

# ---------- 12V-Hochstrom-Eingang: EPS-8-Pin links + XT90 mittig + 3x 470uF/25V Bulk (alle oberhalb y=-30.0!) ----------
j_eps = B.place("J_EPS0", LIB_STD + r"\Connector_Molex.pretty", MINIFIT, -62.5, -43.5, 0, "EPS-8-PIN",
                ref_offset=(0.0, -7.2), mpn="39-28-1083", shop="Mouser 538-39-28-1083", comment="EPS-8-Pin 12V CPU")
B.pads_net(j_eps, {"1": "GND", "2": "GND", "3": "GND", "4": "GND",
                   "5": "+12V", "6": "+12V", "7": "+12V", "8": "+12V"})

j_xt = B.place("J_XT90", LIB_STD + r"\Connector_Amass.pretty", XT90, -25.0, -46.8, 270, "XT90_12V_IN",
               ref_offset=(-11.5, 5.0), mpn="XT90PW-M", shop="Reichelt/LCSC", comment="12V Main Input 90A")
B.pads_net(j_xt, {"1": "+12V", "2": "GND", "MP": "GND"})

for ci, bx_c in enumerate((4.5, 15.5, 26.5), 1):
    c = B.place(f"CB{ci}", LIB_STD + r"\Capacitor_THT.pretty", BULK, bx_c, -42.5, 0, "470uF/25V",
                ref_offset=(0.0, -6.8), mpn="EEU-FR1E471", shop="Mouser 667-EEU-FR1E471",
                comment="12V Low-ESR Bulk Cap 470uF 25V")
    B.pads_net(c, {"1": "+12V", "2": "GND"})

# ---------- 12V -> 3,3V / 3A Synchron-Buck (TPS563201DDCR) ----------
v33_buck = build_buck_3v3(B, 42.0, -42.5)
v33_trunk_x = u0["v33_anchor"][0]  # 67.5 (direkt rechts neben SXM2-Rahmen x=66.5)
# Umgehe CPRSNT#-Via (x~67.5, y~12.6) sauber links ueber x=64.0 im offenen Bereich y=9..16!
B.track([
    v33_buck,
    (v33_trunk_x, v33_buck[1]),
    (v33_trunk_x, 8.5),
    (64.0, 8.5),
    (64.0, 16.5),
    (v33_trunk_x, 16.5),
    (v33_trunk_x, 38.0),
], "+3V3", 0.70, pcbnew.In4_Cu)

# ---------- 4-Pin PWM-Luefter-Header (chromax.black Luefter) ----------
jfan = B.place("J_FAN0", LIB_STD + r"\Connector_PinHeader_2.54mm.pretty", PH4, 76.5, 19.5, 0, "FAN_PWM_4P",
               ref_offset=(0.0, -3.5), mpn="22-23-2041", shop="Mouser 538-22-23-2041", comment="4-Pin PWM Fan Header")
B.pads_net(jfan, {"1": "GND", "2": "+12V", "3": "FAN0_TACH", "4": "FAN0_PWM"})
rtach = B.place("RT0", LIB_STD + r"\Resistor_SMD.pretty", R0402, 70.5, 24.0, 180, "10k",
                ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="Fan TACH Pull-up")
rpwm = B.place("RP0", LIB_STD + r"\Resistor_SMD.pretty", R0402, 70.5, 27.5, 180, "10k",
               ref_offset=(0.0, -1.6), mpn="0402WGF1002TCE", shop="LCSC C25744", comment="Fan PWM Pull-up (100% default)")
B.pads_net(rtach, {"1": "FAN0_TACH", "2": "+3V3"})
B.pads_net(rpwm, {"1": "FAN0_PWM", "2": "+3V3"})
f3, f4 = padpos(jfan, "3"), padpos(jfan, "4")
rt1, rt2 = padpos(rtach, "1"), padpos(rtach, "2")
rp1, rp2 = padpos(rpwm, "1"), padpos(rpwm, "2")
B.track([f3, (rt1[0], f3[1]), rt1], "FAN0_TACH", 0.25)
B.track([f4, (rp1[0], f4[1]), rp1], "FAN0_PWM", 0.25)
for p2 in (rt2, rp2):
    vpt = (p2[0] - 1.0, p2[1])
    B.track([p2, vpt], "+3V3", 0.25)
    B.via(vpt[0], vpt[1], "+3V3", 0.45, 0.2)
    B.track([vpt, (v33_trunk_x, vpt[1])], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- Status-LEDs (12V & 3V3) + Testpunkte (sauber frei von HS18 bei (62,43.03) & H2 bei (76,46)!) ----------
d12 = B.place("D_12V", LIB_STD + r"\Diode_SMD.pretty", D0805, 70.5, 32.0, 0, "LED_12V",
              ref_offset=(0.0, -1.8), mpn="19-217/GHC-YR1S2/3T", shop="LCSC C72043", comment="12V Power LED")
r12 = B.place("R_LED12", LIB_STD + r"\Resistor_SMD.pretty", R0402, 76.5, 32.0, 180, "4.7k",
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

d33 = B.place("D_3V3", LIB_STD + r"\Diode_SMD.pretty", D0805, 70.5, 36.2, 0, "LED_3V3",
              ref_offset=(0.0, -1.8), mpn="19-217/GHC-YR1S2/3T", shop="LCSC C72043", comment="3.3V Buck OK LED")
r33 = B.place("R_LED33", LIB_STD + r"\Resistor_SMD.pretty", R0402, 76.5, 36.2, 180, "1k",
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
B.track([v_r33, (v_r33[0], 34.2), (v33_trunk_x, 34.2)], "+3V3", 0.50, pcbnew.In4_Cu)

for ref, tx, net in (("TP1", 68.8, "GND"), ("TP2", 71.8, "+12V"), ("TP3", 74.8, "+3V3")):
    t = B.place(ref, LIB_STD + r"\TestPoint.pretty", TP, tx, 40.5, 0, net, ref_offset=(0.0, -1.8))
    set_ref_size(t, 0.8)
    B.pads_net(t, {"1": net})
    B.track([(tx, 40.5), (tx, 39.2)], net, 0.25)
    B.via(tx, 39.2, net, 0.45, 0.2)
    if net == "+3V3":
        B.track([(tx, 39.2), (tx, 38.0), (v33_trunk_x, 38.0)], "+3V3", 0.50, pcbnew.In4_Cu)

# ---------- 6-Lagen-Kupferflaechen (In1 GND | In2 2oz +12V | In3 2oz GND | In4 GND + 3V3) ----------
box = [(-82.0, -52.0), (82.0, -52.0), (82.0, 52.0), (-82.0, 52.0)]
B.zone(box, "GND",  pcbnew.In1_Cu, clearance=0.20, priority=0)
B.zone(box, "+12V", pcbnew.In2_Cu, clearance=0.25, priority=0)
B.zone(box, "GND",  pcbnew.In3_Cu, clearance=0.20, priority=0)
B.zone(box, "GND",  pcbnew.In4_Cu, clearance=0.25, priority=0)

# ---------- Silkscreen ----------
B.text("SlabGPU V100 SXM2 SINGLE - 6L 2oz Real SXM2 (165x105 mm, V19)", 0, 50.8, size=1.05)
B.text("HIDDEN LINK", 64.5, 4.5, size=0.8, rot=90)
B.text("EPS-8-PIN 12V", -56.0, -49.5, size=0.85)
B.text("12V IN (XT90)", -14.5, -27.5, size=0.85)
B.text("3.3V/3A BUCK", 52.0, -49.5, size=0.85)
B.text("V19 Real SXM2 (65.89mm)", 42.0, -51.0, size=0.85)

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
