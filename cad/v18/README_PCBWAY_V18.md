# SlabBoard V18 – Kantige Stealth-Gehäuse mit Luft-Kästchen (PCBWay / JLCPCB)

Stand: 23.11.2026 (`cad/v18/`) · Erstellt von `cad-cases`  
Alle **12 Gehäuse-STLs (& `.obj`)** in diesem Verzeichnis sind **100 % geschlossene 3D-Druck-/CNC-Meshes (`is_manifold: true`, 0 nicht-mannigfaltige Kanten/Vertices, Maßstab 1:1 in Millimetern)** und setzen alle V18-Vorgaben 1:1 um:

- **Keine IP-Wasserdichtheit als Ziel - maximaler Luftstrom & Servicebarkeit:** Das Attribut `is_manifold` („wasserdichtes Mesh“) bezieht sich ausschließlich auf die fehlerfreie 3D-Druck-/CNC-Slicer-Geometrie. Physisch sind alle Gehäuse bewusst **offen belüftet über die kantigen Luft-Kästchen** (keine unnötigen Dichtlippen!) und komplett schraubbar.
- **Schrauben statt Klick-Verbindungen (0 Snap-Fit-Clips):** Alle Gehäuse (Slab, Slab Mini, SlabDock, Slab Max, GPU-Dock Single & Dual) werden über **schwarz brünierte, versenkte ISO-10642-M3-/M2,5-Schrauben** durch integrale Eck-Gussets und **Ruthex-M3×5,7-Gewindeeinsätze** stabil verschraubt (Oberteil ↔ PCB-Standoffs ↔ Unterteil). Gestapelte Geräte werden über präzise Zentrierkanten, **Neodym-Führungsmagnete** und optionale Sicherungsschrauben arretiert - niemals wackelige Klick-Nasen.
- **Geschlossene, markante Flush-Shutter-Schutzklappen:** Alle `SlabLink_V17`- & verdeckten OCuLink-Schnittstellen sitzen unter **bündigen, federbelasteten Schutzklappen in Gehäusefarbe mit 0,3-mm-Haarfuge** (bei Nichtbenutzung ist kein offenes Steckerloch sichtbar).
- **Kantige Luft-Kästchen & echte `Noctua chromax.black`-Lüfter:** Eingelassene rechteckige Lamellen-Kästchen (Front, Heck & Seiten) - **kein** offenes rundes Lüfterloch im Deckel, **kein** blankes Kupfer außen sichtbar. Innen arbeiten **schwarz eloxierte Kühlkörper (`#101012`)** und echte **`Noctua chromax.black`**-Lüfter (`NF-A12x25 PWM chromax.black.swap`, `NF-A9x14 HS-PWM chromax.black.swap`, `NF-A8 PWM chromax.black.swap`); 40-mm-Lüfter (`NF-A4x10`/`A4x20`) sitzen 100 % unsichtbar tief hinter den dunklen Luft-Kästchen-Blenden.
- **100 % versteckte Stapel-Verbindung (keine äußeren Kabel):**
  - **GPU-Dock Single & Dual V100 SXM2:** Der **Slab V18 (`206 × 125 × 22 mm`)** sitzt bündig **OBEN DRAUF** in der `0,8 mm` tiefen kantigen Aufnahmestufe.
  - **Slab Max V18 (`206 × 125 × 54 mm`):** Sitzt flach/bündig **OBEN AUF** dem Slab V18 (`206 × 125 × 22 mm`) → kompakter `206 × 125 × 78,5 mm` Monolith (Bohrungen exakt auf `SlabMax_V100_SXM2` `188 × 110 mm` abgestimmt: `±88 / ±49 mm` PCB, `-54/+18 × -35/+13 mm` SXM2-Heatsink).
  - **Slab Mini V18 (`128 × 125 × 32 mm`):** Kantiges Gehäuse für vorgefertigte **ASRock 4X4 / Mini-STX-Boards** (z. B. 4X4-8840U / DeskMini X600) mit Top- & Seiten-Luft-Kästchen.

---

## 1. Übersicht der 12 exportierten V18-STLs (`cad/v18/`)

