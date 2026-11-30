# SlabBoard v100 – SlabGPU_V100_Dual (Doppel-Dock, 4 Lagen) bauen: 2x OCuLink 4i -> 2x PCIe x16 (x4 elektrisch),
# Slotabstand 40,64 mm (2-Slot), gemeinsame 12V/3V3-Schienen.
# Aufruf: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe build_slabgpu_v100_dual.py
import os, sys, json
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from v100_common import Builder, LIB_SLAB, LIB_STD, SB
from v100_unit import build_unit, padpos

BOARD = "SlabGPU_V100_Dual"
DIR = os.path.join(SB, "boards", "v100", BOARD)
os.makedirs(DIR, exist_ok=True)
os.makedirs(os.path.join(DIR, "fab"), exist_ok=True)

XT60 = "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal"
MINIFIT = "Molex_Mini-Fit_Jr_5566-08A2_2x04_P4.20mm_Vertical"
D0805 = "D_0805_2012Metric"
R0402 = "R_0402_1005Metric"
TP = "TestPoint_Pad_D1.0mm"
M3 = "MountingHole_3.2mm_M3"

B = Builder(BOARD, 210, 150, layers=4)
B.outline_rect(-105, -75, 105, 75)
for hx, hy in ((-95, 65), (95, 65), (-95, -65), (95, -65)):
    B.place("H%d" % (4 - (hx > 0) * 2 - (hy < 0)), LIB_STD + r"\MountingHole.pretty", M3, hx, hy, 0,
            ref_offset=(0.0, -4.0))

# ---------- Zwei parallele Dock-Einheiten (Slotabstand 40,64 mm = 2-Slot) ----------
# J1 bei y = 42 - 20.32 = 21.68, J11 bei y = 42 + 20.32 = 62.32
u1 = build_unit(B, 0.0, -20.32, +1, "",  pow_x=-86.0, has_ldo=True,  ldo_pos=(-36.0, -28.0), tp4_gx=18.0)
u2 = build_unit(B, 0.0, +20.32, -1, "1", pow_x=-86.0, has_ldo=False, fan_pow_x=+86.0, tp4_gx=None)

# +3V3-Verbindung zwischen Einheit 1 und Einheit 2 auf In2.Cu (ueber y = 34.0 zwischen beiden Slots -> 100% frei)
B.track([u1["a9v"], (u1["a9v"][0], 34.0), (u2["a9v"][0], 34.0), u2["a9v"]], "+3V3", 0.50, pcbnew.In2_Cu)

# ---------- Board-Ebene: XT60 x2, EPS-8-Pin x2, LEDs x2, Testpunkte ----------
for ref, jx, rot in (("J3", -30, 0), ("J13", 30, 180)):
    j = B.place(ref, LIB_STD + r"\Connector_Amass.pretty", XT60, jx, -55, rot,
                ref_offset=(0.0, -10.5))
    B.pads_net(j, {"1": "+12V", "2": "GND"})
for ref, jx in (("J4", -58), ("J14", 58)):
    j = B.place(ref, LIB_STD + r"\Connector_Molex.pretty", MINIFIT, jx, -45, 0, "EPS-8-PIN",
                ref_offset=(0.0, -8.5))
    B.pads_net(j, {"1": "GND", "2": "GND", "3": "GND", "4": "GND",
                   "5": "+12V", "6": "+12V", "7": "+12V", "8": "+12V"})

# LEDs sauber mittig bei y = -67 (komplett frei von J3/J13 bei y=-55 und C2-GND-Via bei y=-28!)
b3v3 = u1["b3v3_pt"]
B.track([b3v3, (b3v3[0], b3v3[1] - 3.5), (-14.0, b3v3[1] - 3.5), (-14.0, -69.5), (9.52, -69.5)], "+3V3", 0.40, pcbnew.B_Cu)
# Auch zu TP3 (10, -60) auf B.Cu verzweigen
B.track([(9.52, -69.5), (10.0, -69.5), (10.0, -58.5)], "+3V3", 0.40, pcbnew.B_Cu)

for dref, rref, lx, net in (("D1", "R7", -16, "LED_A"), ("D2", "R8", 16, "LED_A1")):
    # D1/D2 bei lx, R7/R8 Richtung Mitte (lx + 6 bzw. lx - 6)
    s_in = 1 if lx < 0 else -1
    d = B.place(dref, LIB_STD + r"\Diode_SMD.pretty", D0805, lx, -67, 0 if s_in == 1 else 180,
                "LED_GRUEN", ref_offset=(0.0, -2.0))
    r = B.place(rref, LIB_STD + r"\Resistor_SMD.pretty", R0402, lx + s_in * 6, -67,
                180 if s_in == 1 else 0, "1k", ref_offset=(0.0, -1.8))
    B.pads_net(d, {"1": "GND", "2": net})
    B.pads_net(r, {"1": "+3V3", "2": net})
    rp1, rp2 = padpos(r, "1"), padpos(r, "2")
    dp1, dp2 = padpos(d, "1"), padpos(d, "2")
    # R Pad 2 zeigt zu D Pad 2 (LED_A)
    B.track([rp2, dp2], net, 0.25, pcbnew.F_Cu)
    # R Pad 1 -> +3V3-Via auf B.Cu y = -69.5
    B.via(rp1[0], -69.5, "+3V3", 0.45, 0.2)
    B.track([rp1, (rp1[0], -69.5)], "+3V3", 0.25, pcbnew.F_Cu)
    # D Pad 1 (aussen) -> GND-Via auf In1.Cu
    gx = dp1[0] - s_in * 1.4
    B.track([dp1, (gx, dp1[1])], "GND", 0.25, pcbnew.F_Cu)
    B.via(gx, dp1[1], "GND", 0.45, 0.2)

