# SlabBoard v100 – SlabGPU_V100 (Einzel-Dock, 4 Lagen) bauen: OCuLink 4i -> PCIe x16 (x4 elektrisch)
# Aufruf: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe build_slabgpu_v100.py
import os, sys, json
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from v100_common import Builder, LIB_SLAB, LIB_STD, SB
from v100_unit import build_unit, padpos

BOARD = "SlabGPU_V100"
DIR = os.path.join(SB, "boards", "v100", BOARD)
os.makedirs(DIR, exist_ok=True)
os.makedirs(os.path.join(DIR, "fab"), exist_ok=True)

XT60 = "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal"
MINIFIT = "Molex_Mini-Fit_Jr_5566-08A2_2x04_P4.20mm_Vertical"
D0805 = "D_0805_2012Metric"
R0402 = "R_0402_1005Metric"
TP = "TestPoint_Pad_D1.0mm"
M3 = "MountingHole_3.2mm_M3"

B = Builder(BOARD, 160, 130, layers=4)

# ---------- Board-Umriss + M3 ----------
B.outline_rect(-80, -65, 80, 65)
for hx, hy in ((-72, 56), (72, 56), (-72, -56), (72, -56)):
    B.place("H%d" % (4 - (hx > 0) * 2 - (hy < 0)), LIB_STD + r"\MountingHole.pretty", M3, hx, hy, 0,
            ref_offset=(0.0, -4.0))

# ---------- Dock-Einheit ----------
unit = build_unit(B, 0.0, 0.0, +1, "", pow_x=-77.5, has_ldo=True, ldo_pos=(-62.0, -30.0), tp4_gx=38.0)

# ---------- Board-Ebene: XT60, 8-Pin (EPS), LED, Testpunkte ----------
j3 = B.place("J3", LIB_STD + r"\Connector_Amass.pretty", XT60, 0, -52, 180,
             ref_offset=(0.0, -10.0))
B.pads_net(j3, {"1": "+12V", "2": "GND"})

j4 = B.place("J4", LIB_STD + r"\Connector_Molex.pretty", MINIFIT, 58, -45, 0, "EPS-8-PIN",
             ref_offset=(0.0, -8.5))
B.pads_net(j4, {"1": "GND", "2": "GND", "3": "GND", "4": "GND",
                "5": "+12V", "6": "+12V", "7": "+12V", "8": "+12V"})

d1 = B.place("D1", LIB_STD + r"\Diode_SMD.pretty", D0805, 25, -56, 0, "LED_GRUEN",
             ref_offset=(0.0, -2.0))
r7 = B.place("R7", LIB_STD + r"\Resistor_SMD.pretty", R0402, 31, -56, 180, "1k",
             ref_offset=(0.0, -1.8))
B.pads_net(d1, {"1": "GND", "2": "LED_A"})   # Pin1 = Kathode (links) -> GND, Pin2 = Anode (rechts)
B.pads_net(r7, {"1": "+3V3", "2": "LED_A"})  # rot=180: Pin2 links -> D1 Anode, Pin1 rechts -> +3V3

b3v3 = unit["b3v3_pt"]
# B.Cu-3V3 von LDO-Via zu R7 + TP3 (bei y = -61.5, komplett frei von TP1/TP2-Vias bei -58.5!)
B.track([b3v3, (b3v3[0], -61.5), (35.0, -61.5), (35.0, -58.0)], "+3V3", 0.40, pcbnew.B_Cu)
r7p1, r7p2 = padpos(r7, "1"), padpos(r7, "2")
d1p1, d1p2 = padpos(d1, "1"), padpos(d1, "2")
B.via(r7p1[0] + 0.8, -61.5, "+3V3", 0.45, 0.2)
B.track([(r7p1[0] + 0.8, -61.5), (r7p1[0] + 0.8, r7p1[1]), r7p1], "+3V3", 0.25, pcbnew.F_Cu)
B.track([r7p2, d1p2], "LED_A", 0.25, pcbnew.F_Cu)
B.track([d1p1, (d1p1[0] - 1.4, d1p1[1])], "GND", 0.25, pcbnew.F_Cu)
B.via(d1p1[0] - 1.4, d1p1[1], "GND", 0.45, 0.2)

