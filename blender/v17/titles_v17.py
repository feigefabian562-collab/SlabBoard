# -*- coding: utf-8 -*-
# Titel, faktengepruefte V17-Leistungstafeln, 3D-getrackte Explosions-Callouts (Szene D & Szene G),
# schwarze KiCad-10-Platinen-Showcases (Szene P: p0..p3) und V17-Privat-Bestellpreistafel (Szene K)
# In 4K (3840 x 2160) gezeichnet und gestochen scharf als 2560 x 1440 (LANCZOS) gespeichert.

import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
LAB_PATH = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, "v17_labels.json")
LAB = json.load(open(LAB_PATH, encoding="utf-8")) if os.path.exists(LAB_PATH) else {}
SB = r"."
os.makedirs(OUT, exist_ok=True)

W, H = 3840, 2160
FD = r"C:\Windows\Fonts\\"

def F(name, size):
    for candidate in (name, "seguisb.ttf", "segoeui.ttf", "arial.ttf"):
        p = os.path.join(FD, candidate)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

F_SEMI = "seguisb.ttf"
F_BOLD = "segoeuib.ttf"
F_REG  = "segoeui.ttf"

T1    = F(F_SEMI, 108)
T2    = F(F_REG,   50)
T3    = F(F_SEMI,  42)
T3_R  = F(F_REG,   42)
SMALL = F(F_REG,   36)

WHITE = (242, 244, 248, 255)
GREY  = (188, 194, 204, 255)
ACC   = (236, 196, 118, 255)
GREEN = (115, 224, 156, 255)

def shade(im, box, strength=175, blur=90):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rectangle(box, fill=strength)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    dark = Image.new("RGBA", im.size, (8, 9, 12, 255))
    dark.putalpha(m)
    return Image.alpha_composite(im, dark)

def save(im, name):
    im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, name))

# ================= 1. Untere Szenentitel (titel_A.png .. titel_K.png, titel_P.png) =================
TITLES = {
    "A": ("Slab V17", "Privat bestellbar · Kompakte SXM2-Chip-Docks · SlabLink 40G · Interner LiPo-Failsafe"),
    "B": ("Slab V17 Compute Node", "206 × 125 × 22 mm · Ryzen 7 PRO 8700GE (35 W) · DDR5 · USB4 40G · OCuLink 4.0 x4"),
    "C": ("Vereinfachter Failsafe V17", "Kein LTC3350 · Keine Supercaps · Feste interne 3S1P-LiPo (14 Wh) + TI BQ25792"),
    "D": ("Slab V17 – Explosionsansicht", "MJF-PA12-Gehäuse (≥ 2,0 mm Wand) · Ruthex-M3 · Schwarze 8L-Platine · 3S-LiPo innen"),
    "E": ("SlabLink V17 – Direktes Stapeln", "Samtec SEARAY 80-Pin (USB4 40 Gbps P2P) + Samtec mPOWER 48 V / 18 A getrennt"),
    "F": ("Kompakte V100-SXM2-Chip-Docks", "Reine 140 × 78 mm SXM2-Server-Module statt 268-mm-PCIe-Karten · 77,8 % kompakter"),
    "G": ("Dual-V100-SXM2 – Explosionsansicht", "2× Tesla V100 SXM2 (32/64 GB) · 6L-2oz-Carrier · Kupfer-Kühler · Shroud · 120-mm-Lüfter"),
    "H": ("Slab Display 27″ 4K & KI-Cluster", "Klappständer aus schwarzem Alu · Slab dockt hinten an · Dual-V100 SXM2 für KI & Rendering"),
    "K": ("Slab V17 – Komplette Familie", "27″ 4K Display · 2× gestapelte Slabs auf SlabDock · Single- & Dual-V100-SXM2-Dock · Mini & Max"),
    "P": ("Schwarze KiCad-10-Platinen (V17)", "16/17 aktive Boards mit 0 DRC-Fehlern & 0 unverbunden · Schwarz #000000 · ENIG · Fab-ZIPs"),
}

for k, (t, s) in TITLES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = shade(im, (0, H - 520, 2750, H), 175, 85)
    d = ImageDraw.Draw(im)
    x, y = 160, H - 385
    d.line([(x, y - 32), (x + 125, y - 32)], fill=ACC, width=6)
    d.text((x, y), t, font=T1, fill=WHITE)
    d.text((x + 4, y + 150), s, font=T2, fill=GREY)
    save(im, f"titel_{k}.png")

