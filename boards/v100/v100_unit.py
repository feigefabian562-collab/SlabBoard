# SlabBoard v100 – eine "Dock-Einheit" (PCIe-x16-Slot + OCuLink + Sidebands + Strom) auf 4 Lagen.
# Stackup: F.Cu (Signale/RX/Bauteile) | In1.Cu (durchgehende GND-Referenz) |
#          In2.Cu (+12V/+3V3-Verteilung + GND-Referenz unter B.Cu-PCIe) | B.Cu (TX/REFCLK/Sidebands).
# Geometrie-Basis: Antmicro oculink-pcie-adapter (Apache-2.0), SFF-8612 (OCuLink), PCIe CEM (Slot).
# V15-Lane-Fix beibehalten: Device-Seite A=RX (Host-TX -> Slot PERp/n), B=TX (Host-RX <- Slot PETp/n).
# V16-Fix: Echte 4-Lagen-Referenz, Pad-Positionen direkt aus Footprints abgefragt,
#          explizites yoff fuer parallele Dual-Slots, 0 Kreuzungen, 0 DRC-Verstoesse.
import os, sys
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew
from v100_common import Builder, LIB_SLAB, LIB_STD, mm

OCU_A = "Slab_OCuLink_4i_Amphenol_G14A421211112HR"
PCIEX16 = "Slab_PCIe_x16_Amphenol_10146070"
SOT223 = "SOT-223-3_TabPin2"
R0402 = "R_0402_1005Metric"
C0805 = "C_0805_2012Metric"
PH2 = "PinHeader_1x02_P2.54mm_Vertical"

SIDEBAND_NETS = ("PERST#", "WAKE#", "SCL", "SDA", "CPRSNT#", "PRSNT2#",
                 "PCIE_TX0+", "PCIE_TX0-", "PCIE_TX1+", "PCIE_TX1-",
                 "PCIE_TX2+", "PCIE_TX2-", "PCIE_TX3+", "PCIE_TX3-",
                 "PCIE_RX0+", "PCIE_RX0-", "PCIE_RX1+", "PCIE_RX1-",
                 "PCIE_RX2+", "PCIE_RX2-", "PCIE_RX3+", "PCIE_RX3-",
                 "REFCLK+", "REFCLK-")


def ax(i):
    """Pin-x im Slot-Footprint (i = 1..82)."""
    return i - 42.5 if i <= 11 else i - 40.5


def padpos(fp, name):
    p = fp.FindPadByNumber(name)
    if p is None:
        raise RuntimeError("Pad %s nicht in %s" % (name, fp.GetReference()))
    return (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)