tp1 = B.place("TP1", LIB_STD + r"\TestPoint.pretty", TP, 10, -60, 0, ref_offset=(0.0, 1.8))
tp2 = B.place("TP2", LIB_STD + r"\TestPoint.pretty", TP, 20, -60, 0, ref_offset=(0.0, 1.8))
tp3 = B.place("TP3", LIB_STD + r"\TestPoint.pretty", TP, 35, -60, 0, ref_offset=(0.0, 1.8))
tp4 = B.place("TP4", LIB_STD + r"\TestPoint.pretty", TP, 38, -60, 0, ref_offset=(0.0, 1.8))
B.pads_net(tp1, {"1": "GND"})
B.pads_net(tp2, {"1": "+12V"})
B.pads_net(tp3, {"1": "+3V3"})
B.pads_net(tp4, {"1": "PRSNT2#"})
B.via(10.0, -58.5, "GND", 0.45, 0.2)
B.track([(10.0, -58.5), (10.0, -60.0)], "GND", 0.25, pcbnew.F_Cu)
B.via(20.0, -58.5, "+12V", 0.45, 0.2)
B.track([(20.0, -58.5), (20.0, -60.0)], "+12V", 0.25, pcbnew.F_Cu)
B.via(35.0, -58.0, "+3V3", 0.45, 0.2)
B.track([(35.0, -58.0), (35.0, -60.0)], "+3V3", 0.25, pcbnew.F_Cu)

# ---------- 4-Lagen-Zonen (In1.Cu: durchgehend GND; In2.Cu: +12V unten + GND unter PCIe) ----------
B.zone([(-79.6, -64.6), (79.6, -64.6), (79.6, 64.6), (-79.6, 64.6)],
       "GND", pcbnew.In1_Cu, clearance=0.20, priority=0)
B.zone([(-79.6, -64.6), (79.6, -64.6), (79.6, -22.0), (-79.6, -22.0)],
       "+12V", pcbnew.In2_Cu, clearance=0.25, priority=1)
B.zone([(-79.6, -64.6), (79.6, -64.6), (79.6, 64.6), (-79.6, 64.6)],
       "GND", pcbnew.In2_Cu, clearance=0.25, priority=0)

# ---------- Silkscreen (sauber frei von Pads/Vias/Referenzen) ----------
B.text("SlabGPU V100 - eGPU-Dock (OCuLink x4 -> PCIe x16, 4L)", 0, 62, size=1.2)
B.text("NUR Tesla V100 PCIe 16/32 GB (250 W) - x4 elektrisch", 0, 58, size=1.0)
B.text("GPU-KARTE 267x111 mm ragt hier nach oben", 0, 54.5, size=1.0)
B.text("KARTENHALTER M3", -76.5, 42, size=0.9, rot=90)
B.text("KARTENHALTER M3", 76.5, 42, size=0.9, rot=90)
B.text("OCuLink 4i IN (PCIe 4.0 x4)", -55, 25, size=0.9, rot=90)
B.text("EPS-8-PIN (CPU-KABEL) - NICHT PCIe-8-PIN!", 54, -34, size=0.9)
B.text("12V IN (XT60)", 18, -46.0, size=1.0)
B.text("+", 3.6, -44, size=1.2)
B.text("-", -3.6, -44, size=1.2)
B.text("FAN 12V", -67, -5, size=0.9, rot=90)
B.text("STATUS", 28, -52.5, size=0.9)
B.text("GND", 10, -63.0, size=0.8)
B.text("12V", 20, -63.0, size=0.8)
B.text("3V3", 35, -63.0, size=0.8)
B.text("PRSNT", 41, -63.0, size=0.8)
B.text("SlabBoard v100 - SlabGPU_V100 Rev 2 (4L V16)", -46, -62.5, size=0.9)

# ---------- Speichern ----------
pcb_path = os.path.join(DIR, BOARD + ".kicad_pcb")
B.fill_and_save(pcb_path)

