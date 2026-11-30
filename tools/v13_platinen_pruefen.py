# Slab V13 – Platinen prüfen (KiCad-9-Skriptkonsole):
#   exec(open(r".\tools\v13_platinen_pruefen.py", encoding="utf-8").read())
# 1) Standard-Fußabdrücke aus der KiCad-9-Installation nach lib\kicad_std kopieren (nur lesen, nichts herunterladen)
# 2) Zonen füllen (KiCad-10-Python, sonst KiCad-9-pcbnew) und speichern
# 3) DRC, Gerber, Bohrdaten, Bestückungsliste, IPC-D-356, Bilder mit kicad-cli 10
import os, json, glob, shutil, subprocess, time, traceback
SB = r"."
K9 = r"<HOME>\AppData\Local\Programs\KiCad\9.0"
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
PY10 = os.path.join(K10, "bin", "python.exe")
OUT = os.path.join(SB, "out", "v13")
os.makedirs(OUT, exist_ok=True)
res = {"start": time.strftime("%H:%M:%S"), "boards": {}}
NOWIN = 0x08000000


def run(args, timeout=900, exe=None):
    try:
        q = subprocess.run([exe or CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-1500:]
    except Exception as e:
        return -1, repr(e)


# 1) Bibliotheken
src = os.path.join(K9, "share", "kicad", "footprints")
dst = os.path.join(SB, "lib", "kicad_std")
os.makedirs(dst, exist_ok=True)
libs = ["Connector_Video", "Connector_USB", "Connector_BarrelJack", "TerminalBlock_Phoenix", "Fuse", "Diode_SMD", "Package_TO_SOT_SMD",
        "Package_SO", "Connector_Dsub", "Connector_Amass", "Connector_Molex", "Inductor_SMD", "Capacitor_SMD", "Resistor_SMD", "Capacitor_THT",
        "Connector_PinHeader_2.54mm", "MountingHole", "TestPoint"]
copied = {}
for L in libs:
    s = os.path.join(src, L + ".pretty")
    if os.path.isdir(s):
        d = os.path.join(dst, L + ".pretty")
        if not os.path.isdir(d):
            shutil.copytree(s, d)
        copied[L] = len(os.listdir(d))
    else:
        copied[L] = "fehlt"
res["std_libs"] = copied
res["py10"] = os.path.exists(PY10)
res["cli10"] = os.path.exists(CLI)

# 2) + 3) Platinen
FILL = r'''
import sys, pcbnew
p = sys.argv[1]
b = pcbnew.LoadBoard(p)
f = pcbnew.ZONE_FILLER(b)
f.Fill(b.Zones())
pcbnew.SaveBoard(p, b)
print("gefuellt", len(list(b.Zones())), pcbnew.Version())
'''
fillpy = os.path.join(OUT, "_fill.py")
open(fillpy, "w", encoding="utf-8").write(FILL)
boards = sorted(glob.glob(os.path.join(SB, "boards", "v13", "*", "*.kicad_pcb")))
for p in boards:
    name = os.path.splitext(os.path.basename(p))[0]
    d = os.path.dirname(p)
    r = {}
    try:
        if res["py10"]:
            r["fill"] = run([fillpy, p], exe=PY10, timeout=600)
        else:
            import pcbnew
            b = pcbnew.LoadBoard(p)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            pcbnew.SaveBoard(p, b)
            r["fill"] = (0, "KiCad 9 pcbnew")
        fab = os.path.join(d, "fab")
        os.makedirs(fab, exist_ok=True)
        j = os.path.join(d, "drc.json")
        r["drc_rc"] = run(["pcb", "drc", "--format", "json", "--severity-all", "-o", j, p])[0]
        try:
            dd = json.load(open(j, encoding="utf-8"))
            types = {}
            for v in dd.get("violations", []):
                k = v["severity"] + "/" + v["type"]
                types[k] = types.get(k, 0) + 1
            r["drc"] = {"violations": len(dd.get("violations", [])), "unconnected": len(dd.get("unconnected_items", [])),
                        "schematic_parity": len(dd.get("schematic_parity", [])), "types": types,
                        "beispiele": [(v["type"], v["items"][0].get("description", "")[:90]) for v in dd.get("violations", [])[:6]]}
        except Exception as e:
            r["drc"] = {"fehler": repr(e)}
        n = 4 if "In1.Cu" in open(p, encoding="utf-8").read(20000) else 2
        lay = "F.Cu,B.Cu" + (",In1.Cu,In2.Cu" if n == 4 else "") + ",F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
        r["gerber"] = run(["pcb", "export", "gerbers", "--layers", lay, "-o", fab + os.sep, p])[0]
        r["drill"] = run(["pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "pdf", "-o", fab + os.sep, p])[0]
        r["pos"] = run(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", os.path.join(fab, name + "_pos.csv"), p])[0]
        r["ipc356"] = run(["pcb", "export", "ipcd356", "-o", os.path.join(fab, name + ".ipc"), p])[0]
        for side, rot in (("top", "-30,0,25"), ("bottom", "30,0,-25")):
            r["render_" + side] = run(["pcb", "render", "--side", side, "--quality", "high", "--preset", "follow_pcb_editor", "--rotate", rot,
                                       "--perspective", "--zoom", "0.85", "--width", "1600", "--height", "1000",
                                       "-o", os.path.join(d, name + "_" + side + ".png"), p])[0]
        r["render_flat"] = run(["pcb", "render", "--side", "top", "--quality", "high", "--preset", "follow_pcb_editor", "--zoom", "0.95",
                                "--width", "1600", "--height", "1000", "-o", os.path.join(d, name + "_oben_flach.png"), p])[0]
        z = os.path.join(d, name + "_fertigung")
        shutil.make_archive(z, "zip", fab)
    except Exception:
        r["exception"] = traceback.format_exc()[-1500:]
    res["boards"][name] = r
res["ende"] = time.strftime("%H:%M:%S")
json.dump(res, open(os.path.join(OUT, "pruefung_v13.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("V13-Prüfung fertig:", {k: (v.get("drc", {}).get("violations"), v.get("drc", {}).get("unconnected")) for k, v in res["boards"].items()})
