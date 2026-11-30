# -*- coding: utf-8 -*-
"""Produkt-Datenblatt (PDF, 2 Seiten A4 quer) für den Slab.
Seite 1: Hero + Positionierung + Kern-Specs
Seite 2: Oekosystem (Monitor/Dock/e-GPU), Innenraum, technische Daten
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.image as mpimg
import os

ROOT = r"."
IMG = os.path.join(ROOT, "blender", "out")
OUTPDF = os.path.join(ROOT, "Slab_Datenblatt.pdf")

BG = "#0f1116"
FG = "#e8ecf5"
DIM = "#9aa6bd"
GOLD = "#d9a441"

def page_header(fig, title, subtitle=None):
    fig.patch.set_facecolor(BG)
    fig.text(0.045, 0.935, title, color=FG, fontsize=26, fontweight="bold", va="top")
    if subtitle:
        fig.text(0.047, 0.885, subtitle, color=DIM, fontsize=11, va="top")
    fig.add_artist(plt.Line2D([0.045, 0.955], [0.858, 0.858], color="#2a3040", lw=1.0))

def footer(fig, txt):
    fig.text(0.045, 0.045, txt, color="#5f6b85", fontsize=8)
    fig.text(0.955, 0.045, "SLAB · NODE 1", color="#5f6b85", fontsize=8, ha="right")

with PdfPages(OUTPDF) as pdf:
    # ---------------- Seite 1 ----------------
    fig = plt.figure(figsize=(11.69, 8.27))
    page_header(fig, "SLAB  NODE 1",
                "Ein Personal Computer, der flach ist wie ein Brett – und still wie einer, der nicht da ist.")
    ax = fig.add_axes([0.045, 0.30, 0.60, 0.52])
    hero = os.path.join(IMG, "produkt_hero.png")
    if os.path.exists(hero):
        ax.imshow(mpimg.imread(hero))
    ax.axis("off")

    spec_x, spec_y = 0.640, 0.80
    rows = [
        ("Prozessor", "Ryzen 7 PRO 8700GE, AM5, 35–45 W"),
        ("Speicher", "2 × DDR5 SO-DIMM"),
        ("Massenspeicher", "2 × M.2 2280 PCIe 4.0"),
        ("Grafik intern", "Radeon 780M (iGPU)"),
        ("Grafik extern", "OCuLink 4i, PCIe 4.0 ×4"),
        ("Hinten", "USB-C 140 W · 3× USB-A · HDMI"),
        ("Vorn", "USB-C 10G · USB-A · Klinke"),
        ("Funk", "M.2 2230 WLAN 6E + BT"),
        ("Abmessungen", "206 × 125 × 22 mm"),
        ("Kühlung", "Vapour Chamber + 3× NF-A4x10"),
        ("Gehäuse", "Alu unibody, schwarz, Silberfase"),
        ("Strom", "USB-C PD 140 W / PWR-Modul"),
    ]
    fig.text(spec_x, spec_y + 0.035, "TECHNISCHE DATEN", color=GOLD, fontsize=10, fontweight="bold")
    y = spec_y
    for k, v in rows:
        fig.text(spec_x, y, k, color=FG, fontsize=8.2)
        fig.text(spec_x + 0.095, y, v, color=DIM, fontsize=8.2)
        y -= 0.034
    fig.text(0.045, 0.24,
             "Entworfen als eigenständige Plattform: das Board ist selbstgebaut, die Kühlung ist Teil des Gehäuses,\n"
             "und der Rechner verschwindet hinter dem Monitor, statt daneben zu stehen.",
             color=DIM, fontsize=10, linespacing=1.5)
    footer(fig, "Datenblatt · Stand R120 · Entwurf, keine Serienfertigung")
    pdf.savefig(fig, facecolor=BG)
    plt.close(fig)

    # ---------------- Seite 2 ----------------
    fig = plt.figure(figsize=(11.69, 8.27))
    page_header(fig, "Das System", "Slab, Dock, Monitor und e-GPU teilen eine Formsprache.")

    ax1 = fig.add_axes([0.045, 0.44, 0.44, 0.36])
    p2 = os.path.join(IMG, "monitor_hinten.png")
    if os.path.exists(p2):
        ax1.imshow(mpimg.imread(p2))
    ax1.axis("off")
    fig.text(0.045, 0.400, "Der Slab dockt magnetisch an die Rückseite\ndes Monitors – 25 Pogo-Pins, 4 Magnete.",
             color=DIM, fontsize=8.4, linespacing=1.5)

    ax2 = fig.add_axes([0.52, 0.44, 0.44, 0.36])
    p3 = os.path.join(ROOT, "out", "plan_grundriss.png")
    if os.path.exists(p3):
        ax2.imshow(mpimg.imread(p3))
    ax2.axis("off")
    fig.text(0.52, 0.400, "Innenraum 1:1 – Sockel links, zwei SO-DIMMs\nrechts, Kühlung in der rechten Kammer.",
             color=DIM, fontsize=8.4, linespacing=1.5)

    rows2 = [
        ("Platine", "157 × 119 mm, 8 Lagen, schwarz, ENIG, 1,55 mm"),
        ("Sockel", "AM5 LGA1718, 0,94 / 0,47 mm Raster, 1.718 Pads"),
        ("Kühlung", "85 Kupferlamellen, 3 Heatpipes, PTM7950, 35–45 W"),
        ("Lüfter", "3 × Noctua NF-A4x10 5V PWM, Abluft seitlich"),
        ("Gehäuse", "206 × 125 × 22 mm, 2,5-mm-Radien, matt schwarz"),
        ("Akku", "68 × 50 × 7 mm Pouch, unter dem Deckel"),
        ("Dock", "25 Pogo-Pins + 4 Magnete, 62 × 14 mm Goldplatte"),
        ("Monitor", "600 × 340 × 10 mm Panel, Silberkante, Standfuß"),
    ]
    fig.text(0.045, 0.325, "SYSTEMDATEN", color=GOLD, fontsize=10, fontweight="bold")
    y = 0.290
    for k, v in rows2:
        fig.text(0.045, y, k, color=FG, fontsize=8.6)
        fig.text(0.135, y, v, color=DIM, fontsize=8.6)
        y -= 0.026

    fig.text(0.045, 0.075,
             "Status: Layout geprüft (DRC 0), Fertigung der Hauptplatine noch nicht freigegeben – "
             "Sockel-Fanout, Spannungsrails und ESD-Schutz sind offene Arbeitsschritte.",
             color="#e0b060", fontsize=9)
    footer(fig, "Datenblatt · Stand R120")
    pdf.savefig(fig, facecolor=BG)
    plt.close(fig)

print("geschrieben:", OUTPDF)
