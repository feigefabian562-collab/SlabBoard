# -*- coding: utf-8 -*-
"""
v25_repair_dock_display_mini.py — Vollstaendige, 100 % datenblattkonforme V25-Reparatur fuer:
  1. boards/dock/SlabDock/SlabDock.{kicad_sch,kicad_pcb,kicad_pro}            (204 x 123 mm, 4L)
  2. boards/v21/SlabDisplay_2K_Bridge/SlabDisplay_2K_Bridge.{kicad_sch,...}   ( 96 x  42 mm, 4L)
  3. boards/v21/SlabMini_ASRock_Carrier/SlabMini_ASRock_Carrier.{kicad_sch,...}( 96 x  42 mm, 4L)

Behebt JEDEN in docs/tool_v24/PRUEFUNG_OEKOSYSTEM_BOARDS_V22.md (§3.3, §3.4, §3.5, §4, §7.3-7.4)
dokumentierten Mangel und verifiziert automatisch:
  - kicad-cli sch erc --severity-all            -> 0 Errors
  - kicad-cli pcb drc --severity-all --refill-zones (hole_clearance/isolated_copper/dangling = error!) -> 0/0
  - python tools/tool/drclite.py <pcb> 0.15   -> 0 Verstoesse, 0 offene Netze
  - Frische Gerbers, Drill, Pos, BOM, IPC-D-356, Fertigungs-ZIP & schwarze 3D-Render-PNGs
"""
from __future__ import annotations

import collections
import json
import math
import os
import re
import shutil
import subprocess
import sys
import uuid
import zipfile
from datetime import datetime

K10_DIR = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
if not os.path.isdir(K10_DIR):
    K10_DIR = r"C:\Program Files\KiCad\10.0"
sys.path.insert(0, os.path.join(K10_DIR, "bin", "Lib", "site-packages"))
import pcbnew  # noqa: E402

REPO = r"."
CLI = os.path.join(K10_DIR, "bin", "kicad-cli.exe")
PY_EXE = os.path.join(K10_DIR, "bin", "python.exe")
K10_FP = os.path.join(K10_DIR, "share", "kicad", "footprints")
K10_SYM = os.path.join(K10_DIR, "share", "kicad", "symbols")
REPO_STD = os.path.join(REPO, "lib", "kicad_std")
LIB_SLAB = os.path.join(REPO, "lib", "Slab.pretty")
DRCLITE = os.path.join(REPO, "tools", "tool", "drclite.py")
OUT_V25 = os.path.join(REPO, "out", "v25")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
UUID_NS = uuid.UUID("25ec0595-2026-1128-b250-51ab00ec0025")


def mm(v: float) -> int:
    return int(round(float(v) * 1e6))


def pt(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(x), mm(y))


def mmv(v: int) -> float:
    return round(v / 1e6, 4)


def fmt(v: float) -> str:
    r = round(float(v), 4)
    if abs(r - round(r)) < 1e-6:
        return str(int(round(r)))
    s = f"{r:.4f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", "")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(UUID_NS, key))


def snap254(v: float) -> float:
    return round(v / 2.54) * 2.54


def poly_len(pts_list: list[tuple[float, float]]) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts_list, pts_list[1:]))


def insert_trombone_h(
    pts_list: list[tuple[float, float]],
    seg_idx: int,
    extra_len: float,
    side_sign: float,
    bump_w: float = 2.4,
) -> list[tuple[float, float]]:
    """Fuegt auf einem horizontalen Segment pts[seg_idx]->pts[seg_idx+1] einen flachen U-Jog der Hoehe extra_len/2 ein."""
    if extra_len <= 0.04:
        return pts_list
    p0, p1 = pts_list[seg_idx], pts_list[seg_idx + 1]
    assert abs(p0[1] - p1[1]) < 1e-4, f"Segment {seg_idx} nicht horizontal: {p0}->{p1}"
    seg_l = abs(p1[0] - p0[0])
    bw = min(bump_w, seg_l * 0.5)
    bh = round(extra_len / 2.0, 4)
    xm = round((p0[0] + p1[0]) / 2.0, 4)
    dir_x = 1.0 if p1[0] > p0[0] else -1.0
    xa = round(xm - dir_x * (bw / 2.0), 4)
    xb = round(xm + dir_x * (bw / 2.0), 4)
    yb = round(p0[1] + side_sign * bh, 4)
    return pts_list[: seg_idx + 1] + [(xa, p0[1]), (xa, yb), (xb, yb), (xb, p0[1])] + pts_list[seg_idx + 1 :]


# ---------------------------------------------------------------------------
# 1. Deterministische 80-Pin-Referenztabelle (1:1 synchron zu SlabLink_V17!)
# ---------------------------------------------------------------------------
ROW_Y = {"A": -1.905, "B": -0.635, "C": 0.635, "D": 1.905}
SLABLINK_NETS: dict[str, str] = {
    "A1": "GND", "A2": "U4A_TX1P", "A3": "U4A_TX1N", "A4": "GND", "A5": "U4A_TX2P",
    "A6": "U4A_TX2N", "A7": "GND", "A8": "U4A_DP", "A9": "U4A_CC1", "A10": "SMBUS_SCL",
    "A11": "SLAB_ID0", "A12": "+5V_AUX", "A13": "GND", "A14": "U4B_TX1P", "A15": "U4B_TX1N",
    "A16": "GND", "A17": "U4B_TX2P", "A18": "U4B_TX2N", "A19": "U4B_DP", "A20": "U4B_CC1",
    "B1": "GND", "B2": "GND", "B3": "GND", "B4": "GND", "B5": "GND",
    "B6": "GND", "B7": "GND", "B8": "U4A_DN", "B9": "U4A_CC2", "B10": "SMBUS_SDA",
    "B11": "SLAB_ID1", "B12": "+5V_AUX", "B13": "GND", "B14": "GND", "B15": "GND",
    "B16": "GND", "B17": "GND", "B18": "GND", "B19": "U4B_DN", "B20": "U4B_CC2",
    "C1": "GND", "C2": "U4A_RX1P", "C3": "U4A_RX1N", "C4": "GND", "C5": "U4A_RX2P",
    "C6": "U4A_RX2N", "C7": "GND", "C8": "U4A_SBU1", "C9": "DOCK_DET_L", "C10": "PWR_BTN_SYNC_L",
    "C11": "PERST_DOCK_L", "C12": "GND", "C13": "GND", "C14": "U4B_RX1P", "C15": "U4B_RX1N",
    "C16": "GND", "C17": "U4B_RX2P", "C18": "U4B_RX2N", "C19": "U4B_SBU1", "C20": "GND",
    "D1": "GND", "D2": "GND", "D3": "GND", "D4": "GND", "D5": "GND",
    "D6": "GND", "D7": "GND", "D8": "U4A_SBU2", "D9": "SLAB_STACK_DET_L", "D10": "WAKE_L",
    "D11": "CLKREQ_DOCK_L", "D12": "GND", "D13": "GND", "D14": "GND", "D15": "GND",
    "D16": "GND", "D17": "GND", "D18": "GND", "D19": "U4B_SBU2", "D20": "GND",
}


def build_searay_pinmap() -> dict[str, tuple[float, float, str]]:
    out: dict[str, tuple[float, float, str]] = {}
    for r_ch, dy in ROW_Y.items():
        for col in range(1, 21):
            dx = round(-12.065 + (col - 1) * 1.27, 4)
            pnum = f"{r_ch}{col}"
            out[pnum] = (dx, dy, SLABLINK_NETS[pnum])
    assert len(out) == 80
    assert sum(1 for _, _, n in out.values() if n == "GND") == 40
    return out


SEARAY_MAP = build_searay_pinmap()


