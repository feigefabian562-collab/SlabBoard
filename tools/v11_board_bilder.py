# 3D-Bilder der Platinen (KiCad 10 für die Hauptplatine, KiCad 9 für die SlabPack-Platinen), im Hintergrund.
# exec(open(r".\tools\v11_board_bilder.py", encoding="utf-8").read())
import os, subprocess
SB = r"."; OUTB = os.path.join(SB, "boards", "bilder"); os.makedirs(OUTB, exist_ok=True)
C9 = r"<HOME>\AppData\Local\Programs\KiCad\9.0\bin\kicad-cli.exe"; C10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
jobs = []
for side, rot in (("top", None), ("bottom", None), ("top", "320,0,25")):
    name = "hauptplatine_%s%s.png" % (side, "_schraeg" if rot else "")
    a = [C10, "pcb", "render", "--side", side, "--quality", "high", "--preset", "follow_pcb_editor", "--use-board-stackup-colors", "--width", "2400", "--height", "1800", "-o", os.path.join(OUTB, name)]
    if rot: a += ["--rotate", rot, "--perspective", "--zoom", "0.85"]
    jobs.append(a + [os.path.join(SB, "SlabBoard.kicad_pcb")])
for var in ("normal", "slim"):
    bp = os.path.join(SB, "boards", "slabpack", "slabpack_%s.kicad_pcb" % var)
    jobs.append([C10, "pcb", "render", "--side", "top", "--quality", "high", "--preset", "follow_pcb_editor", "--use-board-stackup-colors", "--rotate", "325,0,20", "--perspective", "--zoom", "0.9",
                 "--width", "1600", "--height", "900", "-o", os.path.join(OUTB, "slabpack_%s_oben.png" % var), bp])
script = os.path.join(OUTB, "lauf.cmd")
open(script, "w", encoding="utf-8").write("\r\n".join(subprocess.list2cmdline(j) for j in jobs) + "\r\n")
E22 = open(os.path.join(OUTB, "lauf_log.txt"), "w")
P22 = subprocess.Popen(["cmd", "/c", script], stdout=E22, stderr=subprocess.STDOUT, creationflags=0x08000000)
print("Platinenbilder laufen, PID", P22.pid)
