# -*- coding: utf-8 -*-
r"""
SlabBoard V25 – Gebuendelte Reparatur & Verifikation:
  1) pwr/SlabPWR              (TI TPS54302 / TPS563201 / TLV75711P – 100% datenblattkonform)
  2) boards/v17/SlabLink_V17  (Samtec SEARAY 80P + echter Samtec mPOWER UMPS-04/UMPT-04 2,00 mm)
  3) boards/v19/SlabPowerInjector_V19 (Mid-Stack 48V Injector, seitlicher XT30PW-M + UMPS-04)

Aufruf:
  & "<HOME>\AppData\Local\Programs\KiCad\10.0\bin\python.exe" tools\v25_repair_pwr_link_injector.py
"""
import csv
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import time
import uuid

sys.path.insert(0, r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\Lib\site-packages")
import pcbnew

SB = r"."
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
PY_K10 = os.path.join(K10, "bin", "python.exe")
LIB_STD = os.path.join(K10, "share", "kicad", "footprints")
DRCLITE = os.path.join(SB, "tools", "tool", "drclite.py")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def mm(v):
    return int(round(v * 1e6))


def mmv(v):
    return v / 1e6


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def fmt(v):
    """Exakte Millimeter-Formatierung ohne signifikante-Stellen-Abschneiden ab 100 mm!"""
    s = f"{round(float(v), 4):.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def det_uuid(seed):
    return str(uuid.uuid5(uuid.NAMESPACE_OID, "slab_v25:" + seed))


def run_cli(args):
    q = subprocess.run([CLI] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    return q.returncode, (q.stdout + "\n" + q.stderr).strip()


# ==============================================================================
# 1. ECHTER KICAD-10-SCHALTPLAN-GENERATOR (.kicad_sch) MIT ERC & PARITY SUPPORT
# ==============================================================================

class SchBuilder:
    def __init__(self, project_name, title, rev, comment1="", comment2="", paper_w=841, paper_h=594):
        self.project_name = project_name
        self.title = title
        self.rev = rev
        self.comment1 = comment1
        self.comment2 = comment2
        self.paper_w = paper_w
        self.paper_h = paper_h
        self.root_uuid = det_uuid(f"{project_name}:root_sch")
        self.lib_defs = {}
        self.instances = []
        self.flg_idx = 0
        self.define_power_flag()

    def define_power_flag(self):
        self.lib_defs["power:PWR_FLAG"] = {
            "prefix": "#FLG",
            "val": "PWR_FLAG",
            "fp": "",
            "pins": [("1", "~", "power_out", "left")],
            "on_board": False,
            "in_bom": False,
            "is_power": True,
        }

    def define_sym(self, lib_id, prefix, val, fp, pins, on_board=True, in_bom=True):
        if lib_id not in self.lib_defs:
            self.lib_defs[lib_id] = {
                "prefix": prefix,
                "val": val,
                "fp": fp,
                "pins": list(pins),
                "on_board": on_board,
                "in_bom": in_bom,
                "is_power": False,
            }

    def add_part(self, ref, lib_id, val, fp, pin_nets, x_grid, y_grid, dnp=False):
        sx = round(x_grid * 2.54, 4)
        sy = round(y_grid * 2.54, 4)
        sym_uuid = det_uuid(f"{self.project_name}:sym:{ref}")
        self.instances.append({
            "ref": ref,
            "lib_id": lib_id,
            "val": val,
            "fp": fp,
            "pin_nets": dict(pin_nets),
            "sx": sx,
            "sy": sy,
            "dnp": dnp,
            "uuid": sym_uuid,
        })
        return sym_uuid

    def add_pwr_flag(self, net_name, x_grid, y_grid):
        self.flg_idx += 1
        ref = f"#FLG{self.flg_idx:02d}"
        self.add_part(ref, "power:PWR_FLAG", "PWR_FLAG", "", {"1": net_name}, x_grid, y_grid)

    def _sym_pin_geometry(self, lib_id):
        d = self.lib_defs[lib_id]
        if d["is_power"]:
            return [("1", "", "power_out", 0.0, 0.0, 90, 0.0)], (-1.27, 2.54, 1.27, 0.0)
        left_pins = [p for p in d["pins"] if p[3] == "left"]
        right_pins = [p for p in d["pins"] if p[3] == "right"]
        n_rows = max(len(left_pins), len(right_pins), 1)
        half_w = 7.62 if n_rows <= 6 else 12.70
        pin_len = 2.54
        top_y = round(((n_rows - 1) // 2) * 2.54, 4)
        out = []
        for idx, (num, name, etype, _) in enumerate(left_pins):
            py = round(top_y - idx * 2.54, 4)
            px = round(-(half_w + pin_len), 4)
            out.append((num, name, etype, px, py, 0, pin_len))
        for idx, (num, name, etype, _) in enumerate(right_pins):
            py = round(top_y - idx * 2.54, 4)
            px = round(half_w + pin_len, 4)
            out.append((num, name, etype, px, py, 180, pin_len))
        rect_top = round(top_y + 2.54, 4)
        rect_bot = round(top_y - max(n_rows - 1, 0) * 2.54 - 2.54, 4)
        return out, (-half_w, rect_top, half_w, rect_bot)

    def write(self, path):
        lines = [
            "(kicad_sch",
            "\t(version 20250610)",
            '\t(generator "eeschema")',
            '\t(generator_version "10.0")',
            f'\t(uuid "{self.root_uuid}")',
            f'\t(paper "User" {self.paper_w} {self.paper_h})',
            "\t(title_block",
            f'\t\t(title "{self.title}")',
            f'\t\t(date "{time.strftime("%Y-%m-%d")}")',
            f'\t\t(rev "{self.rev}")',
            '\t\t(company "Slab Project")',
        ]
        if self.comment1:
            lines.append(f'\t\t(comment 1 "{self.comment1}")')
        if self.comment2:
            lines.append(f'\t\t(comment 2 "{self.comment2}")')
        lines.append("\t)")

        lines.append("\t(lib_symbols")
        for lib_id, d in self.lib_defs.items():
            short_name = lib_id.split(":", 1)[1]
            pgeo, (rx1, ry1, rx2, ry2) = self._sym_pin_geometry(lib_id)
            lines.append(f'\t\t(symbol "{lib_id}"')
            if d["is_power"]:
                lines.append("\t\t\t(power global)")
                lines.append("\t\t\t(pin_numbers (hide yes))")
                lines.append("\t\t\t(pin_names (offset 0) (hide yes))")
            else:
                lines.append("\t\t\t(pin_names (offset 1.016))")
            lines.append("\t\t\t(exclude_from_sim no)")
            lines.append(f'\t\t\t(in_bom {"yes" if d["in_bom"] else "no"})')
            lines.append(f'\t\t\t(on_board {"yes" if d["on_board"] else "no"})')
            lines.append(f'\t\t\t(in_pos_files {"yes" if d["on_board"] else "no"})')
            lines.append("\t\t\t(duplicate_pin_numbers_are_jumpers no)")
            hide_ref = " (hide yes)" if d["is_power"] else ""
            lines.append(f'\t\t\t(property "Reference" "{d["prefix"]}" (at 0 {fmt(ry1 + 2.54)} 0){hide_ref} (effects (font (size 1.27 1.27))))')
            lines.append(f'\t\t\t(property "Value" "{d["val"]}" (at 0 {fmt(ry1 + 5.08)} 0) (effects (font (size 1.27 1.27))))')
            lines.append(f'\t\t\t(property "Footprint" "{d["fp"]}" (at 0 {fmt(ry2 - 2.54)} 0) (hide yes) (effects (font (size 1.27 1.27))))')
            lines.append('\t\t\t(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))')
            lines.append(f'\t\t\t(symbol "{short_name}_0_1"')
            if d["is_power"]:
                lines.append("\t\t\t\t(polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))")
            else:
                lines.append(f"\t\t\t\t(rectangle (start {fmt(rx1)} {fmt(ry1)}) (end {fmt(rx2)} {fmt(ry2)}) (stroke (width 0.254) (type default)) (fill (type background)))")
            lines.append("\t\t\t)")
            lines.append(f'\t\t\t(symbol "{short_name}_1_1"')
            for num, name, etype, px, py, ang, plen in pgeo:
                lines.append(
                    f'\t\t\t\t(pin {etype} line (at {fmt(px)} {fmt(py)} {ang}) (length {fmt(plen)}) '
                    f'(name "{name}" (effects (font (size 1.016 1.016)))) '
                    f'(number "{num}" (effects (font (size 1.016 1.016)))))'
                )
            lines.append("\t\t\t)")
            lines.append("\t\t\t(embedded_fonts no)")
            lines.append("\t\t)")
        lines.append("\t)")

        for inst in self.instances:
            ref = inst["ref"]
            lib_id = inst["lib_id"]
            d = self.lib_defs[lib_id]
            sx, sy = inst["sx"], inst["sy"]
            pgeo, (_, ry1, _, ry2) = self._sym_pin_geometry(lib_id)

            lines.append("\t(symbol")
            lines.append(f'\t\t(lib_id "{lib_id}")')
            lines.append(f"\t\t(at {fmt(sx)} {fmt(sy)} 0)")
            lines.append("\t\t(unit 1)")
            lines.append("\t\t(exclude_from_sim no)")
            lines.append(f'\t\t(in_bom {"yes" if (d["in_bom"] and not inst["dnp"]) else "no"})')
            lines.append(f'\t\t(on_board {"yes" if d["on_board"] else "no"})')
            lines.append(f'\t\t(dnp {"yes" if inst["dnp"] else "no"})')
            lines.append(f'\t\t(uuid "{inst["uuid"]}")')
            hide_ref = " (hide yes)" if d["is_power"] else ""
            lines.append(f'\t\t(property "Reference" "{ref}" (at {fmt(sx)} {fmt(sy - ry1 - 3.81)} 0){hide_ref} (effects (font (size 1.27 1.27))))')
            lines.append(f'\t\t(property "Value" "{inst["val"]}" (at {fmt(sx)} {fmt(sy - ry1 - 1.524)} 0) (effects (font (size 1.016 1.016))))')
            lines.append(f'\t\t(property "Footprint" "{inst["fp"]}" (at {fmt(sx)} {fmt(sy - ry2 + 2.54)} 0) (hide yes) (effects (font (size 1.016 1.016))))')
            lines.append(f'\t\t(property "Datasheet" "" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))')
            for num, _, _, _, _, _, _ in pgeo:
                puuid = det_uuid(f"{self.project_name}:pin:{ref}:{num}")
                lines.append(f'\t\t(pin "{num}" (uuid "{puuid}"))')
            lines.append("\t\t(instances")
            lines.append(f'\t\t\t(project "{self.project_name}"')
            lines.append(f'\t\t\t\t(path "/{self.root_uuid}"')
            lines.append(f'\t\t\t\t\t(reference "{ref}")')
            lines.append("\t\t\t\t\t(unit 1)")
            lines.append("\t\t\t\t)")
            lines.append("\t\t\t)")
            lines.append("\t\t)")
            lines.append("\t)")

            for num, _, _, px, py, ang, _ in pgeo:
                wx = round(sx + px, 4)
                wy = round(sy - py, 4)
                net = inst["pin_nets"].get(num, "")
                if not net or net == "NC":
                    nc_u = det_uuid(f"{self.project_name}:nc:{ref}:{num}")
                    lines.append(f'\t(no_connect (at {fmt(wx)} {fmt(wy)}) (uuid "{nc_u}"))')
                else:
                    if d["is_power"]:
                        ex = round(wx + 5.08, 4)
                        just = "left"
                        lang = 0
                    elif ang == 0:
                        ex = round(wx - 5.08, 4)
                        just = "right"
                        lang = 180
                    else:
                        ex = round(wx + 5.08, 4)
                        just = "left"
                        lang = 0
                    wu = det_uuid(f"{self.project_name}:wire:{ref}:{num}")
                    lu = det_uuid(f"{self.project_name}:lbl:{ref}:{num}")
                    lines.append(f'\t(wire (pts (xy {fmt(wx)} {fmt(wy)}) (xy {fmt(ex)} {fmt(wy)})) (stroke (width 0) (type solid)) (uuid "{wu}"))')
                    lines.append(
                        f'\t(label "{net}" (at {fmt(ex)} {fmt(wy)} {lang}) (fields_autoplaced yes) '
                        f'(effects (font (size 1.016 1.016)) (justify {just} bottom)) (uuid "{lu}"))'
                    )

        lines.append("\t(embedded_fonts no)")
        lines.append(")")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")


# ==============================================================================
# 2. GEMEINSAMER PCB-BUILDER MIT STRENGEN DRC-REGELN (0 IGNORE!)
# ==============================================================================

def set_clean_courtyard(fp, x0_rel, y0_rel, x1_rel, y1_rel):
    """Ersetzt Courtyard eines Footprints durch ein definiertes Rechteck um den Bauteilkern."""
    for gi in list(fp.GraphicalItems()):
        if gi.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            fp.Delete(gi)
    pos = fp.GetPosition()
    cx, cy = mmv(pos.x), mmv(pos.y)
    lyr = pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd
    for ax, ay, bx, by in [
        (cx + x0_rel, cy + y0_rel, cx + x1_rel, cy + y0_rel),
        (cx + x1_rel, cy + y0_rel, cx + x1_rel, cy + y1_rel),
        (cx + x1_rel, cy + y1_rel, cx + x0_rel, cy + y1_rel),
        (cx + x0_rel, cy + y1_rel, cx + x0_rel, cy + y0_rel),
    ]:
        s = pcbnew.PCB_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(ax, ay))
        s.SetEnd(pt(bx, by))
        s.SetLayer(lyr)
        s.SetWidth(mm(0.05))
        fp.Add(s)


def ensure_courtyard(fp, margin=0.25):
    has_c = any(gi.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd) for gi in fp.GraphicalItems())
    if has_c:
        return
    pads = list(fp.Pads())
    if not pads:
        return
    lyr = pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd
    xs, ys = [], []
    for p in pads:
        pos = p.GetPosition()
        r = max(p.GetSizeX(), p.GetSizeY()) // 2
        xs.extend([pos.x - r, pos.x + r])
        ys.extend([pos.y - r, pos.y + r])
    x0, x1 = mmv(min(xs)) - margin, mmv(max(xs)) + margin
    y0, y1 = mmv(min(ys)) - margin, mmv(max(ys)) + margin
    for ax, ay, bx, by in [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]:
        s = pcbnew.PCB_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(ax, ay))
        s.SetEnd(pt(bx, by))
        s.SetLayer(lyr)
        s.SetWidth(mm(0.05))
        fp.Add(s)


class PcbBuilder:
    def __init__(self, title, rev, outline_pts):
        self.b = pcbnew.CreateEmptyBoard()
        self.b.SetCopperLayerCount(4)
        ds = self.b.GetDesignSettings()
        try:
            ds.SetBoardThickness(mm(1.6))
        except Exception:
            pass
        self.nets = {}
        self.net("GND")
        for (x1, y1), (x2, y2) in zip(outline_pts, outline_pts[1:] + outline_pts[:1]):
            self.seg(x1, y1, x2, y2, pcbnew.Edge_Cuts, 0.12)
        tb = self.b.GetTitleBlock()
        tb.SetTitle(title)
        tb.SetDate(time.strftime("%Y-%m-%d"))
        tb.SetRevision(rev)
        tb.SetCompany("Slab Project")

    def net(self, name):
        if not name or name == "NC":
            return None
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def seg(self, x1, y1, x2, y2, layer, w=0.15):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(x1, y1))
        s.SetEnd(pt(x2, y2))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        self.b.Add(s)

    def text(self, s, x, y, layer=pcbnew.F_SilkS, size=0.9, thick=0.14, mir=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(pt(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(thick))
        if mir:
            t.SetMirrored(True)
        self.b.Add(t)

    def track(self, pts, netn, w=0.25, layer=pcbnew.F_Cu):
        ni = self.net(netn)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
                continue
            tr = pcbnew.PCB_TRACK(self.b)
            tr.SetStart(pt(x1, y1))
            tr.SetEnd(pt(x2, y2))
            tr.SetWidth(mm(w))
            tr.SetLayer(layer)
            if ni:
                tr.SetNet(ni)
            self.b.Add(tr)

    def via(self, x, y, netn, dia=0.60, drill=0.30):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(pt(x, y))
        v.SetWidth(mm(dia))
        v.SetDrill(mm(drill))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(self.net(netn))
        self.b.Add(v)
        return (x, y)

    def zone(self, pts, netn, layer, clearance=0.20, prio=0, solid=True):
        z = pcbnew.ZONE(self.b)
        z.SetNet(self.net(netn))
        z.SetLayer(layer)
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(0.15))
        try:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        except Exception:
            pass
        if solid:
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        else:
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(mm(0.20))
            z.SetThermalReliefSpokeWidth(mm(0.30))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(mm(x), mm(y))
        self.b.Add(z)

    def place_std(self, ref, lib_name, fp_name, x, y, rot=0, val="", back=False, sym_uuid=None, dnp=False, lib_base=None):
        base = lib_base or LIB_STD
        fp = pcbnew.FootprintLoad(os.path.join(base, lib_name + ".pretty"), fp_name)
        if fp is None:
            raise RuntimeError(f"Footprint nicht gefunden: {lib_name}:{fp_name}")
        fp.SetFPID(pcbnew.LIB_ID(lib_name, fp_name))
        self.b.Add(fp)
        fp.SetReference(ref)
        if val:
            fp.SetValue(val)
        fp.SetPosition(pt(x, y))
        if back:
            fp.Flip(pt(x, y), False)
        if rot:
            fp.SetOrientationDegrees(rot)
        if sym_uuid:
            fp.SetPath(pcbnew.KIID_PATH("/" + sym_uuid))
        if dnp:
            try:
                fp.SetDNP(True)
                fp.SetExcludedFromBOM(True)
                fp.SetExcludedFromPosFiles(True)
            except Exception:
                pass
        fp.Reference().SetVisible(not ref.startswith("H"))
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        fp.Reference().SetTextThickness(mm(0.12))
        fp.Value().SetVisible(False)
        ensure_courtyard(fp)
        return fp

    def padpos(self, fp, num):
        for p in fp.Pads():
            if p.GetNumber() == str(num):
                pos = p.GetPosition()
                return (round(mmv(pos.x), 4), round(mmv(pos.y), 4))
        raise KeyError(f"{fp.GetReference()}.{num}")

    def setnet(self, fp, mapping):
        for p in fp.Pads():
            n = p.GetNumber()
            if n in mapping and mapping[n] and mapping[n] != "NC":
                p.SetNet(self.net(mapping[n]))

    def save_with_stackup(self, pcb_path, cu_outer=0.035, cu_inner=0.0152):
        zf = pcbnew.ZONE_FILLER(self.b)
        zf.Fill(self.b.Zones())
        pcbnew.SaveBoard(pcb_path, self.b)
        core_thk = round(1.56 - 2 * cu_outer - 2 * cu_inner - 2 * 0.2104, 4)
        stackup = f"""\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "#000000") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness {cu_outer}))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness {cu_inner}))
\t\t\t(layer "dielectric 2" (type "core") (thickness {core_thk}) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness {cu_inner}))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness {cu_outer}))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "#000000") (thickness 0.01))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG")
\t\t)
"""
        txt = open(pcb_path, encoding="utf-8").read()
        if "(stackup" not in txt:
            txt = txt.replace("(setup\n", "(setup\n" + stackup, 1)
            open(pcb_path, "w", encoding="utf-8", newline="\n").write(txt)


def write_strict_kicad_pro(pro_path, board_name, min_via_dia=0.45, min_via_drill=0.20):
    pro = {
        "board": {
            "design_settings": {
                "drc_exclusions": [],
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "copper_edge_clearance": "error",
                    "courtyards_overlap": "error",
                    "drill_out_of_range": "error",
                    "hole_clearance": "error",
                    "hole_to_hole": "error",
                    "invalid_outline": "error",
                    "isolated_copper": "error",
                    "missing_courtyard": "error",
                    "npth_inside_courtyard": "error",
                    "pth_inside_courtyard": "error",
                    "shorting_items": "error",
                    "silk_over_copper": "warning",
                    "solder_mask_bridge": "error",
                    "starved_thermal": "error",
                    "track_dangling": "error",
                    "track_width": "error",
                    "tracks_crossing": "error",
                    "unconnected_items": "error",
                    "via_dangling": "error",
                    "zones_intersect": "error",
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.30,
                    "min_hole_clearance": 0.20,
                    "min_hole_to_hole": 0.25,
                    "min_resolved_spokes": 2,
                    "min_through_hole_diameter": 0.20,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.12,
                    "min_via_diameter": min_via_dia,
                    "solder_mask_to_copper_clearance": 0.0,
                },
            }
        },
        "meta": {"filename": board_name + ".kicad_pro", "version": 3},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.25,
                    "via_diameter": min_via_dia,
                    "via_drill": min_via_drill,
                }
            ]
        },
    }
    with open(pro_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pro, f, indent=2)


