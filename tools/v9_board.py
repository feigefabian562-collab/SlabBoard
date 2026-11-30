# Slab V9 auf DeepSeeks Platine (R127): Akku-Block ist entfernt (pcb\SlabBoard_v9a.kicad_pcb), hier kommen dazu:
# 48-V-Eingang (Ideal-Dioden, Abwärtswandler 48 V -> 12 V VSYS), eFuse für 48 V nach oben, E-Link (PCIe x4) unten rechts mit Weiche,
# Lötfelder für Strom-Fuß und Strom-Scheibe, SlabLink oben (J28). Danach DRC, Bilder. Aufruf: <KiCad10>\bin\python.exe tools\v9_board.py
import os, sys, re, json, time, shutil, subprocess, traceback
ROOT = r"."
OUT = os.path.join(ROOT, "out"); LOGF = os.path.join(OUT, "v9_board.log")
open(LOGF, "w", encoding="utf-8").close()
def log(m):
    with open(LOGF, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + str(m) + "\n")
ST = {"start": time.strftime("%H:%M:%S"), "warn": [], "placed": {}, "cli": {}}
def warn(m): ST["warn"].append(m); log("WARNUNG " + m)
try:
    import pcbnew
    KIBIN = os.path.dirname(sys.executable); FPDIR = os.path.join(os.path.dirname(KIBIN), "share", "kicad", "footprints"); CLI = os.path.join(KIBIN, "kicad-cli.exe")
    PCB = os.path.join(ROOT, "SlabBoard.kicad_pcb"); SRC = os.path.join(ROOT, "pcb", "SlabBoard_v9a.kicad_pcb")
    BAK = os.path.join(ROOT, "pcb", "SlabBoard_DeepSeek_R127.kicad_pcb")
    if not os.path.exists(BAK): shutil.copy2(PCB, BAK); log("Sicherung: " + BAK)
    board = pcbnew.LoadBoard(SRC)
    MM = pcbnew.FromMM
    def mm(v): return pcbnew.ToMM(v)
    def P(X, Y): return pcbnew.VECTOR2I(MM(70 + X), MM(155 - Y))
    NETS = {}
    def net(name):
        n = NETS.get(name) or board.FindNet(name)
        if n is None: n = pcbnew.NETINFO_ITEM(board, name); board.Add(n)
        NETS[name] = n; return n
    def load(full):
        lib, name = full.split(":", 1)
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
        if fp is None: raise RuntimeError("Footprint fehlt: " + full)
        return fp
    def box(fp):
        xs, ys = [], []
        for want in ((pcbnew.F_CrtYd, pcbnew.B_CrtYd), (pcbnew.F_Fab, pcbnew.B_Fab)):
            for it in fp.GraphicalItems():
                if it.GetClass() not in ("PCB_SHAPE", "FP_SHAPE"): continue
                if it.GetLayer() in want:
                    b = it.GetBoundingBox(); xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
            if xs: break
        if not xs:
            for p in fp.Pads():
                b = p.GetBoundingBox(); xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
        return min(xs), min(ys), max(xs), max(ys)
    # Hindernisse einmal sammeln: Bauteile, Leiterbahnen der Außenlage, alle Vias, Sperrfläche der Backplate
    KEEP_B = [(6, 72, 11, 113)]
    OB = {"F": [], "B": []}
    for f in board.GetFootprints():
        b = box(f); OB["B" if f.IsFlipped() else "F"].append(b)
        for p in f.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                bb = p.GetBoundingBox(); OB["F" if f.IsFlipped() else "B"].append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    for t in board.GetTracks():
        bb = t.GetBoundingBox(); r = (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())
        if t.GetClass() == "PCB_VIA": OB["F"].append(r); OB["B"].append(r)
        elif t.GetLayer() == pcbnew.F_Cu: OB["F"].append(r)
        elif t.GetLayer() == pcbnew.B_Cu: OB["B"].append(r)
    for (a0, a1, b0, b1) in KEEP_B: OB["B"].append((MM(70 + a0), MM(155 - b1), MM(70 + a1), MM(155 - b0)))
    log("Hindernisse F %d, B %d" % (len(OB["F"]), len(OB["B"])))
    def place(ref, full, value, side, region, prefer, rots=(0, 90), margin=0.3):
        try: fp = load(full)
        except Exception as e: warn(f"{ref}: {e}"); return None
        fp.SetReference(ref); fp.SetValue(value); board.Add(fp); fp.SetPosition(P(*prefer))
        try: fp.Reference().SetVisible(False)   # wie bei DeepSeek: Referenzen nur auf Fab, kein Druck über Kupfer
        except Exception as e: warn(f'{ref} Referenz: {e!r}')
        if side == "B":
            try: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            except Exception: fp.Flip(fp.GetPosition(), True)
        X0, X1, Y0, Y1 = region; m = MM(margin)
        EX0, EY0, EX1, EY1 = MM(70 + 3.5), MM(155 - 121.5), MM(70 + 159.5), MM(155 - 3.5)
        for r in rots:
            fp.SetOrientationDegrees(r)
            x0, y0, x1, y1 = box(fp); px, py = fp.GetPosition().x, fp.GetPosition().y
            d = (x0 - px, y0 - py, x1 - px, y1 - py)
            cands = sorted(((X - prefer[0]) ** 2 + (Y - prefer[1]) ** 2, X, Y)
                           for X in [X0 + 0.25 * i for i in range(int((X1 - X0) / 0.25) + 1)]
                           for Y in [Y0 + 0.25 * j for j in range(int((Y1 - Y0) / 0.25) + 1)])
            for _, X, Y in cands:
                cx, cy = MM(70 + X), MM(155 - Y)
                a0, b0, a1, b1 = cx + d[0] - m, cy + d[1] - m, cx + d[2] + m, cy + d[3] + m
                if a0 < EX0 or a1 > EX1 or b0 < EY0 or b1 > EY1: continue
                if any(not (a1 < o0 or a0 > o2 or b1 < o1 or b0 > o3) for (o0, o1, o2, o3) in OB[side]): continue
                fp.SetPosition(pcbnew.VECTOR2I(int(cx), int(cy)))
                bb = box(fp); OB[side].append(bb)
                ST["placed"][ref] = {"at": [round(X, 2), round(Y, 2)], "side": side, "rot": r, "value": value,
                                     "box": [round(mm(bb[0]) - 70, 2), round(155 - mm(bb[3]), 2), round(mm(bb[2]) - 70, 2), round(155 - mm(bb[1]), 2)]}
                return fp
        warn(f"{ref}: kein freier Platz in {region}")
        return fp
    def setnets(fp, mapping):
        if fp is None: return
        have = {}
        for p in fp.Pads(): have.setdefault(p.GetNumber(), []).append(p)
        for pin, n in mapping.items():
            for p in have.get(pin, []): p.SetNet(net(n))
    FET = "Package_SO:Vishay_PowerPAK_1212-8_Single"
    FREI = (74.0, 104.0, 70.0, 113.0)      # Fläche des alten Laders (oben)
    # 1) Eingang: 48 V vom Dock (Strom-Fuß) und USB-C J9 (20-28 V) über Ideal-Dioden zusammengeführt
    place("U31", "Package_TO_SOT_SMD:SOT-23-6", "LM74700 Ideal-Diode 48 V Dock (Platzhalter-Pinbelegung)", "F", FREI, (80.0, 107.0))
    place("Q32", FET, "N-MOS 80 V Ideal-Diode Dock", "F", FREI, (85.0, 107.0))
    place("U32", "Package_TO_SOT_SMD:SOT-23-6", "LM74700 Ideal-Diode USB-C J9 (Platzhalter-Pinbelegung)", "F", FREI, (80.0, 111.0))
    place("Q33", FET, "N-MOS 40 V Ideal-Diode USB-C", "F", FREI, (85.0, 111.0))
    # 2) Abwärtswandler 15-60 V -> 12 V/12 A (VSYS für die Leistungsstufen, ersetzt den Akku-Lader)
    place("U30", "Package_DFN_QFN:Texas_RGP0020H_VQFN-20-1EP_4x4mm_P0.5mm_EP2.4x2.4mm", "LM5148 Buck-Regler 15-60 V auf 12 V (Gehäuse im Schaltplan prüfen)", "F", FREI, (90.0, 97.0))
    place("Q30", FET, "N-MOS 80 V Buck oben", "F", FREI, (80.0, 88.0))
    place("Q31", FET, "N-MOS 80 V Buck unten", "F", FREI, (80.0, 93.0))
    place("L30", "Inductor_SMD:L_Coilcraft_XAL7070-XXX", "6,8 uH XAL7070 Buck 12 V", "F", FREI, (89.0, 89.0))
    # 3) 48 V nach oben über die Strom-Scheibe, nur eingeschaltet wenn oben ein Gerät erkannt ist
    place("U33", "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", "TPS1663 eFuse 60 V/6 A, 48 V nach oben (Gehäuse prüfen)", "F", FREI, (96.0, 79.0))
    # 4) E-Link: PCIe x4 (OCuLink-Spuren) über Weiche zur Kontaktleiste unten rechts
    place("U34", "Package_DFN_QFN:QFN-24-1EP_3x3mm_P0.4mm_EP1.75x1.6mm", "PI2DBS16212A PCIe-Weiche OCuLink/E-Link TX", "F", (115.0, 158.0, 90.0, 113.0), (140.0, 104.0))
    place("U35", "Package_DFN_QFN:QFN-24-1EP_3x3mm_P0.4mm_EP1.75x1.6mm", "PI2DBS16212A PCIe-Weiche OCuLink/E-Link RX", "F", (115.0, 158.0, 90.0, 113.0), (145.0, 104.0))
    J24 = place("J24", "Connector_FFC-FPC:Amphenol_F32Q-1A7x1-11030_1x30-1MP_P0.5mm_Horizontal", "E-Link 30-pol. (Platzhalter I-PEX), PCIe x4 zur Leiste unten rechts", "B",
                (95.0, 158.0, 108.0, 121.5), (140.0, 117.0), rots=(0, 180, 90, 270))
    el = {str(p): "GND" for p in (1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 30)}
    for k, (a, b) in enumerate([(2, 3), (5, 6), (8, 9), (11, 12)]): el[str(a)] = f"ELINK_TX{k}P"; el[str(b)] = f"ELINK_TX{k}N"
    for k, (a, b) in enumerate([(14, 15), (17, 18), (20, 21), (23, 24)]): el[str(a)] = f"ELINK_RX{k}P"; el[str(b)] = f"ELINK_RX{k}N"
    el.update({"26": "ELINK_REFCLKP", "27": "ELINK_REFCLKN", "29": "ELINK_PERST_L", "MP": "GND"})
    setnets(J24, el)
    # 5) SlabLink oben (Deckel, USB4 #0) - DeepSeeks J22 bleibt der Fuß unten (USB4 #1)
    J28 = place("J28", "Connector_FFC-FPC:JAE_FF0825SA1_2Rows-25Pins_P0.40mm_Horizontal", "SlabLink oben 25-pol. (Platzhalter I-PEX), USB4 #0 zur Deckelleiste", "F",
                (9.0, 15.6, 110.4, 121.5), (12.3, 116.0), rots=(0, 90, 180, 270), margin=0.2)
    mt = {str(p): "GND" for p in (1, 4, 7, 10, 13, 16, 19, 22, 23, 24, 25)}
    mt.update({"2": "C0_TX1P", "3": "C0_TX1N", "5": "USBC0_RX1P__USB0_RXP__DP1_TXP3", "6": "USBC0_RX1N__USB0_RXN__DP1_TXN3", "8": "C0_TX2P", "9": "C0_TX2N",
               "11": "USBC0_RX2P__DP1_TXP0", "12": "USBC0_RX2N__DP1_TXN0", "14": "C0_SBU1", "15": "C0_SBU2", "17": "C0_CC1", "18": "SL1_ID", "20": "VBUS_C0", "21": "VBUS_C0"})
    setnets(J28, mt)
    # 6) Lötfelder: 48 V vom Strom-Fuß (unten vorn links) und 48 V zur Strom-Scheibe im Deckel (oben vorn links)
    for ref, side, reg, pref, n in (("J25A", "B", (3.5, 66.0, 3.5, 10.8), (16.0, 7.0), "VIN48_DOCK"), ("J25B", "B", (3.5, 66.0, 3.5, 10.8), (22.0, 7.0), "GND"),
                                     ("J26A", "F", (3.5, 60.0, 3.5, 34.0), (10.0, 24.0), "VOUT48_OBEN"), ("J26B", "F", (3.5, 60.0, 3.5, 34.0), (10.0, 30.0), "GND")):
        fp = place(ref, "Connector_Wire:SolderWirePad_1x01_SMD_2x4mm", "Litze " + n, side, reg, pref, rots=(0, 90))
        setnets(fp, {"1": n})
    PRO = os.path.join(ROOT, "SlabBoard.kicad_pro"); keep = open(PRO, "rb").read()
    board.Save(PCB); log("Gespeichert: " + PCB)
    open(PRO, "wb").write(keep); log("Projektdatei (Netzklassen, Regeln) unverändert zurückgeschrieben")
    def cli(name, args, timeout=900):
        t0 = time.time()
        try:
            r = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout)
            ST["cli"][name] = {"rc": r.returncode, "s": round(time.time() - t0, 1), "out": (r.stdout or "")[-800:]}
        except Exception as e: ST["cli"][name] = {"rc": -1, "err": repr(e)}
        log(f"cli {name}: {ST['cli'][name].get('rc')}")
    cli("drc", ["pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "--output", os.path.join(OUT, "drc_v9.json"), PCB])
    for side in ("top", "bottom"):
        cli("render_" + side, ["pcb", "render", "--output", os.path.join(OUT, f"render_v9_{side}.png"), "--side", side, "--quality", "high",
                               "--width", "2400", "--height", "1800", "--background", "opaque", PCB], 600)
except Exception:
    ST["fehler"] = traceback.format_exc(); log("FEHLER\n" + ST["fehler"])
ST["end"] = time.strftime("%H:%M:%S")
json.dump(ST, open(os.path.join(OUT, "v9_board.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
log("Ende")
