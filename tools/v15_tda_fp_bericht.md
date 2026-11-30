# v15: TDA21490 PG-TIQFN-41 – Footprint gebaut (Kurzbericht)

Stand: 22.11.2026, Footprint-Bau-tool. Nur Bibliothek erweitert – Platine unverändert, kein git commit.

## Was gebaut wurde

- Neu: `lib/Slab.pretty/TDA21490_PG-TIQFN-41.kicad_mod` (41 SMD-Pads, F.Cu, Nummern als Text „1“–„41“).
- `research/TDA21490_FOOTPRINT.md`: Abschnitt „9. Gebaut“ angefügt (nur dieser Abschnitt).
- Referenz-Stil der Bibliothek übernommen: Doku im `descr` mit [V]/[T]-Markern, Courtyard/Fab/Silk minimal.

## Geometrie – Quelle jeder Zahl

| Maß | Wert | Quelle |
|---|---|---|
| Package-Umriss (F.Fab) | 5,00 × 6,00 mm | TDA21472-Datenblatt Rev. 2.0 S. 20 Fig. 14, vektoriell (PyMuPDF): Umriss 209,40 × 251,32 pt, Maßstab 41,88 pt/mm auf beiden Achsen konsistent → 5,00 × 6,00 mm [V] |
| Randpads 1–39 | 0,70 × 0,25 mm (0,25 entlang Kante, 0,70 senkrecht) | Eagle-XML `IFX-PG-IQFN-39-7-V.lbr` (dx/dy mit rot); Quercheck Fig. 14: Padbreite 10,41 pt = 0,249 mm [V] |
| Pitch | 0,45 mm | Eagle-XML; Fig. 14: Label-Pitch 18,8 pt = 0,449 mm [V] |
| Pad-Verteilung | links 9 Pads (Lücke 1,08 mm zw. 6/7), unten/rechts/oben je 10 (rechts Lücke 0,63 mm zw. 24/25) | Eagle-XML; Fig. 14-Labelpositionen bestätigen das asymmetrische Muster [V] |
| Pad 40 (PGND-EP) | 1,75 × 1,95 mm bei (−0,87475; +1,275) | Eagle (dx=1,95/dy=1,75, rot=R90 → Achsen getauscht); bestätigt durch Fig. 17: Stencil-Fensterfeld 92 × 103 pt ≈ 1,75 × 1,95 mm [V] |
| Pad 41 (GATEL) | 0,45 × 0,30 mm bei (−1,52475; −0,25) | Eagle-XML [V] |
| Courtyard | Pad-Außenkante + 0,25 → 6,10 × 7,10 mm | Eagle tPlace = 6,2 × 7,2 mm (0,05 größer, Platzierungskontur) [V] |
| Lötstopp | Board-Default (0,05 mm Aufweitung) | Eagle `stop=no` = DRC-generierte Öffnung, nicht Pad-Kante; daher kein Pad-Wert gesetzt [V] |
| Paste | Randpads = Pad; Pad 40/41 **ohne Paste** | Eagle tCream nur auf den 39 Randpads [T] |

## Pin-Mapping (aus Eagle-Symbol TDA21490.lbr, 41 Pins)

1=VOS, 2=LGND, 3=VCC, 4=VDRV, 5/7–9/20–24/40=PGND, 6/41=GATEL, 10–19=SW, 25–30=VIN, 31=NC, 32=PHASE, 33=BOOT, 34=PWM, 35=EN, 36=TOUT/FLT, 37=OCSET, 38=IOUT, 39=REFIN. Stimmt exakt mit der Aufgaben-Pinliste überein [V].

## Verifikation (KiCad 10.0.8, pcbnew-Python)

- `pcbnew.FootprintLoad`: erfolgreich, **41 Pads**, Nummern „1“–„41“ als Text.
- Soll-Ist-Vergleich aller 41 Pad-Positionen und -Größen gegen die Eagle-XML-Werte: **0 Abweichungen** (Toleranz 1 µm).
- Pitch-Reihen geprüft: unten 9×0,45 / rechts 0,45 mit Lücke 0,625 / oben 9×0,45 / links 0,45 mit Lücke 1,075 – exakt wie Eagle.
- Pad 40/41: Rechteck (`rect`), Layer F.Cu+F.Mask (pastefrei); Randpads: `roundrect` (Kantenradius 0,0625), F.Cu+F.Paste+F.Mask.
- `solder_mask_margin`-Token bewusst weggelassen: KiCad 10 behandelt „0“ als „nicht gesetzt“; Eagle `stop=no` entspricht der DRC-generierten Öffnung (Board-Default 0,05 mm).
- Kein DRC-Lauf (Footprint nicht auf der Platine platziert; Platine nicht angefasst).

## Offene Punkte [T]

1. **Paste auf Pad 40:** Datenblatt Fig. 17 (Recommended Stencil Design) zeigt gefensterte Stencil-Öffnungen auf dem PGND-EP (~17 Fenster im Feld 1,75 × 1,95 mm). Eagle-Daten führen keine Cream auf Pad 40/41 → Footprint bewusst pastefrei. Vor Produktion entscheiden: Stencil nach Fig. 17 fenstern (empfohlen) oder pastefrei lassen.
2. **Pad 41 (GATEL)** darf laut Datenblatt (S. 15) nicht extern beschaltet werden – Pad bleibt im Footprint, im Layout unbelegt lassen.
3. **3D-Modell:** nicht vorhanden; Platzhalter-Modell `Slab_PowerStage_5x6_PH.wrl` nicht referenziert (passt nur grob).
