# Slab V12 – Kühlung neu gerechnet (Überschlag, keine CFD, keine Messung). Baut auf thermal_sim.py und variants.py auf.
# Änderungen gegenüber V11:
#  1. Dichter Luftkanal: Lüfter, Lamellen und Auslass mit Schaumdichtung verbunden -> Bypass 15 % -> 3 %.
#  2. Slab: Vapor Chamber über der CPU (statt Kupferplatte), Wandlerwärme (VRM, LAN, SSD) zur Hälfte über Wärmeleitpad
#     in ein 0,5-mm-Alublech im Deckel statt in die Lamellen (extra 9 W -> 4,5 W).
#  3. Slab Max Slim 70 -> 76 mm (40-mm-Lüfter passen jetzt ganz hinein, Lamellen höher).
#  4. Lamellenmaße wie im 3D-Modell (Breite, Anzahl, Dicke, Höhe, Länge).
import importlib.util, sys, io, contextlib, json, math, os
_d = os.path.dirname(os.path.abspath(__file__)); _argv = sys.argv[:]; sys.argv = ['x', '/dev/null']
spec = importlib.util.spec_from_file_location('v', os.path.join(_d, 'variants.py')); v = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(v)
sys.argv = _argv; t = v.t
def slab(h_fin, chain, extra, byp, label):
    d = dict(fan="NF-A4x10 5V PWM", nfan=3, stages=1, stack=dict(nfin=85, t=0.0001, gap=0.0013, h=h_fin, L=0.040, k_fin=t.K_CU, grille_area=0.0026),
             R_chain=chain, extra=extra, bypass=byp)
    return label, d
def v100(nfan, stages, fan, W, nfin, t_, h, L, k, chain, byp, pre=0.0, area=None):
    pitch = W / nfin
    d = dict(fan=fan, nfan=nfan, stages=stages, stack=dict(nfin=nfin, t=t_, gap=pitch - t_, h=h, L=L, k_fin=k,
             grille_area=area or nfan * (0.0025 if '6x25' in fan else 0.0011)), R_chain=chain, bypass=byp, preheat=pre)
    return d
R_JC, R_JC_DELID = 0.50, 0.30          # Die -> Deckel (IHS) bzw. Flüssigmetall direkt auf dem Die
TIM, VC_SPREAD, PIPES, FIN_JOINT = 0.05, 0.03, 0.05, 0.04
CASES = {
    "Slab 22 mm V11 (Vergleich)": slab(0.0071, 0.50 + 0.05 + 0.07 + 0.05, 9.0, 0.10, ""),
    "Slab 22 mm V12": slab(0.0071, R_JC + TIM + VC_SPREAD + PIPES + FIN_JOINT - 0.03, 4.5, 0.03, ""),
    "Slab Slim 18 mm V12": slab(0.0046, R_JC + TIM + VC_SPREAD + PIPES + FIN_JOINT - 0.03, 4.5, 0.03, ""),
    "Slab Slim 18 mm V12, CPU geköpft": slab(0.0046, R_JC_DELID + TIM - 0.03 + VC_SPREAD + PIPES + FIN_JOINT, 4.5, 0.03, ""),
}
out = {"Annahmen": {
    "Lüfter": "Noctua-Datenblatt, Kennlinie linear, 15 % Einbauabschlag; Push-Pull = Drücke addiert",
    "Slab-Kette K/W": f"Die->IHS {R_JC}, PTM7950 {TIM}, Vapor Chamber {VC_SPREAD}, Heatpipes {PIPES}, Lamellenlötung {FIN_JOINT}, VC spart 0,03 gegenüber Kupferplatte",
    "Grenzen": "Ryzen 7 PRO 8700GE Tjmax 95 °C (Ziel 90 °C); V100 Ziel 83 °C (Slowdown ca. 87 °C)",
    "Bypass": "V11 10–15 %, V12 3 % (Schaumdichtung um Lüfter und Lamellen)"}}