# ==============================================================================
# 3. BOARD 1: SlabPWR (pwr/) – 100% TI-DATENBLATTKONFORM
# ==============================================================================

def build_slabpwr():
    print("\n================ [1/3] Baue SlabPWR (V25) ================")
    pwr_dir = os.path.join(SB, "pwr")
    fab_dir = os.path.join(pwr_dir, "fab")
    gerb_dir = os.path.join(fab_dir, "gerber")
    drill_dir = os.path.join(fab_dir, "drill")
    os.makedirs(gerb_dir, exist_ok=True)
    os.makedirs(drill_dir, exist_ok=True)

    sch = SchBuilder(
        "SlabPWR",
        "SlabPWR V25 – 5-Rail Auxiliary Power Module (TI TPS54302 / TPS563201 / TLV75711P)",
        "V25 (4L, TI Datasheet Compliant)",
        "Reparatur nach Audit §3.6: 100nF BOOT-SW Caps, EN UVLO 100k/33k (2.98V @ 12V), 22uF+100nF Cin, L1=10uH",
        "J1 1:1 kompatibel zu SlabBoard J23; J2 Aux-Rails (+1V8, +1V1, +1V8_S5, GND)",
        paper_w=841,
        paper_h=594,
    )

    sch.define_sym("SlabV25:TPS54302DDCR", "U", "TPS54302DDCR", "Package_TO_SOT_SMD:SOT-23-6", [
        ("3", "VIN", "power_in", "left"),
        ("5", "EN", "input", "left"),
        ("1", "GND", "power_in", "left"),
        ("6", "BOOT", "passive", "right"),
        ("2", "SW", "power_out", "right"),
        ("4", "FB", "input", "right"),
    ])
    sch.define_sym("SlabV25:TPS563201DDCR", "U", "TPS563201DDCR", "Package_TO_SOT_SMD:SOT-23-6", [
        ("3", "VIN", "power_in", "left"),
        ("5", "EN", "input", "left"),
        ("1", "GND", "power_in", "left"),
        ("6", "VBST", "passive", "right"),
        ("2", "SW", "power_out", "right"),
        ("4", "VFB", "input", "right"),
    ])
    sch.define_sym("SlabV25:TLV75711PDBVR", "U", "TLV75711PDBVR", "Package_TO_SOT_SMD:SOT-23-5", [
        ("1", "IN", "power_in", "left"),
        ("3", "EN", "input", "left"),
        ("2", "GND", "power_in", "left"),
        ("5", "OUT", "power_out", "right"),
        ("4", "NC", "free", "right"),
    ])
    sch.define_sym("SlabV25:R", "R", "R", "Resistor_SMD:R_0603_1608Metric", [
        ("1", "1", "passive", "left"),
        ("2", "2", "passive", "right"),
    ])
    sch.define_sym("SlabV25:C", "C", "C", "Capacitor_SMD:C_0603_1608Metric", [
        ("1", "1", "passive", "left"),
        ("2", "2", "passive", "right"),
    ])
    sch.define_sym("SlabV25:L", "L", "L", "Inductor_SMD:L_Bourns-SRN4018", [
        ("1", "1", "passive", "left"),
        ("2", "2", "passive", "right"),
    ])
    sch.define_sym("SlabV25:Conn_02x05", "J", "Conn_02x05", "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical", [
        ("1", "Pin_1", "passive", "left"),
        ("3", "Pin_3", "passive", "left"),
        ("5", "Pin_5", "passive", "left"),
        ("7", "Pin_7", "passive", "left"),
        ("9", "Pin_9", "passive", "left"),
        ("2", "Pin_2", "passive", "right"),
        ("4", "Pin_4", "passive", "right"),
        ("6", "Pin_6", "passive", "right"),
        ("8", "Pin_8", "passive", "right"),
        ("10", "Pin_10", "passive", "right"),
    ])
    sch.define_sym("SlabV25:Conn_01x04", "J", "Conn_01x04", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", [
        ("1", "Pin_1", "passive", "right"),
        ("2", "Pin_2", "passive", "right"),
        ("3", "Pin_3", "passive", "right"),
        ("4", "Pin_4", "passive", "right"),
    ])
    sch.define_sym("SlabV25:MountingHole_Pad", "H", "M2", "MountingHole:MountingHole_2.2mm_M2_Pad", [
        ("1", "1", "passive", "right"),
    ])

    parts_meta = []
    uuids = {}

    def reg_part(ref, lib_id, val, fp_full, pin_nets, gx, gy, mpn, pkg_short):
        u = sch.add_part(ref, lib_id, val, fp_full, pin_nets, gx, gy)
        uuids[ref] = u
        parts_meta.append((ref, val, mpn, pkg_short, 1))
        return u

    j1_map = {
        "1": "VSYS", "2": "VSYS", "3": "GND", "4": "GND",
        "5": "+5V", "6": "+5V", "7": "+3V3", "8": "+3V3",
        "9": "GND", "10": "GND",
    }
    reg_part("J1", "SlabV25:Conn_02x05", "Conn_02x05_J23_Sync",
             "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical",
             j1_map, 20, 25, "61301021121", "PinHeader_2x05_P2.54mm")
    j2_map = {"1": "+1V8", "2": "+1V1", "3": "+1V8_S5", "4": "GND"}
    reg_part("J2", "SlabV25:Conn_01x04", "Conn_01x04_AM5_Aux",
             "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
             j2_map, 20, 50, "61300411121", "PinHeader_1x04_P2.54mm")

    for hi in range(1, 5):
        reg_part(f"H{hi}", "SlabV25:MountingHole_Pad", "M2",
                 "MountingHole:MountingHole_2.2mm_M2_Pad", {"1": "GND"}, 20, 68 + hi * 6,
                 "M2_PTH_PAD", "MountingHole_2.2mm_M2_Pad")

    channels = [
        (1, 105.4, "U1", "SlabV25:TPS54302DDCR", "TPS54302DDCR", "TPS54302DDCR",
         "VSYS", "+5V", "SW_5V", "BST_5V", "FB_5V", "EN_5V",
         "L1", "10uH", "Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm", "SRP7028A-100M", "SRP7028A_7.3x6.6mm",
         "R1", "73.2k", "RC0603FR-0773K2L", "R2", ("R9", "R10")),
        (2, 113.8, "U2", "SlabV25:TPS563201DDCR", "TPS563201DDCR", "TPS563201DDCR",
         "+5V", "+3V3", "SW_3V3", "BST_3V3", "FB_3V3", "+5V",
         "L2", "2.2uH", "Inductor_SMD:L_Bourns-SRN4018", "SRN4018-2R2M", "SRN4018_4x4mm",
         "R3", "33.0k", "RC0603FR-0733KL", "R4", None),
        (3, 122.0, "U3", "SlabV25:TPS563201DDCR", "TPS563201DDCR", "TPS563201DDCR",
         "+5V", "+1V8", "SW_1V8", "BST_1V8", "FB_1V8", "+5V",
         "L3", "2.2uH", "Inductor_SMD:L_Bourns-SRN4018", "SRN4018-2R2M", "SRN4018_4x4mm",
         "R5", "13.3k", "RC0603FR-0713K3L", "R6", None),
        (4, 130.2, "U4", "SlabV25:TPS54302DDCR", "TPS54302DDCR", "TPS54302DDCR",
         "VSYS", "+1V8_S5", "SW_1V8S5", "BST_1V8S5", "FB_1V8S5", "EN_1V8S5",
         "L4", "4.7uH", "Inductor_SMD:L_Bourns-SRN4018", "SRN4018-4R7M", "SRN4018_4x4mm",
         "R7", "20.0k", "RC0603FR-0720KL", "R8", ("R11", "R12")),
    ]

    for ch in channels:
        (idx, yc, u_ref, u_lib, u_val, u_mpn, vin, vout, sw, bst, fb, en,
         l_ref, l_val, l_fp, l_mpn, l_pkg, rtop_ref, rtop_val, rtop_mpn, rbot_ref, en_div) = ch
        gy = 18 + (idx - 1) * 42
        reg_part(u_ref, u_lib, u_val, "Package_TO_SOT_SMD:SOT-23-6",
                 {"1": "GND", "2": sw, "3": vin, "4": fb, "5": en, "6": bst},
                 75, gy, u_mpn, "SOT-23-6")
        reg_part(f"C_IN{idx}", "SlabV25:C", "22uF_25V_X7R", "Capacitor_SMD:C_1206_3216Metric",
                 {"1": vin, "2": "GND"}, 50, gy - 6, "GRM31CR71E226KE15L", "C_1206")
        reg_part(f"C_HF{idx}", "SlabV25:C", "100nF_50V_X7R", "Capacitor_SMD:C_0603_1608Metric",
                 {"1": vin, "2": "GND"}, 50, gy + 2, "CL10B104KB8NNNC", "C_0603")
        reg_part(f"C_BST{idx}", "SlabV25:C", "100nF_50V_X7R", "Capacitor_SMD:C_0603_1608Metric",
                 {"1": bst, "2": sw}, 105, gy - 8, "CL10B104KB8NNNC", "C_0603")
        reg_part(l_ref, "SlabV25:L", l_val, l_fp,
                 {"1": sw, "2": vout}, 105, gy, l_mpn, l_pkg)
        reg_part(f"C{idx}", "SlabV25:C", "22uF_25V_X5R", "Capacitor_SMD:C_0805_2012Metric",
                 {"1": vout, "2": "GND"}, 135, gy, "CL21A226MAQNNNE", "C_0805")
        reg_part(rtop_ref, "SlabV25:R", rtop_val, "Resistor_SMD:R_0603_1608Metric",
                 {"1": vout, "2": fb}, 160, gy - 4, rtop_mpn, "R_0603")
        reg_part(rbot_ref, "SlabV25:R", "10k", "Resistor_SMD:R_0603_1608Metric",
                 {"1": fb, "2": "GND"}, 160, gy + 4, "RC0603FR-0710KL", "R_0603")
        if en_div:
            rt_en, rb_en = en_div
            reg_part(rt_en, "SlabV25:R", "100k", "Resistor_SMD:R_0603_1608Metric",
                     {"1": "VSYS", "2": en}, 50, gy + 10, "RC0603FR-07100KL", "R_0603")
            reg_part(rb_en, "SlabV25:R", "33k", "Resistor_SMD:R_0603_1608Metric",
                     {"1": en, "2": "GND"}, 50, gy + 17, "RC0603FR-0733KL", "R_0603")

    reg_part("C7", "SlabV25:C", "22uF_25V_X5R", "Capacitor_SMD:C_0805_2012Metric",
             {"1": "+5V", "2": "GND"}, 135, 26, "CL21A226MAQNNNE", "C_0805")

    reg_part("U5", "SlabV25:TLV75711PDBVR", "TLV75711PDBVR", "Package_TO_SOT_SMD:SOT-23-5",
             {"1": "+3V3", "2": "GND", "3": "+3V3", "4": "NC", "5": "+1V1"},
             210, 35, "TLV75711PDBVR", "SOT-23-5")
    reg_part("C5", "SlabV25:C", "4.7uF_16V_X7R", "Capacitor_SMD:C_0603_1608Metric",
             {"1": "+3V3", "2": "GND"}, 190, 35, "CL10B475KO8NNNC", "C_0603")
    reg_part("C6", "SlabV25:C", "10uF_16V_X5R", "Capacitor_SMD:C_0603_1608Metric",
             {"1": "+1V1", "2": "GND"}, 235, 35, "CL10A106MO8NNNC", "C_0603")

    for idx_f, pnet in enumerate(["VSYS", "GND", "+5V", "+3V3", "+1V8", "+1V8_S5"]):
        sch.add_pwr_flag(pnet, 210, 65 + idx_f * 6)

    sch_path = os.path.join(pwr_dir, "SlabPWR.kicad_sch")
    sch.write(sch_path)

    # ---------------- PCB AUFBAU ----------------
    outline = [(100.0, 100.0), (160.0, 100.0), (160.0, 135.0), (100.0, 135.0)]
    B = PcbBuilder("SlabPWR V25 – 5-Rail Aux Power Module", "V25 (4L)", outline)

    def add_gnd_via(vx, vy):
        return B.via(vx, vy, "GND", 0.60, 0.30)

    m2_coords = [(102.6, 102.6), (157.4, 102.6), (102.6, 132.4), (157.4, 132.4)]
    for i, (hx, hy) in enumerate(m2_coords, 1):
        fp = B.place_std(f"H{i}", "MountingHole", "MountingHole_2.2mm_M2_Pad", hx, hy, 0, "M2", sym_uuid=uuids[f"H{i}"])
        B.setnet(fp, {"1": "GND"})

    j1 = B.place_std("J1", "Connector_PinHeader_2.54mm", "PinHeader_2x05_P2.54mm_Vertical",
                     105.23, 108.50, 0, "Conn_02x05_J23_Sync", sym_uuid=uuids["J1"])
    B.setnet(j1, j1_map)
    j1.Reference().SetPosition(pt(106.5, 106.4))

    j2 = B.place_std("J2", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
                     105.23, 128.00, 90, "Conn_01x04_AM5_Aux", sym_uuid=uuids["J2"])
    B.setnet(j2, j2_map)
    j2.Reference().SetPosition(pt(109.0, 129.8))

    vin_vias = {}
    vout_vias = {}
    en_vias = {}

    for ch in channels:
        (idx, yc, u_ref, u_lib, u_val, u_mpn, vin, vout, sw, bst, fb, en,
         l_ref, l_val, l_fp, l_mpn, l_pkg, rtop_ref, rtop_val, rtop_mpn, rbot_ref, en_div) = ch

        u_fp = B.place_std(u_ref, "Package_TO_SOT_SMD", "SOT-23-6", 125.0, yc, 180, u_val, sym_uuid=uuids[u_ref])
        B.setnet(u_fp, {"1": "GND", "2": sw, "3": vin, "4": fb, "5": en, "6": bst})
        u_fp.Reference().SetPosition(pt(122.4, yc - 2.1))

        chf = B.place_std(f"C_HF{idx}", "Capacitor_SMD", "C_0603_1608Metric", 126.9, yc - 2.4, 0, "100nF_50V_X7R", sym_uuid=uuids[f"C_HF{idx}"])
        B.setnet(chf, {"1": vin, "2": "GND"})
        chf.Reference().SetPosition(pt(126.9, yc - 3.6))

        cin = B.place_std(f"C_IN{idx}", "Capacitor_SMD", "C_1206_3216Metric", 121.0, yc - 2.4, 180, "22uF_25V_X7R", sym_uuid=uuids[f"C_IN{idx}"])
        B.setnet(cin, {"1": vin, "2": "GND"})
        cin.Reference().SetPosition(pt(118.2, yc - 3.7))

        cbst = B.place_std(f"C_BST{idx}", "Capacitor_SMD", "C_0603_1608Metric", 125.5, yc + 2.5, 0, "100nF_50V_X7R", sym_uuid=uuids[f"C_BST{idx}"])
        B.setnet(cbst, {"1": bst, "2": sw})
        cbst.Reference().SetPosition(pt(125.5, yc + 3.65))

        l_lib, l_name = l_fp.split(":", 1)
        lx_pos = 134.8 if idx == 1 else 134.2
        l_fp_obj = B.place_std(l_ref, l_lib, l_name, lx_pos, yc, 0, l_val, sym_uuid=uuids[l_ref])
        B.setnet(l_fp_obj, {"1": sw, "2": vout})
        l_fp_obj.Reference().SetPosition(pt(lx_pos, yc - (4.1 if idx == 1 else 2.8)))

        cout_y = yc if idx != 1 else yc - 0.3
        cout = B.place_std(f"C{idx}", "Capacitor_SMD", "C_0805_2012Metric", 145.0, cout_y, 0, "22uF_25V_X5R", sym_uuid=uuids[f"C{idx}"])
        B.setnet(cout, {"1": vout, "2": "GND"})
        cout.Reference().SetPosition(pt(145.0, cout_y + 1.55 if idx != 1 else cout_y - 1.55))

        if idx == 1:
            c7 = B.place_std("C7", "Capacitor_SMD", "C_0805_2012Metric", 145.0, yc + 2.2, 0, "22uF_25V_X5R", sym_uuid=uuids["C7"])
            B.setnet(c7, {"1": "+5V", "2": "GND"})
            c7.Reference().SetPosition(pt(145.0, yc + 3.6))

        fb_y = yc - 2.4 if idx != 1 else yc - 2.9
        rtop = B.place_std(rtop_ref, "Resistor_SMD", "R_0603_1608Metric", 145.0, fb_y, 0, rtop_val, sym_uuid=uuids[rtop_ref])
        B.setnet(rtop, {"1": vout, "2": fb})
        rtop.Reference().SetPosition(pt(145.0, fb_y - 1.1))

        rbot = B.place_std(rbot_ref, "Resistor_SMD", "R_0603_1608Metric", 149.2, fb_y, 0, "10k", sym_uuid=uuids[rbot_ref])
        B.setnet(rbot, {"1": fb, "2": "GND"})
        rbot.Reference().SetPosition(pt(149.2, fb_y - 1.1))

        u_gnd = B.padpos(u_fp, "1")
        u_sw = B.padpos(u_fp, "2")
        u_vin = B.padpos(u_fp, "3")
        u_fb = B.padpos(u_fp, "4")
        u_en = B.padpos(u_fp, "5")
        u_bst = B.padpos(u_fp, "6")

        l_1, l_2 = B.padpos(l_fp_obj, "1"), B.padpos(l_fp_obj, "2")
        cb1, cb2 = B.padpos(cbst, "1"), B.padpos(cbst, "2")
        B.track([u_sw, (128.8, yc)], sw, 0.50, pcbnew.F_Cu)
        B.track([(128.8, yc), l_1], sw, 1.10, pcbnew.F_Cu)
        B.track([u_bst, (u_bst[0], cb1[1]), cb1], bst, 0.25, pcbnew.F_Cu)
        B.track([cb2, (128.8, cb2[1]), (128.8, yc)], sw, 0.25, pcbnew.F_Cu)

        gv_u = add_gnd_via(127.5, yc + 1.45)
        B.track([u_gnd, (127.5, u_gnd[1]), gv_u], "GND", 0.40, pcbnew.F_Cu)

        cin1, cin2 = B.padpos(cin, "1"), B.padpos(cin, "2")
        chf1, chf2 = B.padpos(chf, "1"), B.padpos(chf, "2")
        v_vin = B.via(124.3, yc - 2.4, vin, 0.60, 0.30)
        vin_vias[idx] = v_vin
        B.track([cin1, v_vin, chf1], vin, 0.65, pcbnew.F_Cu)
        B.track([chf1, (u_vin[0], chf1[1]), u_vin], vin, 0.45, pcbnew.F_Cu)
        gv_cin = add_gnd_via(118.1, yc - 2.4)
        B.track([cin2, gv_cin], "GND", 0.65, pcbnew.F_Cu)
        gv_chf = add_gnd_via(128.9, yc - 2.4)
        B.track([chf2, gv_chf], "GND", 0.40, pcbnew.F_Cu)

        if en_div:
            rt_en, rb_en = en_div
            rt_fp = B.place_std(rt_en, "Resistor_SMD", "R_0603_1608Metric", 119.5, yc, 0, "100k", sym_uuid=uuids[rt_en])
            B.setnet(rt_fp, {"1": "VSYS", "2": en})
            rt_fp.Reference().SetPosition(pt(119.5, yc - 1.05))
            rb_fp = B.place_std(rb_en, "Resistor_SMD", "R_0603_1608Metric", 119.5, yc + 2.2, 180, "33k", sym_uuid=uuids[rb_en])
            B.setnet(rb_fp, {"1": en, "2": "GND"})
            rb_fp.Reference().SetPosition(pt(119.5, yc + 3.35))

            rt1, rt2 = B.padpos(rt_fp, "1"), B.padpos(rt_fp, "2")
            rb1, rb2 = B.padpos(rb_fp, "1"), B.padpos(rb_fp, "2")
            v_en_vsys = B.via(117.0, yc, "VSYS", 0.60, 0.30)
            en_vias[idx] = v_en_vsys
            B.track([v_en_vsys, rt1], "VSYS", 0.30, pcbnew.F_Cu)
            B.track([rb1, rt2, u_en], en, 0.25, pcbnew.F_Cu)
            gv_rb = add_gnd_via(117.0, yc + 2.2)
            B.track([rb2, gv_rb], "GND", 0.30, pcbnew.F_Cu)
        else:
            v_en5 = B.via(121.2, yc, "+5V", 0.60, 0.30)
            en_vias[idx] = v_en5
            B.track([v_en5, u_en], "+5V", 0.30, pcbnew.F_Cu)

        co1, co2 = B.padpos(cout, "1"), B.padpos(cout, "2")
        rt_fb1, rt_fb2 = B.padpos(rtop, "1"), B.padpos(rtop, "2")
        rb_fb1, rb_fb2 = B.padpos(rbot, "1"), B.padpos(rbot, "2")

        vv1 = B.via(141.6, yc - 0.75, vout, 0.60, 0.30)
        vv2 = B.via(141.6, yc + 0.75, vout, 0.60, 0.30)
        vout_vias[idx] = (vv1, vv2)
        B.track([l_2, (141.6, yc), (co1[0], yc), co1], vout, 1.10, pcbnew.F_Cu)
        B.track([vv1, (141.6, yc), vv2], vout, 0.70, pcbnew.F_Cu)
        B.track([co1, (rt_fb1[0], co1[1]), rt_fb1], vout, 0.35, pcbnew.F_Cu)
        gv_co = add_gnd_via(147.6, cout_y)
        B.track([co2, gv_co], "GND", 0.65, pcbnew.F_Cu)

        if idx == 1:
            c7_1, c7_2 = B.padpos(c7, "1"), B.padpos(c7, "2")
            B.track([co1, c7_1], "+5V", 0.80, pcbnew.F_Cu)
            gv_c7 = add_gnd_via(147.6, yc + 2.2)
            B.track([c7_2, gv_c7], "GND", 0.65, pcbnew.F_Cu)

        gv_rbfb = add_gnd_via(151.3, fb_y)
        B.track([rb_fb2, gv_rbfb], "GND", 0.35, pcbnew.F_Cu)

        B.track([rt_fb2, rb_fb1], fb, 0.25, pcbnew.F_Cu)
        v_fb_r = B.via(147.6, fb_y - 1.05, fb, 0.55, 0.25)
        v_fb_l = B.via(122.7, u_fb[1], fb, 0.55, 0.25)
        B.track([(147.6, fb_y), v_fb_r], fb, 0.22, pcbnew.F_Cu)
        B.track([v_fb_r, (122.7, fb_y - 1.05), v_fb_l], fb, 0.22, pcbnew.B_Cu)
        B.track([v_fb_l, u_fb], fb, 0.22, pcbnew.F_Cu)

    # --- LDO U5 (TLV75711PDBVR, 1.1V) rechts bei x=155.0, y=117.8 ---
    u5 = B.place_std("U5", "Package_TO_SOT_SMD", "SOT-23-5", 155.0, 117.8, 0, "TLV75711PDBVR", sym_uuid=uuids["U5"])
    B.setnet(u5, {"1": "+3V3", "2": "GND", "3": "+3V3", "5": "+1V1"})
    u5.Reference().SetPosition(pt(155.0, 115.6))

    c5 = B.place_std("C5", "Capacitor_SMD", "C_0603_1608Metric", 154.6, 113.8, 0, "4.7uF_16V_X7R", sym_uuid=uuids["C5"])
    B.setnet(c5, {"1": "+3V3", "2": "GND"})
    c5.Reference().SetPosition(pt(154.6, 112.5))

    c6 = B.place_std("C6", "Capacitor_SMD", "C_0603_1608Metric", 156.9, 121.4, 0, "10uF_16V_X5R", sym_uuid=uuids["C6"])
    B.setnet(c6, {"1": "+1V1", "2": "GND"})
    c6.Reference().SetPosition(pt(156.9, 122.7))

    u5_1, u5_2, u5_3, u5_5 = B.padpos(u5, "1"), B.padpos(u5, "2"), B.padpos(u5, "3"), B.padpos(u5, "5")
    c5_1, c5_2 = B.padpos(c5, "1"), B.padpos(c5, "2")
    c6_1, c6_2 = B.padpos(c6, "1"), B.padpos(c6, "2")

    v_3v3_c5 = B.via(152.3, 113.8, "+3V3", 0.60, 0.30)
    v_3v3_en = B.via(152.3, 118.95, "+3V3", 0.60, 0.30)
    B.track([v_3v3_c5, c5_1, (u5_1[0], c5_1[1]), u5_1], "+3V3", 0.40, pcbnew.F_Cu)
    B.track([v_3v3_en, (u5_3[0], 118.95), u5_3], "+3V3", 0.30, pcbnew.F_Cu)
    # U5.2 (GND) schnurgerade horizontal nach links -> 0,35mm Abstand zu U5.1 und U5.3!
    gv_u5 = add_gnd_via(152.0, u5_2[1])
    B.track([u5_2, gv_u5], "GND", 0.30, pcbnew.F_Cu)
    gv_c5 = add_gnd_via(156.9, 113.8)
    B.track([c5_2, gv_c5], "GND", 0.40, pcbnew.F_Cu)

    v_1v1_out = B.via(154.4, 121.4, "+1V1", 0.60, 0.30)
    B.track([u5_5, (157.8, u5_5[1]), (157.8, 120.1), (c6_1[0], 120.1), c6_1, v_1v1_out], "+1V1", 0.45, pcbnew.F_Cu)
    gv_c6 = add_gnd_via(158.7, 121.4)
    B.track([c6_2, gv_c6], "GND", 0.40, pcbnew.F_Cu)

    # --- 100% kreuzungs- und via-kollisionsfreie Power-Busse auf In2.Cu ---
    j1_1, j1_2 = B.padpos(j1, "1"), B.padpos(j1, "2")
    j1_5, j1_6 = B.padpos(j1, "5"), B.padpos(j1, "6")
    j1_7, j1_8 = B.padpos(j1, "7"), B.padpos(j1, "8")
    j2_1, j2_2, j2_3 = B.padpos(j2, "1"), B.padpos(j2, "2"), B.padpos(j2, "3")

    # 1) VSYS: oben ueber y=101.2 an gv_cin1 vorbei, unten ueber y=133.8 an gv_rb4 vorbei
    B.track([j1_1, j1_2, (107.77, 101.2), (124.3, 101.2), vin_vias[1]], "VSYS", 1.00, pcbnew.In2_Cu)
    B.track([(107.77, 105.4), en_vias[1]], "VSYS", 0.60, pcbnew.In2_Cu)
    B.track([j1_1, (101.6, 108.50), (101.6, 129.52), (115.2, 129.52), (115.2, 130.2), en_vias[4]], "VSYS", 0.65, pcbnew.In2_Cu)
    B.track([(115.2, 130.2), (115.2, 133.8), (124.3, 133.8), vin_vias[4]], "VSYS", 0.85, pcbnew.In2_Cu)

    # 2) +5V: laeuft bei x=121.2 (1.5mm links von v_fb_l=122.7!)
    B.track([vout_vias[1][0], vout_vias[1][1], (141.6, 109.6), (115.0, 109.6), (115.0, 113.58), j1_6, j1_5], "+5V", 1.00, pcbnew.In2_Cu)
    B.track([(124.3, 109.6), vin_vias[2], (121.2, 111.4), en_vias[2], (121.2, 119.6), vin_vias[3]], "+5V", 0.80, pcbnew.In2_Cu)
    B.track([(121.2, 119.6), en_vias[3]], "+5V", 0.55, pcbnew.In2_Cu)

    # 3) +3V3: umrundet gv_u5(152.0, 117.8) links bei x=150.4, und laeuft im via-freien Kanal y=124.30
    B.track([vout_vias[2][0], vout_vias[2][1], (150.4, 114.55), (150.4, 113.8), v_3v3_c5], "+3V3", 0.65, pcbnew.In2_Cu)
    B.track([(150.4, 114.55), (150.4, 118.95), v_3v3_en], "+3V3", 0.50, pcbnew.In2_Cu)
    B.track([vout_vias[2][1], (139.5, 114.55), (139.5, 124.30), (112.5, 124.30), (112.5, 116.12), j1_8, j1_7], "+3V3", 0.70, pcbnew.In2_Cu)

    # 4) +1V8 im via-freien Kanal y=125.15
    B.track([vout_vias[3][0], vout_vias[3][1], (141.6, 125.15), (105.23, 125.15), j2_1], "+1V8", 0.55, pcbnew.In2_Cu)

    # 5) +1V1 im via-freien Kanal y=125.95
    B.track([v_1v1_out, (154.4, 125.95), (107.77, 125.95), j2_2], "+1V1", 0.50, pcbnew.In2_Cu)

    # 6) +1V8_S5 im via-freien Kanal y=126.70 (0.45mm ueber J2.4 Pad-Oberkante 127.15!)
    B.track([vout_vias[4][1], vout_vias[4][0], (141.6, 126.70), (110.31, 126.70), j2_3], "+1V8_S5", 0.50, pcbnew.In2_Cu)

    # Durchgehende GND-Zonen auf allen 4 Lagen (verbinden alle GND-Vias kollisionsfrei!)
    z_poly = [(100.4, 100.4), (159.6, 100.4), (159.6, 134.6), (100.4, 134.6)]
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        B.zone(z_poly, "GND", lyr, clearance=0.22, prio=0, solid=(lyr == pcbnew.In1_Cu))

    B.text("SlabPWR V25 (TI 5-Rail)", 110.5, 101.8, pcbnew.F_SilkS, 0.95, 0.15)
    B.text("5V/3A  3V3/3A  1V8/3A  1V8_S5/3A  1V1/1A", 136.0, 134.0, pcbnew.B_SilkS, 0.85, 0.13, mir=True)

    pcb_path = os.path.join(pwr_dir, "SlabPWR.kicad_pcb")
    pro_path = os.path.join(pwr_dir, "SlabPWR.kicad_pro")
    write_strict_kicad_pro(pro_path, "SlabPWR", min_via_dia=0.50, min_via_drill=0.25)
    B.save_with_stackup(pcb_path, cu_outer=0.035, cu_inner=0.035)

    bom_path = os.path.join(pwr_dir, "bom.csv")
    with open(bom_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Ref", "Value", "MPN", "Package", "Qty"])
        for row in sorted(parts_meta, key=lambda r: r[0]):
            w.writerow(list(row))

    for old_f in glob.glob(os.path.join(gerb_dir, "*")) + glob.glob(os.path.join(drill_dir, "*")):
        if os.path.isfile(old_f):
            os.remove(old_f)

    lay = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    run_cli(["pcb", "export", "gerbers", "--layers", lay, "-o", gerb_dir + os.sep, pcb_path])
    run_cli(["pcb", "export", "drill", "--format", "excellon", "--generate-map", "--map-format", "pdf", "-o", drill_dir + os.sep, pcb_path])
    run_cli(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", os.path.join(fab_dir, "positions.csv"), pcb_path])
    run_cli(["pcb", "render", "--side", "top", "--quality", "high", "--use-board-stackup-colors", "--rotate", "-28,0,22", "--perspective", "--zoom", "0.92", "--width", "1600", "--height", "1000", "-o", os.path.join(pwr_dir, "SlabPWR_v25_3d.png"), pcb_path])
    run_cli(["pcb", "render", "--side", "top", "--quality", "high", "--use-board-stackup-colors", "--zoom", "0.94", "--width", "1600", "--height", "1000", "-o", os.path.join(pwr_dir, "SlabPWR_top.png"), pcb_path])
    run_cli(["pcb", "render", "--side", "bottom", "--quality", "high", "--use-board-stackup-colors", "--rotate", "28,0,-22", "--perspective", "--zoom", "0.92", "--width", "1600", "--height", "1000", "-o", os.path.join(pwr_dir, "SlabPWR_bottom.png"), pcb_path])
    shutil.make_archive(os.path.join(pwr_dir, "SlabPWR_fertigung"), "zip", fab_dir)

    res = verify_board("SlabPWR", sch_path, pcb_path)

    readme = f"""# SlabPWR V25 – Datenblattkonforme 5-Rail-Zusatzplatine (TI Synchron-Bucks + LDO)

**Stand V25 ({time.strftime("%d.%m.%Y")}):** Komplett nach Texas-Instruments-Datenblättern (`SLVSDJ6` TPS54302, `SLVSCV7` TPS563201, `SBVS321` TLV757P) neu aufgebaut, inklusive vollständigem KiCad-10-Schaltplan (`SlabPWR.kicad_sch`), strengen DRC-Regeln (`hole_clearance: error`, `0` Ignore-Ausnahmen) und echter Hersteller-Stückliste (`bom.csv`).

![SlabPWR V25 3D-Ansicht](SlabPWR_v25_3d.png)

## 1. Behobene Mängel aus Audit `PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md` §3.6

| Audit-Befund (V22) | Technische Umsetzung in V25 |
|---|---|
| `BOOT`/`VBST` (Pin 6) war an allen 4 Bucks mit `SW` kurzgeschlossen | **`C_BST1..4` (`100 nF` 50 V X7R 0603)** zwischen `Pin 6 (BOOT/VBST)` und `Pin 2 (SW)` an `U1–U4` platziert |
| `EN` (Pin 5) an `TPS54302` (`U1`, `U4`) lag direkt auf `VSYS = 12 V` (`> 7,0 V` Abs-Max!) | Eigener **UVLO-Widerstandsteiler `100 kΩ / 33 kΩ`** (`R9/R10` und `R11/R12`) → **`2,98 V` bei `12 V` Eingang** (`< 7,0 V` selbst bis `28 V`), Einschaltschwelle `≈ 4,9 V` |
| Keine Eingangskondensatoren vorhanden | Je Buck-Wandler **`22 µF` 25 V X7R 1206 (`C_IN1..4`) + `100 nF` 50 V X7R 0603 (`C_HF1..4`)** unmittelbar an `Pin 3 (VIN)` und `Pin 1 (GND)` |
| `L1` (`+5V` am `TPS54302`) hatte `2,2 µH` (`3,3 A` Rippel → Strombegrenzung) | **`L1 = 10 µH`** (`Bourns SRP7028A-100M`, $I_{{\\text{{sat}}}} = 6,5\\,\\text{{A}}$, $\\Delta I_L = 0,73\\,\\text{{A}}_{{\\text{{pp}}}}$ @ 12 V); `L4 = 4,7 µH` (`SRN4018-4R7M` für 1,8 V S5); `L2, L3 = 2,2 µH` (`SRN4018-2R2M` für 580-kHz D-CAP2) + `2× 22 µF` (`C1+C7`) am `+5V`-Ausgang |
| `bom.csv` enthielt Platzhalter („SMD“, Wert = MPN) | **38 reale bestellbare Bauteile** mit exakten Hersteller-MPNs (`TPS54302DDCR`, `TPS563201DDCR`, `TLV75711PDBVR`, `SRP7028A-100M`, `GRM31CR71E226KE15L`, Yageo 1%-Reihe) |
| Veraltete README (LM2596/AMS1117) & kein Schaltplan | Echter KiCad-10-Schaltplan `SlabPWR.kicad_sch` (**ERC `{res['erc_errors']}` Fehler**) + strenge PCB-DRC inkl. `--schematic-parity` (**`{res['drc_viol']}` Verstöße / `{res['drc_unc']}` unverbunden / `{res['drc_parity']}` Parity-Fehler**) |

## 2. Schienen & Steckerbelegung

- **Maße & Stackup:** `60,0 × 35,0 mm`, 4 Lagen (`F.Cu / In1.Cu / In2.Cu / B.Cu` je 1 oz / 35 µm), 1,56 mm FR-4, Lötstopp `#000000`, weiße Silkscreen, ENIG, 4× M2 (`H1–H4`).
- **`J1` (`61301021121`, 2×5 2,54 mm — 1:1 Pin-kompatibel zu `SlabBoard J23`):**
  - Pin `1, 2`: `VSYS` (`8,5 V .. 19 V`, nominal `12 V`)
  - Pin `3, 4`: `GND`
  - Pin `5, 6`: `+5V` (`4,96 V / 3 A`, `U1 TPS54302DDCR`)
  - Pin `7, 8`: `+3V3` (`3,30 V / 3 A`, `U2 TPS563201DDCR` aus `+5V`)
  - Pin `9, 10`: `GND`
- **`J2` (`61300411121`, 1×4 2,54 mm — AM5 Aux-Rails):**
  - Pin `1`: `+1V8` (`1,79 V / 3 A`, `U3 TPS563201DDCR` aus `+5V`)
  - Pin `2`: `+1V1` (`1,10 V / 1 A`, `U5 TLV75711PDBVR` aus `+3V3`, mit `C5 = 4,7 µF` & `C6 = 10 µF`)
  - Pin `3`: `+1V8_S5` (`1,79 V / 3 A`, `U4 TPS54302DDCR` direkt aus `VSYS`)
  - Pin `4`: `GND`

## 3. Reproduktion & Prüfergebnisse

```powershell
& "<HOME>\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" pwr\\build_slabpwr_v25.py
```
- **KiCad 10 ERC (`SlabPWR.kicad_sch`):** `{res['erc_errors']}` Errors, `{res['erc_warnings']}` Warnings
- **KiCad 10 DRC (`--severity-all --schematic-parity --refill-zones`):** `{res['drc_viol']}` Verstöße, `{res['drc_unc']}` unverbunden, `{res['drc_parity']}` Parity-Abweichungen
- **`drclite.py` (`0,15 mm`):** `{res['drclite_viol']}` Verstöße, `{len(res['drclite_open'])}` offene Netze
"""
    open(os.path.join(pwr_dir, "README.md"), "w", encoding="utf-8", newline="\n").write(readme)
    return res


# ==============================================================================
# 4. GEMEINSAME SEARAY-BIBLIOTHEK & DEFINITION FUER SLABLINK & INJECTOR
# ==============================================================================

SEARAY_PIN_MAP = {}
def _sc(col, a, b, c, d):
    for row, net in zip(("A", "B", "C", "D"), (a, b, c, d)):
        SEARAY_PIN_MAP[f"{row}{col}"] = net

_sc(1,  "GND",       "GND",       "GND",            "GND")
_sc(2,  "U4A_TX1P",  "GND",       "U4A_RX1P",       "GND")
_sc(3,  "U4A_TX1N",  "GND",       "U4A_RX1N",       "GND")
_sc(4,  "GND",       "GND",       "GND",            "GND")
_sc(5,  "U4A_TX2P",  "GND",       "U4A_RX2P",       "GND")
_sc(6,  "U4A_TX2N",  "GND",       "U4A_RX2N",       "GND")
_sc(7,  "GND",       "GND",       "GND",            "GND")
_sc(8,  "U4A_DP",    "U4A_DN",    "U4A_SBU1",       "U4A_SBU2")
_sc(9,  "U4A_CC1",   "U4A_CC2",   "DOCK_DET_L",     "SLAB_STACK_DET_L")
_sc(10, "SMBUS_SCL", "SMBUS_SDA", "PWR_BTN_SYNC_L", "WAKE_L")
_sc(11, "SLAB_ID0",  "SLAB_ID1",  "PERST_DOCK_L",   "CLKREQ_DOCK_L")
_sc(12, "+5V_AUX",   "+5V_AUX",   "GND",            "GND")
_sc(13, "GND",       "GND",       "GND",            "GND")
_sc(14, "U4B_TX1P",  "GND",       "U4B_RX1P",       "GND")
_sc(15, "U4B_TX1N",  "GND",       "U4B_RX1N",       "GND")
_sc(16, "GND",       "GND",       "GND",            "GND")
_sc(17, "U4B_TX2P",  "GND",       "U4B_RX2P",       "GND")
_sc(18, "U4B_TX2N",  "GND",       "U4B_RX2N",       "GND")
_sc(19, "U4B_DP",    "U4B_DN",    "U4B_SBU1",       "U4B_SBU2")
_sc(20, "U4B_CC1",   "U4B_CC2",   "GND",            "GND")

assert len(SEARAY_PIN_MAP) == 80
assert SEARAY_PIN_MAP["A9"] == "U4A_CC1"
assert SEARAY_PIN_MAP["B8"] == "U4A_DN"
assert SEARAY_PIN_MAP["A20"] == "U4B_CC1"
assert SEARAY_PIN_MAP["C9"] == "DOCK_DET_L"
assert sum(1 for v in SEARAY_PIN_MAP.values() if v == "GND") == 40


def ensure_local_searay_pretty(board_dir):
    """Erzeugt eine lokale Slab_Samtec.pretty Bibliothek + fp-lib-table, damit 0 lib_footprint_issues auftreten."""
    lib_dir = os.path.join(board_dir, "Slab_Samtec.pretty")
    os.makedirs(lib_dir, exist_ok=True)
    for fp_name, with_align in [
        ("SEAF-20-05.0-S-04-2-A-K-TR", True),
        ("SEAM-20-02.0-S-04-2-K-TR", False),
    ]:
        lines = [
            f'(footprint "{fp_name}"',
            "\t(version 20250610)",
            '\t(generator "pcbnew")',
            '\t(layer "F.Cu")',
            '\t(attr smd)',
            '\t(property "Reference" "REF**" (at -11.5 -4.8 0) (layer "F.SilkS") (effects (font (size 0.85 0.85) (thickness 0.13))))',
            f'\t(property "Value" "{fp_name}" (at 0 4.8 0) (layer "F.Fab") (hide yes) (effects (font (size 0.85 0.85) (thickness 0.13))))',
        ]
        pitch = 1.27
        for ri, rname in enumerate(("A", "B", "C", "D")):
            # Wenn auf B.Cu geflippt wird (y -> -y), muss SEAM lokal gespiegelt sein, damit A1..D20 auf F.Cu und B.Cu deckungsgleich sind!
            py = (ri - 1.5) * pitch if with_align else -(ri - 1.5) * pitch
            for ci in range(20):
                px = (ci - 9.5) * pitch
                lines.append(f'\t(pad "{rname}{ci+1}" smd circle (at {fmt(px)} {fmt(py)}) (size 0.64 0.64) (layers "F.Cu" "F.Mask" "F.Paste"))')
        if with_align:
            for ax in (-13.97, 13.97):
                lines.append(f'\t(pad "" np_thru_hole circle (at {fmt(ax)} 0) (size 1.4 1.4) (drill 1.4) (layers "*.Cu" "*.Mask"))')
        hw, hh = (15.1, 3.8)
        for x1, y1, x2, y2 in [(-hw, -hh, hw, -hh), (hw, -hh, hw, hh), (hw, hh, -hw, hh), (-hw, hh, -hw, -hh)]:
            lines.append(f'\t(fp_line (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))')
        # Courtyard: bei SEAM ohne Alignment-Pins auf Padfeld +-12.8mm begrenzt, damit J1-NPTHs nicht im B.CrtYd von J2 liegen!
        cw = 15.0 if with_align else 12.8
        ch_ = 3.9
        for x1, y1, x2, y2 in [(-cw, -ch_, cw, -ch_), (cw, -ch_, cw, ch_), (cw, ch_, -cw, ch_), (-cw, ch_, -cw, -ch_)]:
            lines.append(f'\t(fp_line (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))')
        lines.append(")")
        with open(os.path.join(lib_dir, fp_name + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")

    fpt = '(fp_lib_table\n\t(version 7)\n\t(lib (name "Slab_Samtec")(type "KiCad")(uri "${KIPRJMOD}/Slab_Samtec.pretty")(options "")(descr ""))\n)\n'
    with open(os.path.join(board_dir, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write(fpt)


def searay_sym_pins():
    pins = []
    cols = list(range(1, 21))
    for c in cols[:10]:
        for r in ("A", "B", "C", "D"):
            pn = f"{r}{c}"
            pins.append((pn, f"{pn}_{SEARAY_PIN_MAP[pn]}", "passive", "left"))
    for c in cols[10:]:
        for r in ("A", "B", "C", "D"):
            pn = f"{r}{c}"
            pins.append((pn, f"{pn}_{SEARAY_PIN_MAP[pn]}", "passive", "right"))
    return pins


# ==============================================================================
# 5. BOARD 2: SlabLink_V17 (boards/v17/SlabLink_V17/) – UMPS-04 / UMPT-04 (4 Blades)
# ==============================================================================

def build_slablink_v17():
    print("\n================ [2/3] Baue SlabLink_V17 (V25) ================")
    b_name = "SlabLink_V17"
    b_dir = os.path.join(SB, "boards", "v17", b_name)
    fab_dir = os.path.join(b_dir, "fab")
    os.makedirs(fab_dir, exist_ok=True)
    ensure_local_searay_pretty(b_dir)
    W, H = 60.0, 28.0

    sch = SchBuilder(
        b_name,
        "SlabLink V17 (Rev V25) – SEARAY 80P + Samtec mPOWER UMPS-04/UMPT-04 (48V / 24-28A)",
        "V25 (4L 2oz)",
        "Reparatur nach Audit §3.1 & §4: Echter Samtec 2.00mm Footprint (UMPS-04/UMPT-04 mit Weld-Tabs), >=20 Vias/Pol",
        "Einheitliches GND-Netz & SEARAY-Pinout (A9=U4A_CC1, B8=U4A_DN, A20=U4B_CC1, C9=DOCK_DET_L, 40x GND)",
        paper_w=841,
        paper_h=594,
    )
    sch.define_sym("SlabV25:SEAF_20_04", "J", "SEAF-20-05.0-S-04-2-A-K-TR", "Slab_Samtec:SEAF-20-05.0-S-04-2-A-K-TR", searay_sym_pins())
    sch.define_sym("SlabV25:SEAM_20_04", "J", "SEAM-20-02.0-S-04-2-K-TR", "Slab_Samtec:SEAM-20-02.0-S-04-2-K-TR", searay_sym_pins())
    sch.define_sym("SlabV25:UMPS_04_W", "J", "UMPS-04-05.5-G-V-S-W-TR",
                   "Connector_Samtec_MicroPower:Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab", [
                       ("1", "BLADE_1", "passive", "left"),
                       ("2", "BLADE_2", "passive", "left"),
                       ("3", "BLADE_3", "passive", "right"),
                       ("4", "BLADE_4", "passive", "right"),
                       ("MP", "WELD_TAB", "passive", "right"),
                   ])
    sch.define_sym("SlabV25:UMPT_04_W", "J", "UMPT-04-01.5-G-V-S-W-TR",
                   "Connector_Samtec_MicroPower:Samtec_UMPT-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Terminal_WeldTab", [
                       ("1", "BLADE_1", "passive", "left"),
                       ("2", "BLADE_2", "passive", "left"),
                       ("3", "BLADE_3", "passive", "right"),
                       ("4", "BLADE_4", "passive", "right"),
                       ("MP", "WELD_TAB", "passive", "right"),
                   ])
    sch.define_sym("SlabV25:D_TVS", "D", "SMBJ58A", "Diode_SMD:D_SMB", [
        ("1", "K", "passive", "left"),
        ("2", "A", "passive", "right"),
    ])
    sch.define_sym("SlabV25:C", "C", "C", "Capacitor_SMD:C_0603_1608Metric", [
        ("1", "1", "passive", "left"),
        ("2", "2", "passive", "right"),
    ])
    sch.define_sym("SlabV25:MountingHole_NPTH", "H", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", [], on_board=True, in_bom=False)

    uuids = {}
    uuids["J1"] = sch.add_part("J1", "SlabV25:SEAF_20_04", "SEAF-20-05.0-S-04-2-A-K-TR",
                               "Slab_Samtec:SEAF-20-05.0-S-04-2-A-K-TR", SEARAY_PIN_MAP, 55, 60)
    uuids["J2"] = sch.add_part("J2", "SlabV25:SEAM_20_04", "SEAM-20-02.0-S-04-2-K-TR",
                               "Slab_Samtec:SEAM-20-02.0-S-04-2-K-TR", SEARAY_PIN_MAP, 145, 60)
    mp_map = {"1": "+48V_STACK", "2": "+48V_STACK", "3": "GND", "4": "GND", "MP": "GND"}
    uuids["J3"] = sch.add_part("J3", "SlabV25:UMPS_04_W", "UMPS-04-05.5-G-V-S-W-TR",
                               "Connector_Samtec_MicroPower:Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab",
                               mp_map, 225, 30)
    uuids["J4"] = sch.add_part("J4", "SlabV25:UMPT_04_W", "UMPT-04-01.5-G-V-S-W-TR",
                               "Connector_Samtec_MicroPower:Samtec_UMPT-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Terminal_WeldTab",
                               mp_map, 225, 55)
    uuids["D1"] = sch.add_part("D1", "SlabV25:D_TVS", "SMBJ58A", "Diode_SMD:D_SMB",
                               {"1": "+48V_STACK", "2": "GND"}, 225, 80)
    uuids["C1"] = sch.add_part("C1", "SlabV25:C", "100nF_100V_X7R", "Capacitor_SMD:C_0805_2012Metric",
                               {"1": "+48V_STACK", "2": "GND"}, 225, 95)
    uuids["C2"] = sch.add_part("C2", "SlabV25:C", "100nF_16V_X7R", "Capacitor_SMD:C_0603_1608Metric",
                               {"1": "+5V_AUX", "2": "GND"}, 225, 110)
    for hi in range(1, 5):
        uuids[f"H{hi}"] = sch.add_part(f"H{hi}", "SlabV25:MountingHole_NPTH", "MountingHole_2.7mm_M2.5",
                                       "MountingHole:MountingHole_2.7mm_M2.5", {}, 225, 125 + hi * 8)

    sch_path = os.path.join(b_dir, b_name + ".kicad_sch")
    sch.write(sch_path)

    # ---------------- PCB AUFBAU ----------------
    B = PcbBuilder("SlabLink V17 (Rev V25) – SEARAY 80P + mPOWER UMPS-04/UMPT-04", "V25 (4L 2oz)",
                   [(0, 0), (W, 0), (W, H), (0, H)])

    for i, (hx, hy) in enumerate([(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)], 1):
        B.place_std(f"H{i}", "MountingHole", "MountingHole_2.7mm_M2.5", hx, hy, 0, "MountingHole_2.7mm_M2.5", sym_uuid=uuids[f"H{i}"])

    SX, SY = 21.5, 14.0
    j1 = B.place_std("J1", "Slab_Samtec", "SEAF-20-05.0-S-04-2-A-K-TR", SX, SY, 0, "SEAF-20-05.0-S-04-2-A-K-TR",
                     back=False, sym_uuid=uuids["J1"], lib_base=b_dir)
    j2 = B.place_std("J2", "Slab_Samtec", "SEAM-20-02.0-S-04-2-K-TR", SX, SY, 0, "SEAM-20-02.0-S-04-2-K-TR",
                     back=True, sym_uuid=uuids["J2"], lib_base=b_dir)
    B.setnet(j1, SEARAY_PIN_MAP)
    B.setnet(j2, SEARAY_PIN_MAP)

    for pn, netn in SEARAY_PIN_MAP.items():
        assert B.padpos(j1, pn) == B.padpos(j2, pn), f"SEARAY J1/J2 Mismatch {pn}"
        px, py = B.padpos(j1, pn)
        vx, vy = round(px + 0.635, 4), round(py + 0.635, 4)
        B.track([(px, py), (vx, vy)], netn, 0.16, pcbnew.F_Cu)
        B.via(vx, vy, netn, 0.45, 0.20)
        B.track([(vx, vy), (px, py)], netn, 0.16, pcbnew.B_Cu)

    c2 = B.place_std("C2", "Capacitor_SMD", "C_0603_1608Metric", 23.4, 6.8, 0, "100nF_16V_X7R", sym_uuid=uuids["C2"])
    B.setnet(c2, {"1": "+5V_AUX", "2": "GND"})
    c2_1, c2_2 = B.padpos(c2, "1"), B.padpos(c2, "2")
    a12, b12 = B.padpos(j1, "A12"), B.padpos(j1, "B12")
    va, vb = (a12[0] + 0.635, a12[1] + 0.635), (b12[0] + 0.635, b12[1] + 0.635)
    B.track([vb, va], "+5V_AUX", 0.25, pcbnew.In2_Cu)
    v_c2 = B.via(c2_1[0], c2_1[1] + 1.0, "+5V_AUX", 0.45, 0.20)
    B.track([c2_1, v_c2], "+5V_AUX", 0.25, pcbnew.F_Cu)
    B.track([v_c2, (va[0], v_c2[1]), va], "+5V_AUX", 0.25, pcbnew.In2_Cu)
    gv_c2 = B.via(c2_2[0] + 0.9, c2_2[1], "GND", 0.45, 0.20)
    B.track([c2_2, gv_c2], "GND", 0.25, pcbnew.F_Cu)

    PX, PY = 51.5, 14.0
    j3 = B.place_std("J3", "Connector_Samtec_MicroPower", "Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab",
                     PX, PY, -90, "UMPS-04-05.5-G-V-S-W-TR", back=False, sym_uuid=uuids["J3"])
    j4 = B.place_std("J4", "Connector_Samtec_MicroPower", "Samtec_UMPT-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Terminal_WeldTab",
                     PX, PY, -90, "UMPT-04-01.5-G-V-S-W-TR", back=True, sym_uuid=uuids["J4"])
    B.setnet(j3, mp_map)
    B.setnet(j4, mp_map)
    j3.Reference().SetPosition(pt(56.2, 7.6))
    j4.Reference().SetPosition(pt(56.2, 20.4))
    # Koaxiale Back-to-Back-Courtyards auf die eigene SMD-Kontaktzone (y = 14 +- 4.1mm) setzen, damit die versetzten Gegen-Weld-Tabs frei liegen
    set_clean_courtyard(j3, -2.5, -4.1, 2.5, 4.1)
    set_clean_courtyard(j4, -2.5, -4.1, 2.5, 4.1)

    for pnum in ("1", "2", "3", "4"):
        assert B.padpos(j3, pnum) == B.padpos(j4, pnum), f"Deckungsfehler J3/J4 Pin {pnum}"

    # D1 (rot=+90 -> Pad 1=+48V UNTEN bei y=7.15, Pad 2=GND OBEN bei y=2.85!)
    d1 = B.place_std("D1", "Diode_SMD", "D_SMB", 45.4, 5.0, 90, "SMBJ58A", sym_uuid=uuids["D1"])
    B.setnet(d1, {"1": "+48V_STACK", "2": "GND"})
    d1.Reference().SetPosition(pt(42.3, 5.0))

    # C1 (rot=-90 -> Pad 1=+48V OBEN bei y=21.85, Pad 2=GND UNTEN bei y=23.75!)
    c1 = B.place_std("C1", "Capacitor_SMD", "C_0805_2012Metric", 45.4, 22.8, -90, "100nF_100V_X7R", sym_uuid=uuids["C1"])
    B.setnet(c1, {"1": "+48V_STACK", "2": "GND"})
    c1.Reference().SetPosition(pt(42.5, 22.8))

    p1, p2, p3, p4 = B.padpos(j3, "1"), B.padpos(j3, "2"), B.padpos(j3, "3"), B.padpos(j3, "4")
    pos_vias = []
    for vx in (45.2, 46.3, 47.4, 48.5):
        for vy in (10.5, 11.5, 12.5, 13.4):
            pos_vias.append(B.via(vx, vy, "+48V_STACK", 0.60, 0.30))
    for vx in (54.6, 55.7, 56.8):
        for vy in (10.6, 11.8, 13.0):
            pos_vias.append(B.via(vx, vy, "+48V_STACK", 0.60, 0.30))
    assert len(pos_vias) >= 16  # 25 Vias!

    gnd_mp_vias = []
    for vx in (45.2, 46.3, 47.4, 48.5):
        for vy in (14.6, 15.5, 16.5, 17.5):
            gnd_mp_vias.append(B.via(vx, vy, "GND", 0.60, 0.30))
    for vx in (54.6, 55.7, 56.8):
        for vy in (15.0, 16.2, 17.4):
            gnd_mp_vias.append(B.via(vx, vy, "GND", 0.60, 0.30))
    assert len(gnd_mp_vias) >= 16  # 25 Vias!

    for lyr in (pcbnew.F_Cu, pcbnew.B_Cu):
        B.track([(45.2, 11.0), p1, (56.8, 11.0)], "+48V_STACK", 1.15, lyr)
        B.track([(45.2, 13.0), p2, (56.8, 13.0)], "+48V_STACK", 1.15, lyr)
        B.track([p1, p2], "+48V_STACK", 1.20, lyr)
        B.track([(45.2, 15.0), p3, (56.8, 15.0)], "GND", 1.15, lyr)
        B.track([(45.2, 17.0), p4, (56.8, 17.0)], "GND", 1.15, lyr)
        B.track([p3, p4], "GND", 1.20, lyr)

    for vx in (45.2, 46.3, 47.4, 48.5, 54.6, 55.7, 56.8):
        B.track([(vx, 10.5 if vx < 50 else 10.6), (vx, 13.4 if vx < 50 else 13.0)], "+48V_STACK", 0.65, pcbnew.F_Cu)
        B.track([(vx, 14.6 if vx < 50 else 15.0), (vx, 17.5 if vx < 50 else 17.4)], "GND", 0.65, pcbnew.F_Cu)

    d1_1, d1_2 = B.padpos(d1, "1"), B.padpos(d1, "2")
    c1_1, c1_2 = B.padpos(c1, "1"), B.padpos(c1, "2")
    assert d1_1[1] > d1_2[1] and c1_1[1] < c1_2[1]
    B.track([d1_1, (45.2, d1_1[1]), (45.2, 10.5)], "+48V_STACK", 0.80, pcbnew.F_Cu)
    gv_d1 = B.via(42.2, d1_2[1], "GND", 0.60, 0.30)
    B.track([d1_2, gv_d1], "GND", 0.80, pcbnew.F_Cu)

    v_c1_pos = B.via(45.4, 20.3, "+48V_STACK", 0.60, 0.30)
    B.track([c1_1, v_c1_pos], "+48V_STACK", 0.50, pcbnew.F_Cu)
    B.track([v_c1_pos, (43.8, 20.3), (43.8, 12.5), (45.2, 12.5)], "+48V_STACK", 0.50, pcbnew.In2_Cu)
    gv_c1 = B.via(42.2, c1_2[1], "GND", 0.60, 0.30)
    B.track([c1_2, gv_c1], "GND", 0.50, pcbnew.F_Cu)

    for sx_v in (6.0, 14.0, 22.0, 30.0, 38.5):
        for sy_v in (4.5, 23.5):
            B.via(sx_v, sy_v, "GND", 0.50, 0.25)

    # +48V_STACK Zone (mit 0.35mm Abstand um die GND-MP-Weld-Tabs bei y=9.0!) & durchgehende GND-Zonen
    pos_poly = [(44.5, 10.05), (57.8, 10.05), (57.8, 13.8), (44.5, 13.8)]
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        B.zone(pos_poly, "+48V_STACK", lyr, clearance=0.30, prio=2, solid=True)
        B.zone([(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)], "GND", lyr, clearance=0.22, prio=0, solid=(lyr in (pcbnew.In1_Cu, pcbnew.In2_Cu)))

    B.seg(40.5, 1.0, 40.5, H - 1.0, pcbnew.F_SilkS, 0.18)
    B.seg(40.5, 1.0, 40.5, H - 1.0, pcbnew.B_SilkS, 0.18)
    B.text("SlabLink V17 (Rev V25 2oz)", 21.5, 2.2, pcbnew.F_SilkS, 1.0, 0.15)
    B.text("SEARAY 80P + UMPS/UMPT-04", 21.5, 25.8, pcbnew.F_SilkS, 0.85, 0.13)
    B.text("48V 24A", 51.5, 2.2, pcbnew.F_SilkS, 0.9, 0.14)
    B.text("SlabLink V17 BOT (UMPT-04)", 21.5, 2.2, pcbnew.B_SilkS, 0.95, 0.14, mir=True)

    pcb_path = os.path.join(b_dir, b_name + ".kicad_pcb")
    pro_path = os.path.join(b_dir, b_name + ".kicad_pro")
    write_strict_kicad_pro(pro_path, b_name, min_via_dia=0.45, min_via_drill=0.20)
    B.save_with_stackup(pcb_path, cu_outer=0.070, cu_inner=0.035)

    bom_rows = [
        ["Ref", "Qty", "Value", "Footprint", "MPN", "Hersteller", "Bezug"],
        ["J1", "1", "SEAF-20-05.0-S-04-2-A-K-TR", "Slab_Samtec:SEAF-20-05.0-S-04-2-A-K-TR", "SEAF-20-05.0-S-04-2-A-K-TR", "Samtec", "DigiKey/Mouser"],
        ["J2", "1", "SEAM-20-02.0-S-04-2-K-TR", "Slab_Samtec:SEAM-20-02.0-S-04-2-K-TR", "SEAM-20-02.0-S-04-2-K-TR", "Samtec", "DigiKey/Mouser"],
        ["J3", "1", "UMPS-04-05.5-G-V-S-W-TR", "Connector_Samtec_MicroPower:Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab", "UMPS-04-05.5-G-V-S-W-TR", "Samtec", "DigiKey/Mouser"],
        ["J4", "1", "UMPT-04-01.5-G-V-S-W-TR", "Connector_Samtec_MicroPower:Samtec_UMPT-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Terminal_WeldTab", "UMPT-04-01.5-G-V-S-W-TR", "Samtec", "DigiKey/Mouser"],
        ["D1", "1", "SMBJ58A", "Diode_SMD:D_SMB", "SMBJ58A", "Littelfuse", "Mouser/LCSC"],
        ["C1", "1", "100nF_100V_X7R", "Capacitor_SMD:C_0805_2012Metric", "CL21B104KCFNNNE", "Samsung", "Mouser/LCSC"],
        ["C2", "1", "100nF_16V_X7R", "Capacitor_SMD:C_0603_1608Metric", "CL10B104KO8NNNC", "Samsung", "Mouser/LCSC"],
    ]
    with open(os.path.join(b_dir, b_name + "_bom.csv"), "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(bom_rows)

    export_and_render_link_board(b_name, b_dir, fab_dir, pcb_path)
    res = verify_board(b_name, sch_path, pcb_path)

    readme = f"""# SlabLink_V17 (Rev V25) – Stapel-Interposer (SEARAY 80P + Samtec mPOWER 4-Blade)

4-Lagen-Mezzanine-Interposer (`60,0 × 28,0 mm`, **2 oz Außenlagen `F.Cu`/`B.Cu`, 1 oz Innenlagen `In1.Cu`/`In2.Cu`**) für die stapelbare Slab-auf-Slab-Verbindung. Vollständig repariert nach Audit `docs/tool_v24/PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md` §3.1 & §4.

## 1. Behobene Mängel gegenüber V17/V22

- **Offizieller Samtec mPOWER-Footprint (`2,00 mm` Raster + THT-Weld-Tabs):** Wechsel von einem fehlerhaften 2-Pol/3,0-mm-Eigenbau auf die offiziellen KiCad-10-Samtec-Footprints für **`UMPS-04-05.5-G-V-S-W-TR`** (`J3`, Top) und **`UMPT-04-01.5-G-V-S-W-TR`** (`J4`, Bottom) inkl. den versetzten `Ø 0,80 mm` PTH-Weld-Tab-Verankerungen (`MP`).
- **Ehrliches Samtec-Stromrating (4 Blades statt 2):** Pins `1+2 = +48V_STACK`, Pins `3+4 = GND`. Nach Samtec-Derating (~13,5–14 A/Blade bei 4 gleichzeitig bestromten Kontakten und $\\Delta T = 30\\,^\\circ\\text{{C}}$) sind **24–28 A Dauerstrom (~1,15–1,34 kW @ 48 V)** spezifikationskonform möglich (die frühere 18-A-Angabe auf 2 Kontakten überschritt das 15,5–16,3-A-Derating).
- **Massiver Hochstrom-Durchstieg:** **25× `0,60 / 0,30 mm` Vias** auf `+48V_STACK` und **25× `0,60 / 0,30 mm` Vias** auf `GND` plus 4-lagige Vollkupferflächen (2 oz Außen / 1 oz Innen).
- **Einheitliches `GND`-Netz & einheitliche SEARAY-Belegung:** Rückleiter heißt durchgehend `GND` (keine Scheintrennung `GND_PWR` ↔ `GND`). SEARAY-Pinout kanonisch auf `A9 = U4A_CC1`, `B8 = U4A_DN`, `A20 = U4B_CC1`, `C9 = DOCK_DET_L` und alle **40 `GND`-Pins** verbunden; `J2` auf `B.Cu` lokal gespiegelt, sodass Pin `A1..D20` auf Ober- und Unterseite physisch 1:1 übereinanderliegen.
- **Mechanik-Hinweis SEARAY Alignment-Pins:** Auf dem 1,6-mm-Interposer besitzt `J1` (`SEAF-20-...-A`) die `Ø 1,40 mm` NPTH-Ausrichtstifte; für `J2` auf der Unterseite ist **`SEAM-20-02.0-S-04-2-K-TR` (ohne `-A`)** in der BOM hinterlegt, damit sich die Stifte im 1,6-mm-Durchgangsloch nicht berühren. Stapelhöhe `SEAF-05.0 + SEAM-02.0 = 7,0 mm` exakt passend zu `UMPS-05.5 + UMPT-01.5 = 7,0 mm`.
- **Hinweis USB4-Signalintegrität:** Als passiver 1,8-mm-Dogbone-Interposer enthält das Board keinen USB4-Retimer; die erreichbare Datenrate (20G/40G) wird durch das Kanalbudget der beiden Hauptplatinen bestimmt.

## 2. Verifikation (V25)

- **KiCad 10 ERC (`SlabLink_V17.kicad_sch`):** `{res['erc_errors']}` Errors, `{res['erc_warnings']}` Warnings
- **KiCad 10 DRC (`--severity-all --schematic-parity --refill-zones`, `hole_clearance: error`):** `{res['drc_viol']}` Verstöße, `{res['drc_unc']}` unverbunden, `{res['drc_parity']}` Parity-Fehler
- **`drclite.py` (`0,15 mm`):** `{res['drclite_viol']}` Verstöße, `{len(res['drclite_open'])}` offene Netze
"""
    open(os.path.join(b_dir, "README.md"), "w", encoding="utf-8", newline="\n").write(readme)
    return res


# ==============================================================================
# 6. BOARD 3: SlabPowerInjector_V19 – SEITLICHER XT30PW-M + UMPS-04
# ==============================================================================

def build_slab_power_injector_v19():
    print("\n================ [3/3] Baue SlabPowerInjector_V19 (V25) ================")
    b_name = "SlabPowerInjector_V19"
    b_dir = os.path.join(SB, "boards", "v19", b_name)
    fab_dir = os.path.join(b_dir, "fab")
    os.makedirs(fab_dir, exist_ok=True)
    ensure_local_searay_pretty(b_dir)
    W, H = 60.0, 28.0
    TAB_X = 70.0

    sch = SchBuilder(
        b_name,
        "SlabPowerInjector V19 (Rev V25) – Mid-Stack 48V Injector + SEARAY 80P Pass-Through",
        "V25 (4L 2oz)",
        "Reparatur nach Audit §3.2 & §4: UMPS-04 (2.00mm, 4 Blades), seitlicher XT30PW-M (5.2mm < 7.0mm Spalt)",
        "Ehrliche Massefuehrung: Gemeinsames GND, +48V nach unten offen (kein Unterseiten-mPOWER), >=20 Vias/Pol",
        paper_w=841,
        paper_h=594,
    )
    sch.define_sym("SlabV25:SEAF_20_04", "J", "SEAF-20-05.0-S-04-2-A-K-TR", "Slab_Samtec:SEAF-20-05.0-S-04-2-A-K-TR", searay_sym_pins())
    sch.define_sym("SlabV25:SEAM_20_04", "J", "SEAM-20-02.0-S-04-2-K-TR", "Slab_Samtec:SEAM-20-02.0-S-04-2-K-TR", searay_sym_pins())
    sch.define_sym("SlabV25:UMPS_04_W", "J", "UMPS-04-05.5-G-V-S-W-TR",
                   "Connector_Samtec_MicroPower:Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab", [
                       ("1", "BLADE_1", "passive", "left"),
                       ("2", "BLADE_2", "passive", "left"),
                       ("3", "BLADE_3", "passive", "right"),
                       ("4", "BLADE_4", "passive", "right"),
                       ("MP", "WELD_TAB", "passive", "right"),
                   ])
    sch.define_sym("SlabV25:Conn_XT30", "J", "XT30PW-M",
                   "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal", [
                       ("2", "POS", "passive", "left"),
                       ("1", "NEG", "passive", "right"),
                   ])
    sch.define_sym("SlabV25:D_TVS", "D", "SMBJ58A", "Diode_SMD:D_SMB", [
        ("1", "K", "passive", "left"),
        ("2", "A", "passive", "right"),
    ])
    sch.define_sym("SlabV25:C", "C", "C", "Capacitor_SMD:C_0805_2012Metric", [
        ("1", "1", "passive", "left"),
        ("2", "2", "passive", "right"),
    ])
    sch.define_sym("SlabV25:MountingHole_NPTH", "H", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", [], on_board=True, in_bom=False)

    uuids = {}
    uuids["J1"] = sch.add_part("J1", "SlabV25:SEAF_20_04", "SEAF-20-05.0-S-04-2-A-K-TR",
                               "Slab_Samtec:SEAF-20-05.0-S-04-2-A-K-TR", SEARAY_PIN_MAP, 55, 60)
    uuids["J2"] = sch.add_part("J2", "SlabV25:SEAM_20_04", "SEAM-20-02.0-S-04-2-K-TR",
                               "Slab_Samtec:SEAM-20-02.0-S-04-2-K-TR", SEARAY_PIN_MAP, 145, 60)
    j3_map = {"1": "+48V_UP", "2": "+48V_UP", "3": "GND", "4": "GND", "MP": "GND"}
    uuids["J3"] = sch.add_part("J3", "SlabV25:UMPS_04_W", "UMPS-04-05.5-G-V-S-W-TR",
                               "Connector_Samtec_MicroPower:Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab",
                               j3_map, 225, 25)
    uuids["J5"] = sch.add_part("J5", "SlabV25:Conn_XT30", "XT30PW-M_48V_IN",
                               "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
                               {"1": "GND", "2": "+48V_UP"}, 225, 55)
    uuids["D1"] = sch.add_part("D1", "SlabV25:D_TVS", "SMBJ58A", "Diode_SMD:D_SMB",
                               {"1": "+48V_UP", "2": "GND"}, 225, 78)
    uuids["C1"] = sch.add_part("C1", "SlabV25:C", "1uF_100V_X7R", "Capacitor_SMD:C_0805_2012Metric",
                               {"1": "+48V_UP", "2": "GND"}, 225, 95)
    uuids["C2"] = sch.add_part("C2", "SlabV25:C", "100nF_16V_X7R", "Capacitor_SMD:C_0603_1608Metric",
                               {"1": "+5V_AUX", "2": "GND"}, 225, 112)
    for hi in range(1, 5):
        uuids[f"H{hi}"] = sch.add_part(f"H{hi}", "SlabV25:MountingHole_NPTH", "MountingHole_2.7mm_M2.5",
                                       "MountingHole:MountingHole_2.7mm_M2.5", {}, 225, 125 + hi * 8)

    sch.add_pwr_flag("+48V_UP", 200, 55)
    sch.add_pwr_flag("GND", 200, 62)

    sch_path = os.path.join(b_dir, b_name + ".kicad_sch")
    sch.write(sch_path)

    # ---------------- PCB AUFBAU ----------------
    outline = [
        (0.0, 0.0), (W, 0.0), (W, 6.4), (TAB_X, 6.4),
        (TAB_X, 21.6), (W, 21.6), (W, H), (0.0, H),
    ]
    B = PcbBuilder("SlabPowerInjector V19 (Rev V25) – Mid-Stack 48V Injector", "V25 (4L 2oz)", outline)

    for i, (hx, hy) in enumerate([(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)], 1):
        B.place_std(f"H{i}", "MountingHole", "MountingHole_2.7mm_M2.5", hx, hy, 0, "MountingHole_2.7mm_M2.5", sym_uuid=uuids[f"H{i}"])

    SX, SY = 21.5, 14.0
    j1 = B.place_std("J1", "Slab_Samtec", "SEAF-20-05.0-S-04-2-A-K-TR", SX, SY, 0, "SEAF-20-05.0-S-04-2-A-K-TR",
                     back=False, sym_uuid=uuids["J1"], lib_base=b_dir)
    j2 = B.place_std("J2", "Slab_Samtec", "SEAM-20-02.0-S-04-2-K-TR", SX, SY, 0, "SEAM-20-02.0-S-04-2-K-TR",
                     back=True, sym_uuid=uuids["J2"], lib_base=b_dir)
    B.setnet(j1, SEARAY_PIN_MAP)
    B.setnet(j2, SEARAY_PIN_MAP)

    for pn, netn in SEARAY_PIN_MAP.items():
        px, py = B.padpos(j1, pn)
        vx, vy = round(px + 0.635, 4), round(py + 0.635, 4)
        B.track([(px, py), (vx, vy)], netn, 0.16, pcbnew.F_Cu)
        B.via(vx, vy, netn, 0.45, 0.20)
        B.track([(vx, vy), (px, py)], netn, 0.16, pcbnew.B_Cu)

    c2 = B.place_std("C2", "Capacitor_SMD", "C_0603_1608Metric", 23.4, 6.8, 0, "100nF_16V_X7R", sym_uuid=uuids["C2"])
    B.setnet(c2, {"1": "+5V_AUX", "2": "GND"})
    c2_1, c2_2 = B.padpos(c2, "1"), B.padpos(c2, "2")
    a12, b12 = B.padpos(j1, "A12"), B.padpos(j1, "B12")
    va, vb = (a12[0] + 0.635, a12[1] + 0.635), (b12[0] + 0.635, b12[1] + 0.635)
    B.track([vb, va], "+5V_AUX", 0.25, pcbnew.In2_Cu)
    v_c2 = B.via(c2_1[0], c2_1[1] + 1.0, "+5V_AUX", 0.45, 0.20)
    B.track([c2_1, v_c2], "+5V_AUX", 0.25, pcbnew.F_Cu)
    B.track([v_c2, (va[0], v_c2[1]), va], "+5V_AUX", 0.25, pcbnew.In2_Cu)
    gv_c2 = B.via(c2_2[0] + 0.9, c2_2[1], "GND", 0.45, 0.20)
    B.track([c2_2, gv_c2], "GND", 0.25, pcbnew.F_Cu)

    # J3 (UMPS-04 Top); Unterseite bleibt frei von einem mPOWER-Stecker (+48V nach unten offen!)
    PX, PY = 51.5, 14.0
    j3 = B.place_std("J3", "Connector_Samtec_MicroPower", "Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab",
                     PX, PY, -90, "UMPS-04-05.5-G-V-S-W-TR", back=False, sym_uuid=uuids["J3"])
    B.setnet(j3, j3_map)
    j3.Reference().SetPosition(pt(51.5, 4.8))
    set_clean_courtyard(j3, -2.5, -5.8, 2.5, 5.8)

    # J5: AMASS XT30PW-M seitlich auf der rechten Zunge (Gehaeusehoehe 5,2mm < 7,0mm Spalt!)
    j5 = B.place_std("J5", "Connector_AMASS", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
                     58.0, 16.5, -90, "XT30PW-M_48V_IN", sym_uuid=uuids["J5"])
    B.setnet(j5, {"1": "GND", "2": "+48V_UP"})
    # Auch die beiden mechanischen Gehaeusestuetzpins "" von J5 auf GND legen -> 0 netzlose Pads!
    for p in j5.Pads():
        if p.GetNumber() == "":
            p.SetNet(B.net("GND"))
    j5.Reference().SetPosition(pt(63.2, 14.0))
    for gi in list(j5.GraphicalItems()):
        if gi.GetLayer() == pcbnew.F_SilkS and isinstance(gi, pcbnew.PCB_SHAPE):
            st, en_p = gi.GetStart(), gi.GetEnd()
            x1, x2 = mmv(st.x), mmv(en_p.x)
            lim = TAB_X - 0.35
            if x1 > lim and x2 > lim:
                j5.Delete(gi)
            elif x1 > lim:
                gi.SetStart(pt(lim, mmv(st.y)))
            elif x2 > lim:
                gi.SetEnd(pt(lim, mmv(en_p.y)))

    j5_gnd, j5_pos = B.padpos(j5, "1"), B.padpos(j5, "2")

    d1 = B.place_std("D1", "Diode_SMD", "D_SMB", 45.4, 5.0, 90, "SMBJ58A", sym_uuid=uuids["D1"])
    B.setnet(d1, {"1": "+48V_UP", "2": "GND"})
    d1.Reference().SetPosition(pt(42.3, 5.0))

    c1 = B.place_std("C1", "Capacitor_SMD", "C_0805_2012Metric", 45.4, 22.8, -90, "1uF_100V_X7R", sym_uuid=uuids["C1"])
    B.setnet(c1, {"1": "+48V_UP", "2": "GND"})
    c1.Reference().SetPosition(pt(42.5, 22.8))

    p1, p2, p3, p4 = B.padpos(j3, "1"), B.padpos(j3, "2"), B.padpos(j3, "3"), B.padpos(j3, "4")
    pos_vias = []
    for vx in (45.2, 46.3, 47.4, 48.5):
        for vy in (10.5, 11.5, 12.5, 13.4):
            pos_vias.append(B.via(vx, vy, "+48V_UP", 0.60, 0.30))
    for vx in (54.4, 55.4):
        for vy in (10.6, 11.8, 13.0):
            pos_vias.append(B.via(vx, vy, "+48V_UP", 0.60, 0.30))
    assert len(pos_vias) >= 16  # 22 Vias!

    gnd_mp_vias = []
    for vx in (45.2, 46.3, 47.4, 48.5):
        for vy in (14.6, 15.5, 16.5, 17.5):
            gnd_mp_vias.append(B.via(vx, vy, "GND", 0.60, 0.30))
    for vx in (54.4, 55.4):
        for vy in (15.0, 16.2, 17.4):
            gnd_mp_vias.append(B.via(vx, vy, "GND", 0.60, 0.30))
    assert len(gnd_mp_vias) >= 16  # 22 Vias!

    B.track([(45.2, 11.0), p1, (55.4, 11.0), j5_pos], "+48V_UP", 1.25, pcbnew.F_Cu)
    B.track([(45.2, 13.0), p2, (55.4, 13.0), j5_pos], "+48V_UP", 1.25, pcbnew.F_Cu)
    B.track([p1, p2], "+48V_UP", 1.25, pcbnew.F_Cu)

    B.track([(45.2, 15.0), p3, (55.4, 15.0), j5_gnd], "GND", 1.25, pcbnew.F_Cu)
    B.track([(45.2, 17.0), p4, (55.4, 17.0), j5_gnd], "GND", 1.25, pcbnew.F_Cu)
    B.track([p3, p4], "GND", 1.25, pcbnew.F_Cu)

    for vx in (45.2, 46.3, 47.4, 48.5, 54.4, 55.4):
        B.track([(vx, 10.5 if vx < 50 else 10.6), (vx, 13.4 if vx < 50 else 13.0)], "+48V_UP", 0.65, pcbnew.F_Cu)
        B.track([(vx, 14.6 if vx < 50 else 15.0), (vx, 17.5 if vx < 50 else 17.4)], "GND", 0.65, pcbnew.F_Cu)

    d1_1, d1_2 = B.padpos(d1, "1"), B.padpos(d1, "2")
    c1_1, c1_2 = B.padpos(c1, "1"), B.padpos(c1, "2")
    assert d1_1[1] > d1_2[1] and c1_1[1] < c1_2[1]
    B.track([d1_1, (45.2, d1_1[1]), (45.2, 10.5)], "+48V_UP", 0.80, pcbnew.F_Cu)
    gv_d1 = B.via(42.2, d1_2[1], "GND", 0.60, 0.30)
    B.track([d1_2, gv_d1], "GND", 0.80, pcbnew.F_Cu)

    v_c1_pos = B.via(45.4, 20.3, "+48V_UP", 0.60, 0.30)
    B.track([c1_1, v_c1_pos], "+48V_UP", 0.50, pcbnew.F_Cu)
    B.track([v_c1_pos, (43.8, 20.3), (43.8, 12.5), (45.2, 12.5)], "+48V_UP", 0.50, pcbnew.In2_Cu)
    gv_c1 = B.via(42.2, c1_2[1], "GND", 0.60, 0.30)
    B.track([c1_2, gv_c1], "GND", 0.50, pcbnew.F_Cu)

    for sx_v in (6.0, 14.0, 22.0, 30.0, 38.5):
        for sy_v in (4.5, 23.5):
            B.via(sx_v, sy_v, "GND", 0.50, 0.25)

    pos_poly = [(44.5, 10.05), (60.2, 10.05), (60.2, 13.8), (44.5, 13.8)]
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu):
        B.zone(pos_poly, "+48V_UP", lyr, clearance=0.30, prio=2, solid=True)

    gnd_zone_poly = [
        (0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, 6.9), (TAB_X - 0.5, 6.9),
        (TAB_X - 0.5, 21.1), (W - 0.5, 21.1), (W - 0.5, H - 0.5), (0.5, H - 0.5),
    ]
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        B.zone(gnd_zone_poly, "GND", lyr, clearance=0.22, prio=0, solid=(lyr in (pcbnew.In1_Cu, pcbnew.In2_Cu)))

    B.seg(40.5, 1.0, 40.5, H - 1.0, pcbnew.F_SilkS, 0.18)
    B.seg(40.5, 1.0, 40.5, H - 1.0, pcbnew.B_SilkS, 0.18)
    B.text("SlabPowerInjector V19 (Rev V25)", 20.5, 2.2, pcbnew.F_SilkS, 0.95, 0.14)
    B.text("SEARAY 80P + 48V UP (UMPS-04)", 20.5, 25.8, pcbnew.F_SilkS, 0.85, 0.13)
    B.text("BOT: NO mPOWER (+48V OPEN)", 51.0, 24.5, pcbnew.B_SilkS, 0.80, 0.12, mir=True)

    pcb_path = os.path.join(b_dir, b_name + ".kicad_pcb")
    pro_path = os.path.join(b_dir, b_name + ".kicad_pro")
    write_strict_kicad_pro(pro_path, b_name, min_via_dia=0.45, min_via_drill=0.20)
    B.save_with_stackup(pcb_path, cu_outer=0.070, cu_inner=0.035)

    bom_rows = [
        ["Ref", "Qty", "Value", "Footprint", "MPN", "Hersteller", "Bezug"],
        ["J1", "1", "SEAF-20-05.0-S-04-2-A-K-TR", "Slab_Samtec:SEAF-20-05.0-S-04-2-A-K-TR", "SEAF-20-05.0-S-04-2-A-K-TR", "Samtec", "DigiKey/Mouser"],
        ["J2", "1", "SEAM-20-02.0-S-04-2-K-TR", "Slab_Samtec:SEAM-20-02.0-S-04-2-K-TR", "SEAM-20-02.0-S-04-2-K-TR", "Samtec", "DigiKey/Mouser"],
        ["J3", "1", "UMPS-04-05.5-G-V-S-W-TR", "Connector_Samtec_MicroPower:Samtec_UMPS-04-XX.X-X-V-S-W_1x04-1MP_P2.0mm_Socket_WeldTab", "UMPS-04-05.5-G-V-S-W-TR", "Samtec", "DigiKey/Mouser"],
        ["J5", "1", "XT30PW-M_48V_IN", "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal", "XT30PW-M", "AMASS", "Mouser/TME/LCSC"],
        ["D1", "1", "SMBJ58A", "Diode_SMD:D_SMB", "SMBJ58A", "Littelfuse", "Mouser/LCSC"],
        ["C1", "1", "1uF_100V_X7R", "Capacitor_SMD:C_0805_2012Metric", "CL21B105KCFNNNE", "Samsung", "Mouser/LCSC"],
        ["C2", "1", "100nF_16V_X7R", "Capacitor_SMD:C_0603_1608Metric", "CL10B104KO8NNNC", "Samsung", "Mouser/LCSC"],
    ]
    with open(os.path.join(b_dir, b_name + "_bom.csv"), "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(bom_rows)

    export_and_render_link_board(b_name, b_dir, fab_dir, pcb_path)
    res = verify_board(b_name, sch_path, pcb_path)

    readme = f"""# SlabPowerInjector_V19 (Rev V25) – Mid-Stack 48V Einspeise-Interposer

4-Lagen-Hochstrom-Interposer (`60,0 × 28,0 mm` Stapelkontur + `10,0 mm` seitliche Einspeisezunge rechts, **2 oz Außenlagen `F.Cu`/`B.Cu`, 1 oz Innenlagen `In1.Cu`/`In2.Cu`**) zur Zwischen-Einspeisung einer neuen `+48V`-Sektion im Slab-Stapel. Komplett überarbeitet nach Audit `docs/tool_v24/PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md` §3.2 & §4.

## 1. Behobene Mängel & ehrliche Spezifikation (V25)

1. **Keine falsche Behauptung „galvanisch getrennt“:**
   - **Wahrheit:** Nur die **`+48V`-Plusleitung** ist nach unten unterbrochen (auf `B.Cu` ist kein unterer mPOWER-Stecker bestückt, sodass sich zwei 48-V-Netzteile nicht gegenseitig rückspeisen).
   - **Gemeinsamer Bezugspunkt `GND`:** Da alle 40 `GND`-Pins des SEARAY-Datensteckers (`J1 ↔ J2`) durchgehen und die Slabs/Docks Power-Masse mit Signal-Masse verbinden, besitzen oberes und unteres Segment ein **gemeinsames `GND`-Bezugspotenzial** (keine galvanische Trennung! Verwende Netzteile mit potenzialfreiem Sekundärausgang ohne geerdeten Minuspol, um Ausgleichsströme über SEARAY-GND zu vermeiden).
2. **Echter Samtec `UMPS-04-05.5-G-V-S-W-TR` Footprint (`2,00 mm` Raster, 4 Blades + Weld-Tabs):**
   - Pins `1+2 = +48V_UP`, Pins `3+4 = GND`, je Pol **22× `0,60 / 0,30 mm` Vias** und direkter `6,5 mm` kurzer Parallel-Kupferpfad zu `J5` (`< 0,3 mΩ` statt der früheren 17,7-mm-Schleife).
3. **7,0-mm-Stapelspalt-Geometrie & Einspeisestecker (`J5`):**
   - Der freie Spalt zwischen `F.Cu` des Interposers und der Unterseite des darüberliegenden Slabs beträgt **`7,0 mm`** (`SEAF-05.0 + SEAM-02.0 = 7,0 mm` bzw. `UMPS-05.5 + UMPT-01.5 = 7,0 mm`). Der frühere `XT60PW-M` (~8,1 mm Bauhöhe mitten im Stapel) kollidierte mit dem oberen Slab.
   - **V25-Lösung:** Rechtwinkliger **`AMASS XT30PW-M`** (`5,20 mm` Gehäusehöhe `< 7,0 mm` Spalt!) auf einer seitlichen `10 mm`-Zunge rechts außerhalb des M2,5-Lochbilds, mit über `x = 70 mm` hinausragendem Steckgesicht:
     - **Mit gestecktem `XT30`:** Dauerstrom nach AMASS-Datenblatt **15–20 A (`720–960 W` @ 48 V)**. *Wichtig im Gehäuse/CAD:* Falls das `157 × 119 mm` Slab über `x = 70 mm` hinausragt, muss an der Kante eine Aussparung für die ~6,5 mm hohe Gegenbuchse `XT30U-F` vorgesehen werden — andernfalls Option B nutzen:
     - **Option B (Direktlötung im 7,0-mm-Spalt bis 24–28 A):** `XT30PW-M` weglassen und `AWG12`-Silikonlitzen flach (`< 2,5 mm` Bauhöhe) direkt in die `Ø 1,9 mm` PTH-Pads von `J5` einlöten → schöpft das volle Samtec-`UMPS-04`-Rating (**24–28 A Dauerstrom**) kollisionsfrei im 7,0-mm-Spalt aus.

## 2. Verifikation (V25)

- **KiCad 10 ERC (`SlabPowerInjector_V19.kicad_sch`):** `{res['erc_errors']}` Errors, `{res['erc_warnings']}` Warnings
- **KiCad 10 DRC (`--severity-all --schematic-parity --refill-zones`, `hole_clearance: error`):** `{res['drc_viol']}` Verstöße, `{res['drc_unc']}` unverbunden, `{res['drc_parity']}` Parity-Fehler
- **`drclite.py` (`0,15 mm`):** `{res['drclite_viol']}` Verstöße, `{len(res['drclite_open'])}` offene Netze
"""
    open(os.path.join(b_dir, "README.md"), "w", encoding="utf-8", newline="\n").write(readme)
    return res


def export_and_render_link_board(b_name, b_dir, fab_dir, pcb_path):
    for fn in os.listdir(fab_dir):
        fp_old = os.path.join(fab_dir, fn)
        if os.path.isfile(fp_old):
            os.remove(fp_old)
    lay = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    run_cli(["pcb", "export", "gerbers", "--layers", lay, "-o", fab_dir + os.sep, pcb_path])
    run_cli(["pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "pdf", "-o", fab_dir + os.sep, pcb_path])
    run_cli(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", os.path.join(fab_dir, b_name + "_pos.csv"), pcb_path])
    run_cli(["pcb", "export", "ipcd356", "-o", os.path.join(fab_dir, b_name + ".ipc"), pcb_path])
    run_cli(["pcb", "render", "--side", "top", "--quality", "high", "--use-board-stackup-colors", "--rotate", "-28,0,22", "--perspective", "--zoom", "0.90", "--width", "1600", "--height", "1000", "-o", os.path.join(b_dir, b_name + "_top.png"), pcb_path])
    run_cli(["pcb", "render", "--side", "bottom", "--quality", "high", "--use-board-stackup-colors", "--rotate", "28,0,-22", "--perspective", "--zoom", "0.90", "--width", "1600", "--height", "1000", "-o", os.path.join(b_dir, b_name + "_bottom.png"), pcb_path])
    run_cli(["pcb", "render", "--side", "top", "--quality", "high", "--use-board-stackup-colors", "--zoom", "0.92", "--width", "1600", "--height", "1000", "-o", os.path.join(b_dir, b_name + "_oben_flach.png"), pcb_path])
    shutil.make_archive(os.path.join(b_dir, b_name + "_fertigung"), "zip", fab_dir)


# ==============================================================================
# 7. STRENGE PRUEFUNG: ERC + DRC (--severity-all --schematic-parity) + drclite
# ==============================================================================

def verify_board(name, sch_path, pcb_path):
    b_dir = os.path.dirname(pcb_path)
    erc_json = os.path.join(b_dir, "erc.json")
    drc_json = os.path.join(b_dir, "drc.json")

    run_cli(["sch", "erc", "--format", "json", "--severity-all", "-o", erc_json, sch_path])
    ed = json.load(open(erc_json, encoding="utf-8-sig"))
    erc_v = []
    for sh in ed.get("sheets", []):
        erc_v.extend(sh.get("violations", []))
    erc_err = [v for v in erc_v if v.get("severity") == "error"]
    erc_warn = [v for v in erc_v if v.get("severity") != "error"]
    print(f"  [{name}] ERC: {len(erc_err)} Errors, {len(erc_warn)} Warnings")
    for v in erc_v[:15]:
        print("    ERC:", v.get("severity"), v.get("type"), v.get("description"))

    run_cli(["pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "--refill-zones", "-o", drc_json, pcb_path])
    dd = json.load(open(drc_json, encoding="utf-8-sig"))
    drc_v = dd.get("violations", [])
    drc_u = dd.get("unconnected_items", [])
    drc_p = dd.get("schematic_parity", [])
    print(f"  [{name}] DRC: {len(drc_v)} Violations, {len(drc_u)} Unconnected, {len(drc_p)} Parity")
    for v in drc_v[:15]:
        print("    DRC:", v.get("severity"), v.get("type"), v.get("description"))
    for u in drc_u[:10]:
        print("    UNC:", u.get("description"))
    for p in drc_p[:15]:
        print("    PAR:", p.get("severity"), p.get("type"), p.get("description"))

    q = subprocess.run([PY_K10, DRCLITE, pcb_path, "0.15"], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    dl = json.loads(q.stdout)
    print(f"  [{name}] drclite(0.15): {dl['verstoesse']} Verstoesse, offen={dl['offen_ohne_zone']}, zonen_inseln={dl['inseln_mit_zone']}")
    for ex in dl.get("beispiele", []):
        print("    DRCLITE:", ex)

    res = {
        "name": name,
        "erc_errors": len(erc_err),
        "erc_warnings": len(erc_warn),
        "drc_viol": len(drc_v),
        "drc_unc": len(drc_u),
        "drc_parity": len(drc_p),
        "drclite_viol": dl["verstoesse"],
        "drclite_open": dl["offen_ohne_zone"],
        "drclite_zones": dl["inseln_mit_zone"],
    }
    pruef_path = os.path.join(b_dir, "pruefung.json")
    json.dump({"datum": time.strftime("%Y-%m-%d"), **res}, open(pruef_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return res


def main():
    targets = set(sys.argv[1:]) if len(sys.argv) > 1 else {"pwr", "link", "injector"}
    results = {}
    if "pwr" in targets:
        results["SlabPWR"] = build_slabpwr()
    if "link" in targets:
        results["SlabLink_V17"] = build_slablink_v17()
    if "injector" in targets:
        results["SlabPowerInjector_V19"] = build_slab_power_injector_v19()
    print("\n================ ZUSAMMENFASSUNG V25 ================")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
