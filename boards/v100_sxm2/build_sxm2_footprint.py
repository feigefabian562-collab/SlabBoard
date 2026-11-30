# SlabBoard V19 – Exakte reale NVIDIA Tesla V100 SXM2 Footprints (Amphenol GS-20-033 + bbenchoff/SXM2toPCIe)
# 1) Slab_Amphenol_74221_101LF_400P: 10x40 = 400-Pin BGA (1,27 mm Pitch, Padfeld 49,53 x 11,43 mm,
#    REALES Amphenol GS-20-033 Gehaeuse 56,80 x 17,34 mm!)
# 2) Slab_SXM2_Standoff_4p4mm: Ø 4,40 mm PTH Bohrung / Ø 7,40 mm GND-Pad (fuer alle 8x SXM2-Standoffs)
# 3) Slab_SXM2_GuidePin_4p25mm: Ø 4,25 mm NPTH runde Alignment-Bohrung
# 4) Slab_SXM2_GuideSlot_4p20x6p78mm: 6,78 x 4,20 mm NPTH Langloch-Alignment-Bohrung (180°-Verpolschutz)
import os

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sxm2.pretty")
os.makedirs(DIR, exist_ok=True)


def write_meg_array():
    name = "Slab_Amphenol_74221_101LF_400P"
    rows = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K"]  # 10 Reihen (JEDEC: kein I)
    cols = 40
    pitch = 1.27

    lines = [
        f'(footprint "{name}"',
        '\t(version 20240108)',
        '\t(generator "slab_v19_sxm2")',
        '\t(generator_version "2.0")',
        '\t(layer "F.Cu")',
        '\t(descr "Amphenol ICC MEG-Array 400-Pin Receptacle (10x40, 1.27mm BGA pitch, 4mm stack, GS-20-033 Housing 56.80x17.34mm), MPN 74221-101LF, fuer NVIDIA Tesla V100 SXM2 Carrier-Board.")',
        '\t(tags "SXM2 V100 Amphenol MEG-Array 74221-101LF 400-pin BGA 1.27mm GS-20-033")',
        '\t(property "Reference" "REF**"',
        '\t\t(at 0 -9.8 0)',
        '\t\t(layer "F.SilkS")',
        '\t\t(effects (font (size 1 1) (thickness 0.15)))',
        '\t)',
        '\t(property "Value" "Amphenol_74221-101LF"',
        '\t\t(at 0 9.8 0)',
        '\t\t(layer "F.Fab")',
        '\t\t(effects (font (size 0.9 0.9) (thickness 0.15)))',
        '\t)',
        '\t(property "MPN" "74221-101LF" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))',
        '\t(property "Manufacturer" "Amphenol ICC" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))',
        '\t(attr smd)',
    ]

    x0 = -(cols - 1) * pitch / 2.0  # -24.765 .. +24.765 (49.530 mm)
    y0 = -(len(rows) - 1) * pitch / 2.0  # -5.715 .. +5.715 (11.430 mm)

    for ri, rname in enumerate(rows):
        py = y0 + ri * pitch
        for ci in range(1, cols + 1):
            px = x0 + (ci - 1) * pitch
            lines.append(
                f'\t(pad "{rname}{ci}" smd circle (at {px:.3f} {py:.3f}) (size 0.65 0.65) '
                f'(layers "F.Cu" "F.Mask" "F.Paste"))'
            )

    # EXAKTES Amphenol GS-20-033 Gehaeusemass: 56.80 x 17.34 mm (-28.40..+28.40 x -8.67..+8.67)
    lines.append('\t(fp_rect (start -28.40 -8.67) (end 28.40 8.67) (stroke (width 0.12) (type solid)) (fill no) (layer "F.Fab"))')
    lines.append('\t(fp_rect (start -28.50 -8.77) (end 28.50 8.77) (stroke (width 0.15) (type solid)) (fill no) (layer "F.SilkS"))')
    lines.append('\t(fp_circle (center -27.40 -7.67) (end -27.00 -7.67) (stroke (width 0.18) (type solid)) (fill yes) (layer "F.SilkS"))')
    lines.append('\t(fp_rect (start -28.75 -9.02) (end 28.75 9.02) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))')
    lines.append(')')

    out = os.path.join(DIR, name + ".kicad_mod")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("SXM2-Footprint geschrieben:", out)


