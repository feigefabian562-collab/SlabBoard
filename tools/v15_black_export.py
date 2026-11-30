# -*- coding: utf-8 -*-
# v15_black – Schritt 3: Fab-Daten + Render neu exportieren (Muster tools/v13_platinen_pruefen.py
# und boards/v100/build_check.py), ABER mit --use-board-stackup-colors, damit die Render
# die schwarze Loetstoppmaske aus dem Stackup zeigen. Zusaetzlich _schwarz-Kopien nach boards/bilder/.
import os, json, shutil, subprocess, time, traceback, sys

SB = r"."
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
NOWIN = 0x08000000
OUT = os.path.join(SB, "out", "v15_black")
BILDER = os.path.join(SB, "boards", "bilder")
FILT = sys.argv[1] if len(sys.argv) > 1 else None
os.makedirs(BILDER, exist_ok=True)

BOARDS = [
    r"boards\v13\P1o_Oben_Strom\P1o_Oben_Strom.kicad_pcb",
    r"boards\v13\P3o_Oben_Daten\P3o_Oben_Daten.kicad_pcb",
    r"boards\v13\S1_Fuss_Strom\S1_Fuss_Strom.kicad_pcb",
    r"boards\v13\S2_Fuss_Steuer\S2_Fuss_Steuer.kicad_pcb",
    r"boards\v13\S3_Fuss_Daten\S3_Fuss_Daten.kicad_pcb",
    r"boards\v13\S4_Fuss_Bild\S4_Fuss_Bild.kicad_pcb",
    r"boards\slabpack\slabpack_normal.kicad_pcb",
    r"boards\slabpack\slabpack_slim.kicad_pcb",
    r"boards\v100\SlabGPU_V100\SlabGPU_V100.kicad_pcb",
    r"boards\v100\SlabGPU_V100_Dual\SlabGPU_V100_Dual.kicad_pcb",
]


def run(args, timeout=1800):
    try:
        q = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-300:]
    except Exception as e:
        return -1, repr(e)


def layers_of(p):
    txt = open(p, "r", encoding="utf-8", errors="replace").read()
    n = 4 if "In1.Cu" in txt else 2
    return "F.Cu,B.Cu" + (",In1.Cu,In2.Cu" if n == 4 else "") + \
        ",F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"


def render(side, rot, persp, zoom, outpng, p, width=1600, height=1000):
    args = ["pcb", "render", "--side", side, "--quality", "high", "--preset", "follow_pcb_editor",
            "--use-board-stackup-colors", "--zoom", str(zoom), "--width", str(width), "--height", str(height)]
    if rot:
        args += ["--rotate", rot]
    if persp:
        args += ["--perspective"]
    args += ["-o", outpng, p]
    return run(args)


res = {"start": time.strftime("%H:%M:%S"), "boards": {}}
outj = os.path.join(OUT, "export_v100.json" if FILT else "export.json")
for rel in BOARDS:
    if FILT and FILT not in rel:
        continue
    p = os.path.join(SB, rel)
    name = os.path.splitext(os.path.basename(p))[0]
    d = os.path.dirname(p)
    r = {}
    try:
        fab = os.path.join(d, "fab")
        os.makedirs(fab, exist_ok=True)
        r["gerber"] = run(["pcb", "export", "gerbers", "--layers", layers_of(p), "-o", fab + os.sep, p])[0]
        r["drill"] = run(["pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
                          "--generate-map", "--map-format", "pdf", "-o", fab + os.sep, p])[0]
        r["pos"] = run(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
                        "-o", os.path.join(fab, name + "_pos.csv"), p])[0]
        r["ipc356"] = run(["pcb", "export", "ipcd356", "-o", os.path.join(fab, name + ".ipc"), p])[0]
        for side, rot in (("top", "-30,0,25"), ("bottom", "30,0,-25")):
            r["render_" + side] = render(side, rot, True, 0.85, os.path.join(d, name + "_" + side + ".png"), p)[0]
        r["render_flat"] = render("top", "", False, 0.95, os.path.join(d, name + "_oben_flach.png"), p)[0]
        for src, dst in (("_top", "_top_schwarz"), ("_bottom", "_bottom_schwarz"), ("_oben_flach", "_oben_flach_schwarz")):
            s = os.path.join(d, name + src + ".png")
            t = os.path.join(BILDER, name + dst + ".png")
            if os.path.exists(s):
                shutil.copyfile(s, t)
        r["bilder"] = True
        r["zip"] = 0 if os.path.isdir(fab) else 1
        try:
            z = os.path.join(d, name + "_fertigung")
            shutil.make_archive(z, "zip", fab)
        except Exception as e:
            r["zip"] = "fehler: %s" % repr(e)
    except Exception:
        r["exception"] = traceback.format_exc()[-600:]
    res["boards"][name] = r
    json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(name, r, flush=True)
# SlabBoard_v13 (Hauptplatine-Kopie): nur Render top/bottom nach boards/bilder/
res["slabv13"] = {}
if not FILT:
    p = os.path.join(SB, "pcb", "SlabBoard_v13.kicad_pcb")
    try:
        res["slabv13"]["top"] = render("top", "-30,0,25", True, 0.85,
                                       os.path.join(BILDER, "slabv13_top_schwarz.png"), p)[0]
        res["slabv13"]["bottom"] = render("bottom", "30,0,-25", True, 0.85,
                                          os.path.join(BILDER, "slabv13_bottom_schwarz.png"), p)[0]
    except Exception:
        res["slabv13"]["exception"] = traceback.format_exc()[-600:]
res["ende"] = time.strftime("%H:%M:%S")
json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("Export fertig ->", outj)
