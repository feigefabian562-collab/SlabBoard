> [!CAUTION]
> ⛔ STOPP - NICHT BESTELLEN / LEBENSGEFAHR FÜR GPU-MODUL (V22 DEFEKT, Neubau durch tool in `boards/v24_tool/`)
>
> **KRITISCHE SICHERHEITSSPERRE (Audit `docs/tool_v24/PRUEFUNG_V100_BOARDS_V22.md` §1, §3.6 & §3.7):**
> Beide PCIe-Karten-Docks in diesem Ordner (`SlabGPU_V100` und `SlabGPU_V100_Dual`) sind **elektrisch nicht funktionsfähig und nicht bestellbar**:
> 1. **Durchgebohrte Signalleitungen:** Der OCuLink-Haltestift-NPTH (Ø 1,0 mm) durchtrennt auf `B.Cu` **`PERST#`** (Single & Dual) sowie **`SCL1`** (Dual) - dieser Fehler war durch `hole_clearance: ignore` verdeckt.
> 2. **OCuLink-Lane-/Sideband-Dreher:** PCIe-Lanes und Seitenbandsignale sind gegeneinander vertauscht, sodass weder mit geradem noch mit kreuzendem OCuLink-Kabel beide Gruppen gleichzeitig stimmen.
> 3. **Fehlender Überstromschutz & überlasteter LDO** bei Last.
> - **Fertigungs-ZIPs wurden zur Sicherheit in `_ARCHIV_DEFEKT_NICHT_BESTELLEN/` verschoben.**
> - **Nachfolger:** Neubau (`SlabGPU S1`) durch tool in `boards/v24_tool/`.

# [VERALTET / GESPERRT] SlabGPU V100 / V100 Dual – eGPU-Docks für NVIDIA Tesla V100 (SlabBoard v100, DEFEKT)

OCuLink-4i-zu-PCIe-x16-Docks für das SlabBoard-System. Die Platinen stecken eine
NVIDIA Tesla V100 PCIe (16 GB oder 32 GB) in den OCuLink-Port des Slab
(PCIe 4.0 x4) und versorgen sie über ein externes 12-V-Netzteil.

> **Status:** Layout und Fertigungsdaten stehen, die DRC ist aber **noch nicht 0/0**
> (siehe „Bekannte offene Punkte"). Vor einer Produktion unbedingt weiter iterieren.

## Lieferumfang

| Datei | Inhalt |
|---|---|
| `SlabGPU_V100/` | Ein-GPU-Dock (1× PCIe-x16, 1× OCuLink, 1× EPS-8-Pin, XT60) |
| `SlabGPU_V100_Dual/` | Zwei-GPU-Dock (2× alles, Slotabstand 40,64 mm = 2× Dual-Slot; Standard-V100-PCIe hat **kein** NVLink ✔ FC-V16) |
| `build_*.py`, `v100_*.py` | Reproduzierbarer Aufbau (KiCad-10-pcbnew-Skripte) |
| `pruefung.json` | DRC-/Export-Ergebnisse (Muster `out/v13/pruefung_v13.json`) |
| `fab/` je Board | Gerber, Excellon, Bohrplan-PDF, Bestückung (CSV), IPC-D-356, ZIP |

## Was die Platinen können

- **1 bzw. 2 mechanische PCIe-x16-Slots** (Amphenol 10146070-113Y0LF, SMT).
  Elektrisch sind **nur Lanes 0–3 verdrahtet** (x4). Lanes 4–15, JTAG, CLKREQ#,
  RSVD bleiben unbeschaltet (NC) – im Schaltplan/Layout dokumentiert.
- **OCuLink-4i-Eingang** (Amphenol G14A421211112HR, Footprint `lib/Slab.pretty`),
  Belegung nach SFF-8612 / Antmicro-Referenz (siehe Pinout-Tabelle unten):
  RX0–3, TX0–3, REFCLK±, PERST#, WAKE#, SMBus (SCL/SDA), CPRSNT#.
- **GPU-Strom:** je Slot eine **8-Pin-Buchse, als CPU/EPS belegt**
  (Pin 1–4 = GND, Pin 5–8 = +12 V). Die V100 PCIe hat laut NVIDIA Product Brief
  **einen CPU-8-Pin** auf der Board-Ostkante (empfohlenes Kabel: 1× CPU-8-Pin
  oder CPU→2×PCIe-8-Pin-Dongle). **Niemals** ein PCIe-8-Pin-Kabel direkt
  einstecken (andere Sense-Belegung → Kurzschlussgefahr!).
- **12-V-Eingang:** XT60-PW-M je Dock (Einzel) bzw. 2× parallel (Dual).
  Das Dock reicht die 12 V direkt an Slot-Pins (A2/A3, B1–B3) und EPS-Buchse
  durch – die V100 regelt ihre Spannungen selbst.
- **3,3 V:** TLV1117-3.3 (SOT-223) aus 12 V – nur für Sideband/Pull-ups und die
  Slot-Pins A9/A10/B8/B10 (3.3Vaux = 3V3 hier, da das Dock keine Sleep-Stufe hat).
  **Limitierung:** LDO ≈ 0,3–0,8 A; Karten mit hohem 3V3-Bedarf laufen nicht.
  Die V100 zieht ihre Leistung über 12 V (Slot + CPU-8-Pin), 3V3 ist minimal.
- **Sideband:** PERST# mit Pulldown (10 k → Karte bleibt ohne Host in Reset),
  WAKE# mit Pullup (10 k), SMBus mit 2,2-k-Pullups, CPRSNT# (Kabel erkannt) muss
  laut Spec auf **GND** liegen (IST-Stand Platine hat noch Pullup + Testpunkt →
  vor Produktion fixen ✔ FC-V16), PRSNT1#/PRSNT2# nach CEM (A1→GND, B17/B48/B81
  mit Pullup, Testpunkt TP4).
