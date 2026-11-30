# -*- coding: utf-8 -*-
"""v15 Pin-Audit: 438 Unverbundene gruppieren (Netzgruppe + Baugruppe + Kritikalitaet).

Quellen:
- out/v13/drc_hauptplatine_v13_nachfix.json (DRC-Eintraege)
- out/v15/board_dump.json (eigene Padzaehlung je Netz)
Ausgabe: out/v15/unverbunden_gruppiert.json
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTDIR = os.path.join(ROOT, "out", "v15")

# Netzname -> (Netzgruppe, Baugruppe)
def classify(net):
    n = net
    if n.startswith(("MAA", "MAB")):
        return "DDR5", "DDR5 Kanal A"
    if n.startswith(("MBA", "MBB")):
        return "DDR5", "DDR5 Kanal B"
    if n.startswith("PCIE"):
        return "PCIE", "PCIe"
    if n.startswith("ELINK"):
        return "ELINK", "E-Link (PCIe-Weiche)"
    if n.startswith("USBC") or n.startswith("USB4") or n.startswith("C0_") \
            or n.startswith("C1_") or n.startswith("C2_") or n.startswith("USB2"):
        return "USB", "USB4/USB-C"
    if n.startswith("USB_") or n.startswith("USBP") or n.startswith("USBN"):
        return "USB", "USB"
    if n.startswith("HDMI"):
        return "HDMI", "HDMI"
    if n.startswith(("VDD", "VBAT", "VBUS", "VSYS", "+", "VIN48", "VOUT48",
                     "12V", "VCC", "BAT", "CHG", "1V8", "1V1", "3V3", "5V", "PWR")):
        return "PWR", "Power"
    if n.startswith(("CLK", "X48M", "X32K", "REFCLK", "GPP_CLK", "OSC")) or "CLK" in n:
        return "CLK", "Clock"
    if n.startswith(("SPI", "ECS_", "BIOS", "FLASH", "AZ_")) or n.startswith("AZ"):
        return "SPI", "SPI/Flash" if not n.startswith("AZ") else "AZ"
    if n.startswith(("SMBUS", "AGPIO", "EGPIO", "GPP", "WAKE", "AUX", "ALERT",
                     "GPIO", "I2C", "I3C", "PWR_BTN", "PWROK", "PWR_GOOD", "RESET",
                     "RST", "SVC", "TMU", "PEDET", "SPD")):
        return "SIDE", "Sideband/GPIO"
    if n.startswith(("AZ", "AUDIO", "DMIC")):
        return "AUDIO", "Audio"
    if n.startswith("FAN"):
        return "FAN", "Luefter"
    if n.startswith(("M2A", "M2B")):
        return "M2", "M.2"
    if n.startswith(("DP",)):
        return "DP", "DisplayPort"
    if n.startswith("DDR"):
        return "DDR", "DDR5 gemischt"
    if n.startswith("HUB"):
        return "HUB", "USB-Hub"
    return "SONST", "Sonstiges"


def main():
    with open(os.path.join(ROOT, "out", "v13", "drc_hauptplatine_v13_nachfix.json"),
              encoding="utf-8") as f:
        drc = json.load(f)
    with open(os.path.join(OUTDIR, "board_dump.json"), encoding="utf-8") as f:
        dump = json.load(f)

    pads_by_net = dump["pads_by_net"]

    rows = []
    rx_net = re.compile(r"\[([^\]]+)\]")
    rx_ref = re.compile(r"von (\S+) auf")

    for u in drc["unconnected_items"]:
        ends = []
        for it in u["items"]:
            desc = it["description"]
            m1 = rx_net.search(desc)
            m2 = rx_ref.search(desc)
            ends.append({
                "net": m1.group(1) if m1 else "?",
                "ref": m2.group(1) if m2 else "?",
                "layer": it["pos"]["x"],  # keep x for sorting
                "x": it["pos"]["x"],
                "y": it["pos"]["y"],
            })
        net = ends[0]["net"]
        padcount = len(pads_by_net.get(net, []))
        grp, bau = classify(net)
        rows.append({
            "net": net,
            "padcount": padcount,
            "group": grp,
            "bau": bau,
            "ends": [(e["ref"], e["layer"]) for e in ends],
            "end_refs": [e["ref"] for e in ends],
            "x": ends[0]["x"],
            "y": ends[0]["y"],
        })

    # Gruppierung
    by_bau = {}
    by_net = {}
    for r in rows:
        by_bau.setdefault(r["bau"], []).append(r)
        by_net.setdefault(r["net"], []).append(r)

    summary = {
        "total": len(rows),
        "by_bau": {k: len(v) for k, v in sorted(by_bau.items(), key=lambda kv: -len(kv[1]))},
        "by_group": {},
    }
    for bau, lst in by_bau.items():
        netcount = {}
        for r in lst:
            g = r["group"]
            netcount[g] = netcount.get(g, 0) + 1
        summary["by_group"][bau] = netcount

    out = {
        "summary": summary,
        "rows": sorted(rows, key=lambda r: (r["bau"], r["net"])),
    }
    outpath = os.path.join(OUTDIR, "unverbunden_gruppiert.json")
    with open(outpath, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)

    print("Unverbundene gesamt:", len(rows))
    for bau, n in summary["by_bau"].items():
        print("  %-22s %d" % (bau, n))
    # Netze mit mehr als 2 Pads (teilgeroutet) unter den Unverbundenen
    multi = [r for r in rows if r["padcount"] > 2]
    print("Eintraege mit Netzpads > 2:", len(multi))
    for r in multi[:12]:
        print("   ", r["net"], r["padcount"], r["end_refs"])
    print("OK", outpath)


if __name__ == "__main__":
    main()
