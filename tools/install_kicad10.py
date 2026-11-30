# Laedt den offiziellen KiCad-10.0.8-Installer (kicad.org-Spiegel am CERN), prueft die Signatur
# und installiert KiCad 10 nur fuer den aktuellen Benutzer (kein Admin noetig). Protokoll: out/install_kicad10.log
import os, sys, time, hashlib, subprocess, urllib.request, json
ROOT = r"."
LOG = os.path.join(ROOT, "out", "install_kicad10.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
URLS = ["https://kicad-downloads.s3.cern.ch/windows/stable/kicad-10.0.8-x86_64.exe",
        "https://mirrors.mit.edu/kicad/windows/stable/kicad-10.0.8-x86_64.exe"]
DST = os.path.join(os.environ.get("USERPROFILE", ROOT), "Downloads", "kicad-10.0.8-x86_64.exe")
def w(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + m + "\n")
w("Start")
ok = False
for url in URLS:
    try:
        w("Lade " + url)
        req = urllib.request.urlopen(url, timeout=60)
        total = int(req.headers.get("Content-Length") or 0); w(f"Groesse {total} Byte ({total/1e6:.0f} MB)")
        h = hashlib.sha256(); n = 0; last = 0
        with open(DST + ".part", "wb") as f:
            while True:
                b = req.read(1 << 20)
                if not b: break
                f.write(b); h.update(b); n += len(b)
                if n - last >= 100 << 20: w(f"{n/1e6:.0f} / {total/1e6:.0f} MB"); last = n
        if total and n != total: raise IOError(f"unvollstaendig {n} von {total}")
        os.replace(DST + ".part", DST); w(f"Fertig geladen: {n} Byte, SHA256 {h.hexdigest()}"); ok = True; break
    except Exception as e:
        w("Fehler: " + repr(e))
if ok:
    ps = ("$s=Get-AuthenticodeSignature -LiteralPath '%s'; "
          "[pscustomobject]@{Status=$s.Status.ToString(); Signer=$s.SignerCertificate.Subject} | ConvertTo-Json -Compress") % DST
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    w("Signatur: " + r.stdout.strip() + r.stderr.strip())
    try: sig = json.loads(r.stdout)
    except Exception: sig = {}
    if sig.get("Status") == "Valid" and "KiCad" in (sig.get("Signer") or ""):
        w("Signatur gueltig -> installiere fuer aktuellen Benutzer")
        r2 = subprocess.run([DST, "/currentuser", "/S"]); w(f"Installer beendet, Rueckgabewert {r2.returncode}")
        base = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "bin")
        w("kicad-cli vorhanden: " + str(os.path.isfile(os.path.join(base, "kicad-cli.exe"))) + " in " + base)
    else:
        w("Signatur NICHT gueltig oder nicht von KiCad -> nicht installiert")
w("Ende")
