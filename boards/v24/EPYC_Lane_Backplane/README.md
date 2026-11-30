# EPYC-Knoten für Slab (V24): Konzept, Platine, Stückliste

Stand 28.11.2026. Privates Projekt, Privatperson in Deutschland. Grundlage: SPEC_V24, Recherchebericht "Slab Vernetzung GPU EPYC V100" (Abschnitt 4), epyc_board.md, Dossier AM5/EPYC. Preise: Händlerseiten vom 27./28.11.2026, sonst aus dem Bericht; **[T]** = nicht geprüft, **Lücke** = kein Wert gefunden.

## 0. Ergebnis in Kürze

- Ein komplett eigenes EPYC-Mainboard ist privat nicht baubar: Es fehlen AGESA bzw. produktive openSIL-Firmware, die AMD-PSP-Blobs samt boardspezifischem APCB und die Sockel-Unterlagen (nur unter NDA). Offene Firmware (Dasharo/openSIL) bootet nur Phoenix-APUs auf dem MSI PRO B850-P WIFI und EPYC 9005 auf dem Gigabyte MZ33-AR1, beides als Proof of Concept.
- **Empfehlung: Variante A "EPYC Slab-Max"** (ASRock Rack EPYC4000D4U + EPYC 4565P), vier V100-Einheiten über MCIO-zu-OCuLink-Kabel, 48-V-Verteilung über die selbst entworfene Platine `EPYC_Lane_Backplane`.
- Der nächste echte Eigenbau-Schritt ist ein **COM-HPC-Server-Träger** für ein EPYC-Embedded-8004-Modul (Abschnitt 4.1). Der SP5-Eigenbau (4.2) bleibt Langfrist-Option mit klaren Bedingungen.
- Die **Lane-Adapter-Platine (MCIO nach OCuLink) wurde nicht gezeichnet**, weil keine verlässliche öffentliche Seitenband-Belegung gefunden wurde (Begründung in Abschnitt 3.1). Stattdessen enthält `EPYC_Lane_Backplane` die Strom-, Lüfter- und Steuerverteilung des Knotens; die Lanes laufen über gekaufte Kabel.

## 1. Drei Knotenvarianten im Vergleich

| | **A: EPYC Slab-Max (AM5)** | **B: SP3, kompakt** | **C: SP5, Dasharo** |
|---|---|---|---|
| Board | ASRock Rack EPYC4000D4U, µATX 9,6" x 9,6", ohne Chipsatz | ASRock Rack ROMED4ID-2T, Deep-Mini-ITX 6,7" x 8,2" | Gigabyte MZ33-AR1, E-ATX 304,8 x 330,2 mm |
| CPU | EPYC 4004/4005 (z. B. 4565P: 16 Kerne, 170 W). 4005 braucht BIOS 2.05 | EPYC 7002/7003, gebraucht (z. B. 7763: 64 Kerne) | EPYC 9004/9005 (Turin), cTDP bis 500 W |
| PCIe | 28 Lanes ab CPU (PCIe 5.0): x16-Slot + MCIO x8 + MCIO 2x x4 + 2x M.2. Die Aufteilung (geteilte Lanes) steht im Handbuch **[T]**; realistisch rund 24 nutzbar (Bericht) | bis 128 PCIe-4.0-Lanes am Sockel (Spezifikation); auf dem Board: 1x x16, 4x SlimSAS x8, 2x SlimSAS x8/SATA, 1x M.2. Das sind SlimSAS (SFF-8654), kein MCIO | 4x Gen5 x16 + 6x MCIO 8i, rund 112 Lanes herausgeführt (Bericht) |
| Speicher | 2 Kanäle DDR5 ECC/non-ECC UDIMM, 4 Slots; bei 2 DIMM je Kanal nur DDR5-3600 (STH) | 4 DIMM-Slots (1 DIMM je Kanal), DDR4 RDIMM/LRDIMM | 12 Kanäle, 24 RDIMM-Slots DDR5 |
| Leistung | CPU 170 W, Board rund 50 W [T]; Board nimmt ATX oder 12 V DC-in | CPU bis 280 W [T], 12-V-Eingang [T] | CPU bis 500 W, Board mit eigenem Server-Netzteil |
| LAN | 2x 1 GbE (Intel i210) + IPMI. Passt direkt zu SlabNet (1 GbE) | 2x 10 GbE (Intel X550-AT2) + IPMI | AST2600-BMC, LAN-Anzahl [T] |
| Bild | 1x HDMI, 1x DP laut Seite. EPYC 4005 hat laut AMD keine iGPU: ob die Ausgänge ohne iGPU laufen, ist offen **[T]** | Onboard-Grafik (BMC) | AST2600-BMC-Grafik |
| Firmware | Hersteller-BIOS (AMI/AGESA), IPMI. Kein Dasharo | Hersteller-BIOS; **PSB-Risiko** bei gebrauchten CPUs | **Dasharo v0.9.0 (Mai 2026): Proof of Concept**, rund 23-24 % offen, PSP-Blobs geschlossen, Binärdatei nur im 3mdeb-Shop |
| Preis (Quellen) | Board **462,90 EUR** (galador.eu, inkl. MwSt.); CPU 4565P **558,98 EUR** (dateks.lv, MwSt.-Status unklar; AMD-Liste 589 USD); RAM **Lücke** (32-GB-Desktop-Kit ab 380 EUR im August, ECC-Preis nicht gefunden) | Board **812,00 EUR** (galador.eu, inkl. MwSt., 2-3 Wochen); 7763 gebraucht **950-1.200 USD** (AMCompute); DDR4-RDIMM **Lücke** | Board **709 USD** (Newegg); CPU **Lücke** (Preise nicht gefunden); 12 RDIMM **Lücke**, bei DDR5 +420 % ein Jahr (PCGH) vermutlich der größte Posten |
| Summe ohne RAM | rund **1.020 EUR** + RAM | rund **1.800-2.000 EUR** + RAM (USD/EUR-Umrechnung ca. 0,90 [T]) | Board allein rund 640 EUR, Gesamt **Lücke** |
| Größe | passt in ein Gehäuse mit Lüfterwand | klein, aber Server-Kühlung und Luftstrom nötig | groß (E-ATX), Gehäuse ca. 350 mm Tiefe [T] |

