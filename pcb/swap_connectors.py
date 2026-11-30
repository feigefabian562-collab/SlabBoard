# -*- coding: utf-8 -*-
"""K2 – J1/J2 (DDR5-SO-DIMM) und J3 (OCuLink) in SlabBoard.kicad_pcb auf die echten Footprints umstellen.
Vorher: Leiterplatteneditor geschlossen (tool.md). Laeuft mit KiCads python.exe aus dem Projektordner.
"""
import pcbnew, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BOARD = os.path.join(ROOT, "SlabBoard.kicad_pcb")
LIBDIR = os.path.join(ROOT, "lib", "Slab.pretty")

SWAP = {
    "J1": ("Slab_DDR5_SODIMM_262_Amphenol_10157422_B", "DDR5 SO-DIMM Kanal A (4,0 mm)"),
    "J2": ("Slab_DDR5_SODIMM_262_Amphenol_10157422_B", "DDR5 SO-DIMM Kanal B (8,0 mm!)"),
    "J3": ("Slab_OCuLink_4i_Amphenol_G14A421211112HR", "OCuLink 4i"),
}

# Neue Positionen (K3, abgeleitet aus dem Platzierungsplan auf User.Drawings
# und der Amphenol-Familie 4,0/8,0 mm):
#  - J1 (Kanal A, 4,0-mm-Sockel): Sollzone y 69-103 -> (188, 72), B.Cu, Modul zeigt zur Platinenmitte
#  - J2 (Kanal B): HDMI-Shellpins (J15) blockieren die Padzeilen an der Sollzone y 33-67 ->
#    auf y=51,2 angehoben. Damit das B-Modul ueber J1s Sockel gefuehrt werden kann, braucht J2
#    den 8,0-mm-Sockel (Amphenol 10162981* RVS) - an Fabian (STATUS.md).
#  - J3: +1,5 mm nach innen (Kupfer-Randabstand 0,5 mm).
#  - WLAN-Stapel (J6/H9/M3): aus dem Padfeld von J1/J2 an die Planposition "WLAN M.2 2230"
#    (User.Comments: x 191,9-222,1 / y 117-139) verschoben.
# Alle Verschiebungen gegenueber dem 3D-Modell V5/V6 in STATUS.md dokumentiert.
MOVE = {
    "J1": (188.0, 72.0),
    "J2": (188.0, 51.2),
    "J3": (216.0, 39.5),
    "J6": (163.0, 97.0),
    "H9": (190.0, 97.0),
    "M3": (175.0, 97.0),
}

board = pcbnew.LoadBoard(BOARD)
if board is None:
    print("FEHLER: Platine konnte nicht geladen werden:", BOARD)
    sys.exit(1)
io = pcbnew.PCB_IO_MGR()
plugin = io.FindPlugin(io.KICAD_SEXP)

for ref, (fpname, value) in SWAP.items():
    old = board.FindFootprintByReference(ref)
    if not old:
        print("FEHLER: %s nicht gefunden" % ref)
        continue
    pos = old.GetPosition()
    rot = old.GetOrientationDegrees()
    layer = old.GetLayer()
    if ref in MOVE:
        pos = pcbnew.VECTOR2I(int(MOVE[ref][0] * 1e6), int(MOVE[ref][1] * 1e6))
    fp = plugin.FootprintLoad(LIBDIR, fpname)
    if fp is None:
        print("FEHLER: %s konnte nicht geladen werden" % fpname)
        continue
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pos)
    fp.SetOrientationDegrees(rot)
    fp.SetLayer(layer)
    fp.SetFPID(pcbnew.LIB_ID("Slab", fpname))
    board.Remove(old)
    board.Add(fp)
    print("getauscht: %s -> %s at (%.2f, %.2f) rot=%.1f layer=%s pads=%d"
          % (ref, fpname, pos.x / 1e6, pos.y / 1e6, rot, pcbnew.LayerName(layer), len(list(fp.Pads()))))

# Reine Positionsverschiebungen (J6/H9/M3) – ohne Footprint-Tausch
for ref, (mx, my) in MOVE.items():
    if ref in SWAP:
        continue
    fp = board.FindFootprintByReference(ref)
    if not fp:
        print("FEHLER: %s nicht gefunden" % ref)
        continue
    old = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(int(mx * 1e6), int(my * 1e6)))
    print("verschoben: %s (%.2f, %.2f) -> (%.2f, %.2f)" % (ref, old.x / 1e6, old.y / 1e6, mx, my))

pcbnew.SaveBoard(BOARD, board)
print("gespeichert:", BOARD)
