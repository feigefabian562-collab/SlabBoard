# Slab V13 – Hauptplatine: OCuLink-Fehler beheben (läuft mit dem Python von KiCad 10, Aufruf über v13_hauptplatine_start.py).
# 1) Der 8700GE nutzt nur 8 der 16 Grafik-Lanes (0-7) und kann sie laut Berichten nicht aufteilen -> OCuLink von Lanes 8-11 auf 0-3.
# 2) Belegung nach Molex OCuLink-Spezifikation 2021431000: Reihe A = PER (Empfang des Hosts), Reihe B = PET (Senden des Hosts),
#    B9/B10 SMBus, B12 PERST#, B13 CPRSNT#, A10 CWAKE#, A12/A13 VSP (hier: Referenztakt GPP_CLK2).
# 3) Koppelkondensatoren 220 nF in den Sendeleitungen (fehlten), Pull-ups für CPRSNT#/CWAKE#.
# Ergebnis: pcb\SlabBoard_v13.kicad_pcb (Original bleibt unverändert) + out\v13\hauptplatine_v13.json
import os, sys, json, pcbnew
SB = r"."
src = os.path.join(SB, "SlabBoard.kicad_pcb")
dst = os.path.join(SB, "pcb", "SlabBoard_v13.kicad_pcb")
log = {"version": pcbnew.Version()}
b = pcbnew.LoadBoard(src)
fps = {f.GetReference(): f for f in b.GetFootprints()}


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


def setpad(ref, num, name):
    hit = 0
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            if name is None:
                p.SetNetCode(0)
            else:
                p.SetNet(net(name))
            hit += 1
    return hit


# alte Netze der Lanes 8-11 am OCuLink: Leiterbahnen/Vias dieser Netze entfernen (falsch verlegt)
old = set()
for k in (8, 9, 10, 11):
    for s in ("PCIE_TXP%d", "PCIE_TXN%d", "PCIE_RXP%d", "PCIE_RXN%d"):
        old.add(s % k)
rm = [t for t in b.GetTracks() if t.GetNetname() in old]
for t in rm:
    b.Remove(t)
log["entfernte_leiterbahnen_alte_lanes"] = len(rm)
J = "J3"
m = {}
for i, (a, bb) in enumerate(((3, 4), (6, 7), (15, 16), (18, 19))):
    m["A%d" % a] = "PCIE_RXP%d" % i
    m["A%d" % bb] = "PCIE_RXN%d" % i
    m["B%d" % a] = "OCU_TXP%d" % i
    m["B%d" % bb] = "OCU_TXN%d" % i
for n_ in (2, 5, 8, 11, 14, 17, 20):
    m["A%d" % n_] = "GND"
    m["B%d" % n_] = "GND"
m.update({"B9": "GPU_SMB_CLK", "B10": "GPU_SMB_DAT", "B12": "PCIE_RST0_L__EGPIO26", "B13": "OCU_PRSNT_L", "A10": "OCU_WAKE_L",
          "A12": "GPP_CLK2P", "A13": "GPP_CLK2N", "A9": None, "A1": None, "A21": None, "B1": None, "B21": None})
log["J3"] = {k: (v, setpad(J, k, v)) for k, v in m.items()}
# Koppelkondensatoren (Kopie eines vorhandenen 0201-Kondensators) neben J3
tpl_c = fps["C100"]
tpl_r = fps["R4"] if "R4" in fps else None
jx, jy = fps[J].GetPosition().x, fps[J].GetPosition().y
MM = pcbnew.FromMM
added = []
import re as _re
used = set(fps.keys())
def free_ref(prefix, start):
    n = start
    while "%s%d" % (prefix, n) in used:
        n += 1
    used.add("%s%d" % (prefix, n))
    return "%s%d" % (prefix, n)
boxes = [f.GetBoundingBox(False, False) for f in b.GetFootprints()]
tracks = [t.GetBoundingBox() for t in b.GetTracks()]
def free_spot(cx, cy, w, h, margin=MM(0.25)):
    """Suche spiralförmig um (cx, cy) eine Stelle ohne Bauteile und ohne Leiterbahnen/Vias (Kupfer F.Cu)."""
    for r in range(0, 60):
        for k in range(max(1, 8 * r)):
            import math as _m
            a = 2 * _m.pi * k / max(1, 8 * r)
            x = cx + int(r * MM(0.5) * _m.cos(a)); y = cy + int(r * MM(0.5) * _m.sin(a))
            bb = pcbnew.BOX2I(pcbnew.VECTOR2I(x - w // 2 - margin, y - h // 2 - margin), pcbnew.VECTOR2I(w + 2 * margin, h + 2 * margin))
            if any(bb.Intersects(o) for o in boxes) or any(bb.Intersects(t) for t in tracks):
                continue
            boxes.append(bb)
            return x, y
    return None
for i in range(4):
    for j, pol in enumerate(("P", "N")):
        c = pcbnew.FOOTPRINT(tpl_c)
        ref = free_ref("C", 300)
        c.SetReference(ref)
        c.SetValue("220n 0201 X7R (PCIe TX)")
        c.SetOrientationDegrees(90)
        spot = free_spot(jx + MM(-4.0 + 2.6 * i), jy + MM(7.0), MM(0.8), MM(1.3))
        if spot is None:
            raise RuntimeError("kein Platz fuer " + ref)
        c.SetPosition(pcbnew.VECTOR2I(*spot))
        b.Add(c)
        pads = sorted(c.Pads(), key=lambda p: p.GetNumber())
        pads[0].SetNet(net("PCIE_TX%s%d" % (pol, i)))
        pads[1].SetNet(net("OCU_TX%s%d" % (pol, i)))
        added.append(ref)
if tpl_r is not None:
    for k, (ref, nn) in enumerate((("R200", "OCU_PRSNT_L"), ("R201", "OCU_WAKE_L"))):
        r = pcbnew.FOOTPRINT(tpl_r)
        ref = free_ref("R", 300)
        r.SetReference(ref)
        r.SetValue("10k Pull-up")
        r.SetOrientationDegrees(90)
        spot = free_spot(jx + MM(8.0 + 2.5 * k), jy + MM(7.5), MM(1.2), MM(2.0))
        if spot is None:
            raise RuntimeError("kein Platz fuer " + ref)
        r.SetPosition(pcbnew.VECTOR2I(*spot))
        b.Add(r)
        pads = sorted(r.Pads(), key=lambda p: p.GetNumber())
        pads[0].SetNet(net("+3V3"))
        pads[1].SetNet(net(nn))
        added.append(ref)
log["neue_bauteile"] = added
fps[J].SetValue("OCuLink 4i: PCIe 4.0 x4 von Grafik-Lanes 0-3, Belegung Molex 2021431000 (A=Empfang, B=Senden)")
os.makedirs(os.path.dirname(dst), exist_ok=True)
import shutil
for ext in (".kicad_pro", ".kicad_dru"):
    sp = os.path.join(SB, "SlabBoard" + ext)
    if os.path.exists(sp):
        shutil.copyfile(sp, os.path.splitext(dst)[0] + ext)
pcbnew.SaveBoard(dst, b)
f2 = pcbnew.ZONE_FILLER(b)
f2.Fill(b.Zones())
pcbnew.SaveBoard(dst, b)
log["gespeichert"] = dst
json.dump(log, open(os.path.join(SB, "out", "v13", "hauptplatine_v13.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("ok", len(rm), added)
