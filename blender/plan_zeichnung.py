# -*- coding: utf-8 -*-
"""Technische Zeichnung des Slab-Innenraums, massstabsgetreu.
Blatt 1: Grundriss (Deckel aus). Blatt 2: Schnitt (Hoehenstapel).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
import os

ROOT = r"."
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

CASE_W, CASE_H = 206.0, 125.0
BX0, BY0 = -95.5, 59.5          # Board linke obere Ecke (case-Koordinaten)
BW, BH = 157.1, 119.1

def P(xl, yl):
    return (BX0 + xl, BY0 - yl)

# ---------------------------------------------------------------- Blatt 1
fig, ax = plt.subplots(figsize=(15.5, 10.2), dpi=110)
fig.patch.set_facecolor("#12141a")
ax.set_facecolor("#12141a")
ax.add_patch(Rectangle((-CASE_W/2, -CASE_H/2), CASE_W, CASE_H, fill=False, ec="#8a93a6", lw=2.2))
ax.add_patch(Rectangle((-CASE_W/2+2.5, -CASE_H/2+2.5), CASE_W-5, CASE_H-5, fill=False, ec="#3a4152", lw=0.8, ls="--"))

# Board
ax.add_patch(Rectangle((BX0, BY0-BH), BW, BH, fc="#1b1f27", ec="#4a5568", lw=1.6))
ax.text(BX0 + 4, BY0 - BH - 5.5, "Board 157,1 × 119,1 mm · 8 Lagen · schwarz", color="#9aa6bd", fontsize=8)

def rm(xl, yl, w, h, fc, ec, label, fs=7.5, dy=-3.0, alpha=1.0):
    x, y = P(xl, yl)
    ax.add_patch(Rectangle((x - w/2, y - h/2), w, h, fc=fc, ec=ec, lw=1.0, alpha=alpha))
    if label:
        ax.text(x, y + dy, label, color="#e8ecf5", fontsize=fs, ha="center", va="center")

# Sockel + Kuehler
rm(36, 60, 56, 56, "#2b3242", "#5f6b85", "AM5-Sockel\n56 × 56", 8, 0)
rm(36, 60, 40, 40, "#3d4659", "#73819c", "Heatspreader", 7, 0)
# Kuehlerblock + Vapour
ax.add_patch(Rectangle((P(36,60)[0]-30.2, P(36,60)[1]-48.2), 60.4, 96.4, fill=False, ec="#c9a227", lw=1.6, ls="-"))
ax.text(P(36,60)[0], P(36,60)[1]+52, "Kühlerblock + Vapour Chamber", color="#e5c05a", fontsize=8, ha="center")
# Lamellen (rechts)
ax.add_patch(Rectangle((78.7-20.75, 0.5-59.4), 41.5, 118.8, fc="#8a5a1a", ec="#e5c05a", lw=1.2, alpha=0.55))
ax.text(78.7, -52, "Kupferlamellen\n41,5 × 118", color="#ffd98a", fontsize=7.5, ha="center")
# Luefter
for i in range(3):
    y = -40 + i*40
    ax.add_patch(Rectangle((78-20, y-20), 40, 40, fc="#1f242e", ec="#6b7690", lw=1.2))
    ax.add_patch(Circle((78, y), 6.5, fc="#2d3542", ec="#8a93a6", lw=0.8))
    ax.text(78, y-25, "NF-A4x10", color="#a8b3c7", fontsize=6.5, ha="center")
# VRM
for i in range(6):
    rm(17 + i*7.5, 20.2, 6.5, 6.5, "#2b3242", "#5f6b85", "", 6)
ax.text(P(17, 20.2)[0] + 18, P(17, 20.2)[1] + 8, "VRM 6 Phasen", color="#e8ecf5", fontsize=7.5, ha="center")
# DIMMs
rm(115, 39, 80, 8, "#2f3a2f", "#7fae7f", "DDR5 SO-DIMM A", 7.5, -7)
rm(115, 18.2, 80, 8, "#2f3a2f", "#7fae7f", "DDR5 SO-DIMM B", 7.5, -7)
# M.2
rm(74.5, 107.5, 10, 23, "#2b3242", "#5f6b85", "", 6)
ax.text(P(74.5, 107.5)[0]+9, P(74.5, 107.5)[1], "M.2 SSD 1", color="#e8ecf5", fontsize=7, va="center")
rm(74.5, 84, 10, 23, "#2b3242", "#5f6b85", "", 6)
ax.text(P(74.5, 84)[0]+9, P(74.5, 84)[1], "M.2 SSD 2", color="#e8ecf5", fontsize=7, va="center")
rm(90, 64, 10, 23, "#2b3242", "#5f6b85", "", 6)
ax.text(P(90, 64)[0]+9, P(90, 64)[1], "M.2 WLAN", color="#e8ecf5", fontsize=7, va="center")
# Stecker
conns = [(70, 4.1, 12, 10, "USB-C 140 W"), (103, 6.6, 17, 10, "HDMI"), (143.1, 6.5, 16.5, 8, "OCuLink"),
         (20.3, 5.7, 15, 13, "USB-A"), (36.1, 5.7, 15, 13, ""), (51.8, 5.7, 15, 13, ""),
         (24, 114.8, 11, 10, "USB-C vorn"), (51, 112.9, 15, 12, "USB-A vorn"), (36, 111.5, 11, 10, "Audio")]
for (xl, yl, w, h, nm) in conns:
    rm(xl, yl, w, h, "#3a2f1f", "#c9a227", "", 6)
    if nm:
        x, y = P(xl, yl)
        ax.text(x, y + (9 if yl < 60 else -9), nm, color="#ffd98a", fontsize=6.8, ha="center")
# Akku
ax.add_patch(Rectangle((-30.0, -54.0), 68.0, 50.0, fc="#233a2b", ec="#5fae7f", lw=1.2, alpha=0.65))
ax.text(4.0, -29, "Akku-Pouch\n68 × 50 × 7 (neu)", color="#9fe0b8", fontsize=7.5, ha="center")
# Konflikt 1: Akku ueber den M.2-Slots
ax.annotate("", xy=(-20, -40), xytext=(-62, -72),
            arrowprops=dict(arrowstyle="->", color="#ff7b7b", lw=1.5))
ax.add_patch(Circle((-64, -75), 3.2, fc="#ff7b7b", ec="none"))
ax.text(-64, -75, "1", color="#12141a", fontsize=9, fontweight="bold", ha="center", va="center")
ax.text(-58, -76.5, "Akku deckt die M.2-Slots ab (Einbau/Zugang, Wärme)", color="#ff8f8f", fontsize=8, ha="left")
# Konflikt 2: Akku zu dick fuer den Spalt Board->Vapour (nur im Schnitt sichtbar)
ax.annotate("", xy=(30, -4), xytext=(62, -66),
            arrowprops=dict(arrowstyle="->", color="#ffb347", lw=1.5))
ax.add_patch(Circle((64, -69), 3.2, fc="#ffb347", ec="none"))
ax.text(64, -69, "2", color="#12141a", fontsize=9, fontweight="bold", ha="center", va="center")
ax.text(68, -70.5, "Akku (9 mm) passt nicht in den 8,05-mm-Spalt → siehe Schnitt", color="#ffc27a", fontsize=8, ha="left")

ax.set_xlim(-118, 118); ax.set_ylim(-78, 82)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("SLAB – Innenraum, Grundriss (Deckel abgenommen) · Maßstab 1:1 in mm",
             color="#e8ecf5", fontsize=12, pad=14)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "plan_grundriss.png"), facecolor=fig.get_facecolor())
print("geschrieben: plan_grundriss.png")

# ---------------------------------------------------------------- Blatt 2: Schnitt
fig, ax = plt.subplots(figsize=(15, 6.4), dpi=110)
fig.patch.set_facecolor("#12141a"); ax.set_facecolor("#12141a")

def lay(z0, z1, label, color, x0=-95, x1=60, text_dy=0.0):
    ax.add_patch(Rectangle((x0, z0), x1-x0, z1-z0, fc=color, ec="#8a93a6", lw=1.0))
    if label:
        ax.text((x0+x1)/2, (z0+z1)/2 + text_dy, label, color="#e8ecf5", fontsize=8, ha="center", va="center")

lay(0, 2.0, "Gehäuseboden 2 mm", "#232833")
lay(2.0, 3.55, "Board 1,55 mm (8 Lagen)", "#1b2740")
lay(3.6, 9.5, "AM5-Sockel 5,9 mm", "#2b3242", -52, -20)
lay(9.5, 11.5, "Heatspreader 2 mm", "#3d4659", -52, -20)
lay(11.6, 15.0, "Vapour Chamber 3,4 mm", "#4a5568", -95, 60)
lay(15.0, 18.0, "Kühlerblock + Heatpipes", "#556277", -95, -30)
# Lamellen rechts
ax.add_patch(Rectangle((58, 10.8), 41, 7.1, fc="#8a5a1a", ec="#e5c05a", lw=1.2, alpha=0.8))
ax.text(78.5, 14.4, "Kupferlamellen", color="#ffd98a", fontsize=8, ha="center", va="center")
# Luefter rechts
for i in range(1):
    ax.add_patch(Rectangle((58, 0.5), 40, 10, fc="#1f242e", ec="#6b7690", lw=1.2))
ax.text(78, 5.5, "3× NF-A4x10", color="#a8b3c7", fontsize=7.5, ha="center", va="center")
# Deckel
ax.add_patch(Rectangle((-103, 20.5), 206, 1.5, fc="#2b3242", ec="#8a93a6", lw=1.0))
ax.text(0, 21.2, "Deckel 1,5 mm", color="#e8ecf5", fontsize=8, ha="center", va="center")
# Akku
ax.add_patch(Rectangle((-30.0, 3.8), 68.0, 7.0, fc="#233a2b", ec="#5fae7f", lw=1.2, alpha=0.8))
ax.text(4.0, 7.3, "Akku 7 mm (neu)", color="#9fe0b8", fontsize=7.5, ha="center", va="center")
# Konflikt 2: Akku durchdringt die Vapour Chamber
ax.annotate("", xy=(40, 10.6), xytext=(78, 24.5),
            arrowprops=dict(arrowstyle="->", color="#5fae7f", lw=1.6))
ax.add_patch(Circle((80, 25.2), 1.6, fc="#5fae7f", ec="none"))
ax.text(80, 25.2, "OK", color="#12141a", fontsize=7, fontweight="bold", ha="center", va="center")
ax.text(83, 25.2, "Akku 7 mm liegt im 8,05-mm-Spalt (1,05 mm Luft) – geloest", color="#9fe0b8", fontsize=8, va="center")
# Spaltmass
ax.annotate("", xy=(-70, 3.55), xytext=(-70, 11.6), arrowprops=dict(arrowstyle="<->", color="#7fd4ff", lw=1.2))
ax.text(-73, 7.6, "8,05 mm", color="#7fd4ff", fontsize=7.5, rotation=90, va="center", ha="center")
ax.text(-60, 1.0, "unter dem Board: nur 2 mm → Akku dort unmöglich", color="#9aa6bd", fontsize=7.5, ha="left")
# Luftstrom
arr = FancyArrowPatch((100, 6), (140, 6), arrowstyle="-|>", mutation_scale=18, color="#7fd4ff", lw=2)
ax.add_patch(arr)
ax.text(146, 6, "Abluft", color="#7fd4ff", fontsize=8, va="center")

# Masse
ax.annotate("", xy=(-108, 0), xytext=(-108, 22), arrowprops=dict(arrowstyle="<->", color="#9aa6bd", lw=1.2))
ax.text(-111, 11, "22 mm", color="#9aa6bd", fontsize=8, rotation=90, va="center", ha="center")

ax.set_xlim(-125, 160); ax.set_ylim(-3, 27)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("SLAB – Schnitt durch Sockel/Lüfter (Höhenstapel, mm)", color="#e8ecf5", fontsize=12, pad=12)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "plan_schnitt.png"), facecolor=fig.get_facecolor())
print("geschrieben: plan_schnitt.png")
