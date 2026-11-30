# -*- coding: utf-8 -*-
# v15: ALLE Platinen schwarz (v15_black) – Schritt 1: Sicherung + Farbe + Zonenfuellung.
# Idempotent: Backup nur wenn fehlt, Stackup-Einfuegung nur wenn kein (stackup vorhanden,
# Farben nur wenn nicht bereits schwarz/hell. Danach immer ZONE_FILLER + SaveBoard (pcbnew 10).
# Schema exakt wie Wurzel SlabBoard.kicad_pcb: F.Mask/B.Mask (color "#000000"), Silk "#f4f4f4".
# Keine Geometrie-/Netz-/Positionsaenderung – Token-Zaehler vor/nach der Fuellung pruefen das grob.
import os, json, subprocess, time, traceback, sys

SB = r"."
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
PY10 = os.path.join(K10, "bin", "python.exe")
NOWIN = 0x08000000
OUT = os.path.join(SB, "out", "v15_black")
BAK = os.path.join(OUT, sys.argv[1] if len(sys.argv) > 1 else "backup")
FILT = sys.argv[2] if len(sys.argv) > 2 else None
os.makedirs(BAK, exist_ok=True)

# rel Pfad -> Soll (violations, unconnected) [V100: Stand nach Lead-OCuLink-Regeneration]
BOARDS = [
    (r"boards\v13\P1o_Oben_Strom\P1o_Oben_Strom.kicad_pcb", (0, 0)),
    (r"boards\v13\P3o_Oben_Daten\P3o_Oben_Daten.kicad_pcb", (0, 0)),
    (r"boards\v13\S1_Fuss_Strom\S1_Fuss_Strom.kicad_pcb", (0, 0)),
    (r"boards\v13\S2_Fuss_Steuer\S2_Fuss_Steuer.kicad_pcb", (0, 0)),
    (r"boards\v13\S3_Fuss_Daten\S3_Fuss_Daten.kicad_pcb", (0, 0)),
    (r"boards\v13\S4_Fuss_Bild\S4_Fuss_Bild.kicad_pcb", (0, 0)),
    (r"boards\slabpack\slabpack_normal.kicad_pcb", (0, 0)),
    (r"boards\slabpack\slabpack_slim.kicad_pcb", (0, 0)),
    (r"boards\v100\SlabGPU_V100\SlabGPU_V100.kicad_pcb", (171, 39)),
    (r"boards\v100\SlabGPU_V100_Dual\SlabGPU_V100_Dual.kicad_pcb", (638, 129)),
]

MASK = ("#000000",)
SILK = ("#f4f4f4", "White")          # hell; beides gilt als "weiss"

# 2-Lagen-Stackup (SlabGPU_V100 / Dual): exakt Wurzel-Schema, nur 2 Lagen.
# Dielektrikumsdicke = Boarddicke - 2*0.035 (wird pro Board berechnet).
def stackup_block(core_thickness):
    L = [
        "\t\t(stackup",
        '\t\t\t(layer "F.SilkS"',
        '\t\t\t\t(type "Legend")',
        '\t\t\t\t(color "#f4f4f4")',
        '\t\t\t\t(material "Legend")',
        "\t\t\t)",
        '\t\t\t(layer "F.Mask"',
        '\t\t\t\t(type "Solder Mask")',
        '\t\t\t\t(color "#000000")',
        "\t\t\t\t(thickness 0.01)",
        '\t\t\t\t(material "Solder Mask")',
        "\t\t\t\t(epsilon_r 3.3)",
        "\t\t\t\t(loss_tangent 0)",
        "\t\t\t)",
        '\t\t\t(layer "F.Cu"',
        '\t\t\t\t(type "copper")',
        "\t\t\t\t(thickness 0.035)",
        "\t\t\t)",
        '\t\t\t(layer "dielectric 1"',
        '\t\t\t\t(type "core")',
        "\t\t\t\t(thickness %s)" % core_thickness,
        '\t\t\t\t(material "FR4")',
        "\t\t\t\t(epsilon_r 4.5)",
        "\t\t\t\t(loss_tangent 0.02)",
        "\t\t\t)",
        '\t\t\t(layer "B.Cu"',
        '\t\t\t\t(type "copper")',
        "\t\t\t\t(thickness 0.035)",
        "\t\t\t)",
        '\t\t\t(layer "B.Mask"',
        '\t\t\t\t(type "Solder Mask")',
        '\t\t\t\t(color "#000000")',
        "\t\t\t\t(thickness 0.01)",
        '\t\t\t\t(material "Solder Mask")',
        "\t\t\t\t(epsilon_r 3.3)",
        "\t\t\t\t(loss_tangent 0)",
        "\t\t\t)",
        '\t\t\t(layer "B.SilkS"',
        '\t\t\t\t(type "Legend")',
        '\t\t\t\t(color "#f4f4f4")',
        '\t\t\t\t(material "Legend")',
        "\t\t\t)",
        '\t\t\t(copper_finish "ENIG")',
        "\t\t\t(dielectric_constraints no)",
        "\t\t)",
    ]
    return "\r\n".join(L) + "\r\n"


def run(args, timeout=900, exe=PY10):
    try:
        q = subprocess.run([exe] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-400:]
    except Exception as e:
        return -1, repr(e)


def read_txt(p):
    with open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def stackup_colors(txt):
    """Zeilen-Scan des (stackup ...) Blocks -> {layer: color}."""
    out = {}
    i = txt.find("(stackup")
    if i < 0:
        return out
    lines = txt[i:i + 6000].split("\n")
    cur = None
    for l in lines:
        s = l.strip()
        if s.startswith("(layer \""):
            cur = s.split('"')[1]
            k = s.find("(color \"")
            if k >= 0:
                out[cur] = s[k + len("(color \""):].split('"')[0]
        elif s.startswith("(color \"") and cur:
            out[cur] = s.split('"')[1]
        elif s.startswith("(copper_finish"):
            break
    return out


