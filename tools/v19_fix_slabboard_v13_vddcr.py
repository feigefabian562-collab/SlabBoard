# -*- coding: utf-8 -*-
r"""
SlabBoard V19 – Behebung des 65-A-VDDCR-Engpasses auf pcb/SlabBoard_v13.kicad_pcb.

Befund V18 (sim/v18_strom_und_hitze_sim.py):
  - Bisher liefen 65 A @ 1,2 V hinter L1..L4 ueber eine einzelne 1,0-mm-Bahn (In3.Cu) + 2x 0,3-mm-Vias
    -> 1.168 mV IR-Drop (97,3 %), 75,5 W Verlustleistung (durchgebrannt!).

V19-Fix direkt im echten KiCad-10-PCB (idempotent):
  1. F.Cu: Durchgehender 31,6 x 3,0 mm VDDCR-Sammel-Pour (prio=1) direkt unter L1.2..L4.2
     + 74x 0,60/0,30-mm-Through-Vias (< 0,9 A/Via bei 65 A).
  2. In2.Cu (2 oz = 70 um): Durchgehende 33,5 mm breite Vollkupfer-VDDCR-Zone (x=88,5..122,0, y=59,5..102,5)
     mit sauberem Ausschnitt fuer VDD_MISC_S5/VDD_18_S5 (y>=101,7, x=103,6..109,7) – verbindet alle 74 L1-L4-Vias
     direkt und ohne Engpass mit allen 203 AM5-U1-VDDCR-Through-Vias!
  3. In3.Cu (2 oz = 70 um): Entfernt den alten 1,0-mm-Engpass und erweitert VDDCR auf volle 33,5 mm Breite
     oberhalb (y=59,5..82,2) + doppelte Seitenbruecken (links x=88,5..95,4, rechts x=118,2..122,0) rund um
     VDDCR_SOC (Zone 7) & VDDIO_MEM_S3 (Zone 9) direkt in das 203-Pin-U1-Feld (y=86,45..102,5).
  4. Stackup: In2.Cu & In3.Cu auf 2 oz (0,070 mm), F.Cu & B.Cu auf 1 oz (0,035 mm) aktualisiert
     (Kerndielektrikum angepasst -> Gesamtdicke ~1,58 mm), schwarze Maske (#000000) & ENIG unveraendert.
  5. Prueft 0 doppelte UUIDs, fuellt alle Zonen neu und fuehrt kicad-cli DRC aus (Ziel: 0 Verstoesse).

Aufruf:
  <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe tools\v19_fix_slabboard_v13_vddcr.py
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew

SB = r"."
PCB_PATH = os.path.join(SB, "pcb", "SlabBoard_v13.kicad_pcb")
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def mm(v):
    return int(round(v * 1e6))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def make_zone(board, net_info, layer, pts, prio=0, clearance=0.20, solid=True):
    z = pcbnew.ZONE(board)
    z.SetNet(net_info)
    z.SetLayer(layer)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(0.15))
    if solid:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    else:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.20))
        z.SetThermalReliefSpokeWidth(mm(0.25))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x), mm(y))
    board.Add(z)
    return z


def update_stackup_2oz(pcb_path):
    """Aktualisiert F.Cu/B.Cu auf 0.035 mm (1 oz) und In2.Cu/In3.Cu auf 0.070 mm (2 oz) im Stackup."""
    txt = open(pcb_path, encoding="utf-8").read()

    def repl_layer_thick(text, layer_name, new_thick):
        pat = re.compile(
            r'(\(layer\s+"' + re.escape(layer_name) + r'"\s*\n\s*\(type\s+"copper"\)\s*\n\s*\(thickness\s+)([0-9.]+)(\))',
            re.M,
        )
        new_text, cnt = pat.subn(rf"\g<1>{new_thick}\g<3>", text, count=1)
        if cnt == 0:
            print(f"  [WARN] Stackup-Lage {layer_name} nicht per Regex gefunden!")
        return new_text

    txt = repl_layer_thick(txt, "F.Cu", "0.035")
    txt = repl_layer_thick(txt, "B.Cu", "0.035")
    txt = repl_layer_thick(txt, "In2.Cu", "0.070")
    txt = repl_layer_thick(txt, "In3.Cu", "0.070")
    # Zentralen Kern dielectric 4 leicht anpassen, damit Gesamtdicke ~1.58 mm bleibt
    pat_d4 = re.compile(
        r'(\(layer\s+"dielectric 4"\s*\n\s*\(type\s+"core"\)\s*\n\s*\(thickness\s+)([0-9.]+)(\))',
        re.M,
    )
    txt = pat_d4.sub(r"\g<1>0.160\g<3>", txt, count=1)
    open(pcb_path, "w", encoding="utf-8", newline="\n").write(txt)


def main():
    print(f"Lade {PCB_PATH} ...")
    b = pcbnew.LoadBoard(PCB_PATH)
    vddcr = b.FindNet("VDDCR")
    assert vddcr is not None, "Netz VDDCR nicht gefunden!"

    # 1) Idempotenz: Entferne vorherige V19-VDDCR-Zonen (In2.Cu, F.Cu, In3.Cu) und alte 1.0-mm-In3-Engpassbahnen
    removed_zones = 0
    for z in list(b.Zones()):
        if z.GetNetname() == "VDDCR":
            layers = [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
            if any(l in ("F.Cu", "In2.Cu", "In3.Cu") for l in layers):
                b.Delete(z)
                removed_zones += 1
    print(f"  Entfernte alte VDDCR-Zonen (F/In2/In3): {removed_zones}")

    removed_trks = 0
    removed_vias = 0
    for tr in list(b.GetTracks()):
        if tr.GetNetname() != "VDDCR":
            continue
        if isinstance(tr, pcbnew.PCB_VIA):
            x, y = tr.GetPosition().x / 1e6, tr.GetPosition().y / 1e6
            # Entferne alte/vorherige Bus-Vias im Bereich y=64.0..67.6, x=88.5..121.5 (werden komplett sauber neu gesetzt)
            if 88.5 <= x <= 121.5 and 64.0 <= y <= 67.6:
                b.Delete(tr)
                removed_vias += 1
        else:
            ln = b.GetLayerName(tr.GetLayer())
            if ln == "In3.Cu":
                # Alte 1,0-mm-Engpass-Leiterbahnen auf In3.Cu entfernen
                b.Delete(tr)
                removed_trks += 1
    print(f"  Entfernte alte In3.Cu VDDCR-Engpassbahnen: {removed_trks}, ersetzte Bus-Vias: {removed_vias}")

    # 2) F.Cu: Solide 31.6 x 3.0 mm VDDCR-Sammelschiene (prio=1 ueber F.Cu GND prio=0) direkt unter L1.2..L4.2
    #    Freiraum: L1..L4 Pads enden bei y=63.85 (Abstand 0.55 mm), VDDCR_SOC-Bahn startet bei y=67.90 (Abstand 0.50 mm)
    make_zone(
        b, vddcr, pcbnew.F_Cu,
        [(89.4, 64.4), (121.0, 64.4), (121.0, 67.4), (89.4, 67.4)],
        prio=1, clearance=0.20, solid=True,
    )

    # 3) Dichtes Hochstrom-Via-Feld (74x 0.60/0.30 mm Through-Vias) entlang der L1..L4-Sammelschiene
    via_coords = []
    # Zeile 1 (y=65.05): x = 90.0 .. 119.4 (Schritt 1.2 mm)
    x = 90.0
    while x <= 119.45:
        via_coords.append((round(x, 2), 65.05))
        x += 1.2
    # Zeile 2 (y=65.95): versetzt x = 90.6 .. 118.8 (Schritt 1.2 mm)
    x = 90.6
    while x <= 118.85:
        via_coords.append((round(x, 2), 65.95))
        x += 1.2
    # Zeile 3 (y=66.85): x = 90.0 .. 119.4 (Schritt 1.2 mm; Abstand zu VDDCR_SOC Via (100.0,68.5) = 1.65 mm!)
    x = 90.0
    while x <= 119.45:
        via_coords.append((round(x, 2), 66.85))
        x += 1.2

    for vx, vy in via_coords:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pt(vx, vy))
        v.SetWidth(mm(0.60))
        v.SetDrill(mm(0.30))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(vddcr)
        b.Add(v)
    print(f"  Gesetzte VDDCR-Hochstrom-Through-Vias (0.60/0.30 mm): {len(via_coords)}")

    # 4) In2.Cu (2 oz = 70 um): Ununterbrochene 33.5 mm breite Vollkupfer-VDDCR-Plane von L1..L4 bis alle 203 U1-Vias!
    #    Sauberer Ausschnitt am unteren Rand fuer Zone 5 (VDD_MISC_S5: 104.2..106.2, y>=102.2) & Zone 6 (VDD_18_S5: 107.9..109.1, y>=103.0)
    in2_poly = [
        (88.5, 59.5),
        (122.0, 59.5),
        (122.0, 102.5),
        (109.7, 102.5),
        (109.7, 101.7),
        (103.6, 101.7),
        (103.6, 102.5),
        (88.5, 102.5),
    ]
    make_zone(b, vddcr, pcbnew.In2_Cu, in2_poly, prio=0, clearance=0.20, solid=True)

    # 5) In3.Cu (2 oz = 70 um): Zwei sauber aneinander grenzende Vollkupfer-Zonen rund um VDDCR_SOC & VDDIO_MEM_S3
    #    Zone 7 (VDDCR_SOC: 95.9..107.3, 82.6..86.3) & Zone 9 (VDDIO_MEM_S3: 107.7..117.7, 82.6..86.3) bleiben unberuehrt!
    #    (Leichter 0.15-mm-Ueberlapp nur zwischen den beiden gleichnamigen VDDCR-Zonen -> lucckenlose KiCad-Fuellung, keine Doppelzaehlung im 0.8-mm-Sim-Raster)
    in3_top_left = [
        (88.5, 59.5),
        (122.0, 59.5),
        (122.0, 82.25),
        (95.4, 82.25),
        (95.4, 86.60),
        (88.5, 86.60),
    ]
    in3_bot_right = [
        (118.15, 82.10),
        (122.0, 82.10),
        (122.0, 102.5),
        (88.5, 102.5),
        (88.5, 86.45),
        (118.15, 86.45),
    ]
    make_zone(b, vddcr, pcbnew.In3_Cu, in3_top_left, prio=0, clearance=0.20, solid=True)
    make_zone(b, vddcr, pcbnew.In3_Cu, in3_bot_right, prio=1, clearance=0.20, solid=True)

    # 6) Alle Zonen neu fuellen & speichern
    print("  Fuelle alle Kupferzonen neu ...")
    zf = pcbnew.ZONE_FILLER(b)
    zf.Fill(b.Zones())
    pcbnew.SaveBoard(PCB_PATH, b)

    # 7) Stackup auf 2 oz (In2.Cu/In3.Cu = 0.070 mm) & 1 oz (F.Cu/B.Cu = 0.035 mm) aktualisieren
    update_stackup_2oz(PCB_PATH)

    # 8) UUID-Duplikat-Check & Schwarz-Check
    txt = open(PCB_PATH, encoding="utf-8").read()
    uuids = re.findall(r'\(uuid\s+"([^"]+)"\)', txt)
    dup_uuids = len(uuids) - len(set(uuids))
    has_2oz = "(thickness 0.070)" in txt
    has_black = bool(re.search(r'\(layer\s+"F\.Mask"(?:(?!\(layer\s).)*?\(color\s+"#000000"', txt, re.S))
    print(f"  UUIDs: {len(uuids)} gesamt, {dup_uuids} Duplikate | 2oz={has_2oz} | Black={has_black}")
    assert dup_uuids == 0, f"Doppelte UUIDs gefunden: {dup_uuids}!"
    assert has_2oz and has_black

    # 9) Offizieller KiCad-10 DRC mit --refill-zones
    drc_out = os.path.join(SB, "out", "v19", "SlabBoard_v13_drc.json")
    os.makedirs(os.path.dirname(drc_out), exist_ok=True)
    print("  Starte KiCad-10 DRC (--severity-all --refill-zones) ...")
    r = subprocess.run(
        [CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "-o", drc_out, PCB_PATH],
        capture_output=True, text=True, timeout=300, creationflags=NOWIN,
    )
    dd = json.load(open(drc_out, encoding="utf-8"))
    viols = dd.get("violations", [])
    uncon = dd.get("unconnected_items", [])
    print(f"  DRC Ergebnis: {len(viols)} Verstoesse, {len(uncon)} unverbunden (rc={r.returncode})")
    if viols:
        for v in viols[:15]:
            print("   VIOL:", v.get("type"), v.get("severity"), v.get("description"))
    assert len(viols) == 0, f"DRC hat {len(viols)} Verstoesse!"
    print("FERTIG: SlabBoard_v13 VDDCR 2x2oz Upgrade verifiziert (DRC 0 Verstoesse, 0 Dup-UUIDs)!")


if __name__ == "__main__":
    main()
