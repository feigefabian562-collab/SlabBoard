# Sichert die Hauptplatine und füllt alle Kupferflächen neu (KiCad 10), danach DRC. Läuft im Hintergrund.
# exec(open(r".\tools\v11_refill.py", encoding="utf-8").read())
import os, shutil, subprocess, time
SB = r"."; CLI10 = r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
src = os.path.join(SB, "SlabBoard.kicad_pcb"); bak = os.path.join(SB, "pcb", "SlabBoard_vor_v11_zonen.kicad_pcb")
if not os.path.exists(bak): shutil.copy2(src, bak)
OUTR = os.path.join(SB, "sim", "ergebnisse"); os.makedirs(OUTR, exist_ok=True)
E21 = open(os.path.join(OUTR, "refill_log.txt"), "w")
P21 = subprocess.Popen([CLI10, "pcb", "drc", "--refill-zones", "--save-board", "--format", "json", "--severity-all",
                        "-o", os.path.join(OUTR, "drc_nach_fuellen.json"), src], stdout=E21, stderr=subprocess.STDOUT, creationflags=0x08000000)
print("Füllen + DRC läuft, PID", P21.pid, "Sicherung:", bak)
