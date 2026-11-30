# -*- coding: utf-8 -*-
"""K1/V8 – Platinen-Stackup mit SCHWARZER Loetstoppmaske anlegen (Test auf Kopie im Projektordner).

Quelle des Dateiformats: KiCad dev-docs (Board File Format, Stack Up Layer Settings):
  (stackup (layer "F.Mask" (type "Solder Mask") (color "#000000") (thickness 0.01) (material ...)) ...)
  Dielektrika: (layer dielectric N (type "core"|"prepreg") (thickness T) (material "FR4") (epsilon_r Er) (loss_tangent L))
"""
import subprocess, shutil, re

ROOT = r"."
SRC = ROOT + r"\SlabBoard.kicad_pcb"
TEST = ROOT + r"\SlabBoard_farbe_test.kicad_pcb"
CLI = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"

stackup = """		(stackup
			(layer "F.SilkS"
				(type "Legend")
				(color "#f4f4f4")
				(thickness 0.01)
				(material "Legend")
			)
			(layer "F.Mask"
				(type "Solder Mask")
				(color "#000000")
				(thickness 0.01)
				(material "Solder Mask")
			)
			(layer "F.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 1
				(type "prepreg")
				(thickness 0.10)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "In1.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 2
				(type "core")
				(thickness 0.17)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "In2.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 3
				(type "prepreg")
				(thickness 0.27)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "In3.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 4
				(type "core")
				(thickness 0.272)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "In4.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 5
				(type "prepreg")
				(thickness 0.27)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "In5.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 6
				(type "core")
				(thickness 0.17)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "In6.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer dielectric 7
				(type "prepreg")
				(thickness 0.10)
				(material "FR4")
				(epsilon_r 4.1)
				(loss_tangent 0.02)
			)
			(layer "B.Cu"
				(type "copper")
				(thickness 0.018)
				(material "copper")
			)
			(layer "B.Mask"
				(type "Solder Mask")
				(color "#000000")
				(thickness 0.01)
				(material "Solder Mask")
			)
			(layer "B.SilkS"
				(type "Legend")
				(color "#f4f4f4")
				(thickness 0.01)
				(material "Legend")
			)
			(copper_finish "ENIG")
		)
"""

txt = open(SRC, encoding="utf-8").read()
assert "(setup\n" in txt and "(stackup" not in txt
new = txt.replace("(setup\n", "(setup\n" + stackup, 1)
open(SRC, "w", encoding="utf-8", newline="\n").write(new)
print("Echte Platine geschrieben:", SRC, len(new), "Zeichen")
