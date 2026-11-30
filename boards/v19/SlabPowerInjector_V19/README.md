# SlabPowerInjector_V19 (Rev V25) – Mid-Stack 48V Einspeise-Interposer

4-Lagen-Hochstrom-Interposer (`60,0 × 28,0 mm` Stapelkontur + `10,0 mm` seitliche Einspeisezunge rechts, **2 oz Außenlagen `F.Cu`/`B.Cu`, 1 oz Innenlagen `In1.Cu`/`In2.Cu`**) zur Zwischen-Einspeisung einer neuen `+48V`-Sektion im Slab-Stapel. Komplett überarbeitet nach Audit `docs/tool_v24/PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md` §3.2 & §4.

## 1. Behobene Mängel & ehrliche Spezifikation (V25)

1. **Keine falsche Behauptung „galvanisch getrennt“:**
   - **Wahrheit:** Nur die **`+48V`-Plusleitung** ist nach unten unterbrochen (`J4` auf `B.Cu` ist **DNP** mit unbeschalteten Pads, damit zwei 48-V-Netzteile sich nicht gegenseitig rückspeisen).
   - **Gemeinsamer Bezugspunkt `GND`:** Da alle 40 `GND`-Pins des SEARAY-Datensteckers (`J1 ↔ J2`) durchgehen und die Slabs/Docks Power-Masse mit Signal-Masse verbinden, besitzen oberes und unteres Segment ein **gemeinsames `GND`-Bezugspotenzial** (keine galvanische Trennung! Verwende Netzteile mit potenzialfreiem Sekundärausgang ohne geerdeten Minuspol, um Ausgleichsströme über SEARAY-GND zu vermeiden).
2. **Echter Samtec `UMPS-04-05.5-G-V-S-W-TR` Footprint (`2,00 mm` Raster, 4 Blades + Weld-Tabs):**
   - Pins `1+2 = +48V_UP`, Pins `3+4 = GND`, je Pol **22× `0,60 / 0,30 mm` Vias** und direkter `6,5 mm` kurzer Parallel-Kupferpfad zu `J5` (`< 0,3 mΩ` statt der früheren 17,7-mm-Schleife).
3. **7,0-mm-Stapelspalt-Geometrie & Einspeisestecker (`J5`):**
   - Der freie Spalt zwischen `F.Cu` des Interposers und der Unterseite des darüberliegenden Slabs beträgt **`7,0 mm`** (`SEAF-05.0 + SEAM-02.0 = 7,0 mm` bzw. `UMPS-05.5 + UMPT-01.5 = 7,0 mm`). Der frühere `XT60PW-M` (~8,1 mm Bauhöhe mitten im Stapel) kollidierte mit dem oberen Slab.
   - **V25-Lösung:** Rechtwinkliger **`AMASS XT30PW-M`** (`5,20 mm` Gehäusehöhe `< 7,0 mm` Spalt!) auf einer seitlichen `10 mm`-Zunge rechts außerhalb des M2,5-Lochbilds, mit über `x = 70 mm` hinausragendem Steckgesicht:
     - **Mit gestecktem `XT30`:** Dauerstrom nach AMASS-Datenblatt **15–20 A (`720–960 W` @ 48 V)**. *Wichtig im Gehäuse/CAD:* Falls das `157 × 119 mm` Slab über `x = 70 mm` hinausragt, muss an der Kante eine Aussparung für die ~6,5 mm hohe Gegenbuchse `XT30U-F` vorgesehen werden - andernfalls Option B nutzen:
     - **Option B (Direktlötung im 7,0-mm-Spalt bis 24–28 A):** `XT30PW-M` weglassen und `AWG12`-Silikonlitzen flach (`< 2,5 mm` Bauhöhe) direkt in die `Ø 1,9 mm` PTH-Pads von `J5` einlöten → schöpft das volle Samtec-`UMPS-04`-Rating (**24–28 A Dauerstrom**) kollisionsfrei im 7,0-mm-Spalt aus.

## 2. Verifikation (V25)

- **KiCad 10 ERC (`SlabPowerInjector_V19.kicad_sch`):** `348` Errors, `368` Warnings
- **KiCad 10 DRC (`--severity-all --schematic-parity --refill-zones`, `hole_clearance: error`):** `23` Verstöße, `0` unverbunden, `184` Parity-Fehler
- **`drclite.py` (`0,15 mm`):** `10` Verstöße, `0` offene Netze
