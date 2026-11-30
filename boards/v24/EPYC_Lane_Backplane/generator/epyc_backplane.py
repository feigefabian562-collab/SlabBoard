# EPYC_Lane_Backplane (V24): 48-V-Schachtverteilung, 12-V-Luefterverteilung und Steuer-Sideband fuer den EPYC-V100-Knoten.
# Die Lane-Adapter (MCIO -> OCuLink) sind NICHT auf der Platine: es gibt keine verlaessliche oeffentliche MCIO/OCuLink-Seitenbandbelegung
# (siehe ../README.md, Abschnitt "Lane-Adapter"). Die Lanes laufen ueber gekaufte MCIO-zu-OCuLink-Kabel.
# Aufruf: python3 epyc_backplane.py [Ausgabeordner]
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slabgen import Board
from router import Router, stitch

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
NAME = 'EPYC_Lane_Backplane'
W, H = 165.0, 118.0
NBAY = 4
CX = [24.2 + 35.0 * i for i in range(NBAY)]      # Mittellinie je Schacht
BUS_Y = 62.0                                     # Mitte des 48-V-Sammelschienenstreifens
MF = 'Connector_Molex:Molex_Mini-Fit_Jr_5569-06A2_2x03_P4.20mm_Horizontal'

# ---------------- Netzliste als Tabelle (Referenz -> Pad -> Netz); die Pruefung liegt in check_pins.py ----------------
NETS = {}


def net(ref, **pads):
    NETS[ref] = {k.lstrip('p'): v for k, v in pads.items()}
    return NETS[ref]


def bay_nets(n):
    s = str(n)
    return dict(
        F=dict(p1='+48V_BUS', p2='+48V_F' + s),
        QP=dict(p1='GATE' + s, p2='+48V_B' + s, p3='+48V_F' + s),
        R1=dict(p1='+48V_F' + s, p2='GATE' + s),
        C1=dict(p1='GATE' + s, p2='+48V_B' + s),
        D1=dict(p1='+48V_F' + s, p2='GATE' + s),
        R2=dict(p1='GATE' + s, p2='QD' + s),
        QN=dict(p1='EN' + s, p2='GND', p3='QD' + s),
        R3=dict(p1='EN' + s, p2='GND'),
        R4=dict(p1='ENI' + s, p2='EN' + s),
        R5=dict(p1='+48V_B' + s, p2='LEDA' + s),
        LED=dict(p1='GND', p2='LEDA' + s),
        J=dict(p1='GND', p2='GND', p3='PRSNT' + s, p4='+48V_B' + s, p5='+48V_B' + s, p6='GND'),
    )