def board_thickness(txt):
    m = txt.find("(general")
    seg = txt[m:m + 300]
    for line in seg.split("\n"):
        s = line.strip()
        if s.startswith("(thickness"):
            try:
                return float(s.split()[1].rstrip(")"))
            except Exception:
                pass
    return 1.6


def set_layer_color(block, layer, color):
    """Im Stackup-Block: (color ...) der Ebene setzen bzw. ergaenzen. True nur bei echter Aenderung."""
    pos = block.find('(layer "%s"' % layer)
    if pos < 0:
        return block, False
    nxt = block.find("(layer \"", pos + 8)
    if nxt < 0:
        nxt = len(block)
    window = block[pos:nxt]
    cpos = window.find("(color \"")
    if cpos < 0:
        block = block[:pos] + block[pos:pos + len('(layer "%s"' % layer)] + ' (color "%s")' % color + block[pos + len('(layer "%s"' % layer):]
        return block, True
    start = pos + cpos
    end = block.find(")", start)
    old = block[start + len('(color "'):end].split('"')[0]
    if old == color:
        return block, False
    block = block[:start] + '(color "%s")' % color + block[end + 1:]
    return block, True


def token_fingerprint(txt):
    toks = ["(pad ", "(segment ", "(via ", "(footprint ", "(zone ", "(gr_line ", "(gr_arc ",
            "(fp_", "(net ", "(module ", "(filled_polygon"]
    return {t: txt.count(t) for t in toks}


FILL = '''
import sys, pcbnew
p = sys.argv[1]
b = pcbnew.LoadBoard(p)
f = pcbnew.ZONE_FILLER(b)
f.Fill(b.Zones())
pcbnew.SaveBoard(p, b)
print("gefuellt", len(list(b.Zones())), pcbnew.Version())
'''
fillpy = os.path.join(OUT, "_fill.py")
open(fillpy, "w", encoding="utf-8").write(FILL)

res = {"start": time.strftime("%H:%M:%S"), "boards": {}}
for rel, soll in BOARDS:
    if FILT and FILT not in rel:
        continue
    p = os.path.join(SB, rel)
    name = os.path.splitext(os.path.basename(p))[0]
    r = {"soll": soll}
    try:
        before = read_txt(p)
        r["colors_before"] = stackup_colors(before)
        r["size_before"] = len(before)
        # 1) Sicherung (nur wenn nicht vorhanden)
        bpath = os.path.join(BAK, name + ".kicad_pcb")
        if not os.path.exists(bpath):
            open(bpath, "w", encoding="utf-8", newline="").write(before)
            r["backup"] = "neu"
        else:
            r["backup"] = "vorhanden"
        # 2) Farbe: Stackup fehlt -> einfuegen; sonst Farb-Tokens setzen
        changed = False
        if "(stackup" not in before:
            n = before.count("(setup")
            assert n == 1, "setup-Anker mehrdeutig: %d" % n
            core = board_thickness(before) - 0.07
            block = stackup_block(round(core, 3))
            if "(setup\r\n" in before:
                txt = before.replace("(setup\r\n", "(setup\r\n" + block, 1)
            else:
                block = block.replace("\r\n", "\n")
                txt = before.replace("(setup\n", "(setup\n" + block, 1)
            changed = True
            r["aktion"] = "stackup_eingefuegt"
        else:
            i = before.find("(stackup")
            j = before.find("(pad_to_mask", i)
            block = before[i:j]
            nb = block
            for layer, color in (("F.Mask", "#000000"), ("B.Mask", "#000000"),
                                 ("F.SilkS", "#f4f4f4"), ("B.SilkS", "#f4f4f4")):
                nb, ch = set_layer_color(nb, layer, color)
                changed = changed or ch
            txt = before[:i] + nb + before[j:]
            r["aktion"] = "farbe_gesetzt" if changed else "schon_schwarz"
        if changed:
            open(p, "w", encoding="utf-8", newline="").write(txt)
        r["geaendert"] = changed
        # 3) Zonen fuellen + speichern (pcbnew 10)
        fp_before = token_fingerprint(read_txt(p))
        rc, msg = run([fillpy, p], exe=PY10, timeout=600)
        r["fill_rc"] = rc
        r["fill_msg"] = msg
        after = read_txt(p)
        r["colors_after"] = stackup_colors(after)
        r["size_after"] = len(after)
        r["has_stackup_after"] = "(stackup" in after
        fp_after = token_fingerprint(after)
        r["token_delta"] = {k: fp_after.get(k, 0) - fp_before.get(k, 0) for k in fp_before}
        col = r["colors_after"]
        r["schwarz_ok"] = (col.get("F.Mask") in MASK and col.get("B.Mask") in MASK)
        r["silk_ok"] = (col.get("F.SilkS") in SILK and col.get("B.SilkS") in SILK)
    except Exception:
        r["exception"] = traceback.format_exc()[-800:]
    res["boards"][name] = r
res["ende"] = time.strftime("%H:%M:%S")
outj = os.path.join(OUT, "make_v100.json" if FILT else "make.json")
json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for name, r in res["boards"].items():
    print(name, "geaendert=%s fill_rc=%s schwarz_ok=%s silk_ok=%s" %
          (r.get("geaendert"), r.get("fill_rc"), r.get("schwarz_ok"), r.get("silk_ok")))
print("fertig ->", outj)
