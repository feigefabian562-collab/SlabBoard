# SlabBoard v100 – PCIe-x16-Sockel-Footprint erzeugen
# Quelle der Geometrie: Antmicro "oculink-pcie-adapter" (Apache-2.0), AMPHENOL_10146070-113Y0LF
# (https://github.com/antmicro/oculink-pcie-adapter) – Pad-Positionen unveraendert uebernommen,
# entspricht Amphenol 10146070-113Y0LF (PCIe Gen4/5-kompatibler vertikaler x16-Card-Edge-Steckverbinder,
# 164 Kontakte, 1,00 mm Raster, SMT-Pins). Pin-Namen A1..A82 / B1..B82 nach PCIe-CEM.
# Nur neue Datei in lib/Slab.pretty – keine bestehenden Dateien anfassen.
import os

SB = r"."
DEST = os.path.join(SB, "lib", "Slab.pretty")
os.makedirs(DEST, exist_ok=True)

NAME = "Slab_PCIe_x16_Amphenol_10146070"

# A-Reihe: A1..A11 bei x=-41.5..-31.5 (1,0-mm-Raster), dann Key-Aussparung (2 mm zusaetzlich),
# A12..A82 bei x=-28.5..+41.5. B-Reihe identisch. Reihen: A bei y=-4.1, B bei y=+3.1.
def ax(i):  # i = 1..82
    return -41.5 + (i - 1) + (2.0 if i >= 12 else 0.0)

lines = []
lines.append('(footprint "Slab_PCIe_x16_Amphenol_10146070"')
lines.append('\t(version 20240108)')
lines.append('\t(generator "slab_v100_gen")')
lines.append('\t(generator_version "1.0")')
lines.append('\t(layer "F.Cu")')
lines.append('\t(descr "PCIe x16 Steckplatz, vertikal, SMT, 164 Kontakte, 1,00 mm Raster, Amphenol 10146070-113Y0LF. '
             'Geometrie: Antmicro oculink-pcie-adapter (Apache-2.0). Pin A1 = Bracket-Ende, Key zwischen Pin 11/12. '
             'Karte wird von der +Y-Seite eingesteckt (Turm zeigt nach +Y).")')
lines.append('\t(tags "Slab PCIe PCIExpress x16 slot Amphenol 10146070")')
lines.append('\t(property "Reference" "REF**"')
lines.append('\t\t(at 0 -6.2 0)')
lines.append('\t\t(layer "F.SilkS")')
lines.append('\t\t(effects (font (size 1 1) (thickness 0.15)) (justify left bottom))')
lines.append('\t)')
lines.append('\t(property "Value" "PCIe_x16_10146070-113Y0LF"')
lines.append('\t\t(at 0 6.2 0)')
lines.append('\t\t(layer "F.Fab")')
lines.append('\t\t(effects (font (size 0.8 0.8) (thickness 0.15)) (justify left bottom))')
lines.append('\t)')
lines.append('\t(property "Datasheet" "https://www.farnell.com/datasheets/3212936.pdf"')
lines.append('\t\t(at 0 0 0) (layer "F.Fab") (hide yes)')
lines.append('\t\t(effects (font (size 1.27 1.27) (thickness 0.15)))')
lines.append('\t)')
lines.append('\t(property "MPN" "10146070-113Y0LF"')
lines.append('\t\t(at 0 0 0) (layer "F.Fab") (hide yes)')
lines.append('\t\t(effects (font (size 1 1) (thickness 0.15)))')
lines.append('\t)')
lines.append('\t(property "Manufacturer" "Amphenol"')
lines.append('\t\t(at 0 0 0) (layer "F.Fab") (hide yes)')
lines.append('\t\t(effects (font (size 1 1) (thickness 0.15)))')
lines.append('\t)')
lines.append('\t(property "Author" "Antmicro (Apache-2.0), Slab-Adaption"')
lines.append('\t\t(at 0 0 0) (layer "F.Fab") (hide yes)')
lines.append('\t\t(effects (font (size 1 1) (thickness 0.15)))')
lines.append('\t)')
lines.append('\t(property "License" "Apache-2.0"')
lines.append('\t\t(at 0 0 0) (layer "F.Fab") (hide yes)')
lines.append('\t\t(effects (font (size 1 1) (thickness 0.15)))')
lines.append('\t)')
lines.append('\t(attr smd)')

for i in range(1, 83):
    lines.append(f'\t(pad "A{i}" smd rect (at {ax(i):.3f} -4.1) (size 0.53 2) (layers "F.Cu" "F.Mask" "F.Paste"))')
for i in range(1, 83):
    lines.append(f'\t(pad "B{i}" smd rect (at {ax(i):.3f} 3.1) (size 0.53 2) (layers "F.Cu" "F.Mask" "F.Paste"))')
lines.append('\t(pad "S1" smd rect (at -44.5 -0.5) (size 3 5) (layers "F.Cu" "F.Mask"))')
lines.append('\t(pad "S2" smd rect (at 44.6 -0.5005) (size 3 5) (layers "F.Cu" "F.Mask"))')
lines.append('\t(pad "" np_thru_hole circle (at -29.851 -0.5) (size 1.25 1.25) (drill 1.25) (layers "*.Cu" "*.Mask"))')
lines.append('\t(pad "" np_thru_hole circle (at 43.298 -0.5) (size 1.25 1.25) (drill 1.25) (layers "*.Cu" "*.Mask"))')

# Courtyard + Fab (kein Silkscreen-Rechteck ueber den Pads: vermeidet silk_over_copper)
lines.append('\t(fp_rect (start -46.4 -5.2) (end 46.6 5.2) (stroke (width 0.05) (type default)) (fill no) (layer "F.CrtYd"))')
lines.append('\t(fp_line (start 44.648 -4.202) (end 44.648 4.599) (stroke (width 0.15) (type default)) (layer "F.Fab"))')
lines.append('\t(fp_line (start -43.15 -4.15) (end 44.648 -4.202) (stroke (width 0.15) (type default)) (layer "F.Fab"))')
lines.append('\t(fp_line (start -43.15 -4.15) (end -44.35 -3) (stroke (width 0.15) (type default)) (layer "F.Fab"))')
lines.append('\t(fp_line (start 44.648 4.599) (end -44.351 4.599) (stroke (width 0.15) (type default)) (layer "F.Fab"))')
lines.append('\t(fp_line (start -44.351 4.599) (end -44.35 -3) (stroke (width 0.15) (type default)) (layer "F.Fab"))')
lines.append('\t(fp_line (start 1.5 -4.202) (end -0.5 -4.202) (stroke (width 0.15) (type default)) (layer "F.Fab"))')  # Pin-1-Markierung
lines.append(')')

out = os.path.join(DEST, NAME + ".kicad_mod")
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("geschrieben:", out)
