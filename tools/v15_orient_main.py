# -*- coding: utf-8 -*-
# v15_orient_main.py — PRAXIS-CHECK Stapel-Ausrichtung, Hauptplatine (nur Analyse).
# Extrahiert aus pcb/SlabBoard_v13.kicad_pcb die Stapel-Gegenstücke:
#   J25A/J25B (Litze VIN48_DOCK/GND, B), J26A/J26B (VOUT48_OBEN/GND, F),
#   J24 (E-Link 30-pol F32Q, B), J22 (Display-Dock 25 Pogo, B), J28 (SlabLink oben, F),
#   J3 (OCuLink 48) sowie alle Footprints aus lib "Slab" und alle weiteren Verdächtigen
#   (Value/Suchmuster Litze|Dock|Pogo|Fahne|Kontakt|Link|F32Q).
# Pads werden mit absoluter Position, Größe, Kupferseite und Net ausgegeben.
# Zusätzlich: B-Pads der Hauptplatine in den vier Andock-Korridoren unten (y>130)
# für die Frage, wo Daten-/Bild-/Steuer-Fuß andocken könnten (Nur-Kupfer-Scan mit Raster).
# Ausgabe: JSON nach out/v15_orient_main.json + Textübersicht.
# Aufruf: <KiCad10>\bin\python.exe tools\v15_orient_main.py
import os, json, re

ROOT = r"."
OUT = os.path.join(ROOT, "out")
PCB = os.path.join(ROOT, "pcb", "SlabBoard_v13.kicad_pcb")

import pcbnew

WANT = {"J25A", "J25B", "J26A", "J26B", "J24", "J22", "J28", "J3",
        "J19", "J7", "J10", "J11", "H1", "H3", "H4", "J4", "J5", "J6", "J8", "J9"}
VALUE_RE = re.compile(r"Litze|Dock|Pogo|Fahne|Kontakt|SlabLink|E-Link|F32Q|Strom-Fuß|Fuß|Fuss", re.I)

def mm(v):
    return round(pcbnew.ToMM(v), 3)

def pad_side(pad):
    ls = pad.GetLayerSet()
    f = pad.IsOnLayer(pcbnew.F_Cu); b = pad.IsOnLayer(pcbnew.B_Cu)
    if f and b: return "F+B"
    if f: return "F"
    if b: return "B"
    return "none"

def edge_box(board):
    xs, ys = [], []
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            bb = d.GetBoundingBox()
            xs += [bb.GetLeft(), bb.GetRight()]
            ys += [bb.GetTop(), bb.GetBottom()]
    return [mm(min(xs)), mm(min(ys)), mm(max(xs)), mm(max(ys))]

def fp_entry(fp):
    fpid = fp.GetFPID()
    e = {
        "ref": fp.GetReference(),
        "lib": str(fpid.GetLibNickname()) + ":" + str(fpid.GetUniStringLibItemName()),
        "value": fp.GetValue(),
        "pos": [mm(fp.GetPosition().x), mm(fp.GetPosition().y)],
        "rot": round(fp.GetOrientationDegrees(), 1),
        "side": "B" if fp.IsFlipped() else "F",
        "pads": [],
    }
    for p in fp.Pads():
        pos = p.GetPosition(); sz = p.GetSize()
        e["pads"].append({
            "num": str(p.GetNumber()),
            "pos": [mm(pos.x), mm(pos.y)],
            "size": [mm(sz.x), mm(sz.y)],
            "side": pad_side(p),
            "shape": str(p.GetShape()),
            "net": p.GetNetname(),
        })
    return e

def main():
    board = pcbnew.LoadBoard(PCB)
    res = {"file": os.path.relpath(PCB, ROOT), "edge": edge_box(board), "wanted": [], "slab_lib": [], "suspect": []}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        e = fp_entry(fp)
        if ref in WANT:
            res["wanted"].append(e)
        elif str(fp.GetFPID().GetLibNickname()) == "Slab":
            res["slab_lib"].append(e)
        elif VALUE_RE.search(fp.GetValue() or "") or VALUE_RE.search(ref or ""):
            res["suspect"].append(e)
    # Freie B-Kupfer-Pads unten (y>125) als mögliche Andockstellen für Füsse scannen:
    # nur Footprint-Pads, um "echte" Kontaktfelder zu sehen (kein Routing-Kupfer).
    lower_b = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(pcbnew.B_Cu):
                pos = p.GetPosition()
                if mm(pos.y) > 125:
                    lower_b.append({"ref": fp.GetReference(), "num": str(p.GetNumber()),
                                    "pos": [mm(pos.x), mm(pos.y)], "net": p.GetNetname()})
    lower_b.sort(key=lambda d: (d["pos"][1], d["pos"][0]))
    res["b_pads_y_gt_125"] = lower_b
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "v15_orient_main.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print("Board-Umriss:", res["edge"], "(BxH %.1f x %.1f mm)" % (res["edge"][2]-res["edge"][0], res["edge"][3]-res["edge"][1]))
    for grp in ("wanted", "slab_lib", "suspect"):
        print(f"--- {grp} ({len(res[grp])}) ---")
        for e in res[grp]:
            print(f"  {e['ref']:>6} {e['lib']:<48} {e['value'][:40]:<40} @({e['pos'][0]:8.2f},{e['pos'][1]:8.2f}) r{e['rot']:>5} {e['side']}  pads={len(e['pads'])}")
            for p in e["pads"]:
                print(f"     pin {p['num']:>3} @({p['pos'][0]:8.2f},{p['pos'][1]:8.2f}) {p['size'][0]:.2f}x{p['size'][1]:.2f} {p['side']:>3} {p['shape']:<12} {p['net']}")
    print(f"--- B-Kupfer-Pads der Hauptplatine mit y>125 (n={len(lower_b)}) ---")
    for d in lower_b:
        print(f"     {d['ref']:>6} pin {d['num']:>3} @({d['pos'][0]:8.2f},{d['pos'][1]:8.2f}) {d['net']}")
    print("JSON ->", os.path.join(OUT, "v15_orient_main.json"))

if __name__ == "__main__":
    main()