# ================= 2. Faktengepruefte V17-Leistungstafeln rechts (titel_B2..H2) =================
def card(key, head, badge, rows, notes, y0=250):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = shade(im, (W - 1660, 0, W, H - 520), 205, 105)
    d = ImageDraw.Draw(im)
    x0, y = W - 1500, y0
    d.line([(x0, y - 34), (x0 + 120, y - 34)], fill=ACC, width=6)
    if badge:
        d.text((x0 + 145, y - 52), badge, font=F(F_SEMI, 34), fill=GREEN)
    d.text((x0, y), head, font=F(F_SEMI, 78), fill=WHITE)
    y += 132
    for a, b in rows:
        d.text((x0, y), a, font=T3_R, fill=WHITE)
        w_ = d.textlength(b, font=T3)
        d.text((W - 170 - w_, y), b, font=T3, fill=ACC)
        y += 74
    y += 22
    d.line([(x0, y), (W - 170, y)], fill=(80, 84, 92, 200), width=2)
    y += 26
    for ln in notes:
        d.text((x0, y), ln, font=SMALL, fill=GREY)
        y += 52
    save(im, f"titel_{key}2.png")

card("B", "Gaming & Multi-GPU (V17)", "VERIFIZIERT · FAKTENCHECK V17", [
    ("Lossless Scaling 3.1 Dual-GPU", "V100 rendert + 780M FG"),
    ("1440p LSFG 3.1 (2× / 3× Frame-Gen)", "ca. 120–165 FPS"),
    ("Radeon 780M Solo (1080p CS2 / Fortnite)", "ca. 100–130 FPS"),
    ("OCuLink J3 (fest auf Lanes 0–3)", "PCIe 4.0 x4 (64 Gbit/s)"),
    ("CPU 35 W Dauerlast (25 / 30 °C Raum)", "77 / 82 °C"),
], [
    "Kein PCIe-Mux nötig: Lanes 0–3 fest an OCuLink, Lanes 4–7 für M.2.",
    "Apollo (SudoVDA Virtual Display HDR) + Moonlight Zero-Copy-Stream.",
    "Privat-ICs: SiC654A / TDA21570 (70A), XDPE19283B, TPS568215, USB5744.",
])

card("C", "Failsafe & BOM-Shrink V17", "−45 BAUTEILE · −2 PCBs", [
    ("Interne 3S1P-LiPo (SlabBatt_3S)", "11–17 Wh, fest verbaut"),
    ("Vollintegrierter NVDC-Lader", "1× TI BQ25792 (~2,00 €)"),
    ("Sicherung F1 (V17-Korrektur)", "Bourns SF-1206F500-2 (5 A)"),
    ("Abheben vom Dock (PRES_SENSE)", "Sofortiger ACPI-Sleep"),
    ("Ersparnis ggü. Supercap-V12", "ca. 40–65 € gespart"),
], [
    "LTC3350 (~13 €), 4× 10 F Supercaps & SlabPack-Wechselplatinen entfallen.",
    "Khadas-Mind-Prinzip: hält Tage im S0ix-Sleep statt nur 70 Sekunden.",
    "Alle 36× 0201-Koppel-Cs auf 0402 JLCPCB-Basic umgestellt.",
])

card("E", "SlabLink V17 (Stapelbus)", "DRC 0 / 0 · 4 LAGEN", [
    ("High-Speed-Stecker (80-Pol, 1,27 mm)", "Samtec SEAF-20 ↔ SEAM-20"),
    ("Protokoll (nativ vom Ryzen 8700GE)", "USB4NET 40 Gbps P2P"),
    ("Reale P2P-Nettorate (Gen3x2)", "ca. 20–28 Gbit/s"),
    ("48-V-Hochstrom (>11,7 mm getrennt)", "Samtec UMPS-02 ↔ UMPT-02"),
    ("Stapelhöhe / Kaskadierbar", "7,0–8,5 mm · 3+ Slabs"),
], [
    "Kein teurer PCIe-NTB-Switch nötig (2 Root Complexes über USB4 P2P!).",
    "60 × 28 mm, 4L schwarz, SMBJ58A TVS (58 V), 18 A / Blade.",
    "Einzeln lagernd bei DigiKey/Mouser: Komplettmodul ca. 36 €.",
])

