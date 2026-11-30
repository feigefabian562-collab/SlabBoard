# dsh_report.py - Ist-Zustand der Platine ausgeben (read-only)
# Laeuft mit KiCads python.exe: "AppData\Local\Programs\KiCad\10.0\bin\python.exe" pcb\dsh_report.py
import pcbnew, os, sys

board_path = os.path.join(os.path.dirname(__file__), "..", "SlabBoard.kicad_pcb")
board = pcbnew.LoadBoard(board_path)

fps = list(board.GetFootprints())
print("Footprints: %d" % len(fps))
for f in sorted(fps, key=lambda x: x.GetReference()):
    ref = f.GetReference()
    val = f.GetValue()
    pos = f.GetPosition()
    x = pos.x / 1e6
    y = pos.y / 1e6
    layer = pcbnew.LayerName(f.GetLayer())
    pads = list(f.Pads())
    lib_id = f.GetFPID().GetUniStringLibId()
    lib_nick = str(f.GetFPID().GetLibNickname())
    print("  %-6s %-45s at (%7.2f, %7.2f) rot=%-7.1f %-6s pads=%-4d lib=%s:%s" % (
        ref, val[:45], x, y, f.GetOrientationDegrees(), layer, len(pads), lib_nick, lib_id[:60]))

tracks = list(board.GetTracks())
vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T]
segs = [t for t in tracks if t.Type() == pcbnew.PCB_TRACK_T]
print("Tracks: %d (davon Vias %d)" % (len(tracks), len(vias)))

zones = []
for i in range(pcbnew.PCB_LAYER_ID_COUNT):
    zs = board.Zones(i)
    zones.extend(list(zs))
print("Zonen: %d" % len(zones))
for z in zones:
    print("  Zone net=%-8s layer=%-8s corners=%d" % (z.GetNetname(), pcbnew.LayerName(z.GetLayer()), z.GetNumCorners()))

print("Drawings:")
for d in board.GetDrawings():
    if d.Type() == pcbnew.PCB_TEXT_T:
        t = d.GetText()
        if t.strip():
            pos = d.GetPosition()
            print("  Text layer=%-9s (%7.2f,%7.2f) '%s'" % (pcbnew.LayerName(d.GetLayer()), pos.x/1e6, pos.y/1e6, t.strip()[:70]))
    elif d.Type() == pcbnew.PCB_SHAPE_T:
        sh = d.GetShape()
        if sh in (pcbnew.SHAPE_T_RECT, pcbnew.SHAPE_T_SEGMENT):
            layer = pcbnew.LayerName(d.GetLayer())
            if layer.startswith("User") or layer == "Edge.Cuts":
                bb = d.GetBoundingBox()
                w = (bb.GetRight()-bb.GetLeft())/1e6
                h = (bb.GetBottom()-bb.GetTop())/1e6
                print("  Shape layer=%-9s rect %6.2f x %6.2f @ (%7.2f,%7.2f)" % (layer, w, h, (bb.GetLeft()+w/2)/1, (bb.GetTop()+h/2)/1))

# Kanten
edges = []
for d in board.GetDrawings():
    if d.GetLayerName() == "Edge.Cuts" and d.Type() == pcbnew.PCB_SHAPE_T:
        edges.append(d)
print("Edge.Cuts Zeichnungen: %d" % len(edges))
bb = board.GetBoardEdgesBoundingBox()
print("Platinenumriss ca.: %.2f x %.2f mm, (%s)" % ((bb.GetRight()-bb.GetLeft())/1e6, (bb.GetBottom()-bb.GetTop())/1e6, bb))

nets = board.GetNetCount()
print("Netze: %d" % nets)