def write_standoff():
    name = "Slab_SXM2_Standoff_4p4mm"
    lines = [
        f'(footprint "{name}"',
        '\t(version 20240108)',
        '\t(generator "slab_v19_sxm2")',
        '\t(generator_version "2.0")',
        '\t(layer "F.Cu")',
        '\t(descr "NVIDIA Tesla V100 SXM2 Standoff/Heatsink Mounting Hole: 4.40mm PTH Drill, 7.40mm GND Pad (bbenchoff/SXM2toPCIe)")',
        '\t(tags "SXM2 V100 Standoff Heatsink 4.4mm 7.4mm")',
        '\t(property "Reference" "REF**" (at 0 -4.8 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '\t(property "Value" "SXM2_4.4mm" (at 0 4.8 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '\t(attr through_hole exclude_from_pos_files exclude_from_bom)',
        '\t(pad "1" thru_hole circle (at 0 0) (size 7.40 7.40) (drill 4.40) (layers "*.Cu" "*.Mask"))',
        '\t(fp_circle (center 0 0) (end 3.85 0) (stroke (width 0.12) (type solid)) (fill no) (layer "F.Fab"))',
        '\t(fp_circle (center 0 0) (end 3.95 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
        ')',
    ]
    out = os.path.join(DIR, name + ".kicad_mod")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("SXM2-Standoff geschrieben:", out)


def write_guide_pin():
    name = "Slab_SXM2_GuidePin_4p25mm"
    lines = [
        f'(footprint "{name}"',
        '\t(version 20240108)',
        '\t(generator "slab_v19_sxm2")',
        '\t(generator_version "2.0")',
        '\t(layer "F.Cu")',
        '\t(descr "NVIDIA Tesla V100 SXM2 Alignment Guide Pin Hole: 4.25mm NPTH (bbenchoff/SXM2toPCIe)")',
        '\t(tags "SXM2 V100 Alignment Guide Pin 4.25mm NPTH")',
        '\t(property "Reference" "REF**" (at 0 -3.4 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '\t(property "Value" "SXM2_GUIDE_4.25" (at 0 3.4 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '\t(attr through_hole exclude_from_pos_files exclude_from_bom)',
        '\t(pad "" np_thru_hole circle (at 0 0) (size 4.25 4.25) (drill 4.25) (layers "*.Cu" "*.Mask"))',
        '\t(fp_circle (center 0 0) (end 2.35 0) (stroke (width 0.12) (type solid)) (fill no) (layer "F.SilkS"))',
        '\t(fp_circle (center 0 0) (end 2.45 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
        ')',
    ]
    out = os.path.join(DIR, name + ".kicad_mod")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("SXM2-GuidePin geschrieben:", out)


def write_guide_slot():
    name = "Slab_SXM2_GuideSlot_4p20x6p78mm"
    lines = [
        f'(footprint "{name}"',
        '\t(version 20240108)',
        '\t(generator "slab_v19_sxm2")',
        '\t(generator_version "2.0")',
        '\t(layer "F.Cu")',
        '\t(descr "NVIDIA Tesla V100 SXM2 Alignment Guide Slot: 6.78 x 4.20mm NPTH Oval Slot (bbenchoff/SXM2toPCIe)")',
        '\t(tags "SXM2 V100 Alignment Guide Slot 4.20x6.78mm NPTH")',
        '\t(property "Reference" "REF**" (at 0 -3.4 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '\t(property "Value" "SXM2_SLOT_4.2x6.78" (at 0 3.4 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '\t(attr through_hole exclude_from_pos_files exclude_from_bom)',
        '\t(pad "" np_thru_hole oval (at 0 0) (size 6.78 4.20) (drill oval 6.78 4.20) (layers "*.Cu" "*.Mask"))',
        '\t(fp_rect (start -3.55 -2.25) (end 3.55 2.25) (stroke (width 0.12) (type solid)) (fill no) (layer "F.SilkS"))',
        '\t(fp_rect (start -3.65 -2.35) (end 3.65 2.35) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
        ')',
    ]
    out = os.path.join(DIR, name + ".kicad_mod")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("SXM2-GuideSlot geschrieben:", out)


if __name__ == "__main__":
    write_meg_array()
    write_standoff()
    write_guide_pin()
    write_guide_slot()
