# SlabBoard V19 - PCBWay / JLCPCB 3D-Druck- & CNC-Bestellanleitung (12 Manifold-STLs)

Stand: **V19 Final (2026-11-23, inkl. Fabians Design-Schliff `#67`/`#71` & 0,000-mm PCB-Sync `#73`)** · Alle **12 STL- & OBJ-Dateien** in `cad/v19/` sind automatisiert mit Blender 4.4.3 auf **100 % geschlossene, druckbare Mesh-Geometrie** (`is_manifold: true`, `non_manifold_edges: 0`, `non_manifold_verts: 0`, Maßstab **1:1 in Millimetern**) verifiziert (siehe [`stl_verification_report.json`](stl_verification_report.json)).

> **Wichtiger Hinweis (STL-Mesh vs. Gehäusebelüftung):** „Wasserdicht / Manifold“ bezieht sich ausschließlich auf das mathematisch geschlossene 3D-Druck-/CNC-Mesh. Die physischen Gehäuse sind bewusst **aktiv belüftet** (kantige seitliche/frontale Mikro-Lamellen-Luft-Kästchen, kein IP-Schutz).

---

## 1. Highlights V19 Final (CNC-Spine, Ton-in-Ton Stealth, 0 lose Teile & reale SXM2-Mechanik)

1. **0 sichtbare Schrauben auf Oberseite, Front und Seiten (100 % stabil verschraubt, 0 Snap-Fit-Clips):**
   - Alle 4 Gehäuseschrauben (`M3 DIN 7991 Senkkopf`) greifen **von der UNTERSEITE** durch versenkte Senkkopf-Taschen (unsichtbar verdeckt unter bündigen mattschwarzen Gummifuß-Ringen) nach oben in **blinde Ruthex-M3-Einschmelzgewinde** in den integralen 45°-Eck-Gussets des Oberteils (Sacklöcher stoppen ≥ 2,2 mm unter der makellosen Oberseite).
2. **CNC-gefräste Längs-Spine + Ton-in-Ton Stealth-Connector & Retractable Shield (0 lose Teile!):**
   - Organisch in die Oberseite von `Slab V19`, `SlabDock V19` und `Slab Max V19` eingefräste, **stufig 45°-gefaste Längs-Spine** (`180 × 20/34 mm, 1,05 mm` tief mit gefrästen Seiten-Flügellinien & hauchdünner `#3B404B` Mikro-Fase).
   - Im Zentrum sitzt der **dunkle Satin-Titangrau-Connector-Rahmen (`#181A1F`)** Ton-in-Ton mit dem Obsidian-Body (`#111215`) und einer **integrierten, bündigen Twin-Leaf-Metall-Schutzplatte (`Flush-Retractable Metallic Shield`)**. Beim Aufsetzen gleiten beide Metall-Flügel kollisionsfrei `-0,78 mm` tief & `±8,4 mm` unter den Titan-Rahmen und enthüllen eine **Aerospace-/Workstation-Connector-Bucht** (tiefschwarzes PEEK, gefaste dunkle Titan-Führungsschienen links/rechts, symmetrischer 80-Pin-Gold-SEARAY + CNC-Titan-Trennsteg `48V` + balancierter 48V-mPOWER-Block).
3. **Stufig 45°-gefaste GPU-Dock-Aufnahmemulde (`Single` & `Dual`):**
   - Auf der Oberseite beider GPU-Docks ist eine **1,3 mm tiefe, 45°-gefaste Docking-Mulde (`211,6 × 130,6 mm` → `209,0 × 128,0 mm`)** mit dunkler Schattenfuge & `#3B404B` Mikro-Fase eingefräst, in der der `Slab V19` bündig und optisch „eingerastet“ sitzt.
4. **Exakte 0,000-mm NVIDIA Tesla V100 SXM2-Synchronisation (`#65` + `#73`):**
   - **Amphenol ICC MEG-Array `74221-101LF` (400-Pin, `rot = 90°`):** Gehäuse `17,34 × 56,80 mm`, Position `±32,945 mm` → **`65,89 mm` Mittenabstand**!
   - **8× SXM2-Standoff-/Heatsink-Bohrungen (Ø 4,4 mm):** 4× innere `(±32,945, ±34,48 mm)` (`65,89 × 68,96 mm`) + 4× äußere `(±65,50, ±34,03 mm)` (`131,00 × 68,06 mm`) + 2× Alignment-Pins.
   - **0,000-mm PCB-Sync mit `@pcb-v100` (`#73`):** `Single` (`(-3,5, -9,0)`, M3 `±76/±46`), `Dual` (`(-18, ±43)`, M3 `±91,5/±81,5`, `(-91,5, 0)`, `(91,5, -68)`), `SlabMax` (`(-18, -8,5)`, M3 `±88,0/±49,0`).

