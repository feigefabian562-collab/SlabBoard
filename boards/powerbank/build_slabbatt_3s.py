# SlabBoard – SlabBatt_3S: interne Batterie-Modul-Platine (3S1P Li-Ion, ~17 Wh Ziel)
# Traeger fuer 3 Pouch-Zellen + kaeufliches 3S-PCM + Sicherung + NTC + Ausgang (Molex Pico-Lock, wie J19).
# Aufruf: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe build_slabbatt_3s.py
# Muster: boards/v100/build_slabgpu_v100.py + build_check.py (v100_common). Nur neue Dateien unter boards/powerbank/**.
import os, sys, json, math, shutil, subprocess, time, traceback
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
sys.path.insert(0, r".\boards\v100")
import pcbnew
from v100_common import Builder, SB

K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
FPDIR = os.path.join(K10, "share", "kicad", "footprints")
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
NOWIN = 0x08000000

BOARD = "SlabBatt_3S"
DIR = os.path.join(SB, "boards", "powerbank", BOARD)
os.makedirs(DIR, exist_ok=True)
os.makedirs(os.path.join(DIR, "fab"), exist_ok=True)

ST = {"start": time.strftime("%H:%M:%S"), "warn": []}
def warn(m):
    ST["warn"].append(m)
    print("WARNUNG:", m)

# ---------- Aufbau ----------
B = Builder(BOARD, 68, 50)
B.outline_rect(-34, -25, 34, 25)

def place(ref, lib, fpname, x, y, rot=0.0, value=None):
    fp = B.place(ref, FPDIR + r"\{}".format(lib), fpname, x, y, rot, value)
    try:
        fp.Reference().SetVisible(False)   # Projekt-Stil: Referenzen nur auf Fab
    except Exception:
        pass
    return fp

def padpos(fp, name):
    """Pad-Position(en) in mm. KiCad-10-pcbnew: PAD.GetPosition() liefert Board-Koordinaten (absolut)."""
    out = []
    for p in fp.Pads():
        if p.GetPadName() == name:
            out.append((round(p.GetPosition().x / 1e6, 3), round(p.GetPosition().y / 1e6, 3)))
    return out

def setnets(fp, mapping):
    for pn, n in mapping.items():
        hits = [p for p in fp.Pads() if p.GetPadName() == pn]
        for p in hits:
            p.SetNetCode(B.nc(n))
        if not hits:
            warn("Pad %s fehlt in %s" % (pn, fp.GetReference()))

# 4 x M3
for i, (hx, hy) in enumerate([(30, 20.5), (-30, 20.5), (-30, -20.5), (30, -20.5)], 1):
    place("H%d" % i, "MountingHole.pretty", "MountingHole_3.2mm_M3", hx, hy)

# J1 Ausgang (Gegenstueck zum alten J19): Pico-Lock 205338-0006, Kabel nach rechts
# Hinweis: SetOrientationDegrees(90) dreht in KiCad 10 hier im Uhrzeigersinn -> Pins bei x = 25,64.
j1 = place("J1", "Connector_Molex.pretty", "Molex_Pico-Lock_205338-0006_1x06-1MP_P2.00mm_Horizontal",
           29, -7.5, 90, "Pico-Lock 205338-0006")
setnets(j1, {"1": "BAT_P", "2": "BAT_P", "3": "BAT_NTC", "4": "BAT_ID",
             "5": "BAT_N", "6": "BAT_N", "MP": "BAT_N"})
p1 = padpos(j1, "1")[0]; p2 = padpos(j1, "2")[0]; p3 = padpos(j1, "3")[0]
p4 = padpos(j1, "4")[0]
print("J1 Pins 1-4:", p1, p2, p3, p4)

# J2 Balance (JST-XH 4-pol, B- B1 B2 B+)
j2 = place("J2", "Connector_JST.pretty", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
           -15, -18, 0, "JST XH B4B Balance")
setnets(j2, {"1": "B-", "2": "B1", "3": "B2", "4": "B+"})

# J3 PCM-Anschluss (6-pol Stiftleiste, rot 180 -> Pin 1 oben, Litzen zum PCM-Modul)
j3 = place("J3", "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x06_P2.54mm_Vertical",
           0, 14, 180, "PCM 3S (B- B1 B2 B+ P- P+)")
