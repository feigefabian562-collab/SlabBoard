# Courtyard-Groesse aller USB-A- und 3,5-mm-Klinken-Footprints (KiCad 10), nur lesen.
import os, re, json
FP = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "share", "kicad", "footprints")
out = []
for lib in ("Connector_USB.pretty", "Connector_Audio.pretty"):
    for f in sorted(os.listdir(os.path.join(FP, lib))):
        n = f[:-10]
        if not re.search(r"USB3_A|USB_A_|Jack_3\.5mm", n): continue
        t = open(os.path.join(FP, lib, f), encoding="utf-8").read()
        xs, ys = [], []
        for m in re.finditer(r'\(fp_(?:line|rect)\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)(?:(?!\(fp_).)*?\(layer\s+"F\.CrtYd"\)', t, re.S):
            a, b, c, d = map(float, m.groups()); xs += [a, c]; ys += [b, d]
        smd = len(re.findall(r'\(pad\s+"[^"]*"\s+smd', t)); tht = len(re.findall(r'\(pad\s+"[^"]*"\s+thru_hole', t))
        if xs: out.append([lib[:-7] + ":" + n, round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), smd, tht])
json.dump(out, open(r".\out\fp_depth.json", "w"))
print("ok", len(out))
