# SlabBoard v100 – gemeinsame Bausteine fuer den 4-Lagen-Platinenaufbau (KiCad 10 pcbnew)
# Aufruf: KiCad-10-Python: <HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe
# V16-Fix: 4-Lagen-Stackup (F.Cu / In1.Cu GND / In2.Cu Power+GND / B.Cu), schwarze Loetstoppmaske,
#          pads_net weist ALLE gleichnamigen Pads zu (z.B. 4x SH am OCuLink, 2x Pin2 am SOT-223).
import os, sys, math
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew

SB = r"."
LIB_SLAB = os.path.join(SB, "lib", "Slab.pretty")
LIB_STD = os.path.join(SB, "lib", "kicad_std")

STACKUP_4L_BLACK = '''\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "#000000") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(dielectric 1 (type "prepreg") (thickness 0.20) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))
\t\t\t(dielectric 2 (type "core") (thickness 1.06) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.035))
\t\t\t(dielectric 3 (type "prepreg") (thickness 0.20) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "#000000") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
'''

def mm(v):
    return int(round(float(v) * 1e6))

def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))

class Builder:
    def __init__(self, name, w, h, layers=4):
        self.name = name
        self.b = pcbnew.CreateEmptyBoard()
        self.b.SetCopperLayerCount(layers)
        ds = self.b.GetDesignSettings()
        try:
            ds.SetBoardThickness(mm(1.6))
        except Exception as e:
            print("WARN SetBoardThickness:", e)
        for attr, val in (("m_MinClearance", mm(0.15)), ("m_CopperEdgeClearance", mm(0.3)),
                          ("m_MinThroughDrill", mm(0.2))):
            if hasattr(ds, attr):
                try:
                    setattr(ds, attr, val)
                except Exception as e:
                    print("WARN", attr, e)
        self.w, self.h = w, h
        self.nets = {}

    # ---------- Netze ----------
    def net(self, name):
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def nc(self, name):
        return self.net(name).GetNetCode()

    # ---------- Footprints ----------
    def place(self, ref, libpath, fpname, x, y, rot=0.0, value=None, ref_offset=None):
        fp = pcbnew.FootprintLoad(libpath, fpname)
        if fp is None:
            raise RuntimeError("Footprint nicht ladbar: %s aus %s" % (fpname, libpath))
        fp.SetReference(ref)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        if value is not None:
            fp.SetValue(value)
        if ref_offset is not None:
            rf = fp.Reference()
            rf.SetPosition(pt(x + ref_offset[0], y + ref_offset[1]))
            if len(ref_offset) >= 3:
                try:
                    rf.SetTextAngle(pcbnew.EDA_ANGLE(float(ref_offset[2]), pcbnew.DEGREES_T))
                except Exception:
                    rf.SetTextAngleDegrees(float(ref_offset[2]))
        self.b.Add(fp)
        return fp

    def pads_net(self, fp, mapping):
        """mapping: dict {padname: netname} oder Liste [(padname, netname)].
        Weist ALLEN Pads mit passendem Namen das Netz zu (wichtig fuer SH x4, SOT-223 Pin2 x2)."""
        items = mapping.items() if isinstance(mapping, dict) else mapping
        for pn, n in items:
            code = self.nc(n)
            for p in fp.Pads():
                if p.GetPadName() == pn:
                    p.SetNetCode(code)

    # ---------- Leiterbahnen ----------
    def track(self, pts, netname, width, layer=pcbnew.F_Cu):
        code = self.nc(netname)
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) < 1e-4 and abs(a[1] - b[1]) < 1e-4:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(pt(a[0], a[1]))
            t.SetEnd(pt(b[0], b[1]))
            t.SetWidth(mm(width))
            t.SetLayer(layer)
            t.SetNetCode(code)
            self.b.Add(t)

    def via(self, x, y, netname, dia=0.45, drill=0.2):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(pt(x, y))
        v.SetWidth(mm(dia))
        v.SetDrill(mm(drill))
        v.SetNetCode(self.nc(netname))
        self.b.Add(v)
        return v

    # ---------- Zonen ----------
    def zone(self, pts, netname, layer, clearance=0.25, min_width=0.2, solid=True, priority=0):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNetCode(self.nc(netname))
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(min_width))
        z.SetAssignedPriority(priority)
        try:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        except Exception:
            pass
        try:
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        except Exception:
            pass
        o = z.Outline()
        o.NewOutline()
        for (x, y) in pts:
            o.Append(pt(x, y))
        self.b.Add(z)
        return z

    # ---------- Grafik ----------
    def seg(self, x1, y1, x2, y2, layer, width=0.1):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(x1, y1))
        s.SetEnd(pt(x2, y2))
        s.SetWidth(mm(width))
        s.SetLayer(layer)
        self.b.Add(s)
        return s

    def outline_rect(self, x1, y1, x2, y2):
        self.seg(x1, y1, x2, y1, pcbnew.Edge_Cuts)
        self.seg(x2, y1, x2, y2, pcbnew.Edge_Cuts)
        self.seg(x2, y2, x1, y2, pcbnew.Edge_Cuts)
        self.seg(x1, y2, x1, y1, pcbnew.Edge_Cuts)

    def text(self, s, x, y, layer=pcbnew.F_SilkS, size=1.0, thick=0.15, rot=0.0, mirror=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(pt(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pt(size, size))
        t.SetTextThickness(mm(thick))
        try:
            t.SetTextAngle(pcbnew.EDA_ANGLE(float(rot), pcbnew.DEGREES_T))
        except Exception:
            t.SetTextAngleDegrees(float(rot))
        t.SetMirrored(mirror)
        self.b.Add(t)
        return t

    # ---------- Speichern ----------
    def fill_and_save(self, path):
        filler = pcbnew.ZONE_FILLER(self.b)
        filler.Fill(self.b.Zones())
        pcbnew.SaveBoard(path, self.b)
        # 4-Lagen-Stackup mit schwarzer Loetstoppmaske einfuegen
        txt = open(path, encoding="utf-8").read()
        if "(stackup" not in txt and "(setup\n" in txt:
            txt = txt.replace("(setup\n", "(setup\n" + STACKUP_4L_BLACK, 1)
            open(path, "w", encoding="utf-8", newline="\n").write(txt)
        elif "(stackup" not in txt and "(setup\r\n" in txt:
            txt = txt.replace("(setup\r\n", "(setup\n" + STACKUP_4L_BLACK, 1)
            open(path, "w", encoding="utf-8", newline="\n").write(txt)
        print("gespeichert (4L schwarz):", path)
