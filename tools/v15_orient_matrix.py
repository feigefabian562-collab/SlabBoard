# -*- coding: utf-8 -*-
# v15_orient_matrix.py — PRAXIS-CHECK Stapel-Ausrichtung: Vergleichsmatrix (nur Analyse).
# Liest out/v15_orient_modules.json + out/v15_orient_main.json und vergleicht die
# Stapel-Schnittstellen geometrisch (Raster/Positionen/Lagen) und elektrisch (Netze).
# Ausgabe: out/v15_orient_matrix.json + Texttabelle.
# Aufruf: <KiCad10>\bin\python.exe tools\v15_orient_matrix.py
import os, json, math

ROOT = r"."
OUT = os.path.join(ROOT, "out")
MOD = json.load(open(os.path.join(OUT, "v15_orient_modules.json"), encoding="utf-8"))
MAIN = json.load(open(os.path.join(OUT, "v15_orient_main.json"), encoding="utf-8"))

def pads_of(board_entry, ref):
    for e in board_entry.get("footprints", board_entry.get("wanted", [])) or []:
        if e["ref"] == ref:
            return [p for p in e["pads"] if p["side"] in ("F", "B")]
    return []

def pads_of_multi(board_entry, refs):
    out = []
    for e in board_entry.get("footprints", board_entry.get("wanted", [])) or []:
        if e["ref"] in refs:
            out += [p for p in e["pads"] if p["side"] in ("F", "B")]
    return out

def side_pads(pads, side):
    return [p for p in pads if p["side"] == side]

def grid(pads):
    """Extrahiert dominantes Raster: sortierte x/y-Positionen, Abstaende, Reihenzahl."""
    xs = sorted({p["pos"][0] for p in pads})
    ys = sorted({p["pos"][1] for p in pads})
    dx = sorted({round(b - a, 2) for a, b in zip(xs, xs[1:])})
    dy = sorted({round(b - a, 2) for a, b in zip(ys, ys[1:])})
    return {"n": len(pads), "x_min": round(xs[0], 2), "x_max": round(xs[-1], 2),
            "y_min": round(ys[0], 2), "y_max": round(ys[-1], 2),
            "rows": len(ys), "cols": len(xs), "dx": dx, "dy": dy}

def pairs(pads):
    """Paarweise Abstaende (min/max), fuer Ring-Vergleich."""
    ds = []
    for i in range(len(pads)):
        for j in range(i + 1, len(pads)):
            a, b = pads[i]["pos"], pads[j]["pos"]
            ds.append(round(math.dist(a, b), 2))
    return sorted(ds)

def pattern_sig(pads):
    """Rotations-/translations-invariante Signatur: sortierte paarweise Distanzen (gekuerzt)."""
    return tuple(round(d, 1) for d in pairs(pads))

def net_at(pads, x, y, tol=0.15):
    for p in pads:
        if abs(p["pos"][0] - x) <= tol and abs(p["pos"][1] - y) <= tol:
            return p["net"]
    return None

def match_report(name, a_board, a_ref, a_side, b_board, b_ref, b_side, notes=""):
    """Vergleicht zwei Pad-Saetze: Geometrie (Signatur), Raster, Netze an gemeinsamen Punkten.
    a_ref/b_ref: einzelne Ref oder Liste von Refs (fuer Einzel-Pogo-Footprints)."""
    ap = side_pads(pads_of_multi(a_board, a_ref) if isinstance(a_ref, (list, tuple)) else pads_of(a_board, a_ref), a_side)
    bp = side_pads(pads_of_multi(b_board, b_ref) if isinstance(b_ref, (list, tuple)) else pads_of(b_board, b_ref), b_side)
    mp_a = [p for p in ap if p["num"] == "MP"]; mp_b = [p for p in bp if p["num"] == "MP"]
    ap = [p for p in ap if p["num"] != "MP"]; bp = [p for p in bp if p["num"] != "MP"]
    rep = {"paar": name, "a": f"{a_ref}({a_side})", "b": f"{b_ref}({b_side})",
           "a_pads": len(ap), "b_pads": len(bp), "notes": notes}
    if not ap or not bp:
        rep["status"] = "FEHLT"; rep["grund"] = "eine Seite hat keine Pads auf der genannten Lage"
        return rep
    ga, gb = grid(ap), grid(bp)
    rep["a_grid"] = ga; rep["b_grid"] = gb
    siga, sigb = pattern_sig(ap), pattern_sig(bp)
    same_geo = siga == sigb
    rep["signatur_gleich"] = same_geo
    rep["a_distanzen"] = siga[:14]; rep["b_distanzen"] = sigb[:14]
    # Netzvergleich an identischen relativen Punkten (Zentrum der Pad-Menge als Bezug)
    ax0 = sum(p["pos"][0] for p in ap) / len(ap); ay0 = sum(p["pos"][1] for p in ap) / len(ap)
    bx0 = sum(p["pos"][0] for p in bp) / len(bp); by0 = sum(p["pos"][1] for p in bp) / len(bp)
    net_hits, net_miss = 0, []
    for p in ap:
        n = net_at(bp, bx0 + (p["pos"][0] - ax0), by0 + (p["pos"][1] - ay0))
        if n is not None:
            if n == p["net"]: net_hits += 1
            else: net_miss.append(f"{p['net']}->{n}")
    rep["net_gleich"] = net_hits
    rep["net_verschieden"] = net_miss[:10]
    if same_geo and not net_miss:
        rep["status"] = "PASST (Geometrie+Netze)"
    elif same_geo and net_miss:
        rep["status"] = "GEOMETRIE OK, NETZE ABWEICHEND"
    elif not same_geo:
        # Rastervergleich fuer die Begruendung
        rep["status"] = "GEOMETRIE MISMATCH"
    return rep

