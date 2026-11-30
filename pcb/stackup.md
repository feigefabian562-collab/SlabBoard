# K1 – Lagenaufbau (Stand 08.11.2026)

Grundlage: research/fab.md (Eurocircuits DEFINED IMPEDANCE pool).

## Umgesetzt in der Platine (08.11.2026)
- **Vollständiger Stackup** ist jetzt in `SlabBoard.kicad_pcb` gespeichert (`(setup (stackup ...))`):
  F.SilkS / **F.Mask SCHWARZ (#000000)** / F.Cu / dielektrisch / In1 … In6 / B.Cu / **B.Mask SCHWARZ** / B.SilkS, Finish **ENIG**.
  - Dielektrikum-Dicken sind Platzhalter [U] (im Eurocircuits-PCB-Configurator/Online-Impedanzrechner für den DEFINED-IMPEDANCE-Pool abrufbar, aber hier noch nicht eingetragen ✔ FC-V16), Er 4,1 als typischer FR4/IS400-Wert [T].
  - Schwarze Maske = Design-Entscheidung Fabian (08.11.2026).
- **Fanout-Regeln**: Via min. Ø 0,40 / Bohrung 0,20 mm (in `SlabBoard.kicad_pro`), Bohrungsabstand zu U1-Pads min. 0,18 mm (Regel in `SlabBoard.kicad_dru`) – Basis research/fab.md (Zwischenraum 0,54 mm, Klasse 8). **⚠ Konflikt mit AM5-Fanout ✔ FC-V16:** Laut `research/HDI_OPTION.md` (R92–R96) sind 84 % der Sockel-Signalpads mit 0,40/0,20-mm-Through-Hole-Vias nicht ausleitbar; für Via-in-Pad (VIPPO) müssen **In1/In6 von GND auf Signal** gewechselt und ein HDI/VIPPO-Aufbau gewählt werden (Eurocircuits **HDI-Pool** mit 100-µm-Laser-Microvias auf Isola 370HR oder **JLCPCB 8L mit kostenlosem POFV/VIPPO**, ENIG zwingend).

## Fest (belegt)
- 8 Kupferlagen, Gesamtdicke **1,55 mm**, Material IS400, Kupfer 18 µm (für 0,100-mm-Bahnen nötig).
- Impedanzkontrolle nur außen: L1 (F.Cu) gegen In1, L8 (B.Cu) gegen In6. Toleranz ±10 %.

## Lagenbelegung (Vorschlag)
| Lage | Nutzung | Hinweis |
|---|---|---|
| F.Cu | Signale mit Impedanz (PCIe, USB, DP, DDR5 kurz am Sockel) | Microstrip |
| In1.Cu | GND durchgehend | Bezug für F.Cu (laut Eurocircuits) |
| In2.Cu | Signale ohne Impedanzzusage / Fanout | im Pool nicht zugesichert |
| In3.Cu | VDDCR / VDDCR_SOC Flächen | |
| In4.Cu | GND | |
| In5.Cu | Nebenspannungen / langsame Signale | |
| In6.Cu | GND durchgehend | Bezug für B.Cu |
| B.Cu | Signale mit Impedanz, Bauteile unten | Microstrip |

## Impedanz-Bahnbreiten (berechnet 08.11.2026, `pcb/impedance.py`)
Microstrip außen: F.Cu 18 µm über Prepreg 0,10 mm (Er 4,1) gegen In1-GND, Hammerstad/Jensen.
**Diese Werte sind Rechenwerte [T] – vor dem Routing mit dem Eurocircuits-Online-Rechner abgleichen.**

| Ziel | Breite W | Abstand S |
|---|---|---|
| 50 Ω Einzelleitung | 0,184 mm | – |
| 45 Ω Einzelleitung | 0,221 mm | – |
| 40 Ω Einzelleitung | 0,268 mm | – |
| 85 Ω differentiell | 0,198 mm | 0,15 mm |
| 85 Ω differentiell | 0,215 mm | 0,20 mm |
| 90 Ω differentiell | 0,179 mm | 0,15 mm |
| 90 Ω differentiell | 0,195 mm | 0,20 mm |
| 100 Ω differentiell | 0,146 mm | 0,15 mm |
| 100 Ω differentiell | 0,160 mm | 0,20 mm |

**Netzklassen** sind in `SlabBoard.kicad_pro` eingetragen (`pcb/add_netclasses.py`):
DDR5 (0,198/0,15), PCIe (0,215/0,20), USB (0,195/0,20), HDMI (0,160/0,20), Diff_100, Power (0,4 mm), Default (0,2 mm) – mit Mustern MAA_*/MAB_*/MBA_*/MBB_*, PCIE_*/M2A_*/M2B_*/WL_PET*, USBC*/USB_*/USB4_DP/DN, HDMI*/TDP*, VDDCR*/VDD*/+3V3/+5V*/VBUS*/VSYS/BAT_*.

## Offen
- Pool-Dielektrikum exakt (Eurocircuits-Rechner) → Werte oben ersetzen.
- Ob innen geführte Hochgeschwindigkeitsleitungen ohne Zusage akzeptabel sind → Entscheidung Fabian (oder Nicht-Pool-Aufbau).
- **HDI/VIPPO-Stackup-Neubau ✔ FC-V16:** Entscheidung zwischen Eurocircuits HDI-Pool (6/8 Lagen, Isola 370HR, 100-µm-Laser-Microvias L1–L2) und JLCPCB 8L VIPPO (kostenloses POFV ab 6 Lagen, 0,15-mm-Bohrer am Limit, ENIG Pflicht) inkl. Tausch In1/In6 (Signal) ↔ In2/In5 (GND).

## Faktencheck V16 (22.11.2026)

| Alte Aussage | Korrektur | Quelle |
|---|---|---|
| „Pool-Aufbau nicht öffentlich“ | Eurocircuits veröffentlicht standardisierte 4/6/8-Lagen-Aufbauten (IS400, ±10 %) inkl. Online-Impedanzrechner im PCB Configurator/Visualiser. | Eurocircuits DEFINED IMPEDANCE Pool |
| Reiner Standard-8L-Stackup (In1/In6 = GND, 0,40/0,20-Vias) ohne HDI-Hinweis | Widerspricht `HDI_OPTION.md` (R92–R96): AM5-Fanout erfordert VIPPO/Microvias und Tausch von In1/In6 zu Signallagen; Optionen: Eurocircuits HDI-Pool oder JLCPCB 8L VIPPO (ENIG). | Eurocircuits HDI-Pool; JLCPCB VIPPO; `research/HDI_OPTION.md` |
