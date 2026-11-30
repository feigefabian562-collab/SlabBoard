# -*- coding: utf-8 -*-
"""
SlabBoard V19 Post-Production & Final 1440p30 Assembly (FFmpeg):
  - Composites crisp 2560x1440 title gradients, verified V19 spec cards, and Scene 5B 3D-tracked callouts
    over all 8 rendered 3D scenes (v19_S1.mp4 .. v19_S7B.mp4)
  - Builds Scene 7A (KiCad-10 Black PCBs + Verified Sim & 3.5h Battery Ken Burns slideshow from p0..p3.png)
  - Appends the sleek SLAB V19 Closing Slate
  - Concatenates losslessly into blender/v19/Slab_V19_Desk_Showcase_1440p.mp4 (~68.9 s, 2560x1440 @ 30 fps)
"""
import os
import shutil
import subprocess
import sys
import time

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else r".\blender\v19"
TT_DIR = os.path.join(OUT_DIR, "titles")
FINAL_MP4 = os.path.join(OUT_DIR, "Slab_V19_Desk_Showcase_1440p.mp4")
WD = os.path.join(OUT_DIR, "post_tmp")
os.makedirs(WD, exist_ok=True)

FFMPEG = r"<HOME>\.lunarclient\launcher-cache\Badlion Client\ffmpeg.exe"
if not os.path.exists(FFMPEG):
    FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart"]

SCENE_DURS = {
    "S1":  5.50,
    "S2":  7.50,
    "S3":  7.50,
    "S4":  6.50,
    "S5A": 5.50,
    "S5B": 8.00,
    "S6":  8.50,
    "S7B": 6.50,
}

SCENE_PAD = {
    "S1":  1.17,
    "S2":  2.00,
    "S3":  2.00,
    "S4":  2.00,
    "S5A": 1.67,
    "S5B": 3.33,
    "S6":  1.50,
    "S7B": 2.50,
}

# Fade-in timing for secondary right-side card / 3D callouts (seconds from scene start)
FI2 = {
    "S2":  2.20,
    "S3":  2.00,
    "S4":  1.80,
    "S5A": 1.00,
    "S5B": 3.90,   # Appears right as Dual-V100-SXM2 7-layer explosion locks into hero pose!
    "S6":  4.20,   # Appears once camera glides around to front dual-monitor view!
    "S7B": 1.40,
}

def run_ff(args, cwd=None):
    cmd = [FFMPEG, "-y", "-v", "error"] + args
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg error:\nCMD: {' '.join(cmd)}\nSTDERR: {res.stderr}")


def build_scene(s):
    in_mp4 = os.path.join(OUT_DIR, f"v19_{s}.mp4")
    if not os.path.exists(in_mp4):
        raise FileNotFoundError(f"Missing scene video: {in_mp4}")
    d = SCENE_DURS[s]
    t1 = os.path.join(TT_DIR, f"titel_{s}.png")
    t2 = os.path.join(TT_DIR, f"titel_{s}2.png")

    fi = 0.30
    fo = max(1.2, d - 0.75)
    fin = 0.65 if s == "S1" else 0.30
    fout = 0.60 if s == "S7B" else 0.30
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
        o2 = max(a2 + 1.0, d - 0.60)
        fc = (
            f"{base};"
            f"[1:v]format=rgba,fade=t=in:st={fi:.2f}:d=0.45:alpha=1,fade=t=out:st={fo:.2f}:d=0.45:alpha=1[t];"
            f"[2:v]format=rgba,fade=t=in:st={a2:.2f}:d=0.48:alpha=1,fade=t=out:st={o2:.2f}:d=0.45:alpha=1[u];"
            f"[b][u]overlay=0:0:shortest=1[bu];"
            f"[bu][t]overlay=0:0:shortest=1,format=yuv420p[v]"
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
    print(f"[POST] Scene {s:3s} done ({d:.2f}s)", flush=True)
    return out_s


def build_s7a_pcb_sim_scene():
    # 4 editorial 1440p slides (p0..p3.png), 2.9s each with gentle zoom, 0.4s crossfade -> 10.4s
    clips = []
    for i in range(4):
        p_png = os.path.join(TT_DIR, f"p{i}.png")
        p_mp4 = os.path.join(WD, f"p{i}.mp4")
        vf = "zoompan=z='1+0.035*on/87':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=2560x1440:fps=30,trim=duration=2.9,format=yuv420p"
        run_ff(["-loop", "1", "-framerate", "30", "-i", p_png, "-vf", vf] + ENC + [p_mp4])
        clips.append(p_mp4)

    tp = os.path.join(TT_DIR, "titel_S7A.png")
    out_p = os.path.join(WD, "s_S7A.mp4")
    # 4*2.9 - 3*0.4 = 11.6 - 1.2 = 10.4 s
    fc = (
        "[0:v][1:v]xfade=transition=fade:duration=0.4:offset=2.5[a];"
        "[a][2:v]xfade=transition=fade:duration=0.4:offset=5.0[b];"
        "[b][3:v]xfade=transition=fade:duration=0.4:offset=7.5,"
        "fade=t=in:st=0:d=0.30,fade=t=out:st=10.10:d=0.30[bg];"
        "[4:v]format=rgba,fade=t=in:st=0.30:d=0.45:alpha=1,fade=t=out:st=9.65:d=0.45:alpha=1[t];"
        "[bg][t]overlay=0:0:shortest=1,format=yuv420p[v]"
    )
    run_ff(["-i", clips[0], "-i", clips[1], "-i", clips[2], "-i", clips[3],
            "-loop", "1", "-framerate", "30", "-i", tp,
            "-filter_complex", fc, "-map", "[v]"] + ENC + [out_p])
    print("[POST] Scene S7A (Black KiCad-10 PCBs + Sim + 3.5h Battery) done (10.40s)", flush=True)
    return out_p


def build_end_scene():
    te = os.path.join(TT_DIR, "titel_ende.png")
    out_z = os.path.join(WD, "s_END.mp4")
    fc = (
        "[1:v]format=rgba,fade=t=in:st=0.20:d=0.55:alpha=1[t];"
        "[0:v][t]overlay=0:0:shortest=1,fade=t=out:st=2.40:d=0.60,format=yuv420p[v]"
    )
    run_ff(["-f", "lavfi", "-i", "color=c=0x07080B:s=2560x1440:r=30:d=3.0",
            "-loop", "1", "-framerate", "30", "-i", te,
            "-filter_complex", fc, "-map", "[v]"] + ENC + [out_z])
    print("[POST] Scene END done (3.00s)", flush=True)
    return out_z


if __name__ == "__main__":
    t0 = time.time()
    order = []
    for s in ("S1", "S2", "S3", "S4", "S5A", "S5B", "S6"):
        order.append(build_scene(s))
    order.append(build_s7a_pcb_sim_scene())
    order.append(build_scene("S7B"))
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

    total_dur = sum(SCENE_DURS.values()) + 10.40 + 3.00
    print(f"[POST] FINAL VIDEO READY: {FINAL_MP4} ({total_dur:.1f}s, {os.path.getsize(FINAL_MP4)/1e6:.2f} MB in {time.time()-t0:.1f}s)", flush=True)
