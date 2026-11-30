#!/usr/bin/env python3
"""Slab V6: Geometrie- und Rechenprüfung (ohne Abhängigkeiten).
Koordinaten wie im 3D-Modell: X nach rechts (0..206), Y nach hinten (0..125), Z nach oben (0..22), mm.
Prüft Heatpipe-Abstände, Kollisionen von Akku, Heatpipes, Steckern und Kühlteilen, Höhen,
und rechnet Strom, Wärme und Akkulaufzeit (Überschlag, keine Messung)."""
import math, json, sys

W_PIPE, T_PIPE, Z_PIPE = 8.5, 2.2, (18.2, 20.4)        # flach gepresste Ø6-Heatpipe
STEP = 0.5

def arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r*math.cos(math.radians(a0 + (a1 - a0)*i/n)), cy + r*math.sin(math.radians(a0 + (a1 - a0)*i/n))) for i in range(n + 1)]

def pipe(y0, r1, r2, tail):
    """Gerade ab X 20, konzentrischer S-Bogen (Mitte 1: (26, 90), Mitte 2: (75.2, 60)), dann gerade bis X 161, dann tail."""
    pts = [(20.0, y0)]
    pts += arc(26, 90, r1, -90, -45)            # Linksbogen, 0° -> 45°
    a = pts[-1]; d = 13.58 / math.sqrt(2)
    pts.append((a[0] + d, a[1] + d))           # Diagonale 45°
    pts += arc(75.2, 60, r2, 135, 90)[1:]      # Rechtsbogen zurück auf 0°
    pts.append((161.0, pts[-1][1]))
    pts += tail
    return pts

P1 = pipe(52, 38, 18, arc(161, 60, 18, 90, 0)[1:] + [(179, 30), (179, 8)])
P2 = pipe(62, 28, 28, arc(161, 60, 28, 90, 0)[1:] + [(189, 45)])
P3 = pipe(72, 18, 38, [(180, 98), (199, 98)])
PIPES = {'P1': P1, 'P2': P2, 'P3': P3}

def dense(pts):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / STEP))
        out += [(x0 + (x1 - x0)*i/n, y0 + (y1 - y0)*i/n) for i in range(n)]
    out.append(pts[-1]); return out

D = {k: dense(v) for k, v in PIPES.items()}

def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay; L = dx*dx + dy*dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax)*dx + (py - ay)*dy) / L))
    return math.hypot(px - ax - t*dx, py - ay - t*dy)

def pipe_rect_gap(pts, r):
    """kleinster Abstand Rohrkante (Breite 8,5) zu Rechteck (x0,x1,y0,y1) in XY; negativ = Überschneidung"""
    x0, x1, y0, y1 = r; best = 1e9
    for x, y in pts:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        best = min(best, math.hypot(dx, dy) - W_PIPE/2)
    return best

def pipe_circ_gap(pts, cx, cy, rr):
    return min(math.hypot(x - cx, y - cy) for x, y in pts) - rr - W_PIPE/2

res = {'ok': [], 'fail': []}
def check(name, val, lim, unit='mm'):
    (res['ok'] if val >= lim else res['fail']).append(f"{name}: {val:.2f} {unit} (Grenze {lim} {unit})")

# 1) Rohr zu Rohr (Mittellinien, nur wo beide parallel verlaufen: X 20..161)
for a, b in (('P1', 'P2'), ('P2', 'P3'), ('P1', 'P3')):
    pa = [p for p in D[a] if p[0] <= 161]; pb = [p for p in D[b] if p[0] <= 161]
    dmin = min(min(math.hypot(x - u, y - v) for u, v in pb) for x, y in pa[::2])
    check(f"Heatpipe {a}-{b} Mittenabstand (X 20-161)", dmin, W_PIPE + 1.0)
