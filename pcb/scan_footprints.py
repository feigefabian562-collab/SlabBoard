"""K2: Search KiCad footprint libraries for connector/module footprints.
Writes clean report to lib/footprint_review.md.
"""
import os
import re

KICAD_FP = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
OUT = "lib/footprint_review.md"

# (group, required-substrings, excluded-substrings)
GROUPS = [
    ("SO-DIMM (DDR5)", ["sodimm", "ddr5", "ddr5_", "dimmd5", "ddr5dim"], ["mounting"]),
    ("M.2 M-Key", ["m.2_m", "m2_m", "m.2 2280-m", "m.2_2280-xx-m", "m.2_2242-xx-m", "m.2_2230-xx-m", "m.2_22110-xx-m", "m.2_2260-xx-m", "m.2_3042-xx-m", "m.2_3030-xx-m", "te_m.2_m"], ["mounting", "fuse"]),
    ("M.2 E-Key", ["m.2_e", "m2_e", "m.2_2230-xx-e", "m.2_3030-xx-e", "te_m.2_e"], ["mounting", "fuse"]),
    ("USB-C", ["usb_c", "usb-c", "type_c", "typec"], ["mounting"]),
    ("HDMI", ["hdmi"], []),
    ("OCuLink", ["oculink", "ocu_link", "slimline"], []),
]

def scan():
    results = {}
    for root, _, files in os.walk(KICAD_FP):
        for f in files:
            if not f.endswith(".kicad_mod"):
                continue
            path = os.path.join(root, f)
            lib = os.path.basename(root).replace(".pretty", "")
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            m = re.search(r'\(module\s+(\S+)', text, re.M)
            name = m.group(1) if m else f[:-len(".kicad_mod")]
            low = name.lower()
            for group, req, exc in GROUPS:
                if any(e in low for e in exc):
                    continue
                if any(r in low for r in req):
                    results.setdefault(group, []).append((name, lib, path))
    return results

def pad_dims(path):
    sizes = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            for m in re.finditer(r'\(size\s+([\d.]+)\s+([\d.]+)\)', line):
                sizes.append((float(m.group(1)), float(m.group(2))))
    return sizes

def board_dims(path):
    """Extract footprint bounding box from fp_text or edge cuts (rough)."""
    xs, ys = [], []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            for m in re.finditer(r'\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\)', line):
                xs.append(float(m.group(1)))
                ys.append(float(m.group(2)))
    if not xs:
        return None, None
    return max(xs) - min(xs), max(ys) - min(ys)

def main():
    res = scan()
    lines = ["# K2 – Footprint-Prüfung (KiCad-Standardbibliothek 10.0.8)", ""]
    for group, req, exc in GROUPS:
        entries = res.get(group, [])
        lines.append(f"## {group}")
        if not entries:
            lines.append("- **Kein Footprint in der Standardbibliothek gefunden.**")
            lines.append("- Gesamte Bauteil-Maße (Länge/Breite, Pitch, Pad-Größe): **unbekannt** (nicht in KiCad-Standardbibliothek)")
        else:
            for name, lib, path in sorted(entries, key=lambda x: x[0]):
                dims = pad_dims(path)
                bw, bh = board_dims(path)
                lines.append(f"- `{name}` (Library `{lib}`)")
                if dims:
                    mx = max(d[0] for d in dims)
                    my = max(d[1] for d in dims)
                    lines.append(f"  - Pad-Count: {len(dims)}, max Pad-Größe (Textscan, unverifiziert): {mx:.3f} × {my:.3f} mm")
                else:
                    lines.append("  - Pad-Größen: **unbekannt**")
                if bw is not None:
                    lines.append(f"  - Footprint-Umfang (Textscan, unverifiziert): {bw:.3f} × {bh:.3f} mm")
                else:
                    lines.append("  - Footprint-Umfang: **unbekannt**")
        lines.append("")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("written", OUT)

if __name__ == "__main__":
    main()