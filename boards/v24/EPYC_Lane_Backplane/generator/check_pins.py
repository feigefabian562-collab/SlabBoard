# Prueft die erzeugte .kicad_pcb gegen eine unabhaengig geschriebene Sollliste (Funktion je Pin aus Datenblatt/Norm).
# 1) Padnummer -> Funktion je Bauteiltyp (Quelle in QUELLE), 2) Funktion -> Netz je Schacht, 3) Netze mit nur einem Pad, 4) Pads ohne Netz.
# Aufruf: python3 check_pins.py [Platine.kicad_pcb]   (Rueckgabewert 0 = alles stimmt)
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, find, first

PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'EPYC_Lane_Backplane.kicad_pcb')

# Pinfunktion je Padnummer (Quelle je Typ)
PINFUNC = {
    'TO-252-2': {'1': 'G', '2': 'D', '3': 'S'},            # Vishay SUD50P10-43L, DPAK: Pin 1 Gate, Pin 2/Tab Drain, Pin 3 Source
    'SOT-23': {'1': 'G', '2': 'S', '3': 'D'},              # onsemi/Nexperia BSS123: 1 Gate, 2 Source, 3 Drain
    'D_SOD-123': {'1': 'K', '2': 'A'},                     # KiCad-Konvention, BZT52C12: Kathode = Pad 1
    'D_SMB': {'1': 'K', '2': 'A'},                         # SMBJ-Reihe (unidirektional): Kathode = Pad 1 (KiCad D_SMB)
    'LED_0805': {'1': 'K', '2': 'A'},                      # eigener Fussabdruck: Pad 1 Kathode (Strich auf Siebdruck)
    'R': {'1': 'a', '2': 'b'}, 'C': {'1': 'a', '2': 'b'}, 'Fuse': {'1': 'a', '2': 'b'},
    'MiniFit': {str(i): str(i) for i in range(1, 7)},      # Molex 5569-06A2, Pin 1..3 obere Reihe, 4..6 untere Reihe
    'Hdr': {},
}
QUELLE = {
    'TO-252-2': 'Vishay SUD50P10-43L Datenblatt (DPAK-Pinbelegung G/D/S)',
    'SOT-23': 'BSS123 Datenblatt (SOT-23: 1 G, 2 S, 3 D)',
    'MiniFit': 'Molex 5569-06A2 / PCIe-6-Pin-Stecker (3x +12 V, 3x GND); Schachtbelegung ist unsere Festlegung',
    'Fan': 'Intel 4-Wire PWM Fan Specification: 1 GND, 2 +12 V, 3 Sense/Tach, 4 Control/PWM',
}


def parts():
    b = parse(open(PCB, encoding='utf-8').read())
    out = {}
    for fp in find(b, 'footprint'):
        ref = None
        for p in find(fp, 'property'):
            if str(p[1]) == 'Reference':
                ref = str(p[2])
        lib = str(fp[1])
        pads = {}
        for pd in find(fp, 'pad'):
            nn = first(pd, 'net')
            pads.setdefault(str(pd[1]), str(nn[-1]) if nn else None)
        out[ref] = (lib, pads)
    return out


