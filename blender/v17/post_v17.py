# -*- coding: utf-8 -*-
# V17-Post-Production & Schnitt (Windows Python + FFmpeg):
# Legt Titel, Leistungstafeln, 3D-Explosions-Callouts (D2, G2) und die V17-Privat-Preistafel (K2)
# ueber die gerenderten 1440p-30fps-Szenen (v17_A.mp4 .. v17_K.mp4), baut die Platinen-Showcase-Szene P
# aus den 4 schwarzen KiCad-10-Tafeln (p0..p3.png), haengt die Schlusstafel an und schneidet alles
# verlustfrei zu blender/v17/Slab_V17_Showcase_1440p.mp4 zusammen.

import os, sys, subprocess, shutil, time

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else r".\blender\v17"
TT_DIR  = os.path.join(OUT_DIR, "titles")
FINAL_MP4 = os.path.join(OUT_DIR, "Slab_V17_Showcase_1440p.mp4")
WD = os.path.join(OUT_DIR, "post_tmp")
os.makedirs(WD, exist_ok=True)

FFMPEG = r"<HOME>\.lunarclient\launcher-cache\Badlion Client\ffmpeg.exe"
if not os.path.exists(FFMPEG):
    FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart"]

# Exakte Szenendauern (Sekunden bei 30 fps) inkl. Lese-Hold (tpad clone des letzten Ease-Out-Frames)
SCENE_DURS = {
    "A": 4.50,
    "B": 5.00,
    "C": 5.50,
    "D": 6.00,
    "E": 6.00,
    "F": 6.00,
    "G": 7.00,
    "H": 5.20,
    "K": 6.00,
}

# Lese-Hold am Ende jeder 3D-Bewegung (Sekunden)
SCENE_PAD = {
    "A": 1.17,
    "B": 1.67,
    "C": 3.00,
    "D": 3.17,
    "E": 2.17,
    "F": 2.67,
    "G": 3.33,
    "H": 0.53,
    "K": 3.17,
}

# Einblendzeitpunkt der zweiten Tafel / Callouts (Sekunden ab Szenenbeginn)
FI2 = {
    "B": 0.9,
    "C": 1.2,
    "D": 2.4,
    "E": 1.1,
    "F": 1.0,
    "G": 3.0,
    "H": 1.1,
    "K": 0.8,
}

def run_ff(args, cwd=None):
    cmd = [FFMPEG, "-y", "-v", "error"] + args
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg Fehler:\nCMD: {' '.join(cmd)}\nSTDERR: {res.stderr}")

def build_scene(s):
    in_mp4 = os.path.join(OUT_DIR, f"v17_{s}.mp4")
    if not os.path.exists(in_mp4):
        raise FileNotFoundError(f"Fehlende Szenendatei: {in_mp4}")
    d = SCENE_DURS[s]
    t1 = os.path.join(TT_DIR, f"titel_{s}.png")
    t2 = os.path.join(TT_DIR, f"titel_{s}2.png")

    fi = 0.35
    fo = max(1.2, d - 0.85)
    fin = 0.7 if s == "A" else 0.30
    fout = 0.6 if s == "K" else 0.30
    pad = SCENE_PAD.get(s, 0.0)
    base = (
        f"[0:v]scale=2560:1440:flags=lanczos,"
        f"tpad=stop_mode=clone:stop_duration={pad:.2f},"
        f"trim=duration={d:.2f},setpts=PTS-STARTPTS,"
        f"format=yuv420p,fade=t=in:st=0:d={fin:.2f},fade=t=out:st={d - fout:.2f}:d={fout:.2f}[b]"
    )

    out_s = os.path.join(WD, f"s_{s}.mp4")
    if os.path.exists(t2) and s in FI2:
        a2 = FI2[s]
        o2 = max(a2 + 1.0, d - 0.65)
        fc = (
            f"{base};"
            f"[1:v]format=rgba,fade=t=in:st={fi:.2f}:d=0.45:alpha=1,fade=t=out:st={fo:.2f}:d=0.45:alpha=1[t];"
            f"[2:v]format=rgba,fade=t=in:st={a2:.2f}:d=0.50:alpha=1,fade=t=out:st={o2:.2f}:d=0.45:alpha=1[u];"
            f"[b][t]overlay=0:0:shortest=1[bt];"
            f"[bt][u]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        run_ff(["-i", in_mp4, "-loop", "1", "-framerate", "30", "-i", t1, "-loop", "1", "-framerate", "30", "-i", t2,
                "-filter_complex", fc, "-map", "[v]"] + ENC + [out_s])
    else:
        fc = (
            f"{base};"
            f"[1:v]format=rgba,fade=t=in:st={fi:.2f}:d=0.45:alpha=1,fade=t=out:st={fo:.2f}:d=0.45:alpha=1[t];"
            f"[b][t]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        run_ff(["-i", in_mp4, "-loop", "1", "-framerate", "30", "-i", t1,
                "-filter_complex", fc, "-map", "[v]"] + ENC + [out_s])
    print(f"Szene {s} fertig ({d:.2f} s)")
    return out_s

