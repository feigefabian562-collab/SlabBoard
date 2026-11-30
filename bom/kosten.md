# A5 – Kosten & Gesamtkalkulation (Stand V17, 22.11.2026 - ✔ FC-V17)

Basis für die Hauptplatine: `bom/bom.csv` (61 Positionen, 133 Bauteile; **60/61 bepreist = 250,96 EUR**) bzw. `bom/bom_v13.csv` (63 Positionen, 143 Bauteile; **62/63 bepreist = 251,16 EUR**).
In **V17** wurden zusätzlich alle für Privatpersonen nicht bestellbaren B2B-/0-Lager-ICs (`TDA21490`, `XDPE19283E`, `PI2DBS16212A`, `BQ25770G` + 7× PowerPAK-FETs + `BQ34Z100`, `LTC3350` + Supercaps) durch **sofort einzeln lagernde Privat-Bauteile** ersetzt (`research/SLAB_V17_PRIVAT_UPGRADE.md`, `research/FAILSAFE_KLEINTEILE_V17.md`), wodurch die Materialkosten der Hauptplatine im V17-Privat-Zielstand auf **ca. 214,80 EUR** sinken (**−36,36 EUR** und **−40+ Bauteile**).

---

## 1. Materialkosten Hauptplatine (`SlabBoard`): V16-IST vs. V17-Privat-Upgrade (✔ FC-V17)

| Baugruppe / Position | V16 (`bom_v13.csv`, EUR) | V17 Privat-Upgrade (EUR) | V17-Änderung & Verfügbarkeit (Stückzahl 1–5 ab Lager) |
|---|--:|--:|---|
| **AM5-Sockel + ILM + Backplate** | 85,00 | **85,00** (bzw. 12–45 € China/Defekt-Spender) | Lotes `AZIF0002` über Spenderboard (SOYO B850-ITX Sale ~70–90 € inkl. Testboard) oder Reparatur-Sockel (~8–15 $) |
| **6× Power-Stage (VRM)** | 28,44 (`TDA21490`, **0 Lager!**) | **12,60** (`6× SiC654ACD`, 2,10 €) *oder* **21,00** (`6× TDA21570AUMA1`) | **WICHTIG (✔ FC-V17):** `TDA21490` **und** `TDA21472` haben 0 Lager bis 2027! Lagernd: **`Vishay SiC654ACD-T1-GE3`** (50 A, Mouser >1.000 Stk., ~2,29 $) oder **`Infineon TDA21570AUMA1`** (70 A, 4.415 Stk. DigiKey, PG-IQFN-39, 5 µA/A) |
| **DDR5 SO-DIMM J1 (4 mm) + J2 (8 mm)** | 25,30 (8,50 + 16,80) | **25,30** | Amphenol `10157422-002RHLF` + `10162981-002RHLF` (>2.000 lagernd DigiKey) |
| **6× VRM-Induktivität 160 nH** | 13,50 (`XAL7030-161MEC`) | **13,50** | Coilcraft `XAL7030-161MEC` (Mouser UK ~1,90 £ ≈ 2,25 €) |
| **SVI3-Controller (U2)** | 5,90 (`XDPE19283E`, OEM) | **5,90** (`XDPE19283B0000XUMA1`) | B-Version ist 1:1 pinkompatibel und **>3.000 Stk. bei DigiKey lagernd** |
| **SoC-Rails (1,1 V / 1,8 V / Standby)** | - (fehlten auf v13!) | **6,10** | `TPS568215RNNR` (8 A, 14k lagernd DigiKey ~4,20 €) + 2× `TPS563201DDCR` (LCSC 65k+ ~0,20 €) + 2× `TPS54302DDCR` (LCSC 68k+ ~0,50 €) |
| **Failsafe-Lader & BMS** | ~15,00 (`BQ25770G` + 7× FET + `BQ34Z100`) | **2,00** (`1× BQ25792RQMR`) | **TI `BQ25792RQMR`** (LCSC **6.200+ Stk. lagernd**, ~2,12 $ ≈ 2,00 €; alle 4 FETs + BATFET + ADC intern; **kein LTC3350 / keine Supercaps nötig!**) |
| **PCIe-Mux `U34/U35` + E-Link `J24`** | 6,00 (2× `PI2DBS16212A` + `J24`) | **0,00 (gestrichen)** | `PI2DBS16212A` war nur 2-Kanal (PCIe x2); Lanes 0–3 fest an OCuLink `J3`, Lanes 4–7 an M.2 |
| **USB-Hub (U3)** | 2,75 (`VL822`, 0 Lager/NDA) | **4,80** (`USB5744/2G`) | Microchip `USB5744/2G` (DigiKey/Mouser lagernd ~5,23 $, öffentliches Datenblatt, 5 Gbit/s) |
| **Übrige Bauteile (USB4-PD, OCuLink, M.2, 48V-Eingang, 0402-Passives)** | 69,27 | **59,60** | 36× `0201`-Koppel-Cs auf **`0402` JLCPCB-Basic** (`C1525`) umgestellt, ESD auf `USBLC6-2SC6` (`C7519`) |
| **Summe Material Hauptplatine (1 Gerät)** | **251,16 EUR** (62/63 Pos.) | **ca. 214,80 EUR** (komplett) | **Ersparnis: −36,36 EUR & 100 % ohne Gewerbe bestellbar** |