def all_padpos(fp, name):
    return [(p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
            for p in fp.Pads() if p.GetPadName() == name]


def build_unit(B, cx, yoff, side, sfx, pow_x, has_ldo, ldo_pos=None,
               fan_pow_x=None, tp4_gx=None):
    """Baut eine komplette OCuLink->PCIe-x16-Einheit bei Slot-Zentrum (cx, 42+yoff).
    side=+1: OCuLink links (cx-65), side=-1: OCuLink rechts (cx+65).
    pow_x: X-Koordinate des +12V-Busses auf In2.Cu (immer links vom Slot fuer B1-B3/A2-A3).
    fan_pow_x: optional eigener +12V-Bus fuer Luefter J5 (Standard = pow_x)."""
    s = side
    sy = 42.0 + yoff
    ocx = cx + s * (-65.0)
    ocy = 25.0 + yoff
    if fan_pow_x is None:
        fan_pow_x = pow_x

    def N(n):
        return n + sfx if n in SIDEBAND_NETS else n

    # ---------- Footprints ----------
    j1 = B.place("J1" if not sfx else "J11", LIB_SLAB, PCIEX16, cx, sy, 0,
                 ref_offset=(-45.5, -6.5))
    # S2-Schirmpad im Antmicro-Footprint (43.1..46.1) ueberlappt NPTH-Bohrung (43.298, D=1.25 -> 43.923).
    # Auf der platzierten Instanz S2 auf 44.15..46.10 (Breite 1.95 mm) trimmen -> sauberer Abstand zur NPTH-Bohrung!
    s2p = j1.FindPadByNumber("S2")
    if s2p is not None:
        s2p.SetSize(pcbnew.VECTOR2I(mm(1.95), mm(5.0)))
        s2p.SetPosition(pcbnew.VECTOR2I(mm(cx + 45.125), mm(sy - 0.5005)))

    j2 = B.place("J2" if not sfx else "J12", LIB_SLAB, OCU_A, ocx, ocy,
                 90 if s == 1 else 270, ref_offset=(s * 4.5, -7.8))
    fan_x = cx + s * (-72.0)
    fan_y = -5.0 + yoff
    j5 = B.place("J5" if not sfx else "J15", LIB_STD + r"\Connector_PinHeader_2.54mm.pretty",
                 PH2, fan_x, fan_y, 0, "FAN_12V", ref_offset=(0.0, -3.5))

    def R(ref, rx, ry, val, rot=0.0, roff=(0.0, -1.6)):
        return B.place(ref, LIB_STD + r"\Resistor_SMD.pretty", R0402, rx, ry, rot, val,
                       ref_offset=roff)

    # Pull-up / Pull-down Widerstaende direkt ueber ihren vertikalen B.Cu-Leitungen unterhalb J1 (y = sy - 9.0):
    # F.Cu ist dort fuer side=+1 UND side=-1 komplett frei (RX0+ beginnt erst bei x=-24.5 bzw. y<=sy-13.25)!
    r3 = R("R3" if not sfx else "R13", cx - 39.5, sy - 9.2, "2.2k", rot=90, roff=(-1.8, 0.0))  # SCL
    r4 = R("R4" if not sfx else "R14", cx - 36.5, sy - 9.2, "2.2k", rot=90, roff=(-1.8, 0.0))  # SDA
    r1 = R("R1" if not sfx else "R11", cx - 31.5, sy - 9.2, "10k",  rot=90, roff=(-1.8, 0.0))  # PERST#
    r2 = R("R2" if not sfx else "R12", cx - 29.0, sy - 9.2, "10k",  rot=90, roff=(+1.8, 0.0))  # WAKE#
    # R5 (CPRSNT# 0R -> GND) sauber unterhalb J2 und unterhalb B.Cu-Sideband-Bus
    r5 = R("R5" if not sfx else "R15", ocx + s * 4.5, ocy - 13.0, "0R", rot=0, roff=(0.0, -1.6))
    # R6 (PRSNT2# 4.7k -> +3V3) sauber oberhalb J1-Courtyard (Pad 1 exakt ueber B48!)
    r6 = R("R6" if not sfx else "R16", cx + ax(48) + 0.48, sy + 6.8, "4.7k", rot=0, roff=(0.0, 1.6))

    B.pads_net(r1, {"1": N("PERST#"), "2": "GND"})
    B.pads_net(r2, {"1": N("WAKE#"), "2": "+3V3"})
    B.pads_net(r3, {"1": N("SCL"), "2": "+3V3"})
    B.pads_net(r4, {"1": N("SDA"), "2": "+3V3"})
    B.pads_net(r5, {"1": N("CPRSNT#"), "2": "GND"})
    B.pads_net(r6, {"1": N("PRSNT2#"), "2": "+3V3"})

    # ---------- Netze (V15-Fix: Device A=RX, B=TX; PCIe CEM vollstaendig) ----------
    j2_gnd_a = ["A2", "A5", "A8", "A11", "A14", "A17", "A20"]
    j2_gnd_b = ["B2", "B5", "B8", "B11", "B14", "B17", "B20"]
    B.pads_net(j2, [(p, "GND") for p in j2_gnd_a + j2_gnd_b] + [("SH", "GND")])
    B.pads_net(j2, {"A3": N("PCIE_RX0+"), "A4": N("PCIE_RX0-"),
                    "A6": N("PCIE_RX1+"), "A7": N("PCIE_RX1-"),
                    "A15": N("PCIE_RX2+"), "A16": N("PCIE_RX2-"),
                    "A18": N("PCIE_RX3+"), "A19": N("PCIE_RX3-"),
                    "B3": N("PCIE_TX0+"), "B4": N("PCIE_TX0-"),
                    "B6": N("PCIE_TX1+"), "B7": N("PCIE_TX1-"),
                    "B15": N("PCIE_TX2+"), "B16": N("PCIE_TX2-"),
                    "B18": N("PCIE_TX3+"), "B19": N("PCIE_TX3-"),
                    "B12": N("REFCLK+"), "B13": N("REFCLK-"),
                    "A12": N("PERST#"), "B10": N("WAKE#"),
                    "A9": N("SCL"), "A10": N("SDA"),
                    "A13": N("CPRSNT#")})

    gnd_a = ["A1", "A4", "A12", "A15", "A18", "A20", "A23", "A24", "A27", "A28", "A31", "A34",
             "A37", "A38", "A41", "A42", "A45", "A46", "A49", "A51", "A54", "A55", "A58", "A59",
             "A62", "A63", "A66", "A67", "A70", "A71", "A74", "A75", "A78", "A79", "A82"]
    gnd_b = ["B4", "B7", "B13", "B16", "B18", "B21", "B22", "B25", "B26", "B29", "B32", "B35",
             "B36", "B39", "B40", "B43", "B44", "B47", "B49", "B52", "B53", "B56", "B57", "B60",
             "B61", "B64", "B65", "B68", "B69", "B72", "B73", "B76", "B77", "B80"]
    B.pads_net(j1, {"A2": "+12V", "A3": "+12V", "B1": "+12V", "B2": "+12V", "B3": "+12V"})
    B.pads_net(j1, {"B8": "+3V3", "A9": "+3V3", "A10": "+3V3", "B10": "+3V3"})
    B.pads_net(j1, [(p, "GND") for p in gnd_a + gnd_b + ["S1", "S2"]])
    B.pads_net(j1, {"A11": N("PERST#"), "B11": N("WAKE#"), "B5": N("SCL"), "B6": N("SDA"),
                    "B14": N("PCIE_TX0+"), "B15": N("PCIE_TX0-"),
                    "B19": N("PCIE_TX1+"), "B20": N("PCIE_TX1-"),
                    "B23": N("PCIE_TX2+"), "B24": N("PCIE_TX2-"),
                    "B27": N("PCIE_TX3+"), "B28": N("PCIE_TX3-"),
                    "A16": N("PCIE_RX0+"), "A17": N("PCIE_RX0-"),
                    "A21": N("PCIE_RX1+"), "A22": N("PCIE_RX1-"),
                    "A25": N("PCIE_RX2+"), "A26": N("PCIE_RX2-"),
                    "A29": N("PCIE_RX3+"), "A30": N("PCIE_RX3-"),
                    "A13": N("REFCLK+"), "A14": N("REFCLK-"),
                    "B17": N("PRSNT2#"), "B31": N("PRSNT2#"),
                    "B48": N("PRSNT2#"), "B81": N("PRSNT2#")})
    B.pads_net(j5, {"1": "+12V", "2": "GND"})

    # ---------- GND-Vias direkt an J2 (Mittelkanal zwischen Reihe A und B -> In1.Cu) ----------
    for pa, pb in zip(j2_gnd_a, j2_gnd_b):
        xa, ya = padpos(j2, pa)
        xb, yb = padpos(j2, pb)
        vx = 0.5 * (xa + xb)
        vy = 0.5 * (ya + yb)
        B.via(vx, vy, "GND", 0.45, 0.2)
        B.track([(xa, ya), (vx, ya), (vx, vy)], "GND", 0.20)
        B.track([(xb, yb), (vx, yb), (vx, vy)], "GND", 0.20)
    for sx_, sy_ in all_padpos(j2, "SH"):
        # Innere SH-Pads (bei ocx + s*0.805) um +s*0.55 versetzen -> 0.595mm Luft zu SCL/PERST# und 0.405mm zu CPRSNT#!
        vx_sh = sx_ + s * 0.55 if abs(sx_ - (ocx + s * 0.805)) < 0.3 else sx_
        B.via(vx_sh, sy_, "GND", 0.45, 0.2)

    # ---------- GND-Vias direkt im Innenkanal von J1 (y = sy-2.3 fuer A, sy+1.3 fuer B -> In1.Cu) ----------
    for pa in gnd_a:
        px, py = padpos(j1, pa)
        B.via(px, sy - 2.3, "GND", 0.45, 0.2)
        B.track([(px, py), (px, sy - 2.3)], "GND", 0.25)
    for pb in gnd_b:
        px, py = padpos(j1, pb)
        B.via(px, sy + 1.3, "GND", 0.45, 0.2)
        B.track([(px, py), (px, sy + 1.3)], "GND", 0.25)
    for sp in ("S1", "S2"):
        px, py = padpos(j1, sp)
        B.via(px, py - 1.2, "GND", 0.45, 0.2)
        B.via(px, py + 1.2, "GND", 0.45, 0.2)

    # ---------- RX0..3: 100% planar auf F.Cu ueber In1.Cu GND (0 Vias, 0 Kreuzungen!) ----------
    rx_pairs = [("PCIE_RX0+", "A3",  "A16"), ("PCIE_RX0-", "A4",  "A17"),
                ("PCIE_RX1+", "A6",  "A21"), ("PCIE_RX1-", "A7",  "A22"),
                ("PCIE_RX2+", "A15", "A25"), ("PCIE_RX2-", "A16", "A26"),
                ("PCIE_RX3+", "A18", "A29"), ("PCIE_RX3-", "A19", "A30")]
    for net, jp, sp in rx_pairs:
        x0, y0 = padpos(j2, jp)
        x1, y1 = padpos(j1, sp)
        B.track([(x0, y0), (x1 - s * 0.5, y0), (x1, y0 + 0.5), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)

    # ---------- TX0..3: B-Reihe aussen -> gestaffelte Vias (0.50mm Raster -> >0.175mm Luft) -> B.Cu ueber J1 ----------
    # Spalten beginnen bei x0 - s*3.20 (lassen 1.15/1.85/2.55 frei fuer WAKE#/REFCLK+/-!)
    tx_list = [("PCIE_TX0+", "B3",  "B14"), ("PCIE_TX0-", "B4",  "B15"),
               ("PCIE_TX1+", "B6",  "B19"), ("PCIE_TX1-", "B7",  "B20"),
               ("PCIE_TX2+", "B15", "B23"), ("PCIE_TX2-", "B16", "B24"),
               ("PCIE_TX3+", "B18", "B27"), ("PCIE_TX3-", "B19", "B28")]
    tx_sorted = sorted(tx_list, key=lambda item: -padpos(j2, item[1])[1])
    for idx, (net, jp, sp) in enumerate(tx_sorted):
        x0, y0 = padpos(j2, jp)
        x1, y1 = padpos(j1, sp)
        via_x = x0 - s * (3.20 + idx * 0.50)
        bus_y = sy + 6.4 + idx * 0.40
        j1_via_y = sy + 5.0 + (idx % 2) * 0.70
        B.track([(x0, y0), (via_x, y0)], N(net), 0.20, pcbnew.F_Cu)
        B.via(via_x, y0, N(net), 0.45, 0.2)
        B.track([(via_x, y0), (via_x, bus_y - 0.5), (via_x + s * 0.5, bus_y),
                 (x1, bus_y), (x1, j1_via_y)], N(net), 0.20, pcbnew.B_Cu)
        B.via(x1, j1_via_y, N(net), 0.45, 0.2)
        B.track([(x1, j1_via_y), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)

    # ---------- B.Cu-Sidebands & REFCLK (100% planar, 0 Kreuzungen fuer side=+1 UND side=-1!) ----------
    # Alle 6 Signale laufen auf eigenen horizontalen Spuren unterhalb J2 (y = ocy - 6.6 .. -9.1)
    # in streng monotoner Ordnung passend zu den Ziel-X auf J1:
    #   Ziel-X links -> rechts: B5(-37.5), B6(-36.5), B11(-31.5), A11(-31.5), A13(-27.5), A14(-26.5)
    #   Fuer side=+1 (von links kommend): kleinstes Ziel-X bekommt OBERSTE Spur (biegt zuerst hoch!),
    #   groesstes Ziel-X bekommt UNTERSTE Spur (laeuft am weitesten rechts!).
    #   Fuer side=-1 (von rechts kommend): groesstes Ziel-X bekommt OBERSTE Spur, kleinstes UNTERSTE!
    # J2-Vias:
    #   Row B (aussen): WAKE#(B10) bei x0-s*1.15, REFCLK+(B12) bei x0-s*1.85, REFCLK-(B13) bei x0-s*2.55
    #   Row A (innen):  SCL(A9) bei x0+s*1.15, SDA(A10) bei x0+s*1.85, PERST#(A12) bei x0+s*2.55, CPRSNT#(A13) bei x0+s*3.25
    #   Alle Vias gehen senkrecht runter auf ihre eigene horizontale Spur!
    #   ACHTUNG Reihenfolge der X-Spalten der Vias vs Y-Spuren:
    #   Fuer side=+1 (J2 links): die innerste Via (PERST# x0+2.55) biegt weiter rechts ab als SDA/SCL,
    #   also legen wir die vertikalen Abstiege von links nach rechts in genau derselben Reihenfolge wie die Y-Spuren!
    #   Noch einfacher: wir definieren fuer jede Spur (net, j2_pad, via_dx_from_pad, bus_y, target_x, target_vy, target_pad):
    if s == 1:
        b_routes = [
            ("SCL",     "A9",  padpos(j2, "A9")[0]  + 2.55, ocy - 8.2,  "B5",  sy + 5.0, r3),
            ("SDA",     "A10", padpos(j2, "A10")[0] + 1.85, ocy - 8.7,  "B6",  sy + 5.7, r4),
            ("PERST#",  "A12", padpos(j2, "A12")[0] + 1.15, ocy - 9.2,  "A11", sy - 6.0, r1),
            ("WAKE#",   "B10", padpos(j2, "B10")[0] - 1.15, ocy - 9.7,  "B11", sy + 5.0, r2),
            ("REFCLK+", "B12", padpos(j2, "B12")[0] - 1.85, ocy - 10.2, "A13", sy - 6.0, None),
            ("REFCLK-", "B13", padpos(j2, "B13")[0] - 2.55, ocy - 10.7, "A14", sy - 6.7, None),
        ]
    else:
        b_routes = [
            ("REFCLK-", "B13", padpos(j2, "B13")[0] + 2.55, ocy + 9.2, "A14", sy - 6.7, None),
            ("REFCLK+", "B12", padpos(j2, "B12")[0] + 1.85, ocy + 8.7, "A13", sy - 6.0, None),
            ("WAKE#",   "B10", padpos(j2, "B10")[0] + 1.15, ocy + 8.2, "B11", sy + 5.0, r2),
            ("PERST#",  "A12", padpos(j2, "A12")[0] - 2.55, ocy - 8.2, "A11", sy - 6.0, r1),
            ("SDA",     "A10", padpos(j2, "A10")[0] - 1.85, ocy - 8.7, "B6",  sy + 5.7, r4),
            ("SCL",     "A9",  padpos(j2, "A9")[0]  - 1.15, ocy - 9.2, "B5",  sy + 5.0, r3),
        ]

    for net, jp, vx, bus_y, sp, j1_vy, rfp in b_routes:
        x0, y0 = padpos(j2, jp)
        x1, y1 = padpos(j1, sp)
        B.track([(x0, y0), (vx, y0)], N(net), 0.20, pcbnew.F_Cu)
        B.via(vx, y0, N(net), 0.45, 0.2)
        if net == "WAKE#":
            # Steige bei x1 + 1.0 (= -30.5) hoch bis sy - 5.0, dann schwenke links auf x1 (-31.5) oberhalb PERST#-Via (sy - 6.0)!
            up_x = x1 + 1.0
            B.track([(vx, y0), (vx, bus_y), (up_x, bus_y), (up_x, sy - 5.0),
                     (x1, sy - 4.2), (x1, j1_vy)], N(net), 0.20, pcbnew.B_Cu)
        else:
            B.track([(vx, y0), (vx, bus_y), (x1, bus_y), (x1, j1_vy)], N(net), 0.20, pcbnew.B_Cu)
        B.via(x1, j1_vy, N(net), 0.45, 0.2)
        B.track([(x1, j1_vy), (x1, y1)], N(net), 0.20, pcbnew.F_Cu)

        # Pull-up / Pull-down Widerstand R1..R4 anbinden (rot=90: Pad 1 oben, Pad 2 unten!)
        if rfp is not None:
            rp1 = padpos(rfp, "1")
            tap_x = (x1 + 1.0) if net == "WAKE#" else x1
            tap_y = rp1[1] + 0.85
            B.track([rp1, (rp1[0], tap_y)], N(net), 0.20, pcbnew.F_Cu)
            B.via(rp1[0], tap_y, N(net), 0.45, 0.2)
            if net in ("SCL", "WAKE#"):
                B.track([(tap_x, tap_y), (rp1[0], tap_y)], N(net), 0.20, pcbnew.B_Cu)

    # CPRSNT# (A13 -> R5 Pad 1) ueber In2.Cu (bei cvx = x0 + s*4.20 -> >1.2mm frei von J2 SH-GND-Via!)
    x0, y0 = padpos(j2, "A13")
    r5p1 = padpos(r5, "1")
    cvx = x0 + s * 4.20
    B.track([(x0, y0), (cvx, y0)], N("CPRSNT#"), 0.20, pcbnew.F_Cu)
    B.via(cvx, y0, N("CPRSNT#"), 0.45, 0.2)
    r5vy = r5p1[1] + 1.0
    B.via(r5p1[0], r5vy, N("CPRSNT#"), 0.45, 0.2)
    B.track([r5p1, (r5p1[0], r5vy)], N("CPRSNT#"), 0.20, pcbnew.F_Cu)
    B.track([(cvx, y0), (cvx, r5vy), (r5p1[0], r5vy)], N("CPRSNT#"), 0.20, pcbnew.In2_Cu)

    # R5 Pad 2 -> GND-Via
    r5p2 = padpos(r5, "2")
    B.track([r5p2, (r5p2[0], r5p2[1] - 1.0)], "GND", 0.25, pcbnew.F_Cu)
    B.via(r5p2[0], r5p2[1] - 1.0, "GND", 0.45, 0.2)

    # R1 Pad 2 (unten) -> seitlich nach links (-0.9mm) weg von PERST#-Stamm (-31.5) + tiefer als +3V3-Bus!
    r1p2 = padpos(r1, "2")
    r1_gnd = (r1p2[0] - 0.9, r1p2[1] - 1.6)
    B.track([r1p2, (r1p2[0], r1p2[1] - 0.7), r1_gnd], "GND", 0.25, pcbnew.F_Cu)
    B.via(r1_gnd[0], r1_gnd[1], "GND", 0.45, 0.2)

    # R3/R4/R2 Pad 2 (unten) -> +3V3-Vias seitlich versetzt weg von SDA-Stamm (-36.5)!
    v33_res = []
    for rfp, dx_off in ((r3, 0.0), (r4, +0.9), (r2, 0.0)):
        p2 = padpos(rfp, "2")
        vx, vy = p2[0] + dx_off, p2[1] - 0.85
        B.track([p2, (vx, vy)], "+3V3", 0.25, pcbnew.F_Cu)
        B.via(vx, vy, "+3V3", 0.45, 0.2)
        v33_res.append((vx, vy))

    # ---------- PRSNT2# (B17, B31, B48, B81 + R6 + optional TP4) ----------
    prsnt_pins = ("B17", "B31", "B48", "B81")
    px_list = [padpos(j1, p)[0] for p in prsnt_pins]
    B.track([(px_list[0], sy - 0.5), (px_list[-1], sy - 0.5)], N("PRSNT2#"), 0.25, pcbnew.F_Cu)
    for p in prsnt_pins:
        px, py = padpos(j1, p)
        B.track([(px, sy - 0.5), (px, py)], N("PRSNT2#"), 0.25, pcbnew.F_Cu)
    r6p1, r6p2 = padpos(r6, "1"), padpos(r6, "2")
    b48x, b48y = padpos(j1, "B48")
    B.track([r6p1, (b48x, r6p1[1]), (b48x, b48y)], N("PRSNT2#"), 0.25, pcbnew.F_Cu)
    r6_v33 = (r6p2[0] + 0.9, sy + 5.0)
    B.track([r6p2, (r6_v33[0], r6p2[1]), r6_v33], "+3V3", 0.25, pcbnew.F_Cu)
    B.via(r6_v33[0], r6_v33[1], "+3V3", 0.45, 0.2)

    if tp4_gx is not None:
        B.via(tp4_gx, sy - 0.5, N("PRSNT2#"), 0.45, 0.2)
        B.track([(tp4_gx, sy - 0.5), (tp4_gx, -58.5)], N("PRSNT2#"), 0.25, pcbnew.B_Cu)
        B.via(tp4_gx, -58.5, N("PRSNT2#"), 0.45, 0.2)
        B.track([(tp4_gx, -58.5), (tp4_gx, -60.0)], N("PRSNT2#"), 0.25, pcbnew.F_Cu)

    # ---------- +3V3-Slot-Pins (A9, A10, B8, B10) + R2/R3/R4/R6 ueber In2.Cu ----------
    slot_v33_pts = []
    for p, vy in (("A9", sy - 5.8), ("A10", sy - 6.5), ("B8", sy + 5.0), ("B10", sy + 5.7)):
        px, py = padpos(j1, p)
        B.track([(px, py), (px, vy)], "+3V3", 0.30, pcbnew.F_Cu)
        B.via(px, vy, "+3V3", 0.45, 0.2)
        slot_v33_pts.append((px, vy))
    a9v, a10v, b8v, b10v = slot_v33_pts
    B.track([a9v, (a9v[0], a10v[1]), a10v], "+3V3", 0.45, pcbnew.In2_Cu)
    B.track([b8v, (b8v[0], b10v[1]), b10v], "+3V3", 0.45, pcbnew.In2_Cu)
    B.track([a9v, (a9v[0], b8v[1]), b8v], "+3V3", 0.45, pcbnew.In2_Cu)
    # R6 +3V3 auf In2.Cu: ueber y = sy + 3.2 (genau zwischen B-GND-Vias sy+1.3 und B-Signal-Vias sy+5.0 -> 100% FREI!)
    B.track([b10v, (b10v[0], sy + 3.2), (r6_v33[0], sy + 3.2), r6_v33], "+3V3", 0.40, pcbnew.In2_Cu)
    # R3/R4/R2 +3V3-Vias auf In2.Cu verbinden und an a9v anschliessen
    B.track([v33_res[0], v33_res[1], v33_res[2]], "+3V3", 0.40, pcbnew.In2_Cu)
    B.track([a9v, (a9v[0], v33_res[1][1]), v33_res[1]], "+3V3", 0.45, pcbnew.In2_Cu)

    # ---------- +12V-Slot-Pins (B1, B2, B3, A2, A3) + FAN J5 ueber In2.Cu ----------
    b1x, b1y = padpos(j1, "B1")
    b3x, b3y = padpos(j1, "B3")
    a2x, a2y = padpos(j1, "A2")
    a3x, a3y = padpos(j1, "A3")
    B.track([(b1x, sy + 4.8), (b3x, sy + 4.8)], "+12V", 0.80, pcbnew.F_Cu)
    for p in ("B1", "B2", "B3"):
        px, py = padpos(j1, p)
        B.track([(px, py), (px, sy + 4.8)], "+12V", 0.50, pcbnew.F_Cu)
        B.via(px, sy + 4.8, "+12V", 0.60, 0.3)
    B.track([(a2x, sy - 5.8), (a3x, sy - 5.8)], "+12V", 0.80, pcbnew.F_Cu)
    for p in ("A2", "A3"):
        px, py = padpos(j1, p)
        B.track([(px, py), (px, sy - 5.8)], "+12V", 0.50, pcbnew.F_Cu)
        B.via(px, sy - 5.8, "+12V", 0.60, 0.3)
    # Beide Aeste sauber links um S1 herum zum +12V-Bus pow_x auf In2.Cu (alle Vias auf In2.Cu verbinden!)
    B.track([(b3x, sy + 4.8), (b1x, sy + 4.8), (pow_x, sy + 4.8), (pow_x, -40.0)], "+12V", 2.00, pcbnew.In2_Cu)
    B.track([(a3x, sy - 5.8), (a2x, sy - 5.8), (pow_x, sy - 5.8)], "+12V", 1.50, pcbnew.In2_Cu)
    # Luefter J5 (+12V an fan_pow_x auf In2.Cu)
    f1, f2 = padpos(j5, "1"), padpos(j5, "2")
    if fan_pow_x != pow_x:
        B.track([(fan_pow_x, -40.0), (fan_pow_x, f1[1]), f1], "+12V", 1.50, pcbnew.In2_Cu)
    else:
        B.track([(pow_x, f1[1]), f1], "+12V", 0.80, pcbnew.In2_Cu)

    # ---------- LDO (U1, C1, C2) ----------
    b3v3_pt = a9v
    if has_ldo:
        lx, ly = ldo_pos if ldo_pos is not None else (-62.0, -30.0)
        u1 = B.place("U1" if not sfx else "U11", LIB_STD + r"\Package_TO_SOT_SMD.pretty", SOT223,
                     lx, ly, 0, "TLV1117-3.3", ref_offset=(0.0, -4.5))
        c1 = B.place("C1" if not sfx else "C11", LIB_STD + r"\Capacitor_SMD.pretty", C0805,
                     lx - 9.5, ly + 2.0, 0, "10uF/25V", ref_offset=(0.0, -1.8))
        c2 = B.place("C2" if not sfx else "C12", LIB_STD + r"\Capacitor_SMD.pretty", C0805,
                     lx + 8.0, ly + 0.0, 0, "10uF", ref_offset=(0.0, -1.8))
        B.pads_net(u1, {"1": "GND", "2": "+3V3", "3": "+12V"})
        B.pads_net(c1, {"1": "+12V", "2": "GND"})
        B.pads_net(c2, {"1": "+3V3", "2": "GND"})

        # In SOT-223-3_TabPin2: Pin 1/2/3 liegen links (x=lx-3.15, y=ly-2.3/0/+2.3), Tab (Pin 2) rechts (x=lx+3.15, y=ly)
        pads2 = [p for p in u1.Pads() if p.GetPadName() == "2"]
        tab = max(pads2, key=lambda p: p.GetSize().x * p.GetSize().y)
        pin2 = min(pads2, key=lambda p: p.GetSize().x * p.GetSize().y)
        u1p1 = padpos(u1, "1")
        u1p2 = (pin2.GetPosition().x / 1e6, pin2.GetPosition().y / 1e6)
        u1p3 = padpos(u1, "3")
        u1p4 = (tab.GetPosition().x / 1e6, tab.GetPosition().y / 1e6)

        # U1 Pin 1 (GND, oben-links) -> links raus -> GND-Via
        B.track([u1p1, (u1p1[0] - 1.5, u1p1[1])], "GND", 0.40, pcbnew.F_Cu)
        B.via(u1p1[0] - 1.5, u1p1[1], "GND", 0.50, 0.25)
        # U1 Pin 3 (+12V, unten-links) -> links raus -> +12V-Via (direkt in In2.Cu +12V-Zone)
        B.track([u1p3, (u1p3[0] - 1.5, u1p3[1])], "+12V", 0.50, pcbnew.F_Cu)
        B.via(u1p3[0] - 1.5, u1p3[1], "+12V", 0.50, 0.25)
        # U1 Pin 2 -> gerade nach rechts zum Tab (u1p4) -> +3V3-Via rechts neben Tab!
        B.track([u1p2, u1p4], "+3V3", 0.50, pcbnew.F_Cu)
        v33_ldo = (u1p4[0] + 2.2, u1p4[1])
        B.track([u1p4, v33_ldo], "+3V3", 0.50, pcbnew.F_Cu)
        B.via(v33_ldo[0], v33_ldo[1], "+3V3", 0.50, 0.25)
        # C1 (+12V / GND) links von U1
        c1p1, c1p2 = padpos(c1, "1"), padpos(c1, "2")
        B.track([c1p1, (c1p1[0] - 1.2, c1p1[1])], "+12V", 0.40, pcbnew.F_Cu)
        B.via(c1p1[0] - 1.2, c1p1[1], "+12V", 0.50, 0.25)
        B.track([c1p2, (c1p2[0] + 1.2, c1p2[1])], "GND", 0.40, pcbnew.F_Cu)
        B.via(c1p2[0] + 1.2, c1p2[1], "GND", 0.50, 0.25)
        # C2 (+3V3 / GND) rechts von U1 (Pad 1 links zeigt direkt zu v33_ldo!)
        c2p1, c2p2 = padpos(c2, "1"), padpos(c2, "2")
        B.track([v33_ldo, c2p1], "+3V3", 0.40, pcbnew.F_Cu)
        B.track([c2p2, (c2p2[0] + 1.2, c2p2[1])], "GND", 0.40, pcbnew.F_Cu)
        B.via(c2p2[0] + 1.2, c2p2[1], "GND", 0.50, 0.25)

        # +3V3 von v33_ldo auf F.Cu nach oben ueber y=-19 (ausserhalb +12V-Zone!), dann Via auf In2.Cu -> a9v
        y_clear = -19.0
        B.track([v33_ldo, (v33_ldo[0], y_clear)], "+3V3", 0.50, pcbnew.F_Cu)
        B.via(v33_ldo[0], y_clear, "+3V3", 0.50, 0.25)
        B.track([(v33_ldo[0], y_clear), (a9v[0], y_clear), a9v], "+3V3", 0.50, pcbnew.In2_Cu)
        b3v3_pt = v33_ldo

    return {"slot": j1, "oculink": j2, "fan": j5, "r6": r6,
            "b3v3_pt": b3v3_pt, "a9v": a9v}