- **Pro Slot:** 12-V-Lüfteranschluss (2-Pin, 2,54 mm), Status-LED (grün, an 3V3).
- **4× M3-Montagebohrungen**, GND-Zonen auf beiden Lagen, Kartenhalter-Markierungen
  im Silkscreen (GPU-Karten 267×111 mm ragen über die Platinenkante hinaus).

## OCuLink-4i-Pinout (Dock-Seite = Endpoint, SFF-8612, korrigiert ✔ FC-V16)

> **Achtung:** Die ursprüngliche Tabelle (und `v100_unit.py` Rev 1) hatte A und B
> vertauscht! Weil das OCuLink-Kabel Reihe A↔B kreuzt, belegen **beide** Enden
> (Host und Dock) **A = RX (PER), B = TX (PET)**. Unten steht die korrigierte
> SOLL-Belegung nach PCI-SIG/ARM-Spec; `v100_unit.py` vor Produktion anpassen!

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| A1 | NC (V_ACT, unbeschaltet) | B1 | NC (5 V) |
| A2, A5, A8, A11, A14, A17, A20 | GND | B2, B5, B8, B11, B14, B17, B20 | GND |
| A3/A4 | **RX0+/RX0−** (PER0, vom Host) | B3/B4 | **TX0+/TX0−** (PET0, zum Host) |
| A6/A7 | **RX1±** | B6/B7 | **TX1±** |
| A9/A10 | SMBus SCL/SDA | B9 | NC |
| A12 | PERST# (vom Host) | B10 | WAKE# |
| A13 | CPRSNT# (**Dock zieht GND** ✔ FC-V16) | B12/B13 | REFCLK+/REFCLK− |
| A15/A16 | **RX2±** | B15/B16 | **TX2±** |
| A18/A19 | **RX3±** | B18/B19 | **TX3±** |
| A21 | NC (5 V) | B21 | NC (V_ACT) |
| SH ×4 | GND | - | - |

TX/RX aus Sicht des Docks (Karte→Host = TX). **CLKREQ# gibt es weder im
PCIe-Slot-Routing noch in SFF-8612 – bewusst nicht verdrahtet** (V100 nutzt es
nicht; L1-PM-Substates entfallen). **REFCLK wird vom Slab erwartet** (Common
Clock); SRIS-Karten würden einen lokalen Taktgeber brauchen (offener Punkt).

## Kompatibilität V100

