# SlabBoard V17 – Druck- & CNC-fertige 3D-Gehäuse (PCBWay / JLCPCB Bestellanleitung)

Stand: 22.11.2026 (`cad/v17/`) · Erstellt von `cad-cases`  
Alle 9 Gehäuse-Bauteile in diesem Ordner sind **100 % wasserdichte (Manifold) STL- & OBJ-Dateien im Maßstab 1:1 in Millimetern (mm)**, direkt abgestimmt auf die realen V17-KiCad-10-Platinen (`boards/v100_sxm2/`, `boards/v17/SlabLink_V17/`, `boards/dock/SlabDock/`, `pcb/SlabBoard_v13.kicad_pcb`).

---

## 1. Übersicht der exportierten CAD-Dateien (`cad/v17/`)

| STL-Datei (& `.obj`) | Baugruppe | Außenmaße (B × T × H) | Min. Wand / Boden | Zugehörige KiCad-Platine | Gewindeeinsätze / Verschraubung |
|---|---|---:|---:|---|---|
| **`Dual_V100_SXM2_Unterteil.stl`** | Dual-V100-SXM2-Chip-Gehäuse (Wanne) | **215,0 × 195,0 × 44,0 mm** | 3,0 / 3,0 mm | `SlabGPU_V100_SXM2_Dual` (195 × 175 mm, 6L) | 12× **Ruthex M3×5,7** (4× PCB `±91/±81`, 8× SXM2-Heatsink `-54/+18 × ±19/±67`) + 4× Ruthex M3 im Eckdom (`±101/±89`) |
| **`Dual_V100_SXM2_Oberteil.stl`** | Dual-V100-SXM2-Chip-Gehäuse (Deckel) | **215,0 × 195,0 × 25,6 mm** *(Gesamthöhe **68,0 mm**)* | 3,0 / 3,0 mm | `SlabGPU_V100_SXM2_Dual` | 4× M3-Senkkopf-Durchgang (`Ø 3,4 / 6,2 mm`) + 120-mm-Lüftergitter (`105 × 105 mm` Lochbild bei `x = -18, y = 0`) |
| **`Dual_V100_SXM2_Shroud.stl`** | Dual-V100-SXM2 Venturi-Airflow-Shroud | **145,6 × 168,6 × 20,0 mm** | 2,4 / 2,6 mm | `2× V100 SXM2 (140 × 78 mm)` | 4× **Ruthex M3×5,7** am 120-mm-Lüfterflansch (`105 × 105 mm`) |
| **`Single_V100_SXM2_Unterteil.stl`** | Single-V100-SXM2-Chip-Gehäuse (Wanne) | **185,0 × 125,0 × 38,0 mm** | 3,0 / 3,0 mm | `SlabGPU_V100_SXM2_Single` (165 × 105 mm, 6L) | 8× **Ruthex M3×5,7** (4× PCB `±76/±46`, 4× SXM2-Heatsink `-45/+27 × -34/+14`) + 4× Ruthex M3 im Eckdom (`±86,5/±56,5`) |
| **`Single_V100_SXM2_Oberteil.stl`** | Single-V100-SXM2-Chip-Gehäuse (Deckel) | **185,0 × 125,0 × 23,5 mm** *(Gesamthöhe **60,0 mm**)* | 3,0 / 3,0 mm | `SlabGPU_V100_SXM2_Single` | 4× M3-Senkkopf-Durchgang + 92-mm-Lüftergitter (`82,5 × 82,5 mm` Lochbild bei `x = -9, y = -10`) + integrierter Shroud-Kragen |
| **`Slab_V17_Bodenplatte.stl`** | Slab V17 Compute Node (Bodenplatte) | **206,0 × 125,0 × 4,0 mm** | 2,5 / 2,2 mm | `SlabBoard_v13` (157,1 × 119,1 mm) + `SlabLink_V17` (60 × 28 mm) | 4× **Ruthex M2,5 / M3** (Ø 3,2 mm Kernloch) + 4× M3-Eckdom (`±98/±57,5`) + Aussparung für Samtec `SEAM-20` & `UMPT-02` |
| **`Slab_V17_Deckel.stl`** | Slab V17 Compute Node (Unibody-Deckel) | **206,0 × 125,0 × 19,2 mm** *(Gesamthöhe **22,0 mm**)* | 2,5 / 2,0 mm | `SlabBoard_v13` + `SlabBatt_3S` (interner 3S1P-LiPo-Failsafe) | 4× M3-Senkkopf-Durchgang + Top-Fenster für `SlabLink_V17` (`SEAF-20` + `UMPS-02`) |
| **`SlabDock_V17_Unterteil.stl`** | SlabDock V17 Tisch-Dock (Wanne) | **226,0 × 181,0 × 12,5 mm** | 3,0 / 2,5 mm | `SlabDock` (210,0 × 165,0 mm, 4L) | 4× **Ruthex M3×4,0/5,7** exakt bei `(±97,0, ±77,5)` + 4× Ruthex M3 im Eckdom (`±106,5/±84,0`) |
| **`SlabDock_V17_Oberteil.stl`** | SlabDock V17 Tisch-Dock (Oberdeck) | **226,0 × 181,0 × 6,9 mm** *(Gesamthöhe **18,0 mm**)* | 3,0 / 2,5 mm | `SlabDock` + `SlabLink_V17` | 4× M3-Senkkopf-Durchgang + `206,6 × 125,6 mm` Zentrierfalz (`0,30 mm` Spiel je Seite) + `SlabLink_V17`-Fenster |

