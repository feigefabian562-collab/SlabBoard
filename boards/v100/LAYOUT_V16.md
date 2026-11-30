# SlabGPU_V100 & SlabGPU_V100_Dual - Layout-Dokumentation V16 (4 Lagen, PCIe-Karten-Alternative)

> **[!IMPORTANT] V17-Architekturhinweis (22.11.2026):**
> Fabian nutzt die **puren NVIDIA Tesla V100 SXM2 Server-Module (140 × 78 mm)** statt 268 mm langer PCIe-x16-Grafikkarten.
> - **Neues V17-Hauptdesign für SXM2-Module:** siehe **`boards/v100_sxm2/SlabGPU_V100_SXM2_Single/`** (165 × 105 mm, 6L 2 oz, DRC 0/0) und **`boards/v100_sxm2/SlabGPU_V100_SXM2_Dual/`** (195 × 175 mm, 6L 2 oz, DRC 0/0) sowie `boards/v100_sxm2/README.md`!
> - Die Platinen in diesem Ordner (`boards/v100/`) bleiben als verifizierte 4-Lagen-PCIe-x16-Slot-Alternative (DRC 0/0) erhalten. *Hinweis aus dem V17-Audit (`fc-gpu`):* Vor einer eventuellen Fertigung der PCIe-Slot-Variante muss in `v100_unit.py` noch die Zuordnung `OCuLink A (RX) → Slot B (PET/Card-RX)` und `OCuLink B (TX) → Slot A (PER/Card-TX)` getauscht sowie der lineare `TLV1117-3.3` durch den `TPS563201`-Buck aus `boards/v100_sxm2/` ersetzt werden.

Stand: 22.11.2026 | KiCad 10 | Generatoren: `v100_common.py`, `v100_unit.py`, `build_slabgpu_v100.py`, `build_slabgpu_v100_dual.py`, `build_check.py`

## 1. Gemessene DRC-Ergebnisse (`kicad-cli pcb drc --format json --severity-all --refill-zones`)

| Board | Maße | Lagen | Vorher (V15, 2L) | V16 (4L) | Fab-Daten (4L Gerber/Drill/Pos/IPC/ZIP) |
|---|---|---:|---:|---:|---|
| **SlabGPU_V100** | 160 × 130 mm | 4 | 171 Verstöße / 39 unverbunden | **0 Verstöße / 0 unverbunden** | neu exportiert (`F.Cu, In1.Cu, In2.Cu, B.Cu`) |
| **SlabGPU_V100_Dual** | 210 × 150 mm | 4 | 489–638 Verstöße / 109–129 unverbunden | **0 Verstöße / 0 unverbunden** | neu exportiert (`F.Cu, In1.Cu, In2.Cu, B.Cu`) |

## 2. 4-Lagen-Stackup & Impedanz-Referenz

- **Gesamtdicke:** 1,6 mm FR4, **Lötstoppmaske:** Schwarz (`#000000`), **Bestückungsdruck:** Weiß, **Oberfläche:** ENIG.
- **Lagenaufbau:**
  1. `F.Cu` (35 µm): SMD-Bauteile, PCIe `RX0±..RX3±` (**100 % planar, 0 Vias, 0 Kreuzungen**), lokale Pad-Anbindungen.
  2. `In1.Cu` (35 µm): **durchgehende `GND`-Referenzfläche** (0,20 mm Prepreg unter `F.Cu`). Alle 71 GND-Pins je PCIe-Slot (`J1`/`J11`) sowie alle 14 Signal-GND-Pins und 4 Schirm-Pads (`SH`) je OCuLink-Buchse (`J2`/`J12`) sind unmittelbar per Via an `In1.Cu` angebunden.
  3. `In2.Cu` (35 µm): `+12V`-Leistungszone im unteren Versorgungsbereich (`y < -22 mm`) + 2,0 mm `+12V`-Bus zum Slot (`B1–B3`, `A2–A3`) und Lüfter, `+3V3`-Verteilung, sowie **`GND`-Fläche** (Priorität 0) im gesamten PCIe-Routing-Bereich als unmittelbare Referenzebene über `B.Cu` (0,20 mm Prepreg).
  4. `B.Cu` (35 µm): PCIe `TX0±..TX3±` (gestaffelte Ausfädel-Vias, 0,50 mm Spaltenraster), `REFCLK±`, Sidebands (`PERST#`, `WAKE#`, `SCL`, `SDA`), LED/TP-`+3V3`.
- **PCIe-Leiterbahnen:** 0,20 mm Breite über 0,20 mm FR4-Prepreg (εr ≈ 4,1) ergibt ~90–95 Ω differenzielle Impedanz (PCIe-Gen3/4-Zielbereich 85–100 Ω).

## 3. PCIe-x16-CEM-Pinout-Prüfung & V15-Lane-Fix

Alle Steckerpositionen, Außenmaße und der V15-Lane-Fix (**Device-Seite OCuLink: A = RX, B = TX**, da das SFF-8611-Kabel Host↔Device kreuzt) wurden beibehalten und gegen PCIe CEM geprüft:

