# Slab V14 – Modulplatinen-Nachfix (boards\v13\*): laeuft mit dem Python von KiCad 10.
# Behebt DRC-Verstoesse, idempotent:
#  P1o_Oben_Strom : Via PRESENT 0,1 mm nach rechts (Clearance zu +48V-Tracks), Text B.SilkS auf 1,0 mm
#  P3o_Oben_Daten: Silk-Kreise der Pogo-Footprints P* von r=1,15 auf r=0,95 (silk_overlap weg)
#  S1_Fuss_Strom : J2-Litzenpad 2,4 -> 1,35 mm breit (ragte ueber Kreis-Outline), Texte 48V/GND auf 1,0 mm und leicht versetzt
#  S2_Fuss_Steuer: Text "S2" auf 1,0 mm
#  S3_Fuss_Daten : J2-Fahnenpads (Fahne_30) 3,0 -> 2,4 mm hoch (0,3 mm Randabstand zur Oberkante y=46)
#  S4_Fuss_Bild  : dito
# Danach: Zonen fuellen + speichern. Steckerpositionen und Netze bleiben unveraendert.
import os, sys, math, pcbnew
SB = r"."
MM = pcbnew.FromMM


def mm(x):
    return pcbnew.ToMM(x)


def fix_texts(b):
    n = 0
    for t in b.GetDrawings():
        if t.GetClass() == "PCB_TEXT" and t.GetLayerName().endswith("Silkscreen") and mm(t.GetTextHeight()) < 0.8:
            t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
            t.SetTextThickness(MM(0.15))
            n += 1
    return n


def move_text(b, text, layer, xy):
    for t in b.GetDrawings():
        if t.GetClass() == "PCB_TEXT" and t.GetText() == text and t.GetLayerName() == layer:
            if (mm(t.GetPosition().x), mm(t.GetPosition().y)) != (round(xy[0], 2), round(xy[1], 2)):
                t.SetPosition(pcbnew.VECTOR2I(MM(xy[0]), MM(xy[1])))
                return True
    return False


def board(name):
    return os.path.join(SB, "boards", "v13", name, name + ".kicad_pcb")


def save_fill(b, p):
    f = pcbnew.ZONE_FILLER(b)
    f.Fill(b.Zones())
    pcbnew.SaveBoard(p, b)


# ---------- P1o_Oben_Strom ----------
def fix_p1o():
    p = board("P1o_Oben_Strom")
    b = pcbnew.LoadBoard(p)
    log = []
    # Via PRESENT von (-0.4,2.15) auf (-0.3,2.15)
    old, new = pcbnew.VECTOR2I(MM(-0.4), MM(2.15)), pcbnew.VECTOR2I(MM(-0.3), MM(2.15))
    moved = 0
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == "PRESENT" and t.GetPosition() == old:
            t.SetPosition(new)
            moved += 1
    if moved:
        # verbundene Segmentenden nachziehen
        for t in b.GetTracks():
            if t.GetClass() == "PCB_TRACK":
                if t.GetStart() == old:
                    t.SetStart(new)
                if t.GetEnd() == old:
                    t.SetEnd(new)
    log.append("via_present_verschoben=%d" % moved)
    log.append("texte=%d" % fix_texts(b))
    save_fill(b, p)
    return log


# ---------- P3o_Oben_Daten ----------
def fix_p3o():
    p = board("P3o_Oben_Daten")
    b = pcbnew.LoadBoard(p)
    n = 0
    for f in b.GetFootprints():
        if f.GetReference().startswith("P"):
            for s in f.GraphicalItems():
                if s.GetLayerName() == "F.Silkscreen" and hasattr(s, "GetRadius"):
                    r = mm(s.GetRadius())
                    if abs(r - 1.0) > 0.001:
                        c = s.GetCenter()
                        e = s.GetEnd()
                        v = e - c
                        L = math.hypot(mm(v.x), mm(v.y))
                        if L > 0:
                            nv = pcbnew.VECTOR2I(int(c.x + v.x * 1.0 / L), int(c.y + v.y * 1.0 / L))
                            s.SetEnd(nv)
                            n += 1
    log = ["silk_kreise_radius1.0=%d" % n]
    save_fill(b, p)
    return log