# ---------- Projektdatei + fp-lib-table ----------
pro = {
    "board": {
        "3dviewports": [], "design_settings": {
            "defaults": {"apply_defaults_to_fp_fields": False, "apply_defaults_to_fp_shapes": False,
                         "apply_defaults_to_fp_text": False, "board_outline_line_width": 0.05,
                         "copper_line_width": 0.2, "copper_text_size_h": 1.5, "copper_text_size_v": 1.5,
                         "copper_text_thickness": 0.3, "courtyard_line_width": 0.05, "dimension_precision": 4,
                         "dimension_units": 3, "fab_line_width": 0.1, "fab_text_size_h": 1.0,
                         "fab_text_size_v": 1.0, "fab_text_thickness": 0.15, "other_line_width": 0.1,
                         "other_text_size_h": 1.0, "other_text_size_v": 1.0, "other_text_thickness": 0.15,
                         "pads": {"drill": 0.8, "height": 1.27, "width": 2.54}, "silk_line_width": 0.1,
                         "silk_text_size_h": 1.0, "silk_text_size_v": 1.0, "silk_text_thickness": 0.1,
                         "zones": {"min_clearance": 0.5}},
            "diff_pair_dimensions": [], "drc_exclusions": [], "meta": {"version": 2},
            "rule_severities": {
                "annular_width": "error", "clearance": "error", "connection_width": "warning",
                "copper_edge_clearance": "error", "copper_sliver": "warning", "courtyards_overlap": "error",
                "creepage": "error", "diff_pair_gap_out_of_range": "error",
                "diff_pair_uncoupled_length_too_long": "error", "drill_out_of_range": "error",
                "duplicate_footprints": "warning", "extra_footprint": "warning", "footprint": "error",
                "footprint_filters_mismatch": "ignore", "footprint_symbol_mismatch": "warning",
                "footprint_type_mismatch": "ignore", "hole_clearance": "ignore", "hole_to_hole": "warning",
                "holes_co_located": "warning", "invalid_outline": "error", "isolated_copper": "warning",
                "item_on_disabled_layer": "error", "items_not_allowed": "error", "length_out_of_range": "error",
                "lib_footprint_issues": "warning", "lib_footprint_mismatch": "warning",
                "malformed_courtyard": "error", "microvia_drill_out_of_range": "error",
                "mirrored_text_on_front_layer": "warning", "missing_courtyard": "ignore",
                "missing_footprint": "warning", "net_conflict": "warning", "nonmirrored_text_on_back_layer": "warning",
                "npth_inside_courtyard": "ignore", "padstack": "warning", "pth_inside_courtyard": "ignore",
                "shorting_items": "error", "silk_edge_clearance": "warning", "silk_over_copper": "warning",
                "silk_overlap": "warning", "skew_out_of_range": "error", "solder_mask_bridge": "error",
                "starved_thermal": "error", "text_height": "warning", "text_on_edge_cuts": "error",
                "text_thickness": "warning", "through_hole_pad_without_hole": "error",
                "too_many_vias": "error", "track_angle": "error", "track_dangling": "warning",
                "track_segment_length": "error", "track_width": "error", "tracks_crossing": "error",
                "unconnected_items": "error", "unresolved_variable": "error", "via_dangling": "warning",
                "zones_intersect": "error"},
            "rules": {"max_error": 0.005, "min_clearance": 0.1, "min_connection": 0.0,
                      "min_copper_edge_clearance": 0.3, "min_groove_width": 0.0, "min_hole_clearance": 0.2,
                      "min_hole_to_hole": 0.2, "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1,
                      "min_resolved_spokes": 2, "min_silk_clearance": 0.0, "min_text_height": 0.8,
                      "min_text_thickness": 0.08, "min_through_hole_diameter": 0.2, "min_track_width": 0.1,
                      "min_via_annular_width": 0.1, "min_via_diameter": 0.45,
                      "solder_mask_to_copper_clearance": 0.0, "use_height_for_length_calcs": True},
            "track_widths": [], "via_dimensions": [], "zones_allow_external_fillets": False},
        "ipc2581": {"dist": "", "distpn": "", "internal_id": "", "mfg": "", "mpn": ""},
        "layer_pairs": [], "layer_presets": [], "viewports": []},
    "boards": [], "cvpcb": {"equivalence_files": []},
    "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
    "meta": {"filename": BOARD + ".kicad_pro", "version": 3},
    "net_settings": {"classes": [
        {"bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
         "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
         "name": "Default", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647,
         "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.2, "via_diameter": 0.6,
         "via_drill": 0.3, "wire_width": 6}], "meta": {"version": 4},
        "net_colors": None, "netclass_assignments": None, "netclass_patterns": []},
    "pcbnew": {"last_paths": {"gencad": "", "idf": "", "netlist": "", "plot": "", "pos_files": "",
                              "specctra_dsn": "", "step": "", "svg": "", "vrml": ""},
               "page_layout_descr_file": ""},
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}, "sheets": [], "text_variables": {}}
json.dump(pro, open(os.path.join(DIR, BOARD + ".kicad_pro"), "w", encoding="utf-8"), indent=1)

fpl = ('(fp_lib_table\n\t(version 7)\n'
       '\t(lib (name "Slab")(type "KiCad")(uri "./lib/Slab.pretty")(options "")(descr "Slab-eigene Footprints"))\n'
       '\t(lib (name "KiCad") (type "Table") (uri "<HOME>/AppData/Local/Programs/KiCad/10.0/share/kicad/template/fp-lib-table") (options "") (descr "KiCad Standard-Bibliotheken"))\n'
       ')\n')
open(os.path.join(DIR, "fp-lib-table"), "w", encoding="utf-8").write(fpl)
print("FERTIG:", BOARD)