---

## 2. Komplettes Inventar aller 12 druck-/CNC-fertigen STLs (`cad/v19/`)

| # | STL-Datei (identische `.obj` liegt bei) | Gerät / Bauteil | Außenmaße (mm) | Min. Wand (mm) | Volumen (cm³) | Manifold (`nm=0`) | Empfohlenes Fertigungsverfahren |
|---:|---|---|---:|---:|---:|:---:|---|
| 1 | `Slab_V19_Bodenplatte.stl` | Slab V19 Unterteil (verdeckte M3 unten, mittiger SlabLink) | `206,0 × 125,0 × 4,0` | 2,2 | 54,30 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 2 | `Slab_V19_Deckel.stl` | Slab V19 Deckel (0 Schrauben oben, CNC-Längs-Spine) | `206,0 × 125,0 × 18,0` | 2,0 | 96,90 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 3 | `Slab_Mini_V19_Bodenplatte.stl` | Slab Mini V19 (ASRock 4X4) Bodenplatte | `128,0 × 125,0 × 4,0` | 2,2 | 34,13 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 4 | `Slab_Mini_V19_Deckel.stl` | Slab Mini V19 Deckel (0 Schrauben oben, Mikro-Luft-Kästchen) | `128,0 × 125,0 × 28,0` | 2,5 | 71,46 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 5 | `SlabDock_V19_Unterteil.stl` | SlabDock V19 Tisch-Dock Unterteil (verdeckte M3) | `218,0 × 137,0 × 9,5` | 3,0 | 81,64 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 6 | `SlabDock_V19_Oberteil.stl` | SlabDock V19 Oberdeck (0 Schrauben oben, CNC-Längs-Spine) | `218,0 × 137,0 × 6,5` | 2,0 | 87,97 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 7 | `Slab_Max_V19_Unterteil.stl` | Slab Max V19 (flach auf Slab, `±88,0 / ±49,0 mm` PCB-Sync) | `206,0 × 125,0 × 26,0` | 2,8 | 105,09 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 8 | `Slab_Max_V19_Oberteil.stl` | Slab Max V19 Deckel (0 Schrauben oben, CNC-Längs-Spine) | `206,0 × 125,0 × 28,0` | 2,15 | 118,60 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 9 | `GPU_Dock_Single_V19_Unterteil.stl` | GPU-Dock Single V100 SXM2 Unterteil (`(-3,5, -9,0)` Sync) | `236,0 × 172,0 × 32,0` | 3,0 | 181,98 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 10 | `GPU_Dock_Single_V19_Oberteil.stl` | GPU-Dock Single Oberteil (45°-Docking-Mulde + CNC-Spine) | `236,0 × 172,0 × 29,2` | 3,0 | 178,48 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 11 | `GPU_Dock_Dual_V19_Unterteil.stl` | GPU-Dock Dual V100 SXM2 Unterteil (`(-18, ±43)` Sync) | `246,0 × 218,0 × 40,0` | 3,0 | 248,13 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |
| 12 | `GPU_Dock_Dual_V19_Oberteil.stl` | GPU-Dock Dual Oberteil (45°-Docking-Mulde + CNC-Spine) | `246,0 × 218,0 × 33,2` | 3,0 | 245,36 | ✅ | **MJF PA12 Black** / **CNC Alu 6061-T6** |

---

## 3. Exakte PCB- & SXM2-Bohrungs-Synchronisation (`0,000 mm`)

Koordinaten relativ zur Gehäuse-/PCB-Mitte `(0, 0)` (Blender `+Y` = Rückseite; KiCad `+Y` nach unten = gespiegeltes `Y`):

