# Inventar der KiCad-Footprint-Bibliothek fuer den Slab-Aufbau (nur lesen). Ergebnis: out/inventory_<ver>.json
import os, re, json, sys, glob
ROOT = r"."
def find_share(ver):
    for base in [os.path.join(os.environ.get("LOCALAPPDATA",""), "Programs", "KiCad", ver), os.path.join(r"C:\Program Files\KiCad", ver)]:
        p = os.path.join(base, "share", "kicad", "footprints")
        if os.path.isdir(p): return base, p
    return None, None
VER = os.environ.get("SLAB_KICAD_VER", "9.0")
base, FP = find_share(VER)
PAT = {
 "usbc": r"^USB_C_Receptacle", "usba": r"^USB3?_A|USB_A_", "hdmi": r"^HDMI", "m2": r"M\.2|NGFF",
 "sodimm": r"SODIMM|SO-DIMM|DDR", "jack": r"^Jack_3\.5mm", "sw": r"^SW_(SPST|Push).*(EVQ|KMR|PTS|TL3|SKR|Panasonic|Alps|CK_)",
 "qfn": r"^(V|W)?QFN-(40|48|56|76)-", "ti": r"^Texas_.*(RPH|RNQ|RHA|RGZ|RSM|RTV)", "inf": r"^Infineon_P",
 "ind": r"^L_(Coilcraft_XAL7070|Coilcraft_XAL60|Bourns_SRP7028|Vishay_IHLP-2525|Wuerth_WE-XHMI_7070|TDK_SPM7054)",
 "xtal": r"^Crystal_SMD_(3225|2012|2016)-", "flash": r"^(SOIC-8_5\.(23|3)x|WSON-8-1EP_6x5|USON-8|Winbond_USON)",
 "fan": r"^(Molex_PicoBlade_53398-0471|Molex_PicoBlade_53261-0471|JST_SH_SM04B|JST_SH_BM04B|FanPinHeader)",
 "rtc": r"^(JST_SH_SM02B|JST_SH_BM02B|BatteryHolder_.*CR(1220|2032))", "pass": r"^(C_0201_0603Metric|C_0402_1005Metric|R_0402_1005Metric|C_0805_2012Metric|CP_Elec_6.3x5.9|C_1206_3216Metric)$",
 "hole": r"^MountingHole_(2\.2mm_M2|3\.2mm_M3)(_Pad)?(_Via)?$", "rj45": r"^RJ45", "tp": r"^TestPoint_Pad_D1\.0mm$",
}
res = {"ver": VER, "base": base, "fp": FP, "match": {k: [] for k in PAT}}
if FP:
    for lib in sorted(os.listdir(FP)):
        if not lib.endswith(".pretty"): continue
        for f in sorted(os.listdir(os.path.join(FP, lib))):
            if not f.endswith(".kicad_mod"): continue
            n = f[:-10]
            for k, p in PAT.items():
                if re.search(p, n): res["match"][k].append(lib[:-7] + ":" + n)
    # Pad-Namen fuer wichtige Kandidaten
    det = {}
    for k in ("usbc", "m2", "sodimm"):
        for full in res["match"][k][:80]:
            lib, n = full.split(":", 1)
            t = open(os.path.join(FP, lib + ".pretty", n + ".kicad_mod"), encoding="utf-8").read()
            pads = re.findall(r'\(pad\s+"([^"]*)"', t)
            m3 = re.findall(r'\(model\s+"([^"]+)"', t)
            det[full] = {"npad": len(pads), "pads": sorted(set(pads))[:120], "model": m3[:1]}
    res["detail"] = det
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
json.dump(res, open(os.path.join(ROOT, "out", f"inventory_{VER}.json"), "w", encoding="utf-8"), indent=1)
print("Inventar", VER, {k: len(v) for k, v in res["match"].items()})