---

## 2. Kostenübersicht: Alle bestellfertigen V17-Baugruppen (Platine + Bauteile + Gehäuse, ✔ FC-V17)

| Baugruppe | PCB-Fertigung (5 Stk. Schwarz + ENIG, JLCPCB/PCBWay inkl. DDP) | Bauteile pro Board (netto) | Gehäuse (1× MJF PA12 Nylon Schwarz vs. CNC Alu 6061) | **Gesamtpreis 1 aufgebautes Modul (mit MJF-Case)** |
|---|--:|--:|--:|--:|
| **1. Dual-V100-SXM2-Chip-Dock** (`SlabGPU_V100_SXM2_Dual`, 6L 2 oz, 195×175 mm, DRC 0/0) | ~95–135 € (5 Stk.) → **~23 €/Stk.** | **113,89 €** (inkl. 4× `74221-101LF`) | **MJF: ~45–65 €** (Unterteil + Oberteil + Shroud, `215×195×68 mm`) / CNC Alu: ~220–340 € | **ca. 192 €** *(ohne GPUs/PSU/Kühler)* |
| **2. Single-V100-SXM2-Chip-Dock** (`SlabGPU_V100_SXM2_Single`, 6L 2 oz, 165×105 mm, DRC 0/0) | ~65–90 € (5 Stk.) → **~15 €/Stk.** | **58,01 €** (inkl. 2× `74221-101LF`) | **MJF: ~28–42 €** (`185×125×61 mm`) / CNC Alu: ~150–230 € | **ca. 108 €** *(ohne GPU/PSU/Kühler)* |
| **3. SlabLink V17 Stapelmodul** (`SlabLink_V17`, 4L, 60×28 mm, DRC 0/0) | ~18–25 € (5 Stk.) → **~4 €/Stk.** | **31,68 €** (Samtec `SEAF-20`/`SEAM-20` + `UMPS-02`/`UMPT-02`) | im Slab-Gehäuse integriert (`Slab_V17_Bodenplatte`/`Deckel`) | **ca. 36 €** |
| **4. SlabDock 48 V Tisch-Dock** (`SlabDock`, 4L, 210×165 mm, DRC 0/0) | ~45–65 € (5 Stk.) → **~11 €/Stk.** | **12,06 €** (2× OCuLink, `LM74700`, `SMBJ58A`) | **MJF: ~35–50 €** (`226×181×19 mm`) / CNC Alu: ~180–260 € | **ca. 65 €** |
| **5. SlabBatt 3S Failsafe-Carrier** (`SlabBatt_3S`, 2L, 68×18 mm, DRC 0/0) | ~8–12 € (5 Stk.) → **~2 €/Stk.** | **1,25 €** (`SF-1206F500-2` 5 A, `Pico-Lock`, `JST-XH`) + 3S-LiPo-Zelle (~12–18 €) | im Slab-Gehäuse integriert | **ca. 18 €** *(inkl. 3S-LiPo)* |
| **6. SlabPWR Hilfsnetzteil** (`SlabPWR`, 4L, 40×20 mm, DRC 0/0) | ~15–20 € (5 Stk.) → **~3,50 €/Stk.** | **4,34 €** | intern | **ca. 8 €** |

---

## 3. Komplettpreis: Fertiges Dual-V100-SXM2-Cluster-Dock (privat bestellbar, ✔ FC-V17)

