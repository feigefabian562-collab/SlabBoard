# -*- coding: utf-8 -*-
"""
v25_strict_repo_check.py — Geschärfter, repo-interner Hardware- & DFM-Prüfstand (V25)

Ersetzt das externe `gwen_check.py` direkt im Repository (`tools/v25_strict_repo_check.py`)
und setzt tools Audit-Forderungen (`docs/tool_v24/PRUEFUNG_tool_V24.md` §5 & §6.5)
kompromisslos um:

  1. `G04` erkennt ALLE Blind-, Buried- und Micro-Vias per S-Expression-Klammerparser
     (behebt den Bug in `gwen_check.py`, der in V22 alle 13 Blind-Vias inkl. 5x `In3.Cu->B.Cu`
     übersah!) und prüft Durchgangsbohrungen `< 0,15 mm` (Aspect Ratio > 12:1).
  2. `G07` prüft DFM Kupfergewicht vs. Leiterbahnbreite (`0,09 mm` auf `2 oz`-Innenlagen)
     sowie `0,09-mm`-Engpässe auf Stromschienen (`VSYS`, `+5V`, `+3V3`, `48V`, `VBUS_IN`).
  3. `G08` prüft `.kicad_pro` auf unzulässige `ignore`-Regeln (`via_dangling`,
     `track_dangling`, `hole_clearance`, `isolated_copper`, `copper_sliver`, ...) und zählt
     einseitig angebundene (dangling) Vias direkt in der Platinengeometrie.
  4. `G42` führt unabhängig von KiCad-Ignore-Listen `tools/tool/drclite.py` aus
     (echter Geometrie-Check: Abstände, Kurzschlüsse, Rand, Bohrung-Bohrung, offene Netze).
  5. `G60..G63` prüfen elektrische Bestellreife: Platzhalter-Footprints (`U6`, `U12`, `J16`,
     `Q1-Q6`, `U3`, `U5` WSON-8 vs. SOIC-8), DDR5-Pflichtsignale (`CLK`, `CS`, `RESET`,
     `ALERT`, `SPD_SCL`), M.2-TX/RX-Polung (`J4`, `J5`, `J6`) und offene CPU-/IC-Pflichtpins.
  6. Trennt strikt ehrlich zwischen:
     - `GEOMETRIE_SAUBER` vs. `GEOMETRIE_FEHLERHAFT`
     - `ELEKTRISCH_BESTELLFERTIG` vs. `ELEKTRISCH_NICHT_BESTELLFERTIG`
     Meldet NIEMALS pauschal "BESTANDEN" oder "BESTELLFERTIG", solange Platzhalter-Footprints,
     DFM-Blocker oder unverbundene/vertauschte Pflicht-Pins existieren!

Liest ausschließlich (ändert weder `.kicad_pcb`, `.kicad_pro`, `sch/` noch `sync/`).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

FORBIDDEN_PRO_IGNORES_CRITICAL = {
    "via_dangling",
    "track_dangling",
    "hole_clearance",
    "shorting_items",
    "unconnected_items",
    "clearance",
    "copper_edge_clearance",
    "drill_out_of_range",
    "microvia_drill_out_of_range",
    "track_width",
    "annular_width",
}

FORBIDDEN_PRO_IGNORES_WARN = {
    "isolated_copper",
    "copper_sliver",
    "starved_thermal",
    "connection_width",
    "track_not_centered_on_via",
    "footprint_symbol_mismatch",
    "extra_footprint",
    "courtyards_overlap",
}

POWER_NETS_MIN_WIDTH_MM = {
    "VSYS": 0.25,
    "+5V": 0.20,
    "+3V3": 0.20,
    "VBUS_IN": 0.25,
    "VIN48_DOCK": 0.30,
    "VOUT48_OBEN": 0.30,
    "V48_PROTECTED": 0.30,
    "VDDCR": 0.25,
    "VDDCR_SOC": 0.25,
}

CPU_MANDATORY_NETS = [
    "RESET_L",
    "SYS_RESET_L__AGPIO1",
    "PROCHOT_L",
    "THERMTRIP_L",
    "PWROK",
    "RSMRST_L",
    "PWR_GOOD",
    "SVC",
    "SVD",
    "SVT",
    "VDDCR_SENSE",
    "VDDCR_SOC_SENSE",
    "VSS_SENSE_A",
    "VDDIO_MEM_S3_SENSE",
    "VDD_MISC_SENSE",
]


class CheckRecorder:
    def __init__(self) -> None:
        self.results: list[dict] = []

    def add(
        self,
        cid: str,
        domain: str,
        name: str,
        blocker: bool,
        status: str,
        detail: str,
        evidence: str = "",
    ) -> None:
        """domain: 'GEOMETRIE' | 'ELEKTRIK_DFM' | 'DOKU_REPO'"""
        self.results.append(
            {
                "id": cid,
                "domain": domain,
                "name": name,
                "severity": "BLOCKER" if blocker else "HINWEIS",
                "status": status,
                "detail": detail,
                "evidence": evidence,
            }
        )


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def run_cmd(cmd: list[str] | str, cwd: str) -> tuple[int, str]:
    try:
        p = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=90,
            shell=isinstance(cmd, str),
        )
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as exc:  # noqa: BLE001
        return -1, str(exc)


def iter_top_blocks(text: str, keyword: str):
    """Klammerbalancierter S-Expression-Blockscanner `(keyword ...)`."""
    pat = re.compile(r"\(" + re.escape(keyword) + r"(?=[\s\)])")
    pos = 0
    n = len(text)
    while True:
        m = pat.search(text, pos)
        if not m:
            break
        start = m.start()
        depth = 0
        in_str = False
        i = start
        while i < n:
            ch = text[i]
            if in_str:
                if ch == "\\":
                    i += 2
                    continue
                if ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        yield text[start : i + 1]
                        pos = i + 1
                        break
            i += 1
        else:
            break


def parse_sexpr(block: str) -> list:
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', block)
    stack: list[list] = [[]]
    for tok in tokens:
        if tok == "(":
            sub: list = []
            stack[-1].append(sub)
            stack.append(sub)
        elif tok == ")":
            stack.pop()
        elif tok.startswith('"') and tok.endswith('"'):
            stack[-1].append(tok[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            stack[-1].append(tok)
    return stack[0][0] if stack[0] else []


# ---------------------------------------------------------------------------
# 1. Tiefe Read-Only Platinenanalyse (Geometrie + Stackup + Vias + Netzliste)
# ---------------------------------------------------------------------------
def analyze_pcb(pcb_path: str) -> dict:
    txt = read_text(pcb_path)
    info: dict = {
        "path": pcb_path,
        "bytes": os.path.getsize(pcb_path),
    }

    # 1. Kupferlagen in exakter physikalischer Stackup-Reihenfolge (F.Cu -> In1..InN -> B.Cu)
    m_lay = re.search(r"\(layers\b(.*?)\n\s*\)", txt, re.S)
    ordered_cu: list[str] = []
    if m_lay:
        cu_found = set(re.findall(r'"([A-Za-z0-9_.]+\.Cu)"', m_lay.group(1)))
        inner_cu = sorted(
            (c for c in cu_found if c not in ("F.Cu", "B.Cu")),
            key=lambda s: int(re.search(r"\d+", s).group(0)) if re.search(r"\d+", s) else 99,
        )
        if "F.Cu" in cu_found:
            ordered_cu.append("F.Cu")
        ordered_cu.extend(inner_cu)
        if "B.Cu" in cu_found:
            ordered_cu.append("B.Cu")
    info["copper_layers"] = len(ordered_cu)
    info["copper_names"] = ordered_cu

    # 2. Stackup-Kupferdicken je Lage (z. B. 0.07 mm = 2 oz auf In2/In3)
    cu_thickness_mm: dict[str, float] = {}
    for sblk in iter_top_blocks(txt, "stackup"):
        stree = parse_sexpr(sblk)
        for item in stree[1:]:
            if isinstance(item, list) and len(item) >= 2 and item[0] == "layer":
                lname = str(item[1])
                if lname.endswith(".Cu"):
                    for sub in item[2:]:
                        if isinstance(sub, list) and len(sub) >= 2 and sub[0] == "thickness":
                            try:
                                cu_thickness_mm[lname] = float(sub[1])
                            except ValueError:
                                pass
    info["cu_thickness_mm"] = cu_thickness_mm

    # 3. Boardmaße aus Edge.Cuts
    xs: list[float] = []
    ys: list[float] = []
    for kw in ("gr_line", "gr_rect", "gr_arc", "gr_poly", "gr_circle"):
        for blk in iter_top_blocks(txt, kw):
            if '"Edge.Cuts"' not in blk and "Edge.Cuts" not in blk:
                continue
            for c in re.findall(
                r"\((?:start|end|center|mid|xy)\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)",
                blk,
            ):
                xs.append(float(c[0]))
                ys.append(float(c[1]))
    info["width_mm"] = round(max(xs) - min(xs), 3) if xs else None
    info["height_mm"] = round(max(ys) - min(ys), 3) if ys else None

    # 4. Vias — geschärfte Analyse über klammerbalancierte `(via ...)`-Blöcke!
    via_blocks = list(iter_top_blocks(txt, "via"))
    info["vias_total"] = len(via_blocks)
    blind_vias = 0
    micro_vias = 0
    buried_vias = 0
    non_through_pairs: collections.Counter[str] = collections.Counter()
    illegal_multistep_blind = 0
    sub_015_drills = 0
    via_records: list[tuple[float, float, str, str, str]] = []

    outer_set = {ordered_cu[0], ordered_cu[-1]} if len(ordered_cu) >= 2 else {"F.Cu", "B.Cu"}
    cu_idx_map = {l: idx for idx, l in enumerate(ordered_cu)}

    for vblk in via_blocks:
        vtree = parse_sexpr(vblk)
        has_blind_kw = "blind" in vtree[1:3]
        has_micro_kw = "micro" in vtree[1:3]
        vx, vy = 0.0, 0.0
        vdrill = 0.0
        vlayers: list[str] = []
        vnet = ""
        for sub in vtree[1:]:
            if not isinstance(sub, list) or not sub:
                continue
            h = sub[0]
            if h == "at" and len(sub) >= 3:
                vx, vy = float(sub[1]), float(sub[2])
            elif h == "drill" and len(sub) >= 2:
                vdrill = float(sub[1])
            elif h == "layers" and len(sub) >= 3:
                vlayers = [str(x) for x in sub[1:]]
            elif h == "net" and len(sub) >= 2:
                vnet = str(sub[-1])

        l0 = vlayers[0] if vlayers else "?"
        l1 = vlayers[-1] if vlayers else "?"
        via_records.append((vx, vy, l0, l1, vnet))

        is_full_through = (set(vlayers) == outer_set) and not has_blind_kw and not has_micro_kw
        if not is_full_through:
            pair_lbl = f"{l0}->{l1}"
            non_through_pairs[pair_lbl] += 1
            if has_micro_kw:
                micro_vias += 1
            elif l0 in outer_set or l1 in outer_set or has_blind_kw:
                blind_vias += 1
            else:
                buried_vias += 1

            # 1-Step-HDI erlaubt auf Außenlagen nur Sprung um exakt 1 Nachbarlage (L1->L2 oder LN->LN-1)
            if l0 in cu_idx_map and l1 in cu_idx_map:
                span = abs(cu_idx_map[l0] - cu_idx_map[l1])
                if (l0 in outer_set or l1 in outer_set) and span > 1:
                    illegal_multistep_blind += 1
        else:
            if 0 < vdrill < 0.149:
                sub_015_drills += 1

    info["non_through_vias"] = blind_vias + micro_vias + buried_vias
    info["blind_vias"] = blind_vias
    info["micro_vias"] = micro_vias
    info["buried_vias"] = buried_vias
    info["non_through_pairs"] = dict(non_through_pairs)
    info["illegal_multistep_blind_vias"] = illegal_multistep_blind
    info["through_vias_drill_lt_015mm"] = sub_015_drills

    # 5. Segmente: Winkel, 2-oz-DFM, 0.09-mm-Stromschienen & Knoten-Anbindung für Dangling-Check
    seg_blocks = list(iter_top_blocks(txt, "segment"))
    info["segments_total"] = len(seg_blocks)
    info["zones_total"] = len(list(iter_top_blocks(txt, "zone")))

    heavy_cu_layers = {l for l, th in cu_thickness_mm.items() if th >= 0.065}
    fine_on_2oz: collections.Counter[str] = collections.Counter()
    thin_power_segs: collections.Counter[str] = collections.Counter()
    pts_2d: dict[tuple[float, float, str], list[tuple[float, float]]] = collections.defaultdict(list)
    layer_endpoints: dict[str, set[tuple[int, int]]] = collections.defaultdict(set)

    for sblk in seg_blocks:
        ms = re.search(
            r'\(start\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)\s*'
            r'\(end\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)\s*'
            r'\(width\s+(-?\d+(?:\.\d+)?)\)\s*'
            r'\(layer\s+"([^"]+)"\)',
            sblk,
        )
        if not ms:
            continue
        x1, y1, x2, y2, w = (float(ms.group(i)) for i in range(1, 6))
        lay = ms.group(6)
        mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', sblk)
        net = mn.group(1) if mn else ""

        if lay in heavy_cu_layers and w < 0.15 - 1e-4:
            fine_on_2oz[lay] += 1
        if net in POWER_NETS_MIN_WIDTH_MM and w < POWER_NETS_MIN_WIDTH_MM[net] - 1e-4:
            thin_power_segs[net] += 1

        p1 = (round(x1, 3), round(y1, 3), lay)
        p2 = (round(x2, 3), round(y2, 3), lay)
        pts_2d[p1].append((round(x2, 3), round(y2, 3)))
        pts_2d[p2].append((round(x1, 3), round(y1, 3)))

        layer_endpoints[lay].add((int(round(x1 * 100)), int(round(y1 * 100))))
        layer_endpoints[lay].add((int(round(x2 * 100)), int(round(y2 * 100))))

    right_angles = 0
    acute_angles = 0
    for (nx, ny, _), others in pts_2d.items():
        if len(others) != 2:
            continue
        ax, ay = others[0][0] - nx, others[0][1] - ny
        bx, by = others[1][0] - nx, others[1][1] - ny
        na, nb = math.hypot(ax, ay), math.hypot(bx, by)
        if na < 1e-6 or nb < 1e-6:
            continue
        cosang = max(-1.0, min(1.0, (ax * bx + ay * by) / (na * nb)))
        ang = math.degrees(math.acos(cosang))
        if abs(ang - 90.0) < 1.0:
            right_angles += 1
        elif ang < 89.0:
            acute_angles += 1

    info["right_angle_bends"] = right_angles
    info["acute_bends"] = acute_angles
    info["fine_traces_on_2oz"] = dict(fine_on_2oz)
    info["thin_power_segments"] = dict(thin_power_segs)

    # Zonen-Netze pro Lage
    zone_net_layers: dict[str, set[str]] = collections.defaultdict(set)
    for zblk in iter_top_blocks(txt, "zone"):
        ztree = parse_sexpr(zblk)
        znet = ""
        zlays: list[str] = []
        for sub in ztree[1:]:
            if isinstance(sub, list) and sub:
                if sub[0] == "net_name" and len(sub) >= 2:
                    znet = str(sub[1])
                elif sub[0] == "net" and len(sub) >= 2 and not znet:
                    znet = str(sub[-1])
                elif sub[0] in ("layer", "layers"):
                    zlays.extend(str(x) for x in sub[1:])
        for zl in zlays:
            zone_net_layers[znet].add(zl)

    # 6. Footprints, Pad-Netze & Platzhalter-Erkennung
    footprints: dict[str, dict] = {}
    net_to_pins: dict[str, list[str]] = collections.defaultdict(list)
    netless_cu_pads = 0

    for fp_blk in iter_top_blocks(txt, "footprint"):
        ftree = parse_sexpr(fp_blk)
        fpid = str(ftree[1]) if len(ftree) > 1 else ""
        fx, fy, fang = 0.0, 0.0, 0.0
        ref, val = "", ""
        named_pins: dict[str, str] = {}
        for item in ftree[2:]:
            if not isinstance(item, list) or not item:
                continue
            h = item[0]
            if h == "at" and len(item) >= 3:
                fx, fy = float(item[1]), float(item[2])
                fang = float(item[3]) if len(item) > 3 else 0.0
            elif h == "property" and len(item) >= 3:
                if item[1] == "Reference":
                    ref = str(item[2])
                elif item[1] == "Value":
                    val = str(item[2])
            elif h == "pad" and len(item) >= 4:
                pnum = str(item[1])
                ptype = str(item[2])
                pnet = ""
                players: list[str] = []
                px, py = 0.0, 0.0
                for sub in item[4:]:
                    if isinstance(sub, list) and sub:
                        if sub[0] == "at" and len(sub) >= 3:
                            px, py = float(sub[1]), float(sub[2])
                        elif sub[0] == "net" and len(sub) >= 2:
                            pnet = str(sub[-1])
                        elif sub[0] == "layers":
                            players = [str(x) for x in sub[1:]]
                has_cu = any(l.endswith(".Cu") or l == "*.Cu" for l in players) and ptype != "np_thru_hole"
                if has_cu:
                    rad = math.radians(fang)
                    gx = fx + px * math.cos(rad) + py * math.sin(rad)
                    gy = fy - px * math.sin(rad) + py * math.cos(rad)
                    for l in players:
                        if l == "*.Cu":
                            for cl in ordered_cu:
                                layer_endpoints[cl].add((int(round(gx * 100)), int(round(gy * 100))))
                        elif l.endswith(".Cu"):
                            layer_endpoints[l].add((int(round(gx * 100)), int(round(gy * 100))))
                    if not pnet:
                        netless_cu_pads += 1
                if pnum != "" and pnum not in named_pins:
                    named_pins[pnum] = pnet
                    if pnet:
                        net_to_pins[pnet].append(f"{ref}.{pnum}")
        footprints[ref] = {
            "fpid": fpid,
            "value": val,
            "pins": named_pins,
        }

    # Einseitig angebundene Vias abschätzen (Via hat nur auf <= 1 Lage Kontakt zu Bahn/Pad/Zone)
    single_sided_vias = 0
    for vx, vy, l0, l1, vnet in via_records:
        if l0 not in cu_idx_map or l1 not in cu_idx_map:
            continue
        i0, i1 = cu_idx_map[l0], cu_idx_map[l1]
        spanned = ordered_cu[min(i0, i1) : max(i0, i1) + 1]
        connected_layers = 0
        ix, iy = int(round(vx * 100)), int(round(vy * 100))
        z_lays = zone_net_layers.get(vnet, set())
        for sl in spanned:
            if sl in z_lays:
                connected_layers += 1
                continue
            hit = False
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    if (ix + dx, iy + dy) in layer_endpoints[sl]:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                connected_layers += 1
        if connected_layers <= 1:
            single_sided_vias += 1

    info["footprints_total"] = len(footprints)
    info["netless_cu_pads"] = netless_cu_pads
    info["single_sided_or_dangling_vias"] = single_sided_vias
    info["footprints_detail"] = footprints
    info["net_to_pins"] = net_to_pins
    return info


# ---------------------------------------------------------------------------
# 2. Einzel-Prüfgruppen (Geometrie vs. Elektrik/DFM vs. Repo/Doku)
# ---------------------------------------------------------------------------
def run_all_checks(repo: str, pcb_path: str, sch_root: str | None, rec: CheckRecorder) -> dict | None:
    # --- Git & Repo ---
    if os.path.isdir(os.path.join(repo, ".git")):
        rc, head = run_cmd(["git", "rev-parse", "--short", "HEAD"], repo)
        _, subj = run_cmd(["git", "log", "-1", "--pretty=%s"], repo)
        rec.add(
            "G10", "DOKU_REPO", "Git-Referenz erfasst", False,
            "PASS" if rc == 0 else "WARN",
            f"HEAD {head.strip()} | {subj.strip()[:80]}", "git log -1",
        )
    else:
        rec.add("G10", "DOKU_REPO", "Git-Repo vorhanden", False, "WARN", "Kein .git gefunden", repo)

    # --- PCB Existenz & Basisgeometrie ---
    if not os.path.isfile(pcb_path):
        rec.add("G01", "GEOMETRIE", "Platinendatei vorhanden", True, "FAIL", f"Fehlt: {pcb_path}", pcb_path)
        return None
    rec.add("G01", "GEOMETRIE", "Platinendatei vorhanden", True, "PASS", pcb_path, pcb_path)

    info = analyze_pcb(pcb_path)
    size_ok = (
        info["width_mm"] is not None
        and abs(info["width_mm"] - 157.1) <= 0.5
        and abs(info["height_mm"] - 119.1) <= 0.5
    )
    rec.add(
        "G02", "GEOMETRIE", "Boardmaß 157,1 x 119,1 mm (+/-0,5 mm)", True,
        "PASS" if size_ok else "FAIL",
        f"{info['width_mm']} x {info['height_mm']} mm ({info['footprints_total']} Footprints, {info['segments_total']} Segmente)",
        pcb_path,
    )

    cu_cnt = info["copper_layers"]
    rec.add(
        "G03", "ELEKTRIK_DFM", "Lagenaufbau (Ziel Rev B: 10L symmetrisch; V22: 8L)", False,
        "PASS" if cu_cnt == 10 else ("WARN" if cu_cnt == 8 else "FAIL"),
        f"{cu_cnt} Kupferlagen ({', '.join(info['copper_names'])}) — Hinweis: für Rev B ist 10L 1-Step-HDI empfohlen!",
        pcb_path,
    )

    # --- G04 GESCHÄRFT: Alle Blind-/Buried-/Micro-Vias + 0.12-mm-Bohrungen ---
    nt_vias = info["non_through_vias"]
    ill_blind = info["illegal_multistep_blind_vias"]
    sub015 = info["through_vias_drill_lt_015mm"]
    g04_ok = (nt_vias == 0 and sub015 == 0) or (ill_blind == 0 and sub015 == 0 and cu_cnt >= 10)
    rec.add(
        "G04", "ELEKTRIK_DFM",
        "Via-DFM: Keine illegalen Multi-Step-Blind-Vias & keine TH-Bohrung < 0,15 mm",
        True,
        "PASS" if g04_ok else "FAIL",
        f"{info['vias_total']} Vias gesamt | {nt_vias} nicht-durchgehend "
        f"(blind={info['blind_vias']}, micro={info['micro_vias']}, buried={info['buried_vias']}, "
        f"Paare={info['non_through_pairs']}, davon {ill_blind} illegale Multi-Step-Blind-Vias!) | "
        f"{sub015} Durchgangsvias mit Bohrung < 0,15 mm (AR > 12:1)!",
        pcb_path,
    )

    rec.add(
        "G05", "GEOMETRIE", "Oktilineare Spurgeometrie (90°-Knicke / spitze Winkel)", False,
        "PASS" if info["right_angle_bends"] == 0 and info["acute_bends"] == 0 else "WARN",
        f"{info['right_angle_bends']} 90°-Knicke, {info['acute_bends']} spitze Winkel (2-Segment-Knoten)",
        pcb_path,
    )

    # --- G07 NEU: 0.09-mm-Spuren auf 2-oz-Kupfer & Stromschienen ---
    f2oz = info["fine_traces_on_2oz"]
    tpwr = info["thin_power_segments"]
    rec.add(
        "G07a", "ELEKTRIK_DFM", "DFM Ätzbarkeit: Keine Feinspuren (< 0,15 mm) auf 2-oz-Innenlagen", True,
        "PASS" if not f2oz else "FAIL",
        "0 Feinspuren auf 2 oz" if not f2oz else f"NICHT ÄTZBAR: {f2oz} Segmente < 0,15 mm auf 2-oz-Kupfer!",
        pcb_path,
    )
    rec.add(
        "G07b", "ELEKTRIK_DFM", "Stromtragfähigkeit: Keine Schmalspuren auf Power-Rails", True,
        "PASS" if not tpwr else "FAIL",
        "Alle Power-Segmente breit genug" if not tpwr else f"THERMISCHES RISIKO: Schmale Power-Segmente {tpwr}",
        pcb_path,
    )

    # --- G08 NEU: .kicad_pro Ignore-Audit & Dangling Vias ---
    pro_path = os.path.join(repo, "SlabBoard.kicad_pro")
    if os.path.isfile(pro_path):
        pro_data = json.loads(read_text(pro_path))
        severities = pro_data.get("board", {}).get("design_settings", {}).get("rule_severities", {})
        crit_ignored = sorted(k for k, v in severities.items() if v == "ignore" and k in FORBIDDEN_PRO_IGNORES_CRITICAL)
        warn_ignored = sorted(k for k, v in severities.items() if v == "ignore" and k in FORBIDDEN_PRO_IGNORES_WARN)
        all_ignored = sorted(k for k, v in severities.items() if v == "ignore")
        rec.add(
            "G08", "ELEKTRIK_DFM",
            "KiCad-Projektregeln (.kicad_pro): Keine unterdrückten Pflicht-DRC-Checks",
            True,
            "PASS" if not crit_ignored and info["single_sided_or_dangling_vias"] == 0 else "FAIL",
            f"{len(all_ignored)} Regeln auf 'ignore' — kritisch verboten: {crit_ignored}; "
            f"weitere kritische Maskierungen: {warn_ignored}; "
            f"geometrisch erkannte einseitige/dangling Vias: {info['single_sided_or_dangling_vias']}",
            pro_path,
        )
    else:
        rec.add("G08", "ELEKTRIK_DFM", "SlabBoard.kicad_pro vorhanden", True, "FAIL", "SlabBoard.kicad_pro fehlt", pro_path)

    # --- G42 NEU: Unabhängiger Geometrie-Lauf mit tools/tool/drclite.py ---
    tool_dir = os.path.join(repo, "tools", "tool")
    if os.path.isfile(os.path.join(tool_dir, "drclite.py")):
        if tool_dir not in sys.path:
            sys.path.insert(0, tool_dir)
        import drclite  # type: ignore
        drc_res_full = drclite.check(pcb_path, clr=0.085, edge_clr=0.28, hole_clr=0.15, verbose=100000)
        all_viols = drc_res_full.get("beispiele", [])
        active_viols = [
            v for v in all_viols
            if "<frei" not in str(v[2]) and "<frei" not in str(v[3])
        ]
        netless_viols = len(all_viols) - len(active_viols)
        open_no_zone = drc_res_full.get("offen_ohne_zone", {})
        geo_ok = (len(active_viols) == 0 and len(open_no_zone) == 0)

        drc_summary = dict(drc_res_full)
        drc_summary["active_net_violations"] = len(active_viols)
        drc_summary["netless_pad_collisions"] = netless_viols
        drc_summary["beispiele_aktiv"] = active_viols[:12]
        drc_summary["beispiele"] = all_viols[:12]
        info["drclite"] = drc_summary

        rec.add(
            "G42", "GEOMETRIE",
            "Unabhängige Geometrie-DRC (tools/tool/drclite.py: clr=0.085, edge=0.28, hole=0.15)",
            True,
            "PASS" if geo_ok else "FAIL",
            f"Aktive Netz-Verstöße={len(active_viols)}, offene Netze ohne Zone={len(open_no_zone)} "
            f"(zusätzlich {netless_viols} Kollisionen an netzlosen Platzhalter-Pads <frei*>, gemeldet in G60)",
            os.path.join(tool_dir, "drclite.py"),
        )
    else:
        rec.add("G42", "GEOMETRIE", "tools/tool/drclite.py vorhanden", True, "FAIL", "drclite.py fehlt", tool_dir)

    # --- G60..G63 NEU: Elektrische Bestellreife (Platzhalter & Pflichtverbindungen) ---
    fps = info["footprints_detail"]
    n2p = info["net_to_pins"]

    placeholders = []
    for ref, fd in sorted(fps.items()):
        fpid = fd["fpid"]
        pcnt = len(fd["pins"])
        if fpid.endswith("_PH"):
            placeholders.append(f"{ref} ({fpid}, {pcnt} Pins)")
        elif ref == "U5" and "SOIC-8" in fpid:
            placeholders.append(f"U5 ({fpid} -> muss WSON-8 8x6mm für W25Q256JWEIQ sein!)")
        elif ref == "U3" and "QFN-76" in fpid and "USB5744" in fd["value"]:
            placeholders.append(f"U3 ({fd['value']} hat VQFN-56, PCB nutzt {fpid} mit {sum(1 for v in fd['pins'].values() if not v)} offenen Pads)")
        elif ref == "U30" and sum(1 for v in fd["pins"].values() if v) <= 8:
            placeholders.append(f"U30 (LM5148 nur {sum(1 for v in fd['pins'].values() if v)}/{pcnt} Pins beschaltet)")
        elif ref == "U33" and fd["pins"].get("18") == "VDD_18":
            placeholders.append("U33 (TPS1663 eFuse missbraucht freie NC-Pins 18..21 als Quelle für VDD_18/VDDIO_MEM_S3/VDD_MISC/+1V8_S5)")

    rec.add(
        "G60", "ELEKTRIK_DFM",
        "Keine Platzhalter-Footprints oder Gehäuse-Mismatches (U6, U12, J16, Q1-Q6, U5, U3, U30, U33)",
        True,
        "PASS" if not placeholders else "FAIL",
        "Alle IC-/Stecker-Footprints datenblattkonform" if not placeholders else f"{len(placeholders)} Platzhalter/Mismatches: " + "; ".join(placeholders),
        pcb_path,
    )

    # G61: DDR5 Pflichtsignale an J1 & J2 + SPD_SCL an U1
    ddr5_issues = []
    for jref, ch in (("J1", "A"), ("J2", "B")):
        if jref in fps:
            jp = fps[jref]["pins"]
            for pnum, pname in (("106", "CS0_A_n"), ("161", "CS0_B_n"), ("163", "RESET_n"), ("108", "ALERT_n")):
                if not jp.get(pnum):
                    ddr5_issues.append(f"{jref}.{pnum} ({pname}) offen")
            ck_net = jp.get("131", "")
            if "CHECK" in ck_net or "CLK" not in ck_net:
                ddr5_issues.append(f"{jref}.131 (CK0_A_t) hängt falsch auf '{ck_net}'")
    spd_nodes = n2p.get("SPD_SCL", [])
    if not any(n.startswith("U1.") for n in spd_nodes):
        ddr5_issues.append(f"SPD_SCL ({spd_nodes}) hat keine Verbindung zu U1")

    rec.add(
        "G61", "ELEKTRIK_DFM",
        "DDR5-Pflichtsignale (CLK, CS0, RESET_n, ALERT_n, SPD_SCL->U1) vollständig verbunden",
        True,
        "PASS" if not ddr5_issues else "FAIL",
        "DDR5-Steuerbus vollständig" if not ddr5_issues else f"{len(ddr5_issues)} DDR5-Defekte: " + "; ".join(ddr5_issues[:10]),
        pcb_path,
    )

    # G62: M.2 PET/PER Polung (J4, J5, J6)
    m2_issues = []
    for jref, p_per, p_pet in (("J4", "43", "49"), ("J5", "43", "49"), ("J6", "41", "35")):
        if jref in fps:
            jp = fps[jref]["pins"]
            net_per = jp.get(p_per, "")
            net_pet = jp.get(p_pet, "")
            # Auf M.2 ist PER = Modul-RX (muss CPU-TX hinter AC-Cap empfangen, nicht PCIE_RX*!)
            if net_per.startswith("PCIE_RX") or "PET" in net_pet:
                m2_issues.append(f"{jref}: PER(Pin {p_per})='{net_per}' / PET(Pin {p_pet})='{net_pet}' vertauscht!")

    rec.add(
        "G62", "ELEKTRIK_DFM",
        "M.2 PCIe TX/RX-Richtung korrekt (CPU-TX via AC-Cap -> Modul-PER, CPU-RX -> Modul-PET)",
        True,
        "PASS" if not m2_issues else "FAIL",
        "M.2 Polung an J4/J5/J6 korrekt" if not m2_issues else "; ".join(m2_issues),
        pcb_path,
    )

    # G63: Offene CPU-Pflichtpins, U4 HDMI-Eingang, HDMI_HPD, C0_CC1
    sig_issues = []
    for mnet in CPU_MANDATORY_NETS:
        nodes = n2p.get(mnet, [])
        if len(nodes) < 2:
            sig_issues.append(f"{mnet} ({len(nodes)} Pin: {nodes})")
    if "U4" in fps and not fps["U4"]["pins"].get("29"):
        sig_issues.append("U4.29 (TDP2004 IN_D0p) offen — HDMI ohne Quelle")
    for snet in ("HDMI_HPD", "C0_CC1"):
        if len(n2p.get(snet, [])) == 1:
            sig_issues.append(f"{snet} ist 1-Pin-Netz ({n2p[snet]})")

    rec.add(
        "G63", "ELEKTRIK_DFM",
        "CPU-Kontroll-/Sense-Leitungen, HDMI-Quelle (U4) & Sidebands (HDMI_HPD, C0_CC1) verbunden",
        True,
        "PASS" if not sig_issues else "FAIL",
        "Alle kritischen Systemsignale >=2 Pins" if not sig_issues else f"{len(sig_issues)} offene Pflichtsignale: " + "; ".join(sig_issues[:10]),
        pcb_path,
    )

    # G22: Schaltplan-Prüfung (echte Datenblatt-Pin-Namen statt Netznamen!)
    target_sch = sch_root or os.path.join(repo, "sch", "SlabBoard.kicad_sch")
    if os.path.isfile(target_sch):
        sch_dir = os.path.dirname(target_sch)
        sch_files = sorted(f for f in os.listdir(sch_dir) if f.endswith(".kicad_sch"))
        all_sch_txt = "\n".join(read_text(os.path.join(sch_dir, f)) for f in sch_files)
        # Prüfe ob J4 noch Netznamen wie "M2A_PETp0" als Symbol-Pin-Namen verwendet
        uses_net_as_pinname = '(name "M2A_PETp0"' in all_sch_txt or '(name "OCU_TXP0"' in all_sch_txt
        nc_count = len(re.findall(r"\(no_connect\b", all_sch_txt))
        rec.add(
            "G22", "ELEKTRIK_DFM",
            "Schaltplan nutzt echte Datenblatt-Pin-Namen & keine pauschalen No-Connect-Masken",
            True,
            "FAIL" if uses_net_as_pinname or nc_count > 150 else "PASS",
            f"{len(sch_files)} Blätter in {sch_dir} | Netznamen-als-Pinname={uses_net_as_pinname} | no_connect={nc_count}",
            target_sch,
        )
    else:
        rec.add("G22", "ELEKTRIK_DFM", "Schaltplan vorhanden", True, "FAIL", f"Fehlt: {target_sch}", target_sch)

    return info


def main() -> int:
    ap = argparse.ArgumentParser(description="V25 geschärfter Hardware- & Repo-Prüfstand")
    ap.add_argument("--repo", default=DEFAULT_REPO, help="Pfad zum SlabBoard-Repository")
    ap.add_argument("--pcb", default=None, help="Optionaler Pfad zur zu prüfenden .kicad_pcb")
    ap.add_argument("--sch-root", default=None, help="Optionaler Pfad zur Root-.kicad_sch")
    ap.add_argument("--json", default=None, help="Ausgabepfad JSON-Bericht")
    ap.add_argument("--md", default=None, help="Ausgabepfad Markdown-Bericht")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        print(f"FEHLER: Repo nicht gefunden: {repo}", file=sys.stderr)
        return 2

    pcb_path = os.path.abspath(args.pcb) if args.pcb else os.path.join(repo, "SlabBoard.kicad_pcb")
    rec = CheckRecorder()
    info = run_all_checks(repo, pcb_path, args.sch_root, rec)

    geo_fails = [
        r for r in rec.results
        if r["domain"] == "GEOMETRIE" and r["severity"] == "BLOCKER" and r["status"] == "FAIL"
    ]
    elec_fails = [
        r for r in rec.results
        if r["domain"] == "ELEKTRIK_DFM" and r["severity"] == "BLOCKER" and r["status"] == "FAIL"
    ]
    all_blockers = [r for r in rec.results if r["severity"] == "BLOCKER" and r["status"] == "FAIL"]

    verdict_geometry = "GEOMETRIE_SAUBER" if not geo_fails else "GEOMETRIE_FEHLERHAFT"
    verdict_electrical = "ELEKTRISCH_BESTELLFERTIG" if (not geo_fails and not elec_fails) else "ELEKTRISCH_NICHT_BESTELLFERTIG"
    if verdict_electrical == "ELEKTRISCH_BESTELLFERTIG":
        overall_verdict = "ELEKTRISCH_BESTELLFERTIG"
    elif verdict_geometry == "GEOMETRIE_SAUBER":
        overall_verdict = "GEOMETRIE_SAUBER_ABER_ELEKTRISCH_NICHT_BESTELLFERTIG"
    else:
        overall_verdict = "NICHT_BESTELLFERTIG_GEOMETRIE_UND_ELEKTRIK_OFFEN"

    counts = collections.Counter(r["status"] for r in rec.results)
    stamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    board_summary = None
    if info:
        board_summary = {
            k: v for k, v in info.items()
            if k not in ("footprints_detail", "net_to_pins")
        }

    payload = {
        "project": "Slab / SlabBoard (V25 Strict Repo Check)",
        "checked_at": stamp,
        "repo": repo,
        "pcb_checked": pcb_path,
        "board": board_summary,
        "summary": {
            "total": len(rec.results),
            "pass": counts.get("PASS", 0),
            "fail": counts.get("FAIL", 0),
            "warn": counts.get("WARN", 0),
            "open_geometry_blockers": len(geo_fails),
            "open_electrical_dfm_blockers": len(elec_fails),
            "open_blockers_total": len(all_blockers),
            "verdict_geometry": verdict_geometry,
            "verdict_electrical": verdict_electrical,
            "verdict": overall_verdict,
        },
        "checks": rec.results,
    }

    json_path = args.json or os.path.join(repo, "out", "v25", "STRICT_REPO_CHECK.json")
    md_path = args.md or os.path.join(repo, "out", "v25", "STRICT_REPO_CHECK.md")
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(md_path)), exist_ok=True)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    md_lines = [
        "# V25 Strict Repo Check — SlabBoard (Ehrliche Trennung Geometrie vs. Elektrische Bestellreife)",
        "",
        f"- **Zeitpunkt:** `{stamp}`",
        f"- **Geprüfte Platine:** `{pcb_path}`",
        f"- **Urteil Geometrie (`drclite.py` + Maßcheck):** **`{verdict_geometry}`** (`{len(geo_fails)}` Geometrie-Blocker)",
        f"- **Urteil Elektrische & DFM-Bestellreife:** **`{verdict_electrical}`** (`{len(elec_fails)}` Elektrik-/DFM-Blocker)",
        f"- **Gesamturteil:** **`{overall_verdict}`**",
        "",
        "| ID | Domäne | Prüfpunkt | Schwere | Status | Befund |",
        "|---|---|---|---|---|---|",
    ]
    for r in rec.results:
        md_lines.append(
            f"| `{r['id']}` | `{r['domain']}` | {r['name']} | {r['severity']} | **{r['status']}** | {r['detail']} |"
        )
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"V25 Strict Repo Check — {stamp}")
    print(f"PCB: {pcb_path}")
    print("-" * 108)
    for r in rec.results:
        print(f"[{r['status']:4}] {r['id']:4} ({r['domain']:12}) {r['name']}: {r['detail']}")
    print("-" * 108)
    print(f"Urteil Geometrie:  {verdict_geometry}")
    print(f"Urteil Elektrisch: {verdict_electrical}")
    print(f"Gesamturteil:      {overall_verdict} (PASS={counts.get('PASS',0)}, FAIL={counts.get('FAIL',0)}, WARN={counts.get('WARN',0)})")
    print(f"JSON: {json_path}")
    print(f"MD:   {md_path}")
    return 0 if not all_blockers else 1


if __name__ == "__main__":
    sys.exit(main())
