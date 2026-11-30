# Slab V11 – Wärmerechnung je Gerät (Überschlag nach Lehrbuch, keine CFD, keine Messung).
# Lüfter: Noctua-Datenblatt (max. Volumenstrom, max. Druck), Kennlinie linear (vorsichtig), 15 % Abschlag für Einbau/Gitter.
# Lamellen: laminare Strömung zwischen parallelen Platten, Druckverlust mit scheinbarem Reibbeiwert (Shah & London),
# Wärmeübergang Hausen-Form für Platten, Rippenwirkungsgrad, ε-NTU mit isothermer Basis.
import math, json, sys
RHO, CP, MU, K_AIR, PR = 1.16, 1007.0, 1.85e-5, 0.0263, 0.71
K_CU, K_AL = 390.0, 200.0
FANS = {   # Name: (Q_max m³/h, p_max mmH2O, n_max rpm, Lärm max dB(A), Quelle)
    "NF-A4x10 5V PWM": (8.9, 1.95, 5000, 19.6, "noctua.at/en/products/fan/nf-a4x10-5v-pwm/specification"),
    "NF-A4x20 PWM": (9.4, 2.26, 5000, 14.9, "noctua.at/en/products/nf-a4x20-pwm/specifications"),
    "NF-A6x25 PWM": (20.1, 1.96, 3000, 19.3, "noctua.at/en/products/nf-a6x25-pwm/specifications"),
}
DERATE = 0.85

def fan_curve(name, n, speed=1.0):
    q, p, *_ = FANS[name]
    Qm = n * q / 3600.0 * speed * DERATE           # m³/s, parallel
    Pm = p * 9.80665 * speed ** 2 * DERATE        # Pa
    return lambda Q: Pm * (1 - Q / Qm), Qm

def stack(Q, nfin, t, gap, h, L, k_fin, grille_area, K_grille=1.5):
    """Druckverlust (Pa) und Wärmeleitwert (W/K, bezogen auf Lufteintritt) eines Lamellenpakets."""
    A_flow = (nfin - 1) * gap * h
    v = Q / A_flow; Dh = 2 * gap
    Re = RHO * v * Dh / MU
    Lp = L / (Dh * Re) if Re > 0 else 1
    fRe = 3.44 / math.sqrt(Lp) + (24 + 0.674 / (4 * Lp) - 3.44 / math.sqrt(Lp)) / (1 + 0.000029 * Lp ** -2)   # Shah & London, Fanning
    f = fRe / Re
    dp_fins = (4 * f * L / Dh + 1.5) * RHO * v ** 2 / 2               # Reibung + Ein-/Austritt
    vg = Q / grille_area; dp_gr = K_grille * RHO * vg ** 2 / 2         # Gitter/Lochblech
    Gz = Dh / L * Re * PR
    Nu = 7.54 + 0.03 * Gz / (1 + 0.016 * Gz ** (2 / 3))
    hc = Nu * K_AIR / Dh
    m = math.sqrt(2 * hc / (k_fin * t)); eta = math.tanh(m * h) / (m * h)
    A = nfin * 2 * h * L
    mcp = RHO * Q * CP; NTU = hc * eta * A / mcp
    G = mcp * (1 - math.exp(-NTU))
    return dp_fins + dp_gr, G, dict(v=v, Re=Re, h=hc, eta=eta, A=A, NTU=NTU)

def operate(dev, speed=1.0):
    pf, Qm = fan_curve(dev["fan"], dev["nfan"], speed)
    lo, hi = 1e-6, Qm * 0.999
    for _ in range(80):
        mid = (lo + hi) / 2
        dp, *_ = stack(mid, **dev["stack"])
        if dp < pf(mid): lo = mid
        else: hi = mid
    Q = lo; dp, G, info = stack(Q, **dev["stack"])
    return Q, dp, G, info

def junction(dev, P, T_amb, speed=1.0):
    Q, dp, G, info = operate(dev, speed)
    R_sink = 1 / (G * (1 - dev.get("bypass", 0.0)))
    P_fins = P + dev.get("extra", 0.0)          # Wandler, LAN, SSD heizen über die Wärmebrücke mit in die Lamellen
    T_j = T_amb + dev.get("preheat", 0.0) + P_fins * R_sink + P * dev["R_chain"]
    T_out = T_amb + (P + dev.get("extra", 0.0)) / (RHO * Q * CP)
    return T_j, dict(Q_ls=Q * 1000, dp_Pa=dp, R_sink=R_sink, T_out=T_out, **info)

def noise(dev, speed):
    q, p, n, L, _ = FANS[dev["fan"]]
    return L + 50 * math.log10(max(speed, 0.05)) + 10 * math.log10(dev["nfan"])

def max_power(dev, T_amb, T_lim):
    lo, hi = 1, 600
    for _ in range(60):
        mid = (lo + hi) / 2
        if junction(dev, mid, T_amb)[0] < T_lim: lo = mid
        else: hi = mid
    return lo