> **Volumen-Ersparnis Dual-V100-SXM2 gegenüber V16-PCIe-Gehäuse:**  
> Das neue **Dual-V100-SXM2-Chip-Gehäuse (`215 × 195 × 68 mm = 2,85 Liter`)** ersetzt das alte PCIe-Karten-Gehäuse (`340 × 300 × 126 mm = 12,85 Liter`) und spart damit **77,8 % Bauvolumen** bei vollem 2× 300-W-Server-Kühlquerschnitt!

---

## 2. Konstruktive Details & Fertigungstoleranzen

1. **Wandstärken & Steifigkeit:**
   - **GPU-Gehäuse (Dual & Single SXM2) sowie SlabDock V17:** Durchgehend **3,0 mm Wand- und Bodenstärke** (Shroud: **2,4 mm**). Damit sowohl im **MJF/SLS-Nylon-3D-Druck (PA12)** komplett verzugsfrei als auch auf **3-/5-Achs-CNC-Fräsen (Alu 6061-T6)** ohne Vibrationen fertigbar.
   - **Slab V17 Compute Node:** **2,5 mm Seitenwand**, **2,2 mm Boden**, **2,0 mm Decke** (Minimum ≥ 2,0 mm überall eingehalten).
2. **Passungen & Toleranzen (0,25–0,30 mm):**
   - Alle Deckel besitzen eine **umlaufende innere Stufenfalz (Step-Lip, 1,2–1,6 mm Überlappung)** mit exakt **0,25 mm radialem Fügespiel** (`0,50 mm` im Gesamtmaß) zur Unterteil-Innenwand.
   - Platinen-Auflagen haben umlaufend **≥ 0,5 mm bis 7,0 mm Freiraum** zu den Gehäuse-Innenwänden.
   - Buchsen-Durchbrüche (OCuLink SFF-8612, Amass XT90, Molex EPS-8-Pin, USB4/USB-C, USB-A, HDMI, RJ45, Samtec SEARAY `SEAF-20`/`SEAM-20`, Samtec mPOWER `UMPS-02`/`UMPT-02`) enthalten **+0,30 mm bis +0,50 mm Einbauspiel** inklusive Lack-/Eloxal-Reserve.
3. **Ruthex-Gewindeeinsätze (Heat-Set Inserts für MJF/SLS PA12):**
   - Alle M3-Schraubdome im Unterteil besitzen ein **Ø 4,0 mm Kernloch** (`r = 2,0 mm`, Außendurchmesser Dom **7,6–8,4 mm**), passend für **Ruthex RX-M3x5.7** (oder CNC Kitchen M3×5,7) Messing-Einschmelzgewinde (Lötkolben auf 210–220 °C bei PA12).
   - *Bei CNC-Aluminium-Bestellung (Alu 6061):* In den Bestellnotizen bei PCBWay/JLCPCB einfach angeben: *„Please tap the Ø 4.0 mm blind holes as M3×6 threads (or drill Ø 2.5 mm and tap M3)“* bzw. Helicoil M3 einsetzen.
   - **[U] Hinweis zum SXM2-Heatsink-Lochbild:** Die 4× M3-Heatsink-Standoffs je SXM2-Modul (`mx ± 36,0 mm, my ± 24,0 mm`) entsprechen exakt den NPTH-Bohrungen `HS11..HS24` auf `SlabGPU_V100_SXM2_Single` und `_Dual`. Vor einer teuren CNC-Alu-Kleinserie den Lochabstand am realen SXM2-Server-Kühlkörper mit dem Messschieber gegenprüfen; für Prototyp #1 wird **MJF Nylon PA12 schwarz** empfohlen.

---

