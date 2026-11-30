# -*- coding: utf-8 -*-
"""A6 – BOM-Gehaeuse gegen Board-Footprints pruefen (Bestueckungs-Konsistenz)."""
import pcbnew, csv, os, re

ROOT = r"."
board = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))
rows = list(csv.reader(open(os.path.join(ROOT, "bom", "bom.csv"), encoding="utf-8")))
hdr = rows[0]
i_refs, i_pkg = hdr.index("refs"), hdr.index("footprint")

fp_of = {}
for fp in board.GetFootprints():
    fp_of[fp.GetReference()] = str(fp.GetFPID().GetLibItemName())

# Gehaeuse-Kennungen aus dem BOM-Text ziehen
def norm(s):
    s = s.upper().replace(" ", "")
    return s

problems = []
for r in rows[1:]:
    if len(r) <= max(i_refs, i_pkg):
        continue
    raws = r[i_refs].split()
    refs = []
    for tok in raws:
        m = re.fullmatch(r"([A-Z]+)(\d+)-([A-Z]+)(\d+)", tok)
        if m:
            pre = m.group(1)
            a, b = int(m.group(2)), int(m.group(4))
            refs += ["%s%d" % (pre, k) for k in range(a, b + 1)]
        else:
            refs.append(tok)
    pkg = r[i_pkg]
    for ref in refs:
        fname = fp_of.get(ref)
        if fname is None:
            problems.append((ref, pkg, "FEHLT IM BOARD"))
            continue
        # erwartete Kernbezeichnung aus dem BOM-Gehaeuse ableiten
        p = norm(pkg).replace("SLAB:", "").split("(")[0]
        f = norm(fname)
        ok = (p in f) or (f in p) or (p[:8] in f)
        if not ok:
            # Gehaeusefamilie + Groesse vergleichen (z. B. "WQFN-36 4X5" vs "..._WQFN-36-1EP_4X5MM")
            mp = re.search(r"(W?V?Q?FN)-(\d+)", pkg.upper())
            mf = re.search(r"(W?V?Q?FN)-(\d+)", fname.upper())
            if mp and mf and mp.group(1) == mf.group(1) and mp.group(2) == mf.group(2):
                ok = True
        if not ok and ("R_0603" in f or "C_0603" in f or "R_0805" in f):
            ok = ("0603" in p) or ("0805" in p)
        if not ok:
            problems.append((ref, pkg, fname))

print("BOM-Zeilen:", len(rows) - 1, "| Board-Footprints:", len(fp_of))
print("Auffaellige Zuordnungen:", len(problems))
for ref, pkg, fname in problems[:15]:
    print("  %-6s BOM=%-28s Board=%s" % (ref, pkg[:26], fname))