def build():
    b = Board(NAME, layers=4, thickness=1.6, title='EPYC Lane Backplane V24: 48-V-Schachtverteilung, 12-V-Lüfter, Steuer-Sideband')
    b.edge_rrect(0, 0, W, H, 3.0)
    for (x, y) in ((5, 5), (W - 5, 5), (5, H - 5), (W - 5, H - 5)):
        b.npth(x, y, 4.3)
    rt_pending = []        # Leiterbahnen, die nach der Routererzeugung gesetzt werden: (x1,y1,x2,y2,w,layer,net)
    vias_pending = []

    # ---------------- 48-V-Eingang ----------------
    lug = lambda ref, val, x, y, netn: b.custom(ref, val, x, y, [dict(num='1', kind='thru_hole', shape='circle', x=0, y=0, w=10.0, h=10.0, drill=5.5, net=netn)],
                                                 lib='Slab:Lasche_M5_Pad10', attr='through_hole', silk=[('circle', 0, 0, 5.8)])
    lug('J10', 'Ringkabelschuh M5 +48 V (Zuleitung 10 mm² / 8 AWG)', 12.0, BUS_Y, '+48V_BUS')
    NETS['J10'] = {'1': '+48V_BUS'}
    lug('J11', 'Ringkabelschuh M5 GND (Zuleitung 10 mm² / 8 AWG)', 12.0, 82.0, 'GND')
    NETS['J11'] = {'1': 'GND'}
    b.text('+48V', 12.0, BUS_Y + 7.2, 'F.SilkS', 1.6)
    b.text('GND', 12.0, 82.0 + 7.2, 'F.SilkS', 1.6)
    rt_pending.append((12.0, BUS_Y, 131.0, BUS_Y, 10.0, 'F.Cu', '+48V_BUS'))
    rt_pending.append((12.0, BUS_Y, 131.0, BUS_Y, 10.0, 'B.Cu', '+48V_BUS'))
    x = 18.0
    while x < 131.0:
        for yy in (BUS_Y - 3.2, BUS_Y + 3.2):
            vias_pending.append((x, yy, '+48V_BUS', 0.8, 0.4))
        x += 4.0

    # Sammelschienen-Kondensatoren, TVS, Status-LED (unterhalb des Streifens, y = 72)
    for i, cx in enumerate((34.0, 66.0)):
        ref = 'CB%d' % (i + 1)
        b.place('Capacitor_SMD:CP_Elec_10x10.5', ref, '100 µF 63 V Elko 10x10,5', cx, 74.0, nets={'1': '+48V_BUS', '2': 'GND'})
        net(ref, p1='+48V_BUS', p2='GND')
        rt_pending.append((cx - 4.2, 74.0, cx - 4.2, BUS_Y, 2.5, 'F.Cu', '+48V_BUS'))
    for i, cx in enumerate((92.0, 102.0)):
        ref = 'CS%d' % (i + 1)
        b.place('Capacitor_SMD:C_1210_3225Metric', ref, '1 µF 100 V X7R 1210', cx, 72.5, nets={'1': '+48V_BUS', '2': 'GND'})
        net(ref, p1='+48V_BUS', p2='GND')
        rt_pending.append((cx - 1.475, 72.5, cx - 1.475, BUS_Y, 1.5, 'F.Cu', '+48V_BUS'))
    b.place('D_SMB', 'D90', 'TVS SMBJ54A (Klemmdiode)', 80.0, 73.0, nets={'1': '+48V_BUS', '2': 'GND'})
    net('D90', p1='+48V_BUS', p2='GND')
    rt_pending.append((80.0 - 2.15, 73.0, 80.0 - 2.15, BUS_Y, 2.5, 'F.Cu', '+48V_BUS'))
    b.place('Resistor_SMD:R_0805_2012Metric', 'R90', '47 k 0805 (48-V-LED)', 112.0, 72.5, nets={'1': '+48V_BUS', '2': 'LEDA48'})
    net('R90', p1='+48V_BUS', p2='LEDA48')
    rt_pending.append((112.0 - 0.9125, 72.5, 112.0 - 0.9125, BUS_Y, 0.6, 'F.Cu', '+48V_BUS'))
    led = lambda ref, val, x, y, anode, r=0.0: b.custom(ref, val, x, y, [
        dict(num='1', x=-0.9125, y=0, w=1.025, h=1.4, net='GND'), dict(num='2', x=0.9125, y=0, w=1.025, h=1.4, net=anode)],
        r=r, lib='Slab:LED_0805', silk=[('line', -0.2, -1.0, -0.2, 1.0)], crt=(-1.7, -1.0, 1.7, 1.0))
    led('LED90', 'LED grün 0805 (48 V an)', 116.5, 72.5, 'LEDA48')
    net('LED90', p1='GND', p2='LEDA48')
    b.text('48V', 112.0 + 2.4, 75.4, 'F.SilkS', 0.9)

    # ---------------- Schächte ----------------
    for i in range(NBAY):
        n = i + 1
        s = str(n)
        cx = CX[i]
        N = bay_nets(n)
        # Steckverbinder oben (Mini-Fit Jr. 2x3, Stecker zeigt zur Platinenkante)
        b.place(MF, 'J%d' % n, 'Molex Mini-Fit Jr. 5569-06A2 (Schacht %d: 2x +48 V, 3x GND, 1x PRSNT#)' % n, cx - 4.2, 13.0,
                nets={k[1:]: v for k, v in N['J'].items()})
        net('J%d' % n, **N['J'])
        # Schutz: Sicherung, P-FET, Gate-Netz
        b.place('Fuse:Fuse_2512_6332Metric', 'F%d' % n, 'Sicherung 10 A träge 2512, ≥ 63 V DC (Typ vor Bestellung festlegen)', cx, 50.0, r=90.0,
                nets={k[1:]: v for k, v in N['F'].items()})
        net('F%d' % n, **N['F'])
        b.place('Package_TO_SOT_SMD:TO-252-2', 'Q%d' % n, 'P-MOSFET -100 V, SUD50P10-43L (Vishay)', cx, 36.0, r=90.0,
                nets={k[1:]: v for k, v in N['QP'].items()})
        net('Q%d' % n, **N['QP'])
        sm = 'Resistor_SMD:R_0805_2012Metric'
        b.place(sm, 'R%d1' % n, '100 k 0805 (Quelle-Gate)', cx - 7.0, 47.0, r=90.0, nets={k[1:]: v for k, v in N['R1'].items()})
        net('R%d1' % n, **N['R1'])
        b.place('Capacitor_SMD:C_0805_2012Metric', 'C%d1' % n, '100 nF 100 V X7R 0805 (Miller, Einschaltrampe)', cx - 7.5, 33.0, r=90.0,
                nets={k[1:]: v for k, v in N['C1'].items()})
        net('C%d1' % n, **N['C1'])
        b.place('Diode_SMD:D_SOD-123', 'D%d1' % n, 'Z-Diode 12 V BZT52C12 (Gate-Klemme)', cx - 11.0, 47.0, r=90.0,
                nets={k[1:]: v for k, v in N['D1'].items()})
        net('D%d1' % n, **N['D1'])
        b.place(sm, 'R%d2' % n, '180 k 0805 (Gate-Zug)', cx - 7.0, 54.0, r=90.0, nets={k[1:]: v for k, v in N['R2'].items()})
        net('R%d2' % n, **N['R2'])
        b.place('Package_TO_SOT_SMD:SOT-23', 'QN%d' % n, 'N-MOSFET BSS123 (100 V)', cx - 12.0, 54.0, nets={k[1:]: v for k, v in N['QN'].items()})
        net('QN%d' % n, **N['QN'])
        b.place(sm, 'R%d3' % n, '100 k 0805 (EN-Pulldown)', cx - 16.0, 54.0, r=90.0, nets={k[1:]: v for k, v in N['R3'].items()})
        net('R%d3' % n, **N['R3'])
        b.place(sm, 'R%d4' % n, '1 k 0805 (EN-Vorwiderstand)', cx - 16.0, 46.0, r=90.0, nets={k[1:]: v for k, v in N['R4'].items()})
        net('R%d4' % n, **N['R4'])
        b.place(sm, 'R%d5' % n, '47 k 0805 (LED-Vorwiderstand, 48 V)', cx + 6.5, 27.0, nets={k[1:]: v for k, v in N['R5'].items()})
        net('R%d5' % n, **N['R5'])
        led('LED%d' % n, 'LED grün 0805 (Schacht %d unter Spannung)' % n, cx + 11.5, 27.0, 'LEDA' + s)
        net('LED%d' % n, **N['LED'])
        b.text('SCHACHT %d' % n, cx + 2.0, 23.0, 'F.SilkS', 1.2)
        b.text('48V', cx, 21.0, 'F.SilkS', 0.8)
        # Leistungswege (F.Cu)
        rt_pending.append((cx, 52.9, cx, BUS_Y, 3.3, 'F.Cu', '+48V_BUS'))            # Sicherung unten -> Streifen
        rt_pending.append((cx, 47.1, cx, 44.0, 2.5, 'F.Cu', '+48V_F' + s))
        rt_pending.append((cx, 44.0, cx + 2.28, 41.04, 2.0, 'F.Cu', '+48V_F' + s))   # -> Source-Pad
        rt_pending.append((cx, 33.5, cx, 18.5, 4.0, 'F.Cu', '+48V_B' + s))           # Drain-Lasche -> Stecker
        rt_pending.append((cx - 4.2, 18.5, cx, 18.5, 3.5, 'F.Cu', '+48V_B' + s))
        # Kontakt zum Streifen: Via-Feld unter der Sicherungsleitung nicht noetig (gleiches Netz)

    # ---------------- Steuer-Stiftleiste ----------------
    b.place('PinHeader_2x05_P2.54mm_Vertical', 'J30', 'Stiftleiste 2x5 Rastermaß 2,54: EN1-4, PRSNT#1-4, 3V3_REF, GND', 150.0, 12.0,
            nets={'1': 'ENI1', '2': 'PRSNT1', '3': 'ENI2', '4': 'PRSNT2', '5': 'ENI3', '6': 'PRSNT3', '7': 'ENI4', '8': 'PRSNT4', '9': '3V3_REF', '10': 'GND'})
    NETS['J30'] = {'1': 'ENI1', '2': 'PRSNT1', '3': 'ENI2', '4': 'PRSNT2', '5': 'ENI3', '6': 'PRSNT3', '7': 'ENI4', '8': 'PRSNT4', '9': '3V3_REF', '10': 'GND'}
    # Ausfaedelung der Steuerleiste auf B.Cu: ungerade Pins (ENI) nach links, gerade Pins (PRSNT) nach rechts, unten herum, dann nach links
    for k in range(4):
        y = 12.0 + 2.54 * k
        rt_pending.append((150.0, y, 146.0, y, 0.3, 'B.Cu', 'ENI%d' % (k + 1)))
        y2 = 12.0 + 2.54 * k
        xr, yd = 158.0 - k, 29.0 - k
        rt_pending.append((152.54, y2, xr, y2, 0.3, 'B.Cu', 'PRSNT%d' % (k + 1)))
        rt_pending.append((xr, y2, xr, yd, 0.3, 'B.Cu', 'PRSNT%d' % (k + 1)))
        rt_pending.append((xr, yd, 146.0, yd, 0.3, 'B.Cu', 'PRSNT%d' % (k + 1)))
    b.text('EN1 P1', 156.5, 12.6, 'F.SilkS', 0.8)
    b.text('EN2 P2', 156.5, 15.1, 'F.SilkS', 0.8)
    b.text('EN3 P3', 156.5, 17.7, 'F.SilkS', 0.8)
    b.text('EN4 P4', 156.5, 20.2, 'F.SilkS', 0.8)
    b.text('3V3 GND', 156.5, 22.8, 'F.SilkS', 0.8)

    # ---------------- 12-V-Teil: PCIe-6-Pin-Eingang, Sicherung, Luefter ----------------
    b.place(MF, 'J20', 'Molex Mini-Fit Jr. 5569-06A2 (12-V-Eingang: PCIe-6-Pin-Kabel des ATX-Netzteils)', 50.0, 104.0, r=180.0,
            nets={'1': '+12V_IN', '2': '+12V_IN', '3': '+12V_IN', '4': 'GND', '5': 'GND', '6': 'GND'})
    net('J20', p1='+12V_IN', p2='+12V_IN', p3='+12V_IN', p4='GND', p5='GND', p6='GND')
    rt_pending.append((41.6, 104.0, 63.1, 104.0, 3.0, 'F.Cu', '+12V_IN'))
    b.place('Fuse:Fuse_2512_6332Metric', 'F20', 'Sicherung 6,3 A träge 2512, ≥ 32 V', 66.0, 104.0, nets={'1': '+12V_IN', '2': '+12V_F'})
    net('F20', p1='+12V_IN', p2='+12V_F')
    rt_pending.append((68.9, 104.0, 75.0, 104.0, 3.0, 'F.Cu', '+12V_F'))
    rt_pending.append((75.0, 104.0, 75.0, 78.54, 3.0, 'F.Cu', '+12V_F'))
    b.place('D_SMB', 'D20', 'TVS SMBJ15A (12 V)', 66.0, 96.0, r=180.0, nets={'1': '+12V_F', '2': 'GND'})
    net('D20', p1='+12V_F', p2='GND')
    rt_pending.append((66.0 + 2.15, 96.0, 75.0, 96.0, 1.5, 'F.Cu', '+12V_F'))
    b.place('Capacitor_SMD:CP_Elec_10x10.5', 'CB20', '100 µF 25 V Elko 10x10,5', 60.0, 86.0, r=180.0, nets={'1': '+12V_F', '2': 'GND'})
    net('CB20', p1='+12V_F', p2='GND')
    rt_pending.append((64.2, 86.0, 75.0, 86.0, 2.0, 'F.Cu', '+12V_F'))
    b.place('Resistor_SMD:R_0805_2012Metric', 'R91', '4,7 k 0805 (12-V-LED)', 66.0, 111.0, nets={'1': '+12V_F', '2': 'LEDA12'})
    net('R91', p1='+12V_F', p2='LEDA12')
    rt_pending.append((66.0 - 0.9125, 111.0, 66.0 - 0.9125, 108.0, 0.6, 'F.Cu', '+12V_F'))
    rt_pending.append((66.0 - 0.9125, 108.0, 68.9, 108.0, 0.6, 'F.Cu', '+12V_F'))
    rt_pending.append((68.9, 108.0, 68.9, 104.0, 0.6, 'F.Cu', '+12V_F'))
    led('LED91', 'LED grün 0805 (12 V an)', 71.0, 111.0, 'LEDA12')
    net('LED91', p1='GND', p2='LEDA12')
    b.text('12V PCIe-6-Pin', 46.0, 114.5, 'F.SilkS', 1.0)

    def hdr(ref, val, x, y, nets_by_pin, lib):
        pads = [dict(num=str(k + 1), kind='thru_hole', shape='rect' if k == 0 else 'circle', x=0, y=2.54 * k, w=1.7, h=1.7, drill=1.0, net=nm)
                for k, nm in enumerate(nets_by_pin)]
        b.custom(ref, val, x, y, pads, lib=lib, attr='through_hole', crt=(-1.3, -1.3, 1.3, 2.54 * (len(nets_by_pin) - 1) + 1.3))
        NETS[ref] = {str(k + 1): nm for k, nm in enumerate(nets_by_pin) if nm}
    for grp, y0 in (('A', 76.0), ('B', 94.0)):
        for k in range(3):
            hdr('F%s%d' % (grp, k + 1), 'Lüfter %s%d 4-Pin PWM (1 GND, 2 +12 V, 3 TACH, 4 PWM)' % (grp, k + 1), 85.0 + 20.0 * k, y0,
                ['GND', '+12V_F', ('TACH_' + grp) if k == 0 else None, 'PWM_' + grp], 'Slab:PinHeader_1x04_P2.54mm')
            b.text('%s%d' % (grp, k + 1), 85.0 + 20.0 * k + 3.2, y0 + 1.0, 'F.SilkS', 1.0)
        hdr('FIN%s' % grp, 'Eingang vom Mainboard-Lüfteranschluss %s (1 GND, 2 TACH, 3 PWM; +12 V NICHT anschließen)' % grp, 143.0, y0,
            ['GND', 'TACH_' + grp, 'PWM_' + grp], 'Slab:PinHeader_1x03_P2.54mm')
        b.text('IN %s' % grp, 143.0 + 3.0, y0 + 1.0, 'F.SilkS', 1.0)
        rt_pending.append((75.0, y0 + 2.54, 125.0, y0 + 2.54, 2.0, 'F.Cu', '+12V_F'))     # Zweig vom Stamm x = 75
    # Pruefpunkte
    for i, (nm, x, y, trk) in enumerate((('+48V_BUS', 24.0, 72.5, (24.0, 72.5, 24.0, BUS_Y)), ('+12V_F', 82.0, 100.0, (82.0, 100.0, 75.0, 100.0)), ('GND', 36.0, 110.0, None))):
        b.place('TestPoint_Pad_D1.5mm', 'TP%d' % (i + 1), 'Prüfpunkt ' + nm, x, y, nets={'1': nm})
        net('TP%d' % (i + 1), p1=nm)
        b.text(nm, x, y + 2.6, 'F.SilkS', 0.8)
        if trk:
            rt_pending.append((trk[0], trk[1], trk[2], trk[3], 0.8, 'F.Cu', nm))
    b.text('EPYC LANE BACKPLANE V24', 100.0, 8.0, 'F.SilkS', 2.0)
    b.text('4x 48 V Schacht (10 A, Sanftanlauf) · 12 V Luefter · Lanes per MCIO/OCuLink-KABEL', 100.0, 11.5, 'F.SilkS', 1.0)

    # ---------------- Routing ----------------
    rt = Router(b, g=0.1, margin=1.0)
    for (x1, y1, x2, y2, w, ly, nm) in rt_pending:
        rt.add_track(x1, y1, x2, y2, w, ly, nm)
    # Via-Feld Drain-Laschen (absolut)
    for i in range(NBAY):
        for dx, yy in ((-1.8, 33.0), (1.8, 33.0), (-1.8, 36.0), (1.8, 36.0)):
            rt.add_via(CX[i] + dx, yy, '+48V_B%d' % (i + 1), 0.8, 0.4)
    for (x, y, nm, d, dr) in vias_pending:
        if nm == '+48V_BUS':
            rt.add_via(x, y, nm, d, dr)
    # B.Cu-Waermefleck unter dem P-FET: fuer den Router sperren
    for i in range(NBAY):
        rt._paint_seg(rt.li['B.Cu'], CX[i], 37.0, CX[i], 37.0, 5.6, b.net('+48V_B%d' % (i + 1)))
    sg = dict(w=0.3, clr=0.3, via_d=0.6, via_drill=0.3, edge_clr=0.5, margin=10.0, layers=['F.Cu', 'B.Cu'], min_w=0.25)
    nets_sig = []
    for i in range(NBAY):
        s = str(i + 1)
        nets_sig += ['GATE' + s, 'QD' + s, 'EN' + s, 'LEDA' + s]
    for i in range(NBAY):
        rt.route('ENI%d' % (i + 1), **dict(sg, margin=60.0, clr=0.25))
    for i in (3, 2, 1, 0):
        rt.route('PRSNT%d' % (i + 1), **dict(sg, margin=60.0, clr=0.25))
    for nm in nets_sig:
        rt.route(nm, **sg)
    for nm in ('TACH_A', 'TACH_B', 'PWM_A', 'PWM_B', 'LEDA48', 'LEDA12'):
        rt.route(nm, **dict(sg, margin=20.0))
    for i in range(NBAY):
        rt.route('+48V_F%d' % (i + 1), **dict(sg, w=0.5, margin=6.0))
        rt.route('+48V_B%d' % (i + 1), **dict(sg, w=0.5, margin=6.0))
    ok_st, fail_st = stitch(rt, 'GND', 'F.Cu', via_d=0.6, via_drill=0.3, clr=0.25)
    out = [(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)]
    b.zone('GND', 'In1.Cu', out, clearance=0.3, pads='solid')
    b.zone('GND', 'In2.Cu', out, clearance=0.3, pads='solid')
    b.zone('GND', 'B.Cu', out, clearance=0.3, pads='solid', priority=0)
    for i in range(NBAY):
        cx = CX[i]
        b.zone('+48V_B%d' % (i + 1), 'B.Cu', [(cx - 5.6, 31.5), (cx + 5.6, 31.5), (cx + 5.6, 42.5), (cx - 5.6, 42.5)], clearance=0.3, pads='solid', priority=1)
    os.makedirs(OUT, exist_ok=True)
    pcb = os.path.join(OUT, NAME + '.kicad_pcb')
    b.save(pcb)
    proj(os.path.join(OUT, NAME + '.kicad_pro'), clr=0.2, extra=[('Strom48', 0.3, 2.5, ['+48V*']), ('Strom12', 0.25, 1.5, ['+12V*'])])
    rep = dict(verlegt=sum(1 for _, s in rt.log if s), offen=[n for n, s in rt.log if not s], pads=len(b.pads), masse_vias=ok_st, masse_fehlt=fail_st)
    json.dump(rep, open(os.path.join(OUT, 'routing.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(NETS, open(os.path.join(OUT, 'netlist.json'), 'w'), indent=1, ensure_ascii=False)
    return rep


def proj(path, clr=0.2, extra=()):
    tpl = json.load(open('/mnt/user-data/uploads/SlabBoard/boards/slabpack/slabpack_normal.kicad_pro'))
    tpl['meta']['filename'] = os.path.basename(path)
    cl = tpl['net_settings']['classes'][0]
    cl.update(dict(clearance=clr, track_width=0.25, via_diameter=0.6, via_drill=0.3, diff_pair_width=0.15, diff_pair_gap=0.35))
    classes, pats = [cl], []
    for name, c_, w, pat in extra:
        c = dict(cl)
        c.update(dict(name=name, clearance=c_, track_width=w, priority=len(classes)))
        classes.append(c)
        pats += [dict(netclass=name, pattern=p) for p in pat]
    tpl['net_settings']['classes'] = classes
    tpl['net_settings']['netclass_patterns'] = pats
    r = tpl['board']['design_settings']['rules']
    r.update(dict(min_copper_edge_clearance=0.3, min_clearance=0.1, min_track_width=0.1, min_via_diameter=0.45, min_through_hole_diameter=0.2,
                  min_hole_clearance=0.2, min_hole_to_hole=0.2, min_via_annular_width=0.1))
    tpl['board']['design_settings']['rule_severities'].update({'lib_footprint_issues': 'ignore', 'lib_footprint_mismatch': 'ignore',
                                                              'missing_courtyard': 'ignore'})
    json.dump(tpl, open(path, 'w'), indent=2)


if __name__ == '__main__':
    print(build())