def build_platinen_scene():
    # 4 schwarze KiCad-10-Tafeln (p0..p3.png), je 2.6 s mit sanfter Kamerafahrt, 0.4 s Crossfade -> 9.2 s
    clips = []
    for i in range(4):
        p_png = os.path.join(TT_DIR, f"p{i}.png")
        p_mp4 = os.path.join(WD, f"p{i}.mp4")
        vf = "zoompan=z='1+0.05*on/78':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=2560x1440:fps=30,trim=duration=2.6,format=yuv420p"
        run_ff(["-loop", "1", "-framerate", "30", "-i", p_png, "-vf", vf] + ENC + [p_mp4])
        clips.append(p_mp4)

    tp = os.path.join(TT_DIR, "titel_P.png")
    out_p = os.path.join(WD, "s_P.mp4")
    # 4*2.6 - 3*0.4 = 10.4 - 1.2 = 9.2 s
    fc = (
        "[0:v][1:v]xfade=transition=fade:duration=0.4:offset=2.2[a];"
        "[a][2:v]xfade=transition=fade:duration=0.4:offset=4.4[b];"
        "[b][3:v]xfade=transition=fade:duration=0.4:offset=6.6,"
        "fade=t=in:st=0:d=0.30,fade=t=out:st=8.90:d=0.30[bg];"
        "[4:v]format=rgba,fade=t=in:st=0.35:d=0.50:alpha=1,fade=t=out:st=8.45:d=0.45:alpha=1[t];"
        "[bg][t]overlay=0:0:shortest=1,format=yuv420p[v]"
    )
    run_ff(["-i", clips[0], "-i", clips[1], "-i", clips[2], "-i", clips[3],
            "-loop", "1", "-framerate", "30", "-i", tp,
            "-filter_complex", fc, "-map", "[v]"] + ENC + [out_p])
    print("Szene P (Schwarze KiCad-10-Platinen) fertig (9.20 s)")
    return out_p

def build_end_scene():
    te = os.path.join(TT_DIR, "titel_ende.png")
    out_z = os.path.join(WD, "s_Z.mp4")
    fc = (
        "[1:v]format=rgba,fade=t=in:st=0.20:d=0.65:alpha=1[t];"
        "[0:v][t]overlay=0:0:shortest=1,fade=t=out:st=3.35:d=0.65,format=yuv420p[v]"
    )
    run_ff(["-f", "lavfi", "-i", "color=c=0x060608:s=2560x1440:r=30:d=4.0",
            "-loop", "1", "-framerate", "30", "-i", te,
            "-filter_complex", fc, "-map", "[v]"] + ENC + [out_z])
    print("Szene Z (Schlusstafel) fertig (4.00 s)")
    return out_z

t0 = time.time()
order = []
for s in ("A", "B", "C", "D", "E"):
    order.append(build_scene(s))
order.append(build_platinen_scene())
for s in ("F", "G", "H", "K"):
    order.append(build_scene(s))
order.append(build_end_scene())

list_txt = os.path.join(WD, "list.txt")
with open(list_txt, "w", encoding="utf-8") as f:
    for p in order:
        f.write(f"file '{os.path.basename(p)}'\n")

tmp_final = FINAL_MP4 + ".tmp.mp4"
run_ff(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "-movflags", "+faststart", tmp_final], cwd=WD)
if os.path.exists(FINAL_MP4):
    os.remove(FINAL_MP4)
os.replace(tmp_final, FINAL_MP4)
shutil.rmtree(WD, ignore_errors=True)

total_dur = sum(SCENE_DURS.values()) + 9.2 + 4.0
print(f"FERTIG: {FINAL_MP4} ({total_dur:.1f} s, {os.path.getsize(FINAL_MP4)/1e6:.2f} MB in {time.time()-t0:.1f} s)")