| Gehäuse | PCB-M3-Standoffs (`Ø 4,0 mm` für Ruthex M3) | SXM2-Heatsink-Stütz-Standoffs (`65,89 × 68,96 mm` real!) | Verdeckte Unterseiten-Gehäuseschrauben (`M3 DIN 7991`) |
|---|---|---|---|
| **Slab V19** | `(-86, ±48)`, `(46, ±48)` | - | `(±95,5, ±55,0)` → blinde Ruthex M3×5,7 im Deckel |
| **Slab Mini V19** | `(±50,0, ±50,0)` (ASRock 4X4) | - | `(±56,5, ±55,0)` → blinde Ruthex M3×5,7 im Deckel |
| **SlabDock V19** | `(±96,0, ±56,0)` | - | `(±101,0, ±60,5)` → blinde Ruthex M3S (4,0 mm) im Oberdeck |
| **Slab Max V19** | **`(±88,0, ±49,0)`** (`SlabMax_V100_SXM2`) | `(-50,945 / +14,945, -42,98 / +25,98)` (Modul `(-18, -8,5)`) | `(±95,5, ±55,0)` → blinde Ruthex M3×5,7 im Oberteil |
| **GPU-Dock Single V19** | **`(±76,0, ±46,0)`** (`SlabGPU_V100_SXM2_Single`) | `(-36,445 / +29,445, -43,48 / +25,48)` (Modul `(-3,5, -9,0)`) | `(±109,0, ±77,0)` → blinde Ruthex M3×5,7 im Oberteil |
| **GPU-Dock Dual V19** | **`(±91,5, ±81,5)`**, `(-91,5, 0)`, `(91,5, -68)` (`SlabGPU_V100_SXM2_Dual`) | GPU0 `(-50,945/+14,945, +8,52/+77,48)` & GPU1 `(-50,945/+14,945, -77,48/-8,52)` | `(±114,0, ±100,0)` → blinde Ruthex M3×5,7 im Oberteil |

---

## 4. Upload- & Fertigungs-Anleitung (PCBWay / JLCPCB)

- **Option A - MJF PA12 Nylon Schwarz (Prototyp & Kleinserie):** Alle Teile (#1–#12) bei **JLCPCB / PCBWay 3D Printing** in **MJF PA12 Nylon (Black Dyed, Vapor-Smoothed Matte Black)** hochladen (Einheit **mm**, Toleranz `±0,2 mm`, HDT > 175 °C).
- **Option B - CNC Aluminium 6061-T6 (Flaggschiff-Optik wie auf den V19-Renders):** Bead-Blasted Fine + Type III Hard Anodize Matte Black (`#111215`), CNC-Spine-Einlage & Retractable Shield in **Satin Dark Titanium (`#181A1F`)**, Mikro-Fasen `#3B404B`; `Ø 4,0 mm` Kernlöcher direkt als **M3-Innengewinde (ISO 6H)** bzw. Helicoil M3 fertigen lassen.
- **Montage-Hardware (0 Snap-Fit-Clips):** `Ruthex M3×5,7 mm` (Deckel & PCB-Standoffs) bzw. `Ruthex M3S×4,0 mm` (`SlabDock`), 4× `M3 DIN 7991` schwarz brüniert von unten eingeschraubt + mattschwarze 11-mm-Silikon-Gummifüße bündig über den Senkungen; intern ausschließlich **`Noctua chromax.black`** PWM-Lüfter + schwarz eloxierte 1U-SXM2-Kühlkörper.

---

## 5. Zugehörige V19 Dateien

- **Blender-Master (inkl. verstecktem Dual-SXM2-Innenleben + animierbarer `*_ShieldLeaf_Front`/`*_ShieldLeaf_Rear` für `@video-v19`):** `blender/v19_cases/Slab_V19_Cases.blend`
- **Generator-Skript:** `blender/v19_cases/build_v19_cases.py`
- **10 geprüfte Studio-Einzelbilder (`2560 × 1440`):** `out/v19/parts/Part_01_Slab_V19_Centerpiece_Connector.png`, `Part_01b_Slab_V19_Shield_Offen.png`, `Part_02_Slab_4er_Stapel_Unlimited.png`, `Part_03_Slab_Mini_ASRock_V19.png`, `Part_04_SlabDock_V19_und_Connector.png`, `Part_05_Slab_Max_auf_Slab_V19.png`, `Part_06_GPU_Dock_Single_V19_Slab_oben.png`, `Part_07_GPU_Dock_Dual_V19_Slab_oben.png`, `Part_07b_Slab_Display_27_4K_V19.png`, `Part_08_V19_Familie_und_Display.png`
