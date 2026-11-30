# -*- coding: utf-8 -*-
"""A4 – DDR5-SO-DIMM J1/J2 nach JEDEC-Pinbelegung (data/ddr5_sodimm_pins.json) vernetzen.

Mapping (Datenblatt/SoC-Namen):
  DQ<n>_A  -> MAA_DATA<n>     DQ<n>_B  -> MAB_DATA<n>     (J1);  MBA/MBB fuer J2
  DQS<m>_A_t/_c -> MAA_DQS_H<m>/L<m>   DM<m>_A_n -> MAA_DM<m>
  CA<n>_A  -> MAA_CA<n>        CK0/CK1_A_t/_c -> MAA_CHECK0..3 (Annahme)
  Vss -> GND, VIN_BULK -> +5V, HSCL/HSDA -> SPD_SCL/SPD_SDA,
  PWR_EN/PWR_GOOD -> DDR_PWR_EN/DDR_PG, HAS -> GND, RFU/CB/NC -> offen.
"""
import pcbnew, os, json, re

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(BOARD)

for n in ("SPD_SCL", "SPD_SDA", "DDR_PWR_EN", "DDR_PG"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

pins = json.load(open(os.path.join(ROOT, "data", "ddr5_sodimm_pins.json")))

def map_symbol(sym, prefix):
    """prefix = 'MAA'/'MAB' bzw. 'MBA'/'MBB' je nach Subchannel."""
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
    m = re.fullmatch(r"DQ(\d+)_[AB]", sym)
    if m:
        return "%s_DATA%s" % (prefix, m.group(1))
    m = re.fullmatch(r"DM(\d+)_[AB]_n", sym)
    if m:
        return "%s_DM%s" % (prefix, m.group(1))
    m = re.fullmatch(r"DQS(\d+)_[AB]_([tc])", sym)
    if m:
        return "%s_DQS_%s%s" % (prefix, "H" if m.group(2) == "t" else "L", m.group(1))
    m = re.fullmatch(r"CA(\d+)_[AB]", sym)
    if m:
        return "%s_CA%s" % (prefix, m.group(1))
    m = re.fullmatch(r"CK([01])_[AB]_([tc])", sym)
    if m:
        idx = int(m.group(1)) * 2 + (0 if m.group(2) == "t" else 1)
        return "%s_CHECK%d" % (prefix, idx)
    return None

def apply(ref, sub):
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        print("!! fehlt", ref); return 0
    hit = 0
    for p in fp.Pads():
        num = p.GetNumber()
        sym = pins.get(num)
        if not sym:
            continue
        net = map_symbol(sym, sub)
        if net:
            p.SetNet(board.FindNet(net))
            hit += 1
    return hit

n1 = apply("J1", "MAA")
n2 = apply("J2", "MBA")
print("J1 Pads mit Netz:", n1, "| J2:", n2)
pcbnew.SaveBoard(BOARD, board)
print("gespeichert")
