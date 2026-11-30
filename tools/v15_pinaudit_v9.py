# -*- coding: utf-8 -*-
"""v15 Pin-Audit: V9-Neubauteile - Orientierung, Seite, Position.

Liest pcb/SlabBoard_v13.kicad_pcb (nur lesen):
U30-U35, Q30-Q33, L30, J24, J28, J25A/B, J26A/B
+ alle Stecker (J*) fuer den Seitenvergleich
+ Entkopplungs-Check: Kondensatoren am Netz der Versorgungs-Pins von U30/U33
  (Abstand < 12 mm)
Ausgabe: out/v15/v9_orientierung.json
"""
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARD = os.path.join(ROOT, "pcb", "SlabBoard_v13.kicad_pcb")
OUTDIR = os.path.join(ROOT, "out", "v15")

V9_REFS = ["U30", "U31", "U32", "U33", "U34", "U35",
           "Q30", "Q31", "Q32", "Q33", "L30",
           "J24", "J28", "J25A", "J25B", "J26A", "J26B"]


def mm(p):
    return pcbnew.ToMM(p)


def main():
    board = pcbnew.LoadBoard(BOARD)
    fps = {f.GetReference(): f for f in board.GetFootprints()}

    rows = []
    for ref in V9_REFS:
        if ref not in fps:
            rows.append({"ref": ref, "fehlt": True})
            continue
        f = fps[ref]
        pos = f.GetPosition()
        side = "F" if f.GetLayer() == pcbnew.F_Cu else "B"
        rows.append({
            "ref": ref,
            "value": f.GetValue(),
            "fp": str(f.GetFPID()),
            "side": side,
            "x": round(mm(pos.x), 3),
            "y": round(mm(pos.y), 3),
            "rot": round(f.GetOrientationDegrees(), 2),
            "npad": f.GetPadCount(),
            "nets": sorted({p.GetNetname() for p in f.Pads() if p.GetNet().GetNetCode() != 0}),
        })

    # Alle Stecker J* fuer Seitenvergleich
    conns = []
    for ref, f in sorted(fps.items()):
        if ref.startswith("J"):
            pos = f.GetPosition()
            side = "F" if f.GetLayer() == pcbnew.F_Cu else "B"
            conns.append({
                "ref": ref,
                "value": f.GetValue(),
                "fp": str(f.GetFPID()),
                "side": side,
                "x": round(mm(pos.x), 2),
                "y": round(mm(pos.y), 2),
                "rot": round(f.GetOrientationDegrees(), 2),
                "npad": f.GetPadCount(),
            })

    # Entkopplung: fuer U30/U33 (und U31/U32): Versorgungs-Pins -> Netze ->
    # andere Pads (C*/L*) im Umkreis 12 mm
    def decoupling(ref, radius=12.0):
        if ref not in fps:
            return {"fehlt": True}
        f = fps[ref]
        fpos = f.GetPosition()
        res = []
        for pad in f.Pads():
            net = pad.GetNet()
            if net.GetNetCode() == 0:
                continue
            netname = pad.GetNetname()
            # nur Versorgungs-artige Netze betrachten
            if not (netname.startswith(("+", "V", "VDD", "VIN", "VOUT", "SW", "VBUS", "VSYS"))
                    or "PWR" in netname or netname == "GND"):
                continue
            neighbours = []
            for other in board.GetFootprints():
                if other.GetReference() == ref:
                    continue
                for op in other.Pads():
                    if op.GetNet().GetNetCode() != net.GetNetCode():
                        continue
                    d = (pcbnew.ToMM(op.GetPosition().x - pad.GetPosition().x) ** 2
                         + pcbnew.ToMM(op.GetPosition().y - pad.GetPosition().y) ** 2) ** 0.5
                    if d <= radius:
                        neighbours.append((other.GetReference(), op.GetNumber(), round(d, 1)))
            res.append({
                "pad": pad.GetNumber(),
                "net": netname,
                "nb": sorted(neighbours, key=lambda t: t[2]),
            })
        return res

    out = {
        "v9": rows,
        "connectors": conns,
        "decoupling_U30": decoupling("U30"),
        "decoupling_U33": decoupling("U33"),
        "decoupling_U31": decoupling("U31"),
        "decoupling_U32": decoupling("U32"),
    }
    outpath = os.path.join(OUTDIR, "v9_orientierung.json")
    with open(outpath, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)

    print("=== V9-Teile ===")
    for r in rows:
        if "fehlt" in r:
            print("%-5s FEHLT" % r["ref"])
            continue
        print("%-5s %-6s x=%.1f y=%.1f rot=%.1f %s | %s" %
              (r["ref"], r["side"], r["x"], r["y"], r["rot"], r["fp"][:40], r["nets"][:6]))
    print("\n=== Stecker (Seite) ===")
    for c in conns:
        print("%-5s %-3s x=%.1f y=%.1f rot=%.1f npad=%d | %s" %
              (c["ref"], c["side"], c["x"], c["y"], c["rot"], c["npad"], c["value"][:45]))
    print("\nOK", outpath)


if __name__ == "__main__":
    main()
