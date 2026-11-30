# SlabPack-Kontaktplatine V11 (normal 8,8 mm und Slim 5,8 mm): 6 vergoldete Kontaktflächen vorn (zu den Federstiften im Schacht),
# Lötflächen für die Kabel der fertig gekauften 3S-Schutzplatine hinten, Kennwiderstand R1 (ID -> P-).
# Läuft in der KiCad-9-Python-Konsole: exec(open(r"...\boards\slabpack_contact.py", encoding="utf-8").read())
import pcbnew, os, subprocess, json
OUTDIR = r".\boards\slabpack"
CLI = r"<HOME>\AppData\Local\Programs\KiCad\9.0\bin\kicad-cli.exe"
os.makedirs(OUTDIR, exist_ok=True)
MM = pcbnew.FromMM
def V(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
CONTACTS = ["P+", "P+", "NTC", "ID", "P-", "P-"]          # von links, Blick auf die Kontaktseite
RID = {"normal": ("10k", "15 Wh"), "slim": ("4k7", "9 Wh")}  # Kennwiderstand: der Slab erkennt den Pack-Typ

def build(variant):
    H = 6.0 if variant == "normal" else 4.0                 # Plattenhöhe (Pack 8,8 / 5,8 mm minus Wände)
    W = 22.0; PH = 2.6 if variant == "normal" else 2.0      # Kontaktfläche hoch
    path = os.path.join(OUTDIR, "slabpack_%s.kicad_pcb" % variant)
    b = pcbnew.NewBoard(path)
    if b is None: raise RuntimeError("NewBoard lieferte None")
    b.SetCopperLayerCount(2)
    ds = b.GetDesignSettings()
    try: ds.SetBoardThickness(MM(0.8))
    except Exception: pass
    try: ds.m_CopperEdgeClearance = MM(0.3)
    except Exception: pass
    nets = {}
    for n in ("P+", "P-", "NTC", "ID"):
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
    # Umriss mit 0,5-mm-Fasen
    k = 0.5; pts = [(-W/2+k, -H/2), (W/2-k, -H/2), (W/2, -H/2+k), (W/2, H/2-k), (W/2-k, H/2), (-W/2+k, H/2), (-W/2, H/2-k), (-W/2, -H/2+k)]
    for i in range(len(pts)):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05))
        s.SetStart(V(*pts[i])); s.SetEnd(V(*pts[(i+1) % len(pts)])); b.Add(s)
    def lset(*ls):
        x = pcbnew.LSET()
        for l in ls: x.AddLayer(l)
        return x
    def footprint(ref, value, layer_front=True):
        fp = pcbnew.FOOTPRINT(b); fp.SetReference(ref); fp.SetValue(value); b.Add(fp); fp.SetPosition(V(0, 0))
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        if not layer_front:
            fp.SetLayer(pcbnew.B_Cu)
        return fp
    def pad(fp, num, x, y, w, h, net, front=True, rr=0.25):
        p = pcbnew.PAD(fp); p.SetNumber(num); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
        p.SetSize(V(w, h)); p.SetRoundRectRadiusRatio(rr)
        p.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.F_Mask) if front else lset(pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_Paste))
        fp.Add(p); p.SetPosition(V(x, y)); p.SetNet(nets[net]); return p
    # J1: Kontaktflächen vorn (ohne Paste, ENIG/Hartgold), Raster 3,0 mm
    J1 = footprint("J1", "SlabPack-Kontakt 6x")
    py = -0.3 if variant == "normal" else 0.4
    for i, n in enumerate(CONTACTS):
        pad(J1, str(i + 1), -7.5 + i * 3.0, py, 1.8, PH, n)
    # J2: Kabel-Lötflächen hinten
    J2 = footprint("J2", "Kabel P+ NTC P-", layer_front=False)
    ly = -0.6 if variant == "normal" else -0.4; lh = 2.0 if variant == "normal" else 1.6
    pad(J2, "1", -6.0, ly, 4.6, lh, "P+", front=False, rr=0.15)
    pad(J2, "2", -1.5, ly, 1.8, lh, "NTC", front=False, rr=0.2)
    pad(J2, "3", 6.0, ly, 4.6, lh, "P-", front=False, rr=0.15)
    # R1 0603 hinten: ID -> P-
    R1 = footprint("R1", RID[variant][0], layer_front=False)
    pad(R1, "1", 1.6, ly, 0.8, 0.95, "ID", front=False, rr=0.25); pad(R1, "2", 3.2, ly, 0.8, 0.95, "P-", front=False, rr=0.25)
    # Durchkontaktierung: oberhalb der Kontaktfläche (außerhalb der Reibzone), P+/P- doppelt
    vy = -2.35 if variant == "normal" else -1.25              # unterhalb der Fläche, außerhalb der Reibzone
    def via(x, y, net, d=0.6, drill=0.3):
        v = pcbnew.PCB_VIA(b); b.Add(v); v.SetPosition(V(x, y)); v.SetDrill(MM(drill))
        try: v.SetWidth(MM(d))
        except Exception: v.SetWidth(pcbnew.F_Cu, MM(d))
        v.SetNet(nets[net]); return v
    def track(x1, y1, x2, y2, net, w, layer):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(nets[net]); b.Add(t)
    for i, n in enumerate(CONTACTS):
        x = -7.5 + i * 3.0
        via(x, vy, n); track(x, py, x, vy, n, 0.6 if n in ("P+", "P-") else 0.4, pcbnew.F_Cu)
    # Rückseite: Vias zu den Lötflächen
    track(-7.5, vy, -4.5, vy, "P+", 0.6, pcbnew.B_Cu); track(-6.0, vy, -6.0, ly, "P+", 0.6, pcbnew.B_Cu)
    track(4.5, vy, 7.5, vy, "P-", 0.6, pcbnew.B_Cu); track(6.0, vy, 6.0, ly, "P-", 0.6, pcbnew.B_Cu)
    track(-1.5, vy, -1.5, ly, "NTC", 0.4, pcbnew.B_Cu)
    track(1.5, vy, 1.5, vy + 0.3, "ID", 0.3, pcbnew.B_Cu); track(1.5, vy + 0.3, 1.6, ly, "ID", 0.3, pcbnew.B_Cu)
    track(3.2, ly, 3.7, ly, "P-", 0.4, pcbnew.B_Cu)
    # Beschriftung
    def txt(s, x, y, layer, size=0.7, mirror=False):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
        t.SetTextSize(V(size, size)); t.SetTextThickness(MM(size * 0.15))
        if mirror: t.SetMirrored(True)
        b.Add(t)
    yb = H / 2 - 0.55
    txt("SLABPACK %s V11" % RID[variant][1].replace(" ", ""), 0, yb, pcbnew.B_SilkS, 0.8, mirror=True)
    if variant == "normal":
        for i, n in enumerate(CONTACTS):
            txt(n, -7.5 + i * 3.0, yb, pcbnew.F_SilkS, 0.8)
    pcbnew.SaveBoard(path, b)
    # Lagenaufbau mit schwarzem Lötstopplack und ENIG in die Datei schreiben (Ansicht und Fertigungshinweis)
    STACK = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (color "FR4 natural") (thickness 0.71) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