# Testpunkte (bei y = -60, sauber zwischen J3 und J13)
for ref, px, pn in (("TP1", 0, "GND"), ("TP2", -10, "+12V"), ("TP3", 10, "+3V3"), ("TP4", 18, "PRSNT2#")):
    t = B.place(ref, LIB_STD + r"\TestPoint.pretty", TP, px, -60, 0, ref_offset=(0.0, 1.8))
    B.pads_net(t, {"1": pn})
B.via(0.0, -58.5, "GND", 0.45, 0.2)
B.track([(0.0, -58.5), (0.0, -60.0)], "GND", 0.25, pcbnew.F_Cu)
B.via(-10.0, -58.5, "+12V", 0.45, 0.2)
B.track([(-10.0, -58.5), (-10.0, -60.0)], "+12V", 0.25, pcbnew.F_Cu)
B.via(10.0, -58.5, "+3V3", 0.45, 0.2)
B.track([(10.0, -58.5), (10.0, -60.0)], "+3V3", 0.25, pcbnew.F_Cu)

# ---------- 4-Lagen-Zonen (In1.Cu: durchgehend GND; In2.Cu: +12V unten + GND unter PCIe) ----------
B.zone([(-104.6, -74.6), (104.6, -74.6), (104.6, 74.6), (-104.6, 74.6)],
       "GND", pcbnew.In1_Cu, clearance=0.20, priority=0)
B.zone([(-104.6, -74.6), (104.6, -74.6), (104.6, -22.0), (-104.6, -22.0)],
       "+12V", pcbnew.In2_Cu, clearance=0.25, priority=1)
B.zone([(-104.6, -74.6), (104.6, -74.6), (104.6, 74.6), (-104.6, 74.6)],
       "GND", pcbnew.In2_Cu, clearance=0.25, priority=0)

# ---------- Silkscreen ----------
B.text("SlabGPU V100 DUAL - 2x eGPU-Dock (OCuLink x4 -> PCIe x16, 4L)", 0, 72.5, size=1.1)
B.text("2x Tesla V100 PCIe 16/32 GB (250 W) - x4 elektrisch - 40,64 mm Slotabstand", 0, 41.5, size=1.0)
B.text("KARTENHALTER M3", -99, 45, size=0.9, rot=90)
B.text("KARTENHALTER M3", 99, 45, size=0.9, rot=90)
B.text("OCuLink 1 IN", -54, 5, size=0.9, rot=90)
B.text("OCuLink 2 IN", 54, 45, size=0.9, rot=90)
B.text("EPS-8-PIN (CPU)!", -58, -33, size=0.9)
B.text("EPS-8-PIN (CPU)!", 58, -33, size=0.9)
B.text("12V IN (XT60)", -30, -36.5, size=0.9)
B.text("12V IN (XT60)", 30, -36.5, size=0.9)
B.text("GND", 0, -63.0, size=0.8)
B.text("12V", -10, -63.0, size=0.8)
B.text("3V3", 10, -63.0, size=0.8)
B.text("PRSNT", 18, -63.0, size=0.8)
B.text("SlabBoard v100 - SlabGPU_V100_Dual Rev 2 (4L V16)", 62, -72.0, size=0.9)

# ---------- Speichern + Projektdatei ----------
pcb_path = os.path.join(DIR, BOARD + ".kicad_pcb")
B.fill_and_save(pcb_path)

pro = json.load(open(os.path.join(SB, "boards", "v100", "SlabGPU_V100", "SlabGPU_V100.kicad_pro"), encoding="utf-8"))
pro["meta"]["filename"] = BOARD + ".kicad_pro"
json.dump(pro, open(os.path.join(DIR, BOARD + ".kicad_pro"), "w", encoding="utf-8"), indent=1)

fpl = ('(fp_lib_table\n\t(version 7)\n'
       '\t(lib (name "Slab")(type "KiCad")(uri "./lib/Slab.pretty")(options "")(descr "Slab-eigene Footprints"))\n'
       '\t(lib (name "KiCad") (type "Table") (uri "<HOME>/AppData/Local/Programs/KiCad/10.0/share/kicad/template/fp-lib-table") (options "") (descr "KiCad Standard-Bibliotheken"))\n'
       ')\n')
open(os.path.join(DIR, "fp-lib-table"), "w", encoding="utf-8").write(fpl)
print("FERTIG:", BOARD)