| Posten | Einzelpreis / Quelle | Summe (Dual-V100 SXM2, 32 GB gesamt) | Summe (Dual-V100 SXM2, 64 GB gesamt) |
|---|---|--:|--:|
| **2× NVIDIA Tesla V100 SXM2** (140×78 mm Server-Modul, 300 W) | eBay: **16 GB ~150–250 €/Stk.** (Mittel 200 €) · **32 GB ~580–850 €/Stk.** (Mittel 700 €) | **400 €** (2× 16 GB) | **1.400 €** (2× 32 GB) |
| **Carrier-Board + Bauteile + MJF-Gehäuse** (Option A: `SlabGPU_V100_SXM2_Dual` *oder* Option B: fertige Dual-SXM2-300G-NVLink-Baseplate ~220–320 €) | JLCPCB/PCBWay + DigiKey/Mouser/LCSC (inkl. 19 % EUSt & DDP) | **~192–240 €** | **~192–240 €** |
| **2× SXM2-Kupfer-Heatsink (1U/2U)** + **2× Noctua NF-A12x25 G2 PWM** + **2× chenyang OCuLink-Kabel (50 cm)** | eBay Heatsinks ~45–65 €/Stk. (2× = 110 €) + 2× Noctua (64,90 € Twin-Pack) + 2× OCuLink (42 €) | **~217 €** | **~217 €** |
| **12-V-Hauptnetzteil (750 W)** | **Mean Well RSP-750-12** (12 V / 62,5 A, Reichelt/Conrad/idealo) | **~165–198 €** | **~165–198 €** |
| **GESAMTPREIS Dual-V100-SXM2-Dock (komplett betriebsbereit)** | **100 % privat ohne Gewerbe bestellbar** | **ca. 975–1.055 EUR** | **ca. 1.975–2.055 EUR** |

*(Für das **Single-V100-SXM2-Dock** mit 1× 16 GB V100 SXM2, 1× Heatsink, 1× Lüfter, 1× OCuLink-Kabel und Mean Well **RSP-500-12** [~85 €] liegt der Komplettpreis bei nur **ca. 495–560 EUR**!)*

---

## 4. Hauptplatine `SlabBoard` (5 Muster, nach Abschluss Routing/Schaltplan)
| Posten | Betrag (EUR, netto) |
|---|---|
| Leiterplatte 157 × 119 mm, **8 Lagen HDI (2+4+2 / Via-in-Pad)**, Impedanzkontrolle, schwarze Maske, ENIG | **ca. 370–740 EUR** (JLCPCB/PCBWay ~400–800 USD; Eurocircuits HDI Pool höher) |
| Bestückung (BGA/AM5 mit Röntgen), 5 Stück | ca. 180–350 EUR |
| Material 5 Geräte (V17-Privat-Stand à 214,80 € / V16-Stand à 250,96 €) | **1.074–1.255 EUR** |
| **Summe 5 Muster Hauptplatine (netto)** | **ca. 1.624–2.345 EUR** (**325–469 EUR / Muster**) |

> **Währungs- & Zollhinweis (✔ FC-V17):** Bei Drittland-Bestellungen (JLCPCB, PCBWay, LCSC, AliExpress) immer **EuroPacket DDP** (JLCPCB) bzw. **DDP ab 75 € Bestellwert** (Mouser/DigiKey, versandkostenfrei!) wählen. So werden die seit **01.07.2026** geltenden **3 € Pauschalzoll je HS-Code (<150 €)**, die **2 € EU Handling Fee (seit 01.11.2026)** und die **19 % EUSt** direkt im Checkout abgeführt und die **7,50–15 € Zusteller-Auslagepauschale** (DHL/UPS) entfällt komplett! Details siehe `PRIVAT_BESTELLGUIDE_V17.md`.

## Faktencheck V16 & V17 (22.11.2026)
| Alte Aussage | Korrektur | Quelle |
|---|---|---|
| Materialkosten pro Gerät: 198,58 EUR (V14, 51/61 Pos.) | V16 (`bom.csv`): **250,96 EUR** (60/61 Pos.), `bom_v13.csv`: **251,16 EUR** (62/63 Pos.); **V17 Privat-Upgrade**: **ca. 214,80 EUR** (−36,36 EUR durch `BQ25792RQMR`, Wegfall `PI2DBS16212A`, `SiC654A`/`TDA21570`) | `bom/bom.csv`, `research/SLAB_V17_PRIVAT_UPGRADE.md`, `research/FAILSAFE_KLEINTEILE_V17.md` |
| `TDA21472AUMA1` als lagernder Ersatz für `TDA21490AUMA1` vorgeschlagen | Live-Check V17: **`TDA21472AUMA1` hat ebenfalls 0 Lager** bei DigiKey/Mouser bis 2027! Echt lagernd sind **`Infineon TDA21570AUMA1`** (**4.415 Stk. DigiKey**, PG-IQFN-39) und **`Vishay SiC654ACD-T1-GE3`** (**Mouser >1.000 Stk.**, ~2,29 $) | DigiKey, Mouser |
| Alte PCIe-Slot-V100-Boards (`SlabGPU_V100_Dual` 28,20 € ohne SXM2-Buchsen) | Neue 6L-SXM2-Carrier: **`SlabGPU_V100_SXM2_Single` (58,01 EUR)** & **`SlabGPU_V100_SXM2_Dual` (113,89 EUR)**; Komplett-Dual-SXM2-Dock (inkl. 2× V100 SXM2 16 GB, RSP-750-12, Kühlung, MJF-Case) **ca. 975–1.055 EUR** | `bom/boards/SlabGPU_V100_SXM2_*_bom.csv`, eBay, Reichelt |