def simple_dist(name, a_board, a_ref, a_side, b_board, b_ref, b_side, notes=""):
    """Fuer 2-Pad-Litzenfelder: Abstand der zwei Pads + Netze + Lagen."""
    ap = side_pads(pads_of_multi(a_board, a_ref) if isinstance(a_ref, (list, tuple)) else pads_of(a_board, a_ref), a_side)
    bp = side_pads(pads_of_multi(b_board, b_ref) if isinstance(b_ref, (list, tuple)) else pads_of(b_board, b_ref), b_side)
    rep = {"paar": name, "a": f"{a_ref}({a_side})", "b": f"{b_ref}({b_side})", "notes": notes}
    def d2(ps):
        if len(ps) >= 2:
            return round(math.dist(ps[0]["pos"], ps[1]["pos"]), 2)
        return None
    rep["a_pads"] = len(ap); rep["b_pads"] = len(bp)
    rep["a_abstand"] = d2(ap); rep["b_abstand"] = d2(bp)
    an = sorted(p["net"] for p in ap); bn = sorted(p["net"] for p in bp)
    rep["a_netze"] = an; rep["b_netze"] = bn
    rep["a_lage"] = a_side; rep["b_lage"] = b_side
    if set(an) == set(bn):
        rep["status"] = "PASST (Netze gleich, Drahtverbindung)"
    else:
        rep["status"] = "NETZE WEICHEN AB"
    return rep

R = []
def millmax_refs(board_entry):
    return [e["ref"] for e in board_entry.get("footprints", []) if "MillMax_0906" in e.get("lib", "")]
# --- (a) S1 Litzen (F) vs J25A/B (B) ---
s1 = MOD["S1_Fuss_Strom"]
R.append(simple_dist("S1-Litze -> J25A/B", s1, ["J2", "J3"], "F", MAIN, ["J25A", "J25B"], "B", "J2=+48V,J3=GND auf F; J25A/B=2 Lötfelder B. Drahtverbindung."))
# --- (b) P1o Litzen (B) vs J26A/B (F) ---
p1o = MOD["P1o_Oben_Strom"]
R.append(simple_dist("P1o-Litze -> J26A/B", p1o, ["J2", "J3"], "B", MAIN, ["J26A", "J26B"], "F", "J2=+48V,J3=GND,J4=PRESENT auf B; J26A/B=2 Lötfelder F."))
# PRESENT-Gegenstück?
pres = [p for p in pads_of(p1o, "J4") if p["side"] == "B"]
R.append({"paar": "P1o PRESENT -> Hauptplatine", "a": "P1o.J4(B)", "b": "kein PRESENT-Lötfeld",
          "status": "FEHLT", "notes": "P1o.J4 PRESENT @B; Hauptplatine hat nur J26A(VOUT48_OBEN)+J26B(GND), kein PRESENT-Pad."})
