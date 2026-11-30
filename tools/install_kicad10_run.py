# KiCad 10.0.8 aus dem schon geladenen Installer installieren (nur fuer den aktuellen Benutzer).
# Prueft vorher Groesse und Authenticode-Signatur (Aussteller KiCad Services Corporation).
import os, json, time, subprocess
ROOT = r"."
LOG = os.path.join(ROOT, "out", "install_kicad10_run.log")
EXE = os.path.join(os.environ.get("USERPROFILE", ""), "Downloads", "kicad-10.0.8-x86_64.exe")
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + m + "\n")
log("Start")
size = os.path.getsize(EXE) if os.path.exists(EXE) else -1
log(f"Installer {size} Byte")
if size != 969079176:
    log("Groesse falsch -> Abbruch"); raise SystemExit(1)
ps = ("$s=Get-AuthenticodeSignature -LiteralPath '%s'; "
      "@{Status=[string]$s.Status; Signer=[string]$s.SignerCertificate.Subject} | ConvertTo-Json -Compress") % EXE
r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
sig = json.loads(r.stdout.strip() or "{}")
log("Signatur: " + json.dumps(sig))
signer = (sig.get("Signer") or "").upper()
if sig.get("Status") != "Valid" or "CN=KICAD SERVICES CORPORATION" not in signer:
    log("Signatur nicht gueltig -> Abbruch"); raise SystemExit(2)
log("Installiere (nur aktueller Benutzer, ohne Dialog) ...")
t0 = time.time()
rc = subprocess.run([EXE, "/currentuser", "/S"]).returncode
log(f"Installer beendet rc={rc} nach {time.time() - t0:.0f} s")
base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0", "bin")
for exe in ("kicad-cli.exe", "python.exe", "pcbnew.exe"):
    log(f"{exe}: {'da' if os.path.exists(os.path.join(base, exe)) else 'FEHLT'}")
if os.path.exists(os.path.join(base, "kicad-cli.exe")):
    v = subprocess.run([os.path.join(base, "kicad-cli.exe"), "version"], capture_output=True, text=True)
    log("kicad-cli version: " + (v.stdout or v.stderr).strip())
log("Ende")
