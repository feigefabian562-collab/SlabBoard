# SlabBoard V17 – gemeinsame Bausteine fuer 6-Lagen-SXM2-Carrier-PCBs (KiCad 10 pcbnew)
# Stackup (6L, 1,6 mm FR-4, 2 oz Power/GND innen, matt-schwarze Loetstoppmaske, weisser Siebdruck, ENIG):
#   F.Cu   (35 um / 1 oz): Bauteile + SXM2 MEG-Array + PCIe RX0..3 (planar)
#   In1.Cu (35 um / 1 oz): durchgehende GND-Referenzflaeche
#   In2.Cu (70 um / 2 oz): +12V Hochstrom-Power-Plane (25A Single / 50A Dual)
#   In3.Cu (70 um / 2 oz): GND Hochstrom-Return-Plane
#   In4.Cu (35 um / 1 oz): +3V3-Verteilung + GND-Referenzflaeche ueber B.Cu
#   B.Cu   (35 um / 1 oz): PCIe TX0..3, REFCLK+/-, Sidebands
import os, sys, csv
sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew

SB = r"."
LIB_SLAB = os.path.join(SB, "lib", "Slab.pretty")
LIB_STD = os.path.join(SB, "lib", "kicad_std")
LIB_SXM2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sxm2.pretty")

STACKUP_6L_BLACK_2OZ = '''\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "#000000") (thickness 0.015))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(dielectric 1 (type "prepreg") (thickness 0.18) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))
\t\t\t(dielectric 2 (type "core") (thickness 0.35) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.070))
\t\t\t(dielectric 3 (type "prepreg") (thickness 0.30) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.070))
\t\t\t(dielectric 4 (type "core") (thickness 0.35) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.035))
\t\t\t(dielectric 5 (type "prepreg") (thickness 0.18) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "#000000") (thickness 0.015))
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

class Builder6L:
    def __init__(self, name, w, h, layers=6):
        self.name = name
        self.b = pcbnew.CreateEmptyBoard()
        self.b.SetCopperLayerCount(layers)
        ds = self.b.GetDesignSettings()
        try:
            ds.SetBoardThickness(mm(1.6))
        except Exception:
            pass
        for attr, val in (("m_MinClearance", mm(0.15)), ("m_CopperEdgeClearance", mm(0.3)),
                          ("m_MinThroughDrill", mm(0.2))):
            if hasattr(ds, attr):
                try:
                    setattr(ds, attr, val)
                except Exception:
                    pass
        self.w, self.h = w, h
        self.nets = {}
        self.bom = []

    def net(self, name):
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def nc(self, name):
        return self.net(name).GetNetCode()

    def place(self, ref, libpath, fpname, x, y, rot=0.0, value=None,
              ref_offset=None, mpn="", shop="", comment=""):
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
        if mpn or comment:
            self.bom.append({
                "Designator": ref,
                "Value": value or fpname,
                "Footprint": fpname,
                "MPN": mpn,
                "Shop_Code": shop,
                "Comment": comment,
            })
        return fp

    def pads_net(self, fp, mapping):
        items = mapping.items() if isinstance(mapping, dict) else mapping
        for pn, n in items:
            code = self.nc(n)
            for p in fp.Pads():
                if p.GetPadName() == pn:
                    p.SetNetCode(code)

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

    def seg(self, x1, y1, x2, y2, layer, width=0.12):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(x1, y1))
        s.SetEnd(pt(x2, y2))
        s.SetWidth(mm(width))
        s.SetLayer(layer)
        self.b.Add(s)
        return s

    def rect(self, x1, y1, x2, y2, layer, width=0.15):
        self.seg(x1, y1, x2, y1, layer, width)
        self.seg(x2, y1, x2, y2, layer, width)
        self.seg(x2, y2, x1, y2, layer, width)
        self.seg(x1, y2, x1, y1, layer, width)

    def outline_rect(self, x1, y1, x2, y2):
        self.rect(x1, y1, x2, y2, pcbnew.Edge_Cuts, 0.10)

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

    def write_bom(self, csv_path):
        # Gruppiere identische Bauteile fuer JLCPCB / PCBWay BOM-CSV
        grouped = {}
        for row in self.bom:
            key = (row["Value"], row["Footprint"], row["MPN"], row["Shop_Code"], row["Comment"])
            grouped.setdefault(key, []).append(row["Designator"])
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Qty", "Value", "Footprint", "MPN", "LCSC_or_Mouser", "Comment"])
            for (val, fp, mpn, shop, cmt), refs in grouped.items():
                w.writerow([",".join(refs), len(refs), val, fp, mpn, shop, cmt])

    def fill_and_save(self, path):
        filler = pcbnew.ZONE_FILLER(self.b)
        filler.Fill(self.b.Zones())
        pcbnew.SaveBoard(path, self.b)
        txt = open(path, encoding="utf-8").read()
        if "(stackup" not in txt and "(setup\n" in txt:
            txt = txt.replace("(setup\n", "(setup\n" + STACKUP_6L_BLACK_2OZ, 1)
            open(path, "w", encoding="utf-8", newline="\n").write(txt)
        elif "(stackup" not in txt and "(setup\r\n" in txt:
            txt = txt.replace("(setup\r\n", "(setup\n" + STACKUP_6L_BLACK_2OZ, 1)
            open(path, "w", encoding="utf-8", newline="\n").write(txt)
        print("gespeichert (6L schwarz 2oz):", path)
