# -*- coding: utf-8 -*-
"""
Generates photorealistic, crisp monitor display textures for the SlabBoard V20 Desk Showcase:
  1) screen_main_ultrawide.png (2580 x 1080, 21:9): Workstation / Blender + Dual-GPU LSFG + Cluster Telemetry
  2) screen_slab_display.png   (2560 x 1440, 16:9): 27" 4K Slab Display OLED Wallpaper + minimalist Slab OS widgets
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SB = r"."
OUT_DIR = os.path.join(SB, "blender", "v20", "textures")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_DIR = r"C:\Windows\Fonts"

def font(name, size):
    for cand in (name, "seguisb.ttf", "segoeui.ttf", "consola.ttf", "arial.ttf"):
        p = os.path.join(FONT_DIR, cand)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def rounded_rect(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def make_glow_wave_bg(w, h):
    """Creates a refined dark obsidian-slate OLED wallpaper with warm amber & cool cyan light ribbons."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = x / w
    yn = y / h

    # Deep slate gradient background
    r = 12 + 12 * (1.0 - yn) + 8 * np.exp(-((xn - 0.65) ** 2 + (yn - 0.45) ** 2) * 3.5)
    g = 15 + 16 * (1.0 - yn) + 12 * np.exp(-((xn - 0.55) ** 2 + (yn - 0.48) ** 2) * 3.0)
    b = 22 + 24 * (1.0 - yn) + 22 * np.exp(-((xn - 0.45) ** 2 + (yn - 0.42) ** 2) * 2.8)

    # Smooth ribbon 1: Cool Sapphire/Cyan
    c1 = 0.54 + 0.11 * np.sin(xn * 5.2 - 0.7) + 0.05 * np.cos(xn * 9.5 + 0.4)
    d1 = np.abs(yn - c1)
    glow1 = np.exp(-(d1 ** 2) / 0.0045)
    core1 = np.exp(-(d1 ** 2) / 0.00018)
    r += 35 * glow1 + 145 * core1
    g += 115 * glow1 + 210 * core1
    b += 175 * glow1 + 245 * core1

    # Smooth ribbon 2: Warm Champagne/Amber Gold (matches Slab V19 desk lamp!)
    c2 = 0.61 + 0.09 * np.sin(xn * 4.4 + 1.1) - 0.04 * np.cos(xn * 8.0)
    d2 = np.abs(yn - c2)
    glow2 = np.exp(-(d2 ** 2) / 0.0055)
    core2 = np.exp(-(d2 ** 2) / 0.00016)
    r += 165 * glow2 + 245 * core2
    g += 112 * glow2 + 205 * core2
    b += 58 * glow2 + 135 * core2

    # Subtle crisp fine accent filament
    c3 = 0.48 + 0.08 * np.sin(xn * 6.0 + 2.2)
    d3 = np.abs(yn - c3)
    core3 = np.exp(-(d3 ** 2) / 0.00009)
    r += 180 * core3
    g += 195 * core3
    b += 220 * core3

    # Subtle vignette
    vig = 1.0 - 0.32 * ((xn - 0.5) ** 2 * 2.2 + (yn - 0.5) ** 2 * 2.2)
    arr = np.stack([r * vig, g * vig, b * vig], axis=-1)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


