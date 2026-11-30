# -*- coding: utf-8 -*-
"""v15 Pin-Audit: Master-Dump aus pcb/SlabBoard_v13.kicad_pcb (nur lesen).

Dumpt:
- alle Footprints (Ref, Value, Side, Pos, Rot, Padzahl)
- alle Netze mit Pads (eigene Zaehlung, nicht aus alten Reports)
- alle netzlosen Pads
Ausgabe: out/v15/board_dump.json
"""
import json
import os
import subprocess

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARD = os.path.join(ROOT, "pcb", "SlabBoard_v13.kicad_pcb")
OUTDIR = os.path.join(ROOT, "out", "v15")
os.makedirs(OUTDIR, exist_ok=True)


def mm(p):
    return pcbnew.ToMM(p)


def main():
    board = pcbnew.LoadBoard(BOARD)

    footprints = []
    pads_by_net = {}
    netless_pads = []

    for fp in board.GetFootprints():
        side = "F" if fp.GetLayer() == pcbnew.F_Cu else "B"
        pos = fp.GetPosition()
        rec = {
            "ref": fp.GetReference(),
            "value": fp.GetValue(),
            "fp": str(fp.GetFPID()),
            "side": side,
            "x": round(mm(pos.x), 3),
            "y": round(mm(pos.y), 3),
            "rot": round(fp.GetOrientationDegrees(), 3),
            "npad": fp.GetPadCount(),
        }
        footprints.append(rec)

        for pad in fp.Pads():
            ppos = pad.GetPosition()
            entry = {
                "ref": fp.GetReference(),
                "pad": pad.GetNumber(),
                "x": round(mm(ppos.x), 3),
                "y": round(mm(ppos.y), 3),
                "side": side,
                "tht": bool(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH),
            }
            if pad.GetNet().GetNetCode() == 0:
                netless_pads.append(entry)
            else:
                netname = pad.GetNetname()
                pads_by_net.setdefault(netname, []).append(entry)

    nets = []
    for name, pads in sorted(pads_by_net.items()):
        nets.append({"net": name, "padcount": len(pads)})

    # GIT-/Datei-Infos
    try:
        git = subprocess.run(
            ["git", "log", "-1", "--format=%h %ad", "--date=short"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        ).stdout.strip()
    except Exception:
        git = "?"
    mtime = os.path.getmtime(BOARD)
    import datetime
    board_date = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")

    out = {
        "board": os.path.basename(BOARD),
        "board_mtime": board_date,
        "git": git,
        "kicad": pcbnew.Version(),
        "n_footprints": len(footprints),
        "n_nets": len(nets),
        "n_connections": sum(n["padcount"] for n in nets),
        "n_netless_pads": len(netless_pads),
        "footprints": footprints,
        "nets": nets,
        "pads_by_net": pads_by_net,
        "netless_pads": netless_pads,
    }
    outpath = os.path.join(OUTDIR, "board_dump.json")
    with open(outpath, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("OK", outpath)
    print("footprints=%d nets=%d connections=%d netless=%d"
          % (len(footprints), len(nets), sum(n["padcount"] for n in nets), len(netless_pads)))


if __name__ == "__main__":
    main()
