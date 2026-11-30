# -*- coding: utf-8 -*-
"""A4 – U9 (BQ34Z100-R2) vernetzen: BAT-Teiler, REGIN/REG25-Caps, I2C-Pull-ups, NTC, Shunt.
Pins laut Datenblatt: 1 P2, 2 VEN, 3 P1, 4 BAT, 5 CE, 6 REGIN, 7 REG25, 8 VSS,
9 SRP, 10 SRN, 11 P6/TS, 12 P5/HDQ, 13 P4/SCL, 14 P3/SDA.
"""
import pcbnew, os, sys

ROOT = r"."
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIB = r"<HOME>\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
board = pcbnew.LoadBoard(BOARD)
io = pcbnew.PCB_IO_MGR()
plug = io.FindPlugin(io.KICAD_SEXP)

def fp_new(ref, val, lib, name, x, y, rot=0):
    fp = plug.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    fp.SetOrientationDegrees(rot)
    fp.SetLayer(pcbnew.F_Cu)
    board.Add(fp)
    try:
        fp.Reference().SetVisible(False)
    except Exception:
        pass
    return fp

# Netze sicherstellen
for n in ("BAT_DIV", "REGIN", "REG25"):
    if board.FindNet(n) is None:
        board.Add(pcbnew.NETINFO_ITEM(board, n))

# Teile
fp_new("R6", "1M (BAT-Teiler oben)", "Resistor_SMD", "R_0603_1608Metric", 177.8, 86.2)
fp_new("R7", "100k (BAT-Teiler unten)", "Resistor_SMD", "R_0603_1608Metric", 181.0, 86.2)
fp_new("C7", "100nF (REGIN)", "Capacitor_SMD", "C_0603_1608Metric", 184.2, 86.2)
fp_new("C8", "1uF (REG25)", "Capacitor_SMD", "C_0603_1608Metric", 187.4, 86.2)
fp_new("R8", "10k (SCL-Pull-up)", "Resistor_SMD", "R_0603_1608Metric", 190.6, 86.2)
fp_new("R9", "10k (SDA-Pull-up)", "Resistor_SMD", "R_0603_1608Metric", 177.8, 89.4)
fp_new("TH1", "NTC 10k B3435 (Pack)", "Resistor_SMD", "R_0805_2012Metric", 181.0, 89.4)
print("Teile platziert")

def setnet(ref, pad, net):
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        print("!! fehlt", ref); return
    for p in fp.Pads():
        if p.GetNumber() == pad:
            p.SetNet(board.FindNet(net))

# U9 laut Datenblatt
setnet("U9", "1", "GND")        # P2 unused -> VSS
setnet("U9", "2", "GND")        # VEN unused -> VSS
setnet("U9", "3", "GND")        # P1 unused -> VSS
setnet("U9", "4", "BAT_DIV")    # BAT (Teilerpunkt)
setnet("U9", "5", "VSYS")       # CE -> immer an
setnet("U9", "6", "VSYS")       # REGIN -> Packspannung
setnet("U9", "7", "REG25")      # LDO 2,5 V
setnet("U9", "8", "GND")        # VSS
setnet("U9", "9", "BAT_N")      # SRP (Batterie-Minus)
setnet("U9", "10", "GND")       # SRN (Systemseite des Shunts)
setnet("U9", "11", "TS_NTC")    # Temperatur
setnet("U9", "13", "SMBUS1_SCL__I2C3_SCL__I3C3_SCL__AGPIO19")  # P4/SCL
setnet("U9", "14", "SMBUS1_SDA__I2C3_SDA__I3C3_SDA__AGPIO20")  # P3/SDA

# Peripherie
setnet("R6", "1", "VSYS"); setnet("R6", "2", "BAT_DIV")
setnet("R7", "1", "BAT_DIV"); setnet("R7", "2", "GND")
setnet("C7", "1", "VSYS"); setnet("C7", "2", "GND")
setnet("C8", "1", "REG25"); setnet("C8", "2", "GND")
setnet("R8", "1", "SMBUS1_SCL__I2C3_SCL__I3C3_SCL__AGPIO19"); setnet("R8", "2", "+3V3")
setnet("R9", "1", "SMBUS1_SDA__I2C3_SDA__I3C3_SDA__AGPIO20"); setnet("R9", "2", "+3V3")
setnet("TH1", "1", "TS_NTC"); setnet("TH1", "2", "GND")

# Shunt R3 in den Batterie-Minus-Pfad
setnet("R3", "1", "BAT_N")
setnet("R3", "2", "GND")
print("Netze zugewiesen")

pcbnew.SaveBoard(BOARD, board)
print("gespeichert")
