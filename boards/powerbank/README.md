# SlabBatt_3S – interne Batterie-Modul-Platine (3S1P Li-Ion)

Trägerplatine für die **interne Slab-Batterie** (3S1P, Ziel ~17 Wh): 3 Pouch-Zellen, käufliches 3S-PCM, Sicherung, NTC, Ausgangsstecker in der Pinbelegung des alten Hauptplatinen-J19. Stand: 22.11.2026. **DRC 0 Verstöße / 0 unverbunden**, 2 Lagen, schwarze Lötstoppmaske (#000000), helle Silk, ENIG. Nur neue Dateien unter `boards/powerbank/**`; keine Slim-Variante.

- Platinendatei: `SlabBatt_3S.kicad_pcb` (68 × 50 mm), Projekt: `SlabBatt_3S.kicad_pro`
- Build/Prüfung: `boards/powerbank/build_slabbatt_3s.py` (KiCad-10-python.exe), Ergebnis: `boards/powerbank/pruefung.json`
- Fab-Daten: `SlabBatt_3S/fab/` (Gerber, Excellon, Pos, IPC-356) + `SlabBatt_3S_fertigung.zip`, Render: `SlabBatt_3S_top.png` / `_bottom.png` / `_oben_flach.png`

## Blockschaltbild (Text)

```
Z1 (3,7 V) ─┐
            ├─ B1 ──┐
Z2 (3,7 V) ─┘       ├─► TB1..TB4 ──► J3 (PCM 6-pol) ──► PCM-Modul (extern, geklebt)
            ├─ B2 ──┘      │                            │
Z3 (3,7 V) ─┘              │               P+ ─── F1 5 A ──► J1.1/2 (BAT_P)
                           │               P- (BAT_N) ────► J1.5/6 (BAT_N)
                           └─► J2 (JST-XH 4-pol, Balance)
NTC 10 k (auf Zellen) ── TH1/TH2 ──► J1.3 (BAT_NTC)
                                   J1.4 (BAT_ID, offen) ── TP3
```

Strompfad (Entladen, max. ~3 A, Spitze 2C): Zellen → B−/B+ über Laschen auf TB-Pads → PCM (käufliches 3S-Modul, schaltet B−/Laden/Entladen) → P+ → **F1 (5 A)** → J1.1/2. Rückleiter: P− → J1.5/6. Balance-Abgriffe liegen parallel auf J2 (Messen/Service) und J3.

## Anschlussplan

| Stecker | Pin | Signal | Anmerkung |
|---|---|---|---|
| **J1** Molex Pico-Lock 205338-0006 (RA, SMD) | 1, 2 | BAT_P | Ausgang +, nach Sicherung |
| | 3 | BAT_NTC | Pack-NTC (10 k B3435) |
| | 4 | BAT_ID | offen, optional 1-Wire/EEPROM, TP3 |
| | 5, 6 | BAT_N | Ausgang − (P− des PCM) |
| | MP (2×) | BAT_N | Lötlaschen |
| **J2** JST-XH B4B (Balance) | 1–4 | B−, B1, B2, B+ | Zellabgriffe |
| **J3** Stiftleiste 1×06 zum PCM | 1–4 | B−, B1, B2, B+ | Litzen 0,25 mm² |
| | 5 | P− (= BAT_N) | vom PCM |
| | 6 | P+ | vom PCM → F1 |
| **TB1–TB4** Lötpads (THT) | – | B−, B1, B2, B+ | Nickel-Laschen der Zellen |
| **TH1/TH2** | – | NTC / BAT_N | NTC-Draht anlöten |
| **TP1/TP2/TP3** | – | BAT_P / BAT_N / BAT_ID | Testpunkte |
| **H1–H4** | – | M3 (3,2 mm) | Befestigung in der Alu-Wanne |

**Hinweis Pin-Orientierung J1:** Pin 1/2 liegen **oben** (Richtung Platinenmitte), Kabelabgang nach rechts (siehe Render + `SlabBatt_3S_pos.csv`).

## BOM (recherchiert 22.11.2026, netto ca.)

| Pos | Teil | MPN / Bezug | Preis | Quelle |
|---|---|---|---|---|
| Z1–Z3 | 3× Pouch LiPo ~22,5×50×6,5 mm, ≥1,0 Ah (3,7 V) **ODER** v6-Zellen 24,6×57×9 mm, 1,57 Ah | Zell-MPN nach Qualifizierung **\[U\]** (UN38.3/IEC 62133); Dichte-Referenz: Jauch LP906090JH (22,2 Wh) | 3–6 €/Zelle **\[U\]** | [DigiKey LP906090JH](https://www.digikey.de/en/products/detail/jauch-quartz/LP906090JH-PCM-2-WIRES-70MM/13540171) |
| PCM | 3S 12V 20A Li-ion (MUSS 4,2 V/Zelle sein, **kein** LiFePO4) | DALY 3S 12V 20A Li-ion (balanced); Billig-Alternative No-Name 3S 20A **\[U\]** | 8–24 € (DALY, je nach Ausführung) / 2–4 € **\[U\]** | [eBay-Listing DALY 3S 20A (GBP 20,99)](https://www.ebay.co.uk/itm/124966878775) · [eBay DALY 3S–20S ab $9,73](https://www.ebay.com/itm/235991858033) |
| F1 | Sicherung 5 A, 32 VDC, 1206, flink | Bourns **SF-1206F500-2** (V17-Fix: war fälschlich 050 = 0,5 A) | ~0,30–0,50 € | Bourns SF-1206F Datenblatt (LCSC/Mouser) |
| J1 | Pico-Lock-Header 6P, 2,0 mm, RA, SMD, Gold | Molex **205338-0006**; Gegenstück: Housing **205341-0006** + Crimps **205342** (Kabel 20–26 AWG, bis 6,5 A @ 20 AWG) | ~1 € **\[U\]** | [Molex Serie 205338](https://www.molex.com/en-us/products/series-chart/205338?sku=2053380006) · [Molex-PDF 987650-9061](https://www.content.molex.com/dxdam/a6/a6bde1f2-21f5-4180-95f1-7ce3369ee03e/987650-9061.pdf) |
| J2 | JST-XH 4-pol, THT | JST B4B-XH-A + Gehäuse XHP-4 | ~0,10 € **\[U\]** | JST-Standard |
| J3 | Stiftleiste 1×06, 2,54 mm | Standard (z. B. 2,54-mm-Wannenleiste) | ~0,10 € **\[U\]** | Standard |
| TH1 | Pack-NTC 10 kΩ, B3435 | Standard (z. B. NTC 10K B3435 mit Litzen) | ~0,20 € **\[U\]** | Standard |
| – | Platine 68×50 mm, 2 Lagen, schwarz, ENIG | JLCPCB/Eurocircuits-Äquivalent | ~1–3 € **\[U\]** | – |

**Summe Elektronik (ohne Zellen): ~10–27 €**, je nach PCM-Wahl; Zellen ~9–18 €. Gesamt ~20–45 € **\[U\]**.

## Montage

1. PCM-Modul **isoliert** auf die markierte Fläche kleben (Polyimid-Folie/Doppelklebeband), Litzen (0,25 mm²) an J3.
2. Zellen in Reihe (Nickel-Laschen), Laschen an TB1–TB4: B− (Z1−), B1 (Z1+/Z2−), B2 (Z2+/Z3−), B+ (Z3+).
3. NTC auf die Zellen kleben, Drähte an TH1/TH2.
4. F1 bestücken, J1-Kabel (Pico-Lock 6P) konfektionieren, Modul mit 4× M3 in die Alu-Wanne.

## Offene Punkte

1. **Hauptplatine hat seit V9 keinen J19 mehr** (mit dem Akku-Block entfernt). Anschluss-Optionen: (a) J19 (Molex Pico-Lock 205338-0006, Footprint `Connector_Molex` vorhanden) wieder vorsehen – Pinbelegung identisch zu J1; (b) an VSYS/Testpunkte (nur Entladen, ohne Lader U10 BQ25770G und U9 BQ34Z100 lädt nichts und es gibt keine Anzeige); (c) externes 12,6-V-Ladegerät. → Designentscheidung Fabian, siehe `research/BATTERIE_PCB.md`.
2. **Energiebudget:** 68×50×7 mm = 23,8 cm³ → bei 450–650 Wh/l nur **~11–15 Wh** (3 Zellen 22,5×50×6,5 ≈ 10–12 Wh). Die v6-Rechnung (~17 Wh) gilt für die größeren Zellen 24,6×57×9 mm (37,9 cm³, 460 Wh/l) – das Modul wird dann ~75×57×10,6 mm (PCB ragt seitlich über, Tray `Slab_Battery_3S_PH` ist 75,5×66,5 mm).
3. PCM-MPN fixieren (Li-ion 4,2 V/Zelle, ≥20 A kurzzeitig, Balance optional); Zellen nach UN38.3/IEC 62133-2 qualifizieren.
4. BAT_ID-Semantik klären (altes Netz BAT_ID war unbeschaltet; J1.4 + TP3 sind vorbereitet).
5. Auf der Hauptplatine unter dem Akku max. 1,0 mm Bauhöhe (v6-Vorgabe) – beim Wiedereinbau von J19 prüfen.

## Externe 48-V-Powerbank (nicht Teil dieser Platine)

Die externe 48-V-Dock-Powerbank (4S + Boost bzw. 12S direkt, ≥240 W Spitze, ~120 Wh) ist **kein PCB-Umfang** dieser Aufgabe – nur als kurzer Doku-Abschnitt in `research/BATTERIE_PCB.md` dokumentiert (Träger-Platinen-Konzept, keine Platine gebaut).
