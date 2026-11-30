# -*- coding: utf-8 -*-
"""K2 – Slab_DDR5_SODIMM_262_Amphenol_10157422 erzeugen.

Quelle: Amphenol-Zeichnung 10157422 (DDR5 SODIMM R/A 262PIN 0.50mm PITCH, Rev. A,
Released 15.04.2024, "RECOMMEND PCB LAYOUT"). Als Bild gerendert und per OCR gelesen:
  [V] 262 Kontakte, 2 Reihen x 131, Raster 0,50 mm
  [V] Pad 0,30 +-0,03 breit x 1,50 +-0,03 lang ("262X 0.30+-0.03" / "262X 1.50+-0.03")
  [V] Gehaeuselaenge 67,60 mm, Padfeld ca. 65,20 REF (130 x 0,50 + 0,20)
  [T] Reihenabstand 2,55 mm (Zeichnung S.3 "1,275" je Reihe von der Mittelachse, S.2 "2,55" = 2x) – vor Produktion pruefen
  [U] Hold-down-Pads (2X 3,50+-0,10 / 7X 4,60+0,10) und ihre Positionen
  [U] Absolute Lage der Padreihen zur Gehaeusefront (geschaetzt, s. Grafik)
  [U] Pin-1-Lage relativ zum Key (Key laut Zeichnung 2,00 breit, Zentrum 33,50 von Mitte)
Nur mit diesen Zeichnungswerten gebaut; alle offenen Punkte stehen in research/risk.md bzw. STATUS.md.
"""
import os

DST_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "lib", "Slab.pretty")

def pad(num, x, y, back=False):
    layers = '"B.Cu" "B.Mask" "B.Paste"' if back else '"F.Cu" "F.Mask" "F.Paste"'
    return ('\t(pad "%d" smd roundrect (at %.3f %.3f) (size 0.3 1.5)\n'
            '\t\t(layers %s)\n'
            '\t\t(roundrect_rratio 0.25)\n'
            '\t)\n') % (num, x, y, layers)

def rect(start, end, layer, stroke="0.1", stype="solid", fill="none"):
    return ('\t(fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width %s) (type %s)) (fill %s) (layer "%s"))\n'
            % (start[0], start[1], end[0], end[1], stroke, stype, fill, layer))

def build(back=False):
    """back=True: B-Seiten-Variante (gespiegelt in Y, Pads/Grafik auf B-Lagen)."""
    side = "B" if back else "F"
    y_mul = -1.0 if back else 1.0
    rot = 180 if back else 0
    just = " (justify mirror)" if back else ""
    L = []
    name = "Slab_DDR5_SODIMM_262_Amphenol_10157422" + ("_B" if back else "")
    L.append('(footprint "%s"\n' % name)
    L.append('\t(version 20240108)\n')
    L.append('\t(generator "slab_gen")\n')
    L.append('\t(generator_version "0.3")\n')
    L.append('\t(layer "%s.Cu")\n' % side)
    L.append('\t(descr "DDR5 SO-DIMM Sockel 262 Pins, R/A SMT, 0,50 mm Raster, 4,00 mm Bauhoehe, '
             'Amphenol 10157422-002RHLF (RVS)%s. Pads 0,30 x 1,50 mm nach Amphenol-Zeichnung 10157422 Rev. A '
             '(OCR, 08.11.2026). Reihenabstand 2,55 mm [T] (Zeichnung: je 1,275 von der Mittelachse, 2 x 1,275 = 2,55), '
             'Hold-down-Pads und Pad-Lage zur Gehaeusefront [U] – vor Produktion mit Originalzeichnung/echtem Teil pruefen. '
             'Pinbelegung: research/ddr5_sodimm_map.csv")\n'
             % (" (B-Seiten-Variante)" if back else ""))
    L.append('\t(tags "Slab DDR5 SO-DIMM 262 0.5mm Amphenol 10157422 RVS Sockel")\n')
    L.append('\t(property "Reference" "REF**" (at 0 %.1f %d) (layer "%s.SilkS")\n'
             '\t\t(effects (font (size 1 1) (thickness 0.15))%s))\n'
             % (y_mul * -37.0, rot, side, just))
    L.append('\t(property "Value" "DDR5 SO-DIMM 262 RVS 4.0mm" (at 0 %.1f %d) (layer "%s.Fab")\n'
             '\t\t(effects (font (size 1 1) (thickness 0.15))%s))\n'
             % (y_mul * 8.2, rot, side, just))
    L.append('\t(attr smd)\n')

    # --- Pads: Reihe 1 = Pin 1..131 (vorn, y=1.9), Reihe 2 = Pin 132..262 (y=4.45), Abstand 2,55 ---
    for i in range(131):
        x = -32.5 + i * 0.5
        L.append(pad(i + 1, x, y_mul * 1.9, back))
    for i in range(131):
        x = -32.5 + i * 0.5
        L.append(pad(132 + i, x, y_mul * 4.45, back))

    # --- Grafik (bei back in Y gespiegelt) ---
    def m(p):
        return (p[0], y_mul * p[1])
    def mrect(a, b):
        a, b = m(a), m(b)
        if a[1] > b[1]:
            a, b = (a[0], b[1]), (b[0], a[1])
        return a, b

    L.append('\t(fp_text user "DDR5 SO-DIMM 262 – Amphenol 10157422 (RVS)" (at 0 0 %d) (layer "%s.Fab")\n'
             '\t\t(effects (font (size 0.9 0.9) (thickness 0.12))%s))\n' % (rot, side, just))
    L.append('\t(fp_text user "0,50 Raster | Pad 0,30x1,50 | Reihen 2,55 [T]" (at 0 %.1f %d) (layer "%s.Fab")\n'
             '\t\t(effects (font (size 0.8 0.8) (thickness 0.1))%s))\n' % (y_mul * -1.9, rot, side, just))
    a, b = mrect((-33.8, -0.6), (33.8, 5.6))
    L.append(rect(a, b, "%s.Fab" % side))
    L.append(rect(a, b, "%s.SilkS" % side, stroke="0.12"))
    a, b = mrect((-34.8, -31.0), (34.8, -0.4))
    L.append(rect(a, b, "%s.Fab" % side, stroke="0.1", stype="dash"))
    a, b = mrect((-39.4, -1.0), (-33.8, 6.0))
    L.append(rect(a, b, "%s.Fab" % side, stroke="0.1", stype="dash"))
    a, b = mrect((33.8, -1.0), (39.4, 6.0))
    L.append(rect(a, b, "%s.Fab" % side, stroke="0.1", stype="dash"))
    a, b = mrect((32.5, -0.6), (34.5, 0.9))
    L.append(rect(a, b, "%s.Fab" % side, stroke="0.1"))
    # Courtyard NUR fuer Sockelkoerper + Latch (Modulbereich ist kein Gehaeuseteil)
    a, b = mrect((-39.9, -1.0), (39.9, 6.1))
    L.append(rect(a, b, "%s.CrtYd" % side, stroke="0.05"))
    L.append('\t(model "${KIPRJMOD}/lib/3d/Slab_SODIMM_DDR5_262_PH.wrl"\n'
             '\t\t(offset (xyz 0 0 0))\n'
             '\t\t(scale (xyz 1 1 1))\n'
             '\t\t(rotate (xyz 0 0 0))\n'
             '\t)\n')
    L.append(')\n')
    return name, "".join(L)

for back in (False, True):
    name, out = build(back)
    dst = os.path.join(DST_DIR, name + ".kicad_mod")
    open(dst, "w", encoding="utf-8").write(out)
    print("geschrieben:", dst, "| Pads:", out.count('(pad "'))
