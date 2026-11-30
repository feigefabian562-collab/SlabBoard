# Startet die OCuLink-Korrektur der Hauptplatine mit dem Python von KiCad 10 und prüft danach Original und V13-Stand (DRC).
# exec(open(r".\tools\v13_hauptplatine_start.py", encoding="utf-8").read())
import os, json, subprocess, time
SB = r"."
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin"
PY10, CLI = os.path.join(K10, "python.exe"), os.path.join(K10, "kicad-cli.exe")
OUT = os.path.join(SB, "out", "v13")
os.makedirs(OUT, exist_ok=True)
r = {"start": time.strftime("%H:%M:%S")}
q = subprocess.run([PY10, os.path.join(SB, "tools", "v13_hauptplatine_oculink.py")], capture_output=True, text=True, timeout=900, creationflags=0x08000000)
r["skript"] = (q.returncode, (q.stdout + q.stderr)[-2500:])
for name, p in (("v13", os.path.join(SB, "pcb", "SlabBoard_v13.kicad_pcb")),):
    j = os.path.join(OUT, "drc_hauptplatine_%s.json" % name)
    q = subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "-o", j, p], capture_output=True, text=True, timeout=1800, creationflags=0x08000000)
    try:
        d = json.load(open(j, encoding="utf-8"))
        t = {}
        for v in d.get("violations", []):
            k = v["severity"] + "/" + v["type"]
            t[k] = t.get(k, 0) + 1
        groups = {}
        for u in d.get("unconnected_items", []):
            for it in u.get("items", [])[:1]:
                desc = it.get("description", "")
                key = desc.split("[")[1].split("]")[0] if "[" in desc else "?"
                g = key.split("_")[0] if "_" in key else key
                groups[g] = groups.get(g, 0) + 1
        r[name] = {"violations": len(d.get("violations", [])), "unconnected": len(d.get("unconnected_items", [])), "types": t,
                   "unconnected_groups": dict(sorted(groups.items(), key=lambda x: -x[1])[:20]),
                   "beispiele": [(v["type"], [i.get("description", "")[:80] for i in v["items"][:2]]) for v in d.get("violations", [])[:12]]}
    except Exception as e:
        r[name] = {"fehler": repr(e), "log": (q.stdout + q.stderr)[-800:]}
r["ende"] = time.strftime("%H:%M:%S")
json.dump(r, open(os.path.join(OUT, "hauptplatine_v13_pruefung.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("Hauptplatine V13:", {k: (v.get("violations"), v.get("unconnected")) for k, v in r.items() if isinstance(v, dict)})
