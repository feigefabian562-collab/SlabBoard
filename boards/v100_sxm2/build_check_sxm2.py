# SlabBoard V17 – SXM2-Platinen pruefen + 6L-Fab-Daten + schwarze 3D-Renders exportieren
# DRC immer mit --refill-zones --severity-all --format json.
import os, json, glob, shutil, subprocess, time, traceback

BASE = os.path.dirname(os.path.abspath(__file__))
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
NOWIN = 0x08000000

def run(args, timeout=1800):
    try:
        q = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-1200:]
    except Exception as e:
        return -1, repr(e)

res = {"start": time.strftime("%H:%M:%S"), "boards": {}}
boards = sorted(glob.glob(os.path.join(BASE, "*", "*.kicad_pcb")))
for p in boards:
    name = os.path.splitext(os.path.basename(p))[0]
    d = os.path.dirname(p)
    r = {}
    try:
        fab = os.path.join(d, "fab")
        os.makedirs(fab, exist_ok=True)
        j = os.path.join(d, "drc.json")
        r["drc_rc"] = run(["pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "-o", j, p])[0]
        try:
            dd = json.load(open(j, encoding="utf-8"))
            types = {}
            for v in dd.get("violations", []):
                k = v["severity"] + "/" + v["type"]
                types[k] = types.get(k, 0) + 1
            r["drc"] = {"violations": len(dd.get("violations", [])),
                        "unconnected": len(dd.get("unconnected_items", [])),
                        "schematic_parity": len(dd.get("schematic_parity", [])),
                        "types": types,
                        "beispiele": [(v["type"], v["items"][0].get("description", "")[:90])
                                     for v in dd.get("violations", [])[:8]]}
        except Exception as e:
            r["drc"] = {"fehler": repr(e)}
        lay = "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
        r["gerber"] = run(["pcb", "export", "gerbers", "--layers", lay, "-o", fab + os.sep, p])[0]
        r["drill"] = run(["pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
                          "--generate-map", "--map-format", "pdf", "-o", fab + os.sep, p])[0]
        r["pos"] = run(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
                        "-o", os.path.join(fab, name + "_pos.csv"), p])[0]
        r["ipc356"] = run(["pcb", "export", "ipcd356", "-o", os.path.join(fab, name + ".ipc"), p])[0]
        for side, rot in (("top", "-30,0,25"), ("bottom", "30,0,-25")):
            r["render_" + side] = run(["pcb", "render", "--side", side, "--quality", "high",
                                       "--use-board-stackup-colors", "--rotate", rot,
                                       "--perspective", "--zoom", "0.88", "--width", "1600", "--height", "1000",
                                       "-o", os.path.join(d, name + "_" + side + ".png"), p])[0]
        r["render_flat"] = run(["pcb", "render", "--side", "top", "--quality", "high",
                                "--use-board-stackup-colors", "--zoom", "0.95",
                                "--width", "1600", "--height", "1000",
                                "-o", os.path.join(d, name + "_oben_flach.png"), p])[0]
        z = os.path.join(d, name + "_fertigung")
        shutil.make_archive(z, "zip", fab)
    except Exception:
        r["exception"] = traceback.format_exc()[-1200:]
    res["boards"][name] = r
res["ende"] = time.strftime("%H:%M:%S")
out = os.path.join(BASE, "pruefung.json")
json.dump(res, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("SXM2-Pruefung fertig:", {k: (v.get("drc", {}).get("violations"), v.get("drc", {}).get("unconnected"))
                                for k, v in res["boards"].items()})
