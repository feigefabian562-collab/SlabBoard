# BOM-Übersicht - alle Zusatz- & Modulplatinen (Stand V17, 22.11.2026 - ✔ FC-V17)

Stand: **22.11.2026 (V17)** · Alle 16 Zusatz-/Modulplatinen im Repository mit gemessenem KiCad-10-DRC-Status, Fertigungs-ZIP und exakt nachgerechneter BOM-Summe (`bom/boards/*.csv`). Alle Platinen besitzen eine **schwarze Lötstoppmaske (`#000000`)**, hellen Siebdruck und **ENIG**-Oberfläche.

## 1. Aktive V17-Platinen (HEUTE sofort privat bestellbar - DRC 0 / 0)

| Board | Lagen & Maße | DRC / Unverb. | Fab-ZIP | BOM-Datei | Bauteile (Pos. / Stk.) | Materialpreis (netto, ✔ FC-V17) |
|---|---|---|---
|---|---|--:|
| **SlabGPU_V100_SXM2_Single** *(NEU V17)* | **6L** (2 oz In2/In3), 165 × 105 mm | **0 / 0** | `boards/v100_sxm2/SlabGPU_V100_SXM2_Single/SlabGPU_V100_SXM2_Single_fertigung.zip` | [SlabGPU_V100_SXM2_Single_bom.csv](boards/SlabGPU_V100_SXM2_Single_bom.csv) | 20 / 37 (20/20 bepreist) | **58,01 EUR** |
| **SlabGPU_V100_SXM2_Dual** *(NEU V17)* | **6L** (2 oz In2/In3), 195 × 175 mm | **0 / 0** | `boards/v100_sxm2/SlabGPU_V100_SXM2_Dual/SlabGPU_V100_SXM2_Dual_fertigung.zip` | [SlabGPU_V100_SXM2_Dual_bom.csv](boards/SlabGPU_V100_SXM2_Dual_bom.csv) | 20 / 60 (20/20 bepreist) | **113,89 EUR** |
| **SlabLink_V17** *(NEU V17 Stapelmodul)* | **4L** (JLC04161H-7628), 60 × 28 mm | **0 / 0** | `boards/v17/SlabLink_V17/SlabLink_V17_fertigung.zip` | [SlabLink_V17_bom.csv](boards/SlabLink_V17_bom.csv) | 7 / 7 (7/7 bepreist) | **31,68 EUR** |
| **SlabDock** *(V17-Fix: 4L, SMBJ58A)* | **4L** (JLC04161H-7628), 210 × 165 mm | **0 / 0** | `boards/dock/SlabDock/SlabDock_fertigung.zip` | [SlabDock_bom.csv](boards/SlabDock_bom.csv) | 13 / 20 (13/13 bepreist) | **12,06 EUR** |
| **SlabPWR** *(V17-Refresh KiCad 10)* | **4L**, 40 × 20 mm | **0 / 0** | `pwr/SlabPWR_fertigung.zip` | [SlabPWR_bom.csv](boards/SlabPWR_bom.csv) | 10 / 15 (10/10 bepreist) | **4,34 EUR** |
| **SlabBatt_3S** *(V17-Fix: 5 A F1)* | **2L**, 68 × 18 mm | **0 / 0** | `boards/powerbank/SlabBatt_3S/SlabBatt_3S_fertigung.zip` | [SlabBatt_3S_bom.csv](boards/SlabBatt_3S_bom.csv) | 14 / 17 (14/14 bepreist) | **1,25 EUR** |
| **S1_Fuss_Strom** | **2L**, Kontaktpad-Board | **0 / 0** | `boards/v13/S1_Fuss_Strom/S1_Fuss_Strom_fertigung.zip` | [S1_Fuss_Strom_bom.csv](boards/S1_Fuss_Strom_bom.csv) | 3 / 3 (nur PCB-Pads) | **0,00 EUR** |
| **S2_Fuss_Steuer** | **2L**, Kontaktpad-Board | **0 / 0** | `boards/v13/S2_Fuss_Steuer/S2_Fuss_Steuer_fertigung.zip` | [S2_Fuss_Steuer_bom.csv](boards/S2_Fuss_Steuer_bom.csv) | 2 / 2 (nur PCB-Pads) | **0,00 EUR** |
| **S3_Fuss_Daten** | **2L**, Kontaktpad-Board | **0 / 0** | `boards/v13/S3_Fuss_Daten/S3_Fuss_Daten_fertigung.zip` | [S3_Fuss_Daten_bom.csv](boards/S3_Fuss_Daten_bom.csv) | 2 / 2 (nur PCB-Pads) | **0,00 EUR** |
| **S4_Fuss_Bild** | **2L**, Kontaktpad-Board | **0 / 0** | `boards/v13/S4_Fuss_Bild/S4_Fuss_Bild_fertigung.zip` | [S4_Fuss_Bild_bom.csv](boards/S4_Fuss_Bild_bom.csv) | 2 / 2 (nur PCB-Pads) | **0,00 EUR** |
| **Summe aktive V17-Zusatzplatinen (mit Dual-SXM2)** | | | | | | **163,22 EUR** |
| **Summe aktive V17-Zusatzplatinen (mit Single-SXM2)** | | | | | | **107,34 EUR** |

