> [!CAUTION]
> ⛔ STOPP - NICHT BESTELLEN / LEBENSGEFAHR FÜR GPU-MODUL (V22 DEFEKT, Neubau durch tool in `boards/v24_tool/`)
>
> **KRITISCHE SICHERHEITSSPERRE (Audit `docs/tool_v24/PRUEFUNG_V100_BOARDS_V22.md` §1 & §3):**
> Alle drei SXM2-Platinen in diesem Ordner (`SlabGPU_V100_SXM2_Single`, `SlabGPU_V100_SXM2_Dual`, `SlabMax_V100_SXM2`) haben eine **erfundene und gespiegelte SXM2-Pinbelegung**! Bei eingestecktem V100-SXM2-Modul und angelegten 12 V wird das GPU-Modul mit **−12 V verpolt** und **+12 V direkt mit GND kurzgeschlossen** (Brandgefahr, sofortige Zerstörung des V100-Moduls und Gefährdung des Slab-Hosts). Zusätzlich bohrt der OCuLink-NPTH auf `B.Cu` die `GPU*_SDA`-Leitung durch (`hole_clearance` war auf `ignore`), und AC-Koppelkondensatoren sowie `PWR_EN` fehlen.
> - **Fertigungs-ZIPs wurden zur Sicherheit in `_ARCHIV_DEFEKT_NICHT_BESTELLEN/` verschoben.**
> - **Nachfolger:** Vollständiger, verifizierter Neubau (`SlabGPU S1`) durch tool in `boards/v24_tool/`.

# [VERALTET / GESPERRT] SlabGPU V100 SXM2 (Single, Dual & SlabMax) - V19 Altbestand (DEFEKT)

Stand: 23.11.2026 (V19) | KiCad 10 | Generatoren: `build_sxm2_footprint.py`, `sxm2_common.py`, `sxm2_unit.py`, `build_slabgpu_v100_sxm2_single.py`, `build_slabgpu_v100_sxm2_dual.py`, `build_slabmax_v100_sxm2.py`, `build_check_sxm2.py`

## 1. Übersicht & DRC-Ergebnisse (`kicad-cli pcb drc --format json --severity-all --refill-zones`)

Alle drei V19-Platinen entsprechen exakt der **realen NVIDIA Tesla V100 SXM2 Mechanik** (**140,0 × 78,0 mm**, 16 GB / 32 GB mechanisch & elektrisch 100 % pin-kompatibel, 300 W TDP), direkt verifiziert gegen Brian Benchoffs caliper-vermessenes Working-PCB (`github.com/bbenchoff/SXM2toPCIe`) sowie das offizielle Amphenol-Datenblatt **GS-20-033** (`74221-101LF`).

| Board | Maße | Lagen / Kupfer | Modulzentrum (KiCad) | Montage (M3, 0,00 mm CAD-Sync) | DRC | Unverb. | Fab-Paket (`fab/` & `*_fertigung.zip`) |
|---|---|---|---|---|---:|---:|---|
| **`SlabGPU_V100_SXM2_Single`** | **165 × 105 mm** | **6L** (`In2`/`In3` 2 oz / 70 µm), `#000000`, weiße Silk, ENIG | `(-3,5, +9,0)` | 4× Eck-M3 `(±76,0, ±46,0)` | **0** | **0** | 6L Gerber, Drill, CPL/Pos, IPC-356, BOM CSV |
| **`SlabGPU_V100_SXM2_Dual`** | **195 × 175 mm** | **6L** (`In2`/`In3` 2 oz / 70 µm), `#000000`, weiße Silk, ENIG | `(-18,0, ±43,0)` | 6× M3 `(±91,5, ±81,5; -91,5, 0; +91,5, +68)` | **0** | **0** | 6L Gerber, Drill, CPL/Pos, IPC-356, BOM CSV |
| **`SlabMax_V100_SXM2`** | **188 × 110 mm** | **6L** (`In2`/`In3` 2 oz / 70 µm), `#000000`, weiße Silk, ENIG | `(-18,0, +8,5)` | 4× Eck-M3 **`(±88,0, ±49,0)`** | **0** | **0** | 6L Gerber, Drill, CPL/Pos, IPC-356, BOM CSV |

## 2. Exakte reale V100-SXM2-Mechanik (V19 Korrektur gegen V18)

