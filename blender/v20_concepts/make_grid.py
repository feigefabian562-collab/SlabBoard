# -*- coding: utf-8 -*-
import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = r".\out\v20_concepts"
CARDS = [
    ("Concept_A_Rear_Edge_Bar.png",         "A", "REAR-EDGE FLUSH BAR",          "Durchgängige 18-mm Satin-Rückkanten-Leiste · 82 % Deckel 100 % glatt · kürzeste USB4-Wege"),
    ("Concept_B_Invisible_Monolith.png",    "B", "INVISIBLE MONOLITH SEAM",      "0 Rahmen, 0 Linien · nur 0,25-mm Schattenfuge bei y = +22 mm · reiner Dieter-Rams-Monolith"),
    ("Concept_C_Sculpted_Rear_Step.png",    "C", "SCULPTED REAR-STEP SHOULDER",  "Echte Body-Formänderung · 2,6 mm tiefere CNC-Schulter hinten · formschlüssiges Stapeln"),
    ("Concept_D_Minimalist_Center_Jewel.png","D","MINIMALIST CENTER JEWEL",      "Kompakt mittig (68 × 18 mm) · 0 Sci-Fi-Flügel · Ton-in-Ton Titan + 3-mm Bronze-Mikroakzent"),
]

def load_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf"  if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

W, H = 2560, 1440
HEADER_H = 88
GAP = 14
CELL_W = (W - 3 * GAP) // 2
CELL_H = (H - HEADER_H - 3 * GAP) // 2

canvas = Image.new("RGB", (W, H), (14, 15, 19))
draw = ImageDraw.Draw(canvas)

f_title  = load_font(34, bold=True)
f_sub    = load_font(19, bold=False)
f_badge  = load_font(28, bold=True)
f_cname  = load_font(23, bold=True)
f_cdesc  = load_font(16, bold=False)
f_tag    = load_font(14, bold=True)

# Top title bar
draw.text((28, 18), "SLABBOARD V20 — CONNECTOR-DESIGN-STUDIE (A BIS D)", fill=(238, 240, 245), font=f_title)
draw.text((28, 57), "Jeweils vorn links: Geschlossen (Solo-Betrieb, 0 lose Teile, 0 Schrauben oben)   |   hinten rechts: Geöffnet (vergoldeter SlabLink SEARAY 80P + 48V mPOWER)", fill=(150, 156, 168), font=f_sub)

for idx, (fname, letter, title, desc) in enumerate(CARDS):
    col = idx % 2
    row = idx // 2
    x0 = GAP + col * (CELL_W + GAP)
    y0 = HEADER_H + GAP + row * (CELL_H + GAP)

    img = Image.open(os.path.join(OUT_DIR, fname)).convert("RGB")
    # Crop slightly vertically/horizontally to fill cell crisply
    img_r = img.resize((CELL_W, CELL_H), Image.Resampling.LANCZOS)
    canvas.paste(img_r, (x0, y0))

    # Subtle dark translucent bottom caption strip
    overlay = Image.new("RGBA", (CELL_W, 74), (10, 11, 14, 212))
    canvas.paste(Image.alpha_composite(canvas.crop((x0, y0 + CELL_H - 74, x0 + CELL_W, y0 + CELL_H)).convert("RGBA"), overlay).convert("RGB"), (x0, y0 + CELL_H - 74))

    # Subtle 1px dark-gunmetal border around cell
    draw.rectangle([x0, y0, x0 + CELL_W - 1, y0 + CELL_H - 1], outline=(48, 52, 62), width=2)

    # Letter badge (warm gold-amber accent)
    bx0, by0 = x0 + 18, y0 + CELL_H - 60
    draw.rounded_rectangle([bx0, by0, bx0 + 46, by0 + 46], radius=6, fill=(214, 166, 78))
    draw.text((bx0 + 14, by0 + 6), letter, fill=(14, 15, 19), font=f_badge)

    # Concept Title + description
    draw.text((bx0 + 62, by0 + 1), title, fill=(242, 244, 248), font=f_cname)
    draw.text((bx0 + 62, by0 + 29), desc, fill=(172, 178, 190), font=f_cdesc)

    # Subtle top-left & top-right micro labels
    draw.text((x0 + 18, y0 + 14), "SOLO (GESCHLOSSEN)", fill=(160, 166, 178), font=f_tag)
    draw.text((x0 + CELL_W - 185, y0 + 14), "GEÖFFNET (GOLD-LINK)", fill=(214, 166, 78), font=f_tag)

out_path = os.path.join(OUT_DIR, "Concept_Vergleich_Alle_4_A_bis_D.png")
canvas.save(out_path, "PNG", optimize=True)
print("Saved comparison board:", out_path)
