# Slab V13 – Ausgangslage der Hauptplatine: DRC (KiCad 10) mit Zusammenfassung der offenen Verbindungen nach Netzgruppen.
# exec(open(r".\tools\v13_baseline.py", encoding="utf-8").read())
import os, json, subprocess, re, collections
SB = r"."; CLI10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
OUT = os.path.join(SB, "out", "v13"); os.makedirs(OUT, exist_ok=True)
j = os.path.join(OUT, "drc_hauptplatine.json")
q = subprocess.run([CLI10, "pcb", "drc", "--format", "json", "--severity-all", "-o", j, os.path.join(SB, "SlabBoard.kicad_pcb")],
                   capture_output=True, text=True, timeout=1800, creationflags=0x08000000)
d = json.load(open(j, encoding="utf-8"))
groups = collections.Counter(); nets = collections.Counter()
for u in d.get("unconnected_items", []):
    for it in u.get("items", [])[:1]:
        m = re.search(r"\[([^\]]+)\]", it.get("description", ""))
        n = m.group(1) if m else "?"; nets[n] += 1
        g = re.sub(r"[_\d]+$", "", n.split("_")[0]) if n else "?"
        groups[g] += 1
types = collections.Counter(v["type"] for v in d.get("violations", []))
res = {"rc": q.returncode, "verletzungen": len(d.get("violations", [])), "typen": dict(types), "offen": len(d.get("unconnected_items", [])),
       "gruppen": groups.most_common(40), "netze_top": nets.most_common(60)}
json.dump(res, open(os.path.join(OUT, "baseline.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("Baseline:", res["verletzungen"], "Verletzungen,", res["offen"], "offen;", res["gruppen"][:12])