# im Lamellenbereich
for a, b in (('P1', 'P2'), ('P2', 'P3'), ('P1', 'P3')):
    pa = [p for p in D[a] if p[0] >= 161]; pb = [p for p in D[b] if p[0] >= 161]
    if pa and pb:
        dmin = min(min(math.hypot(x - u, y - v) for u, v in pb) for x, y in pa)
        check(f"Heatpipe {a}-{b} Mittenabstand (Lamellen)", dmin, W_PIPE + 1.0)

# 2) Teile, die in der Höhe der Heatpipes (Z 18,2-20,4) liegen
TALL = {
    'Akku samt Wanne und Dämmstreifen': (77, 152.5, 5.5, 72.0),
    'RJ45 (bis Z 20,5)': (119, 135, 103, 124),
    'Federklammer hinten (Z 18,2-18,9)': (8, 70, 104, 110),
    'Federklammer vorn': (8, 70, 14, 20),
    'Klammerarm vorn links': (18, 24, 20, 42), 'Klammerarm vorn rechts': (54, 60, 20, 42),
    'Klammerarm hinten links (kurz)': (18, 24, 103, 104), 'Klammerarm hinten Mitte (kurz)': (40, 46, 103, 104),
}
for k, r in TALL.items():
    for pn, pts in D.items():
        check(f"{pn} zu {k}", pipe_rect_gap(pts, r), 0.5)
for (X, Y) in [(12, 17), (66, 17), (12, 107), (66, 107)]:
    for pn, pts in D.items():
        check(f"{pn} zu Schraubenkopf ({X}/{Y}) r 3,2", pipe_circ_gap(pts, X, Y, 3.2), 0.5)
# Kühlplatte: Rohre müssen bis X 64 auf der Platte liegen (Y 39-103)
for pn, pts in D.items():
    on = [p for p in D[pn] if p[0] <= 64]
    check(f"{pn} liegt über der Kühlplatte (Abstand zum Plattenrand)", min(min(y - 39, 103 - y) for x, y in on) - W_PIPE/2, 0.0)

# 3) Akku zu Nachbarn (Z überlappt mit Akku Z 11,2-20,8)
BAT = (77, 152.5, 5.5, 72.0)
def rgap(a, b):
    dx = max(b[0] - a[1], a[0] - b[1], 0); dy = max(b[2] - a[3], a[2] - b[3], 0)
    if dx == 0 and dy == 0: return -min(a[1] - b[0], b[1] - a[0], a[3] - b[2], b[3] - a[2])
    return math.hypot(dx, dy)
NEAR = {
    'Stahlscheibe Fuß (158/9) r 5': ('c', 158, 9, 5),
    'Stahlscheibe Fuß (14/9) r 5': ('c', 14, 9, 5),
    'Akkustecker J19 + Stecker (bis Z 12,4)': ('r', (76, 86, 72.6, 81.6)),
    'Socket-Hebel X 68,4-70': ('r', (68.4, 70.0, 33, 88)),
    'Antennenkabel rechts X 153,7-154,7': ('r', (153.7, 154.7, 5, 70)),
    'Lüfterkabel X 157,1-162': ('r', (157.1, 162, 38, 88)),
    'Klinkenbuchse': ('r', (36, 42, 1.5, 13)), 'USB-A vorn': ('r', (46.85, 61.15, 1.5, 15.5)),
    'WLAN-Karte (Z 10,85-13,05)': ('r', (116.43, 146.43, 74.9, 96.9)), 'Lüfterstecker J17': ('r', (152.9, 157.1, 76, 82)),
    'Leitblech Lamellen X 160,4': ('r', (160.4, 161, 3.6, 122.4)),
    'Kühlplatte (bis X 64)': ('r', (16, 64, 39, 103)),
}
for k, v in NEAR.items():
    if v[0] == 'c':
        _, cx, cy, rr = v; dx = max(BAT[0] - cx, 0, cx - BAT[1]); dy = max(BAT[2] - cy, 0, cy - BAT[3])
        check(f"Akku zu {k}", math.hypot(dx, dy) - rr, 0.3)
    else:
        check(f"Akku zu {k}", rgap(BAT, v[1]), 0.3)