**Zahl der V100-Links (je x4, Gen3 genügt der V100):** A: MCIO x8 = 2 Links, 2x MCIO x4 = 2 Links, zusammen **4 Links mit 16 Lanes**; der x16-Slot bleibt frei für eine Gaming-GPU (Lane-Teilung vorab im Handbuch prüfen). B: 6 SlimSAS x8 = bis zu 12 Links, mehr als nötig. C: Lanes im Überfluss, begrenzt wird durch Netzteil und Kühlung.

**PSB-Risiko bei B (SP3):** AMD PSB brennt Fuses (einmalig, nicht rückgängig) und bindet eine CPU an den Signaturschlüssel eines Herstellers. Dell EMC sperrt seine CPUs; HPE brennt nach eigener Angabe keinen Schlüssel ein; Lenovo hat PSB bestätigt (STH, Dell-KB, Tom's Hardware). Eine gesperrte CPU startet im Board eines anderen Herstellers nicht. Sicher kaufen: (1) Verkäufer mit Rückgaberecht (eBay.de, gewerblich, 14 Tage Widerruf), (2) keine CPUs aus Dell- oder Lenovo-Servern, (3) bevorzugt Angebote "unlocked / PSB-frei / getestet in ASRock Rack"; die Varianten "7B13" und "7543 entsperrt" werden häufig so angeboten, die Zusage steht aber nur im Angebot **[T]**, (4) CPU sofort nach Ankunft in das ROMED4ID-2T stecken und booten, innerhalb der Rückgabefrist, (5) Seriennummer-Foto und Aufdruck vorab verlangen. Eine Prüfmethode vor dem Kauf gibt es nicht (Bericht).

**Bewertung für die Ziele (Blender, KI mit bis zu vier V100, Slab-Look, Spiele nebenbei):**

- **A erfüllt alles mit dem geringsten Risiko.** Blender rechnet auf den V100 (CUDA; die V100 hat keine RT-Kerne), die 16 CPU-Kerne verdoppeln etwa die 8 Kerne des 8700GE (Bericht, ungemessen). KI läuft mit dem Modell im VRAM; Gen3 x4 je Karte reicht dafür (Level1Techs). Der x16-Slot nimmt eine Spiele-GPU; Streaming zu den Slabs über Sunshine/Moonlight. Der Sockel ist derselbe wie im Slab. Offene Punkte: Peer-to-Peer zwischen V100 an verschiedenen Root-Ports **[T]**, nur zwei Speicherkanäle (CPU-Inferenz langsam, spielt hier keine Rolle).
- **B** lohnt nur, wenn viel CPU-Rendering (64 Kerne Zen 3) oder CPU-Inferenz mit hoher Speicherbandbreite gebraucht wird; dafür fast doppelt so teuer, mit PSB-Risiko, ohne PCIe 5.0 und mit 10-GbE statt 1 GbE (SlabNet-tauglich über einen Switch).
- **C** nur als Firmware-Lernplattform (Dasharo-PoC, Speicherkosten, E-ATX).

## 2. Anbindung

### 2.1 SlabNet

Der Knoten ist kein Mitglied des Stapels, sondern ein Teilnehmer am LAN: einer der beiden 1-GbE-Ports (Intel i210) geht per normalem RJ45-Kabel an den RJ45 eines Slab oder Docks (oder an ein künftiges SlabNet-Switchmodul, 1 GbE, RJ45/Federkontakte laut SPEC_V24 Punkt 1). Dann sieht der Knoten das Stapel-LAN ohne Software; Internet kommt über den Router am Stapel. Für große Datenmengen zwischen Stapeln: zweite 1-GbE-Schnittstelle als Link, oder 10-GbE-Karte (EPYC4000D4U: x16-Slot nur ohne Spiele-GPU; die 10 GbE bei B sind bereits an Bord). Blender-Flamenco, Ollama/llama.cpp-Server und Sunshine laufen über dieses LAN (SPEC Punkt 2: eine GPU gehört immer genau einem Host).

### 2.2 USB4

**EPYC-Boards haben kein USB4** (weder EPYC4000D4U noch ROMED4ID-2T noch MZ33-AR1; USB4 sitzt bei Ryzen auf dem Mainboard über einen Zusatzcontroller oder in der APU, nicht auf Serverboards). USB4NET entfällt für den Knoten; es bleiben USB 3.x für Zubehör und das LAN.

### 2.3 V100-Einheiten per MCIO/OCuLink

Je V100-Einheit ein eigener x4-Link, kein Switch: Board-Port (MCIO 8i oder 4i bzw. SlimSAS 8i) -> **gekauftes Kabel** -> OCuLink-4i-Buchse der V100-Einheit. Variante A: ein Kabel MCIO 8i auf 2x OCuLink 4i (ICY DOCK, 50 cm, **78,98 GBP** bei scan.co.uk, PCIe-4.0-tauglich) für die ersten zwei Einheiten; für die Einheiten drei und vier zwei Kabel MCIO 4i auf OCuLink 4i (**Lücke**, Preis nicht gefunden). Variante B: SlimSAS-8i-auf-2x-OCuLink-Kabel (SFF-8654, gleiche Kabelfamilie). Bei jedem Kabel vor dem Kauf Länge unter 50 cm halten (Kabel plus Dock-Platine müssen zusammen im Gen3-Verlustbudget bleiben **[T]**) und beim Händler die Kreuzung (Reihe A zu B) und die Seitenbandführung zusagen lassen, die Produktseite nennt sie nicht. Die Einheiten laufen als PCIe-Gen3-Endpunkte; der Dock-tool zeichnet die Dock-Rückwand (`./`), die V100-Anschlüsse werden hier nicht dupliziert. Hot-Swap im Betrieb gibt es nicht (SPEC Punkt 3): erst den Schacht per EN abschalten, dann OCuLink-Kabel ziehen.

### 2.4 Strom: 48 V und 12 V

- **48 V:** ein 48-V-Netzteil (1,5-1,8 kW, Modell **Lücke**) mit Hauptsicherung (40 A, >= 58 V DC) speist per M5-Laschen die Platine `EPYC_Lane_Backplane`. 4 Schächte x 350 W = 1,4 kW = 29,2 A Spitze (SPEC: 350 W je GPU), im Dauerbetrieb bei 200-W-Limit 800 W. Jeder Schacht: Sicherung 10 A, P-MOSFET-Schalter mit Einschaltrampe, Mini-Fit-Jr.-Stecker (2x +48 V, 3x GND, 1x PRSNT#). Die Dock-Rückwand wandelt 48 V auf 12 V und folgt der Sequenz 12 V, 5 V_AUX, PWR_EN, PERST# (Dock-tool).
- **12 V:** das ATX-Netzteil versorgt das Mainboard (EPYC4000D4U nimmt ATX oder 12 V DC-in) und über ein PCIe-6-Pin-Kabel die 12-V-Schiene der Lüfter auf der Platine. Spätere Ausbaustufe: 12 V aus einem 48-V-auf-12-V-Wandler, dann entfällt das ATX-Netzteil.
- Gesamtleistung Knoten: Host rund 250 W [T] + 1,4 kW V100-Spitze = rund 1,65 kW, über 230 V / 16 A zulässig (3,6 kW), aber ein eigener Stromkreis ist sinnvoll.

## 3. Platine `EPYC_Lane_Backplane`

Dateien: `board/EPYC_Lane_Backplane.kicad_pcb`, `.kicad_pro`, Generator `board/epyc_backplane.py`, Prüfung `board/check_pins.py`, `board/netlist.json`, Vorschau `preview.png`, `bom.csv`.

### 3.1 Warum kein Lane-Adapter auf der Platine

Der Auftrag lautete: Lane-Adapter nur zeichnen, wenn eine verlässliche öffentliche MCIO-Belegung samt Seitenband gefunden wird. Gefunden wurde:

- MCIO-Lanes und Seitenband aus einem Hersteller-Harness (NVIDIA ConnectX-9 Handbuch: A-Seite PETp/n, B-Seite PERp/n, SMBUS_SCL/SDA B8/B9, REFCLK_A A11/A12, PERST_A_N B11, CBL_PRES_A B12, zweite Gruppe B mit REFCLK_B, PERST_B_N, CBL_PRES_B). Das ist ein Hersteller-Dokument mit eigenen Namen (FLEXIO), kein SFF-TA-1016-Datenblatt. SNIA nennt SFF-TA-1016 nur als pinkompatibel zu SFF-8654, die Tabellen selbst waren nicht lesbar.
- OCuLink-Belegung: Lanes A = Empfang, B = Senden ist übereinstimmend. Das **Seitenband widerspricht sich je nach Quelle und Kabelende**: Der Auftrag und die chipdip-Kabeltabelle führen B9/B10 (2-Draht), B12 PERST#, B13 CPRSNT#, A10 CWAKE#, A12/A13 REFCLK; SFF-9401 (Wurzel-Seite) führt A9/A10 (2-Draht), A12 PERST#, A13 CPRSNT#, B9 BP_TYPE, B10 CWAKE#, B12/B13 REFCLK. Das ist die gespiegelte Belegung des anderen Kabelendes (SFF-9402: "volle Kreuzung, A-Pins eines Endes auf B-Pins des anderen"). Welche Seite ein bestimmter Port (Mainboard-MCIO, V100-Dock-OCuLink) hat, ist nicht verbürgt.
- Ob ein MCIO-Kabel Reihe A/B kreuzt, ist nicht belegt (Produktseite schweigt).
- Es gibt keinen MCIO-Footprint in der Bibliothek, und die Amphenol-/Molex-Zeichnungen waren nicht abrufbar (Amphenol-PDF: Abruf fehlgeschlagen).

Ein falsch gelegter Adapter wäre nicht zu retten (PERST# auf REFCLK, TX auf TX). Deshalb: **"buy: MCIO-zu-OCuLink-Kabel"** (Abschnitt 2.3, mit Preisen). Wer den Adapter später selbst zeichnen will: Bedingungen sind SFF-TA-1016 Rev. 1.3 und SFF-9402 Rev. 1.1 (beide bei SNIA, Zugriff nötig), das Datenblatt des Molex-2021431000- bzw. Amphenol-G14A421211112HR-Gegenstücks und der Kabelhersteller-Pinplan. Der vorhandene Footprint `Slab_OCuLink_4i_Amphenol_G14A421211112HR` (Antmicro, Apache-2.0) ist für den Dock-Agenten bereits nutzbar, hier wird er nicht gebraucht.

### 3.2 Funktion

4 Lagen (F.Cu, GND, GND, B.Cu), 165 x 118 mm, 1,6 mm.

| Block | Inhalt |
|---|---|
| 48-V-Eingang | zwei M5-Laschen (+48 V, GND), 10-mm-Pads; Sammelschiene 10 mm breit auf F.Cu und B.Cu, durch 2 Reihen x 29 Vias (0,8/0,4 mm) gekoppelt; TVS SMBJ54A; 2x 100 µF/63 V, 2x 1 µF; LED "48 V" |
| 4 Schächte | je Mini-Fit Jr. 2x3 (Pin 4,5 = +48 V, Pin 1,2,6 = GND, Pin 3 = PRSNT# vom Dock), Sicherung 10 A, P-FET SUD50P10-43L, Sanftanlauf, LED. Schalter AUS bei Start (100 k Pulldown), EIN durch High an EN |
| Steuerleiste J30 (2x5) | EN1-4 (3,3 V High = Schacht ein), PRSNT#1-4 (Low = Dock steckt; **Pull-up am Host nötig**), 3V3_REF, GND. Brücke EN-3V3_REF = dauernd ein |
| 12-V-Teil | PCIe-6-Pin-Eingang (Mini-Fit), Sicherung 6,3 A, TVS SMBJ15A, 100 µF, LED, 6 Lüfteranschlüsse 4-Pin (2 Gruppen A/B zu je 3), je Gruppe ein 3-Pin-Eingang vom Mainboard-Lüfteranschluss (GND, TACH, PWM; **+12 V des Mainboards nicht anschließen**). TACH nur vom ersten Lüfter je Gruppe, die anderen TACH-Pins bleiben bewusst offen |

Sanftanlauf: P-FET mit 100 nF zwischen Gate und Drain und 180 k Gate-Zug; Gate-Strom rund 0,2 mA, damit Ausgangsanstieg rund 1,9 V/ms (rund 25 ms auf 48 V, Inrush in 1 mF Dock-Kapazität rund 2 A, eigene Rechnung). Z-Diode 12 V klemmt Vgs. Die Schaltung ist ein Entwurf; **vor Serienbau am Prüfling messen** (Rampe, SOA, Temperatur des FET: bei 350 W je Schacht 7,3 A x 7,3 A x 43 mOhm = 2,3 W im TO-252, mit Kupferfläche und Luftstrom rund 40-60 K Übertemperatur, geschätzt).

Strombelastbarkeit (IPC-2152/2221, 35 µm außen, 20 K): Sammelschiene 10 mm x 2 Lagen rund 34 A (Bedarf 29,2 A), Schachtabgang 4 mm rund 8,8 A (Bedarf 7,3 A), 12-V-Stamm 3 mm rund 7,2 A (Bedarf unter 6 A). Abstände 48 V zu anderen Netzen 0,3 mm.

**Verpolschutz:** nur mechanisch (Lasche +48 V und GND links getrennt beschriftet, Kabelfarben) plus Hauptsicherung außen. Eine elektronische Lösung (Ideal-Dioden-Regler mit N-FETs für 30 A) ist **offen**; ein P-FET im Hauptpfad würde bei 30 A zu viel Verlust erzeugen. TVS-Crowbar bei Verpolung ist mit SMBJ (600 W) nicht belastbar und wird nicht behauptet.

### 3.3 Quellen der Belegung und Prüfung

- P-FET SUD50P10-43L (Vishay, DPAK): Pin 1 Gate, Pin 2/Tab Drain, Pin 3 Source. BSS123 (SOT-23): 1 Gate, 2 Source, 3 Drain. Z-Diode und TVS: Kathode = Pad 1 (KiCad-Konvention). Lüfter: Intel 4-Wire-PWM-Fan-Spezifikation (1 GND, 2 +12 V, 3 Sense, 4 Control). Mini-Fit-Fußabdruck aus der KiCad-Standardbibliothek (Container). Stecker-Belegung der Schächte und der Steuerleiste sind unsere Festlegung (Schnittstelle zum Dock-Agenten, siehe offene Punkte).
- Eigene Fußabdrücke (aus Standardmaßen, vor Bestellung gegen Herstellerzeichnung prüfen): Stiftleisten 1x3/1x4 (Pad 1,7 mm, Bohrung 1,0 mm, Raster 2,54), LED 0805 (Pads wie 0805-Widerstand), Ringkabelschuh-Pad (Pad 10 mm, Bohrung 5,5 mm).
- `board/check_pins.py` prüft 274 Aussagen: Tabelle gegen Platine, Pinfunktionen je Bauteiltyp (G/D/S, K/A), Funktion nach Netz je Schacht, Netze mit nur einem Pad, Pads ohne Netz.

### 3.4 Prüfergebnisse

| Prüfung | Ergebnis |
|---|---|
| `drclite` (0,15 mm, Rand, Bohrungen, offene Netze ohne Zonen) | **0 Verstöße, 0 offene Netze** (`board/drclite_0.15.json`); GND hängt an Zonen (In1, In2, B.Cu), dort erst nach dem Füllen in KiCad prüfbar |
| `drclite` streng (0,2 mm, 48-V-nahe Netze 0,3 mm) | 2 Unterschreitungen auf 0,282 mm (Netz ENI2 neben +48V_F2, Signalleitung der Steuerung, beschichtet nach IPC-2221 für 31-50 V ausreichend); sonst 0, keine offenen Netze (`board/drclite_strikt.txt`) |
| `check_pins.py` | 274 Aussagen in Ordnung, 0 Fehler (`board/check_pins.txt`) |
| Router | alle Signalnetze verlegt, 22 Masse-Vias zu den Innenlagen; 132 Vias, 337 Leiterbahnstücke |
| KiCad-10-DRC (`kicad-cli`) | **nicht gelaufen** (Container ohne KiCad); auf dem PC nach Zonenfüllung nachholen |

Vorschau: `preview.png` (Rot F.Cu, Blau B.Cu; Zonen gestrichelt). Die Platine ist ein Entwurf und nicht bestellfertig, bevor Punkte 5 und 7 der offenen Punkte abgearbeitet sind.

## 4. Der "komplette Eigenbau" des Mainboards

### 4.0 Warum nicht jetzt

1. **Firmware:** AGESA ist für Privatpersonen nicht zu bekommen. openSIL (MIT-Lizenz) hat öffentlich nur den Zweig `genoa_poc` für AMDs Referenzboard Onyx, ausdrücklich "NOT for use in production firmware"; die Produktionsphase war für 2026 angekündigt. Dasharo läuft nur auf zwei Kaufboards (siehe oben) und braucht die geschlossenen PSP-Blobs.
2. **Unterlagen:** Sockel-Pinout, Referenzschaltpläne und APCB-Dokumentation gibt AMD nur unter NDA.
3. **Hardware:** SP5 (LGA 6096, 12 DDR5-Kanäle) und selbst AM5 mit DDR5 verlangen 12-16+ Lagen, Low-Loss-Laminat, Via-in-Pad und Röntgenprüfung (Dossier, nicht abgefragt).

Die Wege (i) und (ii) sind daher die nächstliegenden echten Pfade.

### 4.1 Weg (i): COM-HPC-Server-Träger für ein EPYC-Embedded-8004-Modul

**Idee:** Die Firmware (AGESA), Speicher (6x DDR5), Sockel und Spannungsregler der CPU stecken auf dem Modul des Herstellers (Advantech SOM-E781: EPYC Embedded 8004, 64 Kerne, 200 W, 79 PCIe-Lanes, davon 48 mit CXL 1.1, 6 DDR5-4800-Slots, bis 576 GB). Der Träger enthält nur PCIe-Verteilung, Ethernet, USB, Strom: voll privat entwerfbar nach dem **freien PICMG COM-HPC Carrier Board Design Guide** (Revision 2.2 öffentlich). Hemmnis: Modul nur auf Anfrage, Preis und Lieferbarkeit im EU-Privatverkauf **Lücke**; das Modul selbst dürfte ein Mehrfaches von Board plus CPU kosten (keine Quelle).

**Klarstellung zur Belegung:** Die genauen Pins der zwei 400-Pin-Steckverbinder (Reihen, Lane-Zuordnung, Sideband) stehen im COM-HPC-Standard bzw. im Modul-Datenblatt und im Carrier Design Guide; sie wurden hier **nicht gelesen**. Die folgende Lane-Karte ist ein Budget und eine Port-Zuordnung, keine Pin-Liste. Vor dem Schaltplan: Guide r2.2 und Modul-Datenblatt (Anfrage bei Advantech) holen.

**Blockschaltbild:** `comhpc/blockschaltbild.png`

![Blockschaltbild](comhpc/blockschaltbild.png)

**Steckverbinder (Konzept):**

| Ref | Teil | Zweck |
|---|---|---|
| J1/J2 | COM-HPC 400-Pin x2 (Teile laut Guide) | Modulanschluss |
| J10-J13 | MCIO 8i (SFF-TA-1016) x4, waagerecht an der Oberkante | je 2 OCuLink-Links (x4) zu V100-Docks, per Kabel |
| J20 | PCIe-x16-Slot | Gaming-/Anzeige-GPU (Gen5-fähig, BIOS-Limit Gen4 möglich) |
| J21 | PCIe-x8-Slot (x16 offen) | 25-GbE-Karte u. a. |
| J22/J23 | M.2 M-Key x4 | NVMe |
| J30 | RJ45 + Intel I210 (PCIe x1) | SlabNet 1 GbE |
| J31 | RJ45 | BMC/Management (Pins des Moduls [T]) |
| J32 | SFP28-Käfig | Modul-Ethernet (KR), falls herausgeführt [T] |
| J33-J36 | USB-A 3.2 x4, USB2-Header | Zubehör; **kein USB4** |
| J40 | 48-V-Eingang M5-Laschen | 48 V |
| J41-J48 | Mini-Fit Jr. 2x3 | bis 8 Schacht-Ausgänge (Schaltung wie `EPYC_Lane_Backplane`) |
| J50 | PCIe-6-Pin/Mini-Fit | 12 V Zusatz, Lüfter |
| J60-J65 | Lüfter 4-Pin | |

**Lane-Karte (Budget, 79 Lanes am Modul laut Advantech, genutzt 65 plus Reserve):**

| Ziel | Lanes | Anteil |
|---|---|---|
| 4x MCIO 8i (8 V100-Links x4, bestückt 4) | 32 | 41 % |
| PCIe-x16-Slot | 16 | |
| PCIe-x8-Slot | 8 | |
| 2x M.2 | 8 | |
| I210 (GbE) | 1 | |
| Summe | 65 | Rest 14 Lanes für spätere Erweiterung (CXL-Variante nutzt weniger) |

Die Summe 65 entspricht zufällig dem im Dossier genannten Serverwert; der ist unbelegt (Advantech nennt 79 Lanes am Modul). SATA, USB und Ethernet-Lanes zählen nicht in die PCIe-Summe.

**Power-Tree:**

```
48 V Netzteil -> Hauptsicherung 40 A -> M5-Laschen J40 -> TVS + eFuse / Hot-Swap-Controller (Verpolschutz, 30 A) [IC offen]
   |-> 4..8 Schachtschalter (P-FET, 10 A je Schacht) -> Mini-Fit -> V100-Docks (48 V)
   |-> 48 V -> 12 V Zwischenbus (600 W Brick, gekauft)
          |-> COM-HPC VCC (12 V, 200 W CPU + Peripherie, rund 18-20 A)
          |-> PCIe-Slots 12 V (x16: bis 75 W), Lüfter 12 V
          |-> Tiefsetzer 5 V_STBY (3 A) und 3,3 V (10 A): Slot 3,3 V, M.2, I210, USB
```

Das Modul nimmt 12 V nach COM-HPC-Spezifikation (Spannungsbereich im Guide nachsehen); Einschaltreihenfolge und Standby-Schiene vom Guide. Der Power-Tree ist ein Konzept, die Hot-Swap-Controller-IC ist offen (Datenblatt-Entwurf fehlt).

**Lagenaufbau (Vorschlag, 12 Lagen, ca. 2,2-2,4 mm):**

| Lage | Funktion | Hinweis |
|---|---|---|
| 1 | Signal (Mikrostreifen, Escape der Modulverbinder, Slots) | |
| 2 | GND | |
| 3 | Signal HS (Stripline: PCIe-Paare, 85 Ohm diff) | |
| 4 | GND | |
| 5 | Signal HS (Stripline) | |
| 6 | Leistung 3,3 V / 5 V | |
| 7 | 12 V (70 µm) | |
| 8 | GND | |
| 9 | Signal langsam (I2C, SMBus, Sideband) | |
| 10 | GND | |
| 11 | 48 V (70 µm), Schachtschalter | |
| 12 | Bauteile, Leistung, Stecker unten | |

Material: für PCIe Gen5 Low-Loss (Dk rund 3,6, Df unter 0,004; Megtron-6-Klasse) **[T]**; für das Gen3-V100-System genügt Gen4-fähiges High-Tg-FR-4 (Df rund 0,02), BIOS-Limit Gen4 für Slot und MCIO ist der Rückzug. Impedanz 85 Ohm differenziell (PCIe), 100 Ohm (USB, Ethernet). Fertiger mit 12-Lagen-Low-Loss und Impedanzprüfung nötig; JLC-Standard reicht dafür nicht **[T]**, Preis **Lücke**.

**Floorplan:** `comhpc/floorplan.png` (Träger 300 x 250 mm). MCIO oben nahe den Modul-Lanes, M.2/x8 rechts, x16 unten, I/O links, Strom unten links, 48->12-V-Brick rechts unten.

![Floorplan](comhpc/floorplan.png)

Fertiger Entwurf ist ein Konzept mit 5 Schritten: (1) Guide r2.2 und Modul-Datenblatt holen, (2) Schaltplan, (3) Lage der Modulverbinder, (4) Pre-Layout-Simulation PCIe, (5) Erstmuster mit Gen4 nur.

### 4.2 Weg (ii): Langfristig ein SP5-Eigenbau nach dem MZ33-AR1-Dasharo-Port

Ablauf, nur bei erfüllten Bedingungen:

1. Gigabyte MZ33-AR1 als Spender kaufen (709 USD) und mit Dasharo v0.9.0 aus dem 3mdeb-Shop booten.
2. Bedingungen für den Start: (a) AMD veröffentlicht den produktiven openSIL-Zweig für Turin/Venice (AMD kündigte die Venice-Quellen etwa ein Quartal nach dem Start an, Hardware Busters 15.11.2026), (b) Dasharo erreicht einen Stand ohne Proof-of-Concept-Vermerk, (c) ein Weg zu den AMD-Blobs und zum APCB für ein eigenes Board ohne NDA ist nachgewiesen (Oxide `amd-host-image-builder` extrahiert Blobs aus einem vorhandenen ROM und baut Images für Turin; MPL-2.0).
3. Hardware: Sockel LGA 6096 beschaffbar? (Lücke), 12 DDR5-Kanäle, 16-20 Lagen Low-Loss, Spannungsregler per SVI3/PMBus (Regler-IC-Programmierung; Oxide hat Werkzeuge), AST2600-BMC, PCIe Gen5 mit MCIO. Der Schaltplan des MZ33-AR1 ist nicht öffentlich: ohne ihn nicht "kopieren", sondern nachmessen (Durchgangsprüfung).
4. Kosten: **Lücke**; sicher über dem Hobbybudget (Bericht).
5. **Entscheidungszeitpunkt:** erneut prüfen im 2. Quartal 2027.

## 5. Offene Punkte

1. Kabel-Kreuzung (A/B) und Seitenband der gekauften MCIO-zu-OCuLink-Kabel beim Händler/Hersteller zusagen lassen; am Prüfling mit Durchgangsprüfer und PCIe-Training (lspci, Gen3 x4) testen. Keine Lane-Platine bis SFF-TA-1016/SFF-9402 vorliegen.
2. EPYC4000D4U: Aufteilung der 28 CPU-Lanes (geteilte Lanes x16/MCIO/M.2) im Handbuch nachlesen; Bildausgang ohne iGPU; BIOS 2.05 für EPYC 4005; Peer-to-Peer der V100.
3. ECC-UDIMM-Preise, Preis MCIO-4i-Kabel, 48-V-Netzteil (Modell, Preis), ATX-Netzteil: Lücken.
4. Schnittstelle zum Dock-Agenten: Mini-Fit-Pinbelegung der Schächte (Pin 4/5 +48 V, 1/2/6 GND, 3 PRSNT#) und PRSNT#-Polarität abstimmen (`./` existierte beim Schreiben noch nicht).
5. Elektrik der Platine: Sanftanlauf, FET-SOA und -Temperatur messen; Sicherungstyp (>= 63 V DC, 10 A, 2512) festlegen; Verpolschutz elektronisch (offen); Fußabdrücke 1x3/1x4/LED/Lasche gegen Herstellerzeichnung prüfen; PCIe-6-Pin-Belegung (3x +12 V oben, 3x GND unten) vor dem Einstecken mit dem Multimeter am Netzteilkabel prüfen.
6. COM-HPC: Guide r2.2 lesen, Modul anfragen (Advantech), Preis/Verfügbarkeit, Lagenaufbau mit dem Fertiger klären.
7. KiCad-10-DRC auf dem PC (kicad-cli) steht noch aus; hier lief nur `drclite` (Container).
8. Testplan der Platine: (1) Sichtprüfung und Durchgang 48 V/GND gegen Kurzschluss, (2) 12-V-Teil zuerst mit Labornetzteil 12 V 1 A, (3) 48 V mit 100-mA-Strombegrenzung, EN-Pins nacheinander, Anstiegszeit am Oszilloskop, (4) Last 2 A, 5 A, 7 A je Schacht, FET-Temperatur, (5) Dock anschließen erst nach Schritt 4, (6) PRSNT#-Pegel prüfen.
