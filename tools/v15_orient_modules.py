# -*- coding: utf-8 -*-
# v15_orient_modules.py — PRAXIS-CHECK Stapel-Ausrichtung (nur Analyse, keine Änderungen).
# Extrahiert aus allen Modul-Boards (boards/v13/*) und den Slabpacks (boards/slabpack/*):
#   - Edge-Cuts-BoundingBox (Board-Umriss)
#   - alle Footprints (Ref, Lib-Name, Position, Rotation, Seite F/B)
#   - alle Pads (Pin, absolute Position, Größe, Kupfer-Seite, Net)
# Ausgabe: JSON nach out/v15_orient_modules.json + kompakte Textübersicht nach stdout.
# Aufruf: <KiCad10>\bin\python.exe tools\v15_orient_modules.py
import os, sys, json

ROOT = r"."
OUT = os.path.join(ROOT, "out")
MODDIR = os.path.join(ROOT, "boards", "v13")
SLABPACK = os.path.join(ROOT, "boards", "slabpack")
BOARDS = [
    os.path.join(MODDIR, "S1_Fuss_Strom", "S1_Fuss_Strom.kicad_pcb"),
    os.path.join(MODDIR, "S2_Fuss_Steuer", "S2_Fuss_Steuer.kicad_pcb"),
    os.path.join(MODDIR, "S3_Fuss_Daten", "S3_Fuss_Daten.kicad_pcb"),
    os.path.join(MODDIR, "S4_Fuss_Bild", "S4_Fuss_Bild.kicad_pcb"),
    os.path.join(MODDIR, "P1o_Oben_Strom", "P1o_Oben_Strom.kicad_pcb"),
    os.path.join(MODDIR, "P3o_Oben_Daten", "P3o_Oben_Daten.kicad_pcb"),
    os.path.join(SLABPACK, "slabpack_normal.kicad_pcb"),
    os.path.join(SLABPACK, "slabpack_slim.kicad_pcb"),
]

import pcbnew

def mm(v):
    return round(pcbnew.ToMM(v), 3)

def pad_side(pad):
    """F/B/NPTH - welche Kupferseite(n) trägt das Pad."""
    ls = pad.GetLayerSet()
    f = pad.IsOnLayer(pcbnew.F_Cu)
    b = pad.IsOnLayer(pcbnew.B_Cu)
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
    if not xs:
        bb = board.GetBoardEdgesBoundingBox()
        xs = [bb.GetLeft(), bb.GetRight()]; ys = [bb.GetTop(), bb.GetBottom()]
    return [mm(min(xs)), mm(min(ys)), mm(max(xs)), mm(max(ys))]  # x0, y0, x1, y1

def analyze(path):
    board = pcbnew.LoadBoard(path)
    res = {"file": os.path.relpath(path, ROOT), "edge": edge_box(board), "footprints": []}
    for fp in board.GetFootprints():
        fpid = str(fp.GetFPID().GetUniStringLibItemName())
        lib = str(fp.GetFPID().GetLibNickname())
        e = {
            "ref": fp.GetReference(),
            "lib": lib + ":" + fpid,
            "pos": [mm(fp.GetPosition().x), mm(fp.GetPosition().y)],
            "rot": round(fp.GetOrientationDegrees(), 1),
            "side": "B" if fp.IsFlipped() else "F",
            "pads": [],
        }
        for p in fp.Pads():
            pos = p.GetPosition()
            sz = p.GetSize()
            e["pads"].append({
                "num": str(p.GetNumber()),
                "pos": [mm(pos.x), mm(pos.y)],
                "size": [mm(sz.x), mm(sz.y)],
                "side": pad_side(p),
                "shape": str(p.GetShape()),
                "net": p.GetNetname(),
            })
        res["footprints"].append(e)
    return res

def main():
    allr = {}
    for path in BOARDS:
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            allr[name] = analyze(path)
        except Exception as ex:
            allr[name] = {"file": path, "error": repr(ex)}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "v15_orient_modules.json"), "w", encoding="utf-8") as f:
        json.dump(allr, f, indent=1, ensure_ascii=False)
    # kompakte Übersicht
    for name, res in allr.items():
        if "error" in res:
            print(f"== {name}: FEHLER {res['error']}"); continue
        print(f"== {name}  Edge x{res['edge'][0]}..{res['edge'][2]} y{res['edge'][1]}..{res['edge'][3]}  (BxH {res['edge'][2]-res['edge'][0]:.1f} x {res['edge'][3]-res['edge'][1]:.1f} mm)")
        for e in res["footprints"]:
            print(f"   {e['ref']:>6} {e['lib']:<42} @({e['pos'][0]:8.2f},{e['pos'][1]:8.2f}) r{e['rot']:>5} {e['side']}  pads={len(e['pads'])}")
            for p in e["pads"]:
                print(f"      pin {p['num']:>3} @({p['pos'][0]:8.2f},{p['pos'][1]:8.2f}) {p['size'][0]:.2f}x{p['size'][1]:.2f} {p['side']:>3} {p['shape']:<12} {p['net']}")
    print("JSON ->", os.path.join(OUT, "v15_orient_modules.json"))

if __name__ == "__main__":
    main()