| STL-Datei (& `.obj`) | Baugruppe | Außenmaße (B × T × H) | Min. Wand / Boden | Zugehörige Platine / Verschraubung |
|---|---|---:|---:|---|
| **`Slab_V18_Bodenplatte.stl`** | Slab V18 Compute Node (Boden) | **206,0 × 125,0 × 4,0 mm** | 2,5 / 2,2 mm | `SlabBoard_v13` + `SlabLink_V17`, 4× M3 Eck-Ruthex + 4× PCB-Dome |
| **`Slab_V18_Deckel.stl`** | Slab V18 Compute Node (Deckel) | **206,0 × 125,0 × 18,0 mm** *(Gesamt **22,0 mm**)* | 2,5 / 2,0 mm | Rechtes Luft-Kästchen (22 Lamellen, stealth-schwarz), 4× M3-Senkkopf, Flush-Shutter |
| **`Slab_Mini_V18_Bodenplatte.stl`** | Slab Mini V18 (ASRock 4X4, Boden) | **128,0 × 125,0 × 4,0 mm** | 2,5 / 2,2 mm | ASRock 4X4 / Mini-STX (`110 × 117,5 mm`), 4× M3 PCB + 4× M3 Eck-Ruthex |
| **`Slab_Mini_V18_Deckel.stl`** | Slab Mini V18 (ASRock 4X4, Deckel) | **128,0 × 125,0 × 28,0 mm** *(Gesamt **32,0 mm**)* | 2,5 / 2,4 mm | Top- & Seiten-Luft-Kästchen, 4× M3-Senkkopf, ASRock-I/O |
| **`SlabDock_V18_Unterteil.stl`** | SlabDock V18 Tisch-Dock (Wanne) | **218,0 × 137,0 × 10,5 mm** | 3,0 / 2,5 mm | Tisch-Dock mit linkem Luft-Kästchen (18 Lamellen), 4× M3 PCB + 4× M3 Eck-Ruthex |
| **`SlabDock_V18_Oberteil.stl`** | SlabDock V18 Tisch-Dock (Deck) | **218,0 × 137,0 × 5,5 mm** *(Gesamt **16,0 mm**)* | 3,0 / 2,5 mm | `206,6 × 125,6 × 0,5 mm` Slab-Zentrierfalz, 4× M3-Senkkopf, Flush-Shutter |
| **`Slab_Max_V18_Unterteil.stl`** | Slab Max V18 GPU-Modul (Wanne) | **206,0 × 125,0 × 26,0 mm** | 2,8 / 2,5 mm | `SlabMax_V100_SXM2` (`188 × 110 mm`, M3 exakt bei `±88/±49` & `-54/+18 × -35/+13`) |
| **`Slab_Max_V18_Oberteil.stl`** | Slab Max V18 GPU-Modul (Deckel) | **206,0 × 125,0 × 28,0 mm** *(Gesamt **54,0 mm** auf Slab)* | 2,8 / 2,5 mm | Vertikale Front-/Heck-Luft-Kästchen (34 Lamellen), 4× M3-Senkkopf, Flush-Shutter |
| **`GPU_Dock_Single_V18_Unterteil.stl`** | GPU-Dock Single V100 SXM2 (Wanne) | **236,0 × 172,0 × 32,0 mm** | 3,0 / 3,0 mm | `SlabGPU_V100_SXM2_Single` (`165 × 105 mm`, M3 exakt bei `±76/±46` & `-45/+27 × -34/+14`), Front/Heck/Seiten-Luft-Kästchen |
| **`GPU_Dock_Single_V18_Oberteil.stl`** | GPU-Dock Single V100 SXM2 (Deckel) | **236,0 × 172,0 × 29,2 mm** *(Gesamt **62,0 mm**)* | 3,0 / 3,0 mm | Front/Heck/Seiten-Luft-Kästchen + obere `206,6×125,6 mm` Slab-Aufnahme + Flush-Shutter |
| **`GPU_Dock_Dual_V18_Unterteil.stl`** | GPU-Dock Dual V100 SXM2 (Wanne) | **246,0 × 218,0 × 40,0 mm** | 3,0 / 3,0 mm | `SlabGPU_V100_SXM2_Dual` (`195 × 175 mm`, M3 exakt bei `±91/±81` & `-54/+18 × ±19/±67`), Dual-Tier Front/Heck/Seiten-Luft-Kästchen |
| **`GPU_Dock_Dual_V18_Oberteil.stl`** | GPU-Dock Dual V100 SXM2 (Deckel) | **246,0 × 218,0 × 33,2 mm** *(Gesamt **74,0 mm**)* | 3,0 / 3,0 mm | Dual-Tier Luft-Kästchen + obere `206,6×125,6 mm` Slab-Aufnahme + Flush-Shutter |

---

## 2. Empfohlene Fertigung & Hardware (Privatbestellung bei JLCPCB / PCBWay)

- **3D-Druck (Empfehlung Prototyp #1):** **MJF Nylon PA12 Black (Dyed Black / Vapor Smoothed)** - hitzebeständig bis ~175 °C HDT, verzugsfrei für die eingelassenen Luft-Kästchen und **Ruthex RX-M3×5,7** Gewindeeinsätze (`Ø 4,0 mm` Kernloch).
- **CNC-Fräsen (Premium-Unibody):** **Aluminium 6061-T6, Bead Blasted + Matte Black Anodized** (ISO 2768-m).
- **Schrauben:** Schwarze **ISO 10642 / DIN 7991 M3 × 10 mm Senkkopf** (Gehäusedeckel) + **M3 × 6 mm** (PCB-Standoffs) + **M3 × 25 mm** (SXM2-Heatsinks) - **keine Klick-Verbindungen**.
- **Lüfter (100 % Stealth-Schwarz):** **`Noctua NF-A12x25 PWM chromax.black.swap`** / **`NF-A9x14 HS-PWM chromax.black.swap`** / **`NF-A8 PWM chromax.black.swap`** in den GPU-Docks & Slab Max; interne 40-mm-Lüfter (`NF-A4x10`/`A4x20`) 100 % unsichtbar tief hinter den dunklen Blenden.
- **Einzelbilder (2560 × 1440):** `out/v18/parts/Part_01_Slab_V18.png` .. `Part_08_Komplette_V18_Familie.png`.
- **Verifikationsbericht:** `cad/v18/stl_verification_report.json`.
