# Titel, Leistungstafeln, Beschriftung der Explosionsansicht (D), Höhen (J), Preistafel (K), Platinen-Titel (P) und Schluss
# für das V12-Video: in 4K gezeichnet, als 2560 × 1440 gespeichert.
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]; LAB = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
os.makedirs(OUT, exist_ok=True)
W, H = 3840, 2160
FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD + n, s)
T1, T2, T3 = F("InterDisplay-SemiBold.otf", 118), F("InterDisplay-Regular.otf", 54), F("InterDisplay-Medium.otf", 44)
SMALL = F("InterDisplay-Regular.otf", 38)
WHITE, GREY, ACC = (240, 242, 246, 255), (190, 194, 202, 255), (232, 196, 120, 255)
def shade(im, box, strength=170, blur=90):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rectangle(box, fill=strength); m = m.filter(ImageFilter.GaussianBlur(blur))
    dark = Image.new("RGBA", im.size, (8, 8, 10, 255)); dark.putalpha(m); return Image.alpha_composite(im, dark)
def save(im, name): im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, name))
TITLES = {
    "A": ("Slab V12", "privat gebaut · Akku innen · Kontakte unsichtbar · volle Leistung"),
    "B": ("Slab", "206 × 125 × 22 mm · Ryzen 7 PRO 8700GE · 35 W dauerhaft, ca. 77 °C"),
    "C": ("Akku tauschen", "Deckel abnehmen (4 Magnete) · SlabPack raus, neuer rein · außen keine Mulde"),
    "D": ("Alles erreichbar", "Deckel, Kühler, SlabPack, Platine, Lüfter und Boden einzeln abnehmbar"),
    "E": ("Kontakte unsichtbar", "bündige Klappe in Gehäusefarbe · gibt 4,4 mm nach · erst dann die Federstifte"),
    "F": ("Dock und Slab Mini", "aufsetzen, fertig · die Klappen gehen mit · 240 W · Bild · USB4"),
    "G": ("GPU-Dock", "Tesla V100 · 300 W ohne Drosseln · 4 + 4 Noctua NF-A6x25 · dichter Luftkanal"),
    "H": ("Slab Max", "90 mm · V100 innen · 300 W ohne Drosseln · 5 + 5 Noctua NF-A4x20"),
    "I": ("Slab Display", "27″ 4K · Klappständer statt Fuß · Slab hinten angedockt · 2 SlabPacks innen"),
}
for k, (t, s) in TITLES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (0, H - 540, 2500, H), 165)
    d = ImageDraw.Draw(im); x, y = 170, H - 400
    d.line([(x, y - 34), (x + 120, y - 34)], fill=ACC, width=6)
    d.text((x, y), t, font=T1, fill=WHITE); d.text((x + 4, y + 160), s, font=T2, fill=GREY)
    save(im, f"titel_{k}.png")
# Leistungstafeln rechts oben
def card(key, head, rows, notes, y0=300):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (W - 1600, 0, W, H - 560), 195, 110); d = ImageDraw.Draw(im)
    x0, y = W - 1440, y0
    d.line([(x0, y - 34), (x0 + 120, y - 34)], fill=ACC, width=6); d.text((x0, y), head, font=F("InterDisplay-SemiBold.otf", 84), fill=WHITE); y += 140
    for a, b in rows:
        d.text((x0, y), a, font=T3, fill=WHITE); w_ = d.textlength(b, font=T3); d.text((W - 190 - w_, y), b, font=T3, fill=ACC); y += 78
    y += 24
    for ln in notes:
        d.text((x0, y), ln, font=SMALL, fill=GREY); y += 54
    save(im, f"titel_{key}2.png")
card("B", "Spiele, 1080p", [("Fortnite, niedrig", "ca. 110–130 FPS"), ("Counter-Strike 2, mittel", "ca. 100–120 FPS"), ("Cyberpunk 2077, niedrig", "ca. 35–41 FPS"),
     ("CPU bei 35 W, 25 / 30 °C Raum", "77 / 82 °C")],
     ["Radeon 780M im Chip, DDR5 im Zweikanal.", "Messwerte 8700G (65 W); mit 35 W bis 20 % weniger.", "Temperaturen gerechnet, nicht gemessen."])
card("C", "Fail-Safe im Slab", [("4 × 10 F Superkondensatoren", "4S, LTC3350"), ("Akku tauschen im Standby", "ca. 70 s"), ("Sauber herunterfahren, 10 W", "ca. 9 s"),
     ("SlabPack normal / Slim", "11 / 7 Wh")],
     ["Platz geprüft: Zellen 10 × 25 mm rechts neben dem Pack.", "Gerechnet wie V11 (Python und ngspice)."])