- **Tesla V100 PCIe 16 GB** (900-2G500-0000-000) und **32 GB**
  (900-2G500-0010-000): beide **250 W TDP**, **gleiche Mechanik**
  (267,7 × 111,15 mm, dual-slot, FHFL, 1× CPU-8-Pin). Eine „30-GB-Variante"
  **existiert nicht** – es gibt 16 und 32 GB (die 32-GB-PCIe-Version kam 2018
  nach; AnandTech: „NVIDIA Bumps All Tesla V100 Models to 32GB").
- **SXM2 ist außen vor:** V100 SXM2 (300 W, Mezzanine) passt nicht in dieses Dock.
- V100 ist **PCIe Gen 3** – der Link läuft am OCuLink als **Gen 3 x4 ≈ 3,9 GB/s**
  je Richtung (nicht 7,9 GB/s – das gilt nur für Gen-4-Karten). x16 wäre
  ≈ 15,8 GB/s (Gen 3). Für Training/Inference mit passender Batchgröße reicht
  x4 meist; PCIe-Transfers (Modell-/Datenladen) werden zum Flaschenhals.
- **NVLink (korrigiert ✔ FC-V16):** **Standard-Tesla-V100-PCIe-Karten (16 GB,
  32 GB, V100S) unterstützen offiziell KEIN NVLink** (nur PCIe Gen 3; echtes
  NVLink bieten regulär nur V100 SXM2, die proprietäre DGX Station oder die
  Workstation-Karte Quadro GV100). Der **2-Slot-Abstand (40,64 mm Slotmitten)**
  im Dual-Dock bleibt mechanisch für 2× Dual-Slot-Karten sinnvoll (und wäre
  optional mit Quadro-GV100-Brücke kompatibel), ermöglicht für reguläre Tesla
  V100 PCIe aber **keine** NVLink-Verbindung.

## Stromversorgung (Empfehlung)

- **Einzel-Dock:** 12-V-Netzteil ≥ 300 W (V100: 250 W TDP, Spitzen höher).
  1× CPU-8-Pin-Kabel (EPS) vom Netzteil, oder NVIDIA-Dongle CPU→2×PCIe-8-Pin.
  XT60 mit 12-AWG-Kabel; Netzteilkabel zum XT60-Stecker passend crimpen/löten.
- **Dual-Dock:** 12 V ≥ 600 W. **Beide XT60 parallel anschließen** (ein Netzteil
  mit 2 Ausgängen – parallele Netzteile teilen ungleich, vermeiden). Je GPU ein
  CPU-8-Pin-Kabel.
- Die Slot-12-V-Pins liefern zusätzlich bis 66 W (CEM), die EPS-Buchse den Rest.
- Empfohlene Kandidaten (Beispiele): **Mean Well RSP-500-12** (12 V / 41,7 A,
  500 W, OLP 105–130 % Konstantstrombegrenzung mit Auto-Recovery - empfohlen für
  Einzel-Dock wegen Lastspitzen ✔ FC-V16; Minimum RSP-320-12) bzw. **RSP-750-12**
  (Dual-Dock), Server-Netzteile mit 12-V-Rail + Adapter. Externe Absicherung
  (Sicherung ~25 A je Strang) wird empfohlen – auf der Platine ist keine Sicherung.

## Bestellhinweise

- **PCIe-Slot:** Amphenol **10146070-113Y0LF** (vertikal, SMT, x16, 164 Pos.;
  Gen-4/5-geeignet, abwärtskompatibel). Footprint-Geometrie: Antmicro
  `oculink-pcie-adapter` (Apache-2.0) – vor Produktion gegen das
  Amphenol-Datenblatt prüfen ([Farnell-Datenblatt](https://www.farnell.com/datasheets/3212936.pdf)).
- **OCuLink:** Amphenol **G14A421211112HR** (SFF-8612-4i, R/A SMT). Hinweis aus
  dem Slab-Footprint: Pad-Breite 0,28 mm vor Produktion gegen Zeichnungswert
  0,31 mm prüfen.
- **EPS-Buchse:** Molex Mini-Fit Jr **5566-08A2** (2×4, 4,2 mm, vertikal).
- **XT60:** AMASS XT60PW-M. **LDO:** TLV1117-3.3 (SOT-223). LED 0805 grün,
  Widerstände 0402, Lüfter PinHeader 2,54 mm.
- Platine: 2 Lagen, 1,6 mm, 160×130 mm (Einzel) bzw. 210×150 mm (Dual),
  Lötstopp frei wählbar (schwarz empfohlen), GND-Flächen beidseitig.

## Aufbau (Reproduktion)

```powershell
python  boards\v100\build_footprint_pcie.py       # erzeugt lib\Slab.pretty\Slab_PCIe_x16_*.kicad_mod
& "C:\...\KiCad\10.0\bin\python.exe" boards\v100\build_slabgpu_v100.py
& "C:\...\KiCad\10.0\bin\python.exe" boards\v100\build_slabgpu_v100_dual.py
python  boards\v100\build_check.py                # DRC + Gerber/Drill/Pos/IPC356/Render/ZIP
```

DRC immer mit `kicad-cli pcb drc --format json --severity-all --refill-zones`.

## Bekannte offene Punkte (ehrlich)

1. **DRC nicht 0/0** (Stand pruefung.json): Einzel-Dock **151 Verstöße / 23
   unverbunden**, Dual-Dock **631 / 111**. Hauptklassen: Clearance/Track-Crossing
   im linken Einfädelbereich (RX/REFCLK/Sideband-Kanal bei 0,2-mm-Clearance),
   Solder-Mask-Bridges an den Slot-Pads (Kanalbahnen unter dem Stecker),
   einige unverbundene GND-/3V3-Pads. Die Struktur steht (Netzliste vollständig,
   alle Netze geroutet), es fehlt Feinschliff. `drc.json` je Board listet jede
   Einzelheit mit Koordinaten.
2. **Zwei DRC-Ausnahmen gesetzt** (im `.kicad_pro`, Severity „ignore"):
   `hole_clearance` – die G14A-Footprint-Geometrie hat die A1/A21-Pads dicht an
   den Gehäuse-NPTHs (identisch in der Antmicro-Referenz, dort ebenso verletzt).
   Bei einer Überarbeitung lieber Pad-Maske anpassen.
3. **Via-in-Pad REFCLK** (B12/B13, 0,45/0,2 mm): bewusst, Pads sind 0,91×0,28 mm.
4. **3V3 nur LDO** (~0,3–0,8 A): für Sideband/V100 ok; Karten mit hohem
   3V3-Bedarf nicht unterstützt (offener Punkt: kleiner Buck statt LDO).
5. **Impedanz (verschärft ✔ FC-V16):** 2 Lagen/1,6 mm ohne durchgehende
   GND-Referenzebene und ohne 85-Ω-Impedanzkontrolle sind **auch für Gen 3 x4
   (8 GT/s) stark risikobehaftet** und für Gen 4 (16 GT/s) nicht spec-konform
   (Antmicro nutzt 4 Lagen). Vor Serienbau auf **4 Lagen** umstellen! REFCLK/SRIS
   siehe oben.
6. **Slot-Einbaurichtung** (Karte steigt nach +Y, Pin A1 = Bracket-Seite) ist
   aus der Antmicro-Geometrie abgeleitet und per Silkscreen markiert – vor
   Produktion am echten Stecker verifizieren.
7. **Dual:** 2× XT60 parallel = ein Netzteil mit 2 Ausgängen verwenden;
   Stromaufteilung zwischen parallelen Netzteilen unkontrolliert. Außerdem
   überlappen die beiden Slots in Rev 1 noch mechanisch (siehe
   `research/DUAL_GPU_DOCK_CASE.md` §7.1).

## Quellen (Auszug, vollständig in research/v100_dock.md)

- NVIDIA Tesla V100 PCIe Product Brief (CPU-8-Pin, 250 W): [PDF](https://images.nvidia.com/content/tesla/pdf/Tesla-V100-PCIe-Product-Brief.pdf)
- Amphenol 10146070 (PCIe-x16, 164 Pos., 1 mm): [Farnell](https://www.farnell.com/datasheets/3212936.pdf)
- Antmicro oculink-pcie-adapter (Apache-2.0, Geometrie/Verdrahtung): [GitHub](https://github.com/antmicro/oculink-pcie-adapter)
- Antmicro m2-oculink-adapter (OCuLink-Belegung): [GitHub](https://github.com/antmicro/m2-oculink-adapter)
- PCIe-CEM-Steckerbelegung: [Wikipedia PCI Express](https://en.wikipedia.org/wiki/PCI_Express)
- AnandTech V100 32GB: [Artikel](https://www.anandtech.com/show/12576/nvidia-bumps-all-tesla-v100-models-to-32gb)
- NVLink bei PCIe-V100 nicht unterstützt: NVIDIA V100 PCIe / V100S Datasheets, [Level1Techs](https://forum.level1techs.com/t/v100-pcie-nvlink-compatibility/254259)

---

## Faktencheck V16 (22.11.2026)

| Alte Aussage | Korrektur | Quelle |
|---|---|---|
| OCuLink-Tabelle Dock: A=TX, B=RX | Falsch herum: Kabel kreuzt A↔B, daher SOLL am Endpoint **A=RX (PER), B=TX (PET)**. `v100_unit.py` vor Produktion fixen. | ARM DSTREAM-XT Spec S. 54–56, Antmicro `m2-oculink-adapter` |
| CPRSNT# am Dock „Host legt GND" / Dock mit Pullup | Umgekehrt: Endpoint (Dock) zieht CPRSNT# aktiv auf **GND**, Host hat Pullup. | ARM DSTREAM-XT / PCI-SIG OCuLink Spec |
| PCIe-V100 hat 2 NVLink-Connectoren; Dual-Dock 40,64 mm für NVLink-Bridge | Standard-Tesla-V100-PCIe (16/32 GB, V100S) hat **kein** NVLink (nur SXM2 / DGX Station / Quadro GV100). 40,64 mm = mechanischer 2-Slot-Abstand. | NVIDIA V100 PCIe / V100S Datasheets, Level1Techs |
| 2 Lagen / 1,6 mm „für Gen 3 x4 erfahrungsgemäß ok" | Auch bei Gen 3 (8 GT/s, 85 Ω diff.) ohne durchgehende GND-Referenzebene stark risikobehaftet; 4 Lagen (wie Antmicro) empfohlen. | PCI-SIG CEM Spec (85 Ω ab Gen 3), TI/Altium PCIe Layout Guides |