DEV = {
    # Slab: 85 Kupferlamellen 0,1 mm, Teilung 1,4 mm, 7,1 mm hoch, ca. 40 mm Strömungslänge, 3 Heatpipes, Kupferplatte, PTM7950
    "Slab (22 mm)": dict(fan="NF-A4x10 5V PWM", nfan=3, stack=dict(nfin=85, t=0.0001, gap=0.0013, h=0.0071, L=0.040, k_fin=K_CU, grille_area=0.0026),
                       R_chain=0.50 + 0.05 + 0.07 + 0.05, P=35.0, extra=9.0, bypass=0.1, T_lim=95.0, part="Ryzen 7 PRO 8700GE (35 W, Tjmax 95 °C)"),
    "Slab Slim (18 mm)": dict(fan="NF-A4x10 5V PWM", nfan=3, stack=dict(nfin=85, t=0.0001, gap=0.0013, h=0.0041, L=0.040, k_fin=K_CU, grille_area=0.0024),
                       R_chain=0.50 + 0.05 + 0.08 + 0.05, P=35.0, extra=9.0, bypass=0.1, T_lim=95.0, part="Ryzen 7 PRO 8700GE"),
    # V100 SXM2: Kupferboden 140 × 78 mm, 50 Alu-Lamellen 0,5 mm, Teilung 2,78 mm; Kette: Die→Boden 0,045 K/W (TIM + Spreizung)
    "GPU-Dock (78 mm)": dict(fan="NF-A6x25 PWM", nfan=3, stack=dict(nfin=50, t=0.0005, gap=0.00228, h=0.0484, L=0.092, k_fin=K_AL, grille_area=0.0060),
                       R_chain=0.045, bypass=0.15, P=200.0, T_lim=83.0, part="Tesla V100 SXM2 (Slowdown ca. 87 °C, Ziel 83 °C)"),
    "GPU-Dock Slim (58 mm)": dict(fan="NF-A4x20 PWM", nfan=5, stack=dict(nfin=50, t=0.0005, gap=0.00228, h=0.0284, L=0.092, k_fin=K_AL, grille_area=0.0045),
                       R_chain=0.045, bypass=0.15, P=150.0, T_lim=83.0, part="Tesla V100 SXM2"),
    "Slab Max (70 mm)": dict(fan="NF-A4x20 PWM", nfan=4, stack=dict(nfin=50, t=0.0005, gap=0.00228, h=0.0265, L=0.086, k_fin=K_AL, grille_area=0.0050),
                       R_chain=0.045, bypass=0.15, preheat=3.0, P=150.0, T_lim=83.0, part="Tesla V100 SXM2 (Slab-Teil darunter heizt ca. 3 K vor)"),
    "Slab Max Slim (64 mm)": dict(fan="NF-A4x20 PWM", nfan=4, stack=dict(nfin=50, t=0.0005, gap=0.00228, h=0.0245, L=0.086, k_fin=K_AL, grille_area=0.0048),
                       R_chain=0.045, bypass=0.15, preheat=3.0, P=150.0, T_lim=83.0, part="Tesla V100 SXM2"),
}
out = {}
for name, d in DEV.items():
    row = {"Teil": d["part"]}
    for T_amb in (25.0, 30.0):
        Tj, info = junction(d, d["P"], T_amb)
        row[f"T_j bei {d['P']:.0f} W, {T_amb:.0f} °C"] = round(Tj, 1)
        row[f"P_max bis {d['T_lim']:.0f} °C, {T_amb:.0f} °C Raum"] = round(max_power(d, T_amb, d["T_lim"]), 0)
    Tj, info = junction(d, d["P"], 25.0)
    row.update({"Luft l/s": round(info["Q_ls"], 2), "Druck Pa": round(info["dp_Pa"], 1), "R_Kühler K/W": round(info["R_sink"], 3),
                "Luftgeschw. m/s": round(info["v"], 2), "Re": round(info["Re"]), "Rippenwirkungsgrad": round(info["eta"], 2),
                "Abluft °C (25 °C Raum)": round(info["T_out"], 1), "Lärm max dB(A)": round(noise(d, 1.0), 1)})
    # leiser Betrieb: kleinste Drehzahl, die das Ziel bei Nennlast noch hält
    s_ok = None
    for s in [x / 100 for x in range(30, 101, 5)]:
        if junction(d, d["P"], 25.0, s)[0] < d["T_lim"] - 5: s_ok = s; break
    row["Drehzahl für Nennlast (Ziel −5 K)"] = f"{int(s_ok * 100)} %" if s_ok else "100 % reicht nicht"
    row["Lärm dabei dB(A)"] = round(noise(d, s_ok), 1) if s_ok else None
    out[name] = row
for nm in ("Slab (22 mm)", "Slab Slim (18 mm)"):
    out[nm]["CPU-Grenze für 85 °C bei 30 °C Raum (W)"] = round(max_power(DEV[nm], 30.0, 85.0), 0)
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "thermal.json", "w"), indent=1, ensure_ascii=False)
for k, v in out.items():
    print(k); [print("   ", a, "=", b) for a, b in v.items()]
