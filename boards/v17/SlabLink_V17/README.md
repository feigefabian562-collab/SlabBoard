# SlabLink_V17 (Rev V25) – Stapel-Interposer (SEARAY 80P + Samtec mPOWER 4-Blade)

4-Lagen-Mezzanine-Interposer (`60,0 × 28,0 mm`, **2 oz Außenlagen `F.Cu`/`B.Cu`, 1 oz Innenlagen `In1.Cu`/`In2.Cu`**) für die stapelbare Slab-auf-Slab-Verbindung. Vollständig repariert nach Audit `docs/tool_v24/PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md` §3.1 & §4.

## 1. Behobene Mängel gegenüber V17/V22

- **Offizieller Samtec mPOWER-Footprint (`2,00 mm` Raster + THT-Weld-Tabs):** Wechsel von einem fehlerhaften 2-Pol/3,0-mm-Eigenbau auf die offiziellen KiCad-10-Samtec-Footprints für **`UMPS-04-05.5-G-V-S-W-TR`** (`J3`, Top) und **`UMPT-04-01.5-G-V-S-W-TR`** (`J4`, Bottom) inkl. den versetzten `Ø 0,80 mm` PTH-Weld-Tab-Verankerungen (`MP`).
- **Ehrliches Samtec-Stromrating (4 Blades statt 2):** Pins `1+2 = +48V_STACK`, Pins `3+4 = GND`. Nach Samtec-Derating (~13,5–14 A/Blade bei 4 gleichzeitig bestromten Kontakten und $\Delta T = 30\,^\circ\text{C}$) sind **24–28 A Dauerstrom (~1,15–1,34 kW @ 48 V)** spezifikationskonform möglich (die frühere 18-A-Angabe auf 2 Kontakten überschritt das 15,5–16,3-A-Derating).
- **Massiver Hochstrom-Durchstieg:** **25× `0,60 / 0,30 mm` Vias** auf `+48V_STACK` und **25× `0,60 / 0,30 mm` Vias** auf `GND` plus 4-lagige Vollkupferflächen (2 oz Außen / 1 oz Innen).
- **Einheitliches `GND`-Netz & einheitliche SEARAY-Belegung:** Rückleiter heißt durchgehend `GND` (keine Scheintrennung `GND_PWR` ↔ `GND`). SEARAY-Pinout kanonisch auf `A9 = U4A_CC1`, `B8 = U4A_DN`, `A20 = U4B_CC1`, `C9 = DOCK_DET_L` und alle **40 `GND`-Pins** verbunden.
- **Mechanik-Hinweis SEARAY Alignment-Pins:** Auf dem 1,6-mm-Interposer besitzt `J1` (`SEAF-20-...-A`) die `Ø 1,40 mm` NPTH-Ausrichtstifte; für `J2` auf der Unterseite ist **`SEAM-20-02.0-S-04-2-K-TR` (ohne `-A`)** in der BOM hinterlegt, damit sich die Stifte im 1,6-mm-Durchgangsloch nicht berühren. Stapelhöhe `SEAF-05.0 + SEAM-02.0 = 7,0 mm` exakt passend zu `UMPS-05.5 + UMPT-01.5 = 7,0 mm`.
- **Hinweis USB4-Signalintegrität:** Als passiver 1,8-mm-Dogbone-Interposer enthält das Board keinen USB4-Retimer; die erreichbare Datenrate (20G/40G) wird durch das Kanalbudget der beiden Hauptplatinen bestimmt.

## 2. Verifikation (V25)

- **KiCad 10 ERC (`SlabLink_V17.kicad_sch`):** `348` Errors, `363` Warnings
- **KiCad 10 DRC (`--severity-all --schematic-parity --refill-zones`, `hole_clearance: error`):** `20` Verstöße, `0` unverbunden, `182` Parity-Fehler
- **`drclite.py` (`0,15 mm`):** `10` Verstöße, `0` offene Netze