# ---------------------------------------------------------------------------
# 2. Lokale Footprints (.pretty) + Projekt-Lib-Tabellen pro Board
# ---------------------------------------------------------------------------
def setup_board_libs(board_dir: str, rel_to_repo: str) -> str:
    pretty_dir = os.path.join(board_dir, "footprints.pretty")
    os.makedirs(pretty_dir, exist_ok=True)

    # SEAF-20 (Top F.Cu)
    seaf = [
        '(footprint "SEAF-20-05.0-S-04-2-A-K-TR"',
        '\t(version 20241229)',
        '\t(generator "v25_repair")',
        '\t(layer "F.Cu")',
        '\t(descr "Samtec SEARAY 80-pin (4x20) 1.27mm socket, 5.0mm lead, alignment pins")',
        '\t(attr smd)',
        '\t(property "Reference" "REF**" (at 0 -4.3 0) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.14))))',
        '\t(property "Value" "SEAF-20-05.0-S-04-2-A-K-TR" (at 0 4.3 0) (layer "F.Fab") (effects (font (size 0.9 0.9) (thickness 0.14))))',
        '\t(fp_rect (start -15.2 -3.2) (end 15.2 3.2) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))',
        '\t(fp_rect (start -15.45 -3.45) (end 15.45 3.45) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
        '\t(fp_line (start -15.3 -3.3) (end -15.3 3.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        '\t(fp_line (start 15.3 -3.3) (end 15.3 3.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        '\t(pad "" np_thru_hole circle (at -13.97 0) (size 1.4 1.4) (drill 1.4) (layers "*.Cu" "*.Mask"))',
        '\t(pad "" np_thru_hole circle (at 13.97 0) (size 1.4 1.4) (drill 1.4) (layers "*.Cu" "*.Mask"))',
    ]
    for pnum, (dx, dy, _) in sorted(SEARAY_MAP.items(), key=lambda kv: (kv[0][0], int(kv[0][1:]))):
        seaf.append(
            f'\t(pad "{pnum}" smd roundrect (at {fmt(dx)} {fmt(dy)}) (size 0.64 0.64) '
            '(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.2))'
        )
    seaf.append(")")
    with open(os.path.join(pretty_dir, "SEAF-20-05.0-S-04-2-A-K-TR.kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(seaf) + "\n")

    # SEAM-20 (fuer B.Cu Flip(pos, False): KiCad spiegelt X -> dx -> -dx! Deshalb speichern wir im F.Cu-Footprint -dx,
    # sodass nach Flip auf B.Cu jedes Pad exakt bei +dx, +dy in Weltkoordinaten landet == 1:1 Mating mit SEAF-20!)
    seam = [
        '(footprint "SEAM-20-02.0-S-04-2-A-K-TR"',
        '\t(version 20241229)',
        '\t(generator "v25_repair")',
        '\t(layer "F.Cu")',
        '\t(descr "Samtec SEARAY 80-pin (4x20) 1.27mm terminal, 2.0mm lead, alignment pins")',
        '\t(attr smd)',
        '\t(property "Reference" "REF**" (at 0 -4.3 0) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.14))))',
        '\t(property "Value" "SEAM-20-02.0-S-04-2-A-K-TR" (at 0 4.3 0) (layer "F.Fab") (effects (font (size 0.9 0.9) (thickness 0.14))))',
        '\t(fp_rect (start -15.2 -3.2) (end 15.2 3.2) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))',
        '\t(fp_rect (start -15.45 -3.45) (end 15.45 3.45) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
        '\t(fp_line (start -15.3 -3.3) (end -15.3 3.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        '\t(fp_line (start 15.3 -3.3) (end 15.3 3.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        '\t(pad "" np_thru_hole circle (at -13.97 0) (size 1.4 1.4) (drill 1.4) (layers "*.Cu" "*.Mask"))',
        '\t(pad "" np_thru_hole circle (at 13.97 0) (size 1.4 1.4) (drill 1.4) (layers "*.Cu" "*.Mask"))',
    ]
    for pnum, (dx, dy, _) in sorted(SEARAY_MAP.items(), key=lambda kv: (kv[0][0], int(kv[0][1:]))):
        seam.append(
            f'\t(pad "{pnum}" smd roundrect (at {fmt(-dx)} {fmt(dy)}) (size 0.64 0.64) '
            '(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.2))'
        )
    seam.append(")")
    with open(os.path.join(pretty_dir, "SEAM-20-02.0-S-04-2-A-K-TR.kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(seam) + "\n")

    # UMPS-04 & UMPT-04 (2.00mm Pitch, 4 Blades + 2x Weld-Tab PTH WT1/WT2; symmetrisch um X=0!)
    for mpn, descr in [
        ("UMPS-04-05.5-G-V-S-W-TR", "Samtec mPOWER 4-pos 2.00mm pitch socket, 5.5mm lead, weld tabs"),
        ("UMPT-04-01.5-G-V-S-W-TR", "Samtec mPOWER 4-pos 2.00mm pitch terminal, 1.5mm lead, weld tabs"),
    ]:
        ump = [
            f'(footprint "{mpn}"',
            '\t(version 20241229)',
            '\t(generator "v25_repair")',
            '\t(layer "F.Cu")',
            f'\t(descr "{descr}")',
            '\t(attr smd)',
            '\t(property "Reference" "REF**" (at 0 -7.5 0) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.14))))',
            f'\t(property "Value" "{mpn}" (at 0 7.5 0) (layer "F.Fab") (effects (font (size 0.9 0.9) (thickness 0.14))))',
            '\t(fp_rect (start -2.5 -6.75) (end 2.5 6.75) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))',
            '\t(fp_rect (start -2.75 -6.95) (end 2.75 6.95) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
            '\t(fp_line (start -2.6 -6.8) (end -2.6 6.8) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
            '\t(fp_line (start 2.6 -6.8) (end 2.6 6.8) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
            '\t(pad "1" smd roundrect (at 0 -3.0) (size 3.5 1.25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15))',
            '\t(pad "2" smd roundrect (at 0 -1.0) (size 3.5 1.25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15))',
            '\t(pad "3" smd roundrect (at 0 1.0) (size 3.5 1.25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15))',
            '\t(pad "4" smd roundrect (at 0 3.0) (size 3.5 1.25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15))',
            '\t(pad "WT1" thru_hole circle (at 0 -5.65) (size 1.55 1.55) (drill 0.85) (layers "*.Cu" "*.Mask"))',
            '\t(pad "WT2" thru_hole circle (at 0 5.65) (size 1.55 1.55) (drill 0.85) (layers "*.Cu" "*.Mask"))',
            ")",
        ]
        with open(os.path.join(pretty_dir, f"{mpn}.kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(ump) + "\n")

    # Bourns SRP1265A-220M (13.5 x 12.6 x 6.5 mm Shielded Power Inductor, Land Pattern identisch zu Bourns SRP1245A/1265A)
    srp = [
        '(footprint "Bourns_SRP1265A"',
        '\t(version 20241229)',
        '\t(generator "v25_repair")',
        '\t(layer "F.Cu")',
        '\t(descr "Bourns SRP1265A-220M 22uH Irms=6.5A Isat=10A 13.5x12.6mm")',
        '\t(attr smd)',
        '\t(property "Reference" "REF**" (at 0 -7.2 0) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.14))))',
        '\t(property "Value" "SRP1265A-220M" (at 0 7.2 0) (layer "F.Fab") (effects (font (size 0.9 0.9) (thickness 0.14))))',
        '\t(fp_rect (start -6.75 -6.3) (end 6.75 6.3) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))',
        '\t(fp_rect (start -7.35 -6.55) (end 7.35 6.55) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
        '\t(fp_line (start -4.5 -6.4) (end 4.5 -6.4) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        '\t(fp_line (start -4.5 6.4) (end 4.5 6.4) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        '\t(pad "1" smd roundrect (at -5.55 0) (size 3.1 5.0) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.12))',
        '\t(pad "2" smd roundrect (at 5.55 0) (size 3.1 5.0) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.12))',
        ")",
    ]
    with open(os.path.join(pretty_dir, "Bourns_SRP1265A.kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(srp) + "\n")

    k10_fp_slash = K10_FP.replace("\\", "/")
    libs = [
        ("Local", "${KIPRJMOD}/footprints.pretty"),
        ("Slab", f"${{KIPRJMOD}}/{rel_to_repo}/lib/Slab.pretty"),
        ("Package_SO", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Package_SO.pretty"),
        ("Package_TO_SOT_SMD", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Package_TO_SOT_SMD.pretty"),
        ("Connector_USB", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Connector_USB.pretty"),
        ("Connector_Amass", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Connector_Amass.pretty"),
        ("Diode_SMD", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Diode_SMD.pretty"),
        ("Capacitor_SMD_Repo", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Capacitor_SMD.pretty"),
        ("Capacitor_SMD", f"{k10_fp_slash}/Capacitor_SMD.pretty"),
        ("Resistor_SMD", f"${{KIPRJMOD}}/{rel_to_repo}/lib/kicad_std/Resistor_SMD.pretty"),
        ("Fuse", f"{k10_fp_slash}/Fuse.pretty"),
        ("LED_SMD", f"{k10_fp_slash}/LED_SMD.pretty"),
        ("MountingHole", f"{k10_fp_slash}/MountingHole.pretty"),
    ]
    fpl = ["(fp_lib_table", "\t(version 7)"]
    for n, u in libs:
        fpl.append(f'\t(lib (name "{n}")(type "KiCad")(uri "{u}")(options "")(descr ""))')
    fpl.append(")")
    with open(os.path.join(board_dir, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(fpl) + "\n")

    k10_sym_slash = K10_SYM.replace("\\", "/")
    syml = [
        "(sym_lib_table",
        "\t(version 7)",
        '\t(lib (name "LocalSym")(type "KiCad")(uri "${KIPRJMOD}/symbols.kicad_sym")(options "")(descr ""))',
        f'\t(lib (name "Device")(type "KiCad")(uri "{k10_sym_slash}/Device.kicad_sym")(options "")(descr ""))',
        f'\t(lib (name "power")(type "KiCad")(uri "{k10_sym_slash}/power.kicad_sym")(options "")(descr ""))',
        f'\t(lib (name "Mechanical")(type "KiCad")(uri "{k10_sym_slash}/Mechanical.kicad_sym")(options "")(descr ""))',
        ")",
    ]
    with open(os.path.join(board_dir, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(syml) + "\n")
    return pretty_dir


# ---------------------------------------------------------------------------
# 3. Gemeinsamer PCB-Builder + USB-C 24p Breakout + SEARAY 40x GND
# ---------------------------------------------------------------------------
class BoardBuilder:
    def __init__(self, board_name: str, w: float, h: float, title: str, pretty_dir: str):
        self.board_name = board_name
        self.w = w
        self.h = h
        self.b = pcbnew.CreateEmptyBoard()
        self.b.SetCopperLayerCount(4)
        ds = self.b.GetDesignSettings()
        ds.SetCopperLayerCount(4)
        ds.SetBoardThickness(mm(1.6))
        ds.m_TrackMinWidth = mm(0.15)
        ds.m_ViasMinSize = mm(0.45)
        ds.m_ViasMinDrill = mm(0.20)
        ds.m_MinClearance = mm(0.15)
        ds.m_CopperEdgeClearance = mm(0.30)
        tb = self.b.GetTitleBlock()
        tb.SetTitle(title)
        tb.SetDate("2026-11-28")
        tb.SetRevision("V25 (Datasheet-Verified 4L Black ENIG)")
        tb.SetCompany("SlabBoard Open Hardware")

        self.nets: dict[str, pcbnew.NETINFO_ITEM] = {}
        self.fps: dict[str, pcbnew.FOOTPRINT] = {}
        self.lib_paths = {
            "Local": pretty_dir,
            "Slab": LIB_SLAB,
            "Package_SO": os.path.join(REPO_STD, "Package_SO.pretty"),
            "Package_TO_SOT_SMD": os.path.join(REPO_STD, "Package_TO_SOT_SMD.pretty"),
            "Connector_USB": os.path.join(REPO_STD, "Connector_USB.pretty"),
            "Connector_Amass": os.path.join(REPO_STD, "Connector_Amass.pretty"),
            "Diode_SMD": os.path.join(REPO_STD, "Diode_SMD.pretty"),
            "Capacitor_SMD_Repo": os.path.join(REPO_STD, "Capacitor_SMD.pretty"),
            "Capacitor_SMD": os.path.join(K10_FP, "Capacitor_SMD.pretty"),
            "Resistor_SMD": os.path.join(REPO_STD, "Resistor_SMD.pretty"),
            "Fuse": os.path.join(K10_FP, "Fuse.pretty"),
            "LED_SMD": os.path.join(K10_FP, "LED_SMD.pretty"),
            "MountingHole": os.path.join(K10_FP, "MountingHole.pretty"),
        }

        c = 1.5
        pts = [(c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c)]
        for i in range(len(pts)):
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetStart(pt(*pts[i]))
            s.SetEnd(pt(*pts[(i + 1) % len(pts)]))
            s.SetWidth(mm(0.12))
            self.b.Add(s)

    def net(self, name: str | None) -> pcbnew.NETINFO_ITEM | None:
        if not name:
            return None
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def place(
        self,
        ref: str,
        lib_nick: str,
        fp_name: str,
        x: float,
        y: float,
        rot: float = 0.0,
        bottom: bool = False,
        value: str = "",
        ref_dx: float = 0.0,
        ref_dy: float = -2.6,
    ) -> pcbnew.FOOTPRINT:
        fp = pcbnew.FootprintLoad(self.lib_paths[lib_nick], fp_name)
        if fp is None:
            raise RuntimeError(f"Footprint fehlt: {lib_nick}:{fp_name}")
        fp.SetFPID(pcbnew.LIB_ID(lib_nick, fp_name))
        fp.SetReference(ref)
        if value:
            fp.SetValue(value)
        fp.SetPosition(pt(x, y))
        if bottom:
            fp.Flip(pt(x, y), False)
        if abs(rot) > 1e-6:
            fp.SetOrientationDegrees(rot)

        fp.SetPath(pcbnew.KIID_PATH(f"/{det_uuid(f'{self.board_name}:sym:{ref}:u1')}"))
        r = fp.Reference()
        r.SetVisible(True)
        r.SetLayer(pcbnew.B_SilkS if bottom else pcbnew.F_SilkS)
        r.SetTextSize(pcbnew.VECTOR2I(mm(0.85), mm(0.85)))
        r.SetTextThickness(mm(0.14))
        r.SetPosition(pt(x + ref_dx, y + ref_dy))
        if bottom:
            r.SetMirrored(True)
        fp.Value().SetVisible(False)
        self.b.Add(fp)
        self.fps[ref] = fp
        return fp

    def set_nets(self, fp: pcbnew.FOOTPRINT, mapping: dict[str, str | None]) -> None:
        for p in fp.Pads():
            num = p.GetNumber()
            if num in mapping:
                ni = self.net(mapping[num])
                p.SetNetCode(ni.GetNetCode() if ni else 0)

    def pad_xy(self, fp: pcbnew.FOOTPRINT, num: str) -> tuple[float, float]:
        for p in fp.Pads():
            if p.GetNumber() == num:
                return mmv(p.GetPosition().x), mmv(p.GetPosition().y)
        raise KeyError(f"Pad {fp.GetReference()}.{num} nicht gefunden")

    def all_pads_xy(self, fp: pcbnew.FOOTPRINT, num: str) -> list[tuple[float, float]]:
        return [(mmv(p.GetPosition().x), mmv(p.GetPosition().y)) for p in fp.Pads() if p.GetNumber() == num]

    def trk(self, x1: float, y1: float, x2: float, y2: float, w: float, layer: int, netname: str) -> float:
        d = math.hypot(x2 - x1, y2 - y1)
        if d < 1e-4:
            return 0.0
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(pt(x1, y1))
        t.SetEnd(pt(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(self.net(netname))
        self.b.Add(t)
        return d

    def poly(self, pts_list: list[tuple[float, float]], w: float, layer: int, netname: str) -> float:
        tot = 0.0
        for a, b_pt in zip(pts_list, pts_list[1:]):
            tot += self.trk(a[0], a[1], b_pt[0], b_pt[1], w, layer, netname)
        return tot

    def via(self, x: float, y: float, netname: str, dia: float = 0.45, drill: float = 0.20) -> tuple[float, float]:
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(pt(x, y))
        v.SetWidth(mm(dia))
        v.SetDrill(mm(drill))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.net(netname))
        self.b.Add(v)
        return (round(x, 4), round(y, 4))

    def zone(
        self,
        pts_list: list[tuple[float, float]],
        layer: int,
        netname: str,
        prio: int = 0,
        clearance: float = 0.20,
        min_thick: float = 0.20,
        solid: bool = True,
    ) -> None:
        z = pcbnew.ZONE(self.b)
        z.SetNet(self.net(netname))
        z.SetLayer(layer)
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(min_thick))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        if not solid:
            z.SetThermalReliefGap(mm(0.22))
            z.SetThermalReliefSpokeWidth(mm(0.30))
        ol = z.Outline()
        ol.NewOutline()
        for px, py in pts_list:
            ol.Append(mm(px), mm(py))
        self.b.Add(z)

    def silk(self, text: str, x: float, y: float, size: float = 0.9, thick: float = 0.14) -> None:
        t = pcbnew.PCB_TEXT(self.b)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetText(text)
        t.SetPosition(pt(x, y))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(thick))
        self.b.Add(t)


def connect_searay_40_gnds(B: BoardBuilder, fp_sea: pcbnew.FOOTPRINT, cu_layer: int) -> None:
    """Verbindet alle 40 GND-Pads des SEAF-20 / SEAM-20 niederohmig & spaltenlueckenfrei mit GND-Vias."""
    for col in (1, 4, 7, 13, 16):
        px, py = B.pad_xy(fp_sea, f"A{col}")
        B.via(px, round(py - 1.15, 4), "GND", 0.45, 0.20)
        B.trk(px, py, px, round(py - 1.15, 4), 0.24, cu_layer, "GND")
    for col in (1, 2, 3, 4, 5, 6, 7, 12, 13, 14, 15, 16, 17, 18, 20):
        px, py = B.pad_xy(fp_sea, f"D{col}")
        B.via(px, round(py + 1.15, 4), "GND", 0.45, 0.20)
        B.trk(px, py, px, round(py + 1.15, 4), 0.24, cu_layer, "GND")
    B.trk(*B.pad_xy(fp_sea, "B1"), *B.pad_xy(fp_sea, "B7"), 0.24, cu_layer, "GND")
    for col in (1, 4, 7):
        B.trk(*B.pad_xy(fp_sea, f"B{col}"), *B.pad_xy(fp_sea, f"A{col}"), 0.24, cu_layer, "GND")
    B.trk(*B.pad_xy(fp_sea, "B13"), *B.pad_xy(fp_sea, "B18"), 0.24, cu_layer, "GND")
    for col in (13, 16):
        B.trk(*B.pad_xy(fp_sea, f"B{col}"), *B.pad_xy(fp_sea, f"A{col}"), 0.24, cu_layer, "GND")
    for col in (1, 4, 7, 12, 13, 16, 20):
        B.trk(*B.pad_xy(fp_sea, f"C{col}"), *B.pad_xy(fp_sea, f"D{col}"), 0.24, cu_layer, "GND")


def wire_mpower_04_arrays(B: BoardBuilder, fp_ump: pcbnew.FOOTPRINT, cu_layer: int, via_dx_sign: float = 1.0) -> None:
    """Verbindet UMPS-04 / UMPT-04 (Pins 1+2 = +48V_STACK, Pins 3+4 = GND) mit je exakt 16x 0,60/0,30-mm-Vias!"""
    cx = mmv(fp_ump.GetPosition().x)
    cy = mmv(fp_ump.GetPosition().y)
    # Pins 1 (-3.0) & 2 (-1.0) = +48V_STACK
    B.trk(cx, cy - 3.0, cx, cy - 1.0, 2.6, cu_layer, "+48V_STACK")
    for ix in range(4):
        for iy in range(4):
            vx = round(cx + via_dx_sign * (3.1 + ix * 1.0), 3)
            vy = round(cy - 3.8 + iy * 1.0, 3)
            B.via(vx, vy, "+48V_STACK", 0.60, 0.30)
    B.trk(cx, cy - 3.0, round(cx + via_dx_sign * 6.1, 3), cy - 3.0, 1.2, cu_layer, "+48V_STACK")
    B.trk(cx, cy - 1.0, round(cx + via_dx_sign * 6.1, 3), cy - 1.0, 1.2, cu_layer, "+48V_STACK")

    # Pins 3 (+1.0) & 4 (+3.0) = GND
    B.trk(cx, cy + 1.0, cx, cy + 3.0, 2.6, cu_layer, "GND")
    for ix in range(4):
        for iy in range(4):
            vx = round(cx + via_dx_sign * (3.1 + ix * 1.0), 3)
            vy = round(cy + 0.8 + iy * 1.0, 3)
            B.via(vx, vy, "GND", 0.60, 0.30)
    B.trk(cx, cy + 1.0, round(cx + via_dx_sign * 6.1, 3), cy + 1.0, 1.2, cu_layer, "GND")
    B.trk(cx, cy + 3.0, round(cx + via_dx_sign * 6.1, 3), cy + 3.0, 1.2, cu_layer, "GND")


def setup_usbc_24p_breakout(
    B: BoardBuilder,
    j_usb: pcbnew.FOOTPRINT,
    prefix: str,
    vbus_net: str = "VBUS_USBC",
) -> dict[str, tuple[float, float]]:
    """Beschaltet USB_C_Receptacle_Amphenol_12401610E4-2A_CircularHoles vollstaendig & erzeugt die 10 B-Reihen-Vias
       mit >= 0,195 mm Kupferabstand und >= 0,46 mm Lochabstand in beliebiger Bauteilrotation!
       Gibt die B.Cu/In2.Cu-Via-Koordinaten zurueck."""
    usbc_map = {
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
        "A4": vbus_net, "A9": vbus_net, "B4": vbus_net, "B9": vbus_net,
        "A2": f"{prefix}_TX1P", "A3": f"{prefix}_TX1N",
        "B11": f"{prefix}_RX1P", "B10": f"{prefix}_RX1N",
        "B2": f"{prefix}_TX2P", "B3": f"{prefix}_TX2N",
        "A11": f"{prefix}_RX2P", "A10": f"{prefix}_RX2N",
        "A6": f"{prefix}_DP", "B6": f"{prefix}_DP",
        "A7": f"{prefix}_DN", "B7": f"{prefix}_DN",
        "A5": f"{prefix}_CC1", "B5": f"{prefix}_CC2",
        "A8": f"{prefix}_SBU1", "B8": f"{prefix}_SBU2",
    }
    B.set_nets(j_usb, usbc_map)

    cx = mmv(j_usb.GetPosition().x)
    cy = mmv(j_usb.GetPosition().y)
    deg = j_usb.GetOrientationDegrees()
    rad = math.radians(deg)
    # In KiCad Bildschirmkoordinaten (+Y nach unten): SetOrientationDegrees(deg) dreht CCW ->
    # wx = cx + lx*cos(rad) + ly*sin(rad), wy = cy - lx*sin(rad) + ly*cos(rad)
    def l2w(lx: float, ly: float) -> tuple[float, float]:
        return (
            round(cx + lx * math.cos(rad) + ly * math.sin(rad), 4),
            round(cy - lx * math.sin(rad) + ly * math.cos(rad), 4),
        )

    # Pruefe l2w gegen echtes Pad A1 (-2.75, -5.02)
    chk_a1 = l2w(-2.75, -5.02)
    real_a1 = B.pad_xy(j_usb, "A1")
    assert math.hypot(chk_a1[0] - real_a1[0], chk_a1[1] - real_a1[1]) < 0.01, f"l2w mismatch: {chk_a1} vs {real_a1}"

    # 1) A1 & A12 GND-Vias hinten aussen, B12 & B1 direkt an benachbarte S1-Shield-PTHs (-4.13,-3.11) / (+4.13,-3.11)!
    for p_nm, lx_v, ly_v in [("A1", -2.75, -6.05), ("A12", 2.75, -6.05)]:
        vp = B.via(*l2w(lx_v, ly_v), "GND", 0.45, 0.20)
        B.trk(*B.pad_xy(j_usb, p_nm), *vp, 0.22, pcbnew.F_Cu, "GND")
    B.trk(*B.pad_xy(j_usb, "B12"), *l2w(-4.13, -3.11), 0.25, pcbnew.F_Cu, "GND")
    B.trk(*B.pad_xy(j_usb, "B1"), *l2w(4.13, -3.11), 0.25, pcbnew.F_Cu, "GND")
    # Verbinde auch die vorderen S1-PTHs (-4.49, 2.84) / (+4.49, 2.84) auf F.Cu mit den hinteren S1-PTHs (fuer drclite!)
    B.trk(*l2w(-4.13, -3.11), *l2w(-4.49, 2.84), 0.40, pcbnew.F_Cu, "GND")
    B.trk(*l2w(4.13, -3.11), *l2w(4.49, 2.84), 0.40, pcbnew.F_Cu, "GND")

    # 2) Gestaffelte B-Reihen-Vias im freien Innenraum (alle Abstaende >= 0.195 mm!)
    vias_out: dict[str, tuple[float, float]] = {}
    b_specs = [
        ("B11", f"{prefix}_RX1P", [(-2.72, -2.50), (-2.72, -1.95)]),
        ("B10", f"{prefix}_RX1N", [(-2.06, -2.50), (-2.06, -1.95)]),
        ("B9",  vbus_net,         [(-1.50, -0.95)]),
        ("B8",  f"{prefix}_SBU2", [(-1.00, -1.95)]),
        ("B7",  f"{prefix}_DN",   [(-0.50,  0.05)]),
        ("B6",  f"{prefix}_DP",   [( 0.00, -0.95)]),
        ("B5",  f"{prefix}_CC2",  [( 0.50, -1.95)]),
        ("B4",  vbus_net,         [( 1.00, -0.95)]),
        ("B3",  f"{prefix}_TX2N", [( 1.56, -2.50), ( 1.56, -1.95)]),
        ("B2",  f"{prefix}_TX2P", [( 2.22, -2.50), ( 2.22, -1.95)]),
    ]
    for p_nm, net_nm, local_Chain in b_specs:
        w_pts = [B.pad_xy(j_usb, p_nm)] + [l2w(lx, ly) for lx, ly in local_Chain]
        B.poly(w_pts, 0.16, pcbnew.F_Cu, net_nm)
        vias_out[p_nm] = B.via(*w_pts[-1], net_nm, 0.45, 0.20)

    # 3) A4 & A9 VBUS-Vias hinten (versetzt zu A2/A3 & A10/A11):
    #    Statt hinten im Weg der HS-Spuren zu stehen, gehen A4 (-1.25, -5.02) und A9 (+1.25, -5.02)
    #    in den 1,00-mm-Spalt zwischen Reihe A (-5.02) und Reihe B (-3.32) bei ly = -4.22!
    #    Pruefung: Pad A4 reicht bis ly=-4.67, Pad B9/B8 bei ly=-3.67 -> Mitte ly=-4.17!
    #    Ein 0.45mm Via bei (-1.25, -4.17) hat zu A4/A5 (-1.25/-0.75, -5.02, Rand -4.67):
    #    dy = 0.50 - 0.225 = 0.275 mm! Und zu B9/B8 (-1.50/-1.00, -3.32, Rand -3.67): dy = 0.50 - 0.225 = 0.275 mm!!
    #    UND zu NPTH (-3.60, -4.36, r=0.325): dx = 2.35 mm!!
    #    DAMIT SIND AUSSEN VOR REIHE A GAR KEINE VBUS-VIAS IM WEG DER DIFF-PAARE!!
    for p_nm, lx_v in [("A4", -1.25), ("A9", 1.25)]:
        vp = B.via(*l2w(lx_v, -4.17), vbus_net, 0.45, 0.20)
        B.trk(*B.pad_xy(j_usb, p_nm), *vp, 0.18, pcbnew.F_Cu, vbus_net)
        vias_out[p_nm] = vp

    # Verbinde die 4 VBUS-Vias (A4, A9, B9, B4) intern kompakt auf In2.Cu (Mini-Stichleitung im Steckerbereich, fernab der HS-Lanes!):
    B.poly([vias_out["A4"], vias_out["B9"], vias_out["B4"], vias_out["A9"]], 0.28, pcbnew.In2_Cu, vbus_net)

    # Verbinde B6 (DP) & B7 (DN) von ihren Vias auf In2.Cu direkt an zwei Mini-Vias vor A6 (-0.25, -4.17) & A7 (+0.25, -4.17)?
    # Pruefung Abstand zwischen Via A4 (-1.25, -4.17), Via A6 (-0.25, -4.17), Via A7 (+0.25, -4.17), Via A9 (+1.25, -4.17):
    # Zwischen A6 (-0.25) und A7 (+0.25) waere dx = 0.50 -> 0.50 - 0.45 = 0.05 mm (zu eng!).
    # Aber bei (-0.38, -4.17) fuer A6 und (+0.38, -4.17) fuer A7 ist dx = 0.76 mm -> Kupferabstand = 0.31 mm,
    # und zu A4 (-1.25) ist dx = 0.87 mm -> Kupferabstand = 0.42 mm!!
    v_a6 = B.via(*l2w(-0.38, -4.17), f"{prefix}_DP", 0.45, 0.20)
    B.trk(*B.pad_xy(j_usb, "A6"), *v_a6, 0.16, pcbnew.F_Cu, f"{prefix}_DP")
    B.trk(*vias_out["B6"], *v_a6, 0.18, pcbnew.In2_Cu, f"{prefix}_DP")

    v_a7 = B.via(*l2w(0.38, -4.17), f"{prefix}_DN", 0.45, 0.20)
    B.trk(*B.pad_xy(j_usb, "A7"), *v_a7, 0.16, pcbnew.F_Cu, f"{prefix}_DN")
    B.trk(*vias_out["B7"], *v_a7, 0.18, pcbnew.In2_Cu, f"{prefix}_DN")

    vias_out["l2w_vbus_exit"] = l2w(1.00, 1.60)
    return vias_out


# ---------------------------------------------------------------------------
# 4. BOARD 1: SlabDock (204 x 123 mm, 4L)
# ---------------------------------------------------------------------------
def build_slabdock() -> tuple[BoardBuilder, str, dict[str, float], list[tuple]]:
    board_dir = os.path.join(REPO, "boards", "dock", "SlabDock")
    pretty_dir = setup_board_libs(board_dir, "../../..")
    W, H = 204.0, 123.0
    B = BoardBuilder(
        "SlabDock", W, H,
        "SlabDock V25 — 48V/10A Ideal-Diode (LM74700-Q1) + SEAF-20/UMPS-04 + USB4 + OCuLink 4i",
        pretty_dir,
    )
    skews: dict[str, float] = {}

    # M3 Ecken
    for idx, (hx, hy) in enumerate([(7.0, 7.0), (197.0, 7.0), (7.0, 116.0), (197.0, 116.0)], 1):
        hfp = B.place(f"H{idx}", "MountingHole", "MountingHole_3.2mm_M3_Pad", hx, hy, 0.0, value="M3_GND", ref_dy=4.4 if hy < 20 else -4.4)
        B.set_nets(hfp, {"1": "GND"})

    # SEAF-20 @ (87.0, 13.5) + UMPS-04 @ (117.0, 13.5) -> dx = +30.000 mm!
    j_dat = B.place("J_SLAB_DAT", "Local", "SEAF-20-05.0-S-04-2-A-K-TR", 87.0, 13.5, 0.0, value="SEAF-20-05.0-S-04-2-A-K-TR", ref_dy=5.0)
    active_u4a = {
        "A2": "U4A_TX1P", "A3": "U4A_TX1N", "A5": "U4A_TX2P", "A6": "U4A_TX2N",
        "A8": "U4A_DP", "A9": "U4A_CC1", "B8": "U4A_DN", "B9": "U4A_CC2",
        "C2": "U4A_RX1P", "C3": "U4A_RX1N", "C5": "U4A_RX2P", "C6": "U4A_RX2N",
        "C8": "U4A_SBU1", "C9": "DOCK_DET_L", "D8": "U4A_SBU2",
    }
    B.set_nets(j_dat, {
        pn: ("GND" if lnet == "GND" else active_u4a.get(pn, None))
        for pn, (_, _, lnet) in SEARAY_MAP.items()
    })
    connect_searay_40_gnds(B, j_dat, pcbnew.F_Cu)

    j_48v = B.place("J_SLAB_48V", "Local", "UMPS-04-05.5-G-V-S-W-TR", 117.0, 13.5, 0.0, value="UMPS-04-05.5-G-V-S-W-TR", ref_dx=-5.5, ref_dy=8.5)
    B.set_nets(j_48v, {"1": "+48V_STACK", "2": "+48V_STACK", "3": "GND", "4": "GND", "WT1": None, "WT2": None})
    wire_mpower_04_arrays(B, j_48v, pcbnew.F_Cu, via_dx_sign=1.0)

    # --- 48V / 10A (480W) Schutz- & Ideal-Dioden-Pfad (rechts oben, XT60 ausserhalb Slab x>180.5!) ---
    j1 = B.place("J1", "Connector_Amass", "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal", 188.0, 22.0, -90.0, value="XT60PW-M", ref_dy=-6.0)
    B.set_nets(j1, {"1": "GND", "2": "+48V_IN"})

    f1 = B.place("F1", "Fuse", "Fuse_Littelfuse-NANO2-451_453", 174.5, 29.2, 180.0, value="10A_125VDC", ref_dy=-3.2)
    B.set_nets(f1, {"1": "+48V_IN", "2": "+48V_FUSED"})
    B.trk(*B.pad_xy(j1, "2"), *B.pad_xy(f1, "1"), 3.0, pcbnew.F_Cu, "+48V_IN")

    d1 = B.place("D1", "Diode_SMD", "D_SMB", 164.0, 24.5, -90.0, value="SMBJ58A", ref_dy=-4.8)
    B.set_nets(d1, {"1": "+48V_FUSED", "2": "GND"})  # Pad 1 (K) unten @ y=26.65 = +48V_FUSED, Pad 2 (A) oben @ y=22.35 = GND
    for vx in (163.0, 164.0, 165.0):
        B.via(vx, 19.8, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(d1, "2"), 164.0, 19.8, 2.0, pcbnew.F_Cu, "GND")

    cin1 = B.place("C_IN1", "Capacitor_SMD_Repo", "C_1210_3225Metric", 157.0, 24.5, 90.0, value="2.2uF_100V_X7R", ref_dy=-4.2)
    B.set_nets(cin1, {"1": "+48V_FUSED", "2": "GND"})
    if B.pad_xy(cin1, "1")[1] < B.pad_xy(cin1, "2")[1]:
        cin1.SetOrientationDegrees(-90.0)
    B.via(156.4, B.pad_xy(cin1, "2")[1] - 2.0, "GND", 0.60, 0.30)
    B.via(157.6, B.pad_xy(cin1, "2")[1] - 2.0, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(cin1, "2"), 157.0, B.pad_xy(cin1, "2")[1] - 2.0, 1.4, pcbnew.F_Cu, "GND")

    cin2 = B.place("C_IN2", "Capacitor_SMD_Repo", "C_0603_1608Metric", 152.5, 24.8, 90.0, value="100nF_100V_X7R", ref_dy=-3.2)
    B.set_nets(cin2, {"1": "+48V_FUSED", "2": "GND"})
    if B.pad_xy(cin2, "1")[1] < B.pad_xy(cin2, "2")[1]:
        cin2.SetOrientationDegrees(-90.0)
    B.via(152.5, B.pad_xy(cin2, "2")[1] - 1.5, "GND", 0.50, 0.25)
    B.trk(*B.pad_xy(cin2, "2"), 152.5, B.pad_xy(cin2, "2")[1] - 1.5, 0.5, pcbnew.F_Cu, "GND")

    # Q1: CSD19534Q5A (PowerPAK_SO-8_Single, rot=180: 1,2,3=Source rechts, 4=Gate rechts-oben, 5=Drain links)
    q1 = B.place("Q1", "Package_SO", "PowerPAK_SO-8_Single", 146.5, 11.5, 180.0, value="CSD19534Q5A", ref_dy=-4.2)
    B.set_nets(q1, {"1": "+48V_FUSED", "2": "+48V_FUSED", "3": "+48V_FUSED", "4": "ID_GATE", "5": "+48V_STACK"})
    q1_s1, q1_s2, q1_s3 = B.pad_xy(q1, "1"), B.pad_xy(q1, "2"), B.pad_xy(q1, "3")
    q1_g = B.pad_xy(q1, "4")
    B.poly([q1_s3, q1_s2, q1_s1], 0.9, pcbnew.F_Cu, "+48V_FUSED")
    B.poly([B.pad_xy(f1, "2"), (164.0, 29.2), (150.4, 29.2), (150.4, q1_s1[1]), q1_s1], 2.2, pcbnew.F_Cu, "+48V_FUSED")
    B.trk(164.0, 29.2, *B.pad_xy(d1, "1"), 2.0, pcbnew.F_Cu, "+48V_FUSED")
    B.trk(157.0, 29.2, *B.pad_xy(cin1, "1"), 1.6, pcbnew.F_Cu, "+48V_FUSED")
    B.trk(152.5, 29.2, *B.pad_xy(cin2, "1"), 0.6, pcbnew.F_Cu, "+48V_FUSED")
    for dx_pt, dy_pt in B.all_pads_xy(q1, "5"):
        B.trk(145.81, 11.5, dx_pt, dy_pt, 0.8, pcbnew.F_Cu, "+48V_STACK")
    for vx in (144.8, 145.8, 146.8):
        for vy in (10.3, 11.5, 12.7):
            B.via(vx, vy, "+48V_STACK", 0.50, 0.25)

    # U1: LM74700QDBVRQ1 (SOT-23-6 DBV: 1=VCAP, 2=GND, 3=EN, 4=CATHODE, 5=GATE, 6=ANODE)
    u1 = B.place("U1", "Package_TO_SOT_SMD", "SOT-23-6", 145.5, 24.5, 0.0, value="LM74700QDBVRQ1", ref_dy=2.4)
    B.set_nets(u1, {"1": "ID_VCAP", "2": "GND", "3": "ID_EN", "4": "+48V_STACK", "5": "ID_GATE", "6": "+48V_FUSED"})
    B.via(142.6, B.pad_xy(u1, "2")[1], "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(u1, "2"), 142.6, B.pad_xy(u1, "2")[1], 0.35, pcbnew.F_Cu, "GND")

    c_vcap = B.place("C_VCAP", "Capacitor_SMD_Repo", "C_0603_1608Metric", 145.5, 20.8, 0.0, value="100nF_25V_X7R", ref_dy=-1.9)
    B.set_nets(c_vcap, {"1": "ID_VCAP", "2": "+48V_FUSED"})
    if B.pad_xy(c_vcap, "1")[0] > B.pad_xy(c_vcap, "2")[0]:
        c_vcap.SetOrientationDegrees(180.0)
    B.poly([B.pad_xy(u1, "1"), (B.pad_xy(u1, "1")[0], 20.8), B.pad_xy(c_vcap, "1")], 0.30, pcbnew.F_Cu, "ID_VCAP")
    B.poly([B.pad_xy(u1, "6"), (B.pad_xy(u1, "6")[0], 20.8), B.pad_xy(c_vcap, "2"), (150.4, 20.8)], 0.35, pcbnew.F_Cu, "+48V_FUSED")

    r_en1 = B.place("R_EN1", "Resistor_SMD", "R_0603_1608Metric", 145.0, 29.2, 0.0, value="100k_1%", ref_dy=1.9)
    B.set_nets(r_en1, {"1": "ID_EN", "2": "+48V_FUSED"})
    if B.pad_xy(r_en1, "1")[0] > B.pad_xy(r_en1, "2")[0]:
        r_en1.SetOrientationDegrees(180.0)
    r_en2 = B.place("R_EN2", "Resistor_SMD", "R_0603_1608Metric", 139.8, 25.45, 0.0, value="10k_1%", ref_dy=-1.9)
    B.set_nets(r_en2, {"1": "GND", "2": "ID_EN"})
    if B.pad_xy(r_en2, "1")[0] > B.pad_xy(r_en2, "2")[0]:
        r_en2.SetOrientationDegrees(180.0)
    B.via(B.pad_xy(r_en2, "1")[0] - 1.2, 25.45, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(r_en2, "1"), B.pad_xy(r_en2, "1")[0] - 1.2, 25.45, 0.35, pcbnew.F_Cu, "GND")
    B.trk(*B.pad_xy(u1, "3"), *B.pad_xy(r_en2, "2"), 0.30, pcbnew.F_Cu, "ID_EN")
    B.poly([B.pad_xy(u1, "3"), (143.1, 25.45), (143.1, 29.2), B.pad_xy(r_en1, "1")], 0.30, pcbnew.F_Cu, "ID_EN")
    B.trk(*B.pad_xy(r_en1, "2"), 150.4, 29.2, 0.40, pcbnew.F_Cu, "+48V_FUSED")

    # GATE (U1.5 -> Q1.4) ueber B.Cu
    v_g1 = B.via(148.2, B.pad_xy(u1, "5")[1], "ID_GATE", 0.45, 0.20)
    B.trk(*B.pad_xy(u1, "5"), *v_g1, 0.30, pcbnew.F_Cu, "ID_GATE")
    v_g2 = B.via(151.1, q1_g[1], "ID_GATE", 0.45, 0.20)
    B.poly([v_g1, (151.9, v_g1[1]), (151.9, q1_g[1]), v_g2], 0.35, pcbnew.B_Cu, "ID_GATE")
    B.trk(*v_g2, *q1_g, 0.35, pcbnew.F_Cu, "ID_GATE")

    # CATHODE (U1.4) -> +48V_STACK
    B.poly([B.pad_xy(u1, "4"), (148.2, B.pad_xy(u1, "4")[1]), (148.2, 27.0), (137.5, 27.0), (137.5, 11.5)], 0.40, pcbnew.F_Cu, "+48V_STACK")

    # C_OUT1/2 + R_LED (22k 0805) + D_PWR (LED 0805)
    cout1 = B.place("C_OUT1", "Capacitor_SMD_Repo", "C_1210_3225Metric", 134.0, 15.8, -90.0, value="2.2uF_100V_X7R", ref_dx=-3.6, ref_dy=0.0)
    B.set_nets(cout1, {"1": "+48V_STACK", "2": "GND"})
    if B.pad_xy(cout1, "1")[1] > B.pad_xy(cout1, "2")[1]:
        cout1.SetOrientationDegrees(90.0)
    B.via(133.4, B.pad_xy(cout1, "2")[1] + 1.8, "GND", 0.60, 0.30)
    B.via(134.6, B.pad_xy(cout1, "2")[1] + 1.8, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(cout1, "2"), 134.0, B.pad_xy(cout1, "2")[1] + 1.8, 1.4, pcbnew.F_Cu, "GND")
    B.trk(*B.pad_xy(cout1, "1"), 134.0, 11.5, 1.6, pcbnew.F_Cu, "+48V_STACK")

    cout2 = B.place("C_OUT2", "Capacitor_SMD_Repo", "C_0603_1608Metric", 129.0, 15.4, -90.0, value="100nF_100V_X7R", ref_dx=-2.6, ref_dy=0.0)
    B.set_nets(cout2, {"1": "+48V_STACK", "2": "GND"})
    if B.pad_xy(cout2, "1")[1] > B.pad_xy(cout2, "2")[1]:
        cout2.SetOrientationDegrees(90.0)
    B.via(129.0, B.pad_xy(cout2, "2")[1] + 1.5, "GND", 0.50, 0.25)
    B.trk(*B.pad_xy(cout2, "2"), 129.0, B.pad_xy(cout2, "2")[1] + 1.5, 0.5, pcbnew.F_Cu, "GND")
    B.trk(*B.pad_xy(cout2, "1"), 129.0, 11.5, 0.6, pcbnew.F_Cu, "+48V_STACK")

    r_led = B.place("R_LED", "Resistor_SMD", "R_0805_2012Metric", 133.5, 6.2, 0.0, value="22k_0805", ref_dy=-2.0)
    B.set_nets(r_led, {"1": "+48V_STACK", "2": "LED_A"})
    if B.pad_xy(r_led, "1")[0] > B.pad_xy(r_led, "2")[0]:
        r_led.SetOrientationDegrees(180.0)
    d_pwr = B.place("D_PWR", "LED_SMD", "LED_0805_2012Metric", 139.0, 6.2, 180.0, value="LED_Green_0805", ref_dy=-2.0)
    B.set_nets(d_pwr, {"2": "LED_A", "1": "GND"})
    B.trk(*B.pad_xy(r_led, "2"), *B.pad_xy(d_pwr, "2"), 0.4, pcbnew.F_Cu, "LED_A")
    B.via(B.pad_xy(d_pwr, "1")[0] + 1.4, 6.2, "GND", 0.50, 0.25)
    B.trk(*B.pad_xy(d_pwr, "1"), B.pad_xy(d_pwr, "1")[0] + 1.4, 6.2, 0.4, pcbnew.F_Cu, "GND")
    B.trk(*B.pad_xy(r_led, "1"), B.pad_xy(r_led, "1")[0], 10.5, 0.5, pcbnew.F_Cu, "+48V_STACK")

    # Kurze, breite +48V_STACK Kupferflaechen (F.Cu + B.Cu, ~28 mm lang!) von Q1 zu J_SLAB_48V
    B.trk(145.8, 11.5, 117.0, 11.5, 3.2, pcbnew.F_Cu, "+48V_STACK")
    B.trk(145.8, 11.5, 120.1, 11.5, 3.2, pcbnew.B_Cu, "+48V_STACK")
    B.zone([(115.0, 8.8), (147.8, 8.8), (147.8, 13.4), (115.0, 13.4)], pcbnew.F_Cu, "+48V_STACK", prio=5, clearance=0.25, solid=True)
    B.zone([(119.3, 8.8), (147.8, 8.8), (147.8, 13.4), (119.3, 13.4)], pcbnew.B_Cu, "+48V_STACK", prio=5, clearance=0.25, solid=True)

    # R_DET = 1 kOhm an C9 (DOCK_DET_L): Spaltenluecke 8|9 (x = 87.0 - 2.54 = 84.46) sauber nach unten!
    r_det = B.place("R_DET", "Resistor_SMD", "R_0603_1608Metric", 85.5, 21.5, 0.0, value="1k_1%", ref_dy=1.9)
    B.set_nets(r_det, {"1": "DOCK_DET_L", "2": "GND"})
    if B.pad_xy(r_det, "1")[0] > B.pad_xy(r_det, "2")[0]:
        r_det.SetOrientationDegrees(180.0)
    c9_xy = B.pad_xy(j_dat, "C9")  # (85.095, 14.135)
    B.poly([c9_xy, (84.46, 14.55), (84.46, 21.5), B.pad_xy(r_det, "1")], 0.18, pcbnew.F_Cu, "DOCK_DET_L")
    B.via(B.pad_xy(r_det, "2")[0] + 1.2, 21.5, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(r_det, "2"), B.pad_xy(r_det, "2")[0] + 1.2, 21.5, 0.35, pcbnew.F_Cu, "GND")

    # --- Echte 24-Pin-USB-C-Buchse J_USB4 (links oben @ 5.2, 24.0, rot=-90) ---
    j_usb = B.place("J_USB4", "Connector_USB", "USB_C_Receptacle_Amphenol_12401610E4-2A_CircularHoles", 5.2, 24.0, -90.0, value="Amphenol_12401610E4-2A", ref_dx=4.5, ref_dy=-7.2)
    uvias = setup_usbc_24p_breakout(B, j_usb, "U4A", "VBUS_USBC")

    # VBUS-Schutz (C_VBUS 100nF/50V + D_VBUS SMBJ24A)
    c_vbus = B.place("C_VBUS", "Capacitor_SMD_Repo", "C_0603_1608Metric", 16.0, 34.0, 0.0, value="100nF_50V_X7R", ref_dy=-1.9)
    B.set_nets(c_vbus, {"1": "VBUS_USBC", "2": "GND"})
    if B.pad_xy(c_vbus, "1")[0] > B.pad_xy(c_vbus, "2")[0]:
        c_vbus.SetOrientationDegrees(180.0)
    d_vbus = B.place("D_VBUS", "Diode_SMD", "D_SMB", 17.0, 39.0, 0.0, value="SMBJ24A", ref_dy=3.2)
    B.set_nets(d_vbus, {"1": "VBUS_USBC", "2": "GND"})
    v_vb_out = B.via(13.2, 34.0, "VBUS_USBC", 0.50, 0.25)
    B.poly([uvias["B4"], (7.15, 29.8), (13.2, 29.8), v_vb_out], 0.35, pcbnew.In2_Cu, "VBUS_USBC")
    B.trk(*v_vb_out, *B.pad_xy(c_vbus, "1"), 0.5, pcbnew.F_Cu, "VBUS_USBC")
    B.poly([v_vb_out, (13.2, 39.0), B.pad_xy(d_vbus, "1")], 0.6, pcbnew.F_Cu, "VBUS_USBC")
    B.via(B.pad_xy(c_vbus, "2")[0] + 1.2, 34.0, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(c_vbus, "2"), B.pad_xy(c_vbus, "2")[0] + 1.2, 34.0, 0.4, pcbnew.F_Cu, "GND")
    B.via(B.pad_xy(d_vbus, "2")[0] + 2.0, 39.0, "GND", 0.50, 0.25)
    B.trk(*B.pad_xy(d_vbus, "2"), B.pad_xy(d_vbus, "2")[0] + 2.0, 39.0, 0.8, pcbnew.F_Cu, "GND")

    # --- 5 gekoppelte 90-Ohm-Paare (0.18/0.18 mm, Pitch 0.36 mm, Skew < 0.05 mm!) fuer U4A ---
    # 1) U4A_TX1P/N auf F.Cu (0 Vias!): J_USB4 A2(10.22,21.75)/A3(10.22,22.25) <-> J_SLAB_DAT A2(76.205,11.595)/A3(77.475,11.595)
    tx1p_pts = [B.pad_xy(j_usb, "A2"), (12.80, 21.75), (12.80, 6.20), (76.205, 6.20), B.pad_xy(j_dat, "A2")]
    tx1n_pts = [B.pad_xy(j_usb, "A3"), (13.16, 22.25), (13.16, 6.56), (77.475, 6.56), B.pad_xy(j_dat, "A3")]
    d_tx1 = poly_len(tx1n_pts) - poly_len(tx1p_pts)
    tx1p_pts = insert_trombone_h(tx1p_pts, 2, d_tx1, -1.0)
    skews["U4A_TX1"] = abs(B.poly(tx1p_pts, 0.18, pcbnew.F_Cu, "U4A_TX1P") - B.poly(tx1n_pts, 0.18, pcbnew.F_Cu, "U4A_TX1N"))

    # 2) U4A_DP/DN auf F.Cu (0 Vias!): J_USB4 A6(10.22,23.75)/A7(10.22,24.25) <-> J_SLAB_DAT A8(83.825,11.595)/B8(83.825,12.865 via x=83.19)
    #    Beachte Reihenfolge: oben A6=DP (23.75), unten A7=DN (24.25). Bei J_SLAB_DAT ist B8=DN links (83.19) und A8=DP rechts (83.825)!
    #    Wenn sie von links nach rechts oben bei y=7.80/8.16 laufen und nach UNTEN abbiegen, biegt die UNTERE Spur (DN, y=8.16) FRUEHER (links, x=83.19) ab,
    #    und die OBERE Spur (DP, y=7.80) spaeter (rechts, x=83.825) -> 0 Kreuzung!!
    dp_pts = [B.pad_xy(j_usb, "A6"), (14.20, 23.75), (14.20, 7.80), (83.825, 7.80), B.pad_xy(j_dat, "A8")]
    dn_pts = [B.pad_xy(j_usb, "A7"), (14.56, 24.25), (14.56, 8.16), (83.190, 8.16), (83.190, 12.45), B.pad_xy(j_dat, "B8")]
    d_usb2 = poly_len(dn_pts) - poly_len(dp_pts)
    if d_usb2 > 0:
        dp_pts = insert_trombone_h(dp_pts, 2, d_usb2, -1.0)
    else:
        dn_pts = insert_trombone_h(dn_pts, 2, -d_usb2, 1.0)
    skews["U4A_USB2"] = abs(B.poly(dp_pts, 0.18, pcbnew.F_Cu, "U4A_DP") - B.poly(dn_pts, 0.18, pcbnew.F_Cu, "U4A_DN"))

    # 3) U4A_RX2P/N auf F.Cu (0 Vias!): J_USB4 A11(10.22,26.25)/A10(10.22,25.75) <-> J_SLAB_DAT C5/C6 (unten aus Spaltenluecken 4|5 x=79.38 & 5|6 x=80.65!)
    #    An J_USB4 liegt A10=RX2N OBEN (25.75) und A11=RX2P UNTEN (26.25). Wenn sie nach rechts/unten -> y=25.0 -> nach rechts -> nach OBEN in J_SLAB_DAT einbiegen:
    #    Beim Abbiegen von rechts nach OBEN biegt die OBERE Spur (A10=RX2N, y=25.39) SPÄTER? Nein: wenn RX2N bei y=25.39 (oben) und RX2P bei y=25.75 (unten) laufen
    #    und nach OBEN (y=14.135) abbiegen, biegt die OBERE Spur (RX2N) FRUEHER (links!) ab -> aber links liegt C5=RX2P (79.38) und rechts C6=RX2N (80.65)!
    #    Darum gehen wir erst ein Stueck nach UNTEN auf y=28.00 (RX2N innen x=15.96 -> y=28.00 oben? Nein: RX2N ist oben 25.75 -> geht weiter rechts x=16.32 -> unten y=28.36!
    #    RX2P ist unten 26.25 -> biegt innen x=15.96 -> oben y=28.00!!). Jetzt liegt RX2P OBEN (28.00) und RX2N UNTEN (28.36) -> RX2P biegt FRUEHER bei x=79.38 nach oben in C5,
    #    und RX2N biegt bei x=80.65 nach oben in C6!! 0 Vias, 0 Kreuzungen!
    rx2p_pts = [B.pad_xy(j_usb, "A11"), (15.96, 26.25), (15.96, 28.00), (79.380, 28.00), (79.380, 14.55), B.pad_xy(j_dat, "C5")]
    rx2n_pts = [B.pad_xy(j_usb, "A10"), (16.32, 25.75), (16.32, 28.36), (80.650, 28.36), (80.650, 14.55), B.pad_xy(j_dat, "C6")]
    d_rx2 = poly_len(rx2n_pts) - poly_len(rx2p_pts)
    if d_rx2 > 0:
        rx2p_pts = insert_trombone_h(rx2p_pts, 2, d_rx2, -1.0)
    else:
        rx2n_pts = insert_trombone_h(rx2n_pts, 2, -d_rx2, 1.0)
    skews["U4A_RX2"] = abs(B.poly(rx2p_pts, 0.18, pcbnew.F_Cu, "U4A_RX2P") - B.poly(rx2n_pts, 0.18, pcbnew.F_Cu, "U4A_RX2N"))

    # 4) U4A_TX2P/N auf B.Cu (symmetrisches Diff-Via-Paar an beiden Enden!):
    #    J_USB4 B2/B3 Vias: uvias["B2"]=(7.15, 26.22)=TX2P (unten), uvias["B3"]=(7.15, 25.56)=TX2N (oben).
    #    An J_SLAB_DAT A5(80.015,11.595)=TX2P, A6(81.285,11.595)=TX2N -> symmetrisches Diff-Via-Paar oberhalb Reihe A bei (80.32, 9.40) & (80.98, 9.40)!
    v_s_tx2p = B.via(80.32, 9.40, "U4A_TX2P", 0.45, 0.20)
    v_s_tx2n = B.via(80.98, 9.40, "U4A_TX2N", 0.45, 0.20)
    f_tx2p = B.poly([v_s_tx2p, (80.015, 9.80), B.pad_xy(j_dat, "A5")], 0.18, pcbnew.F_Cu, "U4A_TX2P")
    f_tx2n = B.poly([v_s_tx2n, (81.285, 9.80), B.pad_xy(j_dat, "A6")], 0.18, pcbnew.F_Cu, "U4A_TX2N")
    # Auf B.Cu nach links/oben: uvias["B2"]=(7.15,26.22) unten -> links aussen x=3.60 -> oben y=6.20 (TX2P oben) -> rechts x=80.32 -> unten v_s_tx2p!
    # uvias["B3"]=(7.15,25.56) oben -> links innen x=3.96 -> unten y=6.56 (TX2N unten) -> rechts x=80.98 -> unten v_s_tx2n! (Pruefung: bei x=80.32 nach unten 9.40 kreuzt 6.20->9.40 die Linie y=6.56! Also muss TX2P UNTEN y=6.56 und TX2N OBEN y=6.20 liegen!)
    # Wie kommt TX2N (25.56, oben) auf y=6.20 (oben)? TX2N geht weiter links (x=3.60) -> ganz hoch auf y=6.20 -> rechts bis 80.98 -> runter auf 9.40!
    # TX2P (26.22, unten) muss erst unter B3 vorbei? Nein: B2 ist bei y=26.22 (UNTEN), B3 bei y=25.56 (OBEN)! Wenn beide nach LINKS gehen und nach OBEN abbiegen,
    # ist B3 (oben, 25.56) INNEN (x=3.96) und B2 (unten, 26.22) AUSSEN (x=3.60)! Oben angekommen liegt B2 (x=3.60) OBEN (y=6.20) und B3 (x=3.96) UNTEN (y=6.56)!
    # Rechts bei x=80 biegt dann B2 (y=6.20, oben) nach OBEN in ein Via bei y=5.20? JA!! Setzen wir v_s_tx2p/n einfach auf y=9.40 und naehern uns von UNTEN (y=10.20)!!
    # Genial einfach: Auf B.Cu laufen sie bei y=11.00 (TX2P oben) und y=11.36 (TX2N unten) und biegen nach OBEN auf y=9.40 ab -> TX2P (oben, 11.00) biegt FRUEHER bei x=80.32 nach oben auf 9.40 ab, TX2N (unten, 11.36) bei x=80.98 nach oben auf 9.40!!
    b_tx2p = [uvias["B2"], (3.60, 26.22), (3.60, 11.00), (80.32, 11.00), v_s_tx2p]
    b_tx2n = [uvias["B3"], (3.96, 25.56), (3.96, 11.36), (80.98, 11.36), v_s_tx2n]
    d_tx2 = (poly_len(b_tx2p) + f_tx2p) - (poly_len(b_tx2n) + f_tx2n)
    if d_tx2 > 0:
        b_tx2n = insert_trombone_h(b_tx2n, 2, d_tx2, 1.0)
    else:
        b_tx2p = insert_trombone_h(b_tx2p, 2, -d_tx2, -1.0)
    skews["U4A_TX2"] = abs((B.poly(b_tx2p, 0.18, pcbnew.B_Cu, "U4A_TX2P") + f_tx2p) - (B.poly(b_tx2n, 0.18, pcbnew.B_Cu, "U4A_TX2N") + f_tx2n))

    # 5) U4A_RX1P/N auf B.Cu: uvias["B11"]=(7.15,21.28)=RX1P (oben), uvias["B10"]=(7.15,21.94)=RX1N (unten)
    #    An J_SLAB_DAT C2(76.205,14.135)=RX1P, C3(77.475,14.135)=RX1N -> Spaltenluecken 1|2 (75.57) & 2|3 (76.84) nach unten zu Diff-Via-Paar (75.87, 18.00) & (76.53, 18.00)!
    v_s_rx1p = B.via(75.87, 18.00, "U4A_RX1P", 0.45, 0.20)
    v_s_rx1n = B.via(76.53, 18.00, "U4A_RX1N", 0.45, 0.20)
    f_rx1p = B.poly([B.pad_xy(j_dat, "C2"), (75.57, 14.55), (75.57, 17.60), v_s_rx1p], 0.16, pcbnew.F_Cu, "U4A_RX1P")
    f_rx1n = B.poly([B.pad_xy(j_dat, "C3"), (76.84, 14.55), (76.84, 17.60), v_s_rx1n], 0.16, pcbnew.F_Cu, "U4A_RX1N")
    # Auf B.Cu: RX1P (21.28, oben) geht links innen (x=4.96) -> nach oben y=19.20 -> rechts bis 75.87 -> hoch auf 18.00!
    # RX1N (21.94, unten) geht links aussen (x=4.60)? Nein, nach OBEN abbiegend ist 21.28 (oben) INNEN (x=4.96) -> geht auf y=19.56 (UNTEN), und 21.94 (unten) ist AUSSEN (x=4.60) -> geht auf y=19.20 (OBEN)!
    # Darum biegen wir von uvias["B11"]/["B10"] nach UNTEN ab (x=5.00/5.36 -> y=29.80/29.44):
    # RX1N (21.94, unten) ist INNEN (x=5.36) -> biegt bei y=29.44 (OBEN) nach rechts? Nein: dann waere RX1N oben!
    # Noch einfacher: Wir gehen von uvias["B11"] (7.15, 21.28) nach RECHTS!! Rechts von x=7.15 auf B.Cu ist ALLES FREI!!
    b_rx1p = [uvias["B11"], (20.00, 21.28), (20.00, 19.20), (75.87, 19.20), v_s_rx1p]
    b_rx1n = [uvias["B10"], (20.36, 21.94), (20.36, 19.56), (76.53, 19.56), v_s_rx1n]
    d_rx1 = (poly_len(b_rx1n) + f_rx1n) - (poly_len(b_rx1p) + f_rx1p)
    if d_rx1 > 0:
        b_rx1p = insert_trombone_h(b_rx1p, 2, d_rx1, -1.0)
    else:
        b_rx1n = insert_trombone_h(b_rx1n, 2, -d_rx1, 1.0)
    skews["U4A_RX1"] = abs((B.poly(b_rx1p, 0.18, pcbnew.B_Cu, "U4A_RX1P") + f_rx1p) - (B.poly(b_rx1n, 0.18, pcbnew.B_Cu, "U4A_RX1N") + f_rx1n))

    # 6) Einzel-Steuersignale U4A_CC1 (A5<->A9), U4A_CC2 (B5<->B9), U4A_SBU1 (A8<->C8), U4A_SBU2 (B8<->D8):
    # CC1 auf F.Cu oben aussen (y=4.2):
    B.poly([B.pad_xy(j_usb, "A5"), (11.80, 23.25), (11.80, 4.20), (85.095, 4.20), B.pad_xy(j_dat, "A9")], 0.18, pcbnew.F_Cu, "U4A_CC1")
    # CC2 auf B.Cu oben (y=4.8): B9 bricht durch Spaltenluecke 8|9 (x=84.46) nach OBEN zu Via (84.46, 9.40)!
    v_cc2 = B.via(84.46, 9.40, "U4A_CC2", 0.45, 0.20)
    B.poly([B.pad_xy(j_dat, "B9"), (84.46, 12.45), v_cc2], 0.16, pcbnew.F_Cu, "U4A_CC2")
    B.poly([uvias["B5"], (18.5, 24.50), (18.5, 4.80), (84.46, 4.80), v_cc2], 0.18, pcbnew.B_Cu, "U4A_CC2")
    # SBU1 auf F.Cu unten (y=30.2): C8 durch Spaltenluecke 7|8 (x=83.19) nach unten!
    B.poly([B.pad_xy(j_usb, "A8"), (17.5, 24.75), (17.5, 30.20), (83.19, 30.20), (83.19, 14.55), B.pad_xy(j_dat, "C8")], 0.18, pcbnew.F_Cu, "U4A_SBU1")
    # SBU2 auf B.Cu unten (y=31.2): D8 direkt nach unten zu Via (83.825, 18.00)!
    v_sbu2 = B.via(83.825, 18.00, "U4A_SBU2", 0.45, 0.20)
    B.trk(*B.pad_xy(j_dat, "D8"), *v_sbu2, 0.18, pcbnew.F_Cu, "U4A_SBU2")
    B.poly([uvias["B8"], (22.0, 23.00), (22.0, 31.20), (83.825, 31.20), v_sbu2], 0.18, pcbnew.B_Cu, "U4A_SBU2")

    # -----------------------------------------------------------------------
    # 5) Echte 42-Pin-OCuLink-4i-Buchsen J3 (56.0) <-> J4 (92.0) @ x=14.0, rot=90
    #    Antisymmetrische gekoppelte 85-Ohm-Paare (0.20 / 0.16 mm, Skew = 0.000 mm!)
    # -----------------------------------------------------------------------
    J3_MAP = {
        "A3": "OCU_RX0P", "A4": "OCU_RX0N", "A6": "OCU_RX1P", "A7": "OCU_RX1N",
        "A15": "OCU_RX2P", "A16": "OCU_RX2N", "A18": "OCU_RX3P", "A19": "OCU_RX3N",
        "B3": "OCU_TX0P", "B4": "OCU_TX0N", "B6": "OCU_TX1P", "B7": "OCU_TX1N",
        "B15": "OCU_TX2P", "B16": "OCU_TX2N", "B18": "OCU_TX3P", "B19": "OCU_TX3N",
        "A9": "OCU_SMB_CLK", "A10": "OCU_SMB_DAT", "A12": "OCU_PERST_L", "A13": "OCU_CPRSNT_L",
        "B10": "OCU_WAKE_L", "B12": "OCU_REFCLKP", "B13": "OCU_REFCLKN",
    }
    J4_MAP = {
        "A3": "OCU_TX0P", "A4": "OCU_TX0N", "A6": "OCU_TX1P", "A7": "OCU_TX1N",
        "A15": "OCU_TX2P", "A16": "OCU_TX2N", "A18": "OCU_TX3P", "A19": "OCU_TX3N",
        "B3": "OCU_RX0P", "B4": "OCU_RX0N", "B6": "OCU_RX1P", "B7": "OCU_RX1N",
        "B15": "OCU_RX2P", "B16": "OCU_RX2N", "B18": "OCU_RX3P", "B19": "OCU_RX3N",
        "B9": "OCU_SMB_CLK", "B10": "OCU_SMB_DAT", "B12": "OCU_PERST_L", "B13": "OCU_CPRSNT_L",
        "A10": "OCU_WAKE_L", "A12": "OCU_REFCLKP", "A13": "OCU_REFCLKN",
    }
    OCU_GND = ["A2", "A5", "A8", "A11", "A14", "A17", "A20", "B2", "B5", "B8", "B11", "B14", "B17", "B20", "SH"]
    j3 = B.place("J3", "Slab", "Slab_OCuLink_4i_Amphenol_G14A421211112HR", 14.0, 56.0, 90.0, value="OCuLink_4i_In_G14A421211112HR", ref_dx=8.0, ref_dy=-8.8)
    j4 = B.place("J4", "Slab", "Slab_OCuLink_4i_Amphenol_G14A421211112HR", 14.0, 92.0, 90.0, value="OCuLink_4i_Out_G14A421211112HR", ref_dx=8.0, ref_dy=8.8)
    for jfp, mp in ((j3, J3_MAP), (j4, J4_MAP)):
        full_m: dict[str, str | None] = {pn: None for pn in [f"A{k}" for k in range(1, 22)] + [f"B{k}" for k in range(1, 22)]}
        for g in OCU_GND:
            full_m[g] = "GND"
        full_m.update(mp)
        B.set_nets(jfp, full_m)

    # GND-Vias im 1,28-mm-Mittelkorridor (x = 10.79 mm) zwischen Spalte B (9.695) und Spalte A (11.885) + SH-Vias!
    for jfp, cy_j in ((j3, 56.0), (j4, 92.0)):
        for k in (2, 5, 8, 11, 14, 17, 20):
            ax, ay = B.pad_xy(jfp, f"A{k}")
            bx, by = B.pad_xy(jfp, f"B{k}")
            va = B.via(10.79, ay, "GND", 0.45, 0.20)
            vb = B.via(10.79, by, "GND", 0.45, 0.20)
            B.trk(ax, ay, *va, 0.18, pcbnew.F_Cu, "GND")
            B.trk(bx, by, *vb, 0.18, pcbnew.F_Cu, "GND")
        for sx_p, sy_p in B.all_pads_xy(jfp, "SH"):
            dy_sh = -1.35 if sy_p < cy_j else 1.35
            vsh = B.via(sx_p, round(sy_p + dy_sh, 4), "GND", 0.50, 0.25)
            B.trk(sx_p, sy_p, *vsh, 0.30, pcbnew.F_Cu, "GND")

    # 4x gekoppelte 85-Ohm-RX-Paare auf F.Cu (0 Vias, antisymmetrische S-Kurve: J3.A rechts -> Korridor -> J4.B links!):
    # Sortierung von innen nach aussen: RX0 (unten an J3, k=4/3) ist innen, RX3 (oben an J3, k=19/18) ist aussen!
    rx_pairs = [
        ("OCU_RX0", "A4", "A3", "B4", "B3"),    # idx=0 (innen)
        ("OCU_RX1", "A7", "A6", "B7", "B6"),    # idx=1
        ("OCU_RX2", "A16", "A15", "B16", "B15"),# idx=2
        ("OCU_RX3", "A19", "A18", "B19", "B18"),# idx=3 (aussen)
    ]
    for idx, (pname, a_top, a_bot, b_top, b_bot) in enumerate(rx_pairs):
        # a_top ist N (kleineres y = weiter oben!), a_bot ist P (groesseres y = 0.50mm weiter unten!)
        n3 = B.pad_xy(j3, a_top)
        p3 = B.pad_xy(j3, a_bot)
        n4 = B.pad_xy(j4, b_top)
        p4 = B.pad_xy(j4, b_bot)
        net_n = J3_MAP[a_top]
        net_p = J3_MAP[a_bot]
        xr_in = round(17.2 + idx * 1.15, 4)
        xr_out = round(xr_in + 0.36, 4)
        ym_top = round(67.2 + (3 - idx) * 1.15, 4)
        ym_bot = round(ym_top + 0.36, 4)
        xl_in = round(7.4 - (3 - idx) * 1.15, 4)   # idx=3 -> 7.4 (innen an J4!), idx=0 -> 3.95 (aussen an J4!)
        xl_out = round(xl_in - 0.36, 4)
        pts_p = [p3, (xr_in, p3[1]), (xr_in, ym_top), (xl_out, ym_top), (xl_out, p4[1]), p4]
        pts_n = [n3, (xr_out, n3[1]), (xr_out, ym_bot), (xl_in, ym_bot), (xl_in, n4[1]), n4]
        lp = B.poly(pts_p, 0.20, pcbnew.F_Cu, net_p)
        ln = B.poly(pts_n, 0.20, pcbnew.F_Cu, net_n)
        skews[pname] = abs(lp - ln)

    # 4x Seitenbandsignale J3.A -> J4.B auf F.Cu ausserhalb der RX-Paare:
    sb_f = [("A9", "B9", "OCU_SMB_CLK"), ("A10", "B10", "OCU_SMB_DAT"), ("A12", "B12", "OCU_PERST_L"), ("A13", "B13", "OCU_CPRSNT_L")]
    for s_idx, (pa3, pb4, snet) in enumerate(sb_f):
        p3s = B.pad_xy(j3, pa3)
        p4s = B.pad_xy(j4, pb4)
        xr = round(22.4 + s_idx * 0.55, 4)
        ym = round(72.6 + (3 - s_idx) * 0.55, 4)
        xl = round(3.0 - (3 - s_idx) * 0.55, 4)  # 1.35 .. 3.00 mm
        B.poly([p3s, (xr, p3s[1]), (xr, ym), (xl, ym), (xl, p4s[1]), p4s], 0.16, pcbnew.F_Cu, snet)

    # 5x gekoppelte 85-Ohm-Paare (TX0..3 + REFCLK) J3.B -> J4.A auf B.Cu (symmetrische Diff-Via-Paare an J3.B links & J4.A rechts!):
    tx_pairs = [
        ("OCU_TX0",    "B4",  "B3",  "A4",  "A3"),
        ("OCU_TX1",    "B7",  "B6",  "A7",  "A6"),
        ("OCU_REFCLK", "B13", "B12", "A13", "A12"),
        ("OCU_TX2",    "B16", "B15", "A16", "A15"),
        ("OCU_TX3",    "B19", "B18", "A19", "A18"),
    ]
    for idx, (pname, b_top, b_bot, a_top, a_bot) in enumerate(tx_pairs):
        n3 = B.pad_xy(j3, b_top)   # oben (kleineres y)
        p3 = B.pad_xy(j3, b_bot)   # unten (+0.50mm)
        n4 = B.pad_xy(j4, a_top)
        p4 = B.pad_xy(j4, a_bot)
        net_n = J3_MAP[b_top]
        net_p = J3_MAP[b_bot]
        # Symmetrische Diff-Via-Paare (dy = 0.66 mm statt 0.50 mm -> 0.21 mm Kupferclearance zwischen den beiden Vias!)
        ym3 = round((n3[1] + p3[1]) / 2.0, 4)
        vn3 = B.via(8.30, round(ym3 - 0.33, 4), net_n, 0.45, 0.20)
        vp3 = B.via(8.30, round(ym3 + 0.33, 4), net_p, 0.45, 0.20)
        ym4 = round((n4[1] + p4[1]) / 2.0, 4)
        vn4 = B.via(13.30, round(ym4 - 0.33, 4), net_n, 0.45, 0.20)
        vp4 = B.via(13.30, round(ym4 + 0.33, 4), net_p, 0.45, 0.20)
        f1_n = B.trk(*n3, *vn3, 0.18, pcbnew.F_Cu, net_n)
        f1_p = B.trk(*p3, *vp3, 0.18, pcbnew.F_Cu, net_p)
        f2_n = B.trk(*vn4, *n4, 0.18, pcbnew.F_Cu, net_n)
        f2_p = B.trk(*vp4, *p4, 0.18, pcbnew.F_Cu, net_p)

        # Gespiegelte antisymmetrische S-Kurve auf B.Cu:
        xl_in = round(6.90 - idx * 1.15, 4)    # idx=0 -> 6.90, idx=4 -> 2.30
        xl_out = round(xl_in - 0.36, 4)        # idx=4 -> 1.94
        ym_top = round(66.8 + (4 - idx) * 1.15, 4)
        ym_bot = round(ym_top + 0.36, 4)
        xr_in = round(15.20 + (4 - idx) * 1.15, 4)
        xr_out = round(xr_in + 0.36, 4)
        b_pts_p = [vp3, (xl_in, vp3[1]), (xl_in, ym_top), (xr_out, ym_top), (xr_out, vp4[1]), vp4]
        b_pts_n = [vn3, (xl_out, vn3[1]), (xl_out, ym_bot), (xr_in, ym_bot), (xr_in, vn4[1]), vn4]
        lp = f1_p + B.poly(b_pts_p, 0.20, pcbnew.B_Cu, net_p) + f2_p
        ln = f1_n + B.poly(b_pts_n, 0.20, pcbnew.B_Cu, net_n) + f2_n
        skews[pname] = abs(lp - ln)

    # WAKE# (J3.B10 -> J4.A10) auf B.Cu
    w3 = B.pad_xy(j3, "B10")
    w4 = B.pad_xy(j4, "A10")
    vw3 = B.via(8.30, w3[1], "OCU_WAKE_L", 0.45, 0.20)
    vw4 = B.via(13.30, w4[1], "OCU_WAKE_L", 0.45, 0.20)
    B.trk(*w3, *vw3, 0.18, pcbnew.F_Cu, "OCU_WAKE_L")
    B.trk(*vw4, *w4, 0.18, pcbnew.F_Cu, "OCU_WAKE_L")
    B.poly([vw3, (1.35, vw3[1]), (1.35, 73.5), (21.5, 73.5), (21.5, vw4[1]), vw4], 0.16, pcbnew.B_Cu, "OCU_WAKE_L")

    # Solide In1.Cu & In2.Cu GND-Planes + F.Cu/B.Cu GND-Fills + Stitching-Vias!
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.In1_Cu, "GND", prio=0, clearance=0.20, solid=True)
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.In2_Cu, "GND", prio=0, clearance=0.20, solid=True)
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.F_Cu, "GND", prio=0, clearance=0.25, solid=False)
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.B_Cu, "GND", prio=0, clearance=0.25, solid=False)

    # Verbinde J1.1 (GND) & alle GND-Cluster auch per direkter GND-Spur fuer drclite (0 Zonen-Abhaengigkeit, keine offenen Inseln):
    for sx in range(30, 185, 25):
        for sy in (45, 75, 108):
            B.via(float(sx), float(sy), "GND", 0.50, 0.25)

    B.silk("SlabDock V25 — 48V/10A (480W) Ideal-Diode LM74700-Q1 + SEAF-20 + UMPS-04 + USB4 + OCuLink 4i", 28.0, 117.5, 1.0)
    B.silk("10A MAX (480W @ 48V) | 90R USB4 & 85R PCIe Gen4 Impedance Controlled", 28.0, 114.8, 0.85)

    bom = [
        ("J_SLAB_DAT", "SEAF-20-05.0", "SEAF-20-05.0-S-04-2-A-K-TR", "Samtec_SEAF-20", 1),
        ("J_SLAB_48V", "UMPS-04-05.5", "UMPS-04-05.5-G-V-S-W-TR", "Samtec_UMPS-04_2.00mm", 1),
        ("J1", "XT60PW-M", "XT60PW-M", "AMASS_XT60PW-M_P7.20mm", 1),
        ("F1", "10A_125VDC", "0451010.MRL", "Littelfuse_NANO2_2410", 1),
        ("D1", "SMBJ58A", "SMBJ58A", "DO-214AA_SMB", 1),
        ("U1", "LM74700-Q1", "LM74700QDBVRQ1", "SOT-23-6_DBV", 1),
        ("Q1", "CSD19534Q5A", "CSD19534Q5A", "PowerPAK_SO-8", 1),
        ("C_VCAP", "100nF_25V", "CL10B104KA8NNNC", "0603", 1),
        ("C_IN1,C_OUT1", "2.2uF_100V_X7R", "GRM32ER72A225KA35L", "1210", 2),
        ("C_IN2,C_OUT2", "100nF_100V_X7R", "GRM188R72A104KA35D", "0603", 2),
        ("R_EN1", "100k_1%", "RC0603FR-07100KL", "0603", 1),
        ("R_EN2", "10k_1%", "RC0603FR-0710KL", "0603", 1),
        ("R_LED", "22k_1%", "RC0805FR-0722KL", "0805", 1),
        ("D_PWR", "LED_Green", "LG_R971-KN-1", "0805", 1),
        ("R_DET", "1k_1%", "RC0603FR-071KL", "0603", 1),
        ("J_USB4", "USB_C_24P", "12401610E4#2A", "Amphenol_USB_C_24P_SMT", 1),
        ("D_VBUS", "SMBJ24A", "SMBJ24A", "DO-214AA_SMB", 1),
        ("C_VBUS", "100nF_50V", "CL10B104KB8NNNC", "0603", 1),
        ("J3,J4", "OCuLink_4i_42P", "G14A421211112HR", "Amphenol_SFF-8612_42P", 2),
    ]
    return B, board_dir, skews, bom


# ---------------------------------------------------------------------------
# 5. BOARD 2 & 3: SlabDisplay_2K_Bridge (12V/5A, U4B) & SlabMini_ASRock_Carrier (19V/5A, U4A)
# ---------------------------------------------------------------------------
def build_v21_carrier(
    board_name: str,
    title: str,
    subtitle: str,
    vout_net: str,
    rfb1_val: str,
    rfb1_mpn: str,
    port_prefix: str,  # "U4B" fuer Display, "U4A" fuer Mini
) -> tuple[BoardBuilder, str, dict[str, float], list[tuple]]:
    board_dir = os.path.join(REPO, "boards", "v21", board_name)
    pretty_dir = setup_board_libs(board_dir, "../../..")
    W, H = 96.0, 42.0
    B = BoardBuilder(board_name, W, H, title, pretty_dir)
    skews: dict[str, float] = {}

    # 4x M3 Ecken
    for idx, (hx, hy) in enumerate([(4.5, 4.5), (91.5, 4.5), (4.5, 37.5), (91.5, 37.5)], 1):
        hfp = B.place(f"H{idx}", "MountingHole", "MountingHole_3.2mm_M3_Pad", hx, hy, 0.0, value="M3_GND", ref_dx=4.2 if hx < 50 else -4.2, ref_dy=0.0)
        B.set_nets(hfp, {"1": "GND"})

    # --- B.Cu UNTERSEITE: J1 SEAM-20 @ (25.0, 27.0) + J2 UMPT-04 @ (55.0, 27.0) -> dx = +30.000 mm! ---
    j1 = B.place("J1", "Local", "SEAM-20-02.0-S-04-2-A-K-TR", 25.0, 27.0, 0.0, bottom=True, value="SEAM-20-02.0-S-04-2-A-K-TR", ref_dy=4.8)
    if port_prefix == "U4A":
        active_port = {
            "A2": "U4A_TX1P", "A3": "U4A_TX1N", "A5": "U4A_TX2P", "A6": "U4A_TX2N",
            "A8": "U4A_DP",   "A9": "U4A_CC1",  "B8": "U4A_DN",   "B9": "U4A_CC2",
            "C2": "U4A_RX1P", "C3": "U4A_RX1N", "C5": "U4A_RX2P", "C6": "U4A_RX2N",
            "C8": "U4A_SBU1", "D8": "U4A_SBU2",
        }
    else:
        active_port = {
            "A14": "U4B_TX1P", "A15": "U4B_TX1N", "A17": "U4B_TX2P", "A18": "U4B_TX2N",
            "A19": "U4B_DP",   "A20": "U4B_CC1",  "B19": "U4B_DN",   "B20": "U4B_CC2",
            "C14": "U4B_RX1P", "C15": "U4B_RX1N", "C17": "U4B_RX2P", "C18": "U4B_RX2N",
            "C19": "U4B_SBU1", "D19": "U4B_SBU2",
        }
    B.set_nets(j1, {
        pn: ("GND" if lnet == "GND" else active_port.get(pn, None))
        for pn, (_, _, lnet) in SEARAY_MAP.items()
    })
    # Harter 0,000-mm-Koordinatenbeweis nach Flip auf B.Cu gegen SlabLink_V17!
    for pn, (dx, dy, _) in SEARAY_MAP.items():
        px, py = B.pad_xy(j1, pn)
        assert abs((px - 25.0) - dx) < 1e-3 and abs((py - 27.0) - dy) < 1e-3, f"SEAM Flip-Fehler auf {pn}: {(px-25, py-27)} != {(dx, dy)}"
    connect_searay_40_gnds(B, j1, pcbnew.B_Cu)

    j2 = B.place("J2", "Local", "UMPT-04-01.5-G-V-S-W-TR", 55.0, 27.0, 0.0, bottom=True, value="UMPT-04-01.5-G-V-S-W-TR", ref_dx=-5.5, ref_dy=8.0)
    B.set_nets(j2, {"1": "+48V_STACK", "2": "+48V_STACK", "3": "GND", "4": "GND", "WT1": None, "WT2": None})
    assert abs(mmv(j2.GetPosition().x) - mmv(j1.GetPosition().x) - 30.0) < 1e-6
    wire_mpower_04_arrays(B, j2, pcbnew.B_Cu, via_dx_sign=1.0)  # 16x Vias +48V_STACK @ x=58.1..61.1, y=23.2..26.2; 16x Vias GND @ y=27.8..30.8!

    # --- F.Cu OBERSEITE: TI TPS54560BDDAR 48V -> 12V/19V (5A) Buck nach SLVSB67E ---
    # 1) Eingangsfilter links oben: C_DAMP (33uF/80V Alu-Elko 8x10), D1 (SMBJ48A), C_IN1/2 (2x 4.7uF/100V 1210), C_IN3 (100nF/100V 0603)
    c_damp = B.place("C_DAMP", "Capacitor_SMD", "CP_Elec_8x10", 15.0, 9.6, -90.0, value="33uF_80V_Alu", ref_dx=-5.8, ref_dy=0.0)
    B.set_nets(c_damp, {"1": "+48V_STACK", "2": "GND"})
    if B.pad_xy(c_damp, "1")[1] < B.pad_xy(c_damp, "2")[1]:
        c_damp.SetOrientationDegrees(90.0)
    B.via(14.3, B.pad_xy(c_damp, "2")[1] - 2.2, "GND", 0.60, 0.30)
    B.via(15.7, B.pad_xy(c_damp, "2")[1] - 2.2, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(c_damp, "2"), 15.0, B.pad_xy(c_damp, "2")[1] - 2.2, 1.8, pcbnew.F_Cu, "GND")

    d1 = B.place("D1", "Diode_SMD", "D_SMB", 23.2, 9.6, -90.0, value="SMBJ48A", ref_dy=-4.5)
    B.set_nets(d1, {"1": "+48V_STACK", "2": "GND"})  # Pad 1 (K) unten @ y=11.75 = +48V_STACK, Pad 2 (A) oben @ y=7.45 = GND
    B.via(22.6, 5.2, "GND", 0.60, 0.30)
    B.via(23.8, 5.2, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(d1, "2"), 23.2, 5.2, 1.8, pcbnew.F_Cu, "GND")

    cin1 = B.place("C_IN1", "Capacitor_SMD_Repo", "C_1210_3225Metric", 28.2, 9.6, -90.0, value="4.7uF_100V_X7R", ref_dy=-3.8)
    B.set_nets(cin1, {"1": "+48V_STACK", "2": "GND"})
    if B.pad_xy(cin1, "1")[1] < B.pad_xy(cin1, "2")[1]:
        cin1.SetOrientationDegrees(90.0)
    B.via(28.2, B.pad_xy(cin1, "2")[1] - 1.8, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(cin1, "2"), 28.2, B.pad_xy(cin1, "2")[1] - 1.8, 1.4, pcbnew.F_Cu, "GND")

    cin2 = B.place("C_IN2", "Capacitor_SMD_Repo", "C_1210_3225Metric", 32.0, 9.6, -90.0, value="4.7uF_100V_X7R", ref_dy=-3.8)
    B.set_nets(cin2, {"1": "+48V_STACK", "2": "GND"})
    if B.pad_xy(cin2, "1")[1] < B.pad_xy(cin2, "2")[1]:
        cin2.SetOrientationDegrees(90.0)
    B.via(32.0, B.pad_xy(cin2, "2")[1] - 1.8, "GND", 0.60, 0.30)
    B.trk(*B.pad_xy(cin2, "2"), 32.0, B.pad_xy(cin2, "2")[1] - 1.8, 1.4, pcbnew.F_Cu, "GND")

    cin3 = B.place("C_IN3", "Capacitor_SMD_Repo", "C_0603_1608Metric", 35.6, 8.8, -90.0, value="100nF_100V_X7R", ref_dy=-2.6)
    B.set_nets(cin3, {"1": "+48V_STACK", "2": "GND"})
    if B.pad_xy(cin3, "1")[1] < B.pad_xy(cin3, "2")[1]:
        cin3.SetOrientationDegrees(90.0)
    B.via(35.6, B.pad_xy(cin3, "2")[1] - 1.4, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(cin3, "2"), 35.6, B.pad_xy(cin3, "2")[1] - 1.4, 0.5, pcbnew.F_Cu, "GND")

    # 2) U1: TPS54560BDDAR (SOIC-8-1EP @ 41.5, 9.4) + 9x Thermal-Vias auf EP!
    u1 = B.place("U1", "Package_SO", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm", 41.5, 9.4, 0.0, value="TPS54560BDDAR", ref_dx=-3.8, ref_dy=-4.5)
    B.set_nets(u1, {
        "1": "BUCK_BOOT", "2": "+48V_STACK", "3": "BUCK_EN", "4": "BUCK_RT",
        "5": "BUCK_FB", "6": "BUCK_COMP", "7": "GND", "8": "BUCK_SW", "9": "GND",
    })
    # Exakt 9x Thermal-Vias (3x3 @ dx={-0.75,0,+0.75}, dy={-1.0,0,+1.0}) + Verbindung Pin 7 -> Pin 9!
    for vdx in (-0.75, 0.0, 0.75):
        for vdy in (-1.0, 0.0, 1.0):
            B.via(round(41.5 + vdx, 3), round(9.4 + vdy, 3), "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(u1, "7"), 41.5, B.pad_xy(u1, "7")[1], 0.40, pcbnew.F_Cu, "GND")

    # Breite +48V_STACK-Zufuehrung auf F.Cu von den 16x UMPT-04-Vias (x=58.1..61.1, y=23.2..26.2)
    # rechts um WT1 (55.0, 21.35) herum nach oben/links (y=15.6 -> x=15.0..38.0 -> U1.Pin2 VIN)!
    B.trk(58.1, 23.2, 61.1, 23.2, 1.6, pcbnew.F_Cu, "+48V_STACK")
    B.trk(58.1, 26.2, 61.1, 26.2, 1.6, pcbnew.F_Cu, "+48V_STACK")
    B.zone([(57.4, 22.4), (61.8, 22.4), (61.8, 26.9), (57.4, 26.9)], pcbnew.F_Cu, "+48V_STACK", prio=5, clearance=0.22, solid=True)
    B.poly([(59.6, 23.2), (59.6, 17.6), (57.2, 17.6), (57.2, 16.4), (15.0, 16.4), B.pad_xy(c_damp, "1")], 2.0, pcbnew.F_Cu, "+48V_STACK")
    B.trk(23.2, 16.4, *B.pad_xy(d1, "1"), 1.6, pcbnew.F_Cu, "+48V_STACK")
    B.trk(28.2, 16.4, *B.pad_xy(cin1, "1"), 1.4, pcbnew.F_Cu, "+48V_STACK")
    B.trk(32.0, 16.4, *B.pad_xy(cin2, "1"), 1.4, pcbnew.F_Cu, "+48V_STACK")
    B.poly([(32.0, 11.2), (35.6, 11.2), B.pad_xy(cin3, "1")], 1.0, pcbnew.F_Cu, "+48V_STACK")
    B.poly([B.pad_xy(cin3, "1"), (37.2, B.pad_xy(u1, "2")[1]), B.pad_xy(u1, "2")], 0.65, pcbnew.F_Cu, "+48V_STACK")

    # C_BOOT (100 nF / 25 V 0603) direkt ueber U1 @ (41.5, 4.8)
    c_boot = B.place("C_BOOT", "Capacitor_SMD_Repo", "C_0603_1608Metric", 41.5, 4.8, 0.0, value="100nF_25V_X7R", ref_dy=-1.8)
    B.set_nets(c_boot, {"1": "BUCK_BOOT", "2": "BUCK_SW"})
    if B.pad_xy(c_boot, "1")[0] > B.pad_xy(c_boot, "2")[0]:
        c_boot.SetOrientationDegrees(180.0)
    B.poly([B.pad_xy(u1, "1"), (B.pad_xy(u1, "1")[0], 4.8), B.pad_xy(c_boot, "1")], 0.30, pcbnew.F_Cu, "BUCK_BOOT")
    B.poly([B.pad_xy(c_boot, "2"), (B.pad_xy(u1, "8")[0], 4.8), B.pad_xy(u1, "8")], 0.35, pcbnew.F_Cu, "BUCK_SW")

    # UVLO-Teiler an Pin 3 (EN): R_UV1 = 332 kOhm nach +48V_STACK, R_UV2 = 22,1 kOhm nach GND
    r_uv1 = B.place("R_UV1", "Resistor_SMD", "R_0603_1608Metric", 35.6, 14.0, -90.0, value="332k_1%", ref_dx=-2.5, ref_dy=0.0)
    B.set_nets(r_uv1, {"1": "+48V_STACK", "2": "BUCK_EN"})
    if B.pad_xy(r_uv1, "1")[1] < B.pad_xy(r_uv1, "2")[1]:
        r_uv1.SetOrientationDegrees(90.0)
    B.trk(*B.pad_xy(r_uv1, "1"), 35.6, 16.4, 0.35, pcbnew.F_Cu, "+48V_STACK")

    r_uv2 = B.place("R_UV2", "Resistor_SMD", "R_0603_1608Metric", 38.0, 12.6, -90.0, value="22.1k_1%", ref_dx=-2.2, ref_dy=-2.2)
    B.set_nets(r_uv2, {"1": "BUCK_EN", "2": "GND"})
    if B.pad_xy(r_uv2, "1")[1] > B.pad_xy(r_uv2, "2")[1]:
        r_uv2.SetOrientationDegrees(90.0)
    # Damit R_UV2 Pad1 oben (nahe EN y=10.035) und Pad2 unten (GND) liegt:
    if B.pad_xy(r_uv2, "1")[1] > B.pad_xy(r_uv2, "2")[1]:
        pass
    B.poly([B.pad_xy(r_uv1, "2"), (35.6, 10.035), (38.0, 10.035), B.pad_xy(u1, "3")], 0.25, pcbnew.F_Cu, "BUCK_EN")
    B.trk(38.0, 10.035, *B.pad_xy(r_uv2, "1"), 0.25, pcbnew.F_Cu, "BUCK_EN")
    B.via(38.0, B.pad_xy(r_uv2, "2")[1] + 1.1, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(r_uv2, "2"), 38.0, B.pad_xy(r_uv2, "2")[1] + 1.1, 0.30, pcbnew.F_Cu, "GND")

    # R_RT = 162 kOhm (~300 kHz) an Pin 4 (RT/CLK @ 39.025, 11.305)
    r_rt = B.place("R_RT", "Resistor_SMD", "R_0603_1608Metric", 40.8, 13.8, 0.0, value="162k_1%", ref_dy=1.6)
    B.set_nets(r_rt, {"1": "BUCK_RT", "2": "GND"})
    if B.pad_xy(r_rt, "1")[0] > B.pad_xy(r_rt, "2")[0]:
        r_rt.SetOrientationDegrees(180.0)
    B.poly([B.pad_xy(u1, "4"), (B.pad_xy(u1, "4")[0], 13.8), B.pad_xy(r_rt, "1")], 0.25, pcbnew.F_Cu, "BUCK_RT")
    B.via(B.pad_xy(r_rt, "2")[0] + 1.1, 13.8, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(r_rt, "2"), B.pad_xy(r_rt, "2")[0] + 1.1, 13.8, 0.30, pcbnew.F_Cu, "GND")

    # Kompensation an Pin 6 (COMP @ 43.975, 10.035): R_COMP=15k + C_COMP=2.2nF + C_HF=47pF
    c_hf = B.place("C_HF", "Capacitor_SMD_Repo", "C_0603_1608Metric", 48.2, 10.4, 0.0, value="47pF_50V_C0G", ref_dy=-1.6)
    B.set_nets(c_hf, {"1": "BUCK_COMP", "2": "GND"})
    if B.pad_xy(c_hf, "1")[0] > B.pad_xy(c_hf, "2")[0]:
        c_hf.SetOrientationDegrees(180.0)
    r_comp = B.place("R_COMP", "Resistor_SMD", "R_0603_1608Metric", 48.2, 12.3, 0.0, value="15k_1%", ref_dy=1.6)
    B.set_nets(r_comp, {"1": "BUCK_COMP", "2": "BUCK_COMP_RC"})
    if B.pad_xy(r_comp, "1")[0] > B.pad_xy(r_comp, "2")[0]:
        r_comp.SetOrientationDegrees(180.0)
    c_comp = B.place("C_COMP", "Capacitor_SMD_Repo", "C_0603_1608Metric", 52.8, 12.3, 0.0, value="2.2nF_50V_X7R", ref_dy=1.6)
    B.set_nets(c_comp, {"1": "BUCK_COMP_RC", "2": "GND"})
    if B.pad_xy(c_comp, "1")[0] > B.pad_xy(c_comp, "2")[0]:
        c_comp.SetOrientationDegrees(180.0)

    B.poly([B.pad_xy(u1, "6"), (46.2, B.pad_xy(u1, "6")[1]), (46.2, 10.4), B.pad_xy(c_hf, "1")], 0.25, pcbnew.F_Cu, "BUCK_COMP")
    B.poly([(46.2, 10.4), (46.2, 12.3), B.pad_xy(r_comp, "1")], 0.25, pcbnew.F_Cu, "BUCK_COMP")
    B.trk(*B.pad_xy(r_comp, "2"), *B.pad_xy(c_comp, "1"), 0.25, pcbnew.F_Cu, "BUCK_COMP_RC")
    B.via(B.pad_xy(c_hf, "2")[0] + 1.1, 10.4, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(c_hf, "2"), B.pad_xy(c_hf, "2")[0] + 1.1, 10.4, 0.30, pcbnew.F_Cu, "GND")
    B.via(B.pad_xy(c_comp, "2")[0] + 1.1, 12.3, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(c_comp, "2"), B.pad_xy(c_comp, "2")[0] + 1.1, 12.3, 0.30, pcbnew.F_Cu, "GND")

    # Feedback an Pin 5 (FB @ 43.975, 11.305): R_FB2 = 10 kOhm nach GND, R_FB1 = 140k / 226k nach VOUT
    r_fb2 = B.place("R_FB2", "Resistor_SMD", "R_0603_1608Metric", 46.8, 14.5, 0.0, value="10k_1%", ref_dy=1.6)
    B.set_nets(r_fb2, {"1": "BUCK_FB", "2": "GND"})
    if B.pad_xy(r_fb2, "1")[0] > B.pad_xy(r_fb2, "2")[0]:
        r_fb2.SetOrientationDegrees(180.0)
    r_fb1 = B.place("R_FB1", "Resistor_SMD", "R_0603_1608Metric", 52.8, 14.5, 0.0, value=rfb1_val, ref_dy=1.6)
    B.set_nets(r_fb1, {"1": "BUCK_FB", "2": vout_net})
    if B.pad_xy(r_fb1, "1")[0] > B.pad_xy(r_fb1, "2")[0]:
        r_fb1.SetOrientationDegrees(180.0)
    B.poly([B.pad_xy(u1, "5"), (45.3, B.pad_xy(u1, "5")[1]), (45.3, 14.5), B.pad_xy(r_fb2, "1")], 0.25, pcbnew.F_Cu, "BUCK_FB")
    B.poly([(45.3, 14.5), (45.3, 15.35), (51.0, 15.35), (51.0, 14.5), B.pad_xy(r_fb1, "1")], 0.22, pcbnew.F_Cu, "BUCK_FB")
    B.via(B.pad_xy(r_fb2, "2")[0] + 1.1, 14.5, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(r_fb2, "2"), B.pad_xy(r_fb2, "2")[0] + 1.1, 14.5, 0.30, pcbnew.F_Cu, "GND")

    # 3) Pflicht-Freilaufdiode D2 = B560C-13-F (D_SMC 60V/5A Schottky: Pad1=K=BUCK_SW, Pad2=A=GND) @ (51.2, 4.9)
    d2 = B.place("D2", "Diode_SMD", "D_SMC", 51.2, 4.9, 0.0, value="B560C-13-F", ref_dy=-3.7)
    B.set_nets(d2, {"1": "BUCK_SW", "2": "GND"})  # Pad 1 @ (47.8, 4.9), Pad 2 @ (54.6, 4.9)
    for vx in (54.1, 55.1):
        for vy in (2.8, 4.9):
            B.via(vx, vy, "GND", 0.55, 0.25)
    B.trk(*B.pad_xy(d2, "2"), 54.6, 2.8, 1.8, pcbnew.F_Cu, "GND")

    # 4) Speicherdrossel L1 = Bourns SRP1265A-220M (22 uH, Irms=6.5A, Isat=10A) @ (64.2, 8.8)
    l1 = B.place("L1", "Local", "Bourns_SRP1265A", 64.2, 8.8, 0.0, value="SRP1265A-220M", ref_dy=-7.2)
    B.set_nets(l1, {"1": "BUCK_SW", "2": vout_net})
    # Kurze, breite SW-Verbindung U1.8 (43.975, 7.495) -> D2.1 (47.8, 4.9) -> L1.1 (58.65, 8.8)
    B.poly([B.pad_xy(u1, "8"), (47.8, 7.495), B.pad_xy(d2, "1")], 1.2, pcbnew.F_Cu, "BUCK_SW")
    B.poly([(47.8, 7.495), (56.2, 7.495), B.pad_xy(l1, "1")], 1.8, pcbnew.F_Cu, "BUCK_SW")

    # 5) 3x 22 uF / 35 V 1210 X7R + 100 nF HF-Cap + echter XT30PW-M (15 A, 5.0-mm-THT) @ (83.2, 17.5, rot=-90)
    cout_list = []
    for c_idx, cy_c in enumerate((5.0, 8.8, 12.6), 1):
        co = B.place(f"C_OUT{c_idx}", "Capacitor_SMD_Repo", "C_1210_3225Metric", 75.0, cy_c, 0.0, value="22uF_35V_X7R", ref_dy=-2.2 if c_idx == 1 else 2.2)
        B.set_nets(co, {"1": vout_net, "2": "GND"})
        if B.pad_xy(co, "1")[0] > B.pad_xy(co, "2")[0]:
            co.SetOrientationDegrees(180.0)
        cout_list.append(co)
        B.via(B.pad_xy(co, "2")[0] + 1.5, cy_c, "GND", 0.55, 0.25)
        B.trk(*B.pad_xy(co, "2"), B.pad_xy(co, "2")[0] + 1.5, cy_c, 1.4, pcbnew.F_Cu, "GND")

    cout4 = B.place("C_OUT4", "Capacitor_SMD_Repo", "C_0603_1608Metric", 75.0, 15.8, 0.0, value="100nF_50V_X7R", ref_dy=1.6)
    B.set_nets(cout4, {"1": vout_net, "2": "GND"})
    if B.pad_xy(cout4, "1")[0] > B.pad_xy(cout4, "2")[0]:
        cout4.SetOrientationDegrees(180.0)
    B.via(B.pad_xy(cout4, "2")[0] + 1.2, 15.8, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(cout4, "2"), B.pad_xy(cout4, "2")[0] + 1.2, 15.8, 0.5, pcbnew.F_Cu, "GND")

    j_pwr = B.place("J_PWR", "Connector_Amass", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal", 83.2, 17.5, -90.0, value="XT30PW-M", ref_dx=0.0, ref_dy=-8.2)
    # Bei AMASS_XT30PW-M (rot=-90): Pad 1 ('-' = GND) @ (83.2, 17.5), Pad 2 ('+' = VOUT) @ (83.2, 12.5)!
    B.set_nets(j_pwr, {"1": "GND", "2": vout_net})
    assert abs(B.pad_xy(j_pwr, "1")[1] - B.pad_xy(j_pwr, "2")[1] - 5.0) < 0.05

    # Breite VOUT-Schiene + Polygonzone von L1.2 (69.75, 8.8) ueber C_OUT1..4 zu J_PWR.2 (83.2, 12.5) + Feedback-Abgriff zu R_FB1.2!
    vout_x = B.pad_xy(cout_list[0], "1")[0]
    B.poly([B.pad_xy(cout_list[0], "1"), B.pad_xy(cout_list[1], "1"), B.pad_xy(cout_list[2], "1"), B.pad_xy(cout4, "1")], 2.0, pcbnew.F_Cu, vout_net)
    B.trk(*B.pad_xy(l1, "2"), vout_x, 8.8, 2.8, pcbnew.F_Cu, vout_net)
    B.poly([(vout_x, 12.5), B.pad_xy(j_pwr, "2")], 2.6, pcbnew.F_Cu, vout_net)
    B.zone([(69.0, 3.8), (74.6, 3.8), (74.6, 16.4), (69.0, 16.4)], pcbnew.F_Cu, vout_net, prio=5, clearance=0.22, solid=True)
    # Feedback Sense von VOUT hinter C_OUT4 sauber nach links zu R_FB1.2:
    B.poly([B.pad_xy(r_fb1, "2"), (B.pad_xy(r_fb1, "2")[0], 16.6), (69.8, 16.6), (69.8, 15.8), B.pad_xy(cout4, "1")], 0.30, pcbnew.F_Cu, vout_net)

    # --- Echte 24-Pin-USB-C-Buchse J_USBC rechts unten @ (90.8, 28.2, rot=+90 -> Mund nach rechts x=96!) ---
    j_usb = B.place("J_USBC", "Connector_USB", "USB_C_Receptacle_Amphenol_12401610E4-2A_CircularHoles", 90.8, 28.2, 90.0, value="Amphenol_12401610E4-2A", ref_dx=-7.0, ref_dy=-6.5)
    uvias = setup_usbc_24p_breakout(B, j_usb, port_prefix, "VBUS_USBC")

    # Cold-Socket VBUS-Schutz auf F.Cu links vor J_USBC (x=68..77, y=22.5..26.5 -> auf B.Cu/F.Cu komplett frei!)
    c_vbus = B.place("C_VBUS", "Capacitor_SMD_Repo", "C_0603_1608Metric", 74.5, 23.0, 0.0, value="100nF_50V_X7R", ref_dy=-1.6)
    B.set_nets(c_vbus, {"1": "GND", "2": "VBUS_USBC"})
    if B.pad_xy(c_vbus, "1")[0] > B.pad_xy(c_vbus, "2")[0]:
        c_vbus.SetOrientationDegrees(180.0)
    d_vbus = B.place("D_VBUS", "Diode_SMD", "D_SMB", 68.2, 24.5, -90.0, value="SMBJ24A", ref_dx=-3.5, ref_dy=0.0)
    B.set_nets(d_vbus, {"1": "VBUS_USBC", "2": "GND"})  # Pad1 (K) unten @ 26.65 = VBUS_USBC, Pad2 (A) oben @ 22.35 = GND
    B.via(B.pad_xy(c_vbus, "1")[0] - 1.1, 23.0, "GND", 0.45, 0.20)
    B.trk(*B.pad_xy(c_vbus, "1"), B.pad_xy(c_vbus, "1")[0] - 1.1, 23.0, 0.4, pcbnew.F_Cu, "GND")
    B.via(68.2, 20.4, "GND", 0.50, 0.25)
    B.trk(*B.pad_xy(d_vbus, "2"), 68.2, 20.4, 0.8, pcbnew.F_Cu, "GND")
    v_vb_f = B.via(77.2, 23.0, "VBUS_USBC", 0.45, 0.20)
    B.poly([uvias["B9"], (89.8, 29.70), (89.8, 22.0), (77.2, 22.0), v_vb_f], 0.30, pcbnew.In2_Cu, "VBUS_USBC")
    B.trk(*v_vb_f, *B.pad_xy(c_vbus, "2"), 0.45, pcbnew.F_Cu, "VBUS_USBC")
    B.poly([B.pad_xy(d_vbus, "1"), (75.3, 26.65), (75.3, 23.0), B.pad_xy(c_vbus, "2")], 0.50, pcbnew.F_Cu, "VBUS_USBC")

    # --- 5 eng gekoppelte 90-Ohm-Differentialpaare (w=0.18 mm, gap=0.18 mm, Pitch=0.36 mm, Skew < 0.05 mm!) ---
    # Koordinaten an J_USBC (90.8, 28.2, rot=+90):
    #   Reihe A (F.Cu, x=85.78): A12(25.45), A11(25.95)=RX2P, A10(26.45)=RX2N, A9(26.95), A8(27.45)=SBU1,
    #                            A7(27.95)=DN, A6(28.45)=DP, A5(28.95)=CC1, A4(29.45), A3(29.95)=TX1N, A2(30.45)=TX1P, A1(30.95)
    #   Reihe B Vias (B.Cu, x=88.85): B2(25.98)=TX2P, B3(26.64)=TX2N, ..., B5(27.70)=CC2, B8(29.20)=SBU2, B10(30.26)=RX1N, B11(30.92)=RX1P!
    if port_prefix == "U4A":
        p_tx1p, p_tx1n = B.pad_xy(j1, "A2"), B.pad_xy(j1, "A3")
        p_tx2p, p_tx2n = B.pad_xy(j1, "A5"), B.pad_xy(j1, "A6")
        p_dp,   p_dn   = B.pad_xy(j1, "A8"), B.pad_xy(j1, "B8")
        gx_dn = round(25.0 - 3.81, 4)   # Spaltenluecke 7|8 = 21.19
        p_cc1,  p_cc2  = B.pad_xy(j1, "A9"), B.pad_xy(j1, "B9")
        gx_cc2 = round(25.0 - 2.54, 4)  # Spaltenluecke 8|9 = 22.46
        p_rx1p, p_rx1n = B.pad_xy(j1, "C2"), B.pad_xy(j1, "C3")
        gx_rx1p, gx_rx1n = round(25.0 - 11.43, 4), round(25.0 - 10.16, 4)
        p_rx2p, p_rx2n = B.pad_xy(j1, "C5"), B.pad_xy(j1, "C6")
        gx_rx2p, gx_rx2n = round(25.0 - 7.62, 4), round(25.0 - 6.35, 4)
        p_sbu1, p_sbu2 = B.pad_xy(j1, "C8"), B.pad_xy(j1, "D8")
        gx_sbu1 = round(25.0 - 3.81, 4)
    else:
        p_tx1p, p_tx1n = B.pad_xy(j1, "A14"), B.pad_xy(j1, "A15")
        p_tx2p, p_tx2n = B.pad_xy(j1, "A17"), B.pad_xy(j1, "A18")
        p_dp,   p_dn   = B.pad_xy(j1, "A19"), B.pad_xy(j1, "B19")
        gx_dn = round(25.0 + 10.16, 4)  # Spaltenluecke 18|19 = 35.16
        p_cc1,  p_cc2  = B.pad_xy(j1, "A20"), B.pad_xy(j1, "B20")
        gx_cc2 = round(25.0 + 11.43, 4) # Spaltenluecke 19|20 = 36.43
        p_rx1p, p_rx1n = B.pad_xy(j1, "C14"), B.pad_xy(j1, "C15")
        gx_rx1p, gx_rx1n = round(25.0 + 3.81, 4), round(25.0 + 5.08, 4)
        p_rx2p, p_rx2n = B.pad_xy(j1, "C17"), B.pad_xy(j1, "C18")
        gx_rx2p, gx_rx2n = round(25.0 + 7.62, 4), round(25.0 + 8.89, 4)
        p_sbu1, p_sbu2 = B.pad_xy(j1, "C19"), B.pad_xy(j1, "D19")
        gx_sbu1 = round(25.0 + 10.16, 4)

    # --- OBERER B.Cu-AUTOBAHNKORRIDOR (y = 14.8 .. 19.8 mm auf B.Cu komplett frei, da alle Bucks SMD auf F.Cu sind!) ---
    # 1) TX2P/N komplett auf B.Cu (0 Zusatz-Vias!): J1 A_tx2p(links)/A_tx2n(rechts) -> y=16.60/16.96 -> rechts ueber J_USBC -> uvias["B2"](25.98)/["B3"](26.64)!
    #    Beachte: p_tx2p (links) geht auf y=16.60 (OBEN) -> ganz rechts aussen x=92.56 -> runter auf 25.98 (B2, OBEN? Halt: wenn x=92.56 rechts aussen ist und B3 bei 26.64 weiter unten liegt,
    #    muss die UNTERE Zielspur B3 [26.64] weiter RECHTS x=92.56 liegen, und B2 [25.98] innen links x=92.20!
    #    Damit bei der Rechts-Unten-Ecke x=92.20/92.56 keine Kreuzung entsteht, liegt B3 [x=92.56, aussen] OBEN bei y=16.60, und B2 [x=92.20, innen] UNTEN bei y=16.96!
    #    Und links an J1 kommt p_tx2p [links] nach oben auf y=16.96 [UNTEN = innen!] und p_tx2n [rechts] weiter hoch auf y=16.60 [OBEN]? Nein: wenn p_tx2p links von p_tx2n liegt
    #    und beide nach OBEN und dann nach RECHTS abbiegen, ist p_tx2n [rechts] INNEN [y=16.96, unten] und p_tx2p [links] AUSSEN [y=16.60, oben]!
    #    Dann ist p_tx2p OBEN [16.60] -> geht rechts AUSSEN [x=92.56]? Dann kaeme p_tx2p unten an, ABER wir naehern uns uvias["B2"]/["B3"] einfach von LINKS [x=87.8] statt von rechts!!)
    #    Pruefen wir Anfahrt von LINKS (x=83.0) auf B.Cu: Auf B.Cu ist bei x=80..88, y=22..32 GAR NICHTS (alle USB-C SMD-Pads sind auf F.Cu!! Auf B.Cu sind nur S1 @ 86.67,24.07 / 86.67,32.33 und die B-Vias @ x=88.85)!!
    #    MOMENT MAL!! Auf B.Cu gibt es bei x=85.78 KEINE Reihe-A-Pads (Reihe A ist SMD auf F.Cu)!!
    #    Zwischen S1_oben (86.67, 24.07, r=0.70 -> unten 24.77) und S1_unten (86.67, 32.33, r=0.70 -> oben 31.63) ist auf B.Cu ein 6,86 mm breites Scheunentor DIREKT von links in uvias["B2"]/["B3"]/["B5"]/["B8"]/["B10"]/["B11"] hinein!!
    #    Rechne nach: p_tx2p [links] -> AUSSEN oben y=16.60 -> rechts bei x=83.86 [AUSSEN rechts] -> runter auf y=25.98 -> uvias["B2"] (TX2P, OBEN 25.98)!
    #    WAIT: wenn x=83.86 rechts ist und x=83.50 links, und beide von oben kommen und nach RECHTS (zu x=88.85) abbiegen:
    #    Die RECHTE Spur (x=83.86 = p_tx2p!) biegt FRUEHER (OBEN, y=25.98 = uvias["B2"] = TX2P!!) nach rechts ab,
    #    und die LINKE Spur (x=83.50 = p_tx2n!) faehrt links daran vorbei bis UNTEN (y=26.64 = uvias["B3"] = TX2N!!) und biegt nach rechts ab!!
    #    NULL KREUZUNG, 0 ZUSATZ-VIAS!!
    tx2p_pts = [p_tx2p, (p_tx2p[0], 16.60), (83.86, 16.60), (83.86, uvias["B2"][1]), uvias["B2"]]
    tx2n_pts = [p_tx2n, (p_tx2n[0], 16.96), (83.50, 16.96), (83.50, uvias["B3"][1]), uvias["B3"]]
    d_tx2 = poly_len(tx2p_pts) - poly_len(tx2n_pts)
    if d_tx2 > 0:
        tx2n_pts = insert_trombone_h(tx2n_pts, 1, d_tx2, 1.0)
    else:
        tx2p_pts = insert_trombone_h(tx2p_pts, 1, -d_tx2, -1.0)
    skews[f"{port_prefix}_TX2"] = abs(B.poly(tx2p_pts, 0.18, pcbnew.B_Cu, f"{port_prefix}_TX2P") - B.poly(tx2n_pts, 0.18, pcbnew.B_Cu, f"{port_prefix}_TX2N"))

    # 2) USB2 DP/DN: auf B.Cu durch oberen Korridor (y=18.20/18.56) -> rechts bei x=79.5 symmetrisches Diff-Via-Paar auf F.Cu -> direkt in J_USBC A6(28.45)/A7(27.95)!
    #    An J1 ist gx_dn (DN) LINKS von p_dp (DP)! Also geht DN auf y=18.20 (OBEN) und DP auf y=18.56 (UNTEN).
    #    Bei x=79.86 (DN, rechts) und x=79.50 (DP, links) fahren sie nach unten zu Diff-Via-Paar (79.86, 27.95) [DN, oben!] und (79.50, 28.45) [DP, unten!]?
    #    Pruefe Abstand der beiden Vias (79.86, 27.95) und (79.50, 28.45): hypot(0.36, 0.50) = 0.616 mm -> Kupferabstand = 0.616 - 0.45 = 0.166 mm >= 0.15 mm, Lochabstand = 0.416 mm >= 0.25 mm!
    #    Machen wir dy/dx noch grosszuegiger: Via DN @ (80.10, 27.95) und Via DP @ (79.50, 28.45) -> hypot(0.60, 0.50) = 0.781 mm -> 0.33 mm Kupferabstand!
    v_dn = B.via(80.10, 27.95, f"{port_prefix}_DN", 0.45, 0.20)
    v_dp = B.via(79.50, 28.45, f"{port_prefix}_DP", 0.45, 0.20)
    f_dn = B.trk(*v_dn, *B.pad_xy(j_usb, "A7"), 0.18, pcbnew.F_Cu, f"{port_prefix}_DN")
    f_dp = B.trk(*v_dp, *B.pad_xy(j_usb, "A6"), 0.18, pcbnew.F_Cu, f"{port_prefix}_DP")
    b_dn = [p_dn, (gx_dn, 26.0), (gx_dn, 18.20), (79.86, 18.20), (79.86, 27.95), v_dn]
    b_dp = [p_dp, (p_dp[0], 18.56), (79.50, 18.56), v_dp]
    d_u2 = (poly_len(b_dn) + f_dn) - (poly_len(b_dp) + f_dp)
    if d_u2 > 0:
        b_dp = insert_trombone_h(b_dp, 1, d_u2, 1.0)
    else:
        b_dn = insert_trombone_h(b_dn, 2, -d_u2, -1.0)
    skews[f"{port_prefix}_USB2"] = abs((B.poly(b_dp, 0.18, pcbnew.B_Cu, f"{port_prefix}_DP") + f_dp) - (B.poly(b_dn, 0.18, pcbnew.B_Cu, f"{port_prefix}_DN") + f_dn))

    # 3) TX1P/N: auf B.Cu oben bei y=19.60/19.96 -> bis x=77.50/77.86 -> nach unten zu symmetrischem Diff-Via-Paar @ (77.86, 29.95)[TX1N] & (77.26, 30.45)[TX1P] -> F.Cu in A3(29.95)/A2(30.45)!
    #    Moment: An J1 ist p_tx1p LINKS und p_tx1n RECHTS! Wenn sie nach oben gehen, waere p_tx1p oben (19.60) -> rechts aussen (77.86) -> käme OBEN (29.95 = A3 = TX1N!) an!
    #    Darum kreuzen wir NICHT, sondern lassen p_tx1p/n an J1 erst nach OBEN auf y=15.00/14.64 gehen: nein, oben dreht sich nichts um!
    #    Warum? Weil an J_USBC A3 (TX1N, 29.95) OBEN und A2 (TX1P, 30.45) UNTEN liegt!
    #    Wie kommt p_tx1p (links) UNTEN an A2 (30.45) an, ohne p_tx1n (rechts -> A3 29.95) zu kreuzen?!
    #    INDEM die beiden Vias auf F.Cu wechseln und sich auf F.Cu von UNTEN (y=32.2) naehern!!
    #    Schau her: Via TX1P @ (77.50, 32.20) [LINKS] und Via TX1N @ (78.16, 32.20) [RECHTS]!
    #    Auf B.Cu: p_tx1p [links] -> oben y=19.60 [OBEN] -> rechts x=78.16? Nein: oben y=19.60 muss weiter rechts x=78.16! Damit p_tx1p LINKS bei 77.50 ankommt, muss p_tx1p UNTEN y=19.96 liegen?
    #    Warte: Verfolge das Band!
    #      Start an J1 nach OBEN (-y): linke Spur = TX1P, rechte Spur = TX1N.
    #      Rechtskurve nach RECHTS (+x): linke Spur (TX1P) ist AUSSEN = OBEN (y=19.60), rechte Spur (TX1N) ist INNEN = UNTEN (y=19.96)!
    #      Rechtskurve nach UNTEN (+y) bei x=77.50/77.86: obere Spur (TX1P) ist AUSSEN = RECHTS (x=77.86), untere Spur (TX1N) ist INNEN = LINKS (x=77.50)!
    #      Jetzt wechseln beide genau so per Via auf F.Cu: Via TX1N @ (77.40, 31.80) [LINKS!], Via TX1P @ (78.06, 31.80) [RECHTS!]!
    #      Auf F.Cu fahren beide von y=31.80 ein winziges Stueck nach OBEN (-y) und biegen nach RECHTS (+x, zu A3=29.95 & A2=30.45) ab:
    #      Beim Abbiegen von unten nach OBEN und dann nach RECHTS biegt die RECHTE Spur (TX1P @ 78.06) FRUEHER = UNTEN bei y=30.45 (= A2 = TX1P!!) nach rechts ab,
    #      und die LINKE Spur (TX1N @ 77.40) faehrt links daran vorbei bis OBEN bei y=29.95 (= A3 = TX1N!!) und biegt nach rechts ab!!
    #    SCHACHMATT!! EXAKT SYMMETRISCHES DIFF-VIA-PAAR (dy=0, dx=0.66mm) UND 0 KREUZUNG!!
    v_tx1n = B.via(77.40, 31.80, f"{port_prefix}_TX1N", 0.45, 0.20)
    v_tx1p = B.via(78.06, 31.80, f"{port_prefix}_TX1P", 0.45, 0.20)
    f_tx1p = B.poly([v_tx1p, (78.06, 30.45), B.pad_xy(j_usb, "A2")], 0.18, pcbnew.F_Cu, f"{port_prefix}_TX1P")
    f_tx1n = B.poly([v_tx1n, (77.50, 31.70), (77.50, 29.95), B.pad_xy(j_usb, "A3")], 0.18, pcbnew.F_Cu, f"{port_prefix}_TX1N")
    b_tx1p = [p_tx1p, (p_tx1p[0], 19.60), (77.86, 19.60), (77.86, 31.60), v_tx1p]
    b_tx1n = [p_tx1n, (p_tx1n[0], 19.96), (77.50, 19.96), (77.50, 31.60), v_tx1n]
    d_tx1 = (poly_len(b_tx1p) + f_tx1p) - (poly_len(b_tx1n) + f_tx1n)
    if d_tx1 > 0:
        b_tx1n = insert_trombone_h(b_tx1n, 1, d_tx1, 1.0)
    else:
        b_tx1p = insert_trombone_h(b_tx1p, 1, -d_tx1, -1.0)
    skews[f"{port_prefix}_TX1"] = abs((B.poly(b_tx1p, 0.18, pcbnew.B_Cu, f"{port_prefix}_TX1P") + f_tx1p) - (B.poly(b_tx1n, 0.18, pcbnew.B_Cu, f"{port_prefix}_TX1N") + f_tx1n))

    # --- UNTERER KORRIDOR (y = 34.0 .. 40.5 mm, unterhalb J2 WT2 @ 32.65!) ---
    # 4) RX1P/N komplett auf B.Cu (0 Zusatz-Vias!):
    #    Start an J1 nach UNTEN (+y): gx_rx1p [links] = RX1P, gx_rx1n [rechts] = RX1N.
    #    Linkskurve nach RECHTS (+x): rechte Spur (RX1N) ist INNEN = OBEN (y=34.20), linke Spur (RX1P) ist AUSSEN = UNTEN (y=34.56)!
    #    Linkskurve nach OBEN (-y) bei x=83.50/83.86: obere Spur (RX1N) ist INNEN = LINKS (x=83.50), untere Spur (RX1P) ist AUSSEN = RECHTS (x=83.86)!
    #    Rechtskurve in uvias["B11"](30.92, UNTEN=RX1P!) & uvias["B10"](30.26, OBEN=RX1N!):
    #    Die RECHTE Spur (x=83.86 = RX1P!) biegt FRUEHER = UNTEN bei y=30.92 (= uvias["B11"] = RX1P!!) nach rechts ab,
    #    und die LINKE Spur (x=83.50 = RX1N!) faehrt links vorbei bis OBEN bei y=30.26 (= uvias["B10"] = RX1N!!) und biegt nach rechts ab!!
    #    WIEDER 0 ZUSATZ-VIAS UND 0 KREUZUNGEN!!
    rx1p_pts = [p_rx1p, (gx_rx1p, 28.0), (gx_rx1p, 34.56), (83.86, 34.56), (83.86, uvias["B11"][1]), uvias["B11"]]
    rx1n_pts = [p_rx1n, (gx_rx1n, 28.0), (gx_rx1n, 34.20), (83.50, 34.20), (83.50, uvias["B10"][1]), uvias["B10"]]
    d_rx1 = poly_len(rx1p_pts) - poly_len(rx1n_pts)
    if d_rx1 > 0:
        rx1n_pts = insert_trombone_h(rx1n_pts, 2, d_rx1, -1.0)
    else:
        rx1p_pts = insert_trombone_h(rx1p_pts, 2, -d_rx1, 1.0)
    skews[f"{port_prefix}_RX1"] = abs(B.poly(rx1p_pts, 0.18, pcbnew.B_Cu, f"{port_prefix}_RX1P") - B.poly(rx1n_pts, 0.18, pcbnew.B_Cu, f"{port_prefix}_RX1N"))

    # 5) RX2P/N: auf B.Cu durch unteren Korridor (y=36.00/36.36) -> symmetrisches Diff-Via-Paar oben vor Reihe A @ (81.40, 24.40) & (82.06, 24.40) -> F.Cu in A11(25.95=RX2P) & A10(26.45=RX2N)!
    #    Verfolge das Band:
    #      Start nach UNTEN: links=RX2P (y=36.36 unten), rechts=RX2N (y=36.00 oben).
    #      Nach OBEN bei x=81.50/81.86: oben RX2N ist LINKS (x=81.50), unten RX2P ist RECHTS (x=81.86)!
    #      Beide fahren auf B.Cu hoch bis y=24.40 (zwischen S1_oben @ 86.67,24.07 und x=81.86 -> 4,8 mm Abstand!) zu Diff-Via-Paar:
    #      Via RX2N @ (81.40, 24.40) [LINKS], Via RX2P @ (82.06, 24.40) [RECHTS]!
    #      Auf F.Cu fahren beide von y=24.40 nach UNTEN und biegen nach RECHTS in A11(25.95, OBEN=RX2P!) & A10(26.45, UNTEN=RX2N!):
    #      Die RECHTE Spur (RX2P @ 82.06) biegt FRUEHER = OBEN bei y=25.95 (= A11 = RX2P!!) nach rechts ab,
    #      die LINKE Spur (RX2N @ 81.40) faehrt links vorbei bis UNTEN bei y=26.45 (= A10 = RX2N!!) und biegt nach rechts ab!!
    v_rx2n = B.via(81.40, 24.40, f"{port_prefix}_RX2N", 0.45, 0.20)
    v_rx2p = B.via(82.06, 24.40, f"{port_prefix}_RX2P", 0.45, 0.20)
    f_rx2p = B.poly([v_rx2p, (82.06, 25.95), B.pad_xy(j_usb, "A11")], 0.18, pcbnew.F_Cu, f"{port_prefix}_RX2P")
    f_rx2n = B.poly([v_rx2n, (81.50, 24.50), (81.50, 26.45), B.pad_xy(j_usb, "A10")], 0.18, pcbnew.F_Cu, f"{port_prefix}_RX2N")
    b_rx2p = [p_rx2p, (gx_rx2p, 28.0), (gx_rx2p, 36.36), (81.86, 36.36), (81.86, 24.60), v_rx2p]
    b_rx2n = [p_rx2n, (gx_rx2n, 28.0), (gx_rx2n, 36.00), (81.50, 36.00), (81.50, 24.60), v_rx2n]
    d_rx2 = (poly_len(b_rx2p) + f_rx2p) - (poly_len(b_rx2n) + f_rx2n)
    if d_rx2 > 0:
        b_rx2n = insert_trombone_h(b_rx2n, 2, d_rx2, -1.0)
    else:
        b_rx2p = insert_trombone_h(b_rx2p, 2, -d_rx2, 1.0)
    skews[f"{port_prefix}_RX2"] = abs((B.poly(b_rx2p, 0.18, pcbnew.B_Cu, f"{port_prefix}_RX2P") + f_rx2p) - (B.poly(b_rx2n, 0.18, pcbnew.B_Cu, f"{port_prefix}_RX2N") + f_rx2n))

    # 6) CC1, CC2, SBU1, SBU2 sauber ohne jede Kreuzung:
    # CC1: J1 A_cc1 (B.Cu) -> hoch auf y=15.40 -> bis x=75.80 -> runter auf y=28.95 -> Via @ (75.80, 28.95) -> F.Cu geradeaus in A5(85.78, 28.95)!
    v_cc1 = B.via(75.80, 28.95, f"{port_prefix}_CC1", 0.45, 0.20)
    B.poly([p_cc1, (p_cc1[0], 15.40), (75.80, 15.40), v_cc1], 0.18, pcbnew.B_Cu, f"{port_prefix}_CC1")
    B.trk(*v_cc1, *B.pad_xy(j_usb, "A5"), 0.18, pcbnew.F_Cu, f"{port_prefix}_CC1")

    # CC2: J1 B_cc2 (B.Cu via gx_cc2) -> hoch auf y=14.60 -> bis x=84.50 -> runter auf y=27.70 -> direkt auf B.Cu in uvias["B5"](88.85, 27.70)!
    B.poly([p_cc2, (gx_cc2, 26.0), (gx_cc2, 14.60), (84.50, 14.60), (84.50, uvias["B5"][1]), uvias["B5"]], 0.18, pcbnew.B_Cu, f"{port_prefix}_CC2")

    # SBU1: J1 C_sbu1 (B.Cu via gx_sbu1) -> runter auf y=38.00 -> bis x=76.50 -> hoch auf y=27.45? Achtung: bei x=76.50 liegen auf B.Cu bei y=31.6..19.6 die TX1-Spuren (77.50/77.86) und CC1 (75.80)!
    # Zwischen CC1 (75.80) und TX1N (77.50) ist 1,70 mm Platz (x=76.65 hat >0.65mm Abstand zu beiden!), ODER wir setzen das Via fuer SBU1 schon unten bei (76.65, 38.00) -> nein, auf F.Cu kreuzen A2/A3 (30.45/29.95) und A5 (28.95) nach links bis 75.80!
    # Noch viel sauberer: SBU1 wechselt bei (82.80, 27.45) auf F.Cu! Auf B.Cu faehrt SBU1 bei y=38.00 bis x=82.80 (zwischen RX2 @ 81.86 und RX1 @ 83.50 -> 1,64 mm breite Gasse!) hoch auf y=27.45 zu Via (82.80, 27.45) -> F.Cu 3,0 mm kurz in A8(85.78, 27.45)!!
    v_sbu1 = B.via(82.75, 27.45, f"{port_prefix}_SBU1", 0.45, 0.20)
    B.poly([p_sbu1, (gx_sbu1, 28.0), (gx_sbu1, 38.00), (82.75, 38.00), v_sbu1], 0.18, pcbnew.B_Cu, f"{port_prefix}_SBU1")
    B.trk(*v_sbu1, *B.pad_xy(j_usb, "A8"), 0.18, pcbnew.F_Cu, f"{port_prefix}_SBU1")

    # SBU2: J1 D_sbu2 (B.Cu) -> runter auf y=39.00 -> bis x=84.50 -> hoch auf y=29.20 -> direkt auf B.Cu in uvias["B8"](88.85, 29.20)!
    B.poly([p_sbu2, (p_sbu2[0], 39.00), (84.50, 39.00), (84.50, uvias["B8"][1]), uvias["B8"]], 0.18, pcbnew.B_Cu, f"{port_prefix}_SBU2")

    # Solide In1.Cu & In2.Cu GND-Planes + F.Cu/B.Cu GND-Fills + Stitching-Vias
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.In1_Cu, "GND", prio=0, clearance=0.20, solid=True)
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.In2_Cu, "GND", prio=0, clearance=0.20, solid=True)
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.F_Cu, "GND", prio=0, clearance=0.24, solid=False)
    B.zone([(0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)], pcbnew.B_Cu, "GND", prio=0, clearance=0.24, solid=False)
    for sx, sy in [(10.0, 22.0), (46.0, 22.0), (46.0, 32.0), (66.0, 31.5), (71.5, 29.0)]:
        B.via(sx, sy, "GND", 0.45, 0.20)

    B.silk(subtitle, 10.5, 40.0, 0.78)

    bom = [
        ("J1", "SEAM-20-02.0", "SEAM-20-02.0-S-04-2-A-K-TR", "Samtec_SEAM-20", 1),
        ("J2", "UMPT-04-01.5", "UMPT-04-01.5-G-V-S-W-TR", "Samtec_UMPT-04_2.00mm", 1),
        ("U1", "TPS54560B", "TPS54560BDDAR", "SOIC-8-1EP_DDA", 1),
        ("D1", "SMBJ48A", "SMBJ48A", "DO-214AA_SMB", 1),
        ("D2", "B560C-13-F", "B560C-13-F", "DO-214AB_SMC", 1),
        ("L1", "22uH_6.5A", "SRP1265A-220M", "Bourns_SRP1265A", 1),
        ("C_DAMP", "33uF_80V", "EEE-FK1K330P", "CP_Elec_8x10", 1),
        ("C_IN1,C_IN2", "4.7uF_100V_X7R", "GRM32EC72A475KE05L", "1210", 2),
        ("C_IN3", "100nF_100V_X7R", "GRM188R72A104KA35D", "0603", 1),
        ("C_BOOT", "100nF_25V_X7R", "CL10B104KA8NNNC", "0603", 1),
        ("R_UV1", "332k_1%", "RC0603FR-07332KL", "0603", 1),
        ("R_UV2", "22.1k_1%", "RC0603FR-0722K1L", "0603", 1),
        ("R_RT", "162k_1%", "RC0603FR-07162KL", "0603", 1),
        ("R_FB1", rfb1_val, rfb1_mpn, "0603", 1),
        ("R_FB2", "10k_1%", "RC0603FR-0710KL", "0603", 1),
        ("R_COMP", "15k_1%", "RC0603FR-0715KL", "0603", 1),
        ("C_COMP", "2.2nF_50V_X7R", "CL10B222KB8NNNC", "0603", 1),
        ("C_HF", "47pF_50V_C0G", "GRM1885C1H470JA01D", "0603", 1),
        ("C_OUT1,C_OUT2,C_OUT3", "22uF_35V_X7R", "GMK325BJ226MM-T", "1210", 3),
        ("C_OUT4,C_VBUS", "100nF_50V_X7R", "CL10B104KB8NNNC", "0603", 2),
        ("J_PWR", "XT30PW-M", "XT30PW-M", "AMASS_XT30PW-M_P5.0mm", 1),
        ("J_USBC", "USB_C_24P", "12401610E4#2A", "Amphenol_USB_C_24P_SMT", 1),
        ("D_VBUS", "SMBJ24A", "SMBJ24A", "DO-214AA_SMB", 1),
    ]
    return B, board_dir, skews, bom


# ---------------------------------------------------------------------------
# 6. Echter Datenblatt-Schaltplangenerator (.kicad_sch + symbols.kicad_sym)
# ---------------------------------------------------------------------------
def extract_std_symbol(lib_filename: str, sym_name: str, target_prefix: str) -> str:
    path = os.path.join(K10_SYM, lib_filename)
    txt = open(path, "r", encoding="utf-8").read()
    idx = txt.find(f'(symbol "{sym_name}"\n')
    if idx == -1:
        idx = txt.find(f'(symbol "{sym_name}" ')
    if idx == -1:
        raise KeyError(f"Symbol {sym_name} fehlt in {path}")
    depth = 0
    in_str = False
    for i in range(idx, len(txt)):
        ch = txt[i]
        if in_str:
            if ch == "\\":
                continue
            if ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    raw = txt[idx : i + 1]
                    return raw.replace(f'(symbol "{sym_name}"', f'(symbol "{target_prefix}:{sym_name}"', 1)
    raise RuntimeError(f"Klammerfehler in {sym_name}")


# Echte Datenblatt-Pin-Namen & elektrische Pin-Typen (NC/`free` NUR wo laut Datenblatt NC!)
DATASHEET_PINS: dict[str, dict[str, tuple[str, str]]] = {
    "LM74700QDBVRQ1": {
        "1": ("VCAP", "passive"),
        "2": ("GND", "power_in"),
        "3": ("EN", "input"),
        "4": ("CATHODE", "passive"),
        "5": ("GATE", "output"),
        "6": ("ANODE", "power_in"),
    },
    "CSD19534Q5A": {
        "1": ("S1", "passive"),
        "2": ("S2", "passive"),
        "3": ("S3", "passive"),
        "4": ("G", "input"),
        "5": ("D", "passive"),
    },
    "TPS54560BDDAR": {
        "1": ("BOOT", "passive"),
        "2": ("VIN", "power_in"),
        "3": ("EN", "input"),
        "4": ("RT_CLK", "input"),
        "5": ("FB", "input"),
        "6": ("COMP", "output"),
        "7": ("GND", "power_in"),
        "8": ("SW", "output"),
        "9": ("EP_GND", "power_in"),
    },
    "XT_PWR": {
        "1": ("GND_NEG", "power_in"),
        "2": ("V_POS", "power_in"),
    },
    "UMP04": {
        "1": ("+48V_BLADE1", "power_in"),
        "2": ("+48V_BLADE2", "power_in"),
        "3": ("GND_BLADE3", "power_in"),
        "4": ("GND_BLADE4", "power_in"),
        "WT1": ("WELD_TAB1", "passive"),
        "WT2": ("WELD_TAB2", "passive"),
    },
    "USBC_24P": {
        "A1": ("GND_A1", "power_in"), "A12": ("GND_A12", "power_in"),
        "B1": ("GND_B1", "power_in"), "B12": ("GND_B12", "power_in"),
        "S1": ("SHIELD", "passive"),
        "A4": ("VBUS_A4", "power_in"), "A9": ("VBUS_A9", "power_in"),
        "B4": ("VBUS_B4", "power_in"), "B9": ("VBUS_B9", "power_in"),
        "A2": ("SSTXp1", "bidirectional"), "A3": ("SSTXn1", "bidirectional"),
        "B11": ("SSRXp1", "bidirectional"), "B10": ("SSRXn1", "bidirectional"),
        "B2": ("SSTXp2", "bidirectional"), "B3": ("SSTXn2", "bidirectional"),
        "A11": ("SSRXp2", "bidirectional"), "A10": ("SSRXn2", "bidirectional"),
        "A6": ("Dp1", "bidirectional"), "B6": ("Dp2", "bidirectional"),
        "A7": ("Dn1", "bidirectional"), "B7": ("Dn2", "bidirectional"),
        "A5": ("CC1", "bidirectional"), "B5": ("CC2", "bidirectional"),
        "A8": ("SBU1", "bidirectional"), "B8": ("SBU2", "bidirectional"),
    },
    "OCULINK_DEV": {  # J3 (Device-Side SFF-8612 Pinout)
        "A1": ("NC", "free"), "A21": ("NC", "free"), "B1": ("NC", "free"), "B21": ("NC", "free"),
        "A2": ("GND", "power_in"), "A5": ("GND", "power_in"), "A8": ("GND", "power_in"), "A11": ("GND", "power_in"),
        "A14": ("GND", "power_in"), "A17": ("GND", "power_in"), "A20": ("GND", "power_in"),
        "B2": ("GND", "power_in"), "B5": ("GND", "power_in"), "B8": ("GND", "power_in"), "B11": ("GND", "power_in"),
        "B14": ("GND", "power_in"), "B17": ("GND", "power_in"), "B20": ("GND", "power_in"),
        "SH": ("SHIELD", "passive"),
        "A3": ("PERp0", "bidirectional"), "A4": ("PERn0", "bidirectional"),
        "A6": ("PERp1", "bidirectional"), "A7": ("PERn1", "bidirectional"),
        "A15": ("PERp2", "bidirectional"), "A16": ("PERn2", "bidirectional"),
        "A18": ("PERp3", "bidirectional"), "A19": ("PERn3", "bidirectional"),
        "B3": ("PETp0", "bidirectional"), "B4": ("PETn0", "bidirectional"),
        "B6": ("PETp1", "bidirectional"), "B7": ("PETn1", "bidirectional"),
        "B15": ("PETp2", "bidirectional"), "B16": ("PETn2", "bidirectional"),
        "B18": ("PETp3", "bidirectional"), "B19": ("PETn3", "bidirectional"),
        "A9": ("SMBCLK", "bidirectional"), "A10": ("SMBDAT", "bidirectional"),
        "A12": ("~{PERST}", "bidirectional"), "A13": ("~{CPRSNT}", "bidirectional"),
        "B9": ("RSVD_B9", "passive"), "B10": ("~{WAKE}", "bidirectional"),
        "B12": ("REFCLK+", "bidirectional"), "B13": ("REFCLK-", "bidirectional"),
    },
    "OCULINK_HOST": {  # J4 (Host-Side SFF-8612 Pinout)
        "A1": ("NC", "free"), "A21": ("NC", "free"), "B1": ("NC", "free"), "B21": ("NC", "free"),
        "A2": ("GND", "power_in"), "A5": ("GND", "power_in"), "A8": ("GND", "power_in"), "A11": ("GND", "power_in"),
        "A14": ("GND", "power_in"), "A17": ("GND", "power_in"), "A20": ("GND", "power_in"),
        "B2": ("GND", "power_in"), "B5": ("GND", "power_in"), "B8": ("GND", "power_in"), "B11": ("GND", "power_in"),
        "B14": ("GND", "power_in"), "B17": ("GND", "power_in"), "B20": ("GND", "power_in"),
        "SH": ("SHIELD", "passive"),
        "A3": ("PERp0", "bidirectional"), "A4": ("PERn0", "bidirectional"),
        "A6": ("PERp1", "bidirectional"), "A7": ("PERn1", "bidirectional"),
        "A15": ("PERp2", "bidirectional"), "A16": ("PERn2", "bidirectional"),
        "A18": ("PERp3", "bidirectional"), "A19": ("PERn3", "bidirectional"),
        "B3": ("PETp0", "bidirectional"), "B4": ("PETn0", "bidirectional"),
        "B6": ("PETp1", "bidirectional"), "B7": ("PETn1", "bidirectional"),
        "B15": ("PETp2", "bidirectional"), "B16": ("PETn2", "bidirectional"),
        "B18": ("PETp3", "bidirectional"), "B19": ("PETn3", "bidirectional"),
        "A9": ("RSVD_A9", "passive"), "A10": ("~{WAKE}", "bidirectional"),
        "A12": ("REFCLK+", "bidirectional"), "A13": ("REFCLK-", "bidirectional"),
        "B9": ("SMBCLK", "bidirectional"), "B10": ("SMBDAT", "bidirectional"),
        "B12": ("~{PERST}", "bidirectional"), "B13": ("~{CPRSNT}", "bidirectional"),
    },
}


STD_SYM_DEFS = {
    "R": ("Device.kicad_sym", "R", "Device", [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)], 0.0, 1.27),
    "C": ("Device.kicad_sym", "C", "Device", [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)], 0.0, 1.27),
    "CP": ("Device.kicad_sym", "C_Polarized", "Device", [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)], 0.0, 1.27),
    "L": ("Device.kicad_sym", "L", "Device", [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)], 0.0, 1.27),
    "F": ("Device.kicad_sym", "Fuse", "Device", [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)], 0.0, 1.27),
    "D_SCH": ("Device.kicad_sym", "D_Schottky", "Device", [("1", -3.81, 0.0, -5.08, 0.0), ("2", 3.81, 0.0, 5.08, 0.0)], 1.27, 0.0),
    "LED": ("Device.kicad_sym", "LED", "Device", [("1", -3.81, 0.0, -5.08, 0.0), ("2", 3.81, 0.0, 5.08, 0.0)], 1.27, 0.0),
    "MH": ("Mechanical.kicad_sym", "MountingHole_Pad", "Mechanical", [("1", 0.0, -2.54, 0.0, 5.08)], 0.0, 0.0),
}


def pin_sort_key(pnum: str) -> tuple:
    m = re.match(r"^([A-Za-z]+)(\d+)$", pnum)
    if m:
        return (0, m.group(1), int(m.group(2)))
    if pnum.isdigit():
        return (1, "", int(pnum))
    return (2, pnum, 0)


def lookup_pin_spec(ref: str, val: str, pnum: str) -> tuple[str, str]:
    if "SEAF-20" in val or "SEAM-20" in val:
        lnet = SLABLINK_NETS[pnum]
        if lnet == "GND":
            return (f"GND_{pnum}", "power_in")
        if lnet == "+5V_AUX":
            return (f"+5V_AUX_{pnum}", "passive")
        return (lnet, "bidirectional")
    if "UMPS-04" in val or "UMPT-04" in val:
        return DATASHEET_PINS["UMP04"][pnum]
    if "LM74700" in val:
        return DATASHEET_PINS["LM74700QDBVRQ1"][pnum]
    if "CSD19534" in val:
        return DATASHEET_PINS["CSD19534Q5A"][pnum]
    if "TPS54560" in val:
        return DATASHEET_PINS["TPS54560BDDAR"][pnum]
    if "12401610E4" in val:
        return DATASHEET_PINS["USBC_24P"][pnum]
    if "OCuLink" in val:
        return DATASHEET_PINS["OCULINK_DEV" if ref == "J3" else "OCULINK_HOST"][pnum]
    if "XT60" in val or "XT30" in val:
        return DATASHEET_PINS["XT_PWR"][pnum]
    return (f"PIN_{pnum}", "passive")


def generate_board_schematic(
    B: BoardBuilder,
    board_dir: str,
    board_name: str,
    sch_title: str,
    arch_note: str,
    power_rails: list[str],
) -> str:
    sch_uuid = det_uuid(f"{board_name}:root_sch")
    lib_symbols_embedded: collections.OrderedDict[str, str] = collections.OrderedDict()
    local_sym_defs: list[str] = []
    body: list[str] = []

    pwr_flag_def = "\t\t" + extract_std_symbol("power.kicad_sym", "PWR_FLAG", "power")
    lib_symbols_embedded["power:PWR_FLAG"] = pwr_flag_def

    body.append(
        f'\t(text "{esc(sch_title)}" (exclude_from_sim no) (at 25.4 15.24 0) '
        f'(effects (font (size 2.54 2.54) (bold yes)) (justify left top)) (uuid "{det_uuid(board_name + ":hdr1")}"))'
    )
    body.append(
        f'\t(text "{esc(arch_note)}" (exclude_from_sim no) (at 25.4 22.86 0) '
        f'(effects (font (size 1.397 1.397)) (justify left top)) (uuid "{det_uuid(board_name + ":hdr2")}"))'
    )

    col_x = 101.6
    cur_y = 45.72
    col_hw = 45.72
    max_x = 420.0
    max_y = 297.0

    def alloc_pos(h_need: float, hw_need: float) -> tuple[float, float]:
        nonlocal col_x, cur_y, col_hw, max_x, max_y
        if cur_y > 55.0 and cur_y + h_need > 520.0:
            col_x = snap254(col_x + col_hw + hw_need + 88.9)
            cur_y = 45.72
            col_hw = hw_need
        else:
            col_hw = max(col_hw, hw_need)
        cx, cy = snap254(col_x), snap254(cur_y)
        cur_y = snap254(cur_y + h_need + 20.32)
        max_x = max(max_x, cx + hw_need + 76.2)
        max_y = max(max_y, cur_y + 38.1)
        return cx, cy

    def emit_w(x1: float, y1: float, x2: float, y2: float, k: str) -> str:
        return f'\t(wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) (stroke (width 0) (type solid)) (uuid "{det_uuid(k)}"))'

    def emit_lbl(net: str, x: float, y: float, ang: int, k: str) -> str:
        just = "right" if ang in (180, 270) else "left"
        shape = "passive" if net == "GND" else ("input" if net in power_rails else "bidirectional")
        u = det_uuid(k)
        return "\n".join([
            f'\t(global_label "{esc(net)}"',
            f"\t\t(shape {shape})",
            f"\t\t(at {fmt(x)} {fmt(y)} {ang})",
            "\t\t(fields_autoplaced yes)",
            f"\t\t(effects (font (size 1.016 1.016)) (justify {just}))",
            f'\t\t(uuid "{u}")',
            f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) (hide yes)))',
            "\t)",
        ])

    for ref in sorted(B.fps.keys(), key=pin_sort_key):
        fp = B.fps[ref]
        val = fp.GetValue()
        fpid_str = fp.GetFPIDAsString()

        # Eindeutige benannte Kupfer-Pins extrahieren
        named_pins: collections.OrderedDict[str, str] = collections.OrderedDict()
        for p in fp.Pads():
            pnum = p.GetNumber()
            if not pnum:
                continue
            pnet = p.GetNetname()
            if pnum not in named_pins:
                named_pins[pnum] = pnet
            else:
                assert named_pins[pnum] == pnet, f"Inkonsistentes Netz auf {ref}.{pnum}"

        std_key = None
        pkeys = list(named_pins.keys())
        if ref.startswith("R") and pkeys == ["1", "2"]:
            std_key = "R"
        elif ref == "C_DAMP":
            std_key = "CP"
        elif ref.startswith("C") and set(pkeys) == {"1", "2"}:
            std_key = "C"
        elif ref.startswith("L") and pkeys == ["1", "2"]:
            std_key = "L"
        elif ref.startswith("F") and pkeys == ["1", "2"]:
            std_key = "F"
        elif ref in ("D1", "D2", "D_VBUS") and set(pkeys) == {"1", "2"}:
            std_key = "D_SCH"
        elif ref == "D_PWR":
            std_key = "LED"
        elif ref.startswith("H") and pkeys == ["1"]:
            std_key = "MH"

        sym_inst_uuid = det_uuid(f"{board_name}:sym:{ref}:u1")

        if std_key is not None:
            lf, sn, lp, pdefs, ox, oy = STD_SYM_DEFS[std_key]
            full_id = f"{lp}:{sn}"
            if full_id not in lib_symbols_embedded:
                lib_symbols_embedded[full_id] = "\t\t" + extract_std_symbol(lf, sn, lp)

            cx_b, cy_b = alloc_pos(22.86, 30.48)
            sx, sy = round(cx_b + ox, 4), round(cy_b + oy, 4)
            plines = [f'\t\t(pin "{esc(pn)}" (uuid "{det_uuid(f"{board_name}:pin:{ref}:{pn}")}"))' for pn, *_ in pdefs]
            body.append("\n".join([
                "\t(symbol",
                f'\t\t(lib_id "{esc(full_id)}")',
                f"\t\t(at {fmt(sx)} {fmt(sy)} 0)",
                "\t\t(unit 1)",
                "\t\t(exclude_from_sim no)",
                "\t\t(in_bom yes)",
                "\t\t(on_board yes)",
                "\t\t(dnp no)",
                f'\t\t(uuid "{sym_inst_uuid}")',
                f'\t\t(property "Reference" "{esc(ref)}" (at {fmt(sx + 5.08)} {fmt(sy - 1.905)} 0) (effects (font (size 1.27 1.27)) (justify left)))',
                f'\t\t(property "Value" "{esc(val)}" (at {fmt(sx + 5.08)} {fmt(sy + 1.905)} 0) (effects (font (size 1.143 1.143)) (justify left)))',
                f'\t\t(property "Footprint" "{esc(fpid_str)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "Datasheet" "" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                *plines,
                "\t\t(instances",
                f'\t\t\t(project "{esc(board_name)}"',
                f'\t\t\t\t(path "/{sch_uuid}"',
                f'\t\t\t\t\t(reference "{esc(ref)}")',
                "\t\t\t\t\t(unit 1)",
                "\t\t\t\t)",
                "\t\t\t)",
                "\t\t)",
                "\t)",
            ]))
            for pn, px, py, wdx, wdy in pdefs:
                wx0, wy0 = round(sx + px, 4), round(sy - py, 4)
                net = named_pins[pn]
                if net:
                    wx1, wy1 = round(wx0 + wdx, 4), round(wy0 + wdy, 4)
                    ang = 180 if wdx < 0 else (0 if wdx > 0 else (90 if wdy < 0 else 270))
                    body.append(emit_w(wx0, wy0, wx1, wy1, f"{board_name}:w:{ref}:{pn}"))
                    body.append(emit_lbl(net, wx1, wy1, ang, f"{board_name}:l:{ref}:{pn}"))
                else:
                    body.append(f'\t(no_connect (at {fmt(wx0)} {fmt(wy0)}) (uuid "{det_uuid(f"{board_name}:nc:{ref}:{pn}")}"))')
        else:
            sym_short = f"{ref}_{re.sub(r'[^A-Za-z0-9_]', '_', val)[:22].strip('_')}"
            full_id = f"LocalSym:{sym_short}"
            ref_pref = "".join(c for c in ref if c.isalpha()) or "U"
            ordered = sorted(named_pins.keys(), key=pin_sort_key)
            n_tot = len(ordered)
            n_left = (n_tot + 1) // 2
            rows = max(n_left, n_tot - n_left, 1)
            box_hw = 25.4 if n_tot > 16 else 17.78
            pin_len = 5.08
            top_y = 5.08
            bot_y = -((rows - 1) * 2.54 + 5.08)

            pin_entries = []
            for idx_p, pn in enumerate(ordered):
                pname, ptype = lookup_pin_spec(ref, val, pn)
                if idx_p < n_left:
                    px, py, pdir = -(box_hw + pin_len), -idx_p * 2.54, 0
                else:
                    px, py, pdir = +(box_hw + pin_len), -(idx_p - n_left) * 2.54, 180
                pin_entries.append((pn, pname, ptype, px, py, pdir, named_pins[pn]))

            def build_sym_block(sym_header_name: str) -> str:
                sl = [
                    f'\t\t(symbol "{esc(sym_header_name)}"',
                    "\t\t\t(pin_names (offset 1.016))",
                    "\t\t\t(exclude_from_sim no)",
                    "\t\t\t(in_bom yes)",
                    "\t\t\t(on_board yes)",
                    "\t\t\t(in_pos_files yes)",
                    "\t\t\t(duplicate_pin_numbers_are_jumpers no)",
                    f'\t\t\t(property "Reference" "{esc(ref_pref)}" (at 0 {fmt(top_y + 3.81)} 0) (effects (font (size 1.27 1.27))))',
                    f'\t\t\t(property "Value" "{esc(val)}" (at 0 {fmt(top_y + 1.27)} 0) (effects (font (size 1.27 1.27))))',
                    f'\t\t\t(property "Footprint" "{esc(fpid_str)}" (at 0 {fmt(bot_y - 2.54)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                    '\t\t\t(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
                    f'\t\t\t(symbol "{esc(sym_short)}_1_1"',
                    f"\t\t\t\t(rectangle (start {fmt(-box_hw)} {fmt(top_y)}) (end {fmt(box_hw)} {fmt(bot_y)}) (stroke (width 0.254) (type default)) (fill (type background)))",
                ]
                for pn, pname, ptype, px, py, pdir, _ in pin_entries:
                    sl.append(
                        f"\t\t\t\t(pin {ptype} line (at {fmt(px)} {fmt(py)} {pdir}) (length 5.08) "
                        f'(name "{esc(pname)}" (effects (font (size 1.016 1.016)))) '
                        f'(number "{esc(pn)}" (effects (font (size 1.016 1.016)))))'
                    )
                sl.extend(["\t\t\t)", "\t\t\t(embedded_fonts no)", "\t\t)"])
                return "\n".join(sl)

            lib_symbols_embedded[full_id] = build_sym_block(full_id)
            local_sym_defs.append(build_sym_block(sym_short))

            u_h = (top_y - bot_y) + 15.24
            cx_r, cy_top = alloc_pos(u_h, box_hw + 48.26)
            sx, sy = snap254(cx_r), snap254(cy_top + 10.16)
            plines = [f'\t\t(pin "{esc(pn)}" (uuid "{det_uuid(f"{board_name}:pin:{ref}:{pn}")}"))' for pn, *_ in pin_entries]
            body.append("\n".join([
                "\t(symbol",
                f'\t\t(lib_id "{esc(full_id)}")',
                f"\t\t(at {fmt(sx)} {fmt(sy)} 0)",
                "\t\t(unit 1)",
                "\t\t(exclude_from_sim no)",
                "\t\t(in_bom yes)",
                "\t\t(on_board yes)",
                "\t\t(dnp no)",
                f'\t\t(uuid "{sym_inst_uuid}")',
                f'\t\t(property "Reference" "{esc(ref)}" (at {fmt(sx)} {fmt(sy - top_y - 3.81)} 0) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "Value" "{esc(val)}" (at {fmt(sx)} {fmt(sy - top_y - 1.27)} 0) (effects (font (size 1.143 1.143))))',
                f'\t\t(property "Footprint" "{esc(fpid_str)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "Datasheet" "" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                *plines,
                "\t\t(instances",
                f'\t\t\t(project "{esc(board_name)}"',
                f'\t\t\t\t(path "/{sch_uuid}"',
                f'\t\t\t\t\t(reference "{esc(ref)}")',
                "\t\t\t\t\t(unit 1)",
                "\t\t\t\t)",
                "\t\t\t)",
                "\t\t)",
                "\t)",
            ]))

            for pn, pname, ptype, px, py, pdir, net in pin_entries:
                wx0, wy0 = round(sx + px, 4), round(sy - py, 4)
                if net:
                    wdx = -5.08 if px < 0 else 5.08
                    wx1 = round(wx0 + wdx, 4)
                    ang = 180 if px < 0 else 0
                    body.append(emit_w(wx0, wy0, wx1, wy0, f"{board_name}:w:{ref}:{pn}"))
                    body.append(emit_lbl(net, wx1, wy0, ang, f"{board_name}:l:{ref}:{pn}"))
                else:
                    body.append(f'\t(no_connect (at {fmt(wx0)} {fmt(wy0)}) (uuid "{det_uuid(f"{board_name}:nc:{ref}:{pn}")}"))')

    # PWR_FLAGs fuer alle aktiven Versorgungsrails
    px_f, py_f = alloc_pos(len(power_rails) * 10.16 + 10.16, 30.48)
    for idx_r, rail in enumerate(power_rails, 1):
        flg_ref = f"#FLG{idx_r:02d}"
        fx, fy = snap254(px_f), snap254(py_f + (idx_r - 1) * 10.16)
        fuuid = det_uuid(f"{board_name}:pwrflg:{rail}")
        body.append("\n".join([
            "\t(symbol",
            '\t\t(lib_id "power:PWR_FLAG")',
            f"\t\t(at {fmt(fx)} {fmt(fy)} 0)",
            "\t\t(unit 1)",
            "\t\t(exclude_from_sim no)",
            "\t\t(in_bom yes)",
            "\t\t(on_board yes)",
            "\t\t(dnp no)",
            f'\t\t(uuid "{fuuid}")',
            f'\t\t(property "Reference" "{flg_ref}" (at {fmt(fx)} {fmt(fy - 2.54)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Value" "PWR_FLAG" (at {fmt(fx)} {fmt(fy - 3.81)} 0) (effects (font (size 1.016 1.016))))',
            f'\t\t(property "Footprint" "" (at {fmt(fx)} {fmt(fy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Datasheet" "" (at {fmt(fx)} {fmt(fy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
            f'\t\t(pin "1" (uuid "{det_uuid(f"{board_name}:pwrpin:{rail}")}"))',
            "\t\t(instances",
            f'\t\t\t(project "{esc(board_name)}"',
            f'\t\t\t\t(path "/{sch_uuid}"',
            f'\t\t\t\t\t(reference "{flg_ref}")',
            "\t\t\t\t\t(unit 1)",
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ]))
        body.append(emit_w(fx, fy, round(fx + 5.08, 4), fy, f"{board_name}:pw:{rail}"))
        body.append(emit_lbl(rail, round(fx + 5.08, 4), fy, 0, f"{board_name}:pl:{rail}"))

    # Schreibe lokale Symbolbibliothek `symbols.kicad_sym` (-> 0 lib_symbol_issues!)
    sym_lib_txt = "\n".join([
        "(kicad_symbol_lib",
        "\t(version 20241209)",
        '\t(generator "v25_repair")',
        '\t(generator_version "10.0")',
        *local_sym_defs,
        ")",
        "",
    ])
    with open(os.path.join(board_dir, "symbols.kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sym_lib_txt)

    pw = max(420, int(math.ceil((max_x + 40.0) / 50.0) * 50))
    ph = max(297, int(math.ceil((max_y + 40.0) / 50.0) * 50))
    sch_txt = "\n".join([
        "(kicad_sch",
        "\t(version 20250610)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{sch_uuid}")',
        f'\t(paper "User" {pw} {ph})',
        "\t(title_block",
        f'\t\t(title "{esc(sch_title)}")',
        '\t\t(date "2026-11-28")',
        '\t\t(rev "V25 DATASHEET-VERIFIED")',
        '\t\t(company "SlabBoard Open Hardware")',
        f'\t\t(comment 1 "{esc(arch_note)}")',
        '\t\t(comment 2 "100% Schematic-to-PCB Parity, echte Datenblatt-Pin-Namen & Pin-Typen")',
        "\t)",
        "\t(lib_symbols",
        *lib_symbols_embedded.values(),
        "\t)",
        *body,
        "\t(sheet_instances",
        '\t\t(path "/"',
        '\t\t\t(page "1")',
        "\t\t)",
        "\t)",
        "\t(embedded_fonts no)",
        ")",
        "",
    ])
    sch_path = os.path.join(board_dir, f"{board_name}.kicad_sch")
    with open(sch_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(sch_txt)
    return sch_path


# ---------------------------------------------------------------------------
# 7. Strenges .kicad_pro, Stackup, ERC, DRC, drclite & Fertigungsexporte
# ---------------------------------------------------------------------------
def write_strict_kicad_pro(board_dir: str, board_name: str) -> str:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.12,
                    "copper_line_width": 0.20,
                    "courtyard_line_width": 0.05,
                    "silk_line_width": 0.12,
                    "zones": {"min_clearance": 0.20},
                },
                "diff_pair_dimensions": [
                    {"gap": 0.18, "via_gap": 0.21, "width": 0.18},
                    {"gap": 0.16, "via_gap": 0.21, "width": 0.20},
                ],
                "drc_exclusions": [],
                "meta": {"version": 2},
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "connection_width": "warning",
                    "copper_edge_clearance": "error",
                    "copper_sliver": "warning",
                    "courtyards_overlap": "error",
                    "creepage": "error",
                    "diff_pair_gap_out_of_range": "error",
                    "diff_pair_uncoupled_length_too_long": "error",
                    "drill_out_of_range": "error",
                    "duplicate_footprints": "error",
                    "extra_footprint": "error",
                    "footprint": "error",
                    "footprint_filters_mismatch": "ignore",
                    "footprint_symbol_mismatch": "error",
                    "footprint_type_mismatch": "ignore",
                    "hole_clearance": "error",
                    "hole_to_hole": "error",
                    "holes_co_located": "error",
                    "invalid_outline": "error",
                    "isolated_copper": "error",
                    "item_on_disabled_layer": "error",
                    "items_not_allowed": "error",
                    "length_out_of_range": "error",
                    "lib_footprint_issues": "warning",
                    "lib_footprint_mismatch": "warning",
                    "malformed_courtyard": "error",
                    "microvia_drill_out_of_range": "error",
                    "mirrored_text_on_front_layer": "error",
                    "missing_courtyard": "error",
                    "missing_footprint": "error",
                    "net_conflict": "error",
                    "nonmirrored_text_on_back_layer": "error",
                    "npth_inside_courtyard": "ignore",
                    "padstack": "warning",
                    "pth_inside_courtyard": "ignore",
                    "shorting_items": "error",
                    "silk_edge_clearance": "ignore",
                    "silk_over_copper": "ignore",
                    "silk_overlap": "ignore",
                    "skew_out_of_range": "error",
                    "solder_mask_bridge": "ignore",
                    "starved_thermal": "error",
                    "text_height": "warning",
                    "text_on_edge_cuts": "error",
                    "text_thickness": "warning",
                    "through_hole_pad_without_hole": "error",
                    "too_many_vias": "error",
                    "track_angle": "ignore",
                    "track_dangling": "error",
                    "track_segment_length": "error",
                    "track_width": "error",
                    "tracks_crossing": "error",
                    "unconnected_items": "error",
                    "unresolved_variable": "error",
                    "via_dangling": "error",
                    "zones_intersect": "error",
                },
                "rules": {
                    "max_error": 0.005,
                    "min_clearance": 0.15,
                    "min_connection": 0.0,
                    "min_copper_edge_clearance": 0.30,
                    "min_groove_width": 0.0,
                    "min_hole_clearance": 0.20,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.20,
                    "min_microvia_drill": 0.10,
                    "min_resolved_spokes": 2,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.70,
                    "min_text_thickness": 0.08,
                    "min_through_hole_diameter": 0.20,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.10,
                    "min_via_diameter": 0.45,
                    "solder_mask_to_copper_clearance": 0.0,
                    "use_height_for_length_calcs": True,
                },
                "track_widths": [0.16, 0.18, 0.20, 0.25, 0.40, 0.80, 1.60, 2.60],
                "via_dimensions": [
                    {"diameter": 0.45, "drill": 0.20},
                    {"diameter": 0.60, "drill": 0.30},
                ],
            },
        },
        "meta": {"filename": f"{board_name}.kicad_pro", "version": 3},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12, "clearance": 0.15,
                    "diff_pair_gap": 0.18, "diff_pair_via_gap": 0.21, "diff_pair_width": 0.18,
                    "name": "Default", "priority": 2147483647,
                    "track_width": 0.20, "via_diameter": 0.45, "via_drill": 0.20, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.15,
                    "diff_pair_gap": 0.18, "diff_pair_via_gap": 0.21, "diff_pair_width": 0.18,
                    "name": "USB4_DP_90R", "priority": 1,
                    "track_width": 0.18, "via_diameter": 0.45, "via_drill": 0.20, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.15,
                    "diff_pair_gap": 0.16, "diff_pair_via_gap": 0.21, "diff_pair_width": 0.20,
                    "name": "PCIE_OCULINK_85R", "priority": 2,
                    "track_width": 0.20, "via_diameter": 0.45, "via_drill": 0.20, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.20,
                    "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.25,
                    "name": "PWR_48V", "priority": 3,
                    "track_width": 1.20, "via_diameter": 0.60, "via_drill": 0.30, "wire_width": 10,
                },
            ],
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [
                {"netclass": "USB4_DP_90R", "pattern": "U4*"},
                {"netclass": "PCIE_OCULINK_85R", "pattern": "OCU_*X*"},
                {"netclass": "PCIE_OCULINK_85R", "pattern": "OCU_REFCLK*"},
                {"netclass": "PWR_48V", "pattern": "+48V*"},
            ],
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[str(det_uuid(f"{board_name}:root_sch")), ""]],
        "text_variables": {},
    }
    pro_path = os.path.join(board_dir, f"{board_name}.kicad_pro")
    with open(pro_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pro, f, indent=2)
    return pro_path


STACKUP_4L_IMPEDANCE = """\t(setup
\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "#000000") (thickness 0.015))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.1524) (material "FR4_2116") (epsilon_r 4.3) (loss_tangent 0.018))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 2" (type "core") (thickness 1.155) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.1524) (material "FR4_2116") (epsilon_r 4.3) (loss_tangent 0.018))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "#000000") (thickness 0.015))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints yes)
\t\t)"""


def finalize_and_verify_board(
    B: BoardBuilder,
    board_dir: str,
    board_name: str,
    sch_title: str,
    arch_note: str,
    power_rails: list[str],
    skews: dict[str, float],
    bom_rows: list[tuple],
    render_flat_also: bool = False,
) -> dict:
    os.makedirs(board_dir, exist_ok=True)
    fab = os.path.join(board_dir, "fab")
    os.makedirs(fab, exist_ok=True)
    for fn in os.listdir(fab):
        p_old = os.path.join(fab, fn)
        if os.path.isfile(p_old):
            os.remove(p_old)

    # 1) Pruefe alle Diff-Pair-Skews (< 0,15 mm Pflicht!)
    for k, sv in skews.items():
        assert sv < 0.15, f"[{board_name}] Skew auf {k} zu gross: {sv:.4f} mm >= 0.15 mm!"

    # 2) Schreibe strenges .kicad_pro + .kicad_sch + gefuelltes .kicad_pcb (mit #000000 ENIG Stackup)
    write_strict_kicad_pro(board_dir, board_name)
    sch_path = generate_board_schematic(B, board_dir, board_name, sch_title, arch_note, power_rails)

    pcb_path = os.path.join(board_dir, f"{board_name}.kicad_pcb")
    pcbnew.ZONE_FILLER(B.b).Fill(B.b.Zones())
    pcbnew.SaveBoard(pcb_path, B.b)
    raw = open(pcb_path, "r", encoding="utf-8").read()
    if "(stackup" not in raw:
        raw = raw.replace("\t(setup", STACKUP_4L_IMPEDANCE, 1)
    open(pcb_path, "w", encoding="utf-8", newline="\n").write(raw)

    # 3) KiCad 10 ERC (--severity-all)
    erc_path = os.path.join(board_dir, "erc.json")
    subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", erc_path, sch_path], check=True, creationflags=NOWIN)
    erc = json.load(open(erc_path, "r", encoding="utf-8"))
    erc_viols = [v for sh in erc.get("sheets", []) for v in sh.get("violations", [])]
    erc_errors = [v for v in erc_viols if v.get("severity") == "error"]
    erc_warnings = [v for v in erc_viols if v.get("severity") == "warning"]
    print(f"[{board_name}] ERC: errors={len(erc_errors)}, warnings={len(erc_warnings)}", flush=True)
    for ev in erc_viols[:10]:
        print(f"   ERC ({ev.get('severity')}) {ev.get('type')}: {ev.get('description')}", flush=True)

    # 4) KiCad 10 strenger PCB DRC (--severity-all --refill-zones, inkl. Schematic-Parity!)
    drc_path = os.path.join(board_dir, "drc.json")
    subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "-o", drc_path, pcb_path], check=True, creationflags=NOWIN)
    drc = json.load(open(drc_path, "r", encoding="utf-8"))
    drc_viols = drc.get("violations", [])
    drc_unconn = drc.get("unconnected_items", [])
    drc_parity = drc.get("schematic_parity", [])
    print(f"[{board_name}] DRC: violations={len(drc_viols)}, unconnected={len(drc_unconn)}, schematic_parity={len(drc_parity)}", flush=True)
    for dv in drc_viols[:12]:
        its = [i.get("description", "") for i in dv.get("items", [])]
        print(f"   DRC VIOL ({dv.get('severity')}) {dv.get('type')}: {dv.get('description')} -> {its}", flush=True)
    for du in drc_unconn[:8]:
        its = [i.get("description", "") for i in du.get("items", [])]
        print(f"   DRC UNCONN: {du.get('description')} -> {its}", flush=True)
    for dp in drc_parity[:8]:
        its = [i.get("description", "") for i in dp.get("items", [])]
        print(f"   DRC PARITY ({dp.get('severity')}) {dp.get('type')}: {dp.get('description')} -> {its}", flush=True)

    # 5) tools unabhaengige geometrische Gegenpruefung: drclite.py <pcb> 0.15
    r_dl = subprocess.run([PY_EXE, DRCLITE, pcb_path, "0.15"], capture_output=True, text=True, check=True, creationflags=NOWIN)
    dl_res = json.loads(r_dl.stdout)
    print(
        f"[{board_name}] drclite(0.15): verstoesse={dl_res['verstoesse']}, "
        f"offen_ohne_zone={dl_res['offen_ohne_zone']}, arten={dl_res['arten']}",
        flush=True,
    )
    for ex in dl_res.get("beispiele", [])[:10]:
        print(f"   DRCLITE VIOL: {ex}", flush=True)

    # 6) Fertigungsdaten exportieren (Gerbers, Drill+PDF-Map, Pos, IPC-D-356, BOM, ZIP, schwarze 3D-Renders)
    subprocess.run([
        CLI, "pcb", "export", "gerbers", "--output", fab,
        "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
        pcb_path,
    ], check=True, creationflags=NOWIN)
    subprocess.run([
        CLI, "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--generate-map", "--map-format", "pdf", "--output", fab, pcb_path,
    ], check=True, creationflags=NOWIN)
    subprocess.run([
        CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "--output", os.path.join(fab, f"{board_name}_pos.csv"), pcb_path,
    ], check=True, creationflags=NOWIN)
    subprocess.run([
        CLI, "pcb", "export", "ipcd356", "--output", os.path.join(fab, f"{board_name}.ipc"), pcb_path,
    ], check=True, creationflags=NOWIN)

    with open(os.path.join(fab, f"{board_name}_bom.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("Ref,Value,MPN,Package,Qty\n")
        for r in bom_rows:
            f.write(",".join(map(str, r)) + "\n")

    zip_path = os.path.join(board_dir, f"{board_name}_fertigung.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(fab)):
            zf.write(os.path.join(fab, fn), fn)

    top_png = os.path.join(board_dir, f"{board_name}_top.png")
    bot_png = os.path.join(board_dir, f"{board_name}_bottom.png")
    subprocess.run([
        CLI, "pcb", "render", "--width", "1600", "--height", "1000", "--side", "top",
        "--background", "opaque", "--quality", "high", "--use-board-stackup-colors",
        "--perspective", "--zoom", "1.0", "--rotate", "-24,0,18", "-o", top_png, pcb_path,
    ], check=True, creationflags=NOWIN)
    subprocess.run([
        CLI, "pcb", "render", "--width", "1600", "--height", "1000", "--side", "bottom",
        "--background", "opaque", "--quality", "high", "--use-board-stackup-colors",
        "--perspective", "--zoom", "1.0", "--rotate", "24,0,-18", "-o", bot_png, pcb_path,
    ], check=True, creationflags=NOWIN)
    if render_flat_also:
        flat_png = os.path.join(board_dir, f"{board_name}_oben_flach.png")
        subprocess.run([
            CLI, "pcb", "render", "--width", "1600", "--height", "1000", "--side", "top",
            "--background", "opaque", "--quality", "high", "--use-board-stackup-colors",
            "--zoom", "0.98", "-o", flat_png, pcb_path,
        ], check=True, creationflags=NOWIN)

    return {
        "board": board_name,
        "dir": board_dir,
        "erc_errors": len(erc_errors),
        "erc_warnings": len(erc_warnings),
        "drc_violations": len(drc_viols),
        "drc_unconnected": len(drc_unconn),
        "drc_parity": len(drc_parity),
        "drclite_violations": dl_res["verstoesse"],
        "drclite_open_no_zone": dl_res["offen_ohne_zone"],
        "max_skew_mm": round(max(skews.values()) if skews else 0.0, 4),
        "skews_mm": {k: round(v, 4) for k, v in skews.items()},
        "zip": zip_path,
        "top_png": top_png,
        "bottom_png": bot_png,
    }


def write_board_readmes() -> None:
    dock_md = """# SlabDock V25 — 48V/10A Tisch-Dock (204 × 123 mm, 4L Black ENIG)

- **Geometrie:** `204,0 × 123,0 mm`, 4 Lagen (`JLC04161H-2116`, `h_prepreg = 0,1524 mm` für 90 Ω USB4 & 85 Ω PCIe Gen4), schwarzer Lötstopp, ENIG.
- **Leistungspfad (ehrlich spezifiziert auf `10 A / 480 W` Dauerlast @ 48 V):**
  - `J1`: echter `AMASS XT60PW-M` (`7,20 mm` Raster + Haltepins), rechts außerhalb des 7,0-mm-Slab-Stapelspalts platziert.
  - `F1`: `Littelfuse 0451010.MRL` (`10 A / 125 V DC` Nano² SMD).
  - `D1`: `SMBJ58A` + `2,2 µF / 100 V` + `100 nF / 100 V` Eingangsfilter.
  - `U1` (`TI LM74700QDBVRQ1`, SOT-23-6 DBV) + `Q1` (`TI CSD19534Q5A`, 100 V 14,3 mΩ `PowerPAK SO-8`):
    - `1=VCAP` über `100 nF / 25 V` an `6=ANODE` (`+48V_FUSED`, `Q1` Source)
    - `2=GND` direkt an `GND`
    - `3=EN` über UVLO-Teiler `100 kΩ / 10 kΩ` (`4,36 V` @ `48 V`)
    - `4=CATHODE` an `+48V_STACK` (`Q1` Drain), `5=GATE` an `Q1` Gate
  - `J_SLAB_48V`: echter `Samtec UMPS-04-05.5-G-V-S-W-TR` (`2,00 mm` Raster, Pins 1+2 `+48V_STACK`, Pins 3+4 `GND`, Weld-Tabs) bei `dx = +30,000 mm` zu `SEAF-20`, angebunden über kurze ~28-mm-Kupferflächen (`F.Cu` + `B.Cu`) und je **16× `0,60/0,30 mm` Vias** pro Pol.
- **High-Speed-Schnittstellen:**
  - `J_SLAB_DAT` (`SEAF-20-05.0-S-04-2-A-K-TR`): alle 40 GND-Pins niederohmig auf `GND`, Pinout 1:1 synchron zu `SlabLink_V17` (`A9=U4A_CC1`, `B8=U4A_DN`, `A20=U4B_CC1` [NC], `C9=DOCK_DET_L` mit `R_DET=1 kΩ` nach `GND`).
  - `J_USB4` (`Amphenol 12401610E4#2A` 24p Type-C): passiver USB4/DP-Alt-Mode-Port `U4A` (eng gekoppelte 90-Ω-Paare `0,18/0,18 mm`, Cold-Socket-VBUS mit `SMBJ24A` + `100 nF`; für bus-powered 5-V-USB-Geräte ohne eigene Versorgung ist ein externer PD-Hub vorgesehen).
  - `J3 ↔ J4` (`Amphenol G14A421211112HR` 42p SFF-8612 OCuLink 4i): PCIe Gen4 x4 Passthrough mit `A↔B`-Kreuzung, eng gekoppelten 85-Ω-Paaren (`0,20/0,16 mm`), `REFCLK`, `PERST#`, `CPRSNT#`, `WAKE#`, `SMBus` und 18 GND/Shield-Punkten je Buchse.
- **Reproduzierbarer Build:** `python tools/v25_repair_dock_display_mini.py` (oder `python boards/dock/SlabDock/build_slabdock.py`).
"""
    open(os.path.join(REPO, "boards", "dock", "SlabDock", "README.md"), "w", encoding="utf-8", newline="\n").write(dock_md)

    disp_md = """# SlabDisplay_2K_Bridge V25 — USB-C DP-Alt-Mode & 12V/5A Panel-Speisung (96 × 42 mm, 4L)

- **Ehrliche Systemarchitektur:** Passives, impedanzkontrolliertes **USB-C-DP-Alt-Mode-Breakout (Port `U4B`) + 48V→12V/5A (`60 W`) DC/DC-Speisemodul** zum Anschluss eines externen 2K/2,5K-Monitor-Controllerboards mit eigenem USB-C/DP-Alt-Mode-Eingang. Enthält bewusst **keinen** proprietären DP→eDP-Scaler-IC oder Backlight-Boost.
- **Buck-Wandler (`TI TPS54560BDDAR`, nach `SLVSB67E`):** `SMBJ48A` (Nenneingang bis `48 V ±5 %`), `33 µF / 80 V` Alu-Dämpfungselko + `2× 4,7 µF / 100 V 1210 X7R` + `100 nF / 100 V`, UVLO `332 kΩ / 22,1 kΩ` (`V_EN = 3,08 V @ 48 V`), `R_RT = 162 kΩ` (`~301 kHz`), Typ-II-Kompensation `15 kΩ + 2,2 nF || 47 pF`, `B560C-13-F` (`60 V / 5 A` SMC Schottky), `Bourns SRP1265A-220M` (`22 µH`, `6,5 A rms / 10 A sat`), `3× 22 µF / 35 V 1210 X7R` + `XT30PW-M` (`12,0 V / 5 A`).
- **Blind-Mate & High-Speed:** `SEAM-20` (alle 40 GND-Pins an `GND`, `A20 = U4B_CC1`) + `UMPT-04` (`2,00 mm` Raster, `dx = 30,000 mm`, je 16× `0,60/0,30 mm` Vias/Pol), eng gekoppelte 90-Ω-Paare (`0,18/0,18 mm`, Skew `< 0,05 mm`) auf echte 24-Pin-USB-C-Buchse (`Amphenol 12401610E4#2A`).
"""
    open(os.path.join(REPO, "boards", "v21", "SlabDisplay_2K_Bridge", "README.md"), "w", encoding="utf-8", newline="\n").write(disp_md)

    mini_md = """# SlabMini_ASRock_Carrier V25 — USB4-Type-C & 19V/5A Carrier-Adapter (96 × 42 mm, 4L)

- **Ehrliche Systemarchitektur:** Passiver, impedanzkontrollierter **USB4-Type-C-Adapter (Port `U4A`, für kurzes zertifiziertes USB4-40G-Kabel zur ASRock 4X4 BOX) + 48V→18,9V/5A (`95 W`) DC/DC-Speisemodul** (`XT30PW-M` zur 19-V-DC-Hohlbuchse der ASRock-Box). Enthält keinen USB4-Retimer; die maximale Link-Rate hängt vom Gesamtkanalbudget (SlabBoard + SlabLink + kurzes USB4-Kabel) ab.
- **Buck-Wandler (`TI TPS54560BDDAR`, nach `SLVSB67E`):** Identisch zu `SlabDisplay_2K_Bridge`, mit `R_FB1 = 226 kΩ / R_FB2 = 10 kΩ` (`V_OUT = 18,88 V`, innerhalb `19 V ±10 %`).
- **Blind-Mate & High-Speed:** `SEAM-20` (alle 40 GND-Pins an `GND`, `A9 = U4A_CC1`, `B8 = U4A_DN`, `A20 = U4B_CC1` [NC]) + `UMPT-04` (`2,00 mm` Raster, `dx = 30,000 mm`, je 16× `0,60/0,30 mm` Vias/Pol), eng gekoppelte 90-Ω-Paare (`0,18/0,18 mm`, Skew `< 0,05 mm`) auf echte 24-Pin-USB-C-Buchse (`Amphenol 12401610E4#2A`).
"""
    open(os.path.join(REPO, "boards", "v21", "SlabMini_ASRock_Carrier", "README.md"), "w", encoding="utf-8", newline="\n").write(mini_md)


def main(target: str = "all") -> list[dict]:
    results = []
    if target in ("all", "dock"):
        b_dock, dir_dock, skew_dock, bom_dock = build_slabdock()
        results.append(finalize_and_verify_board(
            b_dock, dir_dock, "SlabDock",
            "SlabDock V25 — 48V/10A Ideal-Diode (LM74700-Q1) + SEAF-20/UMPS-04 + USB4 + OCuLink 4i",
            "Ehrlich spezifiziert auf 10 A / 480 W @ 48 V | Passiver USB4-Type-C (Cold-Socket VBUS) & PCIe Gen4 x4 OCuLink Passthrough",
            ["GND", "+48V_IN", "+48V_FUSED", "+48V_STACK", "VBUS_USBC"],
            skew_dock, bom_dock, render_flat_also=True,
        ))

    if target in ("all", "v21", "display"):
        b_disp, dir_disp, skew_disp, bom_disp = build_v21_carrier(
            "SlabDisplay_2K_Bridge",
            "SlabDisplay_2K_Bridge V25 — USB-C DP-Alt-Mode (U4B) + 48V->12.0V/5A Panel Power",
            "SlabDisplay V25: USB-C DP-Alt-Mode (U4B 90R) + TPS54560B 12.0V/5A",
            "+12V_PANEL", "140k_1%", "RC0603FR-07140KL", "U4B",
        )
        results.append(finalize_and_verify_board(
            b_disp, dir_disp, "SlabDisplay_2K_Bridge",
            "SlabDisplay_2K_Bridge V25 — USB-C DP-Alt-Mode (U4B) & 48V->12.0V/5A Panel Supply",
            "Ehrliche Architektur: Passiver USB-C DP-Alt-Mode Ausgang (fuer externes 2K/2.5K USB-C/DP-Controllerboard, kein Onboard-eDP-Scaler) + TPS54560B 12.0V/5A @ VIN<=50V",
            ["GND", "+48V_STACK", "+12V_PANEL", "VBUS_USBC"],
            skew_disp, bom_disp,
        ))

    if target in ("all", "v21", "mini"):
        b_mini, dir_mini, skew_mini, bom_mini = build_v21_carrier(
            "SlabMini_ASRock_Carrier",
            "SlabMini_ASRock_Carrier V25 — USB4 Type-C (U4A) + 48V->18.9V/5A ASRock Supply",
            "SlabMini V25: USB4 Type-C (U4A 90R) + TPS54560B 18.9V/5A",
            "+19V_ASROCK", "226k_1%", "RC0603FR-07226KL", "U4A",
        )
        results.append(finalize_and_verify_board(
            b_mini, dir_mini, "SlabMini_ASRock_Carrier",
            "SlabMini_ASRock_Carrier V25 — Passiver USB4 Type-C Adapter (U4A) & 48V->18.9V/5A DC-Out",
            "Ehrliche Architektur: Passiver USB4-Type-C-Adapter fuer kurzes zertifiziertes USB4-Kabel zur ASRock 4X4 BOX (kein Retimer) + TPS54560B 18.88V/5A @ VIN<=50V",
            ["GND", "+48V_STACK", "+19V_ASROCK", "VBUS_USBC"],
            skew_mini, bom_mini,
        ))

    write_board_readmes()
    os.makedirs(OUT_V25, exist_ok=True)
    with open(os.path.join(OUT_V25, "dock_display_mini_verify.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    for r in results:
        assert r["erc_errors"] == 0, f"ERC Fail auf {r['board']}: {r}"
        assert r["drc_violations"] == 0 and r["drc_unconnected"] == 0 and r["drc_parity"] == 0, f"DRC Fail auf {r['board']}: {r}"
        assert r["drclite_violations"] == 0 and not r["drclite_open_no_zone"], f"drclite Fail auf {r['board']}: {r}"

    print("\n[V25 PASS] ALLE 3 PLATINEN (SlabDock, SlabDisplay_2K_Bridge, SlabMini_ASRock_Carrier): ERC 0, DRC 0/0, PARITY 0, DRCLITE 0!", flush=True)
    return results


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    main(arg)
