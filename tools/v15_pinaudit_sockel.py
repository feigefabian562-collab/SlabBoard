# -*- coding: utf-8 -*-
"""v15 Pin-Audit: AM5-Sockel U1 - Pinmap (data/am5_lands.csv) vs. Board-Pads.

Ergebnis (out/v15/sockel_analyse.json):
- lands ohne Pad im U1-Footprint
- U1-Pads ohne Netz
- U1-Pads deren Netz nur 1 Pad hat (Netz ohne zweites Ende)
- Pads im U1-Footprint, die nicht in der Pinmap stehen
- Gruppierung nach group-Spalte der Pinmap, RSVD/TEST extra
"""
import csv
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARD = os.path.join(ROOT, "pcb", "SlabBoard_v13.kicad_pcb")
CSV = os.path.join(ROOT, "data", "am5_lands.csv")
OUTDIR = os.path.join(ROOT, "out", "v15")
os.makedirs(OUTDIR, exist_ok=True)


def main():
    # Pinmap laden
    lands = {}
    with open(CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lands[row["land"].strip()] = {
                "signal": row["signal"].strip(),
                "net": row["net"].strip(),
                "group": row["group"].strip(),
            }

    board = pcbnew.LoadBoard(BOARD)
    u1 = None
    for fp in board.GetFootprints():
        if fp.GetReference() == "U1":
            u1 = fp
            break
    assert u1 is not None, "U1 nicht gefunden"

    pad_infos = {}
    for pad in u1.Pads():
        netname = pad.GetNetname() if pad.GetNet().GetNetCode() != 0 else ""
        pad_infos[pad.GetNumber()] = {
            "net": netname,
            "netcode": pad.GetNet().GetNetCode(),
        }

    # Pad-Anzahl je Netz (fuer "kein zweites Ende")
    pads_per_net = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNet().GetNetCode() != 0:
                n = pad.GetNetname()
                pads_per_net[n] = pads_per_net.get(n, 0) + 1

    no_pad = []          # (a) Pinmap-Land ohne U1-Pad
    pad_no_net = []      # (b) U1-Pad ohne Netz
    net_single = []      # (c) U1-Pad mit Netz, aber Netz hat nur 1 Pad
    not_in_pinmap = []   # U1-Pads ohne Pinmap-Eintrag

    for land, info in sorted(lands.items()):
        if land not in pad_infos:
            no_pad.append({"land": land, "signal": info["signal"],
                           "net": info["net"], "group": info["group"]})

    for land, pi in sorted(pad_infos.items()):
        if land not in lands:
            not_in_pinmap.append({"land": land, "net": pi["net"]})
            continue
        if pi["netcode"] == 0:
            pad_no_net.append({"land": land,
                               "signal": lands[land]["signal"],
                               "group": lands[land]["group"]})
        elif pads_per_net.get(pi["net"], 0) == 1:
            net_single.append({"land": land,
                               "signal": lands[land]["signal"],
                               "net": pi["net"],
                               "group": lands[land]["group"]})

    def group_table(rows, key):
        g = {}
        for r in rows:
            g.setdefault(r[key], []).append(r)
        out = {}
        for grp, lst in sorted(g.items()):
            out[grp] = {"count": len(lst),
                        "lands": [r["land"] for r in lst]}
        return out

    result = {
        "n_pinmap": len(lands),
        "n_u1_pads": len(pad_infos),
        "n_u1_pads_connected": sum(1 for pi in pad_infos.values() if pi["netcode"] != 0),
        "no_pad": {"count": len(no_pad),
                   "by_group": group_table(no_pad, "group"),
                   "detail": no_pad},
        "pad_no_net": {"count": len(pad_no_net),
                       "by_group": group_table(pad_no_net, "group"),
                       "detail": pad_no_net},
        "net_single": {"count": len(net_single),
                       "by_group": group_table(net_single, "group"),
                       "detail": net_single},
        "not_in_pinmap": {"count": len(not_in_pinmap), "detail": not_in_pinmap},
        "rsvd_test": {
            "no_pad": [r for r in no_pad if r["group"] in ("RSVD", "TEST")
                       or r["signal"].startswith(("RSVD", "TEST"))],
            "pad_no_net": [r for r in pad_no_net if r["group"] in ("RSVD", "TEST")
                           or r["signal"].startswith(("RSVD", "TEST"))],
            "net_single": [r for r in net_single if r["group"] in ("RSVD", "TEST")
                           or r["signal"].startswith(("RSVD", "TEST"))],
        },
    }
    outpath = os.path.join(OUTDIR, "sockel_analyse.json")
    with open(outpath, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)

    print("Pinmap:", len(lands), "U1-Pads:", len(pad_infos))
    print("(a) kein Pad: %d  (b) Pad ohne Netz: %d  (c) Netz ohne 2. Ende: %d"
          % (len(no_pad), len(pad_no_net), len(net_single)))
    print("U1-Pads ohne Pinmap-Eintrag:", len(not_in_pinmap))
    print("By-Group (c):")
    for grp, v in sorted(group_table(net_single, "group").items()):
        print("  %-10s %d" % (grp, v["count"]))
    print("OK", outpath)


if __name__ == "__main__":
    main()
