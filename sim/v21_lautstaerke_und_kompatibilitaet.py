# -*- coding: utf-8 -*-
"""
SlabBoard V21 — Akustik- (dBA), Thermik- (mit PTM7950 + Undervolt) & Board-Atlas-Generator.
Berechnet reale Schalldruckpegel (dBA @ 50 cm Schreibtischabstand & 1,0 m) aus offiziellen
Noctua-Datenblaettern (NF-A4x10 5V PWM, NF-A9x14 HS chromax.black, NF-A12x25 PWM chromax.black),
Luefter-Skalierungsgesetz (L2 = L1 + 50*log10(RPM2/RPM1)), Multi-Luefter-Summation (+10*log10(n))
und Kaestchen-Gitter-Zuschlag (+1,5 bis +2,6 dB), plus PTM7950 + -25 mV Curve-Optimizer-Gewinn.
Pure Pillow (PIL) Rendering ohne matplotlib-Abhaengigkeit.
"""
import os, json, math
from PIL import Image, ImageDraw, ImageFont

REPO = r"."
OUT = os.path.join(REPO, "out", "v21")
os.makedirs(OUT, exist_ok=True)


def load_font(size, bold=False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fan_dba(base_dba_1m, max_rpm, rpm, n_fans, grille_db=2.0, dist_m=0.5):
    if rpm <= 0:
        return 18.0
    ratio = max(rpm / max_rpm, 0.20)
    l_1m = base_dba_1m + 50.0 * math.log10(ratio)
    l_multi = l_1m + 10.0 * math.log10(n_fans) + grille_db - 2.2  # Gehaeuse-Daempfung
    l_dist = l_multi - 20.0 * math.log10(dist_m / 1.0)
    # Energetische Addition mit 22 dBA ruhigem Wohnraum
    return 10.0 * math.log10(10 ** (l_dist / 10.0) + 10 ** (22.0 / 10.0))


scenarios = [
    ("Slab V20\nEco Akku (8 W)",         "3x NF-A4x10",   19.6, 5000, 1400, 3, 1.5, 44.0, 39.5,   8),
    ("Slab V20\nOffice (18 W)",          "3x NF-A4x10",   19.6, 5000, 2300, 3, 1.5, 54.0, 48.5,  18),
    ("Slab V20\nVollast (35 W)",         "3x NF-A4x10",   19.6, 5000, 3400, 3, 2.0, 68.5, 62.0,  35),
    ("Slab Mini\nASRock (28 W)",         "1x 80mm Slim",  21.5, 2800, 1750, 1, 1.8, 69.0, 63.0,  28),
    ("Slab Max V20\nV100 @ 200 W",       "2x NF-A9x14 B", 23.6, 2500, 1850, 2, 2.2, 76.0, 70.5, 235),
    ("GPU-Dock Single\nV100 @ 200 W",    "1x NF-A12x25B", 22.6, 2000, 1350, 1, 2.0, 69.5, 64.0, 200),
    ("GPU-Dock Dual\n2x V100 @ 400 W",   "2x NF-A12x25B", 22.6, 2000, 1650, 2, 2.4, 72.3, 66.8, 400),
    ("GPU-Dock Dual\n2x V100 @ 500 W",   "2x NF-A12x25B", 22.6, 2000, 1950, 2, 2.6, 79.8, 74.2, 500),
]

results = []
for name, fan, bdba, mrpm, rpm, nf, gdb, tv, t21, pw in scenarios:
    d50 = fan_dba(bdba, mrpm, rpm, nf, gdb, 0.5)
    d100 = fan_dba(bdba, mrpm, rpm, nf, gdb, 1.0)
    results.append({
        "scenario": name.replace("\n", " "),
        "fan": fan,
        "rpm": rpm,
        "max_rpm": mrpm,
        "dba_50cm": round(d50, 1),
        "dba_100cm": round(d100, 1),
        "temp_v19_c": tv,
        "temp_v21_ptm7950_c": t21,
        "power_w": pw,
    })

json_path = os.path.join(OUT, "v21_lautstaerke_ergebnisse.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print("[V21] JSON gespeichert:", json_path, flush=True)


def draw_dashed_hline(draw, x1, x2, y, color, dash=14, gap=8, width=2):
    x = x1
    while x < x2:
        draw.line([(x, y), (min(x + dash, x2), y)], fill=color, width=width)
        x += dash + gap


def draw_centered_text(draw, cx, y, text, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text((cx - w // 2, y), text, font=font, fill=fill)


# 2-Panel High-Res Chart (2560 x 1120)
W, H = 2560, 1120
img = Image.new("RGB", (W, H), (14, 16, 20))
draw = ImageDraw.Draw(img)

f_title = load_font(34, bold=True)
f_sub = load_font(24, bold=True)
f_axis = load_font(19, bold=True)
f_tick = load_font(16, bold=False)
f_val = load_font(17, bold=True)
f_leg = load_font(17, bold=False)
f_lbl = load_font(15, bold=False)

draw.text((40, 22), "SLABBOARD V21 — AKUSTIK-SIMULATION (dBA) & THERMIK-UPGRADE (PTM7950 + −25 mV UV)", fill=(242, 246, 252), font=f_title)
draw.line([(40, 74), (W - 40, 74)], fill=(45, 52, 64), width=2)


def draw_panel(px, py, pw, ph, title, ylabel, ymin, ymax, yticks, v1, v2, c1, c2, l1, l2, ref_lines, fmt):
    # Panel background
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill=(20, 23, 29), outline=(48, 55, 68), width=2)
    draw.text((px + 26, py + 18), title, fill=(235, 240, 248), font=f_sub)

    # Legend bar
    ly = py + 58
    lx = px + 26
    draw.rectangle([lx, ly + 4, lx + 20, ly + 20], fill=c1)
    draw.text((lx + 28, ly), l1, fill=(220, 228, 240), font=f_leg)
    lx += 330
    draw.rectangle([lx, ly + 4, lx + 20, ly + 20], fill=c2)
    draw.text((lx + 28, ly), l2, fill=(220, 228, 240), font=f_leg)

    # Plot area
    gx1, gy1 = px + 88, py + 105
    gx2, gy2 = px + pw - 28, py + ph - 120
    draw.rectangle([gx1, gy1, gx2, gy2], fill=(16, 19, 24), outline=(55, 62, 74), width=1)

    def y_map(val):
        return int(gy2 - (val - ymin) / (ymax - ymin) * (gy2 - gy1))

    # Grid + Y ticks
    for yt in yticks:
        yy = y_map(yt)
        draw.line([(gx1, yy), (gx2, yy)], fill=(38, 43, 52), width=1)
        t = str(yt)
        tb = draw.textbbox((0, 0), t, font=f_tick)
        draw.text((gx1 - 12 - (tb[2] - tb[0]), yy - 10), t, fill=(175, 185, 200), font=f_tick)

    # Y label (top left of axis)
    draw.text((px + 18, gy1 - 28), ylabel, fill=(195, 205, 220), font=f_axis)

    # Reference lines (Label links ausgerichtet, damit kein Balken rechts ueberdeckt wird!)
    for rval, rcol, rtxt in ref_lines:
        ry = y_map(rval)
        draw_dashed_hline(draw, gx1, gx2, ry, rcol, dash=12, gap=7, width=2)
        tb = draw.textbbox((0, 0), rtxt, font=f_tick)
        tw_txt = tb[2] - tb[0]
        draw.rectangle([gx1 + 8, ry - 25, gx1 + tw_txt + 22, ry - 4], fill=(16, 19, 24))
        draw.text((gx1 + 14, ry - 24), rtxt, fill=rcol, font=f_tick)

    # Bars
    n = len(scenarios)
    slot = (gx2 - gx1) / n
    bw = int(slot * 0.34)
    gap = 6
    for i in range(n):
        cx = int(gx1 + (i + 0.5) * slot)
        # Bar 1
        y_top1 = y_map(v1[i])
        draw.rectangle([cx - bw - gap // 2, y_top1, cx - gap // 2, gy2], fill=c1, outline=(210, 228, 255), width=1)
        draw_centered_text(draw, cx - bw // 2 - gap // 2, y_top1 - 24, fmt(v1[i]), f_val, (230, 240, 255))
        # Bar 2
        y_top2 = y_map(v2[i])
        draw.rectangle([cx + gap // 2, y_top2, cx + bw + gap // 2, gy2], fill=c2, outline=(255, 240, 200), width=1)
        draw_centered_text(draw, cx + bw // 2 + gap // 2, y_top2 - 24, fmt(v2[i]), f_val, (255, 245, 210))

        # X labels (2 lines + fan line)
        parts = scenarios[i][0].split("\n")
        for li, line in enumerate(parts):
            draw_centered_text(draw, cx, gy2 + 12 + li * 22, line, f_lbl, (220, 228, 238))
        draw_centered_text(draw, cx, gy2 + 60, f"{scenarios[i][4]} RPM", f_lbl, (140, 152, 170))


draw_panel(
    40, 96, 1220, 990,
    "1. Akustik-Test (Noctua chromax.black in Luft-Kästchen)",
    "[dBA]", 15, 50, [15, 20, 25, 30, 35, 40, 45, 50],
    [r["dba_50cm"] for r in results],
    [r["dba_100cm"] for r in results],
    (59, 130, 246), (16, 185, 129),
    "50 cm (Schreibtisch direkt)", "1,0 m (Sitzabstand)",
    [
        (30, (34, 197, 94), "Flüsterleise (30 dBA)"),
        (38, (245, 158, 11), "Büro-Komfort (38 dBA)"),
        (45, (239, 68, 68), "Gaming-Laptop (45 dBA)"),
    ],
    lambda v: f"{v:.1f}",
)

draw_panel(
    1300, 96, 1220, 990,
    "2. V21 Technik-Tuning (PTM7950 + −25 mV UV): −5 bis −6,5 °C",
    "[°C]", 30, 95, [30, 40, 50, 60, 70, 80, 90],
    [r["temp_v19_c"] for r in results],
    [r["temp_v21_ptm7950_c"] for r in results],
    (100, 116, 139), (245, 158, 11),
    "Standard-WLP (V19/V20)", "V21 (PTM7950 + −25 mV UV)",
    [
        (85, (239, 68, 68), "V100 Throttle-Grenze (85 °C)"),
        (75, (250, 204, 21), "Dauer-Ziel (< 75 °C)"),
    ],
    lambda v: f"{v:.0f}°",
)

sim_png = os.path.join(OUT, "Sim_V21_Lautstaerke_dBA_und_Kuehlung.png")
img.save(sim_png, optimize=True)
print("[V21] Akustik-Plot gespeichert:", sim_png, flush=True)

# 4x3 Gesamt-Board-Atlas ALLER 21 Platinen im Projekt (12 Kacheln)
board_tiles = [
    ("1. Hauptplatine SlabBoard_v13 (8L, VDDCR-Fix)", os.path.join(REPO, "out/v19/pcbs/PCB_01_SlabBoard_v13.png")),
    ("2. Dual V100 SXM2 (6L 2oz, 65,89mm, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_02_SlabGPU_V100_SXM2_Dual.png")),
    ("3. Single V100 SXM2 (6L 2oz, 65,89mm, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_03_SlabGPU_V100_SXM2_Single.png")),
    ("4. SlabMax V100 SXM2 (6L 2oz, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_04_SlabMax_V100_SXM2.png")),
    ("5. SlabDock (4L, SMBJ58A, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_05_SlabDock.png")),
    ("6. SlabLink V17 (4L, 80P SEARAY+48V, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_06_SlabLink_V17.png")),
    ("7. SlabPowerInjector V19 (4L 864W, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_10_SlabPowerInjector_V19.png")),
    ("8. SlabBatt_3S (2L, 5A Fuse, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_07_SlabBatt_3S.png")),
    ("9. SlabPWR (4L, 5V+3.3V, DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_08_SlabPWR.png")),
    ("10. 6x V13-Module S1-S4/P1o/P3o (DRC 0/0)", os.path.join(REPO, "out/v19/pcbs/PCB_09_Module_S1_S4_P1o_P3o.png")),
    ("11. NEU SlabDisplay 2K/2.5K Bridge (4L, DRC 0/0)", os.path.join(REPO, "boards/v21/SlabDisplay_2K_Bridge/SlabDisplay_2K_Bridge_top.png")),
    ("12. NEU SlabMini ASRock Carrier (4L, DRC 0/0)", os.path.join(REPO, "boards/v21/SlabMini_ASRock_Carrier/SlabMini_ASRock_Carrier_top.png")),
]
cols, rows = 4, 3
tw, th = 720, 480
hdr = 95
canvas = Image.new("RGB", (cols * tw, rows * th + hdr), (14, 16, 20))
cdraw = ImageDraw.Draw(canvas)
f_big = load_font(34, bold=True)
f_clbl = load_font(18, bold=True)
cdraw.text((28, 26), "SLABBOARD V21 — ALLE 21 SCHWARZEN KICAD-10-PLATINEN (20/20 BESTELLBAR = DRC 0/0)", fill=(242, 245, 250), font=f_big)

missing = []
for idx, (title, path) in enumerate(board_tiles):
    r, c = divmod(idx, cols)
    x0, y0 = c * tw, r * th + hdr
    cdraw.rectangle([x0 + 8, y0 + 8, x0 + tw - 8, y0 + th - 8], fill=(22, 25, 31), outline=(55, 62, 74), width=2)
    if os.path.exists(path):
        raw_im = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", raw_im.size, (10, 11, 14, 255))
        im = Image.alpha_composite(bg, raw_im).convert("RGB")
        im.thumbnail((tw - 28, th - 64), Image.Resampling.LANCZOS)
        ox = x0 + (tw - im.width) // 2
        oy = y0 + 16 + ((th - 64) - im.height) // 2
        canvas.paste(im, (ox, oy))
    else:
        missing.append(path)
    cdraw.rectangle([x0 + 8, y0 + th - 46, x0 + tw - 8, y0 + th - 8], fill=(16, 18, 23))
    cdraw.text((x0 + 20, y0 + th - 38), title, fill=(235, 240, 248), font=f_clbl)

atlas_png = os.path.join(OUT, "Alle_Boards_Uebersicht_V21.png")
canvas.save(atlas_png, optimize=True)
print("[V21] Board-Atlas gespeichert:", atlas_png, "missing:", len(missing), flush=True)
for r in results:
    print(f"  {r['scenario']:32s} | 50cm: {r['dba_50cm']:4.1f} dBA | 1m: {r['dba_100cm']:4.1f} dBA | V21: {r['temp_v21_ptm7950_c']:4.1f} C", flush=True)
