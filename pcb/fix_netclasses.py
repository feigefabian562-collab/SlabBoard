# -*- coding: utf-8 -*-
"""Repariert die Netzklassen-Muster: die 22 R15-Muster hatten netclass=None.
Setzt die Klasse anhand des Musternamens und dedupliziert."""
import json, io

P = r".\SlabBoard.kicad_pro"
d = json.load(open(P, encoding="utf-8"))
ns = d["net_settings"]
pats = ns.get("netclass_patterns", [])

def want_class(pat):
    p = pat.upper().replace("\\", "")
    if p.startswith(("MAA_", "MAB_", "MBA_", "MBB_")):
        return "DDR5"
    if p.startswith(("PCIE_", "M2A_", "M2B_", "WL_PET")):
        return "PCIe"
    if p.startswith(("USBC", "USB4", "USB_", "C2_")):
        return "USB"
    if p.startswith(("HDMI", "TDP")):
        return "HDMI"
    if p.startswith(("VDD", "+3V3", "+5V", "VBUS", "VSYS", "BAT_")):
        return "Power"
    return None

fixed = 0
for p in pats:
    if not p.get("netclass"):
        c = want_class(p.get("pattern", ""))
        if c:
            p["netclass"] = c
            fixed += 1

# Duplikate entfernen (gleiches Muster)
seen = set()
uniq = []
for p in pats:
    key = p.get("pattern")
    if key in seen:
        continue
    seen.add(key)
    uniq.append(p)
ns["netclass_patterns"] = uniq

io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(d, indent=2, ensure_ascii=False))
print("reparierte Muster:", fixed, "| Muster gesamt:", len(uniq))
for p in uniq:
    print("  %-30s -> %s" % (p.get("pattern"), p.get("netclass")))
