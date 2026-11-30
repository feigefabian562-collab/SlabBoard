# Beschriftet die Übersichtsbilder (lineup_*.png) mit Namen, Maßen und Kerndaten und zeichnet den Höhenvergleich.
import json, sys, os
from PIL import Image, ImageDraw, ImageFont
SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
FD = "/usr/share/fonts/opentype/inter/"
def F(name, size): return ImageFont.truetype(FD + name, size)
F_T, F_ST = F("InterDisplay-SemiBold.otf", 64), F("InterDisplay-Regular.otf", 34)
F_N, F_D, F_S = F("InterDisplay-SemiBold.otf", 40), F("InterDisplay-Medium.otf", 28), F("InterDisplay-Regular.otf", 26)
WHITE, GREY, DIM, ACC = (236, 238, 242), (168, 172, 180), (120, 124, 132), (232, 196, 120)

TXT = {
    "S_Mini": ("Slab Mini", "128 × 125 × 32 mm", ["Ryzen 7 8840U · 28 W", "magnetisch obendrauf"]),
    "S_Slab": ("Slab", "206 × 125 × 22 mm", ["Ryzen 7 PRO 8700GE · 35 W", "mit oder ohne Akku (17 Wh)"]),
    "S_Dock": ("Slab im Dock", "Dock 246 × 166 × 12 mm", ["240 W · Bild · USB4", "ohne Kabel am Slab"]),
    "S_Max": ("Slab Max", "206 × 125 × 70 mm", ["V100 eingebaut · 16 / 32 GB", "250 W · 48-V-Netzteil"]),
    "S_GDock": ("GPU-Dock + Slab", "246 × 166 × 76 mm (+ Slab)", ["V100 außen · volle 300 W", "Netzteil eingebaut"]),
    "F_Mini": ("Mini Slim", "128 × 125 × 25 mm", ["8840U · 15–20 W", "leiser, etwas langsamer"]),
    "F_Slab": ("Slab Slim", "206 × 125 × 18 mm", ["8700GE · 28–35 W", "Akku nur 10 Wh möglich"]),
    "F_Dock": ("Dock Slim", "246 × 166 × 8 mm", ["240 W · nur USB-C", "kein HDMI, kein USB-A"]),
    "F_Max": ("Max Slim", "206 × 125 × 56 mm", ["V100 · 200 W", "ca. 85–90 % Leistung, laut"]),
    "F_GDock": ("GPU-Dock Slim", "246 × 166 × 58 mm (+ Slab)", ["V100 · 250 W", "ca. 95 % Leistung"]),
    "C_Slab_Akku": ("Slab mit Akku", "3 Zellen · 17 Wh", ["ca. 1 h Büro ohne Strom", "abheben: läuft weiter"]),
    "C_Slab_ohne": ("Slab ohne Akku", "Akkufach frei", ["mehr Luft, 48-V-Wandler", "abheben: Ruhezustand"]),
    "C_Max": ("Slab Max offen", "V100 unter Kupferkühler", ["3 × 40-mm-Lüfter", "Slab-Teil unten wie Slab"]),
    "C_GDock": ("GPU-Dock offen", "Tesla V100 SXM2 · HBM2", ["eigene Trägerplatine", "500 W · 3 × 60-mm-Lüfter"]),
}
HEAD = {
    "reihe_standard": ("Slab V9 · Reihe Standard", "Alle Geräte im selben Maßstab, gleiche Kamera wie die flache Reihe"),
    "reihe_flach": ("Slab V9 · Reihe flach", "Dieselben Geräte dünner gebaut: weniger Kühlung, weniger Anschlüsse"),
    "innen": ("Slab V9 · Innen", "Akku oder nicht, V100 im Slab oder im GPU-Dock"),
}
lp = os.path.join(SRC, "lineup_labels.json")
labels = json.load(open(lp)) if os.path.exists(lp) else {}

def center_text(d, x, y, s, font, fill):
    w = d.textlength(s, font=font); d.text((x - w / 2, y), s, font=font, fill=fill); return y + font.size * 1.25