# 4) Höhen
Z = dict(board_top=9.4, parts_max=1.0, swell_gap=0.9, cells=9.0, foam=0.2, tray=0.3, lid=1.2)
tot = Z['board_top'] + Z['parts_max'] + Z['swell_gap'] + Z['cells'] + Z['foam'] + Z['tray'] + Z['lid']
check("Höhe über dem Akku (Soll 22,0, Rest)", 22.0 - tot, 0.0)
check("Quellreserve unter den Zellen (Anteil der Zelldicke)", 100*Z['swell_gap']/Z['cells'], 8.0, '%')
for name, ztop in (('Drossel XAL7070 (Lader)', 9.4 + 7.0), ('Lüfterstecker JST SH', 12.35), ('WLAN-Karte mit Schirm', 13.05), ('Akkustecker', 12.4), ('VSYS-Kondensatoren 1206', 11.0)):
    check(f"{name} unter den Heatpipes", Z_PIPE[0] - ztop, 0.5)

# 4b) Neu (08.11.): Teile aus der KiCad-Platine job_v8
def cgap(cx, cy, r, rect):
    x0, x1, y0, y1 = rect
    dx = max(x0 - cx, 0, cx - x1); dy = max(y0 - cy, 0, cy - y1)
    return math.hypot(dx, dy) - r
R_NUT = 4.62 / 2   # Mutter M2, Eckmass
for y in (14.6, 38.0):
    check(f"SSD-Mutter oben (157,43/{y}) zum Antennenkabel", cgap(157.43, y, R_NUT, (153.7, 154.7, 5, 70)), 0.3)
    check(f"SSD-Mutter oben (157,43/{y}) zum Akku", cgap(157.43, y, R_NUT, BAT[0:2] + BAT[2:4]), 0.3)
for (y0, y1), y in (((11.8, 17.4), 14.6), ((35.1, 40.7), 38.0)):
    check(f"SSD-Mutter (157,43/{y}) zur Nutlippe (Aussparung Y {y0}-{y1})", min(y - R_NUT - y0, y1 - (y + R_NUT)), 0.2)
# Ohne Aussparung wuerde die Mutterecke 0,14 mm in die Lippe ragen (159,6 - 159,74) -> Aussparung noetig.
check("WLAN-Schraube (146,43/85,9) r 1,9 zu J17", cgap(146.43, 85.9, 1.9, (152.9, 157.1, 76, 82)), 0.5)
check("WLAN-Karte zur Akkuwanne (Y)", 74.9 - 72.0, 0.5)
check("Antennenkabel bei (154,0/74,2) r 0,5 zur Akkuecke (152,5/72)", math.hypot(154.0 - 152.5, 74.2 - 72.0) - 0.5, 0.3)
check("Antennenkabel bei (154,0/74,2) r 0,5 zu J17 (Y 76)", 76 - (74.2 + 0.5), 0.3)
check("VRM-Drosseln XAL7030 (Z 12,5) unter der Wärmebrücke (Z 12,5, Wärmeleitpad)", 12.5 - 12.5, 0.0)
for (cx, cy), (bx, by) in (((66, 107), (61.5, 104.6)), ((12, 107), (16.5, 104.6)), ((66, 107), (65, 99.3)), ((12, 107), (13.5, 99.3))):
    check(f"Wärmebrücke Ecke ({bx}/{by}) zum Schraubenkopf ({cx}/{cy}) r 2,3", math.hypot(cx - bx, cy - by) - 2.3, 0.3)
check("VRM-Drosseln XAL7030 Raster 8,6 mm (Courtyard 8,55 mm)", 8.6 - 8.55, 0.0)
check("Drossel L6 (bis X 64,7) unter der Wärmebrücke (bis X 65)", 65 - (61.1 + 3.6), 0.0)

