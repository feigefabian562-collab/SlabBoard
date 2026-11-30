# -*- coding: utf-8 -*-
"""HDI-Machbarkeitstest auf einer KOPIE: 0,2-mm-Microvia in ein 0,3-mm-SoC-Pad.
Prueft, ob KiCad/DRC den 0,05-mm-Ring akzeptiert (Kernfrage aus HDI_OPTION.md).
"""
import pcbnew, os, shutil, json

ROOT = r"."
SRC_PCB = os.path.join(ROOT, "SlabBoard.kicad_pcb")
SRC_PRO = os.path.join(ROOT, "SlabBoard.kicad_pro")
DST_PCB = os.path.join(ROOT, "hdi_test", "SlabBoard_HDI.kicad_pcb")
DST_PRO = os.path.join(ROOT, "hdi_test", "SlabBoard_HDI.kicad_pro")
os.makedirs(os.path.dirname(DST_PCB), exist_ok=True)

shutil.copyfile(SRC_PCB, DST_PCB)
# Projektdatei mit HDI-Regeln
pro = json.load(open(SRC_PRO, encoding="utf-8"))
ds = pro.setdefault("board", {}).setdefault("design_settings", {})
rules = ds.setdefault("rules", {})
rules["min_via_diameter"] = 0.3
rules["min_through_hole_diameter"] = 0.1
rules["min_microvia_diameter"] = 0.3
rules["min_microvia_drill"] = 0.1
pro.setdefault("board", {}).setdefault("design_settings", {})["rules"] = rules
json.dump(pro, open(DST_PRO, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("HDI-Projektkopie erstellt: min_via 0,2 / drill 0,1")

board = pcbnew.LoadBoard(DST_PCB)
# ein SoC-Signalpad suchen (MAA_DATA0)
fp = board.FindFootprintByReference("U1")
target = None
for p in fp.Pads():
    if p.GetNetname() == "MAA_DATA0" and p.GetNumber() == "C24":
        target = p
        break
print("Zielpad:", target.GetNumber(), target.GetSizeX() / 1e6, "x", target.GetSizeY() / 1e6, "mm")
pos = target.GetPosition()

v = pcbnew.PCB_VIA(board)
v.SetPosition(pos)
v.SetWidth(int(0.3e6))
v.SetDrill(int(0.15e6))
v.SetViaType(pcbnew.VIATYPE_MICROVIA)
v.SetLayerPair(pcbnew.F_Cu, pcbnew.In1_Cu)
v.SetNet(board.FindNet("MAA_DATA0"))
board.Add(v)
pcbnew.SaveBoard(DST_PCB, board)
print("Via-in-Pad 0,3/0,15 im Pad C24 platziert")