card("F", "SXM2-Chip-Docks vs. PCIe", "−77,8 % BAUVOLUMEN", [
    ("Dual-V100-SXM2-Dock (2× 300 W)", "215 × 195 × 68 mm (2,85 L)"),
    ("Single-V100-SXM2-Dock (1× 300 W)", "185 × 125 × 60 mm (1,39 L)"),
    ("Altes Dual-PCIe-Gehäuse (V16)", "340 × 300 × 126 mm (12,85 L)"),
    ("SXM2-Modulmaß (16 GB & 32 GB)", "140,0 × 78,0 mm (pinkompatibel)"),
    ("Stecker auf 6L-2oz-Carrier-PCB", "2× 400p MEG-Array 74221-101LF"),
], [
    "V17-Fix: OCuLink A=RX → SXM2_RX, B=TX ← SXM2_TX + TPS563201 3,3V-Buck.",
    "Gehäuse mit 3,0 mm Wandstärke für MJF PA12 Schwarz oder CNC Alu 6061.",
    "Alle 9 Gehäuse-STLs in cad/v17/ zu 100 % wasserdicht (Manifold).",
])

card("H", "KI & Rendering (Dual-V100)", "32 / 64 GB HBM2 · 1,8 TB/s", [
    ("2× V100 SXM2 (32 / 64 GB HBM2)", "vLLM / llama.cpp Tensor-Parallel"),
    ("Qwen 3 35B-A3B MoE / 14B (Q4)", "ca. 85–115 Token/s"),
    ("Qwen 3 32B / Llama-3.3 70B (Q4)", "ca. 34–58 Token/s"),
    ("Hardware-Encoder je V100-Chip", "3× NVENC + 1× NVDEC"),
    ("Treiber & CUDA (Nov 2026)", "R580 LTSB + CUDA 12.x"),
], [
    "Option B für 300 GB/s NVLink: fertige Dual-SXM2-NVLink-Baseplate (~250 $).",
    "Blender 4.4 Flamenco 3.x Render-Cluster-Setup unter software/ fertig.",
    "Netzteil: Mean Well RSP-750-12 (Dual) bzw. RSP-500-12 (Single).",
])

# ================= 3. 3D-getrackte Callouts fuer Szene D & Szene G =================
def draw_callouts(key_list, label_map, out_name, right_card=None):
    if not key_list:
        return
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = shade(im, (0, 0, 1120, H - 480), 145, 110)
    im = shade(im, (W - 1180, 0, W, H), 155, 110)
    d = ImageDraw.Draw(im)
    fa, fb = F(F_SEMI, 44), F(F_REG, 34)
    pts = [dict(p, X=p["x"] * W, Y=p["y"] * H) for p in key_list if p["key"] in label_map]
    for side in ("L", "R"):
        grp = sorted([p for p in pts if (p["X"] < W * 0.50) == (side == "L")], key=lambda p: p["Y"])
        ys = []
        last = 120
        for p in grp:
            y_ = max(p["Y"] - 35, last + 135)
            ys.append(y_)
            last = y_
        y_max = (H - 640) if side == "L" else (H - 180)
        over = (ys[-1] + 110 - y_max) if ys else 0
        if over > 0:
            ys = [y_ - over for y_ in ys]
        for p, y_ in zip(grp, ys):
            a, b = label_map[p["key"]]
            tw = max(d.textlength(a, font=fa), d.textlength(b, font=fb))
            if side == "L":
                tx = 140
                lx = tx + tw + 28
                ex = max(lx + 24, p["X"] - 110)
            else:
                tx = W - 140 - tw
                lx = tx - 28
                ex = min(lx - 24, p["X"] + 110)
            d.line([(lx, y_ + 28), (ex, y_ + 28), (p["X"], p["Y"])], fill=(240, 242, 246, 215), width=3)
            d.ellipse([p["X"] - 9, p["Y"] - 9, p["X"] + 9, p["Y"] + 9], fill=ACC)
            d.text((tx, y_), a, font=fa, fill=WHITE)
            d.text((tx, y_ + 54), b, font=fb, fill=GREY)
    save(im, out_name)

