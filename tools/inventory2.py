# Vollstaendige Liste der KiCad-Footprints (nur Namen) plus Pads ausgewaehlter Footprints. Nur lesen.
# Ergebnis: out/inventory2_<ver>.json
import os, re, json
ROOT = r"."
VER = os.environ.get("SLAB_KICAD_VER", "10.0")
FP = None
for base in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", VER), os.path.join(r"C:\Program Files\KiCad", VER)):
    p = os.path.join(base, "share", "kicad", "footprints")
    if os.path.isdir(p): FP = p; break
DETAIL = re.compile(r"^(TE_M\.2|USB_C_Receptacle_Amphenol_12401610E4|USB3_A_Receptacle_Wuerth|HDMI_A_Molex_208658|Jack_3\.5mm_CUI_SJ-3524-SMT"
                    r"|SW_SPST_EVQP7A|SW_SPST_PTS810|FanPinHeader_1x04|JST_SH_BM02B|Molex_Micro-Fit_3\.0_43045-06|Molex_Nano-Fit"
                    r"|Molex_Pico-Lock|Crystal_SMD_3225-4Pin|Crystal_SMD_2012-2Pin)")
names, det = [], {}
for lib in sorted(os.listdir(FP)):
    if not lib.endswith(".pretty"): continue
    for f in sorted(os.listdir(os.path.join(FP, lib))):
        if not f.endswith(".kicad_mod"): continue
        n = f[:-10]; names.append(lib[:-7] + ":" + n)
        if DETAIL.search(n):
            t = open(os.path.join(FP, lib, f), encoding="utf-8").read()
            pads = re.findall(r'\(pad\s+"([^"]*)"\s+(\w+)\s+(\w+)\s*\(at\s+([-\d.]+)\s+([-\d.]+)', t)
            det[lib[:-7] + ":" + n] = {"pads": [[a, b, c, float(x), float(y)] for a, b, c, x, y in pads],
                                         "model": re.findall(r'\(model\s+"?([^"\s)]+)', t)[:1],
                                         "crtyd": re.findall(r'\(layer\s+"F\.CrtYd"\)', t) != []}
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
json.dump({"ver": VER, "fp": FP, "names": names, "detail": det}, open(os.path.join(ROOT, "out", f"inventory2_{VER}.json"), "w", encoding="utf-8"))
print("ok", len(names), len(det))
