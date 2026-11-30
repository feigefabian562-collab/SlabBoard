# -*- coding: utf-8 -*-
"""v15 Pin-Audit: Einzel-Pin-Netze (Top 60) + Rails ohne Quelle.

Berechnet aus out/v15/board_dump.json (eigener Lauf) + data/am5_lands.csv.
- einzeln: alle Netze mit genau 1 Pad, Top 60 mit Bedeutung (SoC-Pin laut Pinmap)
- rails: Netze, deren Pads nur Verbraucher/Testpunkte sind (kein Regler-Ausgang,
  kein Versorgungs-Stecker-Eingang) - mit Verbraucherzahl, Abgleich POWER_TREE_AUDIT
Ausgabe: out/v15/netze_einzeln.json + out/v15/rails_ohne_quelle.json
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTDIR = os.path.join(ROOT, "out", "v15")

# --- Regelwerk -----------------------------------------------------------
# Refs, deren Pins als "Quelle" gelten (Regler-/Schalter-Ausgaenge, Versorgung rein)
SOURCE_REFS = {
    # Versorgungs-Eingangsstecker (Strom kommt von aussen)
    "J23": {"pads": None},   # alle Power-Pins von J23 sind Quellen (VSYS/+5V/+3V3)
    "J9": {"pads": None},    # USB-C 140 W Eingang: VBUS_IN
    "J18": {"pads": None},   # RTC-Batterie (VDDBT_RTC_G)
    "J19": {"pads": None},   # Akku (BAT_P, BAT_N, ...)
    # Regler / Power-ICs mit Ausgangs-Pins
    "U5": {"pads": None},    # LDO? -> pruefen
    "U8": {"pads": None},    # PD-Senke (VBUS_F etc.)
    "U10": {"pads": None},   # Lade-IC (CHG_ACP/ACN, VBUS_IN, VSYS)
    "U22": {"pads": None},   # 5V-Schalter (+5V_USBA_R)
    "U30": {"pads": None},   # V9-Regler
    "U31": {"pads": None},
    "U32": {"pads": None},
    "U33": {"pads": None},
    "U34": {"pads": None},
    "U35": {"pads": None},
    "U9": {"pads": None},    # Fuel Gauge (passiv, keine Quelle) - NICHT Quelle
}

# Netze, die per Definition Quellen sind (kommen vom PWR-Board / Batterie)
GLOBAL_SOURCE_NETS = {
    "VSYS", "+5V", "+3V3", "VBUS_IN", "VBUS_F", "BAT_P", "BAT_N",
    "GND", "VDDBT_RTC_G",
}

# Verbraucher-Heuristik: Pads an U1 (SoC) oder Testpunkte gelten als Verbraucher
# Regler-Ausgangs-Pin-Namen (falls Pad-Name bekannt) - wir pruefen hier nur
# ob ein Netz ueberhaupt ein Pad an einem Source-Ref hat, das NICHT GND/VIN ist.


def load_pinmap():
    m = {}
    with open(os.path.join(ROOT, "data", "am5_lands.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            m[row["land"].strip()] = {
                "signal": row["signal"].strip(),
                "net": row["net"].strip(),
                "group": row["group"].strip(),
            }
    return m


def main():
    with open(os.path.join(OUTDIR, "board_dump.json"), encoding="utf-8") as f:
        dump = json.load(f)
    pinmap = load_pinmap()
    footprints = {fp["ref"]: fp for fp in dump["footprints"]}
    pads_by_net = dump["pads_by_net"]

    # --- 1. Einzel-Pin-Netze ------------------------------------------------
    single = []
    for net, pads in pads_by_net.items():
        if len(pads) == 1:
            p = pads[0]
            rec = {"net": net, "pad": p}
            if p["ref"] == "U1" and p["pad"] in pinmap:
                pm = pinmap[p["pad"]]
                rec["signal"] = pm["signal"]
                rec["group"] = pm["group"]
            else:
                rec["signal"] = footprints.get(p["ref"], {}).get("value", "?")
                rec["group"] = "—"
            single.append(rec)

    single.sort(key=lambda r: (r["group"] == "TEST", r["group"], r["net"]))
    top60 = single[:60]

    # --- 2. Rails ohne Quelle ------------------------------------------------
    # Quelle erkennen: Netz hat ein Pad an einem Source-Ref mit Pad-Nummer, die
    # nicht GND ist; oder Netz ist globales Source-Netz.
    # VDD/+-Netze, die diese Kriterien nicht erfuellen, sind Rails ohne Quelle.
    def is_consumer_pad(p):
        ref = p["ref"]
        if ref == "U1":
            return True
        if ref.startswith("TP") or ref.startswith("MT"):
            return True
        fpv = footprints.get(ref, {}).get("value", "")
        fpname = footprints.get(ref, {}).get("fp", "")
        return False

    rails = []
    for net, pads in pads_by_net.items():
        # nur Power-artige Netze betrachten
        if not (net.startswith(("VDD", "VBAT", "VBUS", "+", "VSYS", "VCC", "SW_", "FB_", "1V"))
                or "PWR" in net or net in ("BAT_P", "BAT_N", "BATDRV", "CHG_ACP", "CHG_ACN")):
            continue
        if net in GLOBAL_SOURCE_NETS:
            continue
        source_pads = []
        for p in pads:
            ref = p["ref"]
            if ref in SOURCE_REFS and ref not in ("U9",):
                # GND-Pads von Reglern sind keine Quelle
                if "GND" in p["pad"] or p["pad"] in ("VSS",):
                    continue
                source_pads.append(p)
        consumer_pads = [p for p in pads if p["ref"] == "U1" or p["ref"].startswith("TP")]
        other_pads = [p for p in pads
                      if p["ref"] != "U1" and not p["ref"].startswith("TP")
                      and not (p["ref"] in SOURCE_REFS)]
        if not source_pads:
            rails.append({
                "net": net,
                "n_pads": len(pads),
                "n_soc": len(consumer_pads),
                "soc_pads": [p["ref"] + "." + p["pad"] for p in consumer_pads][:12],
                "other": [p["ref"] + "." + p["pad"] for p in other_pads][:12],
            })

    rails.sort(key=lambda r: -r["n_soc"])

    with open(os.path.join(OUTDIR, "netze_einzeln.json"), "w", encoding="utf-8") as f:
        json.dump({"n_single": len(single), "single": single, "top60": top60},
                  f, indent=1, ensure_ascii=False)
    with open(os.path.join(OUTDIR, "rails_ohne_quelle.json"), "w", encoding="utf-8") as f:
        json.dump({"rails": rails}, f, indent=1, ensure_ascii=False)

    print("Einzel-Pin-Netze gesamt:", len(single))
    byg = {}
    for r in single:
        byg[r["group"]] = byg.get(r["group"], 0) + 1
    for g, c in sorted(byg.items(), key=lambda kv: -kv[1]):
        print("  %-10s %d" % (g, c))
    print("Rails ohne Quelle:", len(rails))
    for r in rails[:25]:
        print("  %-28s pads=%d soc=%d  other=%s" % (r["net"], r["n_pads"], r["n_soc"], r["other"][:4]))


if __name__ == "__main__":
    main()