# --- (c) P3o Pogos (F, 2.2mm) vs J24 (B, 0.5mm) ---
p3o = MOD["P3o_Oben_Daten"]
R.append(match_report("P3o-Pogos -> J24", p3o, millmax_refs(p3o), "F", MAIN, "J24", "B", "Raster-Mismatch erwartet: 2.2mm vs 0.5mm."))
# --- P3o F32Q_14 (B) vs J24 (B) ---
R.append(match_report("P3o F32Q_14 -> J24", p3o, "J2", "B", MAIN, "J24", "B", "14-pol 0.5mm vs 30-pol 0.5mm."))
# --- S3 Fahne_30 (B) vs J24 (B) ---
s3 = MOD["S3_Fuss_Daten"]
R.append(match_report("S3 Fahne_30 -> J24", s3, "J2", "B", MAIN, "J24", "B", "30 Fahnen 0.5mm vs 30 Pads 0.5mm."))
# --- S4 Fahne_30 (B) vs J24 (B) ---
s4 = MOD["S4_Fuss_Bild"]
R.append(match_report("S4 Fahne_30 -> J24", s4, "J2", "B", MAIN, "J24", "B", "30 Fahnen 0.5mm vs 30 Pads 0.5mm."))
# --- Slab-zu-Slab: P1o-Ring (F) vs S1-Ring (B) ---
R.append(match_report("P1o-Ring -> S1-Ring (Stapel)", p1o, millmax_refs(p1o), "F", s1, "J1", "B", "Slab-zu-Slab-Strom: 9er-Ring 3.6mm."))
# --- Slab-zu-Slab: P3o-Pogos (F) vs S3 Fuss_daten (B) ---
R.append(match_report("P3o-Pogos -> S3 Fuss_daten (Stapel)", p3o, millmax_refs(p3o), "F", s3, "J1", "B", "Slab-zu-Slab-Daten: 44er-Feld 2.2mm."))
# --- S2 Litzen_8 (F): Gegenstück auf Hauptplatine? ---
s2 = MOD["S2_Fuss_Steuer"]
R.append({"paar": "S2 Litzen_8 -> Hauptplatine", "a": "S2.J2(F) 8 Pads 2x4 @1.27mm", "b": "kein 8er-Lötfeld auf der Hauptplatine",
          "status": "FEHLT", "notes": "Signale SDA/SCL/ID/WAKE#/PWRBTN#/ALERT#/VBUS5/GND; kein Gegenstück (Scan aller Footprints)."})
# --- S2 Steuer-Ring (B): Gegenstück (Steuer-Scheibe)? ---
R.append({"paar": "S2 Steuer-Ring -> Scheibe (Stapel)", "a": "S2.J1(B) 9er-Ring SDA/SCL/...", "b": "keine Steuer-Scheibe in boards/v13",
          "status": "FEHLT", "notes": "P1o-Ring trägt 48V/PRESENT, P3o trägt MDI — keine Scheibe mit Steuer-Signalen."})
# --- S4 Fuss_bild (B): Gegenstück? ---
R.append({"paar": "S4 Fuss_bild -> ?", "a": "S4.J1(B) 36 Pads 2x18 @2.2mm DP", "b": "keine Bild-Scheibe, kein Feld auf Hauptplatine",
          "status": "FEHLT", "notes": "36er-Feld @2.2mm existiert weder auf der Hauptplatine noch als Scheibe."})
# --- Slabpack ---
for sp in ("slabpack_normal", "slabpack_slim"):
    sb = MOD[sp]
    j1 = pads_of(sb, "J1"); j2 = pads_of(sb, "J2")
    R.append({"paar": f"{sp} -> Hauptplatine", "a": "Slabpack J1(F) 6 Pads @3mm P+/NTC/ID/P- + J2(B) 3 Pads",
              "b": "kein Akku-Anschluss (J19/BT1 fehlen im v13-Board)",
              "status": "FEHLT",
              "notes": f"J1: {grid(side_pads(j1,'F'))} | J2(B): {grid(side_pads(j2,'B'))}; Hauptplatine: kein 6-Pad-3mm-Feld auf B, kein Akku-Stecker."})

os.makedirs(OUT, exist_ok=True)
json.dump(R, open(os.path.join(OUT, "v15_orient_matrix.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for r in R:
    print(f"== {r['paar']}")
    for k in ("a", "b", "status"):
        print(f"   {k}: {r.get(k)}")
    for k in ("a_pads", "b_pads", "a_abstand", "b_abstand", "a_netze", "b_netze", "a_grid", "b_grid",
              "signatur_gleich", "net_gleich", "net_verschieden", "notes"):
        if k in r:
            print(f"   {k}: {r[k]}")
    print()
print("JSON ->", os.path.join(OUT, "v15_orient_matrix.json"))
