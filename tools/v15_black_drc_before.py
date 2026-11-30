# -*- coding: utf-8 -*-
# v15_black – DRC "vorher" KORREKT: Backup-Board zusammen mit .kicad_pro/.kicad_prl/fp-lib-table
# in ein env-Verzeichnis legen, damit kicad-cli die Projekt-DRC-Einstellungen (Exclusions) nutzt.
# Ergebnis nach out/v15_black/drc_before/<name>.json (ueberschreibt), Vergleich mit after + Soll.
import os, json, shutil, subprocess, time, sys

SB = r"."
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
NOWIN = 0x08000000
OUT = os.path.join(SB, "out", "v15_black")
BAK = os.path.join(OUT, sys.argv[1] if len(sys.argv) > 1 else "backup")
FILT = sys.argv[2] if len(sys.argv) > 2 else None
BEFORE = os.path.join(OUT, "drc_before")
ENV = os.path.join(OUT, "before_env")
os.makedirs(BEFORE, exist_ok=True)
os.makedirs(ENV, exist_ok=True)

# Soll (violations, unconnected) [V100: Stand nach Lead-OCuLink-Regeneration]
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


def run(args, timeout=3600):
    try:
        q = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-300:]
    except Exception as e:
        return -1, repr(e)


def counts(jpath):
    dd = json.load(open(jpath, encoding="utf-8"))
    return len(dd.get("violations", [])), len(dd.get("unconnected_items", []))


res = {"start": time.strftime("%H:%M:%S"), "boards": {}}
for rel, soll in BOARDS:
    if FILT and FILT not in rel:
        continue
    p = os.path.join(SB, rel)
    name = os.path.splitext(os.path.basename(p))[0]
    d = os.path.dirname(p)
    r = {"soll": soll}
    envdir = os.path.join(ENV, name)
    shutil.rmtree(envdir, ignore_errors=True)
    os.makedirs(envdir, exist_ok=True)
    bsrc = os.path.join(BAK, name + ".kicad_pcb")
    bdst = os.path.join(envdir, name + ".kicad_pcb")
    shutil.copyfile(bsrc, bdst)
    for ext in (".kicad_pro", ".kicad_prl", "fp-lib-table"):
        src = os.path.join(d, name + ext) if ext.startswith(".") else os.path.join(d, ext)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(envdir, os.path.basename(src)))
    r["env_dateien"] = sorted(os.listdir(envdir))
    outj = os.path.join(BEFORE, name + ".json")
    rc, msg = run(["pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "-o", outj, bdst])
    r["rc"] = rc
    bv = bu = None
    if rc == 0 and os.path.exists(outj):
        bv, bu = counts(outj)
    r["before"] = [bv, bu]
    aj = os.path.join(OUT, "drc_after", name + ".json")
    av = au = None
    if os.path.exists(aj):
        av, au = counts(aj)
    r["after"] = [av, au]
    r["gleich"] = (bv == av and bu == au)
    r["ok_soll"] = (av == soll[0] and au == soll[1])
    r["pass"] = bool(r["ok_soll"])
    res["boards"][name] = r
    print(name, "vorher=%s/%s nachher=%s/%s soll=%s/%s gleich=%s pass=%s" %
          (bv, bu, av, au, soll[0], soll[1], r["gleich"], r["pass"]), flush=True)
res["ende"] = time.strftime("%H:%M:%S")
outj = os.path.join(OUT, "drc_before_v100.json" if FILT else "drc_before_env.json")
json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("fertig ->", outj)
