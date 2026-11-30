# Startet Blender für den V12-Film im Hintergrund (aus der KiCad-Skriptkonsole):
# exec(open(r".\blender\run_v12.py", encoding="utf-8").read())
# Einstellungen in run_v12.json: mode (stills|anim|blend), extra (Bilder oder Szenen), pct, samples, flags, log
import subprocess, glob, os, json
B = r".\blender"
cfg = json.load(open(os.path.join(B, "run_v12.json"), encoding="utf-8"))
cands = []
for pat in (r"C:\Program Files\Blender Foundation\Blender*\blender.exe", r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\Blender*\blender.exe"), r"D:\Program Files\Blender Foundation\Blender*\blender.exe"):
    cands += glob.glob(pat)
exe = next((p for p in sorted(cands, reverse=True) if "4.4" in p), cands[0] if cands else None)
args = [exe, "-b", "--factory-startup", "-P", os.path.join(B, "slab_v12_film.py"), "--", os.path.join(B, "Slab_V7.glb"), os.path.join(B, "v12"),
        cfg["mode"], cfg.get("extra", "-") or "-", str(cfg.get("pct", 100)), str(cfg.get("samples", 32))] + cfg.get("flags", [])
os.makedirs(os.path.join(B, "v12"), exist_ok=True)
with open(os.path.join(B, "v12", "start.txt"), "a", encoding="utf-8") as f_: f_.write(" ".join(args) + "\n")
log_ = open(os.path.join(B, cfg.get("log", "v12_run.txt")), "w")
proc_v12 = subprocess.Popen(args, stdout=log_, stderr=subprocess.STDOUT, creationflags=0x08000000 | 0x00004000)
print("Blender gestartet, PID", proc_v12.pid, exe)