def main():
    P = parts()
    err = []
    ok = 0

    def need(cond, msg):
        nonlocal ok
        if cond:
            ok += 1
        else:
            err.append(msg)

    def net(ref, pad):
        return P[ref][1].get(pad) if ref in P else '<fehlt %s>' % ref

    # 0) Generator-Netzliste = Platine
    nl = json.load(open(os.path.join(os.path.dirname(PCB), 'netlist.json')))
    for ref, pads in nl.items():
        for pad, nm in pads.items():
            need(net(ref, pad) == nm, 'Tabelle<>Platine %s.%s: %s statt %s' % (ref, pad, net(ref, pad), nm))
    # 1) Typpruefung der Footprints
    for ref, (lib, pads) in P.items():
        if ref.startswith('Q') and ref[1:].isdigit():
            need('TO-252-2' in lib, '%s kein TO-252-2' % ref)
        if ref.startswith('QN'):
            need('SOT-23' in lib, '%s kein SOT-23' % ref)
    # 2) Funktion -> Netz je Schacht
    for n in range(1, 5):
        s = str(n)
        q = 'Q%d' % n
        f = {PINFUNC['TO-252-2'][k]: v for k, v in P[q][1].items() if k in PINFUNC['TO-252-2']}
        need(f['G'] == 'GATE' + s, '%s Gate = %s' % (q, f['G']))
        need(f['S'] == '+48V_F' + s, '%s Source = %s (P-FET: Quelle an der Sicherung)' % (q, f['S']))
        need(f['D'] == '+48V_B' + s, '%s Drain = %s' % (q, f['D']))
        fz = {PINFUNC['D_SOD-123'][k]: v for k, v in P['D%d1' % n][1].items()}
        need(fz['K'] == '+48V_F' + s and fz['A'] == 'GATE' + s, 'Z-Diode D%d1: Kathode an Source, Anode an Gate' % n)
        qn = {PINFUNC['SOT-23'][k]: v for k, v in P['QN%d' % n][1].items()}
        need(qn == {'G': 'EN' + s, 'S': 'GND', 'D': 'QD' + s}, 'BSS123 QN%d: %s' % (n, qn))
        need(set(P['R%d2' % n][1].values()) == {'GATE' + s, 'QD' + s}, 'R%d2 zwischen Gate und QD' % n)
        need(set(P['R%d1' % n][1].values()) == {'GATE' + s, '+48V_F' + s}, 'R%d1 zwischen Quelle und Gate' % n)
        need(set(P['C%d1' % n][1].values()) == {'GATE' + s, '+48V_B' + s}, 'C%d1 Miller zwischen Gate und Drain' % n)
        need(set(P['R%d3' % n][1].values()) == {'EN' + s, 'GND'}, 'R%d3 EN-Pulldown' % n)
        need(set(P['R%d4' % n][1].values()) == {'EN' + s, 'ENI' + s}, 'R%d4 EN-Vorwiderstand' % n)
        need(set(P['F%d' % n][1].values()) == {'+48V_BUS', '+48V_F' + s}, 'F%d zwischen Sammelschiene und +48V_F' % n)
        led = {PINFUNC['LED_0805'][k]: v for k, v in P['LED%d' % n][1].items()}
        need(led == {'K': 'GND', 'A': 'LEDA' + s}, 'LED%d Kathode an Masse' % n)
        j = P['J%d' % n][1]
        need(j['4'] == j['5'] == '+48V_B' + s and j['3'] == 'PRSNT' + s and j['1'] == j['2'] == j['6'] == 'GND', 'Mini-Fit J%d Belegung' % n)
        # Schnittstellenregel: kein 48-V-Pin neben einem 12-V-Pin (nur Nachbarn pruefen: Pins 3/4 = PRSNT / +48V)
        need(j['3'] != '+48V_B' + s, 'PRSNT darf nicht auf 48 V liegen')
    j20 = P['J20'][1]
    need(all(j20[k] == '+12V_IN' for k in '123') and all(j20[k] == 'GND' for k in '456'), 'J20 PCIe-6-Pin: 3x +12 V obere Reihe, 3x GND')
    for grp in 'AB':
        for k in (1, 2, 3):
            fp = P['F%s%d' % (grp, k)][1]
            need(fp['1'] == 'GND' and fp['2'] == '+12V_F' and fp['4'] == 'PWM_' + grp, 'Luefter %s%d Pin 1/2/4' % (grp, k))
            need(fp.get('3') == ('TACH_' + grp if k == 1 else None), 'Luefter %s%d Pin 3 (TACH nur am ersten)' % (grp, k))
        fin = P['FIN' + grp][1]
        need(fin == {'1': 'GND', '2': 'TACH_' + grp, '3': 'PWM_' + grp}, 'FIN%s: %s' % (grp, fin))
    need(P['J30'][1] == {'1': 'ENI1', '2': 'PRSNT1', '3': 'ENI2', '4': 'PRSNT2', '5': 'ENI3', '6': 'PRSNT3', '7': 'ENI4', '8': 'PRSNT4', '9': '3V3_REF', '10': 'GND'},
         'J30 Steuerleiste')
    d = P['D90'][1]
    need(d == {'1': '+48V_BUS', '2': 'GND'}, 'TVS D90 Kathode an +48V')
    # 3) Netze mit nur einem Pad (Warnung, ausser erlaubt)
    cnt = {}
    for ref, (lib, pads) in P.items():
        for pad, nm in pads.items():
            if nm:
                cnt[nm] = cnt.get(nm, 0) + 1
    einzel = sorted(k for k, v in cnt.items() if v == 1)
    erlaubt_einzel = {'3V3_REF'}
    need(set(einzel) <= erlaubt_einzel, 'Netze mit nur einem Pad: %s' % [e for e in einzel if e not in erlaubt_einzel])
    # 4) Pads ohne Netz
    ohne = []
    for ref, (lib, pads) in P.items():
        for pad, nm in pads.items():
            if not nm and pad != '':
                ohne.append('%s.%s' % (ref, pad))
    erlaubt = {'FA2.3', 'FA3.3', 'FB2.3', 'FB3.3'}
    need(set(ohne) <= erlaubt, 'Pads ohne Netz: %s' % sorted(set(ohne) - erlaubt))
    print('geprueft: %d Aussagen in Ordnung, %d Fehler' % (ok, len(err)))
    print('Netze mit einem Pad (erlaubt):', einzel)
    print('Pads ohne Netz (bewusst offen: TACH der Luefter 2/3 je Gruppe):', sorted(ohne))
    for e in err:
        print('FEHLER', e)
    return 1 if err else 0


if __name__ == '__main__':
    sys.exit(main())
