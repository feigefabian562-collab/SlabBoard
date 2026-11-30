# Slab-Board - Job 2: Grundplatine (Umriss, 8 Lagen, Bohrungen, Platzierungsplan, AM5-Sockel mit Netzen)
import os, csv, json, time, traceback, pcbnew
try:
    import wx
except Exception:
    wx = None
ROOT = r"."
FP_LIB = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
board = pcbnew.GetBoard()
st = {"job": "base_board", "start": time.strftime("%H:%M:%S")}
def say(m): print("[Slab] " + m)
def mm(x, y): return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
OX, OY = 70.0, 155.0
def P(X, Y): return mm(OX + X, OY - Y)   # Slab-Modell (X nach rechts, Y nach hinten) -> KiCad (hinten = oben)
def show(pause=0.4):
    pcbnew.Refresh()
    if wx:
        try: wx.SafeYield()
        except Exception: pass
    time.sleep(pause)
def rect(X0, Y0, X1, Y1, layer, w=0.12):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(P(X0, Y1)); s.SetEnd(P(X1, Y0)); s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(w)); board.Add(s); return s
def text(s, X, Y, layer, h=1.2, th=0.15):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(P(X, Y)); t.SetLayer(layer)
    t.SetTextSize(mm(h, h)); t.SetTextThickness(pcbnew.FromMM(th)); board.Add(t); return t
try:
    # 0) frueheren Lauf entfernen
    for it in list(board.GetDrawings()): board.Remove(it)
    for fp in list(board.GetFootprints()): board.Remove(fp)
    board.SetCopperLayerCount(8)
    say("8 Kupferlagen eingestellt")
    # 1) Umriss wie im Slab-V5-Modell: X 3..160, Y 3..122 -> 157 x 119 mm
    rect(3, 3, 160, 122, pcbnew.Edge_Cuts, 0.1)
    show(); say("Umriss 157 x 119 mm")
    # 2) Bohrungen: 2 Schrauben links (M2.5, an Masse), 4 Kuehler-/Backplate-Bolzen 54 x 90 mm (AM4/AM5-Standard)
    gnd = board.FindNet("GND")
    if gnd is None:
        gnd = pcbnew.NETINFO_ITEM(board, "GND"); board.Add(gnd)
    for i, (X, Y) in enumerate([(6, 8), (6, 116)]):
        h = pcbnew.FootprintLoad(os.path.join(FP_LIB, "MountingHole.pretty"), "MountingHole_2.7mm_M2.5_Pad_Via")
        h.SetReference(f"H{i+1}"); h.SetPosition(P(X, Y)); board.Add(h)
        for p in h.Pads(): p.SetNet(gnd)
    for i, (X, Y) in enumerate([(12, 17), (66, 17), (12, 107), (66, 107)]):
        h = pcbnew.FootprintLoad(os.path.join(FP_LIB, "MountingHole.pretty"), "MountingHole_4.3mm_M4")
        h.SetReference(f"H{i+3}"); h.SetPosition(P(X, Y)); board.Add(h)
    show(); say("Bohrungen gesetzt")
    # 3) Platzierungsplan aus dem 3D-Modell (Kommentarlage), damit man sieht, wo was hinkommt
    C = pcbnew.Cmts_User; D = pcbnew.Dwgs_User
    plan = [
        (6, 11, 72, 113, D, "AM5-Backplate (Unterseite) - Sperrzone"),
        (13, 92, 63, 103, C, "Spannungswandler VDDCR/SOC (6 Phasen)"),
        (80, 52, 156, 86, D, "SO-DIMM Kanal A (Unterseite)"),
        (80, 88, 156, 122, D, "SO-DIMM Kanal B (Unterseite)"),
        (77, 3, 159, 25, D, "M.2 2280 SSD 1 (Unterseite)"),
        (77, 27, 159, 49, D, "M.2 2280 SSD 2 (Unterseite)"),
        (122, 16, 152, 38, C, "WLAN M.2 2230"),
        (100, 86, 111, 97, C, "10GbE"),
        (82, 104, 91, 113, C, "USB-Hub"),
        (151, 84, 158, 92, C, "Luefter"),
    ]
    for X0, Y0, X1, Y1, lay, lab in plan:
        rect(X0, Y0, X1, Y1, lay, 0.1); text(lab, (X0+X1)/2, (Y0+Y1)/2, lay, 1.1, 0.12)
    ports = [(9.85, 110, 24.15, 122, "USB-A"), (29.35, 110, 43.65, 122, "USB-A"), (48.85, 110, 63.15, 122, "USB-A"),
             (68.5, 116.5, 77.5, 122, "USB-C 140W"), (83.5, 116.5, 92.5, 122, "USB4"), (98.5, 113, 113.5, 122, "HDMI"),
             (119, 103, 135, 122, "RJ45 10GbE"), (140, 110, 152, 122, "OCuLink"),
             (13, 3, 19, 7, "Taster"), (26.5, 3, 35.5, 9, "USB4 vorn"), (40.85, 3, 55.15, 15.5, "USB-A vorn")]
    for X0, Y0, X1, Y1, lab in ports:
        rect(X0, Y0, X1, Y1, C, 0.1); text(lab, (X0+X1)/2, (Y0+Y1)/2, C, 0.9, 0.1)
    text("HINTEN (Anschluesse)", 81.5, 124.3, C, 1.6, 0.2); text("VORN", 81.5, 0.8, C, 1.6, 0.2)
    show(); say("Platzierungsplan eingezeichnet")
    # 4) AM5-Sockel aus der Projektbibliothek, Mitte wie im Modell (39 / 62)
    sock = pcbnew.FootprintLoad(os.path.join(ROOT, "lib", "Slab.pretty"), "AM5_LGA1718")
    sock.SetReference("U1"); sock.SetValue("AM5 LGA1718 - Ryzen 7 PRO 8700GE")
    sock.SetPosition(P(39, 62)); board.Add(sock)
    show(); say("AM5-Sockel platziert: 1718 Kontakte")
    nets = {}
    with open(os.path.join(ROOT, "data", "am5_lands.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f): nets[row["land"]] = row["net"]
    cache = {"GND": gnd}; n_pad = 0
    for pad in sock.Pads():
        n = nets.get(pad.GetNumber(), "")
        if not n: continue
        ni = cache.get(n)
        if ni is None:
            ni = board.FindNet(n)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni)
            cache[n] = ni
        pad.SetNet(ni); n_pad += 1
    st.update({"pads_with_net": n_pad, "nets": len(cache), "socket_pads": len(list(sock.Pads()))})
    text("SLAB AM5 V0.1", 120, 60, pcbnew.F_SilkS, 2.0, 0.3)
    show(); say(f"Netze zugewiesen: {n_pad} Kontakte, {len(cache)} Netze")
    pcbnew.SaveBoard(board.GetFileName(), board)
    st["saved"] = board.GetFileName(); say("Gespeichert")
except Exception as e:
    st["error"] = traceback.format_exc(); say("FEHLER: " + repr(e))
st["end"] = time.strftime("%H:%M:%S")
json.dump(st, open(os.path.join(ROOT, "out", "job2.json"), "w", encoding="utf-8"), indent=2)
