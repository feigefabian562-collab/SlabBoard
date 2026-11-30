# -*- coding: utf-8 -*-
"""HDI-Fanout-Test (Kopie): Via-in-Pad + In1-Escape fuer 8 DDR5-Signale.
Regeln im Testprojekt: annulus 0,09 / via 0,3 / drill 0,15.
"""
import pcbnew, os, json

ROOT = r"."
PCB = os.path.join(ROOT, "hdi_test", "SlabBoard_HDI.kicad_pcb")
PRO = os.path.join(ROOT, "hdi_test", "SlabBoard_HDI.kicad_pro")

# Regeln setzen
pro = json.load(open(PRO, encoding="utf-8"))
r = pro["board"]["design_settings"]["rules"]
r["min_via_annular_width"] = 0.09
r["min_via_diameter"] = 0.3
r["min_through_hole_diameter"] = 0.15
r["min_microvia_diameter"] = 0.3
r["min_microvia_drill"] = 0.15
json.dump(pro, open(PRO, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("Regeln: annulus 0,09 / via 0,3 / drill 0,15")

board = pcbnew.LoadBoard(PCB)
u1 = board.FindFootprintByReference("U1")
targets = {}
for p in u1.Pads():
    n = p.GetNetname()
    if n and n.startswith("MAA_DATA") and n not in targets:
        targets[n] = p
print("Zielpads:", len(targets), sorted(targets)[:8])

count = 0
for net, pad in targets.items():
    pos = pad.GetPosition()
    # Via-in-Pad (Mikro-Via F -> In1)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pos)
    v.SetWidth(int(0.3e6))
    v.SetDrill(int(0.15e6))
    v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.In1_Cu)
    v.SetNet(board.FindNet(net))
    board.Add(v)
    # In1-Escape: 1,5 mm nach unten
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pos)
    tr.SetEnd(pcbnew.VECTOR2I(pos.x, pos.y + int(1.5e6)))
    tr.SetWidth(int(0.1e6))
    tr.SetLayer(pcbnew.In1_Cu)
    tr.SetNet(board.FindNet(net))
    board.Add(tr)
    count += 1
print("Via-in-Pads + Escapes gesetzt:", count)
pcbnew.SaveBoard(PCB, board)