LABEL_D = {
    "deckel":   ("Unibody-Deckel (MJF PA12)", "2,5 mm Wand · SlabLink-Top-Fenster"),
    "kuehler":  ("Kupferlamellen + Dichtung", "Dichter Luftkanal · 35 W Dauerlast"),
    "vc":       ("Vapor Chamber + 3 Heatpipes", "Auf Ryzen 7 PRO 8700GE (AM5)"),
    "slablink": ("SlabLink V17 (60 × 28 mm, 4L)", "Samtec SEARAY 80p + 48V mPOWER"),
    "lipo":     ("Fester 3S1P-LiPo (14 Wh)", "SlabBatt_3S + TI BQ25792 (ohne Supercaps)"),
    "platine":  ("Hauptplatine v13 (8L, schwarz)", "SiC654A/TDA21570 · XDPE19283B · USB5744"),
    "luefter":  ("3 × Noctua NF-A4x10 PWM", "Saugen kühl durch das Bodengitter an"),
    "boden":    ("Bodenplatte (206 × 125 × 4 mm)", "Ruthex-Einsätze · SEAM-20 / UMPT-02"),
}
draw_callouts(LAB.get("D", []), LABEL_D, "titel_D2.png")

LABEL_G = {
    "g_deckel":  ("MJF-PA12-Oberteil (3,0 mm Wand)", "120-mm-Hochdurchsatz-Gitter · 4× M3-Senkkopf"),
    "g_luefter": ("120-mm-PWM-Lüfter (Noctua NF-A12)", "Hoher statischer Druck von oben"),
    "g_shroud":  ("Venturi-Airflow-Shroud (PA12)", "Bündelt Luftstrom auf beide Kupferkühler"),
    "g_kuehler": ("2 × 1U/2U-Kupfer-Server-Kühlkörper", "Vapor-Chamber-Boden · 8× M3-Federschrauben"),
    "g_sxm":     ("2 × NVIDIA Tesla V100 SXM2 (je 300 W)", "140 × 78 mm · GV100-Die + 4× HBM2 (16/32 GB)"),
    "g_carrier": ("SlabGPU_V100_SXM2_Dual (195 × 175 mm)", "6L 2oz Schwarz · 4× MEG-Array · XT90 + 2× EPS"),
    "g_wanne":   ("Unterteil (215 × 195 × 44 mm, 2,85 L)", "16× Ruthex M3×5,7 · −77,8 % vs. PCIe-Box"),
}
draw_callouts(LAB.get("G", []), LABEL_G, "titel_G2.png")

# ================= 4. Szene K: Faktengepruefte V17-Privat-Bestellpreistafel (aus fc-bom #39) =================
PRICES_V17 = [
    ("Dual-V100-SXM2-Board (6L) + MJF-Case", "ca. 192 €"),
    ("Single-V100-SXM2-Board (6L) + MJF-Case", "ca. 108 €"),
    ("Dual-V100-SXM2-Dock kpl. (2× 16 = 32 GB)", "975–1.055 €"),
    ("Dual-V100-SXM2-Dock kpl. (2× 32 = 64 GB)", "1.975–2.055 €"),
    ("Single-V100-SXM2-Dock kpl. (16 GB, 500W)", "495–560 €"),
    ("SlabDock V17 (4L PCB + Bauteile + Case)", "ca. 65 €"),
    ("SlabLink V17 (4L + SEARAY 80p + 48V)", "ca. 36 €"),
    ("SlabBatt_3S Failsafe inkl. 3S1P-LiPo", "ca. 18 €"),
    ("Slab V17 Hauptplatine BOM (Privat-Upgrade)", "ca. 215 €"),
]
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
im = shade(im, (W - 1660, 0, W, H), 220, 110)
d = ImageDraw.Draw(im)
x0, y = W - 1500, 175
d.line([(x0, y - 34), (x0 + 120, y - 34)], fill=ACC, width=6)
d.text((x0 + 145, y - 52), "100 % PRIVAT BESTELLBAR · INKL. 19 % MWST. & DDP", font=F(F_SEMI, 32), fill=GREEN)
d.text((x0, y), "Privat-Preise V17", font=F(F_SEMI, 88), fill=WHITE)
d.text((x0 + 4, y + 115), "Einzelstück-Preise ohne Gewerbe (JLCPCB, PCBWay, Mouser, DigiKey, LCSC, eBay)", font=F(F_REG, 34), fill=GREY)
y += 195
for name, price in PRICES_V17:
    d.text((x0, y), name, font=T3_R, fill=WHITE)
    w_ = d.textlength(price, font=T3)
    d.text((W - 165 - w_, y), price, font=T3, fill=ACC)
    y += 72
