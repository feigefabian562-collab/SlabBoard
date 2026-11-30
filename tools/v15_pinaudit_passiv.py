# -*- coding: utf-8 -*-
"""v15 Pin-Audit: Passive, Quarze, Dioden, Pull-ups + Entkopplung je IC.

Liest pcb/SlabBoard_v13.kicad_pcb (nur lesen).
- alle R/C/D/Y/L/T/SW/MF mit Wert, Seite, Pos, Netzen
- Quarze Y1/Y2: Netze + verbunden?
- Entkopplung: fuer jeden IC (U*): Pads auf Power-Netzen -> C*/L* im 15-mm-Umkreis
Ausgabe: out/v15/passive.json
"""
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARD = os.path.join(ROOT, "pcb", "SlabBoard_v13.kicad_pcb")
OUTDIR = os.path.join(ROOT, "out", "v15")


def mm(p):
    return pcbnew.ToMM(p)


def is_power_net(n):
    return (n.startswith(("+", "VDD", "VBUS", "VSYS", "VCC", "VBAT", "VIN", "VOUT", "SW_"))
            or "PWR" in n or n in ("GND",))


def main():
    board = pcbnew.LoadBoard(BOARD)
    fps = {f.GetReference(): f for f in board.GetFootprints()}

    passives = []
    for ref, f in sorted(fps.items()):
        if not (ref[0] in "RCDYLS" or ref.startswith(("SW", "TP", "MF"))):
            continue
        pos = f.GetPosition()
        nets = sorted({p.GetNetname() for p in f.Pads() if p.GetNet().GetNetCode() != 0})
        passives.append({
            "ref": ref,
            "value": f.GetValue(),
            "fp": str(f.GetFPID()),
            "side": "F" if f.GetLayer() == pcbnew.F_Cu else "B",
            "x": round(mm(pos.x), 2),
            "y": round(mm(pos.y), 2),
            "rot": round(f.GetOrientationDegrees(), 2),
            "nets": nets,
        })

    # Quarze
    crystals = []
    for ref in ("Y1", "Y2"):
        f = fps.get(ref)
        if f is None:
            crystals.append({"ref": ref, "fehlt": True})
            continue
        pos = f.GetPosition()
        pads = []
        for p in f.Pads():
            pads.append({
                "pad": p.GetNumber(),
                "net": p.GetNetname() if p.GetNet().GetNetCode() != 0 else "",
            })
        crystals.append({
            "ref": ref,
            "value": f.GetValue(),
            "fp": str(f.GetFPID()),
            "side": "F" if f.GetLayer() == pcbnew.F_Cu else "B",
            "x": round(mm(pos.x), 2),
            "y": round(mm(pos.y), 2),
            "pads": pads,
        })

    # Entkopplung je IC: alle Pads des ICs auf Power-Netzen, dazu Nachbarn (C/L/R)
    # im Umkreis mit gleichem Netz.
    dec = {}
    for ref, f in fps.items():
        if not ref.startswith("U"):
            continue
        entries = []
        for pad in f.Pads():
            net = pad.GetNet()
            if net.GetNetCode() == 0:
                continue
            netname = pad.GetNetname()
            if not is_power_net(netname):
                continue
            nbrs = []
            for oref, other in fps.items():
                if oref == ref or not oref[0] in "CLR":
                    continue
                for op in other.Pads():
                    if op.GetNet().GetNetCode() != net.GetNetCode():
                        continue
                    d = ((mm(op.GetPosition().x - pad.GetPosition().x)) ** 2
                         + (mm(op.GetPosition().y - pad.GetPosition().y)) ** 2) ** 0.5
                    if d <= 15.0:
                        nbrs.append((oref, round(d, 1)))
            if nbrs:
                entries.append({"pad": pad.GetNumber(), "net": netname,
                                "nb": sorted(set(nbrs), key=lambda t: t[1])})
        dec[ref] = entries

    out = {
        "passives": passives,
        "crystals": crystals,
        "decoupling": dec,
        "n_diodes": len([p for p in passives if p["ref"].startswith("D")]),
        "n_resistors": len([p for p in passives if p["ref"].startswith("R")]),
        "n_caps": len([p for p in passives if p["ref"].startswith("C")]),
    }
    outpath = os.path.join(OUTDIR, "passive.json")
    with open(outpath, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)

    print("Passive: C=%d R=%d D=%d Y=%d L=%d SW/TP=%d"
          % (out["n_caps"], out["n_resistors"], out["n_diodes"],
             sum(1 for p in passives if p["ref"].startswith("Y")),
             sum(1 for p in passives if p["ref"].startswith("L")),
             sum(1 for p in passives if p["ref"].startswith(("SW", "TP")))))
    for c in crystals:
        print(c)
    print("Dioden:", [p["ref"] + "=" + p["value"] for p in passives if p["ref"].startswith("D")])
    print("Widerstaende:")
    for p in passives:
        if p["ref"].startswith("R"):
            print("  %-5s %-18s %s %s" % (p["ref"], p["value"][:16], p["side"], p["nets"]))
    print("\nEntkopplung (Power-Pads mit C/L/R-Nachbarn <=15mm):")
    for ref, entries in sorted(dec.items()):
        print("  %-5s %d Power-Pads mit Nachbarn" % (ref, len(entries)))
        for e in entries[:6]:
            print("      pad %-3s %-12s %s" % (e["pad"], e["net"], e["nb"][:4]))
    print("OK", outpath)


if __name__ == "__main__":
    main()