# ==============================================================================
# 1. SLAB DISPLAY 27" 4K SCREEN TEXTURE (2560 x 1440)
# ==============================================================================
def build_slab_display_screen():
    W, H = 2560, 1440
    bg = make_glow_wave_bg(W, H)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Top sleek OS bar
    d.rectangle([0, 0, W, 56], fill=(10, 12, 16, 210))
    d.line([(0, 56), (W, 56)], fill=(255, 255, 255, 22), width=1)
    d.text((34, 15), "SLAB OS  ·  V20", font=font("segoeuib.ttf", 24), fill=(238, 240, 244, 245))
    d.text((255, 16), "27\" 4K OLED  ·  Konzept C · Rear-Docked Slab V20", font=font("segoeui.ttf", 22), fill=(165, 174, 190, 220))
    right_top = "40G USB4NET MESH   ·   DUAL V100 READY   ·   BAT 100% (3.5 h)   ·   22:40"
    rw = d.textlength(right_top, font=font("seguisb.ttf", 22))
    d.text((W - 36 - rw, 16), right_top, font=font("seguisb.ttf", 22), fill=(215, 222, 232, 235))

    # Minimalist translucent glass widget cards on the top-left & top-right (keep center wave clean!)
    def glass_card(x0, y0, x1, y1, title, accent, rows):
        rounded_rect(d, [x0, y0, x1, y1], 18, fill=(14, 17, 23, 185), outline=(255, 255, 255, 36), width=2)
        d.line([(x0 + 24, y0 + 24), (x0 + 72, y0 + 24)], fill=accent, width=4)
        d.text((x0 + 24, y0 + 36), title, font=font("seguisb.ttf", 24), fill=(242, 245, 250, 245))
        yy = y0 + 82
        for k, v, col in rows:
            d.text((x0 + 24, yy), k, font=font("segoeui.ttf", 21), fill=(176, 184, 198, 230))
            vw = d.textlength(v, font=font("seguisb.ttf", 22))
            d.text((x1 - 24 - vw, yy), v, font=font("seguisb.ttf", 22), fill=col)
            yy += 38

    glass_card(64, 110, 585, 360, "SLAB V20 · KONZEPT C", (236, 194, 118, 255), [
        ("APU", "Ryzen 7 PRO 8700GE", (240, 244, 250, 255)),
        ("TDP / Temp", "35 W  ·  61.5 °C", (115, 228, 160, 255)),
        ("Interconnect", "SlabLink 40G · 0 Cables", (120, 200, 250, 255)),
        ("Battery Runtime", "3.5 h Light · S0ix Days", (236, 194, 118, 255)),
    ])

    glass_card(W - 585, 110, W - 64, 360, "UNLIMITED STACK · 4 NODES", (110, 198, 255, 255), [
        ("Topology", "1-Hop USB4NET L3 Mesh", (240, 244, 250, 255)),
        ("Link Latency", "0.22 ms RTT · 40 Gbps", (115, 228, 160, 255)),
        ("Power Rail", "48 V Mid-Stack Injector", (236, 194, 118, 255)),
        ("Stack Thermal", "0.0 °C Cross-Heat Delta", (115, 228, 160, 255)),
    ])

    # Crisp bottom-center dock pill
    dw, dh = 620, 74
    dx0 = (W - dw) // 2
    dy0 = H - 104
    rounded_rect(d, [dx0, dy0, dx0 + dw, dy0 + dh], 24, fill=(14, 17, 24, 200), outline=(255, 255, 255, 38), width=2)
    icon_colors = [
        (78, 168, 245, 240),
        (242, 162, 72, 240),
        (104, 218, 152, 240),
        (178, 134, 248, 240),
        (235, 112, 128, 240),
        (96, 204, 224, 240),
        (215, 220, 230, 240),
    ]
    for i, ic in enumerate(icon_colors):
        ix = dx0 + 48 + i * 78
        iy = dy0 + 15
        rounded_rect(d, [ix, iy, ix + 44, iy + 44], 12, fill=ic)
        rounded_rect(d, [ix + 10, iy + 10, ix + 34, iy + 34], 6, fill=(16, 19, 26, 120))

    # Brand mark bottom right
    d.text((W - 260, H - 92), "SLAB V20", font=font("segoeuib.ttf", 40), fill=(242, 245, 250, 235))

    out = Image.alpha_composite(bg, ov).convert("RGB")
    out_path = os.path.join(OUT_DIR, "screen_slab_display.png")
    out.save(out_path, quality=95)
    print("Saved:", out_path)


