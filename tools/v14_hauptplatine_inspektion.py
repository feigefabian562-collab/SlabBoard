# Slab V14 – Inspektion Hauptplatine v13 (nur lesen): R300/R301, J3, Edge.Cuts-Elemente
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.ToMM
for f in b.GetFootprints():
    if f.GetReference() in ("R300", "R301", "J3"):
        bb = f.GetBoundingBox(False, False)
        print(f.GetReference(), "at", MM(f.GetPosition().x), MM(f.GetPosition().y), "layer", f.GetLayerName(),
              "bbox", MM(bb.GetX()), MM(bb.GetY()), MM(bb.GetWidth()), MM(bb.GetHeight()))
        for pd in f.Pads():
            print("  pad", pd.GetNumber(), pd.GetNetname(), "pos", MM(pd.GetPosition().x), MM(pd.GetPosition().y), "size", MM(pd.GetSize().x), MM(pd.GetSize().y))
        for s in f.GraphicalItems():
            if s.GetLayerName() == "Edge.Cuts":
                sbb = s.GetBoundingBox()
                print("  edgecut", s.GetShape(), "bbox", MM(sbb.GetX()), MM(sbb.GetY()), MM(sbb.GetWidth()), MM(sbb.GetHeight()))
print("--- board-level Edge.Cuts:")
for d in b.GetDrawings():
    if d.GetLayerName() == "Edge.Cuts":
        bb = d.GetBoundingBox()
        print(d.GetClass(), d.GetShape() if hasattr(d, "GetShape") else "-", "bbox", MM(bb.GetX()), MM(bb.GetY()), MM(bb.GetWidth()), MM(bb.GetHeight()))
print("--- board bbox:", MM(b.GetBoardEdgesBoundingBox().GetX()), MM(b.GetBoardEdgesBoundingBox().GetY()), MM(b.GetBoardEdgesBoundingBox().GetWidth()), MM(b.GetBoardEdgesBoundingBox().GetHeight()))
print("--- Edge.Cuts bbox:", MM(b.GetBoundingBox().GetWidth()))
# Anzahl Bauteile/Tracks
print("footprints", len(list(b.GetFootprints())), "tracks", len(list(b.GetTracks())))