## 3. Schritt-für-Schritt Upload-Anleitung für Privatpersonen (PCBWay & JLCPCB)

### Option A: MJF / SLS 3D-Druck (Empfehlung für Prototyp #1 - bestes Preis-Leistungs-Verhältnis!)

1. **Portal öffnen:**
   - **JLCPCB 3D Printing:** `https://jlcpcb.com/3d-printing-quote`
   - **PCBWay 3D Printing:** `https://www.pcbway.com/rapid-prototyping/3d-printing/`
2. **Dateien hochladen:**
   - Gewünschte `.stl`-Dateien aus `cad/v17/` direkt per Drag & Drop in das Browser-Fenster ziehen.
   - **Einheit prüfen:** **`Millimeter (mm)`** auswählen (die Bounding-Box wird im Viewer sofort exakt angezeigt, z. B. `215.00 × 195.00 × 44.00 mm` beim `Dual_V100_SXM2_Unterteil.stl`).
3. **Material & Oberfläche wählen:**
   - **Technologie:** **MJF (Multi Jet Fusion)** oder **SLS (Selective Laser Sintering)**
   - **Material:** **Nylon PA12 (PAC / PA12-HP)** (Hitzebeständig bis ~175 °C HDT - wichtig für die 300-W-V100-SXM2-Abluft! **Kein PLA/Standard-Resin** für die GPU-Docks verwenden!)
   - **Farbe / Finish:** **Dyed Black (Schwarz durchgefärbt, Glasperlen-gestrahlt)** oder **Vapor Smoothed Black** (ergibt exakt den edlen mattschwarzen V12/V17-Look).
4. **Richtpreise (Stand Nov 2026, MJF PA12 Black bei JLCPCB / PCBWay, 1 Satz):**
   - `Dual_V100_SXM2` Komplettsatz (Unterteil + Oberteil + Shroud): ca. **45–75 €**
   - `Single_V100_SXM2` Komplettsatz (Unterteil + Oberteil): ca. **28–45 €**
   - `Slab_V17` Komplettsatz (Bodenplatte + Deckel): ca. **22–38 €**
   - `SlabDock_V17` Komplettsatz (Unterteil + Oberteil): ca. **25–42 €**

### Option B: CNC-Fräsen aus Aluminium 6061-T6 (Premium-Unibody)

1. **Portal öffnen:** **PCBWay CNC Machining** (`https://www.pcbway.com/rapid-prototyping/manufacture/`)
2. **Einstellungen:**
   - **Material:** **Aluminum 6061-T6**
   - **Surface Finish:** **Bead Blasting + Anodizing Black (Matte Black)**
   - **Tolerance:** Standard **ISO 2768-m (±0,10 mm)**
   - **Threads:** Optional PDF/Notiz anhängen, dass die M3-Dome (`Ø 4,0 mm` im STL für Ruthex) bei CNC-Fertigung als **M3-Innengewinde (Kernloch Ø 2,5 mm)** ausgeführt werden sollen (oder Ruthex/Helicoil direkt in die Ø 4,0-mm-Taschen einkleben/einpressen).

---

## 4. Benötigtes Montagematerial (Privatkauf bei Amazon / Reichelt / Conrad)

- **Gewindeeinsätze:** 1 Packung **Ruthex RX-M3x5.7** (50/100 Stk., ca. 9–13 € bei Amazon) + 1 Packung **Ruthex RX-M2.5x5.7** (für `SlabLink_V17` / Slab-Bodenplatte).
- **Schrauben (Edelstahl A2 schwarz brüniert, ISO 10642 / DIN 7991 Senkkopf & ISO 7380 Linsenkopf):**
  - **Gehäusedeckel:** 4× **M3 × 10 mm Senkkopf** je Gehäuse
  - **Platinenbefestigung:** 4× **M3 × 6 mm Linsenkopf** je Gehäuse
  - **SXM2-Server-Kühlkörper:** 4× (Single) bzw. 8× (Dual) **M3 × 25–30 mm mit Federscheibe** (je nach verwendetem 1U/2U-SXM2-Kühlkörper)
  - **Lüfter:**
    - Dual-V100-SXM2: **1× Noctua NF-A12x15 PWM chromax.black.swap (120 × 120 × 15 mm)** (oder 1× NF-A12x25 PWM extern aufgesetzt / 2× 80×80×15 mm Server-PWM), verschraubt mit 4× **M3 × 18 mm** am Shroud/Deckel.
    - Single-V100-SXM2: **1× Noctua NF-A9x14 HS-PWM chromax.black.swap (92 × 92 × 14 mm)**, verschraubt mit 4× **M3 × 18 mm** am Deckel.
