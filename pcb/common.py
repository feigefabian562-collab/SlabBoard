"""Gemeinsame Pfade fuer alle pcb-Skripte. Aufruf immer aus dem Projektordner:
    .venv\\Scripts\\python -m pcb.check
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "SlabBoard.kicad_pcb"
PRO = ROOT / "SlabBoard.kicad_pro"
DRU = ROOT / "SlabBoard.kicad_dru"
DATA = ROOT / "data"
LANDS_CSV = DATA / "am5_lands.csv"
OUT = ROOT / "out"
FAB = ROOT / "fab"

KICAD_BIN = Path(r"<HOME>\AppData\Local\Programs\KiCad\10.0\bin")
KICAD_CLI = KICAD_BIN / "kicad-cli.exe"
KICAD_PY = KICAD_BIN / "python.exe"
