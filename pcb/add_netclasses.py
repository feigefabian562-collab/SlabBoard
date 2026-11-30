# -*- coding: utf-8 -*-
"""K1 – Netzklassen mit berechneten Impedanz-Breiten in SlabBoard.kicad_pro eintragen."""
import json, os, shutil

ROOT = r"."
PRO = os.path.join(ROOT, "SlabBoard.kicad_pro")

data = json.load(open(PRO, encoding="utf-8"))
ns = data["net_settings"]

def cls(name, track, diff_w, diff_gap, clearance=0.15, via_d=0.6, via_drill=0.3):
    return {
        "bus_width": 12,
        "clearance": clearance,
        "diff_pair_gap": diff_gap,
        "diff_pair_via_gap": 0.25,
        "diff_pair_width": diff_w,
        "line_style": 0,
        "microvia_diameter": 0.3,
        "microvia_drill": 0.1,
        "name": name,
        "pcb_color": "rgba(0, 0, 0, 0.000)",
        "priority": 2147483647,
        "schematic_color": "rgba(0, 0, 0, 0.000)",
        "track_width": track,
        "tuning_profile": "",
        "via_diameter": via_d,
        "via_drill": via_drill,
        "wire_width": 6,
    }

names = {c["name"] for c in ns["classes"]}
add = [
    cls("DDR5", 0.2, 0.198, 0.15, clearance=0.15),
    cls("PCIe", 0.2, 0.215, 0.20, clearance=0.15),
    cls("USB", 0.2, 0.195, 0.20, clearance=0.15),
    cls("HDMI", 0.2, 0.160, 0.20, clearance=0.15),
    cls("Power", 0.4, 0.4, 0.25, clearance=0.2),
    cls("Diff_100", 0.2, 0.160, 0.20, clearance=0.15),
]
for c in add:
    if c["name"] not in names:
        ns["classes"].append(c)

patterns = ns["netclass_patterns"]
existing = {(p["name"], p["pattern"]) for p in patterns}
want = [
    ("DDR5", "MAA_*"), ("DDR5", "MAB_*"), ("DDR5", "MBA_*"), ("DDR5", "MBB_*"),
    ("PCIe", "PCIE_*"), ("PCIe", "M2A_*"), ("PCIe", "M2B_*"), ("PCIe", "WL_PET*"),
    ("USB", "USBC*"), ("USB", "USB4_DP"), ("USB", "USB4_DN"), ("USB", "USB_*"),
    ("HDMI", "HDMI*"), ("HDMI", "TDP*"),
    ("Power", "VDDCR*"), ("Power", "VDD*"), ("Power", "+3V3"), ("Power", "+5V*"),
    ("Power", "VBUS*"), ("Power", "VSYS"), ("Power", "BAT_*"),
    ("Diff_100", "C2_*"),
]
for name, pat in want:
    if (name, pat) not in existing:
        patterns.append({"name": name, "pattern": pat})

shutil.copyfile(PRO, PRO + ".bak")
json.dump(data, open(PRO, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
open(PRO, "a", encoding="utf-8").write("\n")
print("Netzklassen:", [c["name"] for c in ns["classes"]])
print("Muster:", len(patterns))
