# Slab V14 – OCuLink-Nachfix der v13-Hauptplatine (laeuft mit dem Python von KiCad 10), idempotent.
# Reihenfolge dokumentiert:
#   1) tools\v13_hauptplatine_start.py  (nur einmal: baut pcb\SlabBoard_v13.kicad_pcb NEU aus dem Wurzel-Board + kopiert .kicad_pro/.kicad_dru)
#   2) DIESES Skript: laedt pcb\SlabBoard_v13.kicad_pcb, behebt, speichert
#   3) kicad-cli pcb drc -> out\v13\drc_hauptplatine_v13_nachfix.json
#
# Fixes:
#   a) R300/R301 (OCU_PRSNT_L/OCU_WAKE_L-Pull-ups, 10k 0603): lagen bei der Spiralplatzierung
#      gegen/ueber die Platinenkontur (Rechteck auf Edge.Cuts) und in den Rand. Neue Suche mit
#      Edge.Cuts-Boundingboxen + Randabstand >= 0,5 mm zu allem, Zielregion nahe J3 (216, 39,5),
#      bei Bedarf weiter innen. Netze der Pads bleiben unveraendert.
#   b) lib_footprint_issues J1/J2/J3 ("Slab" nicht in Konfiguration): Footprint-Bibliothek "Slab"
#      als pinned_lib in pcb\SlabBoard_v13.kicad_pro eintragen (relativer Pfad ../lib/Slab.pretty).
#      Die Wurzel-SlabBoard.kicad_pro bleibt unveraendert; lib\kicad_std wird ueber die
#      globale KiCad-10-Tabelle gefunden (wird per DRC verifiziert).
import os, json, math, pcbnew
SB = r"."
MM = pcbnew.FromMM
m = pcbnew.ToMM
dst = os.path.join(SB, "pcb", "SlabBoard_v13.kicad_pcb")
pro = os.path.join(SB, "pcb", "SlabBoard_v13.kicad_pro")
b = pcbnew.LoadBoard(dst)
log = {"kicad": pcbnew.Version()}

MARGIN = MM(0.5)


def v2i(x, y):
    return pcbnew.VECTOR2I(int(round(x)), int(round(y)))


def inflate(bb):
    return pcbnew.BOX2I(bb.GetPosition() - pcbnew.VECTOR2I(MARGIN, MARGIN),
                        bb.GetSize() + pcbnew.VECTOR2I(2 * MARGIN, 2 * MARGIN))


# --- Edge.Cuts: Kontur-Rechteck = Begrenzung, alles andere = Hindernis ---
outline = None
edge_items = []
for d in b.GetDrawings():
    if d.GetLayerName() == "Edge.Cuts":
        bb = d.GetBoundingBox()
        if bb.GetWidth() > MM(100) and bb.GetHeight() > MM(100):
            outline = bb
        else:
            edge_items.append(bb)
for f in b.GetFootprints():
    for s in f.GraphicalItems():
        if s.GetLayerName() == "Edge.Cuts":
            edge_items.append(s.GetBoundingBox())
log["edgecuts_andere"] = len(edge_items)
log["kontur"] = [m(outline.GetX()), m(outline.GetY()), m(outline.GetWidth()), m(outline.GetHeight())] if outline else None

big = [inflate(o) for o in edge_items]
for f in b.GetFootprints():
    if f.GetReference() not in ("R300", "R301"):
        big.append(inflate(f.GetBoundingBox(False, False)))
for t in b.GetTracks():
    big.append(inflate(t.GetBoundingBox()))


def ok_box(bx0, by0, bw, bh):
    if outline is not None:
        ix0 = outline.GetX() + MARGIN
        iy0 = outline.GetY() + MARGIN
        ix1 = outline.GetRight() - MARGIN
        iy1 = outline.GetBottom() - MARGIN
        if bx0 < ix0 or by0 < iy0 or bx0 + bw > ix1 or by0 + bh > iy1:
            return False
    bb = pcbnew.BOX2I(v2i(bx0, by0), v2i(bw, bh))
    return not any(bb.Intersects(o) for o in big)


