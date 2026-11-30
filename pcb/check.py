"""DRC der Platine mit kicad-cli. Aufruf aus dem Projektordner:
    .venv\\Scripts\\python -m pcb.check
Exit-Code 0 = keine Verletzungen, 1 = Verletzungen oder Fehler.
"""
import json
import subprocess
import sys
from collections import Counter

from pcb.common import KICAD_CLI, OUT, PCB


def main() -> None:
    out = OUT / "drc.json"
    out.parent.mkdir(exist_ok=True)
    cmd = [str(KICAD_CLI), "pcb", "drc", "--format", "json", "--severity-all",
           "--refill-zones", "--save-board", "--schematic-parity",
           "--output", str(out), str(PCB)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not out.exists():
        print("DRC-Ausgabe fehlt:", r.stderr)
        sys.exit(1)
    data = json.loads(out.read_text(encoding="utf-8"))
    violations = data.get("violations", [])
    unconnected = data.get("unconnected_items", [])
    parity = data.get("schematic_parity", [])
    print("Verletzungen:", len(violations))
    for k, v in Counter(x.get("type", "?") for x in violations).most_common():
        print(f"  {k}: {v}")
    print("Nicht verbunden:", len(unconnected))
    print("Abweichungen Schaltplan/Platine:", len(parity))
    sys.exit(1 if (violations or unconnected) else 0)


if __name__ == "__main__":
    main()
