# -*- coding: utf-8 -*-
# v15_black – Schritt 2: DRC vorher (Backup) / nachher (geaendertes Board), Vergleich mit Soll.
# Befehl exakt wie Vorgabe: kicad-cli pcb drc --format json --severity-all --refill-zones -o out.json board.kicad_pcb
import os, json, subprocess, time, hashlib, traceback, sys

SB = r"."
K10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
CLI = os.path.join(K10, "bin", "kicad-cli.exe")
NOWIN = 0x08000000
OUT = os.path.join(SB, "out", "v15_black")
BAK = os.path.join(OUT, "backup")
BEFORE = os.path.join(OUT, "drc_before")
AFTER = os.path.join(OUT, "drc_after")
FILT = sys.argv[1] if len(sys.argv) > 1 else None
os.makedirs(BEFORE, exist_ok=True)
os.makedirs(AFTER, exist_ok=True)

# rel Pfad -> (violations_soll, unconnected_soll) [V100: Stand nach Lead-OCuLink-Regeneration]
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
# Nur verifizieren (kein Backup, keine Aenderung):
VERIFY = [(r"pcb\SlabBoard_v13.kicad_pcb", (0, 438))]


def run(args, timeout=3600):
    try:
        q = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
        return q.returncode, (q.stdout + q.stderr)[-500:]
    except Exception as e:
        return -1, repr(e)


def counts(jpath):
    dd = json.load(open(jpath, encoding="utf-8"))
    return len(dd.get("violations", [])), len(dd.get("unconnected_items", []))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def drc(board, out_json):
    rc, msg = run(["pcb", "drc", "--format", "json", "--severity-all", "--refill-zones",
                   "-o", out_json, board])
    v = u = None
    if rc == 0 and os.path.exists(out_json):
        try:
            v, u = counts(out_json)
        except Exception as e:
            msg += " | parse: %s" % repr(e)
    return rc, v, u, msg


res = {"start": time.strftime("%H:%M:%S"), "boards": {}}
outj = os.path.join(OUT, "drc_v100.json" if FILT else "drc.json")
for rel, soll in BOARDS:
    if FILT and FILT not in rel:
        continue
    p = os.path.join(SB, rel)
    name = os.path.splitext(os.path.basename(p))[0]
    r = {"soll": soll}
    try:
        h_after_pre = sha(p)
        bpath = os.path.join(BAK, name + ".kicad_pcb")
        if os.path.exists(bpath):
            r["before"] = drc(bpath, os.path.join(BEFORE, name + ".json"))
        else:
            r["before"] = ("kein_backup", None, None, "")
        h_before_pre = sha(bpath) if os.path.exists(bpath) else None
        r["after"] = drc(p, os.path.join(AFTER, name + ".json"))
        # DRC-Ergebnis auch wie Muster ins Board-Verzeichnis
        try:
            import shutil
            shutil.copyfile(os.path.join(AFTER, name + ".json"), os.path.join(os.path.dirname(p), "drc.json"))
        except Exception as e:
            r["drc_kopie"] = repr(e)
        r["board_hash_durch_drc_geaendert"] = sha(p) != h_after_pre
        if os.path.exists(bpath):
            r["backup_hash_durch_drc_geaendert"] = sha(bpath) != h_before_pre
        bv, bu = (r["before"][1], r["before"][2]) if r["before"][0] == 0 else (None, None)
        av, au = (r["after"][1], r["after"][2]) if r["after"][0] == 0 else (None, None)
        r["ok_soll"] = (av == soll[0] and au == soll[1])
        r["ok_verschlechterung"] = (bv is None or (av is not None and av <= bv))
        r["pass"] = bool(r["ok_soll"]) and bool(r["ok_verschlechterung"])
        json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(name, "before=%s/%s after=%s/%s soll=%s/%s pass=%s" % (bv, bu, av, au, soll[0], soll[1], r["pass"]), flush=True)
    except Exception:
        r["exception"] = traceback.format_exc()[-600:]
res["verify"] = {}
if not FILT:
    for rel, soll in VERIFY:
        p = os.path.join(SB, rel)
        name = os.path.splitext(os.path.basename(p))[0]
        r = {"soll": soll}
        try:
            r["drc"] = drc(p, os.path.join(AFTER, name + ".json"))
            v, u = (r["drc"][1], r["drc"][2]) if r["drc"][0] == 0 else (None, None)
            r["ok_soll"] = (v == soll[0] and u == soll[1])
            r["pass"] = bool(r["ok_soll"])
        except Exception:
            r["exception"] = traceback.format_exc()[-600:]
        res["verify"][name] = r
        json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(name, "verify rc=%s v/u=%s/%s soll=%s/%s pass=%s" % (r.get("drc", (None,))[0], v, u, soll[0], soll[1], r["pass"]), flush=True)
res["ende"] = time.strftime("%H:%M:%S")
json.dump(res, open(outj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("DRC fertig ->", outj)