# 5) Rechnungen (Überschlag)
calc = {}
P_cpu = {'Leerlauf': 10, '25 W': 25, '35 W': 35, '45 W': 45}
eta_vrm = 0.90
calc['VRM_Verlust_W'] = {k: round(v/eta_vrm - v, 1) for k, v in P_cpu.items()}
# Lader BQ25770G: 96-97 % (TI-Referenz bis 98 % Spitze); Verlust bei 100 W
calc['Lader_Verlust_W_bei_100W'] = round(100*(1 - 0.965), 1)
lan_old, lan_new = 5.0, 1.95
fin_v5 = 45; fin_v6 = 45 + calc['VRM_Verlust_W']['45 W'] + lan_new
calc['Lamellenlast_W'] = {'V5': fin_v5, 'V6': round(fin_v6, 1)}
R_fin = (0.25, 0.35)   # K/W Lamellen+Luft, aus V5-Kette abgeschätzt
calc['CPU_Mehrtemperatur_K_bei_45W'] = [round((fin_v6 - fin_v5)*r, 1) for r in R_fin]
calc['CPU_V6_bei_45W_25C'] = [76 + calc['CPU_Mehrtemperatur_K_bei_45W'][0], 80 + calc['CPU_Mehrtemperatur_K_bei_45W'][1]]
# Gehäuse: Wärme, die nicht über die Lamellen geht, landet im Alu-Gehäuse (Leitwert ca. 0,50-0,56 W/K:
# 0,07 m² Oberfläche, h ca. 8 W/m²K inkl. Strahlung). Szenario Spielen (CPU 45 W, SSD/RAM mittel).
sc = {'SSD': 2*1.0, 'RAM': 2*2.0, 'WLAN': 1.0, 'Rest (EC, Hub, Redriver, Audio, PD)': 1.5}
v5 = dict(sc, **{'10 GbE AQC113 (ca. 3,5 W)': 3.5, 'VRM': calc['VRM_Verlust_W']['45 W'], '12-V-Wandler LM61495 (95 % von 80 W)': 4.0})
v6 = dict(sc, **{'Lader BQ25770G (96,5 % von 80 W)': 2.8})
G = (0.50, 0.56)
calc['Gehaeuse_W_Spielen'] = {'V5': round(sum(v5.values()), 1), 'V6': round(sum(v6.values()), 1)}
calc['Gehaeuse_C_Spielen_25C'] = {k: [round(25 + w/g) for g in G[::-1]] for k, w in calc['Gehaeuse_W_Spielen'].items()}
# Akku
n = 3
cell = dict(x=24.6, y=57.0, z=9.0)   # 3 Zellen nebeneinander, Y 6-63, Schutzplatine Y 63-71
vol = n*cell['x']*cell['y']*cell['z']/1000.0
for wh_per_l in (420, 460, 520):
    calc[f'Akku_Wh_bei_{wh_per_l}Wh_l'] = round(vol*wh_per_l/1000*1000/1000, 1)
E_nom = round(vol*0.46, 1)   # 460 Wh/l, Industriezellen (Jauch LP906090JH: 22,2 Wh in 48,6 cm³ = 457 Wh/l)
calc['Akku_Zellvolumen_cm3'] = round(vol, 1); calc['Akku_Wh_nominal'] = E_nom
Ah = round(E_nom/11.1, 2); calc['Akku_Ah_3S'] = Ah
usable = E_nom*0.9
calc['Laufzeit_h'] = {k: round(usable/v, 2) for k, v in {'Leerlauf 9 W': 9, 'Büro 15 W': 15, 'Video/Meeting 20 W': 20, 'Akku-Grenze 30 W': 30}.items()}
calc['Strom_bei_30W_A'] = round(30/10.8, 2); calc['C_Rate_bei_30W'] = round(30/10.8/Ah, 2)
calc['Ladezeit_0_80_min_bei_1C'] = round(0.8*60/1.0)
print(json.dumps({'ergebnis': res, 'rechnung': calc}, ensure_ascii=False, indent=1))
json.dump({k: [[round(x, 2), round(y, 2)] for x, y in v] for k, v in PIPES.items()}, open(sys.argv[1] if len(sys.argv) > 1 else '/dev/null', 'w'))
