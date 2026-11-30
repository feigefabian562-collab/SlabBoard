# -*- coding: utf-8 -*-
"""Prueft die Netzklassen-Zuordnung ALLER Netze (nicht nur der gerouteten)."""
import pcbnew, json, os, re
from collections import Counter, defaultdict

ROOT = r"."
b = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))
pro = json.load(open(os.path.join(ROOT, "SlabBoard.kicad_pro"), encoding="utf-8"))
pats = pro["net_settings"].get("netclass_patterns", [])

nets = set()
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname():
            nets.add(p.GetNetname())

def cls_of(net):
    for p in pats:
        pat = p.get("pattern", "")
        # KiCad nutzt GLOB-Muster (*, ?), nicht Regex
        rx = "^" + re.escape(pat).replace(r"\*", ".*").replace(r"\?", ".") + "$"
        try:
            if re.match(rx, net):
                return p.get("netclass") or "Default"
        except re.error:
            if pat == net:
                return p.get("netclass") or "Default"
    return "Default"

by_cls = defaultdict(list)
for n in sorted(nets):
    by_cls[cls_of(n)].append(n)

print("Netze gesamt:", len(nets))
for c in sorted(by_cls, key=lambda x: str(x)):
    print("  %-9s %3d Netze  %s" % (c, len(by_cls[c]), ", ".join(by_cls[c][:5])))

# Stichproben: sind die HS-Netze richtig?
checks = [
    ("PCIE_TXP16", "PCIe"), ("PCIE_RXN27", "PCIe"), ("MAA_DATA0", "DDR5"),
    ("MAA_CA5", "DDR5"), ("HDMI_D0_P", "HDMI"), ("HDMI_CLK_N", "HDMI"),
    ("USBC1_RX1P__USB1_RXP__DP2_TXP3", "USB"), ("C1_TX1N", "USB"),
    ("+5V", "Power"), ("VSYS", "Power"), ("GND", "Default"),
]
print("\nStichproben:")
bad = 0
for net, want in checks:
    got = cls_of(net) if net in nets else "(nicht vorhanden)"
    ok = got == want
    if not ok:
        bad += 1
    print("  %-34s soll %-8s ist %-8s %s" % (net, want, got, "OK" if ok else "ABWEICHUNG"))
print("\nAbweichungen bei Stichproben:", bad)
