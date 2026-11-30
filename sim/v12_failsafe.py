# Slab V12 – Fail-Safe neu dimensioniert (Platzprüfung im 3D-Modell): 8 × 10 F passen nicht, 10-F-Zellen sind 10 × 25 mm (nicht 10 × 20).
# V12: 4 × 10 F (Eaton HVH1025-2R7106-R, 10 × 25 mm) 4S1P rechts neben dem SlabPack; Slim: 4 × 5 F (8 × 20 mm), weil nur 16,8 mm Innenhöhe.
# Gleiches Modell wie failsafe_sim.py (LTC3350-Rückspeisung, Wirkungsgrad 90 %, Ende bei 3,0 V Stapelspannung).
import importlib.util, sys, io, contextlib, json, os
_d = os.path.dirname(os.path.abspath(__file__)); _a = sys.argv[:]; sys.argv = ['x', '/dev/null']
spec = importlib.util.spec_from_file_location('f', os.path.join(_d, 'failsafe_sim.py')); f = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(f)
sys.argv = _a
OPT = {"Slab V12: 4 × 10 F, 4S1P (10 × 25 mm)": (10.0, 0.075, 4, 1), "Slab Slim V12: 4 × 5 F, 4S1P (8 × 20 mm)": (5.0, 0.12, 4, 1),
       "V11-Annahme: 8 × 10 F, 4S2P (passt nicht)": (10.0, 0.075, 4, 2)}
res = {}
for name, (c, esr, ns, np_) in OPT.items():
    r = {}
    for P in (1.5, 10.0, 15.0, 25.0):
        t_, E0, E1 = f.holdup(c, esr, ns, np_, 2.6, P); r[f"{P:g} W: s"] = round(t_, 1)
    r["Energie bei 2,6 V/Zelle J"] = round(0.5 * c * np_ / ns * (2.6 * ns) ** 2, 0)
    res[name] = r
res["Hinweis"] = "1,5 W = Standby (S3, RAM bleibt erhalten) während des Akkutauschs; 10–15 W = sauber herunterfahren"
json.dump(res, open(os.path.join(_d, "v12_failsafe.json"), "w"), indent=1, ensure_ascii=False)
for k, v in res.items(): print(k, v)
