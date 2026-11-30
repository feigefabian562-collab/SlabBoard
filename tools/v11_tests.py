# Slab V11 – Prüfungen in KiCad 9 (KiPython-Konsole): DRC der Hauptplatine, SPICE mit dem eingebauten ngspice, Render-Optionen.
# exec(open(r".\tools\v11_tests.py", encoding="utf-8").read())
import os, glob, json, subprocess, ctypes
SB = r"."; KB = r"<HOME>\AppData\Local\Programs\KiCad\9.0\bin"
CLI = os.path.join(KB, "kicad-cli.exe"); OUT = os.path.join(SB, "sim", "ergebnisse"); os.makedirs(OUT, exist_ok=True)
res = {}
def run(args, timeout=900):
    q = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=0x08000000)
    return q.returncode, (q.stdout + q.stderr)[-3000:]
# 1) DRC Hauptplatine
CLI10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
for name in ("SlabBoard.kicad_pcb", r"pcb\SlabBoard_v9a.kicad_pcb"):
    p = os.path.join(SB, name); j = os.path.join(OUT, "drc_" + os.path.basename(name).replace(".kicad_pcb", "") + ".json")
    q = subprocess.run([CLI10, "pcb", "drc", "--format", "json", "--severity-all", "-o", j, p], capture_output=True, text=True, timeout=1800, creationflags=0x08000000)
    rc, log = q.returncode, (q.stdout + q.stderr)[-2000:]
    try:
        d = json.load(open(j, encoding="utf-8")); types = {}
        for v in d.get("violations", []): types[(v["severity"], v["type"])] = types.get((v["severity"], v["type"]), 0) + 1
        refs = {}
        for v in d.get("violations", []):
            for it in v.get("items", [])[:2]:
                w_ = it.get("description", "").split(" ")
                for tok in w_:
                    if len(tok) >= 2 and tok[0] in "UCRQLJDY" and tok[1:].isdigit(): refs[tok] = refs.get(tok, 0) + 1
        res["drc_top_refs_" + name] = sorted(refs.items(), key=lambda x: -x[1])[:25]
        res["drc_" + name] = {"rc": rc, "violations": len(d.get("violations", [])), "unconnected": len(d.get("unconnected_items", [])),
                              "types": {"%s/%s" % k: n for k, n in sorted(types.items(), key=lambda x: -x[1])}}
    except Exception as e: res["drc_" + name] = {"rc": rc, "error": str(e), "log": log}
# 2) Render-Optionen (für schwarze Platinenbilder)
res["render_help"] = "ok"
for var in ("normal", "slim"):
    bp = os.path.join(SB, "boards", "slabpack", "slabpack_%s.kicad_pcb" % var)
    for side, rot in (("top", "-35,0,20"), ("bottom", "35,0,-20")):
        res.setdefault("render", []).append(run(["pcb", "render", "--side", side, "--quality", "high", "--preset", "follow_pcb_editor", "--rotate", rot, "--perspective", "--zoom", "0.9",
             "--width", "1600", "--height", "900", "-o", os.path.join(SB, "boards", "slabpack", "%s_%s_3d.png" % (var, side)), bp]))
# 3) SPICE mit KiCads ngspice (nur die Fail-Safe-Dateien neu, falls schon gelaufen)
dlls = glob.glob(os.path.join(KB, "*ngspice*.dll")); res["ngspice_dll"] = dlls
if dlls:
    ng = ctypes.CDLL(dlls[0]); lines = []
    SENDCHAR = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    SENDSTAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    CTRLEXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    def _sc(s, i, p): lines.append(s.decode("utf-8", "ignore")); return 0
    def _ss(s, i, p): return 0
    def _ce(a, b, c, d, e): return 0
    globals()["_ng_cb"] = (SENDCHAR(_sc), SENDSTAT(_ss), CTRLEXIT(_ce))
    ng.ngSpice_Init(_ng_cb[0], _ng_cb[1], _ng_cb[2], None, None, None, None)
    sims = {}
    for cir in sorted(glob.glob(os.path.join(SB, "sim", "*.cir"))):
        lines.clear()
        ng.ngSpice_Command(b"reset"); ng.ngSpice_Command(("source " + cir.replace("\\", "/")).encode()); ng.ngSpice_Command(b"run")
        meas = [l for l in lines if "=" in l and any(k in l.lower() for k in ("t_halte", "vsys_min", "vsys_ende", "rueckstrom"))]
        errs = [l for l in lines if "error" in l.lower()][:5]
        sims[os.path.basename(cir)] = {"meas": meas, "fehler": errs}
        open(os.path.join(OUT, os.path.basename(cir) + ".log"), "w", encoding="utf-8").write("\n".join(lines))
    res["spice"] = sims
json.dump(res, open(os.path.join(OUT, "v11_tests.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("V11-Tests fertig:", {k: (v.get("violations"), v.get("unconnected")) for k, v in res.items() if k.startswith("drc")}, "SPICE:", list(res.get("spice", {}).keys()))
