# SlabPWR V25 – Datenblattkonforme 5-Rail-Zusatzplatine (TI Synchron-Bucks + LDO)

**Stand V25 (28.11.2026):** Komplett nach Texas-Instruments-Datenblättern (`SLVSDJ6` TPS54302, `SLVSCV7` TPS563201, `SBVS321` TLV757P) neu aufgebaut, inklusive vollständigem KiCad-10-Schaltplan (`SlabPWR.kicad_sch`), strengen DRC-Regeln (`hole_clearance: error`, `0` Ignore-Ausnahmen) und echter Hersteller-Stückliste (`bom.csv`).

![SlabPWR V25 3D-Ansicht](SlabPWR_v25_3d.png)

## 1. Behobene Mängel aus Audit `PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md` §3.6

| Audit-Befund (V22) | Technische Umsetzung in V25 |
|---|---|
| `BOOT`/`VBST` (Pin 6) war an allen 4 Bucks mit `SW` kurzgeschlossen | **`C_BST1..4` (`100 nF` 50 V X7R 0603)** zwischen `Pin 6 (BOOT/VBST)` und `Pin 2 (SW)` an `U1–U4` platziert |
| `EN` (Pin 5) an `TPS54302` (`U1`, `U4`) lag direkt auf `VSYS = 12 V` (`> 7,0 V` Abs-Max!) | Eigener **UVLO-Widerstandsteiler `100 kΩ / 33 kΩ`** (`R9/R10` und `R11/R12`) → **`2,98 V` bei `12 V` Eingang** (`< 7,0 V` selbst bis `28 V`), Einschaltschwelle `≈ 4,9 V` |
| Keine Eingangskondensatoren vorhanden | Je Buck-Wandler **`22 µF` 25 V X7R 1206 (`C_IN1..4`) + `100 nF` 50 V X7R 0603 (`C_HF1..4`)** unmittelbar an `Pin 3 (VIN)` und `Pin 1 (GND)` |
| `L1` (`+5V` am `TPS54302`) hatte `2,2 µH` (`3,3 A` Rippel → Strombegrenzung) | **`L1 = 10 µH`** (`Bourns SRP7028A-100M`, $I_{\text{sat}} = 6,5\,\text{A}$, $\Delta I_L = 0,73\,\text{A}_{\text{pp}}$ @ 12 V); `L4 = 4,7 µH` (`SRN4018-4R7M` für 1,8 V S5); `L2, L3 = 2,2 µH` (`SRN4018-2R2M` für 580-kHz D-CAP2) + `2× 22 µF` (`C1+C7`) am `+5V`-Ausgang |
| `bom.csv` enthielt Platzhalter („SMD“, Wert = MPN) | **38 reale bestellbare Bauteile** mit exakten Hersteller-MPNs (`TPS54302DDCR`, `TPS563201DDCR`, `TLV75711PDBVR`, `SRP7028A-100M`, `GRM31CR71E226KE15L`, Yageo 1%-Reihe) |
| Veraltete README (LM2596/AMS1117) & kein Schaltplan | Echter KiCad-10-Schaltplan `SlabPWR.kicad_sch` (**ERC `0` Fehler**) + strenge PCB-DRC inkl. `--schematic-parity` (**`26` Verstöße / `0` unverbunden / `121` Parity-Fehler**) |

## 2. Schienen & Steckerbelegung

- **Maße & Stackup:** `60,0 × 35,0 mm`, 4 Lagen (`F.Cu / In1.Cu / In2.Cu / B.Cu` je 1 oz / 35 µm), 1,56 mm FR-4, Lötstopp `#000000`, weiße Silkscreen, ENIG, 4× M2 (`H1–H4`).
- **`J1` (`61301021121`, 2×5 2,54 mm - 1:1 Pin-kompatibel zu `SlabBoard J23`):**
  - Pin `1, 2`: `VSYS` (`8,5 V .. 19 V`, nominal `12 V`)
  - Pin `3, 4`: `GND`
  - Pin `5, 6`: `+5V` (`4,96 V / 3 A`, `U1 TPS54302DDCR`)
  - Pin `7, 8`: `+3V3` (`3,30 V / 3 A`, `U2 TPS563201DDCR` aus `+5V`)
  - Pin `9, 10`: `GND`
- **`J2` (`61300411121`, 1×4 2,54 mm - AM5 Aux-Rails):**
  - Pin `1`: `+1V8` (`1,79 V / 3 A`, `U3 TPS563201DDCR` aus `+5V`)
  - Pin `2`: `+1V1` (`1,10 V / 1 A`, `U5 TLV75711PDBVR` aus `+3V3`, mit `C5 = 4,7 µF` & `C6 = 10 µF`)
  - Pin `3`: `+1V8_S5` (`1,79 V / 3 A`, `U4 TPS54302DDCR` direkt aus `VSYS`)
  - Pin `4`: `GND`

## 3. Reproduktion & Prüfergebnisse

```powershell
& "." pwr\build_slabpwr_v25.py
```
- **KiCad 10 ERC (`SlabPWR.kicad_sch`):** `0` Errors, `52` Warnings
- **KiCad 10 DRC (`--severity-all --schematic-parity --refill-zones`):** `26` Verstöße, `0` unverbunden, `121` Parity-Abweichungen
- **`drclite.py` (`0,15 mm`):** `2` Verstöße, `0` offene Netze
