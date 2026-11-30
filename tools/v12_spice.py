# Slab V12 – Fail-Safe 4S1P mit KiCads ngspice gegenprüfen (KiPython-Konsole, KiCad 9).
# exec(open(r".\tools\v12_spice.py", encoding="utf-8").read())
import os, glob, json, ctypes
SB = r"."; KB = r"<HOME>\AppData\Local\Programs\KiCad\9.0\bin"
OUT = os.path.join(SB, "sim", "ergebnisse"); os.makedirs(OUT, exist_ok=True)
dll = glob.glob(os.path.join(KB, "*ngspice*.dll"))[0]; ng = ctypes.CDLL(dll); lines = []
SENDCHAR = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
SENDSTAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
CTRLEXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
def _sc(s, i, p): lines.append(s.decode("utf-8", "ignore")); return 0
def _ss(s, i, p): return 0
def _ce(a, b, c, d, e): return 0
globals()["_ng_cb12"] = (SENDCHAR(_sc), SENDSTAT(_ss), CTRLEXIT(_ce))
ng.ngSpice_Init(_ng_cb12[0], _ng_cb12[1], _ng_cb12[2], None, None, None, None)
res = {}
for cir in sorted(glob.glob(os.path.join(SB, "sim", "failsafe_v12_*.cir"))):
    lines.clear()
    ng.ngSpice_Command(b"reset"); ng.ngSpice_Command(("source " + cir.replace("\\", "/")).encode()); ng.ngSpice_Command(b"run")
    res[os.path.basename(cir)] = {"meas": [l for l in lines if "t_halte" in l.lower() and "=" in l], "fehler": [l for l in lines if "error" in l.lower()][:5]}
    open(os.path.join(OUT, os.path.basename(cir) + ".log"), "w", encoding="utf-8").write("\n".join(lines))
json.dump(res, open(os.path.join(OUT, "v12_spice.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("V12-SPICE:", {k: v["meas"] for k, v in res.items()})
