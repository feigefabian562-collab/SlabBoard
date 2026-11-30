# Titel, Höhenbeschriftung (Szene J) und Preistafel (Szene K) für das V11-Video: in 4K gezeichnet, als 2560 × 1440 gespeichert.
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]; LAB = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
os.makedirs(OUT, exist_ok=True)
W, H = 3840, 2160
FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD + n, s)
T1, T2, T3 = F("InterDisplay-SemiBold.otf", 118), F("InterDisplay-Regular.otf", 54), F("InterDisplay-Medium.otf", 44)
WHITE, GREY, ACC = (238, 240, 244, 255), (176, 180, 188, 255), (232, 196, 120, 255)
TITLES = {
    "A": ("Slab V11", "privat gebaut · Gehäuse MJF-gedruckt · Platinen schwarz"),
    "B": ("Slab", "206 × 125 × 22 mm · Ryzen 7 PRO 8700GE · 35 W bei gerechnet 83 °C"),
    "C": ("SlabPack", "15 Wh · ohne Werkzeug tauschen · im Slab, im Dock oder in beiden"),
    "D": ("Fail-Safe im Slab", "8 Superkondensatoren: ca. 12 s, um sauber herunterzufahren, auch ohne Akku"),
    "E": ("Kontakte versteckt", "Gummiplatte gibt 1,2 mm nach, erst dann berühren die Federstifte · Raster 2,2 mm"),
    "F": ("Dock und Slab Mini", "einlegen, aufsetzen, fertig · 240 W · Bild · USB"),
    "G": ("GPU-Dock", "Tesla V100 SXM2 · 3 × Noctua NF-A6x25 · 200 W bei gerechnet 71 °C"),
    "H": ("Slab Max", "V100 im Gehäuse · 4 × Noctua NF-A4x20 · 150 W bei gerechnet 76 °C"),
    "I": ("Slab Display", "27″ 4K · Slab hinten in vier Taschen · Akku im Monitor"),
    "J": ("Normal und Slim", "jedes Gerät in zwei Höhen"),
}
def shade(im, box, strength=170, blur=90):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rectangle(box, fill=strength); m = m.filter(ImageFilter.GaussianBlur(blur))
    dark = Image.new("RGBA", im.size, (6, 6, 8, 255)); dark.putalpha(m); return Image.alpha_composite(im, dark)
for k, (t, s) in TITLES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (0, H - 520, 2300, H), 150)
    d = ImageDraw.Draw(im); x, y = 170, H - 400
    d.line([(x, y - 34), (x + 120, y - 34)], fill=ACC, width=6)
    d.text((x, y), t, font=T1, fill=WHITE); d.text((x + 4, y + 160), s, font=T2, fill=GREY)
    im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, f"titel_{k}.png"))
# J: Höhen je Spalte (vorn normal, hinten Slim), stehende Kamera 1651–1800
HEIGHT = {"Slab": "22 / 18 mm", "Dock": "16 / 10 mm", "Mini": "32 / 25 mm", "Max": "70 / 64 mm", "GPU-Dock": "78 / 58 mm"}
if LAB.get("J"):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (0, int(H * 0.66), W, H), 120, 120); im = shade(im, (0, 0, 2000, 560), 120, 90); d = ImageDraw.Draw(im)
    pts = LAB["J"]; base = max(p["y"] for p in pts) * H + 80
    for p in pts:
        x = p["x"] * W
        w_ = d.textlength(p["tag"], font=T2); d.text((x - w_ / 2, base), p["tag"], font=T2, fill=WHITE)
        w_ = d.textlength(HEIGHT[p["tag"]], font=T3); d.text((x - w_ / 2, base + 78), HEIGHT[p["tag"]], font=T3, fill=ACC)
    d.line([(170, 186), (290, 186)], fill=ACC, width=6); d.text((170, 220), "Normal und Slim", font=T1, fill=WHITE)
    d.text((174, 380), "vorn normal · hinten Slim · Höhe normal / Slim · Slab Slim mit 25 W", font=T2, fill=GREY)
    im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, "titel_J.png"))
# K: Preistafel (Teilekosten Prototyp, Schätzung)
PRICES = [("Slab (64 GB, 2 TB)", "2.000–2.800 €"), ("Slab Slim", "2.050–2.900 €"), ("SlabPack 15 Wh / Slim 9 Wh", "45–90 €"), ("Dock / Dock Slim mit Netzteil", "330–630 €"),
          ("Slab Mini", "1.050–1.550 €"), ("GPU-Dock V100 16 GB", "600–1.000 €"), ("Slab Max", "2.350–3.350 €"), ("Slab Display 27″ 4K", "500–1.050 €")]
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (W - 1500, 0, W, H), 205, 110); d = ImageDraw.Draw(im)
x0, y = W - 1360, 300
d.line([(x0, y - 40), (x0 + 120, y - 40)], fill=ACC, width=6); d.text((x0, y), "Preise", font=T1, fill=WHITE)
d.text((x0 + 4, y + 150), "Privatbau: Teile und Fertigung, je 1 Stück, Schätzung, 21.11.2026", font=F("InterDisplay-Regular.otf", 40), fill=GREY)
y += 290
for name, price in PRICES:
    d.text((x0, y), name, font=T3, fill=WHITE); w_ = d.textlength(price, font=T3); d.text((W - 190 - w_, y), price, font=T3, fill=ACC); y += 86
y += 30; d.line([(x0, y), (W - 190, y)], fill=(90, 92, 98, 255), width=2); y += 40
d.text((x0, y), "Set: Slab, Dock, 2 SlabPacks, GPU-Dock, Display", font=T3, fill=WHITE); y += 70
d.text((x0, y), "ca. 3.500–5.700 €", font=F("InterDisplay-SemiBold.otf", 96), fill=ACC); y += 150
for ln in ("Zweiten Platinen-Durchlauf einplanen: +600–1.100 €.", "Gehäuse MJF-PA12, Platinen schwarz bei JLCPCB.", "V100 gebraucht; 32 GB ca. 350–800 € mehr."):
    d.text((x0, y), ln, font=F("InterDisplay-Regular.otf", 40), fill=GREY); y += 60
im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, "titel_K.png"))
# Schluss: Name
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
f_ = F("InterDisplay-SemiBold.otf", 260); w_ = d.textlength("SLAB", font=f_); d.text(((W - w_) / 2, H / 2 - 190), "SLAB", font=f_, fill=WHITE)
f2 = F("InterDisplay-Regular.otf", 60); s = "Slab · Slim · Mini · Max · Dock · GPU-Dock · Display"; w_ = d.textlength(s, font=f2); d.text(((W - w_) / 2, H / 2 + 120), s, font=f2, fill=GREY)
im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, "titel_ende.png"))
print("ok")