card("E", "Klappe im Schnitt", [("Fuge rundum", "0,3 mm"), ("Hub der Klappe", "4,4 mm"), ("Federstifte", "Mill-Max 0906, Raster 2,2 mm"), ("Kontakte je Leiste", "2 × 12 / 2 × 15")],
     ["Ohne Gerät: geschlossene Fläche in Gehäusefarbe, nur feine Fuge.", "Magnete im Fuß ziehen den Slab in die Taschen."])
card("G", "KI mit Tesla V100", [("32 GB: Qwen3.6 35B-A3B, Q4", "ca. 106 Token/s"), ("32 GB: Qwen3.6 27B, Q4", "ca. 34 Token/s"), ("16 GB: Qwen3 14B, Q4", "ca. 60 Token/s"),
     ("Chip bei 300 W, 30 °C Raum", "ca. 69 °C")], ["llama.cpp, 4K Kontext; 16-GB-Wert geschätzt.", "Temperatur gerechnet, nicht gemessen."])
card("H", "Slab Max", [("V100 bei 300 W, 30 °C Raum", "ca. 80 °C"), ("Reserve bis 83 °C", "ca. 319 W"), ("Max Slim 76 mm, 300 W", "ca. 83 °C"), ("Ryzen 8700GE", "35 W")],
     ["Kupferlamellen auf Vapor Chamber, Push-Pull,", "Dichtrahmen zwischen Lüftern und Lamellen. Gerechnet."])
card("J", "Slim gegen normal", [("Slab Slim", "35 W bis 25 °C Raum"), ("Slab Slim, CPU geköpft", "35 W bis 30 °C Raum"), ("GPU-Dock Slim", "300 W, ca. 79 °C"),
     ("Slab Max Slim (76 mm)", "300 W, ca. 83 °C"), ("Dock Slim", "gleich, weniger Anschlüsse")], ["Werte bei 30 °C Raum, wo nicht anders genannt.", "Gerechnet, nicht gemessen."], y0=620)
# D: Beschriftung der Explosionsansicht (Punkte aus Blender)
LABEL_D = {"deckel": ("Deckel", "4 Magnete, ohne Werkzeug ab"), "kuehler": ("Kupferlamellen", "dichter Kanal mit Schaumdichtung"),
           "vc": ("Vapor Chamber + 3 Heatpipes", "auf dem Ryzen 7 PRO 8700GE"), "pack": ("SlabPack 11 Wh", "von oben einlegen, Zuglasche"),
           "caps": ("Fail-Safe", "4 × 10 F Superkondensatoren"), "platine": ("Platine, schwarz", "AM5 · 2 × DDR5 · 2 × M.2"),
           "luefter": ("3 × Noctua NF-A4x10", "saugen unten an"), "boden": ("Boden", "Ansauggitter · Kontaktfüße")}
if LAB.get("D"):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (0, 0, 1000, H), 120, 120); im = shade(im, (W - 1000, 0, W, H), 120, 120)
    d = ImageDraw.Draw(im); fa, fb = F("InterDisplay-SemiBold.otf", 46), F("InterDisplay-Regular.otf", 36)
    pts = [dict(p, X=p["x"] * W, Y=p["y"] * H) for p in LAB["D"] if p["key"] in LABEL_D]
    for side in ("L", "R"):
        grp = sorted([p for p in pts if (p["X"] < W * 0.5) == (side == "L")], key=lambda p: p["Y"])
        ys = []; last = 0
        for p in grp:
            y_ = max(p["Y"] - 40, last + 125); ys.append(y_); last = y_
        y_max = (H - 700) if side == "L" else (H - 160)      # links unten steht der Szenentitel
        over = (ys[-1] + 110 - y_max) if ys else 0
        if over > 0: ys = [y_ - over for y_ in ys]
        for p, y_ in zip(grp, ys):
            a, b = LABEL_D[p["key"]]
            tw = max(d.textlength(a, font=fa), d.textlength(b, font=fb))
            if side == "L":
                tx = 140; lx = tx + tw + 30; ex = max(lx + 20, p["X"] - 120)      # waagerecht bis kurz vor den Punkt, dann schräg
            else:
                tx = W - 140 - tw; lx = tx - 30; ex = min(lx - 20, p["X"] + 120)
            d.line([(lx, y_ + 30), (ex, y_ + 30), (p["X"], p["Y"])], fill=(240, 242, 246, 210), width=3, joint="curve")
            d.ellipse([p["X"] - 9, p["Y"] - 9, p["X"] + 9, p["Y"] + 9], fill=ACC)
            d.text((tx, y_), a, font=fa, fill=WHITE); d.text((tx, y_ + 58), b, font=fb, fill=GREY)
    save(im, "titel_D2.png")