| Funktion | PCIe-x16-Slot (`J1`/`J11`) | OCuLink 4i (`J2`/`J12`, Device) | Prüfung gegen PCIe CEM / SFF-8612 |
|---|---|---|---|
| **+12V** | `B1, B2, B3, A2, A3` | - (extern über XT60 `J3`/`J13` + EPS-8-Pin `J4`/`J14`) | ✔ CEM-konform (bis 75 W Slot + EPS-8-Pin direkt zur V100) |
| **+3,3V / +3,3Vaux** | `B8, A9, A10` (+3,3V), `B10` (+3,3Vaux) | - (lokaler LDO `U1` TLV1117-3.3) | ✔ CEM-konform (`B10` auf `+3V3` bei aktivem Dock üblich) |
| **GND** | 35× A-Reihe (`A1`..`A82`), 34× B-Reihe (`B4`..`B80`), `S1`, `S2` | `A2,A5,A8,A11,A14,A17,A20`, `B2,B5,B8,B11,B14,B17,B20`, 4× `SH` | ✔ CEM- & SFF-8612-konform; `A1` (`PRSNT1#`) auf GND |
| **PRSNT1# / PRSNT2#** | `A1` = GND (`PRSNT1#`); `B17` (x1), `B31` (x4, in V16 ergänzt), `B48` (x8), `B81` (x16) → `PRSNT2#` mit 4,7 kΩ Pull-up (`R6`/`R16`) | `A13` = `CPRSNT#` über 0 Ω (`R5`/`R15`) auf GND | ✔ CEM-konform (x1/x4/x8/x16-Karten ziehen `PRSNT2#` auf Low) |
| **REFCLK± (100 MHz)** | `A13` (`REFCLK+`), `A14` (`REFCLK-`) | `B12` (`REFCLK+`), `B13` (`REFCLK-`) | ✔ CEM- & SFF-8612-konform |
| **PERST#** | `A11` | `A12` (+ 10 kΩ Pull-down `R1`/`R11` auf GND) | ✔ CEM- & SFF-8612-konform |
| **WAKE#** | `B11` | `B10` (+ 10 kΩ Pull-up `R2`/`R12` auf `+3V3`) | ✔ CEM- & SFF-8612-konform |
| **SMBus (SCL/SDA)** | `B5` (`SMCLK`), `B6` (`SMDAT`) | `A9` (`SCL`), `A10` (`SDA`) (+ je 2,2 kΩ Pull-up `R3/R4`) | ✔ CEM- & SFF-8612-konform |
| **PCIe PETp/n (Host→GPU)** | `B14/15` (L0), `B19/20` (L1), `B23/24` (L2), `B27/28` (L3) | `B3/4` (L0), `B6/7` (L1), `B15/16` (L2), `B18/19` (L3) | ✔ V15-Fix beibehalten (`B=TX` am Device → `PET` am Slot) |
| **PCIe PERp/n (GPU→Host)** | `A16/17` (L0), `A21/22` (L1), `A25/26` (L2), `A29/30` (L3) | `A3/4` (L0), `A6/7` (L1), `A15/16` (L2), `A18/19` (L3) | ✔ V15-Fix beibehalten (`A=RX` am Device ← `PER` am Slot) |

*Hinweis zu AC-Koppelkondensatoren:* Auf dem passiven Dock sind keine zusätzlichen Serienkondensatoren in den Datenleitungen erforderlich - `PETp/n` (Host-TX) ist bereits auf dem SlabBoard (`C300–C307`) AC-gekoppelt, `PERp/n` (GPU-TX) auf der Tesla-V100-Karte selbst.

## 4. Wesentliche V16-Korrekturen gegenüber V15

1. **V15-Row-A/B-Koordinatenfehler an `J2`/`J12` behoben:** Nach dem V15-Netztausch waren in `v100_unit.py` die X-Koordinaten `-67.115` (Reihe A) und `-69.76` (Reihe B) vertauscht geblieben → alle Pad-Koordinaten werden nun direkt über `padpos(fp, name)` aus den platzierten Footprints abgefragt.
2. **Parallele Dual-Slots (`SlabGPU_V100_Dual`):** `yoff` (`-20,32 mm` / `+20,32 mm`, Slotabstand 40,64 mm) wird nun konsistent auf Footprints, Leiterbahnen und Vias angewendet; der zweite Slot speist `+12V` sauber über den linken Bus (`pow_x = -86 mm`), während der rechte Lüfter `J15` über `fan_pow_x = +86 mm` versorgt wird.
3. **4-Lagen-Umstellung & `pads_net`-Fix:** Alle gleichnamigen Pads (4× `SH` an OCuLink, Pin 2 + Tab am SOT-223 `U1`) erhalten korrekt ihr Netz.
4. **Geometrie-/DRC-Fixes:** `R1–R4` kollisionsfrei unterhalb `J1`/`J11`, `R6`/`R16` oberhalb `J1`-Courtyard, `D1/D2` im Dual-Dock bei `y = -67 mm` frei von `J3`/`J13`, `S2`-Pad an der platzierten `J1`/`J11`-Instanz auf `1,95 mm` Breite getrimmt (sauberer Abstand zur NPTH-Bohrung bei `x = 43,298 mm`), `build_check.py` um `In1.Cu` und `In2.Cu` für den 4L-Gerber-Export erweitert.