"""
    t_ = open(path, encoding="utf-8").read()
    if "(stackup" not in t_: t_ = t_.replace("\t(setup\n", "\t(setup\n" + STACK, 1)
    open(path, "w", encoding="utf-8").write(t_)
    return path

report = {}
for var in ("normal", "slim"):
    p = build(var); g = os.path.join(OUTDIR, "fab_" + var); os.makedirs(g, exist_ok=True)
    r = {}
    def run(args):
        q = subprocess.run([CLI] + args, capture_output=True, text=True, creationflags=0x08000000)
        return q.returncode, (q.stdout + q.stderr)[-600:]
    r["drc"] = run(["pcb", "drc", "--format", "json", "--severity-all", "-o", os.path.join(g, "drc.json"), p])
    r["gerber"] = run(["pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,B.Paste,Edge.Cuts", "-o", g + os.sep, p])
    r["drill"] = run(["pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "-o", g + os.sep, p])
    r["render_top"] = run(["pcb", "render", "--side", "top", "--quality", "high", "--width", "1600", "--height", "900", "-o", os.path.join(OUTDIR, var + "_oben.png"), p])
    r["render_bottom"] = run(["pcb", "render", "--side", "bottom", "--quality", "high", "--width", "1600", "--height", "900", "-o", os.path.join(OUTDIR, var + "_unten.png"), p])
    report[var] = r
json.dump(report, open(os.path.join(OUTDIR, "lauf.json"), "w"), indent=1)
print("SlabPack-Platinen fertig:", {k: {a: b[0] for a, b in v.items()} for k, v in report.items()})