setnets(j3, {"1": "B-", "2": "B1", "3": "B2", "4": "B+", "5": "BAT_N", "6": "P+"})

# F1 Sicherung 5 A (zwischen PCM-P+ und Ausgang)
f1 = place("F1", "Fuse.pretty", "Fuse_1206_3216Metric", 21, -12, 0, "5A SF-1206F500-2")
setnets(f1, {"1": "BAT_P", "2": "P+"})
fa = padpos(f1, "1")[0]; fb = padpos(f1, "2")[0]
print("F1 Pads:", fa, fb)

# Zell-Tabs B- / B1 / B2 / B+ (THT-Loetpads fuer Nickel-Laschen, 3-mm-Raster)
for ref, (x, netn, val) in {"TB1": (-15, "B-", "Zelle B-"), "TB2": (-12, "B1", "B1 (Z1+/Z2-)"),
                            "TB3": (-9, "B2", "B2 (Z2+/Z3-)"), "TB4": (-6, "B+", "Zelle B+")}.items():
    fp = place(ref, "TestPoint.pretty", "TestPoint_THTPad_D2.0mm_Drill1.0mm", x, -8, 0, val)
    setnets(fp, {"1": netn})

# NTC-Pads (Pack-NTC 10k wird angeloetet)
th1 = place("TH1", "TestPoint.pretty", "TestPoint_THTPad_D1.5mm_Drill0.7mm", 20, -16, 0, "NTC 10k B3435")
th2 = place("TH2", "TestPoint.pretty", "TestPoint_THTPad_D1.5mm_Drill0.7mm", 18, -19, 0, "NTC -> BAT_N")
setnets(th1, {"1": "BAT_NTC"})
setnets(th2, {"1": "BAT_N"})

# Testpunkte
tp1 = place("TP1", "TestPoint.pretty", "TestPoint_Pad_D1.5mm", 22.5, -1, 0, "BAT_P (nach Sicherung)")
tp2 = place("TP2", "TestPoint.pretty", "TestPoint_Pad_D1.5mm", 16, -16, 0, "BAT_N")
tp3 = place("TP3", "TestPoint.pretty", "TestPoint_THTPad_D1.5mm_Drill0.7mm", 24.5, -20.6, 0, "BAT_ID (optional)")
setnets(tp1, {"1": "BAT_P"})
setnets(tp2, {"1": "BAT_N"})
setnets(tp3, {"1": "BAT_ID"})

# ---------- Leiterbahnen ----------
# Zell-Taps -> J2 (Balance): senkrechte Faelle
B.track([(-15, -8), (-15, -18)], "B-", 1.0)
B.track([(-12, -8), (-12, -18), (-12.5, -18)], "B1", 0.3)
B.track([(-9, -8), (-9, -18), (-10, -18)], "B2", 0.3)
B.track([(-6, -8), (-6, -18), (-7.5, -18)], "B+", 1.0)
# Zell-Taps -> J3 (PCM): gestaffelte Horizontalen, keine Kreuzungen
B.track([(-15, -8), (-15, 12), (-8, 12), (-8, 14), (0, 14)], "B-", 1.0)
B.track([(-12, -8), (-12, 10.25), (0, 10.25), (0, 11.46)], "B1", 0.3)
B.track([(-9, -8), (-9, 8), (0, 8), (0, 8.92)], "B2", 0.3)
B.track([(-6, -8), (-6, 6), (1.5, 6), (1.5, 6.38), (0, 6.38)], "B+", 1.0)
# P+ (J3.6 -> F1.2): unter allem durch, an F1.1 vorbei von unten in F1.2
B.track([(0, 1.3), (0, -21), (fb[0], -21), (fb[0], fb[1])], "P+", 1.2)
# BAT_P (F1.1 -> J1.1/2): unter F1 durch, dann ueber die B-Seite hoch und oben in die Pins
B.track([(fa[0], fa[1]), (fa[0], -14), (21, -14)], "BAT_P", 1.2)          # F.Cu bis Via 1
B.via(21, -14, "BAT_P")
B.track([(21, -14), (21, p1[1] + 1.5)], "BAT_P", 1.2, pcbnew.B_Cu)         # B.Cu nach oben
B.via(21, p1[1] + 1.5, "BAT_P")
B.track([(21, p1[1] + 1.5), (p1[0], p1[1] + 1.5), (p1[0], p2[1])], "BAT_P", 1.2)  # F.Cu in Pins 1/2
# BAT_ID (J1.4 -> TP3): F-Stummel, dann B.Cu unten herum
B.track([(p4[0], p4[1]), (p4[0], -7.9), (15.5, -7.9)], "BAT_ID", 0.3)
B.via(15.5, -7.9, "BAT_ID")
B.track([(15.5, -7.9), (15.5, -20.6), (24.5, -20.6)], "BAT_ID", 0.3, pcbnew.B_Cu)
# BAT_NTC (J1.3 -> TH1): F-Stummel, dann B.Cu rechts herum
B.track([(p3[0], p3[1]), (29.5, p3[1])], "BAT_NTC", 0.3)
B.via(29.5, p3[1], "BAT_NTC")
B.track([(29.5, p3[1]), (29.5, -16), (20, -16)], "BAT_NTC", 0.3, pcbnew.B_Cu)

