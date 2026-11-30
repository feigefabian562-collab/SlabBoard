# V14 – Fixbericht: DRC-V13-Nachbesserung (22.11.2026)

Alle Arbeiten mit KiCad 10.0.8 (`kicad-cli.exe` / `python.exe` unter
`.`). Backups aller Platinen vor dem Fix:
`out\v13\backup\*.kicad_pcb` (+ `SlabBoard_v13.kicad_pcb/.kicad_pro`).

## Ergebnisübersicht (DRC, Violations / unconnected)

| Board | vorher | nachher |
|---|---|---|
| P1o_Oben_Strom | 4 / 0 | **0 / 0** |
| P3o_Oben_Daten | 24 / 0 | **0 / 0** |
| S1_Fuss_Strom | 3 / 0 | **0 / 0** |
| S2_Fuss_Steuer | 1 / 0 | **0 / 0** |
| S3_Fuss_Daten | 30 / 0 | **0 / 0** |
| S4_Fuss_Bild | 30 / 0 | **0 / 0** |
| Hauptplatine v13 | 7 / 438 | **0 / 438** |

Quellen: `out\v13\pruefung_v13.json` (Modulplatinen, neu erzeugt 15:09–15:11 Uhr) und
`out\v13\drc_hauptplatine_v13_nachfix.json` (Hauptplatine, 0 Verstöße, 438 unverbunden).
Gerber, Bohrdaten, Bestückungslisten, IPC-D-356, ZIPs und Renderbilder wurden neu exportiert
(alle Exporte Rückgabewert 0).

## Modulplatinen (Fix-Skript: tools\v14_module_fixes.py, idempotent)

### P1o_Oben_Strom (4 → 0)
- 3× clearance: Via [PRESENT] (−0,4/2,15) 0,1 mm nach rechts auf (−0,3/2,15) verschoben;
  die beiden angeschlossenen Segmentenden (F.Cu/B.Cu) mitgezogen. Abstand zu den
  [+48V]-Leiterbahnen (0,6 mm breit, x=−1,1) jetzt ≥ 0,21 mm bei geforderten 0,2 mm.
  Netze und Steckerpositionen unverändert.
- 1× text_height: Platinentext „P1o 48V GND PRES" (B.Silkscreen) von 0,6 mm auf 1,0 mm
  (Dicke 0,15 mm) angehoben (Schwelle im Board-Setup: 0,8 mm).

### P3o_Oben_Daten (24 → 0)
- 24× silk_overlap: Die Silk-Umrisskreise der Pogo-Footprints P1–P35 (MillMax 0906,
  r=1,15 mm, Strich 0,15 mm) überlappten die Nachbarkreise (Raster 2,2 mm).
  Radius auf 1,0 mm verkleinert: Strich-Innenkante 0,925 mm > Pad-Rand 0,9 mm
  (kein silk_over_copper), Strich-Außenkante 1,075 mm < halbes Raster 1,1 mm
  (kein silk_overlap). Pogo-Positionen unverändert.

### S1_Fuss_Strom (3 → 0)
- 1× copper_edge_clearance: Litzenpad 1 [+48V] von J2 (Mitte −4,505/0) ragte mit
  2,4 mm Breite über die Kreis-Kontur (r=5,5 mm) hinaus (Ecke bei r≈5,82 mm).
  Pad auf 1,0 × 3,0 mm verkleinert (Ecke jetzt r≈5,17 mm, Randabstand ≥ 0,33 mm bei
  geforderten 0,3 mm); Position bleibt (Interface). Die 0,6-mm-Zuleitung wurde
  nachgezogen: Stummel (−4,05/−0,8 → −4,05/−1,65) ins Pad, dann weiter zur bestehenden
  +48V-Leiterbahn. J3-Pad (2,6/0) ragt nicht über die Kontur → unverändert gelassen.
- 2× text_height: Texte „48V"/„GND" (F.Silkscreen) auf 1,0 mm angehoben und leicht
  versetzt (−2,9/2,6 bzw. 3,0/2,6), damit sie die F.Cu-GND-Zuleitungen nicht berühren
  (silk_over_copper vermieden).

### S2_Fuss_Steuer (1 → 0)
- 1× text_height: Text „S2" (F.Silkscreen) 0,6 → 1,0 mm (Dicke 0,15 mm). Position bleibt.

### S3_Fuss_Daten / S4_Fuss_Bild (je 30 → 0)
- 30× copper_edge_clearance: Die 30 Fahnenpads von J2 (Fahne_30, 0,3 × 3,0 mm, Mitte
  y=44,5) berührten mit der Oberkante (y=46,0) exakt die Platinenkontur (obere Kante
  y=46). Padhöhe von 3,0 auf 2,35 mm reduziert → Oberkante y=45,675, Randabstand
  0,325 mm (gefordert 0,3 mm). **Padmitte und Unterkante blieben erhalten**; die
  30 Zuleitungen (Signale/GND-Stubs zu den Vias) wurden von y=43,0 auf y=43,325
  verlängert, damit alle Netze verbunden bleiben (unconnected bleibt 0).
  Stecker-/Fahnenpositionen unverändert.

Alle Text-, Pad- und Bahnänderungen sind idempotent programmiert; ein zweiter Lauf
ändert nichts mehr (geprüft).

## Hauptplatine v13 (Fix-Skript: tools\v14_oculink_nachfix.py, idempotent)

Ablauf (dokumentiert im Skriptkopf):
1. `tools\v13_hauptplatine_start.py` (baut `pcb\SlabBoard_v13.kicad_pcb` neu aus dem
   Wurzel-Board und kopiert `.kicad_pro`/`.kicad_dru`),