# ---------- S1_Fuss_Strom ----------
def fix_s1():
    p = board("S1_Fuss_Strom")
    b = pcbnew.LoadBoard(p)
    log = []
    n = 0
    for f in b.GetFootprints():
        if f.GetReference() == "J2":
            for pd in f.Pads():
                sz = pd.GetSize()
                if abs(mm(sz.x) - 1.0) > 0.001 or abs(mm(sz.y) - 3.0) > 0.001:
                    pd.SetSize(pcbnew.VECTOR2I(MM(1.0), MM(3.0)))
                    n += 1
    log.append("litzen_pad_j2_1.0x3.0=%d" % n)
    # Zuleitungen an die kleineren Pads anpassen:
    # +48V: (-3.35,-1.65) -> (-4.05,-1.65) plus Stummel (-4.05,-1.65)->(-4.05,-0.8)
    p_old = pcbnew.VECTOR2I(MM(-3.35), MM(-1.65))
    p_new = pcbnew.VECTOR2I(MM(-4.05), MM(-1.65))
    stub = False
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "+48V" and t.GetStart() == p_old:
            t.SetStart(p_new)
            stub = True
    if stub:
        have = any(u.GetClass() == "PCB_TRACK" and u.GetStart() == pcbnew.VECTOR2I(MM(-4.05), MM(-1.65)) and u.GetEnd() == pcbnew.VECTOR2I(MM(-4.05), MM(-0.8)) for u in b.GetTracks())
        if not have:
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(pcbnew.VECTOR2I(MM(-4.05), MM(-1.65)))
            tr.SetEnd(pcbnew.VECTOR2I(MM(-4.05), MM(-0.8)))
            tr.SetWidth(MM(0.6))
            tr.SetLayer(pcbnew.F_Cu)
            tr.SetNetCode(b.FindNet("+48V").GetNetCode())
            b.Add(tr)
    move_text(b, "48V", "F.Silkscreen", (-2.9, 2.6))
    move_text(b, "GND", "F.Silkscreen", (3.0, 2.6))
    log.append("texte=%d" % fix_texts(b))
    save_fill(b, p)
    return log


# ---------- S2_Fuss_Steuer ----------
def fix_s2():
    p = board("S2_Fuss_Steuer")
    b = pcbnew.LoadBoard(p)
    log = ["texte=%d" % fix_texts(b)]
    save_fill(b, p)
    return log


# ---------- S3/S4 ----------
def fix_fahne(name):
    p = board(name)
    b = pcbnew.LoadBoard(p)
    n = 0
    for f in b.GetFootprints():
        if f.GetReference() == "J2":
            for pd in f.Pads():
                sz = pd.GetSize()
                if abs(mm(sz.y) - 2.35) > 0.001 and mm(sz.x) < 0.5:
                    pd.SetSize(pcbnew.VECTOR2I(MM(0.3), MM(2.35)))
                    n += 1
    # Zuleitungen an die neue Pad-Unterkante (43.0 -> 43.325) nachziehen
    m = 0
    y_alt = MM(43.0)
    y_neu = MM(43.325)
    xs = [MM(x) for x in (-7.25, -6.75, -6.25, -5.75, -5.25, -4.75, -4.25, -3.75, -3.25, -2.75, -2.25, -1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.25, 2.75, 3.25, 3.75, 4.25, 4.75, 5.25, 5.75, 6.25, 6.75, 7.25)]
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK":
            s, e = t.GetStart(), t.GetEnd()
            if s.y == y_alt and s.x in xs:
                t.SetStart(pcbnew.VECTOR2I(s.x, y_neu))
                m += 1
            if e.y == y_alt and e.x in xs:
                t.SetEnd(pcbnew.VECTOR2I(e.x, y_neu))
                m += 1
    log = ["j2_pads_2.35=%d" % n, "tracks_nachgezogen=%d" % m]
    save_fill(b, p)
    return log


if __name__ == "__main__":
    res = {}
    for name, fn in (("P1o_Oben_Strom", fix_p1o), ("P3o_Oben_Daten", fix_p3o), ("S1_Fuss_Strom", fix_s1),
                     ("S2_Fuss_Steuer", fix_s2), ("S3_Fuss_Daten", lambda: fix_fahne("S3_Fuss_Daten")),
                     ("S4_Fuss_Bild", lambda: fix_fahne("S4_Fuss_Bild"))):
        try:
            res[name] = fn()
            print(name, res[name])
        except Exception as e:
            res[name] = ["FEHLER: %r" % e]
            print(name, "FEHLER", repr(e))