# ---------- Zonen (BAT_N beidseitig, Vollanschluss) ----------
B.zone([(-33.5, -24.5), (33.5, -24.5), (33.5, 24.5), (-33.5, 24.5)], "BAT_N", pcbnew.F_Cu, clearance=0.25)
B.zone([(-33.5, -24.5), (33.5, -24.5), (33.5, 24.5), (-33.5, 24.5)], "BAT_N", pcbnew.B_Cu, clearance=0.25)

# ---------- Siebdruck ----------
B.text("SlabBatt 3S1P", 0, 22.8, pcbnew.F_SilkS, size=1.4, thick=0.2)
B.text("Li-Ion 3S1P · 11,1 V · PCM + Sicherung 5 A", 0, 20.9, pcbnew.F_SilkS, size=0.9, thick=0.15)
B.text("PCM 3S (isoliert montieren)", 0, 17.5, pcbnew.F_SilkS, size=0.9, thick=0.15)
B.text("J3 = PCM", 3.5, -1.2, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("B-", -16.4, -5.4, pcbnew.F_SilkS, size=0.9, thick=0.15)
B.text("B1", -10.7, -5.4, pcbnew.F_SilkS, size=0.9, thick=0.15)
B.text("B2", -7.7, -5.4, pcbnew.F_SilkS, size=0.9, thick=0.15)
B.text("B+", -4.3, -5.4, pcbnew.F_SilkS, size=0.9, thick=0.15)
B.text("J2 = JST-XH 4P (Balance)", -20, -23, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("P+ 1/2", 22.0, -2.6, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("NTC", 23.6, -6.5, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("ID", 23.6, -9.3, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("P-", 24.6, -14, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("F1 5 A", 21, -9.6, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("NTC 10k", 16.5, -13.6, pcbnew.F_SilkS, size=0.8, thick=0.12)
B.text("ENTWURF Rev 1 - nicht bestellen", 5, -23.4, pcbnew.F_SilkS, size=0.8, thick=0.12)
# Rueckseite: Zell-Felder als Markierung (Z1 links, Z3 rechts, J1-Seite = oben)
for x, z in ((-22.5, "Z1"), (2.4, "Z2"), (22.5, "Z3")):
    B.text(z, x, 0, pcbnew.B_SilkS, size=1.2, thick=0.15, mirror=True)

# ---------- Speichern ----------
pcb_path = os.path.join(DIR, BOARD + ".kicad_pcb")
B.fill_and_save(pcb_path)

# ---------- Stackup: schwarze Lötstoppmaske, helle Silk, ENIG (wie Wurzel-Board) ----------
txt = open(pcb_path, encoding="utf-8").read()
stackup = ('\t\t(stackup\n'
           '\t(layer "F.SilkS"\n\t\t(type "Legend")\n\t\t(color "#f4f4f4")\n\t\t(material "Legend")\n\t)\n'
           '\t(layer "F.Mask"\n\t\t(type "Solder Mask")\n\t\t(color "#000000")\n\t\t(thickness 0.01)\n\t\t(material "Solder Mask")\n\t\t(epsilon_r 3.3)\n\t\t(loss_tangent 0)\n\t)\n'
           '\t(layer "F.Cu"\n\t\t(type "copper")\n\t\t(thickness 0.035)\n\t)\n'
           '\t(layer "dielectric 1"\n\t\t(type "core")\n\t\t(thickness 1.53)\n\t\t(material "FR4")\n\t\t(epsilon_r 4.1)\n\t\t(loss_tangent 0.02)\n\t)\n'
           '\t(layer "B.Cu"\n\t\t(type "copper")\n\t\t(thickness 0.035)\n\t)\n'
           '\t(layer "B.Mask"\n\t\t(type "Solder Mask")\n\t\t(color "#000000")\n\t\t(thickness 0.01)\n\t\t(material "Solder Mask")\n\t\t(epsilon_r 3.3)\n\t\t(loss_tangent 0)\n\t)\n'
           '\t(layer "B.SilkS"\n\t\t(type "Legend")\n\t\t(color "#f4f4f4")\n\t\t(material "Legend")\n\t)\n'
           '\t(copper_finish "ENIG")\n'
           '\t(dielectric_constraints no)\n'
           ')\n')
txt = txt.replace("(setup\n", "(setup\n" + stackup, 1)
open(pcb_path, "w", encoding="utf-8").write(txt)
print("Stackup (schwarz/ENIG) eingespielt")

# ---------- Projektdatei + fp-lib-table (Muster: v100) ----------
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

# ---------- DRC + Fab-Export + Render (Muster: v100/build_check.py) ----------
def run(args, timeout=1800):
    try:
        q = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-1200:]
    except Exception as e:
        return -1, repr(e)

res = {"start": time.strftime("%H:%M:%S"), "warnungen": ST["warn"], "boards": {}}
r = {}
drc_json = os.path.join(DIR, "drc.json")
r["drc_rc"] = run(["pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "-o", drc_json, pcb_path])[0]
try:
    dd = json.load(open(drc_json, encoding="utf-8"))
    types = {}
    for v in dd.get("violations", []):
        k = v["severity"] + "/" + v["type"]
        types[k] = types.get(k, 0) + 1
    r["drc"] = {"violations": len(dd.get("violations", [])),
                "unconnected": len(dd.get("unconnected_items", [])),
                "schematic_parity": len(dd.get("schematic_parity", [])),
                "types": types,
                "beispiele": [(v["type"], v["items"][0].get("description", "")[:110])
                             for v in dd.get("violations", [])[:12]]}
except Exception as e:
    r["drc"] = {"fehler": repr(e)}

fab = os.path.join(DIR, "fab")
lay = "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
r["gerber"] = run(["pcb", "export", "gerbers", "--layers", lay, "-o", fab + os.sep, pcb_path])[0]
r["drill"] = run(["pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
                  "--generate-map", "--map-format", "pdf", "-o", fab + os.sep, pcb_path])[0]
r["pos"] = run(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
                "-o", os.path.join(fab, BOARD + "_pos.csv"), pcb_path])[0]
r["ipc356"] = run(["pcb", "export", "ipcd356", "-o", os.path.join(fab, BOARD + ".ipc"), pcb_path])[0]
for side, rot in (("top", "-30,0,25"), ("bottom", "30,0,-25")):
    r["render_" + side] = run(["pcb", "render", "--side", side, "--quality", "high",
                               "--preset", "follow_pcb_editor", "--rotate", rot, "--perspective",
                               "--zoom", "0.85", "--width", "1600", "--height", "1000",
                               "--background", "opaque", "--use-board-stackup-colors",
                               "-o", os.path.join(DIR, BOARD + "_" + side + ".png"), pcb_path])[0]
r["render_flat"] = run(["pcb", "render", "--side", "top", "--quality", "high",
                        "--preset", "follow_pcb_editor", "--zoom", "0.95", "--width", "1600",
                        "--height", "1000", "--background", "opaque", "--use-board-stackup-colors",
                        "-o", os.path.join(DIR, BOARD + "_oben_flach.png"), pcb_path])[0]
z = os.path.join(DIR, BOARD + "_fertigung")
shutil.make_archive(z, "zip", fab)
res["boards"][BOARD] = r
res["ende"] = time.strftime("%H:%M:%S")
json.dump(res, open(os.path.join(SB, "boards", "powerbank", "pruefung.json"), "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print("FERTIG:", BOARD, "DRC:", r.get("drc", {}).get("violations"), "unverbunden:",
      r.get("drc", {}).get("unconnected"))
print(json.dumps(r.get("drc", {}).get("types", {}), indent=1, ensure_ascii=False))
for b in r.get("drc", {}).get("beispiele", []):
    print(" -", b[0], "|", b[1])