y += 18
d.line([(x0, y), (W - 165, y)], fill=(90, 94, 102, 255), width=2)
y += 28
d.text((x0, y), "Dual-V100-SXM2-Cluster-Dock komplett (32 GB HBM2, 750W, Noctua)", font=F(F_SEMI, 38), fill=WHITE)
y += 56
d.text((x0, y), "ca. 975 – 1.055 €", font=F(F_BOLD, 84), fill=ACC)
y += 120
for ln in (
    "• JLCPCB / PCBWay: immer EuroPacket DDP wählen (spart 15 € Zollpauschale).",
    "• Mouser.de & DigiKey.de: ab 75 € Warenwert versandkostenfrei & DDP verzollt.",
    "• Hauptplatinen-BOM durch BQ25792 & Wegfall Supercaps um 36 € günstiger.",
):
    d.text((x0, y), ln, font=F(F_REG, 34), fill=GREY)
    y += 50
save(im, "titel_K2.png")

# ================= 5. Szene P: 4 Hochaufloesende Schwarze KiCad-10-Platinen-Tafeln (p0..p3.png) =================
def load_black_pcb(path, force_black_mask=False):
    """Laedt ein KiCad-Render-PNG, entfernt den weissen Hintergrund und korrigiert bei Bedarf oliv-braunes FR4 auf Mattschwarz."""
    im = Image.open(path).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    r, g, b, a = arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3]
    # Weissen/hellgrauen Hintergrund transparent bzw. dunkel-studiofarben machen
    whiteness = np.minimum(np.minimum(r, g), b)
    spread = np.maximum(np.maximum(r, g), b) - whiteness
    bg_mask = (whiteness > 215) & (spread < 18)
    # Sanfter Alpha-Uebergang am Platinenrand
    bg_soft = np.clip((whiteness - 205.0) / 35.0, 0.0, 1.0) * (spread < 22)
    arr[..., 3] = a * (1.0 - bg_soft)

    if force_black_mask:
        # Oliv-gruenes/braunes oder dunkelgruenes FR4-Dielektrikum (kein Gold/Blau/Weiss/Kupfer)
        is_olive = (g > b + 5) & (g > r * 0.82) & (g < 155) & (r < 140) & (b < 110) & ((r - g) < 18)
        arr[is_olive, 0] = arr[is_olive, 1] * 0.17
        arr[is_olive, 1] = arr[is_olive, 1] * 0.18
        arr[is_olive, 2] = arr[is_olive, 1] * 0.21
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def build_pcb_slide(idx, header, sub, badge, left_img_path, right_img_path, force_black_l=False, force_black_r=False):
    bg = Image.new("RGBA", (W, H), (16, 17, 20, 255))
    # Dezenter Studio-Vignetten-Verlauf
    d = ImageDraw.Draw(bg)
    d.rectangle([120, 110, W - 120, H - 500], fill=(22, 24, 28, 255), outline=(52, 56, 64, 255), width=2)

    # Kopfzeile oben im Platinen-Showcase
    d.line([(180, 165), (290, 165)], fill=ACC, width=6)
    d.text((315, 146), badge, font=F(F_SEMI, 34), fill=GREEN)
    d.text((180, 188), header, font=F(F_SEMI, 68), fill=WHITE)
    d.text((184, 275), sub, font=F(F_REG, 40), fill=GREY)

    # Zwei Platinen-Ansichten nebeneinander (links & rechts)
    boxes = [
        (160, 350, W // 2 - 40, H - 530),
        (W // 2 + 40, 350, W - 160, H - 530),
    ]
    for (bx0, by0, bx1, by1), pth, fb in zip(boxes, (left_img_path, right_img_path), (force_black_l, force_black_r)):
        if not os.path.exists(pth):
            continue
        pim = load_black_pcb(pth, force_black_mask=fb)
        # Auf Non-Transparent Bounding-Box zuschneiden
        bbox = pim.getbbox()
        if bbox:
            pim = pim.crop(bbox)
        bw, bh = bx1 - bx0, by1 - by0
        s = min(bw / pim.width, bh / pim.height) * 0.92
        nw, nh = max(1, int(pim.width * s)), max(1, int(pim.height * s))
        pim = pim.resize((nw, nh), Image.LANCZOS)
        px = bx0 + (bw - nw) // 2
        py = by0 + (bh - nh) // 2
        bg.alpha_composite(pim, (px, py))

    bg.convert("RGB").save(os.path.join(OUT, f"p{idx}.png"))

build_pcb_slide(
    0,
    "SlabGPU_V100_SXM2_Dual (195 × 175 mm · 6 Lagen · 2 oz)",
    "2× V100 SXM2 (140×78 mm, 2× 300 W) · 4× 400p MEG-Array 74221-101LF · 2× OCuLink 4i (A=RX/B=TX) · XT90 90A + 2× EPS-8-Pin · TPS563201 Buck",
    "DRC: 0 VERSTÖSSE / 0 UNVERBUNDEN · SCHWARZ #000000 · ENIG",
    os.path.join(SB, "boards", "v100_sxm2", "SlabGPU_V100_SXM2_Dual", "SlabGPU_V100_SXM2_Dual_top.png"),
    os.path.join(SB, "boards", "v100_sxm2", "SlabGPU_V100_SXM2_Dual", "SlabGPU_V100_SXM2_Dual_oben_flach.png"),
)

build_pcb_slide(
    1,
    "SlabGPU_V100_SXM2_Single (165 × 105 mm · 6 Lagen · 2 oz)",
    "1× V100 SXM2 (300 W, 16/32 GB) · 2× 400p MEG-Array · 1× OCuLink 4i · XT90 90A + EPS-8-Pin · 3× 470 µF Polymer · 4-Pin PWM-Lüfterheader",
    "DRC: 0 VERSTÖSSE / 0 UNVERBUNDEN · SCHWARZ #000000 · ENIG",
    os.path.join(SB, "boards", "v100_sxm2", "SlabGPU_V100_SXM2_Single", "SlabGPU_V100_SXM2_Single_top.png"),
    os.path.join(SB, "boards", "v100_sxm2", "SlabGPU_V100_SXM2_Single", "SlabGPU_V100_SXM2_Single_oben_flach.png"),
)

build_pcb_slide(
    2,
    "SlabLink_V17 (60 × 28 mm · 4L) & SlabDock V17 (210 × 165 mm · 4L)",
    "Links: SlabLink_V17 mit 80-Pol Samtec SEARAY (USB4 40G P2P) + 48V/18A mPOWER (>11,7 mm getrennt) · Rechts: SlabDock 4L mit SMBJ58A TVS",
    "BEIDE BOARDS DRC: 0 VERSTÖSSE / 0 UNVERBUNDEN · SCHWARZ #000000",
    os.path.join(SB, "boards", "v17", "SlabLink_V17", "SlabLink_V17_oben_flach.png"),
    os.path.join(SB, "boards", "dock", "SlabDock", "SlabDock_oben_flach.png"),
    force_black_l=True,
    force_black_r=True,
)

build_pcb_slide(
    3,
    "SlabBoard_v13 Hauptplatine (157 × 119 mm · 8L) & SlabBatt_3S (68 × 18 mm)",
    "Hauptplatine: 0 DRC-Verstöße, 8024/8024 eindeutige UUIDs, AM5 LGA1718, SiC654A/TDA21570, XDPE19283B · SlabBatt_3S: DRC 0/0, 5A SF-1206F500-2",
    "16/17 AKTIVE BOARDS BESTELLFERTIG (DRC 0/0) · UUID-BUG BEHOBEN",
    os.path.join(SB, "boards", "bilder", "slabv13_top_schwarz.png"),
    os.path.join(SB, "boards", "bilder", "slabv13_bottom_schwarz.png"),
)

# ================= 6. Schlusstafel (titel_ende.png) =================
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
f_ = F(F_SEMI, 230)
w_ = d.textlength("SLAB V17", font=f_)
d.text(((W - w_) / 2, H / 2 - 210), "SLAB V17", font=f_, fill=WHITE)

f2 = F(F_REG, 56)
s = "Slab V17 · SlabLink 40G · SlabDock 4L · Single & Dual V100 SXM2 Chip-Dock · Slab Display 27″"
w_ = d.textlength(s, font=f2)
d.text(((W - w_) / 2, H / 2 + 100), s, font=f2, fill=ACC)

f3 = F(F_REG, 40)
s = "2560 × 1440 · 30 fps · Blender 4.4 EEVEE Next · 16/17 KiCad-10-Platinen DRC 0/0 · 9 wasserdichte CAD-STLs · 100 % privat bestellbar"
w_ = d.textlength(s, font=f3)
d.text(((W - w_) / 2, H - 190), s, font=f3, fill=GREY)
save(im, "titel_ende.png")

print("titles_v17.py fertig: Alle Titel, Tafeln, Callouts und KiCad-Platinen-Showcases in", OUT)
