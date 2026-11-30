# -*- coding: utf-8 -*-
"""K2 – Slab_OCuLink_4i_Amphenol_G14A421211112HR aus dem Antmicro-Block bauen.

Quelle der Geometrie: Antmicro m2-oculink-adapter (Apache-2.0),
https://github.com/antmicro/m2-oculink-adapter – Footprint "Amphenol_G14A421211112HR".
Abgleich mit der Amphenol-Zeichnung G14A421X11X1XHR (research/parts.md):
  - 42 Signalkontakte, 0,50 mm Raster, 2 Reihen im Abstand 2,19 mm (Zeichnung: 2.19+-0.08) [V]
  - 2 NPTH-Loecher bei x = -5,42 / +5,95, y = -1,395 (Zeichnung: 5.42+-0.10 / 5.95+-0.10) [V]
  - 4 Schirm-/Halte-Pads bei x = +-6,91 (Zeichnung: 6.91) [V]
  - OCR-Hinweis der Zeichnung "42-0.31": Antmicro nutzt Pad-Breite 0,28 mm; vor Produktion
    gegen das Originaldatenblatt pruefen (in STATUS.md vermerkt). [T]
Laeuft mit KiCads python.exe aus dem Projektordner.
"""
import re, os

SRC = os.path.join(os.path.dirname(__file__), "..", "..", "data", "ref", "antmicro_g14a.fp")
DST = os.path.join(os.path.dirname(__file__), "..", "..", "lib", "Slab.pretty",
                   "Slab_OCuLink_4i_Amphenol_G14A421211112HR.kicad_mod")

txt = open(SRC, encoding="utf-8").read()

# 1) Einzelne Zeilen entfernen: net / pinfunction / pintype / uuid / locked / root-at
lines = txt.splitlines()
keep = []
skip_next_model = False
in_second_model = False
model_depth = 0
for ln in lines:
    s = ln.strip()
    if s.startswith("(net ") or s.startswith("(pinfunction ") or s.startswith("(pintype ") \
       or s.startswith("(uuid ") or s == "(locked yes)" or s.startswith("(at 146.017"):
        continue
    # zweites Modell ("data/ref/") entfernen
    if '(model "data/ref/' in ln:
        in_second_model = True
        model_depth = 1
        continue
    if in_second_model:
        model_depth += ln.count("(") - ln.count(")")
        if model_depth <= 0:
            in_second_model = False
        continue
    keep.append(ln)
out = "\n".join(keep) + "\n"

# 2) Kopfzeile + Version/Generator einsetzen
out = out.replace('(footprint "antmicro-footprints:Amphenol_G14A421211112HR"',
                  '(footprint "Slab_OCuLink_4i_Amphenol_G14A421211112HR"\n'
                  '\t(version 20240108)\n'
                  '\t(generator "slab_gen")\n'
                  '\t(generator_version "0.3")', 1)

# 3) Reference auf REF** setzen + Schrift auf 0,8 (Regel min. 0,8 in Platinenkonfiguration)
out = re.sub(r'\(property "Reference" "J2"', '(property "Reference" "REF**"', out, count=1)
out = re.sub(r'\(property "Reference" "REF\*\*"\s*\(at 4\.592959 0\.202096 0\)\s*\(unlocked yes\)\s*\(layer "F\.SilkS"\)\s*\(effects\s*\(font\s*\(size 0\.7 0\.7\)',
             '(property "Reference" "REF**"\n\t\t\t(at 4.592959 0.202096 0)\n\t\t\t(unlocked yes)\n\t\t\t(layer "F.SilkS")\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 0.8 0.8)', out, count=1, flags=re.S)

# 4) erstes Modell (ANT3DMDL) durch Slab-Platzhalter ersetzen
out = re.sub(r'\(model "\$\{ANT3DMDL\}/g14a421x11x1xhr\.step"(.*?)\(rotate\s*\(xyz -90 0 0\)\s*\)\s*\)',
             '(model "${KIPRJMOD}/lib/3d/Slab_OCuLink_4i_PH.wrl"\n\t\t(offset\n\t\t\t(xyz 0 -0.385 2.15)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz -90 0 0)\n\t\t)\n\t)',
             out, count=1, flags=re.S)

# 5) Beschreibung ergaenzen
out = out.replace('(layer "F.Cu")',
                  '(layer "F.Cu")\n'
                  '\t(descr "OCuLink 4i Buchse, R/A SMT, 42 Kontakte, 0,50 mm Raster, Amphenol G14A421211112HR. '
                  'Geometrie: Antmicro m2-oculink-adapter (Apache-2.0), abgeglichen mit Amphenol-Zeichnung G14A421X11X1XHR '
                  '(Reihenabstand 2,19 mm, NPTH x=-5,42/+5,95, Schirm-Pads x=+-6,91). Pad-Breite 0,28 mm vor Produktion gegen '
                  'Zeichnungswert 0,31 mm pruefen [T].")\n'
                  '\t(tags "Slab OCuLink PCIe SFF-8611 0.5mm Amphenol")', 1)

os.makedirs(os.path.dirname(DST), exist_ok=True)
open(DST, "w", encoding="utf-8").write(out)
print("geschrieben:", DST, len(out), "Zeichen")

# Kurzpruefung: Pads zaehlen
pads = re.findall(r'\(pad "', out)
print("Pads:", len(pads))
