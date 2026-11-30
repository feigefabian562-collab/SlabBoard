# -*- coding: utf-8 -*-
"""Prueft, ob die gerouteten Hochgeschwindigkeitsnetze die Netclass-Breiten einhalten.
Netzklassen (SlabBoard.kicad_pro): DDR5 0,198/0,15, PCIe 0,215/0,20, USB 0,195/0,20,
HDMI 0,160/0,20, Diff_100 0,146/0,160, Power 0,4, Default 0,2.
"""
import pcbnew, json, os, re

ROOT = r"."
b = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))
pro = json.load(open(os.path.join(ROOT, "SlabBoard.kicad_pro"), encoding="utf-8"))
ns = pro.get("net_settings", {})
classes = {c["name"]: c for c in ns.get("classes", [])}
patterns = ns.get("netclass_patterns", [])

# Zuordnung Netz -> Klasse ueber die Muster
def cls_of(net):
    for p in patterns:
        pat = p.get("pattern", "")
        # KiCad nutzt GLOB-Muster (*, ?), nicht Regex
        rx = "^" + re.escape(pat).replace(r"\*", ".*").replace(r"\?", ".") + "$"
        try:
            if re.match(rx, net):
                return p.get("netclass") or "Default"
        except re.error:
            if pat == net:
                return p.get("netclass")
    return "Default"

widths = {}
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    n = t.GetNetname()
    if not n or n == "GND":
        continue
    widths.setdefault(n, set()).add(round(t.GetWidth() / 1e6, 3))

bad = []
for net, ws in widths.items():
    c = cls_of(net)
    spec = classes.get(c, {})
    want = spec.get("track_width")
    if not want:
        continue
    want = round(float(want), 3)
    if want not in ws:
        # Stromnetze: Ist-Breiten duerfen (stromabhaengig) abweichen
        if c == "Power":
            continue
        bad.append((net, c, want, sorted(ws)))

print("Netze mit Leitungen:", len(widths))
print("Abweichungen von der Netclass-Breite:", len(bad))
for net, c, want, ws in bad[:15]:
    print("  %-42s Klasse %-10s Soll %.3f Ist %s" % (net, c, want, ws))