# J: Höhen je Spalte (vorn normal, hinten Slim)
HEIGHT = {"Slab": "22 / 18 mm", "Dock": "16 / 10 mm", "Mini": "32 / 25 mm", "Max": "90 / 76 mm", "GPU-Dock": "78 / 58 mm"}
if LAB.get("J"):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (0, int(H * 0.66), W, H), 130, 120); im = shade(im, (0, 0, 2000, 560), 130, 90); d = ImageDraw.Draw(im)
    pts = LAB["J"]; base = max(p["y"] for p in pts) * H + 80
    for p in pts:
        x = p["x"] * W
        w_ = d.textlength(p["tag"], font=T2); d.text((x - w_ / 2, base), p["tag"], font=T2, fill=WHITE)
        w_ = d.textlength(HEIGHT[p["tag"]], font=T3); d.text((x - w_ / 2, base + 78), HEIGHT[p["tag"]], font=T3, fill=ACC)
    d.line([(170, 186), (290, 186)], fill=ACC, width=6); d.text((170, 220), "Normal und Slim", font=T1, fill=WHITE)
    d.text((174, 380), "vorn normal · hinten Slim · Höhe normal / Slim", font=T2, fill=GREY)
    save(im, "titel_J.png")
# P: Platinen (Bilder aus KiCad)
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (0, H - 560, 3000, H), 175)
d = ImageDraw.Draw(im); x, y = 170, H - 420
d.line([(x, y - 34), (x + 120, y - 34)], fill=ACC, width=6); d.text((x, y), "Platinen in KiCad", font=T1, fill=WHITE)
d.text((x + 4, y + 160), "Hauptplatine 157 × 119 mm, 8 Lagen, schwarz · DRC 0 Fehler · Leiterbahnen noch offen (424)", font=T2, fill=GREY)
d.text((x + 4, y + 236), "SlabPack-Kontakt: bestellfertig, Gerber und Bohrdaten fertig", font=T2, fill=GREY)
save(im, "titel_P.png")
# K: Preistafel (Privatbau, Schätzung)
PRICES = [("Slab (64 GB, 2 TB)", "2.000–2.800 €"), ("Slab Slim", "2.150–3.050 €"), ("SlabPack 11 Wh / Slim 7 Wh", "40–80 €"), ("Dock / Dock Slim mit Netzteil", "330–630 €"),
          ("Slab Mini", "1.050–1.550 €"), ("GPU-Dock V100 16 GB", "750–1.250 €"), ("Slab Max", "2.550–3.650 €"), ("Slab Display 27″ 4K", "500–1.050 €")]
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im = shade(im, (W - 1540, 0, W, H), 215, 110); d = ImageDraw.Draw(im)
x0, y = W - 1380, 300
d.line([(x0, y - 40), (x0 + 120, y - 40)], fill=ACC, width=6); d.text((x0, y), "Preise", font=T1, fill=WHITE)
d.text((x0 + 4, y + 150), "Privatbau: Teile und Fertigung, je 1 Stück, Schätzung, 21.11.2026", font=F("InterDisplay-Regular.otf", 40), fill=GREY)
y += 290
for name, price in PRICES:
    d.text((x0, y), name, font=T3, fill=WHITE); w_ = d.textlength(price, font=T3); d.text((W - 190 - w_, y), price, font=T3, fill=ACC); y += 86
y += 30; d.line([(x0, y), (W - 190, y)], fill=(90, 92, 98, 255), width=2); y += 40
d.text((x0, y), "Set: Slab, Dock, 2 SlabPacks, GPU-Dock, Display", font=T3, fill=WHITE); y += 70
d.text((x0, y), "ca. 3.700–5.900 €", font=F("InterDisplay-SemiBold.otf", 96), fill=ACC); y += 150
for ln in ("Zweiten Platinen-Durchlauf einplanen: +600–1.100 €.", "Gehäuse MJF-PA12, Platinen schwarz bei JLCPCB.", "V100 gebraucht; 32 GB ca. 350–800 € mehr."):
    d.text((x0, y), ln, font=F("InterDisplay-Regular.otf", 40), fill=GREY); y += 60
save(im, "titel_K.png")
# Schluss
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
f_ = F("InterDisplay-SemiBold.otf", 260); w_ = d.textlength("SLAB", font=f_); d.text(((W - w_) / 2, H / 2 - 190), "SLAB", font=f_, fill=WHITE)
f2 = F("InterDisplay-Regular.otf", 60); s = "Slab · Slim · Mini · Max · Dock · GPU-Dock · Display"; w_ = d.textlength(s, font=f2); d.text(((W - w_) / 2, H / 2 + 120), s, font=f2, fill=GREY)
f3 = F("InterDisplay-Regular.otf", 42); s = "Video: 2560 × 1440 · 30 fps · Blender EEVEE · Werte gerechnet oder aus Tests, siehe Dokument"; w_ = d.textlength(s, font=f3); d.text(((W - w_) / 2, H - 200), s, font=f3, fill=GREY)
save(im, "titel_ende.png")
print("ok")
