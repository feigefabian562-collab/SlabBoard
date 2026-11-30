# -*- coding: utf-8 -*-
"""K1 – Impedanz-Bahnbreiten fuer den Slab-Stackup berechnen (Microstrip, aussen).

Stackup (SlabBoard.kicad_pcb): F.Cu 18 µm / Prepreg 0,10 mm / In1 GND, Er 4,1.
Aussenlagen sind die einzigen impedanzkontrollierten Lagen (Eurocircuits-Pool).
Formeln: Hammerstad/Jensen (Microstrip), Naeherung fuer gekoppelte Microstrips.
"""
import math

H = 0.100        # mm Prepreg F.Cu -> In1
T = 0.018        # mm Kupfer
ER = 4.1

def z0_microstrip(w, h=H, t=T, er=ER):
    # effektive Breite (Dickenkorrektur)
    we = w + (t / math.pi) * (1 + math.log(2 * h / t)) if w > 0 else w
    u = we / h
    if u <= 1:
        ee = (er + 1) / 2 + (er - 1) / 2 * (1 / math.sqrt(1 + 12 / u) + 0.04 * (1 - u) ** 2)
        z = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    else:
        ee = (er + 1) / 2 + (er - 1) / 2 * (1 / math.sqrt(1 + 12 / u))
        z = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z

def solve_w(target, **kw):
    lo, hi = 0.05, 2.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if z0_microstrip(mid, **kw) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def zdiff(w, s, h=H, t=T, er=ER):
    z0 = z0_microstrip(w, h, t, er)
    return 2 * z0 * (1 - 0.48 * math.exp(-0.96 * s / h))

print("Einzelleitung (Microstrip, h = 0,10 mm, Er 4,1):")
for target in (40, 42.5, 45, 50, 55):
    w = solve_w(target)
    print("  Z0 = %5.1f Ohm  ->  W = %.3f mm" % (target, w))

print("\nDifferenzpaare (S = 0,15 mm / 0,20 mm):")
for zt, s in ((85, 0.15), (85, 0.20), (90, 0.15), (90, 0.20), (100, 0.15), (100, 0.20)):
    # W suchen, sodass zdiff(W,S) == zt
    lo, hi = 0.05, 2.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if zdiff(mid, s) > zt:
            lo = mid
        else:
            hi = mid
    w = (lo + hi) / 2
    print("  Zdiff = %3d Ohm, S = %.2f mm  ->  W = %.3f mm (Z0 je Leiter %.1f Ohm)" % (zt, s, w, z0_microstrip(w)))

# Kontrolle: was macht die aktuelle 0,2-mm-Bahn?
print("\nKontrolle bestehender Breiten (h=0,10):")
for w in (0.15, 0.2, 0.25, 0.3):
    print("  W = %.2f mm -> Z0 = %.1f Ohm" % (w, z0_microstrip(w)))
