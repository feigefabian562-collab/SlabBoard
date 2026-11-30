# Slab V11 – Fail-Safe ohne SlabPack: Haltezeit der Superkondensator-Bank (Zeitschritt-Simulation).
# Modell: n_s Zellen in Reihe, n_p parallel; ESR je Zelle; Lade-/Rückspeise-Regler LTC3350 (Boost in VSYS, Wirkungsgrad eta);
# Last = konstante Leistung (P_last); Ende, wenn der Boost-Eingang unter V_min fällt oder die Leistung nicht mehr übertragbar ist.
import json, sys
def holdup(C_cell, esr_cell, n_s, n_p, V_cell, P_last, eta=0.90, V_min=3.0, dt=1e-3):
    C = C_cell * n_p / n_s; R = esr_cell * n_s / n_p
    V = V_cell * n_s; t = 0.0; E0 = 0.5 * C * V * V
    while True:
        P_in = P_last / eta
        disc = V * V - 4 * R * P_in
        if disc < 0: break                      # Leistung über den Innenwiderstand nicht mehr lieferbar
        I = (V - disc ** 0.5) / (2 * R)
        if V - I * R < V_min: break
        V -= I / C * dt; t += dt
        if t > 600: break
    return t, E0, 0.5 * C * V * V
OPT = {   # Name: (C je Zelle F, ESR je Zelle Ω, Bauform, Zellen in Reihe, parallel, Preis je Zelle €)
    "V10: 4 × 3 F (6,3 × 20 mm)": (3.0, 0.12, "6,3 × 20 mm", 4, 1, 1.2),
    "4 × 10 F (10 × 20 mm)": (10.0, 0.075, "10 × 20 mm", 4, 1, 1.8),
    "8 × 10 F, 4S2P (10 × 20 mm)": (10.0, 0.075, "10 × 20 mm", 4, 2, 1.8),
}
res = {}
for name, (c, esr, form, ns, np_, pr) in OPT.items():
    row = {"Bauform": form, "Zellen": ns * np_, "Kosten Zellen €": round(ns * np_ * pr, 1)}
    for Vc in (2.5, 2.7):
        for P in (10.0, 15.0, 25.0):
            t, E0, E1 = holdup(c, esr, ns, np_, Vc, P)
            row[f"{P:.0f} W, {Vc} V/Zelle: s"] = round(t, 1)
        row[f"Energie bei {Vc} V/Zelle J"] = round(E0, 0)
    res[name] = row
# Was braucht man wofür (Erfahrungswerte, kein Messwert)
NEED = {"SSD-Cache leeren und hart aus (Linux sync + poweroff -f)": "1–2 s bei ca. 10 W",
        "Linux sauber herunterfahren (systemd, ohne hängende Dienste)": "4–8 s bei ca. 10–15 W",
        "Windows sauber herunterfahren (offene Programme werden beendet)": "8–20 s bei ca. 15 W",
        "Windows Ruhezustand (32 GB RAM, ca. 6–10 GB Abbild, NVMe 3 GB/s)": "10–25 s bei ca. 20–25 W"}
json.dump({"Optionen": res, "Bedarf": NEED}, open(sys.argv[1] if len(sys.argv) > 1 else "failsafe.json", "w"), indent=1, ensure_ascii=False)
for k, v in res.items(): print(k, v)