def find_spot(cx, cy, w, h):
    for r in range(1, 161):          # bis ca. 80 mm Radius
        for k in range(max(1, 8 * r)):
            a = 2 * math.pi * k / max(1, 8 * r)
            x = int(cx + r * MM(0.5) * math.cos(a))
            y = int(cy + r * MM(0.5) * math.sin(a))
            if ok_box(x - w // 2, y - h // 2, w, h):
                return x, y
    return None


jx, jy = MM(216), MM(39.5)
moved = []
for ref in ("R300", "R301"):
    f = None
    for fp in b.GetFootprints():
        if fp.GetReference() == ref:
            f = fp
            break
    if f is None:
        log[ref] = "fehlt"
        continue
    bb = f.GetBoundingBox(False, False)
    w = bb.GetWidth() + 2 * MARGIN
    h = bb.GetHeight() + 2 * MARGIN
    # schon gut? (idempotent)
    if ok_box(bb.GetX() - MARGIN, bb.GetY() - MARGIN, w, h):
        log[ref] = {"status": "ok", "pos": [m(f.GetPosition().x), m(f.GetPosition().y)]}
        continue
    old = [m(f.GetPosition().x), m(f.GetPosition().y)]
    spot = find_spot(jx, jy, w, h)
    if spot is None:
        raise RuntimeError("kein Platz fuer %s" % ref)
    f.SetPosition(v2i(*spot))
    bb2 = f.GetBoundingBox(False, False)
    big.append(inflate(bb2))          # Platz fuer den naechsten Widerstand blockieren
    moved.append(ref)
    log[ref] = {"status": "verschoben", "von": old, "nach": [m(f.GetPosition().x), m(f.GetPosition().y)],
                "netze": sorted({p.GetNetname() for p in f.Pads()})}
log["verschoben"] = moved

f2 = pcbnew.ZONE_FILLER(b)
f2.Fill(b.Zones())
pcbnew.SaveBoard(dst, b)

# --- b) Footprint-Bibliothek "Slab" verfuegbar machen --------------------------------
# In KiCad 10 liegen die Bibliotheks-EINTRAEGE in der Projekt-lokalen fp-lib-table
# (nicht im .kicad_pro - dort stehen nur die gepinnten NICKNAMEN). Die Kopie in pcb\
# hat keine fp-lib-table, daher meldete der DRC "Slab nicht in Konfiguration".
# Fix: pcb\fp-lib-table anlegen (Slab -> ../lib/Slab.pretty) + "Slab" im .kicad_pro pinnen.
fpt = os.path.join(SB, "pcb", "fp-lib-table")
fpt_content = ('(fp_lib_table\n'
               '\t(version 7)\n'
               '\t(lib (name "Slab")(type "KiCad")(uri "${KIPRJMOD}/../lib/Slab.pretty")(options "")(descr "Slab-Projekt: eigene Footprints (AM5, DDR5-SO-DIMM, OCuLink, Platzhalter)"))\n'
               ')\n')
need_write = True
if os.path.exists(fpt):
    with open(fpt, encoding="utf-8") as fh:
        need_write = fh.read() != fpt_content
if need_write:
    with open(fpt, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(fpt_content)

with open(pro, encoding="utf-8") as fh:
    proj = json.load(fh)
pinned = proj.setdefault("libraries", {}).setdefault("pinned_footprint_libs", [])
if isinstance(pinned, dict):        # fruehere Fehlversuche mit Tabellen-Objekt bereinigen
    pinned = []
    proj["libraries"]["pinned_footprint_libs"] = pinned
if not isinstance(pinned, list):
    pinned = []
    proj["libraries"]["pinned_footprint_libs"] = pinned
if "Slab" not in pinned:
    pinned.append("Slab")
    with open(pro, "w", encoding="utf-8") as fh:
        json.dump(proj, fh, indent=2, ensure_ascii=False)
    log["kicad_pro"] = {"geaendert": True, "pinned": list(pinned)}
else:
    log["kicad_pro"] = {"geaendert": False, "pinned": list(pinned)}
log["fp-lib-table"] = {"angelegt": need_write, "pfad": fpt}

os.makedirs(os.path.join(SB, "out", "v13"), exist_ok=True)
with open(os.path.join(SB, "out", "v13", "nachfix_hauptplatine_v13.json"), "w", encoding="utf-8") as fh:
    json.dump(log, fh, indent=1, ensure_ascii=False)
print("verschoben:", moved, "| kicad_pro geaendert:", log.get("kicad_pro", {}).get("geaendert"),
      "| fp-lib-table angelegt:", log.get("fp-lib-table", {}).get("angelegt"))