# ==============================================================================
# 2. MAIN 34" ULTRAWIDE WORKSTATION / GAMING / CLUSTER MONITOR (2580 x 1080)
# ==============================================================================
def build_ultrawide_screen():
    W, H = 2580, 1080
    bg = Image.new("RGBA", (W, H), (11, 13, 18, 255))
    d = ImageDraw.Draw(bg)

    # Subtle ambient dark mesh grid
    for gx in range(0, W, 60):
        d.line([(gx, 0), (gx, H)], fill=(22, 26, 34, 255), width=1)
    for gy in range(0, H, 60):
        d.line([(0, gy), (W, gy)], fill=(22, 26, 34, 255), width=1)

    # Top OS status bar
    d.rectangle([0, 0, W, 46], fill=(15, 18, 25, 255))
    d.line([(0, 46), (W, 46)], fill=(45, 52, 66, 255), width=1)
    d.text((28, 11), "SLAB WORKSTATION V20 · CONCEPT C", font=font("segoeuib.ttf", 22), fill=(242, 245, 250, 255))
    d.text((325, 12), "Blender 4.4 EEVEE Next   ·   Lossless Scaling 3.1 Dual-GPU   ·   40G USB4NET Cluster",
           font=font("segoeui.ttf", 20), fill=(158, 168, 186, 255))
    rt = "2× V100 SXM2 (64 GB HBM2)  ·  4× SLAB V20  ·  68.9 °C  ·  22:40"
    rw = d.textlength(rt, font=font("seguisb.ttf", 20))
    d.text((W - 28 - rw, 12), rt, font=font("seguisb.ttf", 20), fill=(236, 196, 118, 255))

    # --- LEFT MAIN WINDOW: BLENDER 4.4 / DUAL-GPU GAMING VIEWPORT ---
    wx0, wy0, wx1, wy1 = 28, 66, 1520, H - 72
    rounded_rect(d, [wx0, wy0, wx1, wy1], 14, fill=(18, 21, 28, 255), outline=(56, 64, 80, 255), width=2)
    # Titlebar
    rounded_rect(d, [wx0, wy0, wx1, wy0 + 42], 14, fill=(24, 28, 37, 255))
    d.rectangle([wx0, wy0 + 28, wx1, wy0 + 42], fill=(24, 28, 37, 255))
    for i, c in enumerate(((232, 96, 96), (236, 188, 86), (100, 206, 134))):
        d.ellipse([wx0 + 18 + i * 24, wy0 + 14, wx0 + 32 + i * 24, wy0 + 28], fill=c)
    d.text((wx0 + 106, wy0 + 9), "Blender 4.4 — Slab_V20_ConceptC_Dual_SXM2.blend   [Viewport: Rendered · 165 FPS LSFG 3.1]",
           font=font("seguisb.ttf", 19), fill=(215, 222, 234, 255))

    # Viewport area inside left window
    vx0, vy0, vx1, vy1 = wx0 + 12, wy0 + 50, wx1 - 280, wy1 - 12
    d.rectangle([vx0, vy0, vx1, vy1], fill=(14, 17, 23, 255), outline=(40, 46, 58, 255), width=1)

    # Perspective 3D viewport floor grid + glowing stylized dual-SXM2 hardware wireframe/render!
    cx, cy = (vx0 + vx1) // 2, vy0 + int((vy1 - vy0) * 0.56)
    horizon_y = vy0 + int((vy1 - vy0) * 0.34)
    # Subtle radial glow behind 3D subject
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.ellipse([cx - 380, cy - 240, cx + 380, cy + 200], fill=(38, 72, 120, 70))
    gd.ellipse([cx - 240, cy - 150, cx + 260, cy + 130], fill=(210, 145, 72, 48))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(55))
    bg = Image.alpha_composite(bg, glow_layer)
    d = ImageDraw.Draw(bg)

    # Perspective lines
    for i in range(-10, 11):
        x_bot = cx + i * 115
        x_top = cx + i * 26
        col = (44, 52, 68, 255) if i != 0 else (72, 185, 118, 190)
        d.line([(x_top, horizon_y), (x_bot, vy1 - 4)], fill=col, width=1 if i != 0 else 2)
    for j in range(1, 10):
        t = (j / 10.0) ** 1.65
        yy = int(horizon_y + (vy1 - 4 - horizon_y) * t)
        col = (40, 47, 62, 255) if j != 5 else (218, 86, 86, 180)
        d.line([(vx0 + 4, yy), (vx1 - 4, yy)], fill=col, width=1 if j != 5 else 2)

    # Stylized isometric 3D CAD rendering of Dual-V100-SXM2 Dock + Slab V19 on top in viewport!
    def iso_box(ox, oy, sx, sy, sz, top_c, left_c, right_c, edge_c):
        # Simple clean 3/4 isometric projection
        p00 = (ox, oy)
        p10 = (ox + sx * 0.88, oy - sx * 0.24)
        p01 = (ox - sy * 0.72, oy - sy * 0.30)
        p11 = (p10[0] - sy * 0.72, p10[1] - sy * 0.30)
        q00 = (p00[0], p00[1] - sz)
        q10 = (p10[0], p10[1] - sz)
        q01 = (p01[0], p01[1] - sz)
        q11 = (p11[0], p11[1] - sz)
        d.polygon([p00, p01, q01, q00], fill=left_c, outline=edge_c)
        d.polygon([p00, p10, q10, q00], fill=right_c, outline=edge_c)
        d.polygon([q00, q10, q11, q01], fill=top_c, outline=edge_c)
        # Subtle chamfer highlights
        d.line([q01, q00, q10], fill=(236, 196, 118, 190), width=2)
        return q00, q10, q11, q01

    # Lower Dual-GPU Dock
    iso_box(cx + 20, cy + 160, 290, 250, 96,
            (46, 51, 60, 255), (24, 27, 34, 255), (32, 36, 44, 255), (96, 108, 126, 255))
    # Louver lines on GPU dock front-right
    for li in range(5):
        ly = cy + 135 - li * 15
        d.line([(cx + 42, ly), (cx + 252, ly - 58)], fill=(12, 14, 18, 255), width=5)
        d.line([(cx + 42, ly - 2), (cx + 252, ly - 60)], fill=(78, 86, 102, 200), width=1)
    # Slab V19 sitting flush on top of GPU Dock
    iso_box(cx + 10, cy + 62, 220, 165, 34,
            (58, 64, 75, 255), (28, 32, 40, 255), (38, 43, 52, 255), (140, 155, 178, 255))
    # Subtle glowing amber micro-LED slit on Slab V19
    d.line([(cx + 150, cy + 8), (cx + 172, cy + 2)], fill=(255, 200, 110, 255), width=4)
    # Centered octagonal stealth connector island accent on top (NO loose TPU cap!)
    d.polygon([(cx - 48, cy - 10), (cx + 12, cy - 26), (cx + 28, cy - 19), (cx + 24, cy - 8),
               (cx - 36, cy + 8), (cx - 52, cy + 1)],
              fill=(32, 36, 44, 255), outline=(236, 196, 118, 220))

    # Floating Dual-GPU Gaming / LSFG 3.1 Telemetry HUD in viewport top-right!
    hx0, hy0, hx1, hy1 = vx1 - 375, vy0 + 18, vx1 - 18, vy0 + 188
    rounded_rect(d, [hx0, hy0, hx1, hy1], 12, fill=(10, 13, 19, 228), outline=(110, 220, 155, 180), width=2)
    d.text((hx0 + 18, hy0 + 14), "LOSSLESS SCALING 3.1 · DUAL-GPU", font=font("segoeuib.ttf", 17), fill=(115, 228, 160, 255))
    d.text((hx0 + 18, hy0 + 42), "165 FPS", font=font("segoeuib.ttf", 46), fill=(244, 247, 252, 255))
    d.text((hx0 + 210, hy0 + 52), "1440p HDR\n3× LSFG", font=font("seguisb.ttf", 18), fill=(236, 196, 118, 255))
    d.text((hx0 + 18, hy0 + 108), "Render: Tesla V100 SXM2 (62 FPS base)", font=font("segoeui.ttf", 16), fill=(185, 194, 208, 255))
    d.text((hx0 + 18, hy0 + 134), "Frame-Gen: Radeon 780M (OCuLink 4.0 x4)", font=font("segoeui.ttf", 16), fill=(140, 205, 250, 255))

    # Viewport top-left stats
    d.text((vx0 + 18, vy0 + 16), "Camera Perspective  |  EEVEE Next · AgX  |  SlabBoard V20",
           font=font("consola.ttf", 17), fill=(180, 190, 206, 220))
    d.text((vx0 + 18, vy0 + 42), "SXM2 Spacing: Real NVIDIA Spec · 0.00 mm M3 Sync · Hidden Screws",
           font=font("consola.ttf", 16), fill=(236, 196, 118, 210))

    # Blender Outliner / Properties right sidebar inside left window
    sx0, sy0, sx1, sy1 = vx1 + 10, vy0, wx1 - 12, wy1 - 12
    d.rectangle([sx0, sy0, sx1, sy1], fill=(22, 25, 33, 255), outline=(42, 48, 62, 255), width=1)
    d.text((sx0 + 14, sy0 + 12), "SCENE COLLECTION", font=font("segoeuib.ttf", 16), fill=(175, 185, 202, 255))
    items = [
        ("Slab_V20_ConceptC", True),
        ("  Rear_Step_Shoulder", True),
        ("  Retractable_Shield", True),
        ("Slab_Stack_4x_Mesh", True),
        ("Slab_Max_V20", True),
        ("Slab_Mini_ASRock", True),
        ("GPU_Dock_Dual_V100", True),
        ("  PCB_6L_2oz_Black", True),
        ("  V100_SXM2_Chip_0", True),
        ("  V100_SXM2_Chip_1", True),
        ("  Noctua_Chromax_x2", True),
        ("Slab_Display_27_4K", True),
    ]
    iy = sy0 + 46
    for nm, act in items:
        if "GPU_Dock" in nm:
            d.rectangle([sx0 + 6, iy - 3, sx1 - 6, iy + 23], fill=(44, 62, 92, 255))
        d.text((sx0 + 14, iy), nm, font=font("consola.ttf", 15), fill=(224, 230, 240, 255))
        iy += 30

    # Properties sliders at bottom of sidebar
    py0 = sy0 + 440
    d.line([(sx0 + 10, py0), (sx1 - 10, py0)], fill=(52, 60, 76, 255), width=1)
    d.text((sx0 + 14, py0 + 14), "MATERIAL · STEALTH", font=font("segoeuib.ttf", 16), fill=(236, 196, 118, 255))
    sliders = [("Obsidian PA12", 0.88, (90, 105, 128)), ("Gunmetal Bevel", 0.65, (140, 152, 170)),
               ("Retract Shield", 0.92, (236, 196, 118)), ("ENIG Gold", 1.0, (242, 185, 82)),
               ("Chromax Fan", 0.78, (115, 224, 156))]
    sy_ = py0 + 50
    for lbl, frac, col in sliders:
        d.text((sx0 + 14, sy_), lbl, font=font("segoeui.ttf", 15), fill=(185, 192, 206, 255))
        bx0, bx1 = sx0 + 14, sx1 - 16
        d.rounded_rectangle([bx0, sy_ + 24, bx1, sy_ + 36], radius=5, fill=(32, 36, 46, 255))
        d.rounded_rectangle([bx0, sy_ + 24, int(bx0 + (bx1 - bx0) * frac), sy_ + 36], radius=5, fill=col)
        sy_ += 52

    # --- RIGHT TOP WINDOW: SLAB CLUSTER & DUAL-V100 TELEMETRY ---
    rx0, ry0, rx1, ry1 = 1546, 66, W - 28, 620
    rounded_rect(d, [rx0, ry0, rx1, ry1], 14, fill=(18, 21, 28, 255), outline=(56, 64, 80, 255), width=2)
    rounded_rect(d, [rx0, ry0, rx1, ry0 + 42], 14, fill=(24, 28, 37, 255))
    d.rectangle([rx0, ry0 + 28, rx1, ry0 + 42], fill=(24, 28, 37, 255))
    d.text((rx0 + 20, ry0 + 9), "SLAB CLUSTER TELEMETRY  ·  4× SLAB V20 + DUAL V100 SXM2",
           font=font("segoeuib.ttf", 19), fill=(240, 244, 250, 255))

    # 4 Node mini cards
    nodes = [
        ("SLAB-01", "8700GE · 35W", "61.5 °C", "94% LOAD", (110, 200, 255)),
        ("SLAB-02", "8700GE · 35W", "61.2 °C", "88% LOAD", (110, 200, 255)),
        ("SLAB-03", "8700GE · 35W", "60.8 °C", "91% LOAD", (110, 200, 255)),
        ("SLAB-04", "8700GE · 35W", "61.4 °C", "86% LOAD", (110, 200, 255)),
    ]
    cw = (rx1 - rx0 - 50) // 4
    for i, (nm, cpu, tmp, ld, col) in enumerate(nodes):
        nx0 = rx0 + 16 + i * (cw + 6)
        ny0 = ry0 + 58
        rounded_rect(d, [nx0, ny0, nx0 + cw, ny0 + 116], 10, fill=(24, 28, 38, 255), outline=(48, 56, 72, 255), width=1)
        d.text((nx0 + 12, ny0 + 10), nm, font=font("segoeuib.ttf", 19), fill=col)
        d.text((nx0 + 12, ny0 + 36), cpu, font=font("segoeui.ttf", 15), fill=(170, 178, 194, 255))
        d.text((nx0 + 12, ny0 + 62), tmp, font=font("segoeuib.ttf", 22), fill=(115, 228, 160, 255))
        d.text((nx0 + 112, ny0 + 67), ld, font=font("consola.ttf", 15), fill=(236, 196, 118, 255))

    # Dual V100 SXM2 Load & Thermal Section
    gy0 = ry0 + 190
    gpus = [
        ("GPU 0 · NVIDIA Tesla V100 SXM2 (32 GB HBM2)", 0.96, 0.82, "68.9 °C · 200 W · 900 GB/s"),
        ("GPU 1 · NVIDIA Tesla V100 SXM2 (32 GB HBM2)", 0.94, 0.80, "69.2 °C · 200 W · 900 GB/s"),
    ]
    for i, (gname, util, vram, stat) in enumerate(gpus):
        y_ = gy0 + i * 96
        rounded_rect(d, [rx0 + 16, y_, rx1 - 16, y_ + 84], 10, fill=(23, 27, 36, 255), outline=(50, 58, 74, 255), width=1)
        d.text((rx0 + 30, y_ + 10), gname, font=font("seguisb.ttf", 18), fill=(240, 244, 250, 255))
        sw = d.textlength(stat, font=font("consola.ttf", 17))
        d.text((rx1 - 30 - sw, y_ + 12), stat, font=font("consola.ttf", 17), fill=(115, 228, 160, 255))
        # Util bar
        bx0, bx1 = rx0 + 30, rx1 - 30
        d.rounded_rectangle([bx0, y_ + 44, bx1, y_ + 56], radius=5, fill=(36, 42, 54, 255))
        d.rounded_rectangle([bx0, y_ + 44, int(bx0 + (bx1 - bx0) * util), y_ + 56], radius=5, fill=(236, 190, 96, 255))
        # VRAM bar
        d.rounded_rectangle([bx0, y_ + 62, bx1, y_ + 72], radius=4, fill=(36, 42, 54, 255))
        d.rounded_rectangle([bx0, y_ + 62, int(bx0 + (bx1 - bx0) * vram), y_ + 72], radius=4, fill=(92, 188, 248, 255))

    # Thermal & 40G Mesh Waveform Graph
    cy0 = ry0 + 394
    cx0, cx1, cy1 = rx0 + 16, rx1 - 16, ry1 - 16
    rounded_rect(d, [cx0, cy0, cx1, cy1], 10, fill=(14, 17, 24, 255), outline=(44, 52, 66, 255), width=1)
    d.text((cx0 + 14, cy0 + 8), "USB4NET 40G THROUGHPUT (GB/s) & DUAL-SXM2 THERMAL STABILITY",
           font=font("consola.ttf", 14), fill=(158, 168, 186, 255))
    pts1, pts2 = [], []
    for k in range(48):
        px = cx0 + 16 + int((cx1 - cx0 - 32) * k / 47.0)
        v1 = 0.62 + 0.16 * math.sin(k * 0.35) + 0.06 * math.cos(k * 0.9)
        v2 = 0.34 + 0.07 * math.sin(k * 0.25 + 1.0)
        pts1.append((px, int(cy1 - 14 - (cy1 - cy0 - 44) * v1)))
        pts2.append((px, int(cy1 - 14 - (cy1 - cy0 - 44) * v2)))
    d.line(pts1, fill=(98, 198, 252, 255), width=3)
    d.line(pts2, fill=(238, 188, 98, 255), width=3)

    # --- RIGHT BOTTOM WINDOW: CLUSTER TERMINAL / vLLM / FLAMENCO ---
    tx0, ty0, tx1, ty1 = 1546, 638, W - 28, H - 72
    rounded_rect(d, [tx0, ty0, tx1, ty1], 14, fill=(13, 15, 20, 255), outline=(56, 64, 80, 255), width=2)
    rounded_rect(d, [tx0, ty0, tx1, ty0 + 38], 14, fill=(22, 26, 35, 255))
    d.rectangle([tx0, ty0 + 24, tx1, ty0 + 38], fill=(22, 26, 35, 255))
    d.text((tx0 + 18, ty0 + 8), "slab-cluster@v20: ~/software/slab_cluster_setup", font=font("consola.ttf", 17), fill=(182, 192, 208, 255))

    lines = [
        ("$ ./slab_mesh_up.sh --nodes 4 --40g-l3", (236, 196, 118)),
        ("[OK] usb4net0..3: 40 Gbps P2P L3-Mesh UP  (RTT 0.22 ms, 0.0% drop)", (115, 228, 160)),
        ("[OK] SlabPowerInjector_V19: 48.0 V rail balanced (unlimited stack)", (115, 228, 160)),
        ("$ nvidia-smi -pl 200 && vllm serve Qwen/Qwen3-32B --tp 2", (236, 196, 118)),
        ("[GPU] 2x Tesla V100-SXM2-32GB  |  Power Cap 200W  |  Temp 68.9 C", (110, 202, 255)),
        ("[vLLM] Tensor-Parallel 2x HBM2 (1.8 TB/s): 54.6 tokens/sec", (232, 238, 248)),
        ("[FLAMENCO] 4x Slab V20 + Dual V100 Render Farm: ONLINE", (115, 228, 160)),
        ("[DRC/SIM] 18/19 PCBs DRC 0/0  |  VDDCR 65A IR-Drop < 12 mV", (190, 198, 212)),
        ("$ _", (245, 248, 252)),
    ]
    ly = ty0 + 50
    for txt, col in lines:
        d.text((tx0 + 18, ly), txt, font=font("consola.ttf", 17), fill=col)
        ly += 33

    # Bottom sleek taskbar
    d.rectangle([0, H - 52, W, H], fill=(13, 16, 22, 245))
    d.line([(0, H - 52), (W, H - 52)], fill=(45, 52, 66, 255), width=1)
    for i, c in enumerate(((90, 185, 250), (242, 162, 72), (112, 224, 155), (185, 138, 248), (235, 108, 126), (160, 170, 188))):
        ix = W // 2 - 180 + i * 62
        rounded_rect(d, [ix, H - 41, ix + 34, H - 11], 8, fill=c)

    out_path = os.path.join(OUT_DIR, "screen_main_ultrawide.png")
    bg.convert("RGB").save(out_path, quality=95)
    print("Saved:", out_path)


if __name__ == "__main__":
    build_slab_display_screen()
    build_ultrawide_screen()
