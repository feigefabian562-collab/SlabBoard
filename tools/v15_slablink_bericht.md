# v15 – SlabLink 2.0: Footprint-Baubericht (22.11.2026)

Autor: Footprint-Bau-tool (slablink-fp) · Projekt: SlabBoard · Scope: **nur Bibliothek**, Platine unverändert, kein git commit.

## 1. Ergebnis

| Datei | Inhalt | Status |
|---|---|---|
| `lib/Slab.pretty/SlabLink2_SEARAY_200.kicad_mod` | Signalfeld SEAM8-50-S02.0-S-04-2-K, 200 SMD-Pads A1–D50 + 2 NPTH | **gebaut, pcbnew-verifiziert** |
| `lib/Slab.pretty/SlabLink2_Pogo_Ring_48V.kicad_mod` | Stromring: 8× Mill-Max 0850 (TH) + 2× PRSNT (SMD) | **gebaut, pcbnew-verifiziert** |
| `research/mind_link.md` | neuer Abschnitt „11. Gebaut (22.11.)" | angefügt |
| `tools/v15_slablink_bericht.md` | dieser Bericht | – |

## 2. Datenlage SEARAY (aus den PDFs, jede Zahl mit [V]/[U])

Quellen: `research/datasheets/mind/samtec_seam8_seaf8_spec.pdf` (PSS), `samtec_seaf8_catalog.pdf` (F-226-Katalogseite), Samtec-Prints von suddendocs.samtec.com (MKT-Prints SEAM8/SEAF8, Footprint-Prints `seam8/seaf8-xx-…-tr-footprint.pdf`, SEAX8-Processing-Recommendations) – temporär heruntergeladen, Text **und Vektorgeometrie** ausgewertet.

