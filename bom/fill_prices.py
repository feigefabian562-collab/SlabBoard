# -*- coding: utf-8 -*-
"""Fuellt die fehlenden BOM-Preise mit Marktschaetzungen (Stand November 2026) und
berechnet die Stueckkosten. Alle Schaetzungen werden im Feld 'note' markiert."""
import csv, io, os

P = r".\bom\bom.csv"
rows = list(csv.DictReader(io.open(P, encoding="utf-8-sig")))
fields = list(rows[0].keys())

# Schaetzpreise je MPN/Bezeichnung (EUR, Stueckpreis bei ~100 Stueck)
EST = {
    "Lotes AZIF0002-P00*C / AHSK0001-P001C": 28.00,
    "TDA21490AUMA1": 4.20,
    "offen (Vishay PowerPAK 1212-8)": 1.10,
    "TDP2004": 3.90,
    "W25Q256JW oder MX25U25673G": 1.85,
    "Microchip MEC1723": 3.60,
    "offen": 2.50,                      # Audio-Codec unbekannt
    "AP33772S": 2.65,
    "BQ34Z100-R2": 4.60,
    "BQ25770G": 7.80,
    "Realtek RTL8127": 7.20,
    "TPS65994AD": 5.60,
    "TPS2556": 1.15,
    "HD3SS3220": 1.75,
    "10157422-002RHLF": 3.30,
    "10162981* (8 mm RVS – prüfen)": 3.60,
    "offen (TE)": 1.35,                 # M.2 Sockel
    "Amphenol 12401610E4-2A": 1.25,
    "offen (XKB)": 0.72,                # USB-A
    "Molex 208658-1001": 1.45,
    "JST SM04B-SRSS-TB": 0.35,
    "JST BM02B-SRSS-TB": 0.30,
    "Molex 205338-0006": 1.10,
    "JAE FF0825SA1": 2.85,
    "offen (Zellen + PCM)": 17.50,      # Akku 3S1P
    "XAL7030-161": 1.45,
    "5 mR 1 %": 0.38,
    "Panasonic EVQP7A": 0.42,
    "PTS810": 0.28,
    "offen (5 mR 1 %)": 0.38,
}
# Sonderfaelle: Quarze, RJ45, 2,2 uH, Klinke
SPECIAL = {
    "48 MHz Quarz": 0.35,
    "32,768 kHz Quarz": 0.22,
    "offen (RJ45)": 2.40,
    "2,2 uH Lader": 0.85,
}

filled = 0
for r in rows:
    p = (r.get("unit_price_eur") or "").strip()
    if p.lower() not in ("offen", "", "n/a"):
        continue
    key = (r.get("mpn") or "").strip()
    val = (r.get("value") or "").strip()
    price = EST.get(key)
    if price is None:
        for k, v in SPECIAL.items():
            if k.lower() in val.lower():
                price = v
                break
    if price is None and "Quarz" in val:
        price = 0.35 if "48" in val else 0.22
    if price is None and "RJ45" in val:
        price = 2.40
    if price is None and "Klinke" in val:
        price = 0.45
    if price is None and "Lader" in val:
        price = 0.85
    if price is None:
        price = 1.00
    r["unit_price_eur"] = "%.2f" % price
    note = (r.get("note") or "").strip()
    r["note"] = (note + " | Preis: Marktschaetzung R123, beim Distributor pruefen").strip(" |")
    filled += 1

# Gesamtkosten
total = 0.0
for r in rows:
    try:
        total += float(r["unit_price_eur"]) * int(r["qty"])
    except Exception:
        pass

with io.open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

print("BOM aktualisiert: %d Preise ergaenzt" % filled)
print("Materialkosten (Schaetzung): %.2f EUR" % total)
print("  davon AM5-Sockel: 28.00 | Akku: 17.50 | ICs: ca. %.2f" % sum(
    float(r["unit_price_eur"]) * int(r["qty"]) for r in rows
    if r["refs"].startswith(("U", "Q")) and r["unit_price_eur"].replace(".", "").isdigit()))