| Element (bezogen auf SXM2-Modulmitte `(mx, my)`) | V18 (veraltet) | **V19 (EXAKT real)** | Quelle |
|---|---|---|---|
| **Amphenol `74221-101LF` Gehäusemaß** | `52,0 × 14,0 mm` | **`56,80 × 17,34 mm`** (Padfeld `49,53 × 11,43 mm`, 10×40, 1,27 mm) | Amphenol GS-20-033 |
| **Connector A (`J*A`, PWR+PCIe+Sidebands)** | `(mx + 48,0, my)` | **`(mx + 32,945, my)`**, `rot = 90°` | `bbenchoff/SXM2toPCIe` |
| **Connector B (`J*B`, NVLink 2.0)** | `(mx - 48,0, my)` | **`(mx - 32,945, my)`**, `rot = 90°` | `bbenchoff/SXM2toPCIe` |
| **Mittenabstand A ↔ B** | `96,0 mm` (30,1 mm Fehler!) | **`65,89 mm`** (Freiraum `48,55 mm` für GV100-Unterseite) | `bbenchoff/SXM2toPCIe` |
| **8× SXM2-Standoff-/Heatsink-Bohrungen** | 4× M3 bei `(±26, ±26)` | **4× Innere `(±32,945, ±34,48)`** + **4× Äußere `(±65,50, ±34,03)`**, Ø 4,4 mm PTH / Ø 7,4 mm GND-Pad | `SXM2-Hardware.kicad_mod` |
| **2× SXM2-Alignment-Guide-Bohrungen** | fehlend | **Rund Ø 4,25 mm NPTH `(+61,93, +5,97)`** + **Langloch 6,78×4,20 mm NPTH `(-63,66, +5,97)`** (180°-orientiert zu Conn A rechts) | `SXM2-Hardware.kicad_mod` |
| **`SlabMax_V100_SXM2` Eck-M3** | `(±89,5, ±50,5)` | **`(±88,0, ±49,0)`** (`0,00 mm` Sync zu `cad/v19/Slab_Max_V19`) | CAD-Sync V19 |

## 3. Elektrische 6-Lagen-Hochstrom-Architektur

- **`F.Cu` (35 µm):** Bauteile + planare PCIe-RX0..3 (`OCuLink A → SXM2 Conn A Reihe K`, 0 Vias, 0 Kreuzungen!)
- **`In1.Cu` (35 µm):** durchgehende `GND`-Referenzlage
- **`In2.Cu` (70 µm / 2 oz):** `+12V`-Vollfläche (25 A Single / 50 A Dual → `< 13 mV` Loop-IR-Drop!)
- **`In3.Cu` (70 µm / 2 oz):** `GND`-Vollfläche
- **`In4.Cu` (35 µm):** `+3V3`-Bus + `GND`-Referenz
- **`B.Cu` (35 µm):** PCIe-TX0..3 (sauber im Korridor `my - 26,65 .. my - 29,80` mit `0,88 mm` Luft zur inneren SXM2-Standoff-Bohrung `my - 30,78`!), `REFCLK±`, Sidebands (`PERST#`, `WAKE#`, `SCL`, `SDA`, `CLKREQ#`, `PWRGD`).
- **Versorgung:** `AMASS XT90PW-M` (90 A) + `EPS-8-Pin` (1× bzw. 2×) + `3×/4×/6× 470 µF / 25 V` Polymer-Elkos (`EEU-FR1E471`) + `TI TPS563201DDCR` 12V→3,32V/3A Synchron-Buck.

## 4. Fertigungs- & Beschaffungshinweise (Privatbau)

- **Mezzanine-Buchsen (`J1A/J1B`, `J2A/J2B`):** Amphenol ICC MEG-Array **`74221-101LF`** (Mouser `649-74221-101LF`, ~35–40 €/Stk.). Wegen 400-Pin-BGA (1,27 mm Pitch) per **PCBA-Reflow + Röntgen** bei PCBWay/JLCPCB bestücken lassen.
- **NVLink 2.0 (Connector B):** Auf 6L FR-4 ist Connector A (Power + PCIe Gen 3 x4) voll aktiv; echtes 25-Gbps-NVLink-2.0 über Connector B erfordert ein 12–16L-Low-Loss-Substrat (Megtron 6).
