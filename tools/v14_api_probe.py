# Slab V14 – API-Probe KiCad 10 (nur lesen, erzeugt keine Aenderungen)
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
print("version", pcbnew.Version())
# FP_SHAPE-Methoden pruefen
fp = None
for f in b.GetFootprints():
    if f.GetReference().startswith("P"):
        fp = f
        break
if fp:
    for s in fp.GraphicalItems():
        print("shape", s.GetShape(), "layer", s.GetLayerName(), "has GetCenter", hasattr(s, "GetCenter"), "has GetEnd", hasattr(s, "GetEnd"), "has SetEnd", hasattr(s, "SetEnd"), "has SetCenter", hasattr(s, "SetCenter"), "has GetStart", hasattr(s, "GetStart"), "has GetRadius", hasattr(s, "GetRadius"), "has SetShape", hasattr(s, "SetShape"), "has GetStroke", hasattr(s, "GetStroke"))
        if hasattr(s, "GetRadius"):
            print("radius", pcbnew.ToMM(s.GetRadius()))
        break
# Pad-Methoden
for f in b.GetFootprints():
    if f.GetReference() == "J2":
        for p in f.Pads():
            print("pad", p.GetNumber(), "pos", pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), "size", pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y), "has SetSize", hasattr(p, "SetSize"), "has SetPosition", hasattr(p, "SetPosition"))
        break
# Text-Methoden
for t in b.GetDrawings():
    if t.GetClass() == "PCB_TEXT":
        print("text", t.GetText(), "layer", t.GetLayerName(), "size", pcbnew.ToMM(t.GetTextHeight()), "has SetTextSize", hasattr(t, "SetTextSize"), "has SetTextThickness", hasattr(t, "SetTextThickness"))
# Via-Methoden
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        print("via", pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), "net", t.GetNetname(), "has SetPosition", hasattr(t, "SetPosition"))
# Edge.Cuts-Elemente
n_ec = 0
for d in b.GetDrawings():
    if d.GetLayerName() == "Edge.Cuts":
        n_ec += 1
print("edgecuts_drawings", n_ec)
for f in b.GetFootprints():
    for s in f.GraphicalItems():
        if s.GetLayerName() == "Edge.Cuts":
            print("fp edgecut", f.GetReference(), s.GetShape(), "bbox", pcbnew.ToMM(s.GetBoundingBox().GetWidth()), "x", pcbnew.ToMM(s.GetBoundingBox().GetHeight()))
