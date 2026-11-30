# V15 – Alle Platinen schwarz (Lötstoppmaske) – Bericht

Datum: 2026-11-22 · tool: black-boards · KiCad 10.0.8 (`kicad-cli.exe` + `python.exe` unter `.`)

## Methode

Schwarz ist kodiert als Farb-Token im `(stackup …)`-Block der `.kicad_pcb` (exakt Wurzel-Schema `SlabBoard.kicad_pcb`):

- `F.Mask` / `B.Mask`: `(color "#000000")` – Lötstoppmaske schwarz
- `F.SilkS` / `B.SilkS`: `(color "#f4f4f4")` – Silkscreen hell (weiß)

Ablauf je Board: Sicherung → Farb-Tokens setzen (nur Farbe, sonst nichts) → Zonen füllen (`ZONE_FILLER` + `SaveBoard`, pcbnew 10) → DRC vorher/nachher gegen Soll → Export (Gerber/Drill/Pos/IPC356/Render/ZIP). Render mit `--use-board-stackup-colors`, damit die Maske schwarz gerendert wird. Skripte sind idempotent.

## Ergebnis

| Board | Farbe vorher | Farbe nachher | DRC vorher (Verst./unverb.) | DRC nachher | Soll | Export rc |
|---|---|---|---|---|---|---|
| P1o_Oben_Strom | schwarz #000000 (schon vorhanden) | unverändert schwarz | 0/0 | 0/0 | 0/0 ✓ | 0 |
| P3o_Oben_Daten | schwarz (schon vorhanden) | unverändert schwarz | 0/0 | 0/0 | 0/0 ✓ | 0 |
| S1_Fuss_Strom | schwarz (schon vorhanden) | unverändert schwarz | 0/0 | 0/0 | 0/0 ✓ | 0 |
| S2_Fuss_Steuer | schwarz (schon vorhanden) | unverändert schwarz | 0/0 | 0/0 | 0/0 ✓ | 0 |
| S3_Fuss_Daten | schwarz (schon vorhanden) | unverändert schwarz | 0/0 | 0/0 | 0/0 ✓ | 0 |
| S4_Fuss_Bild | schwarz (schon vorhanden) | unverändert schwarz | 0/0 | 0/0 | 0/0 ✓ | 0 |
| slabpack_normal | schwarz ("Black"/"White") | #000000 / #f4f4f4 (Wurzel-Schema) | 0/0 | 0/0 | 0/0 ✓ | 0 |
| slabpack_slim | schwarz ("Black"/"White") | #000000 / #f4f4f4 (Wurzel-Schema) | 0/0 | 0/0 | 0/0 ✓ | 0 |
| SlabGPU_V100 | KEIN Stackup (Standardfarbe) | Stackup eingefügt: #000000 / #f4f4f4 | 171/39 | 171/39 | 171/39 ✓ | 0 |
| SlabGPU_V100_Dual | KEIN Stackup (Standardfarbe) | Stackup eingefügt: #000000 / #f4f4f4 | 638/129 | 638/129 | 638/129 ✓ | 0 |
| pcb/SlabBoard_v13 | schwarz (von Wurzel kopiert) | unverändert | – | 0/438 | 0/438 ✓ | nur Render: 0 |
| SlabBoard.kicad_pcb (Wurzel) | schwarz #000000 | unangetastet (nur geprüft) | – | – | – | – |
| pwr/SlabPWR.kicad_pcb | schwarz #000000, Silk "White" | unangetastet (nur geprüft) | – | – | – | – |

DRC-Kommando wie vorgegeben: `kicad-cli pcb drc --format json --severity-all --refill-zones -o out.json board.kicad_pcb` – ausgeführt in der jeweiligen Board-Umgebung (mit `.kicad_pro`/`.kicad_prl`/`fp-lib-table`), sonst fehlen die Projekt-DRC-Ausschlüsse und die Zahlen sind verfälscht.

## Renders

- Neue schwarze Render: `boards/bilder/<Board>_top_schwarz.png`, `_bottom_schwarz.png`, `_oben_flach_schwarz.png` für alle 10 Platinen; zusätzlich `boards/bilder/slabv13_top_schwarz.png` / `slabv13_bottom_schwarz.png` (für pcb/SlabBoard_v13 gab es vorher keine Render).
- Board-Verzeichnisse: `top/bottom/oben_flach`-PNGs neu exportiert (jetzt schwarz), Fertigungs-ZIP `<Board>_fertigung.zip`, `fab/` mit Gerber/Drill/Pos/IPC356.
- Pixel-Nachweis (Raster-Mittelwert): S1 vorher RGB 28.8/35.9/22.7 (grünstichig) → nachher 19.9/18.7/10.9 (neutral schwarz); SlabGPU_V100 vorher 30.8/32.3/23.7 → nachher 11.0/10.9/9.8.

## Hinweise

- **V100**: Erster Durchlauf auf alter Dateiversion (DRC 151/23 bzw. 631/111 verifiziert, Soll damals). Lead hat die V100-Boards danach regeneriert (OCuLink-Pinout-Fix, Stand ~17:55). Schwarz wurde auf die NEUEN Dateien erneut angewendet und DRC-Soll der Regeneration exakt gehalten: Single 171/39, Dual 638/129 (vorher = nachher, keine Verschlechterung). Backup der Lead-Dateien: `out/v15_black/backup_v100_neu/`. Fab/Render/ZIP der V100 wurden aus den neuen Dateien neu exportiert (rc=0).
- **pcb/SlabBoard_v13.kicad_pcb** wird parallel von einem anderen tool geändert (Footprint-Positionen/RefDes, NICHT von black-boards). DRC 0/438 und Render beziehen sich auf den Stand ~17:52.
- **Dateiformat**: kicad-cli 10.0.8 hat beim Öffnen die `.kicad_pro` von slabpack/v100 migriert (neue Default-Felder, DRC-neutral). slabpack-`.kicad_pcb` wurden beim Load/Save (Vorgabe-Verfahren) von KiCad-9- auf KiCad-10-Format migriert; Geometrie/Netze/Positionen unverändert (Token-Fingerprint, DRC 0/0 unverändert).
- v13-Platinen sind byte-identisch mit der Sicherung (keine Änderung nötig, Farbe war schon da).
- Kein `git commit` erstellt.

## Dateien / Nachweise

- Skripte (neu, idempotent): `tools/v15_black_make.py` (Sicherung+Farbe+Füllung), `tools/v15_black_drc.py` (DRC nachher+Soll), `tools/v15_black_drc_before.py` (DRC vorher mit Projektumgebung), `tools/v15_black_export.py` (Fab/Render/ZIP + _schwarz-Kopien)
- Ergebnisse: `out/v15_black/make.json`, `drc.json`, `drc_before_env.json`, `export.json`, `make_v100.json`, `drc_v100.json`, `drc_before_v100.json`, `export_v100.json`
- Sicherungen: `out/v15_black/backup/` (Ursprung vor Farbänderung), `out/v15_black/backup_v100_neu/` (Lead-Dateien nach OCuLink-Fix)
