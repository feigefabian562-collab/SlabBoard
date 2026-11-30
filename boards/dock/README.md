# SlabDock – Dock-Board für den SlabBoard-Stapel

Gegentisch-Platine unter dem stapelbaren Mini-PC. Das Dock liegt UNTER den vier Fuß-Boards
(S1 Strom, S2 Steuer, S3 Daten, S4 Bild) und stellt auf der Oberseite deren Kontaktflächen
1:1 gespiegelt bereit, damit der Slab einfach aufgesetzt werden kann.

- Maße: 210 × 165 mm, **4 Lagen** (F.Cu / In1.Cu GND / In2.Cu A-Netze + GND / B.Cu B-Netze + GND, Stackup JLC04161H-7628, 1,6 mm)
- Optik: schwarzer Lötstopp (#000000) + weißer Siebdruck (#f4f4f4) + ENIG (per Stackup-Injektion)
- Befestigung: 4× M3 (Loch_2.2 / MillMax 0906 SMT), Siebdruck „SlabDock 48V Rev 2 (4L)“
- Erzeugt vollständig per Skript: `SlabDock/build_slabdock.py` (KiCad-10-pcbnew, idempotent)
- Gemessener DRC (KiCad 10.0.8, `--severity-all --refill-zones`): **0 Verstöße / 0 unverbunden**
- Exporte: `SlabDock/fab/` (Gerber 4L + Drill + Pos + IPC-356), Renderbilder, `SlabDock_fertigung.zip`,
  DRC-Bericht `boards/dock/pruefung.json` und `SlabDock/drc.json`

## Aufbau

### 48-V-Kette (oben rechts, y ≈ 149,5…157)
| Ref | Bauteil | Funktion |
|---|---|---|
| J1 | Phoenix MKDS-1,5/2-5,08 | 48-V-Eingang (Schraubklemme) |
| F1 | Sicherungshalter 5×20 (Littelfuse 111 lateral) | Sicherung 6,3 A |
| D1 | SOT-23-6 (LM74700, „Gehäuse prüfen“) | Ideal-Diode als Verpolschutz |
| Q1 | PowerPAK 1212-8 (Mosfet-Platzhalter) | Schalter, Gate über B.Cu-Bogen |
| C1, C2 | C_0603 | Eingangs-/Ausgangs-Kapazität |
| D2 | D_SMB (DO-214AA) | TVS-Diode **SMBJ58A** (58 V Standoff für 48-V-Bus, V17-Fix: echtes SMB-Gehäuse) |
| LED1 + R2 | LED_0603 + R_0603 | Betriebsanzeige |
| R1 | R_0603 | PRES_SENSE-Pullup |
| TP1, TP2 | TestPoint 1,0 mm | 48V_OUT / GND |
| J5 | PinHeader 1×2 | PRES-Signal nach außen |

### OCuLink-Passthrough (links, J3 oben / J4 unten)
- **J3** (bei 50|140, um 90° gedreht): OCuLink-4i-Buchse (SFF-8612, Amphenol G14A),
  Kabel vom Slab J3 – Device-Seite.
- **J4** (bei 50|110): OCuLink-4i-Buchse, Kabel zum V100-Dock – Host-Seite.
- A↔B-Kreuz wie beim V100-Dock nach dem V15-Fix; Pinout siehe Tabelle unten.
- 4-Lagen-Routing (V2 / V16): gestaffelte **Standard-Vias 0,45 / 0,20 mm** (JLCPCB-4L-Standard,
  kein Via-in-Pad nötig). In1.Cu ist durchgängige GND-Referenzlage; A-Netze (J3.A → J4.B) laufen
  kreuzungsfrei als S-Kurvenband auf In2.Cu (0,12 mm Breite, 0,40 mm Raster), B-Netze (J3.B → J4.A)
  spiegelbildlich auf B.Cu. GND-Pads beider Buchsen und Shield-Pads (SH) sind über kurze F.Cu-Stummel
  und Standard-Vias an In1.Cu (GND) angebunden.

### Kontaktzonen (Oberseite, 1:1-Spiegel der Fuß-Pads)
Spiegelregel: Dock-Pad = (x_Fuß, −y_Fuß) – die Fuß-Boards liegen mit den Pads nach unten,
das Dock trägt exakt die gleichen Positionen (Raster/Nummerierung identisch).

| Zone | Position (Dock) | Gegenstück | Inhalt |
|---|---|---|---|
| S1 Strom | 45,5 | 35,5 | S1_Fuss_Strom J1 | Ring: GND-Zentrum als PRES-Halbmondpaar (GND\|PRES_SENSE, 0,7×3,4, kurzgeschlossen vom 2,0-mm-Mittelpad des Fußes), 4× GND diagonal, 4× +48V (N/O/S/W, je 1,6 mm); +48V-Litzen-Gegenpad (1,0×3,0 bei −4,505) |
| S2 Steuer | 63,5 | 35,5 | S2_Fuss_Steuer J1 | Ring 1:1 (Signale netzlos, GND-Zentrum an GND-Zone) |
| S3 Daten | 154,5 | 97,0 | S3_Fuss_Daten | J1-Reihen (GND genetzt, Signale netzlos) + Fahne_30-Finger als 0,35×3,5-Pads |
| S4 Bild | 56,5 | 97,0 | S4_Fuss_Bild | J1-Reihen + Fahne_30-Finger (wie S3) |

Hinweis: Signal-Kontaktpads sind absichtlich **netzlos** – Einzelpad-Netze würden sonst als
„unverbunden“ in der DRC auftauchen. GND und +48V sind genetzt (Vias/Zonen).

### +48V-Routing
48V_IN (J1 → F1) → 48V_FUSE (F1 → D1-Anode + Q1-Drain) → +48V (D1-Kathode + Q1-Source)
→ Bus y=149,5 → Stamm nach unten (x=92 → y=92,5 → x=33,5 → hoch zu y=41) → Zone Z2
(38,5…52,5 × 28,5…42,5) speist die S1-Ring-+48V-Pads. PRES_SENSE läuft über B.Cu zum J5.

## OCuLink-Pinout (J3 ↔ J4, A↔B-Kreuz)

| Netz | J3 (Device, vom Slab) | J4 (Host, zum V100-Dock) |
|---|---|---|
| RX0P / RX0N | A3 / A4 | B3 / B4 |
| RX1P / RX1N | A6 / A7 | B6 / B7 |
| RX2P / RX2N | A15 / A16 | B15 / B16 |
| RX3P / RX3N | A18 / A19 | B18 / B19 |
| TX0P / TX0N | B3 / B4 | A3 / A4 |
| TX1P / TX1N | B6 / B7 | A6 / A7 |
| TX2P / TX2N | B15 / B16 | A15 / A16 |
| TX3P / TX3N | B18 / B19 | A18 / A19 |
| SMB_CLK / SMB_DAT | A9 / A10 | B9 / B10 |
| PERST# / CPRSNT# | A12 / A13 | B12 / B13 |
| WAKE# | B10 | A10 |
| REFCLKP / REFCLKN | B12 / B13 | A12 / A13 |

GND: A2/A5/A8/A11/A14/A17/A20, B2/B5/B8/B11/B14/B17/B20, SH (je 4×).
NC: A1/A21/B1/B21 (beide Buchsen), A9 auf J4.

## Anschlussplan

```
Powerbank 48 V ──> J1 (MKDS-Schraubklemme, verpolsicher via LM74700)
                    └─ F1 (6,3 A) ─ D1/Q1 ─ +48V-Bus ─ S1-Ring (+48V-Pads + Litze)
Slab J3 (OCuLink-Kabel) ──> Dock J3 ──> (A↔B-Kreuz im Layout) ──> Dock J4 ──> V100-Dock
Slab setzt auf ──> S1/S2/S3/S4-Kontaktzonen (1:1-Spiegel der Fuß-Pads) + PRES-Halbmond schließt
```

## Fertigung & 4-Lagen-Kostenhinweis

- **DRC-Status (gemessen, Stand V16 / 22.11.2026):** **0 Verstöße / 0 unverbunden** (`kicad-cli pcb drc --format json --severity-all --refill-zones`, siehe `SlabDock/drc.json` und `pruefung.json`).
- **Fertigungsregeln:** 4 Lagen (JLC04161H-7628, 1,6 mm), Min-Leiterbahn 0,12 mm (Regel 0,10 mm), Min-Abstand 0,15 mm, Standard-Vias 0,45/0,20 mm (Annular Ring ≥ 0,10 mm, kein HDI / kein Via-in-Pad-Aufpreis).
- **4-Lagen-Kostenhinweis:** Durch die Umstellung von 2 auf 4 Lagen bei 210 × 165 mm entfällt der günstige 2-Lagen-/100×100-mm-Promo-Tarif. Bei JLCPCB liegen 5 Stück in 4 Lagen mit schwarzem Lötstopp und ENIG typischerweise bei ca. 35–55 € zzgl. Versand (deutlich günstiger als HDI, da nur Standard-Durchkontaktierungen verwendet werden).

## Offene Punkte / bekannte Einschränkungen

1. D1: LM74700-SOT-23-6 angenommen – **Gehäuse am realen Bauteil prüfen** (Wert im Skript).
2. F1-Wert 6,3 A ist ein Platzhalter – nach Lastprofil festlegen.
3. Q1 (PowerPAK 1212-8) ist ein Mosfet-Platzhalter (Gate nur zur Doku verdrahtet).
4. Netztrennung: Signal-Kontaktpads (S2/S3/S4) sind absichtlich netzlos (Kontaktflächen ohne Dock-Verbraucher, keine DRC-Netze).
5. S2/S3/S4-Zonenpositionen sind Annahmen aus `pcb/SlabBoard_v13.kicad_pcb` (J25A/B, J24);
   die S1-Position ist durch die +48V-Litze verifiziert.
6. Hochgeschwindigkeits-Tuning: Die OCuLink-Leiterbahnen sind kreuzungsfrei über einer durchgängigen GND-Referenzlage (In1.Cu) verlegt, aber noch nicht differenziell längenangepasst (PCIe Gen4 erfordert ggf. Feintuning/Impedanzkontrolle im finalen Prototyp).

## Dateien

- `SlabDock/build_slabdock.py` – Generator (alle Annahmen im Kopfkommentar)
- `SlabDock/SlabDock.kicad_pcb` – Platine
- `SlabDock/fab/` – Gerber/Drill/Pos/IPC-356
- `SlabDock/SlabDock_fertigung.zip` – Fab-Paket
- `pruefung.json` – DRC-Bericht
