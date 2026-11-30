# -*- coding: utf-8 -*-
"""Power-Integritaets-Audit: minimale Leiterbahnbreite je Stromnetz + Strombelastbarkeit.
IPC-2221 (1 oz Kupfer, 10 K Erwaermung):
  aussen: ~0,9 A pro 0,25 mm Breite  -> 3,6 A/mm
  innen : ~0,45 A pro 0,25 mm        -> 1,8 A/mm
"""
import pcbnew
from collections import defaultdict

BOARD = r".\SlabBoard.kicad_pcb"
b = pcbnew.LoadBoard(BOARD)

# erwartete Stroeme (Schaetzung, dokumentiert)
EXPECT = {
    "VDDCR": 33.0, "VDDCR_SOC": 8.0, "VDDIO_MEM_S3": 8.0, "VDD_MISC": 3.0,
    "VSYS": 5.0, "+5V": 3.0, "+3V3": 1.0, "VBUS_IN": 5.0, "+5V_USBA_R": 3.0,
    "+5V_USBA_F": 3.0, "VBUS_F": 0.01,   # VBUS_F = Sense-Eingang (R11-Teiler), kein Leistungspfad "VDD_18": 2.0, "BAT_P": 5.0, "BAT_N": 5.0,
}

widths = defaultdict(lambda: {"F": [], "B": [], "I": []})
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    n = t.GetNetname()
    if n not in EXPECT:
        continue
    lay = t.GetLayer()
    key = "F" if lay == pcbnew.F_Cu else ("B" if lay == pcbnew.B_Cu else "I")
    widths[n][key].append(t.GetWidth() / 1e6)

# Zonenabdeckung ermitteln
zones = defaultdict(set)
for z in b.Zones():
    if z.GetNetname() in EXPECT:
        for lay in z.GetLayerSet().Seq():
            zones[z.GetNetname()].add(b.GetLayerName(lay))
print("%-14s %6s | %-11s %-11s %-22s %s" % ("Netz", "I[A]", "Trunk F", "Trunk Innen", "Zonen", "Bewertung"))
for n in EXPECT:
    d = widths[n]
    f = (min(d["F"]), max(d["F"])) if d["F"] else None
    i = (min(d["I"]), max(d["I"])) if d["I"] else None
    need_out = EXPECT[n] / 3.6
    need_in = EXPECT[n] / 1.8
    ok = True
    if i and i[1] * 1.8 < EXPECT[n] * 0.9:
        ok = False
    if f and f[1] * 3.6 < EXPECT[n] * 0.9:
        ok = False
    have_zone = zones.get(n)
    # Bewertung nur fuer bereits verdrahtete Netze (Stiche zaehlen nicht)
    routed = bool(f or i)
    verdict = "-"
    if have_zone:
        verdict = "ueber Zonen verteilt (%s)" % ",".join(sorted(have_zone))
    elif routed:
        cap = (f[1] * 3.6 if f else 0) + (i[1] * 1.8 if i else 0)
        verdict = "OK (%.1f A)" % cap if cap >= EXPECT[n] * 0.9 else "TRUNK ZU DUENN: %.2f mm fuer %.1f A (kann %.1f A)" % (max(f[1] if f else 0, i[1] if i else 0), EXPECT[n], cap)
    else:
        verdict = "noch nicht verdrahtet (K5)"
    print("%-14s %6.1f | %-11s %-11s %-22s %s" % (
        n, EXPECT[n],
        ("%.2f" % f[1]) if f else "-",
        ("%.2f" % i[1]) if i else "-",
        ",".join(sorted(have_zone)) if have_zone else "-",
        verdict))