| Größe | Wert | Beleg |
|---|---|---|
| Reihenzahl bei „-04" | **4 Reihen** (A–D); -08 = 8 Reihen | [V] Bestellcode + Print „-04: 4 ROWS" |
| Kontakte | 4 × 50 = **200** | [V] Bestellcode (Positionen –10…–50 je Reihe) |
| Spaltenpitch | **0,80 mm** | [V] Print „E EQ. SPCS @ 0.800"; Vektormessung 0,797/0,804 mm |
| Reihenpitch | **1,2 / 0,8 / 1,2 mm** (A–B, B–C, C–D) | [V] Footprint-Print FIG 3 „3.20 REF = 1.20 (2 PLCS) + 0.80"; über −06 (5.20), −08 (7.20), −10 (9.20) querbestätigt; Seite-1-Vektormessung: Lücken 1,199/0,797/… mm |
| Padgröße | **0,50 × 0,50 mm** SMD | [V] „0.50 (TYP)" + Vektormessung: 237 Pads à 0,50 × 0,50 |
| Stencil-Apertur | 0,62 × 0,63 mm, versetzt | [V] Footprint-Print S. 2 (Vektormessung 237 Aperturen; Text „0.627 (TYP)") |
| NPTH | 2× Ø **1,45 ± 0,08 mm** | [V] Print „1.450±0.08 NPTH (2 PLCS)" |
| NPTH-Position x | ±21,28 mm für -50 (= 1,68 mm außerhalb äußerer Padspalte) | [V] Vektormessung -30-Figur (±13,28 bei Halbfeld 11,6) |
| NPTH-Position y | Feldmittellinie | [U] Messung -30×-08: links −2,25 / rechts 0,00 mm rel. Feldmitte – Asymmetrie ungeklärt |
| Gehäuse | 53,62 × 12,48 mm (C × A) | [V] Katalog SEAM8: C(−50) = 53,62, A(−04) = 12,48; im Footprint-Print gezeichneter Umriss ist 8,31 mm breit (−08) = SEAF8-Breite 8,30 [V] → Zuordnung A = Gesamtbreite inkl. Crimp-Tails offen [U] |
| Padnummern | A1…D50, PIN A1 als Ecke | [V] Prints „PIN A1/A30/H1/H30"; absolute Pin-1-Ecke gegen K-Dot am Realteil offen [U] |
| Stromtragfähigkeit | 1,3 A/Kontakt (Katalog) / 0,9 A (PSS, 18 Leitungen) | [V] beide Werte in den PDFs; PSS-Konservativwert 0,9 A verwendet |
| Stackhöhe | 7 mm (SEAM8 -S02.0 + SEAF8 -05.0) | [V] Katalog „MATED HEIGHTS (7.00)" |

**Antwort auf die Prüffrage:** SEAM8-50 hat **4 Reihen × 50 = 200 Kontakte**, nicht 8 × 50 (8 Reihen = „-08"). Das Feld ist zudem **kein** gleichmäßiges 0,8-mm-Raster: die Reihen liegen paarweise 0,8 mm, Paare 1,2 mm auseinander (Samtec: „leads in pairs with alternating pitches of 1.20 mm and 0.80 mm" [V]).

## 3. Datenlage Mill-Max (085X-Hochstrom-Pogo)

Quelle: `research/datasheets/mind/millmax_08xx_high_current_pogo.pdf` (PR617).

| Größe | Wert | Beleg |
|---|---|---|
| Dauerstrom | **9 A** (10 °C Erwärmung, freie Luft) | [V] „9 amps continuous current at a low 10° C temperature rise" (0850–0853) |
| Plunger-Ø | .050 = **1,27 mm** | [V] Zeichnung 0850 |
| Mid-Stroke | .045 = **1,14 mm** | [V] |
| Max-Stroke | .090 = **2,29 mm** | [V] |
| Montage | **TH** „designed for through hole mounting", Loch .040 min = 1,02 mm, Flansch Ø .111 = 2,82 mm | [V] |
| Gesamtlänge | .304 = 7,72 mm (Arbeitsweg .204) | [V] Zeichnung |
| Federkraft | ~25 g initial, ~130 g @ Mid-Stroke (Federn 82/83) | [V, Tabelle im PDF] |
| Lebensdauer | ≥ 1.000.000 Zyklen | [V] |
| SMD-Variante | 0871 „Surface Mount" – **keine** 9-A-Freigabe im PDF | [U] 9 A nur für 085X dokumentiert |

**Abweichung vom Auftrag („SMD-Pads je Pogo"):** die 9-A-Pogos sind laut Datenblatt ausschließlich TH. Die 8 Power-Pads sind daher **TH** (Bohrung 1,1 mm ≥ .040 min [V], Pad Ø 3,0 mm für Flansch 2,82 mm [V]); nur die 2 PRSNT-Pads sind SMD (Ø 1,8 mm, Mill-Max-0906-Stil wie vorhandenes `MillMax_0906_SMT` [V Lib]). SMD-Strompogo erst nach Rückfrage bei Mill-Max (0871-Rating).

## 4. Leistungsrechnung Pogo-Ring (dokumentiert)

- 240 W / 48 V = **5 A** Gesamtstrom.
- 4 × 9 A = **36 A** Kontaktkapazität [V] → **7,2× Marge**, je Pin 1,25 A (Erwärmung ≪ 10 K).
- GND: 4 × 9 A = 36 A Rückstrompfad.
- Blind-Mate-Toleranz: Führungstoleranz ±1 mm (mind_link 6.2) < Mid-Stroke 1,14 mm [V] → bei Maximalversatz noch ≥ 0,14 mm Federweg.
- Kriechstrecke: min. 48-V/GND-Mittenabstand 15 mm (Pogo-Ø 2,82 mm) → IEC-62368-Anforderung für 48 V weit übererfüllt [U: exakter Tabellenwert nicht nachgeschlagen].
- Federkraft gesamt: 10 × 130 g ≈ **1,3 kgf** bei Mid-Stroke → Magnetkraft ≥ 3 kgf empfohlen [U, Auslegungsregel].

## 5. pcbnew-Verifikation (KiCad 10, Python-API)

```
SlabLink2_SEARAY_200: 202 Pads geladen (200 SMD + 2 NPTH)
  Padnummern A1..D50 vollständig, keine fehlend/extra
  Spaltenpitch x: [0.8] mm (Soll 0.80)          OK
  Reihenpitch y: 1.2 / 0.8 / 1.2 mm (Betrag)    OK
  Padgroesse A1: 0.50 x 0.50 mm                 OK
  NPTH: 2x, Drill 1.45 mm, bei x = ±21.28 mm    OK
SlabLink2_Pogo_Ring_48V: 10 Pads
  P1..P4 (48V): (±15, ±30) mm, TH 3.0/Drill 1.1
  P5..P8 (GND): (0, ±30), (±15, 0) mm, TH 3.0/Drill 1.1
  P9/P10 (PRSNT): (±4.5, 30) mm, SMD 1.8
  min. 48V-GND-Abstand: 15.0 mm; Marge 7.2x
```

Beide Footprints lassen sich fehlerfrei mit `pcbnew.FootprintLoad()` laden (KiCad 10 s-expr-Syntax OK).

## 6. Offene Punkte

1. **NPTH-y-Position** (Asymmetrie im -30×-08-Print) gegen Samtec-Application-Engineering klären; Löcher sind nur für die -GP-Option nötig.
2. **Pin-1-Ecke absolut** (A1 oben links angenommen) am Realteil über den K-Dot verifizieren.
3. **SEAM8-Geäusebreite**: A = 12,48 mm (Katalog) vs. 4,30/8,30-mm-Umriss im Footprint-Print – Zuordnung klären; Courtyard bewusst mit dem größeren Wert gebaut.
4. **PRSNT-MPN/Stroke** (Mill-Max 0906 vs. 0850-Hub) bestätigen; „schließt zuletzt" ggf. über Tiefer-Montage erzwingen.
5. **Dock-Gegenstück** SEAF8-50-05.0-S-04-2-K (gleiches Padfeld, Gehäuse 4,30 × 53,62 mm [V]) als separates Footprint nachziehen.
6. Magnetauslegung gegen 1,3-kgf-Federkraft (mind_link Punkt 10).

## 7. Dateien (neu/geändert)

- `lib/Slab.pretty/SlabLink2_SEARAY_200.kicad_mod` (neu)
- `lib/Slab.pretty/SlabLink2_Pogo_Ring_48V.kicad_mod` (neu)
- `research/mind_link.md` (Abschnitt „11. Gebaut (22.11.)" angefügt)
- `tools/v15_slablink_bericht.md` (neu)
- Kein git commit. Platine nicht angefasst.
