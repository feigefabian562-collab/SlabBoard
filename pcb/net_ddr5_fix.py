# -*- coding: utf-8 -*-
"""Korrigiert die DDR5-Zuordnung: J1/J2-Pads zuruecksetzen, dann neu mappen (koordinatenbasiert)."""
import pcbnew, os, json, re

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)
pins = json.load(open(os.path.join(ROOT, "data", "ddr5_sodimm_pins.json")))

# 1) J1/J2-Pads leeren
cleared = 0
for ref in ("J1", "J2"):
    fp = board.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNetname():
            p.SetNet(None)
            cleared += 1
print("geleerte Pads:", cleared)

for n in ("SPD_SCL", "SPD_SDA", "DDR_PWR_EN", "DDR_PG"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

def map_symbol(sym, prefixA, prefixB):
    if sym == "Vss":
        return "GND"
    if sym == "VIN_BULK":
        return "+5V"
    if sym == "PWR_EN":
        return "DDR_PWR_EN"
    if sym == "PWR_GOOD":
        return "DDR_PG"
    if sym == "HSCL":
        return "SPD_SCL"
    if sym == "HSDA":
        return "SPD_SDA"
    if sym == "HAS":
        return "GND"
    if sym in ("RFU", "NC") or sym.startswith("CB"):
        return None
    sym = sym.replace("DQ_", "DQ")   # Datenblatt-Tippfehler "DQ_15_A"
    m = re.fullmatch(r"DQ(\d+)_([AB])", sym)
    if m:
        return "%s_DATA%s" % (prefixA if m.group(2) == "A" else prefixB, m.group(1))
    m = re.fullmatch(r"DM(\d+)_([AB])_n", sym)
    if m:
        return "%s_DM%s" % (prefixA if m.group(2) == "A" else prefixB, m.group(1))
    m = re.fullmatch(r"DQS(\d+)_([AB])_([tc])", sym)
    if m:
        pre = prefixA if m.group(2) == "A" else prefixB
        return "%s_DQS_%s%s" % (pre, "H" if m.group(3) == "t" else "L", m.group(1))
    m = re.fullmatch(r"CA(\d+)_([AB])", sym)
    if m:
        return "%s_CA%s" % (prefixA if m.group(2) == "A" else prefixB, m.group(1))
    m = re.fullmatch(r"CK([01])_([AB])_([tc])", sym)
    if m:
        pre = prefixA if m.group(2) == "A" else prefixB
        idx = int(m.group(1)) * 2 + (0 if m.group(3) == "t" else 1)
        return "%s_CHECK%d" % (pre, idx)
    return None

def apply(ref, prefixA, prefixB):
    fp = board.FindFootprintByReference(ref)
    hit = 0
    for p in fp.Pads():
        sym = pins.get(p.GetNumber())
        if not sym:
            continue
        net = map_symbol(sym, prefixA, prefixB)
        if net:
            p.SetNet(board.FindNet(net))
            hit += 1
    return hit

print("J1:", apply("J1", "MAA", "MAB"), "| J2:", apply("J2", "MBA", "MBB"))
pcbnew.SaveBoard(BOARD, board)
print("gespeichert")