for name, (lab, d) in CASES.items():
    r = {}
    for T in (25.0, 30.0):
        Tj, info = t.junction(d, 35.0, T); r[f"Tj bei 35 W, {T:.0f} °C Raum"] = round(Tj, 1)
        r[f"Pmax bis 95 °C, {T:.0f} °C Raum (W)"] = round(t.max_power(d, T, 95.0), 0)
        r[f"Pmax bis 90 °C, {T:.0f} °C Raum (W)"] = round(t.max_power(d, T, 90.0), 0)
    s_ok = None
    for s in [x / 100 for x in range(30, 101, 5)]:
        if t.junction(d, 35.0, 25.0, s)[0] < 85.0: s_ok = s; break
    r["Lüfterdrehzahl für 35 W unter 85 °C (25 °C Raum)"] = f"{int(s_ok * 100)} %" if s_ok else "nicht erreichbar"
    r["Lärm dabei dB(A)"] = round(t.noise(d, s_ok), 1) if s_ok else None
    Q, dp, G, info = t.operate(d); r["Luft l/s"] = round(Q * 1000, 2); r["Druck Pa"] = round(dp, 1)
    out[name] = r
# V100-Geräte: Lamellen wie im Film-Modell
GEO = {
    # Name: (nfan je Seite, Stufen, Lüfter, Lamellenbreite m, Anzahl, Dicke m, Höhe m, Strömungslänge m, Material, Kette, Vorwärmung K, Bypass)
    "GPU-Dock 78 mm V11 (Vergleich)": (4, 2, "NF-A6x25 PWM", 0.228, 76, 0.0005, 0.0454, 0.120, t.K_AL, 0.045, 0.0, 0.15),
    "GPU-Dock 78 mm V12": (4, 2, "NF-A6x25 PWM", 0.228, 76, 0.0005, 0.0454, 0.120, t.K_AL, 0.040, 0.0, 0.03),
    "GPU-Dock Slim 58 mm V12": (6, 2, "NF-A4x20 PWM", 0.234, 117, 0.0003, 0.0254, 0.120, t.K_CU, 0.040, 0.0, 0.03),
    "Slab Max 90 mm V11 (Vergleich)": (5, 2, "NF-A4x20 PWM", 0.198, 99, 0.0003, 0.0435, 0.076, t.K_CU, 0.045, 3.0, 0.15),
    "Slab Max 90 mm V12": (5, 2, "NF-A4x20 PWM", 0.198, 99, 0.0003, 0.0435, 0.076, t.K_CU, 0.040, 3.0, 0.03),
    "Slab Max Slim 70 mm V11 (Vergleich)": (5, 2, "NF-A4x20 PWM", 0.198, 99, 0.0003, 0.0275, 0.076, t.K_CU, 0.045, 3.0, 0.15),
    "Slab Max Slim 76 mm V12": (5, 2, "NF-A4x20 PWM", 0.198, 99, 0.0003, 0.0335, 0.076, t.K_CU, 0.040, 3.0, 0.03),
}
for name, (n, st, fan, W, nf, tt, h, L, k, ch, pre, byp) in GEO.items():
    d = v100(n, st, fan, W, nf, tt, h, L, k, ch, byp, pre)
    r = {}
    for T in (25.0, 30.0):
        r[f"Tj bei 300 W, {T:.0f} °C Raum"] = round(t.junction(d, 300.0, T)[0], 1)
        r[f"Pmax bis 83 °C, {T:.0f} °C Raum (W)"] = round(t.max_power(d, T, 83.0), 0)
    s_ok = None
    for s in [x / 100 for x in range(30, 101, 5)]:
        if t.junction(d, 300.0, 30.0, s)[0] < 83.0: s_ok = s; break
    r["Lüfterdrehzahl für 300 W (30 °C Raum)"] = f"{int(s_ok * 100)} %" if s_ok else "nicht erreichbar"
    r["Lärm dabei dB(A)"] = round(t.FANS[fan][3] + 50 * math.log10(s_ok or 1) + 10 * math.log10(n * st), 1)
    Q, dp, G, info = t.operate(d); r["Luft l/s"] = round(Q * 1000, 2); r["Druck Pa"] = round(dp, 1)
    out[name] = r
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(_d, "v12_kuehlung.json"), "w"), indent=1, ensure_ascii=False)
for k_, r in out.items():
    print(k_); [print("   ", a, "=", b) for a, b in r.items()]