---

## 2. Veraltete / abgelöste V13–V16-Platinen (nur als Archiv/Referenz im Repo)

| Board | Status in V17 | DRC / Unverb. | BOM-Datei | Materialpreis (bepreist) |
|---|---|---|---|--:|
| **P1o_Oben_Strom** | Abgelöst durch **`SlabLink_V17`** (`UMPS-02`/`UMPT-02` 48 V / 18 A statt Pogo-Pins) | 0 / 0 | [P1o_Oben_Strom_bom.csv](boards/P1o_Oben_Strom_bom.csv) | 6,75 EUR (6/6) |
| **P3o_Oben_Daten** | Abgelöst durch **`SlabLink_V17`** (`SEAF-20`/`SEAM-20` 80-Pin USB4 40G statt Pogo + Raster-Mismatch 14↔30 Pin) | 0 / 0 | [P3o_Oben_Daten_bom.csv](boards/P3o_Oben_Daten_bom.csv) | 20,60 EUR (3/3) |
| **slabpack_normal** | **Gestrichen in V17** (`fc-power`: kein v13-Gegenstück; interner `SlabBatt_3S` reicht für Failsafe) | 0 / 0 | [slabpack_normal_bom.csv](boards/slabpack_normal_bom.csv) | 0,00 EUR (1/3) |
| **slabpack_slim** | **Gestrichen in V17** (Sortenreines ZIP `slabpack_slim_fertigung.zip` 16 Dateien als Referenz erhalten) | 0 / 0 | [slabpack_slim_bom.csv](boards/slabpack_slim_bom.csv) | 0,00 EUR (1/3) |
| **SlabGPU_V100** (PCIe-x16-Slot) | Abgelöst durch **`SlabGPU_V100_SXM2_Single`** (altes Board war für 268-mm-PCIe-Karte + hatte TX↔RX-Dreher) | 0 / 0 (4L V16) | [SlabGPU_V100_bom.csv](boards/SlabGPU_V100_bom.csv) | 14,10 EUR (6/16) |
| **SlabGPU_V100_Dual** (PCIe-x16-Slot) | Abgelöst durch **`SlabGPU_V100_SXM2_Dual`** (altes Board war für 2× PCIe-Karten + hatte TX↔RX-Dreher) | 0 / 0 (4L V16) | [SlabGPU_V100_Dual_bom.csv](boards/SlabGPU_V100_Dual_bom.csv) | 28,20 EUR (6/16) |

## Platinenfarbe (F.Mask im Stackup)
Alle 16 Zusatzplatinen sowie die Hauptplatine `SlabBoard_v13` sind auf **schwarz (`F.Mask #000000`)** mit weißem Siebdruck (`#f4f4f4`) und **ENIG** eingestellt.

## Faktencheck V16 & V17 (22.11.2026)
| Alte Aussage | Korrektur | Quelle |
|---|---|---|
| Alle Preis-Summen in `BOARDS_UEBERSICHT.md`: „offen" (V15) | Exakte Summen für alle 16 Zusatzplatinen berechnet und hinterlegt (`bom/boards/*.csv`) | `bom/boards/*.csv`, DigiKey, Mouser, LCSC |
| `SlabGPU_V100` / `SlabGPU_V100_Dual`: 268-mm-PCIe-x16-Karten-Riser mit TX↔RX-Dreher & `TLV1117-3.3` LDO | Neu in V17: **`SlabGPU_V100_SXM2_Single` (58,01 EUR)** & **`SlabGPU_V100_SXM2_Dual` (113,89 EUR)** als 6-Lagen-Direct-SXM2-Chip-Carrier (140×78 mm, 2 oz Power, `74221-101LF`, OCuLink A=RX/B=TX korrigiert, `TPS563201DDCR` 3,3V-Buck, DRC 0/0) | `boards/v100_sxm2/`, `research/V100_SXM2_UND_GAMING_STACK.md` |
| `P1o`/`P3o` Pogo-Stapelverbinder (Bandbreiten-Limit & 14↔30-Pin-Mismatch) | Neu in V17: **`SlabLink_V17` (31,68 EUR, 4L, 60×28 mm, DRC 0/0)** mit Samtec `SEAF-20`/`SEAM-20` (USB4 40 Gbps) + `UMPS-02`/`UMPT-02` (48 V / 18 A) | `boards/v17/SlabLink_V17/`, `research/SLAB_V17_PRIVAT_UPGRADE.md` |
| `SlabBatt_3S`: `F1` = `SF-1206F050-2` (0,5 A!) & 4 Positionen offen | Korrigiert auf **`Bourns SF-1206F500-2` (5 A / 32 VDC)**, alle 14/14 Positionen bepreist (**1,25 EUR**); `SlabDock` (**12,06 EUR**) und `SlabPWR` (**4,34 EUR**) ergänzt | `boards/powerbank/SlabBatt_3S/`, `research/FAILSAFE_KLEINTEILE_V17.md` |
