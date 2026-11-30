# SlabBatt_3S – Interne 3S1P-Batterie-Trägerplatine (ENTWURF – NICHT BESTELLEN)

> [!WARNING]
> **Status: 2-lagig, 1 oz (35 µm), Entwurf Rev 1 - NICHT BESTELLEN!**
> Auf dem Bestückungsdruck der Platine selbst ist ausdrücklich **`ENTWURF Rev 1 – nicht bestellen`** vermerkt. Frühere Übersichtsberichte (V22) führten dieses Board fälschlich als „4L, 2 oz Außen“ - real sind `.kicad_pcb` und Gerber-Export **2-lagig mit 1 oz Kupfer** (`In1.Cu` und `In2.Cu` sind leer).

## Technische Ist-Daten (ehrlicher Prüfstand V25)

| Merkmal | Tatsächlicher Stand (`SlabBatt_3S.kicad_pcb`) |
|---|---|
| **Außenmaße** | `68,0 × 50,0 mm` (4× M3-Befestigung `H1–H4`) |
| **Lagenaufbau** | **2-lagig (`F.Cu` / `B.Cu`), 1 oz (35 µm)**, 1,6 mm FR-4, Lötstopp `#000000`, ENIG |
| **Freigabestatus** | **Entwurf - nicht bestellen** (Hauptplatine `SlabBoard` besitzt seit V9 keinen Gegenstecker `J19` mehr; Strompfade für Dauerlast knapp) |
| **DRC-Stand** | Geometrisch `0` Verstöße / `0` unverbunden (Bohrung–Kupfer nachgeprüft `≥ 0,20 mm`), aber kein zugehöriger Schaltplan (`.kicad_sch`) |
| **Stromtragfähigkeit** | Passiver Träger: `BAT_P` (`1,2 mm`, 1 oz) und `B±` (`1,0 mm`, 1 oz) reichen knapp für `≤ 3 A` Dauerstrom; `J3` (2,54-mm-Stiftleiste) und `0,25 mm²`-Litzen zum externen 3S-PCM liegen an der Belastungsgrenze |
| **Absicherung** | `F1`: Bourns `SF-1206F500-2` (`5 A / 32 VDC`, 1206 flink) |

## Schaltungsübersicht & Anschlüsse

- **`TB1–TB4`:** THT-Lötpads für Nickel-Zellenlaschen (`B−`, `B1`, `B2`, `B+` für 3S1P Pouch-LiPo).
- **`J3` (1×06, 2,54 mm):** Verbindung über Litzen zum aufgeklebten externen 3S-Li-Ion-PCM (`4,2 V/Zelle`, kein LiFePO4!).
- **`J2` (`JST B4B-XH-A`):** 4-poliger Balancer-/Messabgriff (`B−`, `B1`, `B2`, `B+`).
- **`J1` (`Molex Pico-Lock 205338-0006`, 6-pol. RA SMD):**
  - Pin `1, 2`: `BAT_P` (hinter `F1` 5 A)
  - Pin `3`: `BAT_NTC` (`TH1/TH2`, 10 kΩ NTC B3435)
  - Pin `4`: `BAT_ID` (offen / `TP3`)
  - Pin `5, 6`: `BAT_N` (`P−` vom PCM)

## Vor einer eventuellen späteren Fertigung zwingend zu klären

1. **Gegenstelle auf `SlabBoard`:** Entweder `J19` inkl. Ladeschaltung (`BQ25770G` + `BQ34Z100`) wieder einplanen oder Konzept verwerfen.
2. **Kupferquerschnitt & PCM-Anbindung:** Für Ströme `> 3 A` Leiterbahnbreiten deutlich vergrößern (bzw. echtes 2-oz-Kupfer bestellen) und `J3` durch hochstromfähige Direktlöt-Pads ersetzen.
3. **Schaltplan & DRC-Regeln:** Vor Freigabe `.kicad_sch` mit `ERC = 0` anlegen und `hole_clearance` in `SlabBatt_3S.kicad_pro` auf `error` setzen.
