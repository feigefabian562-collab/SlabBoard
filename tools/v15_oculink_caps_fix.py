# -*- coding: utf-8 -*-
"""V15 – OCuLink-Koppelkondensatoren C300-C307 reparieren (idempotent).

Befund (pin-audit 22.11., verifiziert): Das 0201-Footprint hat 4 Pads –
2 Paste-Pads (ohne Nummer, F.Paste) und 2 Kupfer-Pads ("1"/"2").
tools/v13_hauptplatine_oculink.py hat per sorted() die Netze auf die
Paste-Pads gesetzt; die KUPFER-Pads behielten die Template-Netze von C100
(PCIE_TXP16 / M2A_PETp0) -> Kurzschluss M.2-Lane-0 mit den OCuLink-Lanes.

Fix: Kupfer-Pads "1" = PCIE_TXP/N0-3 (SoC-TX), "2" = OCU_TXP/N0-3 (J3-TX);
Paste-Pads netzlos. Positionen/Bauteile bleiben.

Aufruf: <KiCad10>\\bin\\python.exe tools\\v15_oculink_caps_fix.py
"""
import pcbnew

SB = r"."
BOARD = SB + r"\pcb\SlabBoard_v13.kicad_pcb"

PAIRS = [("C300", "P", 0), ("C301", "N", 0), ("C302", "P", 1), ("C303", "N", 1),
         ("C304", "P", 2), ("C305", "N", 2), ("C306", "P", 3), ("C307", "N", 3)]

b = pcbnew.LoadBoard(BOARD)

def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n

fixed = skipped = 0
for ref, pol, i in PAIRS:
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        print(ref, "FEHLT - uebersprungen")
        continue
    want1, want2 = "PCIE_TX%s%d" % (pol, i), "OCU_TX%s%d" % (pol, i)
    pads = {p.GetNumber(): p for p in fp.Pads()}
    if "1" not in pads or "2" not in pads:
        print(ref, "Pad-Struktur unerwartet:", sorted(pads), "- uebersprungen")
        continue
    if pads["1"].GetNetname() == want1 and pads["2"].GetNetname() == want2:
        skipped += 1
        continue
    pads["1"].SetNet(net(want1))
    pads["2"].SetNet(net(want2))
    for n, p in pads.items():
        if n not in ("1", "2"):
            p.SetNetCode(0)  # Paste-Pads netzlos
    fixed += 1
    print(ref, "repariert:", pads["1"].GetNetname(), "/", pads["2"].GetNetname())

f = pcbnew.ZONE_FILLER(b)
f.Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
print("repariert: %d, bereits ok: %d" % (fixed, skipped))
