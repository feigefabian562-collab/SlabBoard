# -*- coding: utf-8 -*-
"""Schwarze Loetstoppmaske + 4-Lagen-Stackup fuer das PWR-Board (1,55 mm)."""
import os

BOARD = r".\pwr\SlabPWR.kicad_pcb"
txt = open(BOARD, encoding="utf-8").read()

if "(stackup" in txt:
    print("Stackup schon vorhanden")
    raise SystemExit

STACKUP = '''    (stackup
      (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (color "#000000"))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (dielectric (type "Prepreg") (thickness 0.20) (material "IT-180A") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.035))
      (dielectric (type "Core") (thickness 0.99) (material "IT-180A") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.035))
      (dielectric (type "Prepreg") (thickness 0.20) (material "IT-180A") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (color "#000000"))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
'''

i = txt.index("(setup")
j = i + len("(setup")
k = j
while k < len(txt) and txt[k].isspace():
    k += 1
open(BOARD, "w", encoding="utf-8", newline="\n").write(txt[:k] + STACKUP + txt[k:])
print("4-Lagen-Stackup mit schwarzer Maske + ENIG eingefuegt")