for key, items in labels.items():
    im = Image.open(os.path.join(SRC, f"lineup_{key}.png")).convert("RGB")
    sx = im.width / 2560
    ys0 = [it["y"] for it in items]; base0 = max(ys0) + 55
    # Lesbarkeit: oben und unter den Geräten sanft abdunkeln (Verlauf), Mitte unverändert
    shade = Image.new("L", im.size, 0); sd = ImageDraw.Draw(shade)
    for y in range(im.height):
        top = max(0.0, 1 - y / (420 * sx)) * 0.62
        low = min(1.0, max(0.0, (y - (base0 - 120) * sx) / (160 * sx))) * 0.55
        sd.line([(0, y), (im.width, y)], fill=int(255 * max(top, low)))
    im = Image.composite(Image.new("RGB", im.size, (10, 10, 12)), im, shade)
    d = ImageDraw.Draw(im)
    t, st = HEAD[key]
    d.text((90 * sx, 70 * sx), t, font=F_T, fill=WHITE); d.text((92 * sx, 150 * sx), st, font=F_ST, fill=GREY)
    ys = [it["y"] for it in items]; base = max(ys) + 55
    for it in items:
        name, dims, lines = TXT[it["key"]]
        x = it["x"]; y = base
        d.line([(x - 40, y - 22), (x + 40, y - 22)], fill=ACC, width=3)
        y = center_text(d, x, y, name, F_N, WHITE); y = center_text(d, x, y + 4, dims, F_D, ACC)
        for ln in lines: y = center_text(d, x, y + 2, ln, F_S, GREY)
    bottom = min(im.height, int((base + 250) * sx)); im = im.crop((0, 0, im.width, bottom))
    im.save(os.path.join(DST, f"Slab_V9_{key}.png"), optimize=True)
    print("ok", key, im.size, round(base))

# Höhenvergleich (Vorderansicht, echter Maßstab, Füße 5 mm)
PX = 2.0
COLS = [("Slab Mini", 128, [(5, 32)], [(5, 25)], "32 / 25 mm"),
        ("Slab", 206, [(5, 22)], [(5, 18)], "22 / 18 mm"),
        ("Dock + Slab", 246, [(0, 12), (9.5, 22)], [(0, 8), (8.5, 18)], "31,5 / 26,5 mm gesamt"),
        ("Slab Max", 206, [(5, 70)], [(5, 56)], "70 / 56 mm"),
        ("GPU-Dock + Slab", 246, [(0, 76), (73.5, 22)], [(0, 58), (58.5, 18)], "95,5 / 76,5 mm gesamt")]
Wc, Hc = 2560, 720
im = Image.new("RGB", (Wc, Hc), (14, 15, 17)); d = ImageDraw.Draw(im)
d.text((90, 60), "Höhen im Vergleich", font=F_T, fill=WHITE)
d.text((92, 140), "Vorderansicht im echten Maßstab · grau = Standard · gelb umrandet = flach", font=F_ST, fill=GREY)
gap = 80; total = sum(c[1] for c in COLS) * PX + gap * (len(COLS) - 1); x0 = (Wc - total) / 2; floor = 560
d.line([(60, floor), (Wc - 60, floor)], fill=(60, 62, 68), width=2)
def body(x, w, z0, h, fill=None, outline=None, width=0):
    k = min(3.5, h / 4) * PX   # Fasen oben
    pts = [(x, floor - z0 * PX), (x + w, floor - z0 * PX), (x + w, floor - (z0 + h) * PX + k), (x + w - k, floor - (z0 + h) * PX),
           (x + k, floor - (z0 + h) * PX), (x, floor - (z0 + h) * PX + k)]
    d.polygon(pts, fill=fill, outline=outline, width=width)
for name, wmm, std, slim, txt in COLS:
    w = wmm * PX
    for i, (z0, h) in enumerate(std):
        wi = w if (i == 0 or wmm == 206 or wmm == 128) else 206 * PX
        xi = x0 + (w - wi) / 2
        if z0 > 0 and len(std) == 1: d.rectangle([xi + 8, floor - z0 * PX, xi + 36, floor], fill=(40, 41, 45)); d.rectangle([xi + wi - 36, floor - z0 * PX, xi + wi - 8, floor], fill=(40, 41, 45))
        body(xi, wi, z0, h, fill=(58, 60, 66) if i == 0 else (78, 80, 88))
    for i, (z0, h) in enumerate(slim):
        wi = w if (i == 0 or wmm == 206 or wmm == 128) else 206 * PX
        xi = x0 + (w - wi) / 2
        body(xi, wi, z0, h, outline=ACC, width=3)
    top = max(z0 + h for z0, h in std)
    center_text(d, x0 + w / 2, floor - top * PX - 70, txt, F_D, ACC)
    center_text(d, x0 + w / 2, floor + 30, name, F_N, WHITE)
    x0 += w + gap
im.save(os.path.join(DST, "Slab_V9_hoehen.png"), optimize=True); print("ok hoehen")