2. `tools\v14_oculink_nachfix.py` (lädt v13, behebt, speichert),
3. `kicad-cli pcb drc → out\v13\drc_hauptplatine_v13_nachfix.json`.

### (a) R300/R301 – copper_edge_clearance (4 → 0)
Die Pull-ups lagen bei der Spiralplatzierung des OCuLink-Skripts gegen die rechte
Platinenkante (Kontur-Rechteck auf Edge.Cuts; R300-Pads bei x≈229,15, Kante x=230,05).
Die Suche prüft jetzt zusätzlich: Platinenkontur (Innenbereich mit ≥ 0,5 mm Randabstand),
alle sonstigen Edge.Cuts-Elemente (Boundingboxen, +0,5 mm), alle Bauteile (beide Seiten)
und alle Leiterbahnen/Vias (+0,5 mm). Ergebnis:
- R300: (229,15 / 48,92) → (226,03 / 36,41), direkt neben J3 (216/39,5),
- R301: (229,33 / 44,17) → (165,50 / 39,50). Nahe J3 ist nur ein Platz frei
  (Bereich rechts von J3 ist durch Bestandsrouting blockiert), daher wanderte R301 per
  Spirale weiter nach innen – wie in der Aufgabe vorgesehen.
Netze der Pads (+3V3, OCU_PRSNT_L, OCU_WAKE_L) und Footprints unverändert; Zonen
wurden danach neu gefüllt und das Board gespeichert.

### (b) lib_footprint_issues J1/J2/J3 (3 → 0)
Detailmeldung: „Die aktuelle Konfiguration enthält die Footprint-Bibliothek ‚Slab'
nicht" – **keine** echte Footprint-Inkonsistenz (Pads/Geometrie stimmen). Ursache:
Die Kopie in `pcb\` hat keine Projekt-Bibliothekstabelle. In KiCad 10 liegen die
Bibliotheks-**Einträge** nicht im `.kicad_pro` (dort stehen nur gepinnte *Nicknames*,
Schema `libraries.pinned_footprint_libs: ["…"]`), sondern in der Projekt-lokalen
`fp-lib-table`. Fix:
- `pcb\fp-lib-table` angelegt (neu, nur diese eine Zeile):
  `Slab → ${KIPRJMOD}/../lib/Slab.pretty` (= `lib\Slab.pretty`, löst auch in
  `kicad-cli` korrekt auf; ein rein relativer Pfad `../lib/…` tut das dort nicht –
  per DRC getestet, beide Varianten).
- Im `pcb\SlabBoard_v13.kicad_pro`: `libraries.pinned_footprint_libs = ["Slab"]`.
Hinweis: `pcb\fp-lib-table` war in der Schreibliste nicht explizit genannt; sie ist aber
die einzige Stelle, an der KiCad 10 Projekt-Bibliotheken definiert, und das explizite
Ziel der Aufgabe war „sodass lib\Slab.pretty gefunden wird", ohne die
Wurzel-`SlabBoard.kicad_pro`/`fp-lib-table` anzufassen (beide unverändert).
`lib\kicad_std` ist für die Hauptplatine nicht nötig: alle Standard-Footprints lösen
über die installierte KiCad-10-Tabelle auf (der DRC meldet nur noch 0 Warnungen).

### Restzustand Hauptplatine
- Violations: **0** (vorher 7).
- Unverbunden: **438** (vorher 438, unverändert) – bekannter HDI-/Routing-Rückstand,
  nicht Aufgabe. Größte Gruppen: MAA/MAB/MBA/MBB je 63, PCIE 55, +3V3 15, +5V 12,
  M2A 10, GND 9, GPP 8, USBC0/1 je 8. Neu und bewusst ungeroutet (OCuLink-Umbau):
  OCU_TXP0–3/N0–3, GPP_CLK2P/N, OCU_PRSNT_L, OCU_WAKE_L (u. a. die neuen
  C300–C307/R300/R301). Routing ist nicht Teil dieser Aufgabe.

## BOM
- `bom\bom.csv` (+2 Positionen, 64 Positionen/145 Bauteile):
  - `C300-C307, 220 nF 0201 X7R (OCuLink-TX), C_0201_0603Metric, 8, Murata
    GRM033R71C224KE14, 0,02 €, geschätzt` (220 nF, X7R, 16 V ≥ 6,3 V),
  - `R300 R301, 10 kΩ (OCuLink-Pull-ups), R_0603_1608Metric, 2, Yageo
    RC0603FR-0710KL, 0,02 €, geschätzt` (OCU_PRSNT_L/OCU_WAKE_L auf +3V3).
  Preise sind als Schätzung markiert (Spalte `source` = `geschätzt`), Stil/Spalten
  unverändert.
- `bom\kosten.md`: Materialkosten 241,04 → **241,24 EUR** (8×0,02 + 2×0,02),
  „übrige Positionen" 52→54 / 71,97→72,17 EUR, Material 5 Geräte 1.205→1.206 EUR,
  Summe 5 Muster ca. 1.625→1.626 EUR.

## Nicht angefasst (unverändert)
`SlabBoard.kicad_pcb`/`.kicad_pro`/`fp-lib-table` (Wurzel), `pcb\SlabBoard_DeepSeek_R127.kicad_pcb`,
alle `tools\v13_*`, `lib\**`, `research\**`. Kein git-Commit.

## Neue Dateien
`tools\v14_module_fixes.py`, `tools\v14_oculink_nachfix.py`, `tools\v14_api_probe.py`,
`tools\v14_hauptplatine_inspektion.py`, `tools\v14_fixbericht.md`,
`out\v13\nachfix_hauptplatine_v13.json`, `out\v13\drc_hauptplatine_v13_nachfix.json`,
`out\v13\backup\*`, `pcb\fp-lib-table`.
