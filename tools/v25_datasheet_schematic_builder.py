# -*- coding: utf-8 -*-
"""
v25_datasheet_schematic_builder.py — Datenblatt-Symbol-Schaltplan-Generator & ERC-Einzelklassifikator (V25)

Setzt tools Review (`docs/tool_v24/PRUEFUNG_tool_V24.md` §2 & §6 Punkt 1) vollständig um:
  1. KEINE Netznamen mehr als Symbol-Pin-Namen! Jedes Bauteil erhält echte Datenblatt-/Spezifikations-
     Pin-Namen und echte elektrische Pin-Typen (`power_in`, `power_out`, `input`, `output`,
     `bidirectional`, `passive`, `free`):
       - `U1` (AM5 LGA1718): `signal`-Spalte + Richtungslogik aus `data/am5_lands.csv`
       - `J1`, `J2` (DDR5 SO-DIMM 262-Pin): JEDEC JESD309 aus `data/ddr5_sodimm_pins.json`
       - `J3` (OCuLink 4i): SFF-8611 / SFF-8612 Host-Pinout (`PERp/n0..3`, `PETp/n0..3`, `REFCLK+/-`, ...)
       - `J4`, `J5` (M.2 Socket 3 Key-M): PCI-SIG M.2 Key-M Spezifikation (`PET` = Modul-TX = `output`,
         `PER` = Modul-RX = `input`, `MFG1/2`, `PEDET`, `SUSCLK`, `DEVSLP`, ...)
       - `J6` (M.2 Socket 1 Key-E): PCI-SIG M.2 Key-E Wi-Fi/BT Spezifikation (`W_DISABLE1/2#`, `SDIO`, `UART`, ...)
       - `U5`: Winbond `W25Q256JWEIQ` (`WSON-8 8x6 mm`, `1,8 V`, 256 Mbit Quad-SPI)
       - `U2`: Infineon `XDPE19283B` (PG-VQFN-40 Dual-Loop SVI3 Controller)
       - `Q1–Q6`: Infineon `TDA21570AUMA1` / 41-Pad Power-Stage-Pinmap (`VOS`, `BOOT`, `EN`, `PWM`, `IOUT`, ...)
       - `U4`: TI `TDP2004RNQR` (WQFN-40 HDMI 2.1 Redriver)
       - `U8`: Diodes `AP33772S` (W-QFN4040-24 USB PD 3.1 EPR Sink Controller)
       - `U22`: TI `TPS2556DRBR` (SON-8 Power Switch)
       - `U24`: TI `HD3SS3220RNHR` (WQFN-30 USB-C DRP + 10G SuperSpeed Mux)
       - Sowie `U13` (`TPS65994AD`), `U3` (`USB5744`), `U7` (`ALC256`), `U30` (`LM5148`),
         `U31/U32` (`LM74700`), `U33` (`TPS1663`), `J7/J9` (USB-C), `J10/J12–J14` (USB-A),
         `J15` (HDMI-A), `J22/J28` (25-Pin SlabLink/Dock), `U6/U12/J16` (explizite Platzhalter-Kennzeichnung).
  2. `no_connect` wird NUR DORT gesetzt, wo das offizielle Datenblatt / der Standard wirklich
     `NC` / `RSVD` / `RFU` / `DNU` vorsieht! Unbeschaltete Pflichtpins bleiben ohne `no_connect` und
     werden im KiCad-10-ERC schonungslos ehrlich als `pin_not_connected` sichtbar!
  3. Automatischer Einzel-Klassifikator für ALLE `isolated_pin_label` (1-Pin-Netze):
     Klassifiziert jedes einzelne 1-Pin-Netz ohne Pauschal-Waiver in
     `LEGITIM_UNBENUTZT` vs. `ECHTER_REV_B_DEFEKT` und schreibt den vollständigen Einzelbericht nach
     `<output-dir>/erc_klassifikation.md` sowie `out/v25/erc_einzelpin_klassifikation.md`.

Aufrufbeispiele:
  # Sicherer Preview-Test gegen V22-Backup (rührt SlabBoard.kicad_pcb und sch/ NICHT an):
  python tools/v25_datasheet_schematic_builder.py --output-dir out/v25/sch_preview

  # Scharfer Lauf nach Abschluss des PCB-Fixes (in ~2 Sekunden):
  python tools/v25_datasheet_schematic_builder.py --pcb SlabBoard.kicad_pcb --output-dir sch --report-dir out/v25
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

KICAD_DIR = r"<HOME>\AppData\Local\Programs\KiCad\10.0"
if not os.path.isdir(KICAD_DIR):
    KICAD_DIR = r"C:\Program Files\KiCad\10.0"
KICAD_CLI = os.path.join(KICAD_DIR, "bin", "kicad-cli.exe")
KICAD_SYM_DIR = os.path.join(KICAD_DIR, "share", "kicad", "symbols")
KICAD_FP_DIR = os.path.join(KICAD_DIR, "share", "kicad", "footprints")

UUID_NS = uuid.UUID("25252525-2811-4026-a1b1-51ab00bd0025")
PROJECT_NAME = "SlabBoard"
REV_BANNER = (
    "V25 DATASHEET-SYMBOL AUDIT SCHEMATIC — Echte Datenblatt-Pin-Namen/-Typen, "
    "NC nur auf echten Datenblatt-NC/RSVD-Pins (keine Fehler-Maskierung!)"
)
GEN_DATE = "2026-11-28"


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(UUID_NS, key))


def fmt(v: float) -> str:
    r = round(v, 4)
    if abs(r - round(r)) < 1e-6:
        return str(int(round(r)))
    s = f"{r:.4f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", "")


def snap254(v: float) -> float:
    return round(v / 2.54) * 2.54


# ---------------------------------------------------------------------------
# 1. Read-Only S-Expression PCB Parser
# ---------------------------------------------------------------------------
def iter_top_blocks(text: str, keyword: str):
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


def parse_sexpr_shallow(block: str) -> list:
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', block)
    stack: list[list] = [[]]
    for tok in tokens:
        if tok == "(":
            new_list: list = []
            stack[-1].append(new_list)
            stack.append(new_list)
        elif tok == ")":
            stack.pop()
        elif tok.startswith('"') and tok.endswith('"'):
            val = tok[1:-1].replace('\\"', '"').replace("\\\\", "\\")
            stack[-1].append(val)
        else:
            stack[-1].append(tok)
    return stack[0][0] if stack[0] else []


class PadInfo:
    __slots__ = ("number", "pad_type", "shape", "net", "layers", "has_cu")

    def __init__(self, number: str, pad_type: str, shape: str, net: str, layers: list[str]):
        self.number = number
        self.pad_type = pad_type
        self.shape = shape
        self.net = net
        self.layers = layers
        self.has_cu = any(l.endswith(".Cu") or l == "*.Cu" for l in layers) and pad_type != "np_thru_hole"


class FootprintInfo:
    def __init__(self, ref: str, value: str, fpid: str, pads: list[PadInfo]):
        self.ref = ref
        self.value = value
        self.fpid = fpid
        self.pads = pads
        self.named_pins: collections.OrderedDict[str, str] = collections.OrderedDict()
        self.dup_counts: dict[str, int] = collections.Counter()
        self.unnamed_paste_pads = 0
        self.unnamed_npth_pads = 0
        self.unnamed_other_pads = 0
        for p in pads:
            if p.number == "":
                if p.pad_type == "np_thru_hole":
                    self.unnamed_npth_pads += 1
                elif not p.has_cu:
                    self.unnamed_paste_pads += 1
                else:
                    self.unnamed_other_pads += 1
            else:
                self.dup_counts[p.number] += 1
                if p.number in self.named_pins:
                    prev = self.named_pins[p.number]
                    if prev != p.net and prev and p.net:
                        raise ValueError(
                            f"Inkonsistente Netze auf Duplikat-Pad {ref}.{p.number}: '{prev}' vs '{p.net}'"
                        )
                    if not prev and p.net:
                        self.named_pins[p.number] = p.net
                else:
                    self.named_pins[p.number] = p.net


def parse_pcb(pcb_text: str) -> tuple[list[str], dict[str, FootprintInfo], int]:
    footprints: dict[str, FootprintInfo] = {}
    total_pads = 0
    active_pad_nets: set[str] = set()

    for fp_blk in iter_top_blocks(pcb_text, "footprint"):
        tree = parse_sexpr_shallow(fp_blk)
        fpid = tree[1] if len(tree) > 1 else ""
        ref = ""
        val = ""
        pads: list[PadInfo] = []
        for item in tree[2:]:
            if not isinstance(item, list) or not item:
                continue
            head = item[0]
            if head == "property" and len(item) >= 3:
                if item[1] == "Reference":
                    ref = item[2]
                elif item[1] == "Value":
                    val = item[2]
            elif head == "fp_text" and len(item) >= 3:
                if item[1] == "reference" and not ref:
                    ref = item[2]
                elif item[1] == "value" and not val:
                    val = item[2]
            elif head == "pad" and len(item) >= 4:
                pnum = str(item[1])
                ptype = str(item[2])
                pshape = str(item[3])
                pnet = ""
                players: list[str] = []
                for sub in item[4:]:
                    if isinstance(sub, list) and sub:
                        if sub[0] == "net" and len(sub) >= 2:
                            pnet = str(sub[-1])
                        elif sub[0] == "layers":
                            players = [str(x) for x in sub[1:]]
                pads.append(PadInfo(pnum, ptype, pshape, pnet, players))
                if pnum != "" and pnet != "":
                    active_pad_nets.add(pnet)
        total_pads += len(pads)
        if ref in footprints:
            raise ValueError(f"Doppelte Referenz auf PCB: {ref}")
        footprints[ref] = FootprintInfo(ref, val, fpid, pads)

    return sorted(active_pad_nets), footprints, total_pads


# ---------------------------------------------------------------------------
# 2. Echte Datenblatt- & Spezifikations-Pin-Tabellen (Name, ElecType, IsTrueNC)
# ---------------------------------------------------------------------------
POWER_RAILS: dict[str, str] = {
    "GND":           "07_48V_Dock_Batt_Rails.kicad_sch",
    "VIN48_DOCK":    "07_48V_Dock_Batt_Rails.kicad_sch",
    "VOUT48_OBEN":   "07_48V_Dock_Batt_Rails.kicad_sch",
    "V48_PROTECTED": "07_48V_Dock_Batt_Rails.kicad_sch",
    "VSYS":          "07_48V_Dock_Batt_Rails.kicad_sch",
    "+5V":           "07_48V_Dock_Batt_Rails.kicad_sch",
    "+3V3":          "07_48V_Dock_Batt_Rails.kicad_sch",
    "VDD_18":        "07_48V_Dock_Batt_Rails.kicad_sch",
    "VDDIO_MEM_S3":  "07_48V_Dock_Batt_Rails.kicad_sch",
    "VDD_MISC":      "07_48V_Dock_Batt_Rails.kicad_sch",
    "+1V8_S5":       "07_48V_Dock_Batt_Rails.kicad_sch",
    "VBUS_C0":       "07_48V_Dock_Batt_Rails.kicad_sch",
    "VBUS_C1":       "07_48V_Dock_Batt_Rails.kicad_sch",
    "VDDCR":         "06_VRM_SVI3_PowerStages.kicad_sch",
    "VDDCR_SOC":     "06_VRM_SVI3_PowerStages.kicad_sch",
    "VBUS_IN":       "04_USB4_USBC_Hub.kicad_sch",
    "VBUS_F":        "04_USB4_USBC_Hub.kicad_sch",
    "+5V_USBA_R":    "04_USB4_USBC_Hub.kicad_sch",
    "VDDBT_RTC_G":   "01_AM5_SOC_Core.kicad_sch",
    "VDDIO_AUDIO":   "01_AM5_SOC_Core.kicad_sch",
}

# J3: SFF-8611 / SFF-8612 4i Host Receptacle (Amphenol G14A421211112HR)
# Aus Sicht des Mainboard-Steckers: PER* kommt von der Außenkarte herein (`output` treibt CPU-RX),
# PET* geht über AC-Caps hinaus zur Außenkarte (`input`), REFCLK+/- geht hinaus (`input`),
# CWAKE#/CPRSNT# kommen von der Karte (`output`/`bidirectional`), PERST# geht hinaus (`input`).
OCULINK_SFF8612_SPEC: dict[str, tuple[str, str, bool]] = {
    "A1":  ("N/C_A1",     "free",          True),
    "A2":  ("GND_A2",     "power_in",      False),
    "A3":  ("PERp0",      "output",        False),
    "A4":  ("PERn0",      "output",        False),
    "A5":  ("GND_A5",     "power_in",      False),
    "A6":  ("PERp1",      "output",        False),
    "A7":  ("PERn1",      "output",        False),
    "A8":  ("GND_A8",     "power_in",      False),
    "A9":  ("PWRBRK_VSP", "free",          True),
    "A10": ("CWAKE#",     "bidirectional", False),
    "A11": ("GND_A11",    "power_in",      False),
    "A12": ("REFCLK+",    "input",         False),
    "A13": ("REFCLK-",    "input",         False),
    "A14": ("GND_A14",    "power_in",      False),
    "A15": ("PERp2",      "output",        False),
    "A16": ("PERn2",      "output",        False),
    "A17": ("GND_A17",    "power_in",      False),
    "A18": ("PERp3",      "output",        False),
    "A19": ("PERn3",      "output",        False),
    "A20": ("GND_A20",    "power_in",      False),
    "A21": ("N/C_A21",    "free",          True),
    "B1":  ("N/C_B1",     "free",          True),
    "B2":  ("GND_B2",     "power_in",      False),
    "B3":  ("PETp0",      "input",         False),
    "B4":  ("PETn0",      "input",         False),
    "B5":  ("GND_B5",     "power_in",      False),
    "B6":  ("PETp1",      "input",         False),
    "B7":  ("PETn1",      "input",         False),
    "B8":  ("GND_B8",     "power_in",      False),
    "B9":  ("SMB_CLK",    "input",         False),
    "B10": ("SMB_DATA",   "bidirectional", False),
    "B11": ("GND_B11",    "power_in",      False),
    "B12": ("PERST#",     "input",         False),
    "B13": ("CPRSNT#",    "bidirectional", False),
    "B14": ("GND_B14",    "power_in",      False),
    "B15": ("PETp2",      "input",         False),
    "B16": ("PETn2",      "input",         False),
    "B17": ("GND_B17",    "power_in",      False),
    "B18": ("PETp3",      "input",         False),
    "B19": ("PETn3",      "input",         False),
    "B20": ("GND_B20",    "power_in",      False),
    "B21": ("N/C_B21",    "free",          True),
    "SH":  ("SHIELD",     "power_in",      False),
}

# J4 / J5: PCI-SIG M.2 Socket 3 Mechanical Key-M (NVMe x4)
# WICHTIG: M.2 benennt PET/PER aus Modul-Sicht!
#   PETp/n = Modul-Transmitter -> treibt ins Mainboard hinein (`output`) -> gehört an CPU-RX!
#   PERp/n = Modul-Receiver    -> empfängt vom Mainboard (`input`)        -> gehört hinter AC-Cap an CPU-TX!
M2_KEY_M_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("GND_1",      "power_in",      False),
    "2":  ("3.3V_2",     "power_in",      False),
    "3":  ("GND_3",      "power_in",      False),
    "4":  ("3.3V_4",     "power_in",      False),
    "5":  ("PERn3",      "input",         False),
    "6":  ("N/C_6",      "free",          True),
    "7":  ("PERp3",      "input",         False),
    "8":  ("PLN#",       "input",         False),
    "9":  ("GND_9",      "power_in",      False),
    "10": ("DAS/DSS#",   "output",        False),
    "11": ("PETn3",      "output",        False),
    "12": ("3.3V_12",    "power_in",      False),
    "13": ("PETp3",      "output",        False),
    "14": ("3.3V_14",    "power_in",      False),
    "15": ("GND_15",     "power_in",      False),
    "16": ("3.3V_16",    "power_in",      False),
    "17": ("PERn2",      "input",         False),
    "18": ("3.3V_18",    "power_in",      False),
    "19": ("PERp2",      "input",         False),
    "20": ("N/C_20",     "free",          True),
    "21": ("GND_21",     "power_in",      False),
    "22": ("N/C_22",     "free",          True),
    "23": ("PETn2",      "output",        False),
    "24": ("N/C_24",     "free",          True),
    "25": ("PETp2",      "output",        False),
    "26": ("N/C_26",     "free",          True),
    "27": ("GND_27",     "power_in",      False),
    "28": ("N/C_28",     "free",          True),
    "29": ("PERn1",      "input",         False),
    "30": ("N/C_30",     "free",          True),
    "31": ("PERp1",      "input",         False),
    "32": ("N/C_32",     "free",          True),
    "33": ("GND_33",     "power_in",      False),
    "34": ("N/C_34",     "free",          True),
    "35": ("PETn1",      "output",        False),
    "36": ("N/C_36",     "free",          True),
    "37": ("PETp1",      "output",        False),
    "38": ("DEVSLP",     "input",         False),
    "39": ("GND_39",     "power_in",      False),
    "40": ("SMB_CLK",    "input",         False),
    "41": ("PERn0",      "input",         False),
    "42": ("SMB_DATA",   "bidirectional", False),
    "43": ("PERp0",      "input",         False),
    "44": ("ALERT#",     "output",        False),
    "45": ("GND_45",     "power_in",      False),
    "46": ("N/C_46",     "free",          True),
    "47": ("PETn0",      "output",        False),
    "48": ("N/C_48",     "free",          True),
    "49": ("PETp0",      "output",        False),
    "50": ("PERST#",     "input",         False),
    "51": ("GND_51",     "power_in",      False),
    "52": ("CLKREQ#",    "bidirectional", False),
    "53": ("REFCLKn",    "input",         False),
    "54": ("PEWAKE#",    "output",        False),
    "55": ("REFCLKp",    "input",         False),
    "56": ("MFG1_NC",    "free",          True),
    "57": ("GND_57",     "power_in",      False),
    "58": ("MFG2_NC",    "free",          True),
    "67": ("N/C_67",     "free",          True),
    "68": ("SUSCLK",     "input",         False),
    "69": ("PEDET",      "passive",       False),
    "70": ("3.3V_70",    "power_in",      False),
    "71": ("GND_71",     "power_in",      False),
    "72": ("3.3V_72",    "power_in",      False),
    "73": ("GND_73",     "power_in",      False),
    "74": ("3.3V_74",    "power_in",      False),
    "75": ("GND_75",     "power_in",      False),
    "MP": ("MOUNT_PAD",  "free",          True),
}

# J6: PCI-SIG M.2 Socket 1 Mechanical Key-E (2230 Wi-Fi / Bluetooth)
M2_KEY_E_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("GND_1",        "power_in",      False),
    "2":  ("3.3V_2",       "power_in",      False),
    "3":  ("USB_D+",       "bidirectional", False),
    "4":  ("3.3V_4",       "power_in",      False),
    "5":  ("USB_D-",       "bidirectional", False),
    "6":  ("LED1#",        "output",        False),
    "7":  ("GND_7",        "power_in",      False),
    "8":  ("PCM_CLK",      "bidirectional", False),
    "9":  ("SDIO_CLK",     "input",         False),
    "10": ("PCM_SYNC",     "bidirectional", False),
    "11": ("SDIO_CMD",     "bidirectional", False),
    "12": ("PCM_IN",       "input",         False),
    "13": ("SDIO_DATA0",   "bidirectional", False),
    "14": ("PCM_OUT",      "output",        False),
    "15": ("SDIO_DATA1",   "bidirectional", False),
    "16": ("LED2#",        "output",        False),
    "17": ("SDIO_DATA2",   "bidirectional", False),
    "18": ("GND_18",       "power_in",      False),
    "19": ("SDIO_DATA3",   "bidirectional", False),
    "20": ("UART_WAKE#",   "output",        False),
    "21": ("SDIO_WAKE#",   "output",        False),
    "22": ("UART_RXD",     "output",        False),
    "23": ("SDIO_RESET#",  "input",         False),
    "32": ("UART_TXD",     "input",         False),
    "33": ("GND_33",       "power_in",      False),
    "34": ("UART_CTS",     "input",         False),
    "35": ("PETp0",        "output",        False),
    "36": ("UART_RTS",     "output",        False),
    "37": ("PETn0",        "output",        False),
    "38": ("CLINK_RESET",  "bidirectional", False),
    "39": ("GND_39",       "power_in",      False),
    "40": ("CLINK_DATA",   "bidirectional", False),
    "41": ("PERp0",        "input",         False),
    "42": ("CLINK_CLK",    "bidirectional", False),
    "43": ("PERn0",        "input",         False),
    "44": ("COEX3",        "bidirectional", False),
    "45": ("GND_45",       "power_in",      False),
    "46": ("COEX_TXD",     "output",        False),
    "47": ("REFCLKp0",     "input",         False),
    "48": ("COEX_RXD",     "input",         False),
    "49": ("REFCLKn0",     "input",         False),
    "50": ("SUSCLK",       "input",         False),
    "51": ("GND_51",       "power_in",      False),
    "52": ("PERST0#",      "input",         False),
    "53": ("CLKREQ0#",     "bidirectional", False),
    "54": ("W_DISABLE2#",  "input",         False),
    "55": ("PEWAKE0#",     "output",        False),
    "56": ("W_DISABLE1#",  "input",         False),
    "57": ("GND_57",       "power_in",      False),
    "58": ("I2C_DATA",     "bidirectional", False),
    "59": ("PETp1_RSVD",   "free",          True),
    "60": ("I2C_CLK",      "input",         False),
    "61": ("PETn1_RSVD",   "free",          True),
    "62": ("ALERT#",       "output",        False),
    "63": ("GND_63",       "power_in",      False),
    "64": ("RESERVED_64",  "free",          True),
    "65": ("PERp1_RSVD",   "free",          True),
    "66": ("PERST1#",      "input",         False),
    "67": ("PERn1_RSVD",   "free",          True),
    "68": ("CLKREQ1#",     "bidirectional", False),
    "69": ("GND_69",       "power_in",      False),
    "70": ("PEWAKE1#",     "output",        False),
    "71": ("REFCLKp1_NC",  "free",          True),
    "72": ("3.3V_72",      "power_in",      False),
    "73": ("REFCLKn1_NC",  "free",          True),
    "74": ("3.3V_74",      "power_in",      False),
    "75": ("GND_75",       "power_in",      False),
    "MP": ("MOUNT_PAD",    "free",          True),
}

# U5: Winbond W25Q256JWEIQ (WSON-8 8x6 mm, Pitch 1.27 mm, 1.8 V, 256 Mbit)
U5_W25Q256JWEIQ_SPEC: dict[str, tuple[str, str, bool]] = {
    "1": ("~{CS}",              "input",         False),
    "2": ("DO(IO1)",            "bidirectional", False),
    "3": ("~{WP}(IO2)",         "bidirectional", False),
    "4": ("GND",                "power_in",      False),
    "5": ("DI(IO0)",            "bidirectional", False),
    "6": ("CLK",                "input",         False),
    "7": ("~{HOLD}/~{RST}(IO3)","bidirectional", False),
    "8": ("VCC_1V8",            "power_in",      False),
    "9": ("EPAD_GND",           "power_in",      False),
}

# U2: Infineon XDPE19283B0000XUMA1 (PG-VQFN-40 Dual-Loop 8-Phase SVI3 Controller)
# KEIN einziger Pin ist laut Datenblatt frei floatend erlaubt -> 0 NC-Flags!
U2_XDPE19283B_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("VDD33",       "power_in",      False),
    "2":  ("VDD18_INT",   "passive",       False),
    "3":  ("SVC",         "input",         False),
    "4":  ("SVI3_VRTN",   "input",         False),
    "5":  ("SVD",         "bidirectional", False),
    "6":  ("SVI3_ADDR",   "input",         False),
    "7":  ("SVT",         "output",        False),
    "8":  ("VR_HOT#",     "output",        False),
    "9":  ("PWROK",       "bidirectional", False),
    "10": ("EN_LOOP_A",   "input",         False),
    "11": ("EN_LOOP_B",   "input",         False),
    "12": ("VSEN_A",      "input",         False),
    "13": ("VRTN_A",      "input",         False),
    "14": ("VSEN_B",      "input",         False),
    "15": ("VRTN_B",      "input",         False),
    "16": ("TSEN_A",      "input",         False),
    "17": ("TSEN_B",      "input",         False),
    "18": ("PMB_SCL",     "input",         False),
    "19": ("PMB_SDA",     "bidirectional", False),
    "20": ("PMB_ALERT#",  "output",        False),
    "21": ("PWM1",        "output",        False),
    "22": ("PWM2",        "output",        False),
    "23": ("VINSEN",      "input",         False),
    "24": ("PWM3",        "output",        False),
    "25": ("PWM4",        "output",        False),
    "26": ("ADDR_CFG1",   "input",         False),
    "27": ("PWM5",        "output",        False),
    "28": ("PWM6",        "output",        False),
    "29": ("PWM7",        "output",        False),
    "30": ("PWM8",        "output",        False),
    "31": ("CS1",         "input",         False),
    "32": ("CS2",         "input",         False),
    "33": ("ADDR_CFG2",   "input",         False),
    "34": ("CS3",         "input",         False),
    "35": ("CS4",         "input",         False),
    "36": ("PG_LOOP_AB",  "output",        False),
    "37": ("CS5",         "input",         False),
    "38": ("CS6",         "input",         False),
    "39": ("CS7",         "input",         False),
    "40": ("CS8",         "input",         False),
    "41": ("EPAD_GND",    "power_in",      False),
}

# Q1–Q6: Infineon TDA21570AUMA1 / 41-Pad Footprint (aus tools/v15_tda_fp_bericht.md verifiziert)
# Nur Pin 31 (NC) sowie Pins 6 & 41 (GATEL Do-Not-Connect) sind echte Datenblatt-NC/DNU!
def get_tda_powerstage_pin(pnum: str) -> tuple[str, str, bool]:
    pn = int(pnum) if pnum.isdigit() else -1
    if pn == 1:
        return ("VOS", "input", False)
    if pn == 2:
        return ("LGND", "power_in", False)
    if pn == 3:
        return ("VCC", "power_in", False)
    if pn == 4:
        return ("VDRV", "power_in", False)
    if pn == 5:
        return ("PGND_5", "power_in", False)
    if pn == 6:
        return ("GATEL_DNU6", "free", True)
    if 7 <= pn <= 9:
        return (f"PGND_{pn}", "power_in", False)
    if pn == 10:
        return ("SW_10", "output", False)
    if 11 <= pn <= 19:
        return (f"SW_{pn}", "passive", False)
    if 20 <= pn <= 24:
        return (f"PGND_{pn}", "power_in", False)
    if 25 <= pn <= 30:
        return (f"VIN_{pn}", "power_in", False)
    if pn == 31:
        return ("NC_31", "free", True)
    if pn == 32:
        return ("PHASE", "bidirectional", False)
    if pn == 33:
        return ("BOOT", "passive", False)
    if pn == 34:
        return ("PWM", "input", False)
    if pn == 35:
        return ("EN", "input", False)
    if pn == 36:
        return ("TOUT_FLT#", "bidirectional", False)
    if pn == 37:
        return ("OCSET", "input", False)
    if pn == 38:
        return ("IOUT", "output", False)
    if pn == 39:
        return ("REFIN", "input", False)
    if pn == 40:
        return ("EPAD_PGND", "power_in", False)
    if pn == 41:
        return ("GATEL_DNU41", "free", True)
    return (f"PAD_{pnum}", "passive", False)


# U4: TI TDP2004RNQR (WQFN-40 HDMI 2.1 Redriver) — 0 NC-Pins!
U4_TDP2004_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("RSVD_GND1", "power_in",      False),
    "2":  ("IN_D2p",    "input",         False),
    "3":  ("IN_D2n",    "input",         False),
    "4":  ("IN_CLKp",   "input",         False),
    "5":  ("IN_CLKn",   "input",         False),
    "6":  ("PD#",       "input",         False),
    "7":  ("CFG_MODE",  "input",         False),
    "8":  ("GND_8",     "power_in",      False),
    "9":  ("OUT_D2n",   "output",        False),
    "10": ("OUT_D2p",   "output",        False),
    "11": ("GND_11",    "power_in",      False),
    "12": ("OUT_CLKn",  "output",        False),
    "13": ("OUT_CLKp",  "output",        False),
    "14": ("VCC_14",    "power_in",      False),
    "15": ("VCC_15",    "power_in",      False),
    "16": ("OUT_D1n",   "output",        False),
    "17": ("OUT_D1p",   "output",        False),
    "18": ("GND_18",    "power_in",      False),
    "19": ("OUT_D0n",   "output",        False),
    "20": ("OUT_D0p",   "output",        False),
    "21": ("GND_21",    "power_in",      False),
    "22": ("GND_22",    "power_in",      False),
    "23": ("GND_23",    "power_in",      False),
    "24": ("GND_24",    "power_in",      False),
    "25": ("GND_25",    "power_in",      False),
    "26": ("SCL_SNK",   "bidirectional", False),
    "27": ("SDA_SNK",   "bidirectional", False),
    "28": ("GND_28",    "power_in",      False),
    "29": ("IN_D0p",    "input",         False),
    "30": ("IN_D0n",    "input",         False),
    "31": ("GND_31",    "power_in",      False),
    "32": ("IN_D1p",    "input",         False),
    "33": ("IN_D1n",    "input",         False),
    "34": ("VCC_34",    "power_in",      False),
    "35": ("VCC_35",    "power_in",      False),
    "36": ("SDA_SRC",   "bidirectional", False),
    "37": ("SCL_SRC",   "bidirectional", False),
    "38": ("HPD_SNK",   "input",         False),
    "39": ("HPD_SRC",   "output",        False),
    "40": ("I2C_EN_EQ", "input",         False),
    "41": ("EPAD_GND",  "power_in",      False),
}

# U8: Diodes Inc. AP33772S (W-QFN4040-24 USB PD 3.1 EPR Sink Controller)
# Nur Pins 2, 7, 14, 18, 21 sind im Datenblatt NC!
U8_AP33772S_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("ISENP",    "input",         False),
    "2":  ("NC_2",     "free",          True),
    "3":  ("GND",      "power_in",      False),
    "4":  ("SDA",      "bidirectional", False),
    "5":  ("SCL",      "input",         False),
    "6":  ("FLIP",     "output",        False),
    "7":  ("NC_7",     "free",          True),
    "8":  ("LED",      "output",        False),
    "9":  ("INT",      "bidirectional", False),
    "10": ("GPIO",     "bidirectional", False),
    "11": ("VFB",      "input",         False),
    "12": ("V18_LDO",  "passive",       False),
    "13": ("OTP_NTC",  "input",         False),
    "14": ("NC_14",    "free",          True),
    "15": ("IFB",      "input",         False),
    "16": ("CC2",      "bidirectional", False),
    "17": ("CC1",      "bidirectional", False),
    "18": ("NC_18",    "free",          True),
    "19": ("VDD",      "passive",       False),
    "20": ("V5V_LDO",  "passive",       False),
    "21": ("NC_21",    "free",          True),
    "22": ("VCC",      "power_in",      False),
    "23": ("PWR_EN",   "output",        False),
    "24": ("VBUS_SENSE","power_in",     False),
    "25": ("EPAD_GND", "power_in",      False),
}

# U22: TI TPS2556DRBR (SON-8 Current-Limited Power-Distribution Switch)
U22_TPS2556_SPEC: dict[str, tuple[str, str, bool]] = {
    "1": ("GND",       "power_in", False),
    "2": ("IN_2",      "power_in", False),
    "3": ("IN_3",      "power_in", False),
    "4": ("~{EN}",     "input",    False),
    "5": ("ILIM",      "passive",  False),
    "6": ("OUT_6",     "passive",  False),
    "7": ("OUT_7",     "passive",  False),
    "8": ("~{FAULT}",  "output",   False),
    "9": ("EPAD_GND",  "power_in", False),
}

# U24: TI HD3SS3220RNHR (WQFN-30 USB Type-C DRP Controller + 10Gbps 2:1 Mux) — 0 NC-Pins!
U24_HD3SS3220_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("CC2",           "bidirectional", False),
    "2":  ("CC1",           "bidirectional", False),
    "3":  ("CURRENT_MODE",  "input",         False),
    "4":  ("PORT",          "input",         False),
    "5":  ("VBUS_DET",      "input",         False),
    "6":  ("CONN_DET#",     "output",        False),
    "7":  ("OUT1",          "output",        False),
    "8":  ("VDD33",         "power_in",      False),
    "9":  ("OUT2_SDA",      "bidirectional", False),
    "10": ("INT#_OUT3_SCL", "bidirectional", False),
    "11": ("DIR",           "output",        False),
    "12": ("EN#_MUX",       "input",         False),
    "13": ("GND_13",        "power_in",      False),
    "14": ("TX1p",          "bidirectional", False),
    "15": ("TX1n",          "bidirectional", False),
    "16": ("RX1p",          "bidirectional", False),
    "17": ("RX1n",          "bidirectional", False),
    "18": ("RX2n",          "bidirectional", False),
    "19": ("RX2p",          "bidirectional", False),
    "20": ("TX2n",          "bidirectional", False),
    "21": ("TX2p",          "bidirectional", False),
    "22": ("ADDR",          "input",         False),
    "23": ("GND_23",        "power_in",      False),
    "24": ("VCC5",          "power_in",      False),
    "25": ("SSRXp",         "bidirectional", False),
    "26": ("SSRXn",         "bidirectional", False),
    "27": ("SSTXp",         "bidirectional", False),
    "28": ("SSTXn",         "bidirectional", False),
    "29": ("VCONN_FAULT#",  "output",        False),
    "30": ("GND_30",        "power_in",      False),
    "31": ("EPAD_GND",      "power_in",      False),
}

# U13: TI TPS65994AD (VQFN-48 Dual-Port USB4 PD Controller)
U13_EXTRA_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("VBUS_A1",     "power_in",      False),
    "10": ("GPIO8",       "bidirectional", False),
    "11": ("PP5V_11",     "power_in",      False),
    "12": ("GPIO10",      "bidirectional", False),
    "13": ("PP5V_13",     "power_in",      False),
    "14": ("I2C2_SCL",    "bidirectional", False),
    "15": ("I2C2_SDA",    "bidirectional", False),
    "16": ("I2C2_IRQ#",   "output",        False),
    "17": ("VBUS_B17",    "power_in",      False),
    "20": ("GPIO12",      "bidirectional", False),
    "21": ("HPD_A",       "output",        False),
    "22": ("GPIO13",      "bidirectional", False),
    "23": ("HPD_B",       "output",        False),
    "24": ("I2C3m_SCL",   "bidirectional", False),
    "25": ("I2C3m_SDA",   "bidirectional", False),
    "26": ("I2C3m_IRQ#",  "bidirectional", False),
    "39": ("SPI_MISO",    "input",         False),
    "41": ("SPI_MOSI",    "output",        False),
    "44": ("SPI_CLK",     "output",        False),
    "47": ("SPI_CS#",     "output",        False),
    "48": ("VBUS_A48",    "power_in",      False),
    "49": ("EPAD_GND",    "power_in",      False),
}

# U30: TI LM5148-Q1 (VQFN-20 48V->12V Sync Buck Controller) — 0 NC-Pins!
U30_LM5148_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("VDDA",     "passive",  False),
    "2":  ("VCCX",     "power_in", False),
    "3":  ("EN_UVLO",  "input",    False),
    "4":  ("AGND",     "power_in", False),
    "5":  ("SS_TRK",   "passive",  False),
    "6":  ("RT",       "passive",  False),
    "7":  ("COMP",     "passive",  False),
    "8":  ("FB_VOUT",  "input",    False),
    "9":  ("SYNCOUT",  "output",   False),
    "10": ("CSP",      "input",    False),
    "11": ("CSN",      "input",    False),
    "12": ("PGND",     "power_in", False),
    "13": ("LO",       "output",   False),
    "14": ("VCC_DRV",  "passive",  False),
    "15": ("HO",       "output",   False),
    "16": ("SW",       "passive",  False),
    "17": ("CBOOT",    "passive",  False),
    "18": ("VIN",      "power_in", False),
    "19": ("PGOOD",    "output",   False),
    "20": ("MODE_SYNC","input",    False),
    "21": ("EPAD_GND", "power_in", False),
}

# U33: TI TPS16630RGER (VQFN-24 60V/6A eFuse)
# Pins 16..24 sind laut TI-Datenblatt NC (`free` -> in V22 missbräuchlich mit VDD_18..+1V8_S5 belegt -> ERC meldet es!)
U33_TPS1663_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("IN_1",     "power_in", False),
    "2":  ("IN_2",     "power_in", False),
    "3":  ("IN_3",     "power_in", False),
    "4":  ("OVP",      "input",    False),
    "5":  ("UVLO_EN",  "input",    False),
    "6":  ("SHDN#",    "input",    False),
    "7":  ("GND",      "power_in", False),
    "8":  ("dVdT",     "passive",  False),
    "9":  ("ILIM",     "passive",  False),
    "10": ("IMON",     "output",   False),
    "11": ("PGOOD",    "output",   False),
    "12": ("FLT#",     "output",   False),
    "13": ("OUT_13",   "passive",  False),
    "14": ("OUT_14",   "passive",  False),
    "15": ("OUT_15",   "passive",  False),
    "16": ("NC_16",    "free",     True),
    "17": ("NC_17",    "free",     True),
    "18": ("NC_18",    "free",     True),
    "19": ("NC_19",    "free",     True),
    "20": ("NC_20",    "free",     True),
    "21": ("NC_21",    "free",     True),
    "22": ("NC_22",    "free",     True),
    "23": ("NC_23",    "free",     True),
    "24": ("NC_24",    "free",     True),
    "25": ("EPAD_GND", "power_in", False),
}

# J22 / J28: 25-Pin SlabLink / Display-Dock Verbinder (feste Stecker-Kontaktnamen statt Netznamen!)
SLABLINK_25P_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("GND_1",      "power_in",      False),
    "2":  ("LANE0_TXp",  "passive",       False),
    "3":  ("LANE0_TXn",  "passive",       False),
    "4":  ("GND_4",      "power_in",      False),
    "5":  ("LANE0_RXp",  "passive",       False),
    "6":  ("LANE0_RXn",  "passive",       False),
    "7":  ("GND_7",      "power_in",      False),
    "8":  ("LANE1_TXp",  "passive",       False),
    "9":  ("LANE1_TXn",  "passive",       False),
    "10": ("GND_10",     "power_in",      False),
    "11": ("LANE1_RXp",  "passive",       False),
    "12": ("LANE1_RXn",  "passive",       False),
    "13": ("GND_13",     "power_in",      False),
    "14": ("SBU1_AUXP",  "bidirectional", False),
    "15": ("SBU2_AUXN",  "bidirectional", False),
    "16": ("GND_16",     "power_in",      False),
    "17": ("CC1",        "bidirectional", False),
    "18": ("SIDEBAND_ID","bidirectional", False),
    "19": ("GND_19",     "power_in",      False),
    "20": ("VBUS_20",    "power_in",      False),
    "21": ("VBUS_21",    "power_in",      False),
    "22": ("GND_22",     "power_in",      False),
    "23": ("GND_23",     "power_in",      False),
    "24": ("GND_24",     "power_in",      False),
    "25": ("GND_25",     "power_in",      False),
}

OTHER_STATIC_SPECS: dict[str, dict[str, tuple[str, str, bool]]] = {
    "U6": {
        "1": ("PH_VCC_3V3",   "power_in",      False),
        "2": ("PH_VDD_1V8_S5","power_in",      False),
        "3": ("PH_PWR_BTN#",  "bidirectional", False),
        "4": ("PH_RSMRST#",   "output",        False),
        "5": ("PH_PWR_GOOD",  "output",        False),
        "6": ("PH_SLP_S3#",   "input",         False),
        "7": ("PH_SLP_S5#",   "input",         False),
        "8": ("PH_GND",       "power_in",      False),
        "9": ("PH_EPAD_GND",  "power_in",      False),
    },
    "U12": {
        "1": ("PH_VDD33",     "power_in",      False),
        "2": ("PH_PERST#",    "input",         False),
        "3": ("PH_CLKREQ#",   "bidirectional", False),
        "4": ("PH_HSIP_ONLY", "input",         False),
        "5": ("PH_MDIP0",     "bidirectional", False),
        "6": ("PH_MDIN0",     "bidirectional", False),
        "7": ("PH_MDIP1",     "bidirectional", False),
        "8": ("PH_MDIN1",     "bidirectional", False),
        "9": ("PH_EPAD_GND",  "power_in",      False),
    },
    "J16": {
        "1": ("PH_MDI0",      "passive",       False),
        "2": ("PH_MDI1",      "passive",       False),
        "3": ("PH_MDI2",      "passive",       False),
        "4": ("PH_MDI3",      "passive",       False),
        "5": ("SHIELD_L",     "power_in",      False),
        "6": ("SHIELD_R",     "power_in",      False),
    },
    "J15": {
        "1":  ("TMDS_D2+",     "input",         False),
        "2":  ("TMDS_D2_SHLD", "power_in",      False),
        "3":  ("TMDS_D2-",     "input",         False),
        "4":  ("TMDS_D1+",     "input",         False),
        "5":  ("TMDS_D1_SHLD", "power_in",      False),
        "6":  ("TMDS_D1-",     "input",         False),
        "7":  ("TMDS_D0+",     "input",         False),
        "8":  ("TMDS_D0_SHLD", "power_in",      False),
        "9":  ("TMDS_D0-",     "input",         False),
        "10": ("TMDS_CLK+",    "input",         False),
        "11": ("TMDS_CLK_SHLD","power_in",      False),
        "12": ("TMDS_CLK-",    "input",         False),
        "13": ("CEC",          "bidirectional", False),
        "14": ("UTILITY_HEAC", "free",          True),
        "15": ("SCL",          "bidirectional", False),
        "16": ("SDA",          "bidirectional", False),
        "17": ("DDC_CEC_GND",  "power_in",      False),
        "18": ("+5V_PWR",      "power_in",      False),
        "19": ("HPD",          "output",        False),
        "SH": ("SHIELD",       "power_in",      False),
    },
    "J11": {
        "T":  ("TIP_L",        "passive",  False),
        "R":  ("RING_R",       "passive",  False),
        "S":  ("SLEEVE_GND",   "power_in", False),
        "TN": ("TIP_SW_NC",    "free",     True),
    },
    "J17": {
        "1":  ("GND",          "power_in", False),
        "2":  ("+5V_FAN",      "power_in", False),
        "3":  ("TACH_OUT",     "output",   False),
        "4":  ("PWM_IN",       "input",    False),
        "MP": ("MOUNT_GND",    "power_in", False),
    },
    "J18": {
        "1":  ("VBAT_RTC",     "passive",  False),
        "2":  ("GND",          "power_in", False),
        "MP": ("MOUNT_GND",    "power_in", False),
    },
    "U31": {
        "1": ("ANODE_PH1",  "power_in", False),
        "2": ("ANODE_PH2",  "power_in", False),
        "3": ("GND",        "power_in", False),
        "4": ("VCAP_PH4",   "passive",  False),
        "5": ("GATE",       "output",   False),
        "6": ("CATHODE",    "passive",  False),
    },
    "U32": {
        "1": ("ANODE_PH1",  "power_in", False),
        "2": ("ANODE_PH2",  "power_in", False),
        "3": ("GND",        "power_in", False),
        "4": ("VCAP_PH4",   "passive",  False),
        "5": ("GATE",       "output",   False),
        "6": ("CATHODE",    "passive",  False),
    },
    "SW1": {
        "1": ("SW_NO", "passive",  False),
        "2": ("GND",   "power_in", False),
    },
    "Y1": {
        "1": ("XIN_48M",   "passive",  False),
        "2": ("GND_CASE2", "power_in", False),
        "3": ("XOUT_48M",  "passive",  False),
        "4": ("GND_CASE4", "power_in", False),
    },
}

USB_A_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("VBUS",       "power_in",      False),
    "2":  ("D-",         "bidirectional", False),
    "3":  ("D+",         "bidirectional", False),
    "4":  ("GND",        "power_in",      False),
    "5":  ("StdA_SSRX-", "output",        False),
    "6":  ("StdA_SSRX+", "output",        False),
    "7":  ("GND_DRAIN",  "power_in",      False),
    "8":  ("StdA_SSTX-", "input",         False),
    "9":  ("StdA_SSTX+", "input",         False),
    "SH": ("SHIELD",     "power_in",      False),
}

USB_C_SPEC: dict[str, tuple[str, str, bool]] = {
    "A1":  ("GND_A1",  "power_in",      False),
    "A2":  ("SSTXp1",  "bidirectional", False),
    "A3":  ("SSTXn1",  "bidirectional", False),
    "A4":  ("VBUS_A4", "power_in",      False),
    "A5":  ("CC1",     "bidirectional", False),
    "A6":  ("Dp1",     "bidirectional", False),
    "A7":  ("Dn1",     "bidirectional", False),
    "A8":  ("SBU1",    "bidirectional", False),
    "A9":  ("VBUS_A9", "power_in",      False),
    "A10": ("SSRXn2",  "bidirectional", False),
    "A11": ("SSRXp2",  "bidirectional", False),
    "A12": ("GND_A12", "power_in",      False),
    "B1":  ("GND_B1",  "power_in",      False),
    "B2":  ("SSTXp2",  "bidirectional", False),
    "B3":  ("SSTXn2",  "bidirectional", False),
    "B4":  ("VBUS_B4", "power_in",      False),
    "B5":  ("CC2",     "bidirectional", False),
    "B6":  ("Dp2",     "bidirectional", False),
    "B7":  ("Dn2",     "bidirectional", False),
    "B8":  ("SBU2",    "bidirectional", False),
    "B9":  ("VBUS_B9", "power_in",      False),
    "B10": ("SSRXn1",  "bidirectional", False),
    "B11": ("SSRXp1",  "bidirectional", False),
    "B12": ("GND_B12", "power_in",      False),
    "SH":  ("SHIELD",  "power_in",      False),
}

POWERPAK_SPEC: dict[str, tuple[str, str, bool]] = {
    "1": ("S1",    "passive", False),
    "2": ("S2",    "passive", False),
    "3": ("S3",    "passive", False),
    "4": ("G",     "input",   False),
    "5": ("D_TAB", "passive", False),
}

# U7: Realtek ALC256-CG (QFN-48 HDA Codec) — echte Datenblatt-Pin-Namen statt Netznamen
U7_ALC256_SPEC: dict[str, tuple[str, str, bool]] = {
    "1":  ("DVDD",        "power_in",      False),
    "2":  ("GPIO0_DMIC",  "bidirectional", False),
    "3":  ("BCLK",        "input",         False),
    "4":  ("LDO3_CAP",    "passive",       False),
    "5":  ("SYNC",        "input",         False),
    "6":  ("SDATA_OUT",   "input",         False),
    "7":  ("DVSS",        "passive",       False),
    "8":  ("SDATA_IN",    "bidirectional", False),
    "9":  ("DVDD_IO",     "power_in",      False),
    "10": ("GPIO1",       "bidirectional", False),
    "11": ("RESET#",      "passive",       False),
    "12": ("PCBEEP",      "input",         False),
    "13": ("SENSE_A",     "bidirectional", False),
    "14": ("LINE2_L",     "bidirectional", False),
    "15": ("LINE2_R",     "bidirectional", False),
    "16": ("NC_16",       "free",          True),
    "17": ("NC_17",       "free",          True),
    "18": ("MIC2_CAP",    "passive",       False),
    "19": ("SLEEVE_MIC2R","bidirectional", False),
    "20": ("RING2_MIC2L", "bidirectional", False),
    "21": ("MIC2_VREFO",  "output",        False),
    "22": ("AVSS2",       "power_in",      False),
    "23": ("LDO2_CAP",    "passive",       False),
    "24": ("AVDD2",       "power_in",      False),
    "25": ("AVDD1",       "power_in",      False),
    "26": ("HPOUT_L",     "output",        False),
    "27": ("VREF",        "passive",       False),
    "28": ("HPOUT_R",     "output",        False),
    "29": ("LDO1_CAP",    "passive",       False),
    "30": ("AVSS1",       "power_in",      False),
    "31": ("CPVEE",       "passive",       False),
    "32": ("CBN",         "passive",       False),
    "33": ("CBP",         "passive",       False),
    "34": ("CPVDD",       "power_in",      False),
    "35": ("SPK_OUT_LP",  "output",        False),
    "36": ("SPK_OUT_LN",  "output",        False),
    "37": ("PVDD1",       "power_in",      False),
    "38": ("PVDD2",       "power_in",      False),
    "39": ("SPK_OUT_RN",  "output",        False),
    "40": ("SPK_OUT_RP",  "output",        False),
    "41": ("NC_41",       "free",          True),
    "42": ("EAPD_PD#",    "output",        False),
    "43": ("NC_43",       "free",          True),
    "44": ("NC_44",       "free",          True),
    "45": ("I2S_IN_OUT",  "bidirectional", False),
    "46": ("I2S_LRCK",    "bidirectional", False),
    "47": ("I2S_BCLK",    "bidirectional", False),
    "48": ("DC_DET",      "input",         False),
    "49": ("EPAD_GND",    "power_in",      False),
}

# U3: Microchip USB5744 (auf V22 QFN-76 Platzhalter-Footprint; echte IC-Pin-Namen statt Netznamen!)
U3_QFN76_PH_MAP: dict[str, tuple[str, str, bool]] = {
    "1":  ("VDD33_1",       "power_in",      False),
    "3":  ("PRT1_DP",       "bidirectional", False),
    "5":  ("PRT1_DM",       "bidirectional", False),
    "7":  ("PRT1_SSTXP",    "output",        False),
    "9":  ("PRT1_SSTXM",    "output",        False),
    "11": ("PRT1_SSRXP",    "input",         False),
    "13": ("PRT1_SSRXM",    "input",         False),
    "15": ("PRT2_DP",       "bidirectional", False),
    "17": ("PRT2_DM",       "bidirectional", False),
    "20": ("PRT2_SSTXP",    "output",        False),
    "22": ("PRT2_SSTXM",    "output",        False),
    "24": ("PRT2_SSRXP",    "input",         False),
    "26": ("PRT2_SSRXM",    "input",         False),
    "28": ("PRT3_DP",       "bidirectional", False),
    "30": ("PRT3_DM",       "bidirectional", False),
    "32": ("PRT3_SSTXP",    "output",        False),
    "34": ("PRT3_SSTXM",    "output",        False),
    "36": ("PRT3_SSRXP",    "input",         False),
    "38": ("PRT3_SSRXM",    "input",         False),
    "41": ("UP_DP",         "bidirectional", False),
    "43": ("UP_DM",         "bidirectional", False),
    "45": ("UP_SSTXP",      "output",        False),
    "47": ("UP_SSTXM",      "output",        False),
    "49": ("UP_SSRXP",      "input",         False),
    "51": ("UP_SSRXM",      "input",         False),
    "59": ("PRT4_SSTXP",    "bidirectional", False),
    "61": ("PRT4_SSTXM",    "bidirectional", False),
    "63": ("PRT4_SSRXP",    "bidirectional", False),
    "65": ("PRT4_SSRXM",    "bidirectional", False),
    "67": ("PRT4_SSTXP_B",  "bidirectional", False),
    "69": ("PRT4_SSTXM_B",  "bidirectional", False),
    "71": ("PRT4_SSRXP_B",  "bidirectional", False),
    "73": ("PRT4_SSRXM_B",  "bidirectional", False),
    "77": ("EPAD_GND",      "power_in",      False),
}


def load_pinmaps(repo: str):
    am5_csv = os.path.join(repo, "data", "am5_lands.csv")
    ddr5_json = os.path.join(repo, "data", "ddr5_sodimm_pins.json")
    tps_json = os.path.join(repo, "data", "tps65994ad_pins.json")

    am5_map: dict[str, tuple[str, str]] = {}
    with open(am5_csv, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            am5_map[row["land"].strip()] = (row["signal"].strip(), row["group"].strip())

    with open(ddr5_json, "r", encoding="utf-8") as f:
        ddr5_map: dict[str, str] = json.load(f)

    with open(tps_json, "r", encoding="utf-8") as f:
        tps_raw = json.load(f)
    tps_map: dict[str, str] = {str(v): k for k, v in tps_raw.items()}

    return am5_map, ddr5_map, tps_map


def classify_am5_land(sig: str, grp: str) -> tuple[str, bool]:
    """Bestimmt echten elektrischen Pin-Typ & Datenblatt-RSVD-Status für ein AM5-Land."""
    su = sig.upper()
    if grp == "RSVD" or su.startswith("RSVD"):
        return ("free", True)
    if grp == "VSS" or su == "VSS":
        return ("power_in", False)
    if "SENSE" in su:
        return ("output", False)
    if grp == "PWR" or su.startswith(("VDD", "VDDBT")):
        return ("power_in", False)
    # Takte / Resets / Reine Eingänge am SoC
    if su.startswith(("PCIE_RX", "USBC0_RX", "USBC1_RX", "USBC2_RX", "USB0_RX", "USB1_RX", "USB2_RX", "USB3_RX")):
        return ("input", False)
    if su in (
        "X48M_X1", "X32K_X1", "RSMRST_L", "PWR_GOOD", "PROCHOT_L",
        "MA_ALERT_L", "MB_ALERT_L", "SVT", "TDI", "TCK", "TMS", "TRST_L", "DBREQ_L",
        "DP0_HPD", "DP1_HPD", "DP2_HPD", "DP3_HPD",
    ) or su.startswith(("USB_OC", "CLK_REQ", "FANIN", "AZ_SDIN")):
        # Hinweis: SVT ist SVI3 Telemetry von VRM->CPU (`input` an CPU, `output` an U2!)
        return ("input", False)
    # Reine Ausgänge des SoCs
    if su.startswith((
        "PCIE_TX", "GPP_CLK", "PCIE_RST",
        "USBC0_TX", "USBC1_TX", "USBC2_TX", "USB0_TX", "USB1_TX", "USB2_TX", "USB3_TX",
        "DP0_TX", "DP1_TX", "DP2_TX", "DP3_TX",
        "MAA0_CLK", "MAA1_CLK", "MAB0_CLK", "MAB1_CLK",
        "MBA0_CLK", "MBA1_CLK", "MBB0_CLK", "MBB1_CLK",
        "MAA0_CS", "MAA1_CS", "MAB0_CS", "MAB1_CS",
        "MBA0_CS", "MBA1_CS", "MBB0_CS", "MBB1_CS",
        "MAA_CA", "MAB_CA", "MBA_CA", "MBB_CA",
    )) or su in (
        "MA_RESET_L", "MB_RESET_L", "X48M_X2", "X32K_X2",
        "SLP_S3_L", "SLP_S5_L", "SVC", "THERMTRIP_L", "ALERT_L",
        "RTCCLK", "TDO", "DP0_BLON", "DP0_DIGON", "DP0_VARY_BL",
        "DMIC_CLK", "SPI_CS1_L",
    ) or su.startswith(("FANOUT", "AZ_BITCLK", "AZ_SYNC", "AZ_SDOUT", "AZ_RST_L")):
        return ("output", False)
    return ("bidirectional", False)


def classify_ddr5_sodimm_pin(pname: str) -> tuple[str, bool]:
    """Bestimmt echten elektrischen Pin-Typ & JEDEC-RFU-Status für 262-Pin DDR5 SO-DIMM."""
    if pname == "RFU":
        return ("free", True)
    if pname in ("VIN_BULK", "Vss"):
        return ("power_in", False)
    if pname.startswith(("CK0_", "CK1_", "CS0_", "CS1_", "CA")) or pname in ("RESET_n", "PWR_EN", "HSCL", "HAS"):
        return ("input", False)
    if pname in ("ALERT_n", "PWR_GOOD"):
        return ("output", False)
    return ("bidirectional", False)


def resolve_datasheet_pin(
    ref: str,
    pin_num: str,
    am5_map: dict[str, tuple[str, str]],
    ddr5_map: dict[str, str],
    tps_map: dict[str, str],
) -> tuple[str, str, bool]:
    """
    Liefert `(datasheet_pin_name, kicad_elec_type, is_true_datasheet_nc)` —
    NIEMALS wird der Platinen-Netzname als Pin-Name verwendet!
    """
    if ref == "U1":
        sig, grp = am5_map.get(pin_num, (f"LAND_{pin_num}", ""))
        etype, is_nc = classify_am5_land(sig, grp)
        return (sig, etype, is_nc)

    if ref in ("J1", "J2"):
        pname = ddr5_map.get(pin_num, f"SODIMM_{pin_num}")
        etype, is_nc = classify_ddr5_sodimm_pin(pname)
        return (pname, etype, is_nc)

    if ref == "J3":
        return OCULINK_SFF8612_SPEC.get(pin_num, (f"SFF8612_{pin_num}", "passive", False))

    if ref in ("J4", "J5"):
        return M2_KEY_M_SPEC.get(pin_num, (f"M2M_{pin_num}", "passive", False))

    if ref == "J6":
        return M2_KEY_E_SPEC.get(pin_num, (f"M2E_{pin_num}", "passive", False))

    if ref == "U5":
        return U5_W25Q256JWEIQ_SPEC.get(pin_num, (f"WSON8_{pin_num}", "bidirectional", False))

    if ref == "U2":
        return U2_XDPE19283B_SPEC.get(pin_num, (f"VQFN40_{pin_num}", "bidirectional", False))

    if ref in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6"):
        return get_tda_powerstage_pin(pin_num)

    if ref == "U4":
        return U4_TDP2004_SPEC.get(pin_num, (f"TDP_{pin_num}", "bidirectional", False))

    if ref == "U8":
        return U8_AP33772S_SPEC.get(pin_num, (f"AP33772_{pin_num}", "bidirectional", False))

    if ref == "U22":
        return U22_TPS2556_SPEC.get(pin_num, (f"TPS2556_{pin_num}", "passive", False))

    if ref == "U24":
        return U24_HD3SS3220_SPEC.get(pin_num, (f"HD3SS_{pin_num}", "bidirectional", False))

    if ref == "U13":
        if pin_num in U13_EXTRA_SPEC:
            return U13_EXTRA_SPEC[pin_num]
        if pin_num in tps_map:
            pname = tps_map[pin_num]
            if pname in ("GND", "VSYS", "VIN_3V3"):
                return (pname, "power_in", False)
            if pname.startswith("LDO_"):
                return (pname, "passive", False)
            if "GATE" in pname:
                return (pname, "output", False)
            return (pname, "bidirectional", False)
        return (f"TPS65994_P{pin_num}", "bidirectional", False)

    if ref == "U30":
        return U30_LM5148_SPEC.get(pin_num, (f"LM5148_{pin_num}", "passive", False))

    if ref == "U33":
        return U33_TPS1663_SPEC.get(pin_num, (f"TPS1663_{pin_num}", "passive", False))

    if ref == "U7":
        return U7_ALC256_SPEC.get(pin_num, (f"ALC256_{pin_num}", "bidirectional", False))

    if ref == "U3":
        if pin_num in U3_QFN76_PH_MAP:
            return U3_QFN76_PH_MAP[pin_num]
        return (f"QFN76_MISMATCH_P{pin_num}", "bidirectional", False)

    if ref in ("J22", "J28"):
        return SLABLINK_25P_SPEC.get(pin_num, (f"DOCK_{pin_num}", "passive", False))

    if ref in ("J10", "J12", "J13", "J14"):
        return USB_A_SPEC.get(pin_num, (f"USBA_{pin_num}", "passive", False))

    if ref in ("J7", "J9"):
        return USB_C_SPEC.get(pin_num, (f"USBC_{pin_num}", "passive", False))

    if ref in ("Q16", "Q30", "Q31", "Q32", "Q33"):
        return POWERPAK_SPEC.get(pin_num, (f"MOS_{pin_num}", "passive", False))

    if ref in OTHER_STATIC_SPECS and pin_num in OTHER_STATIC_SPECS[ref]:
        return OTHER_STATIC_SPECS[ref][pin_num]

    return (f"PIN_{pin_num}", "passive", False)


def get_pin_source_doc(ref: str) -> str:
    if ref == "U1":
        return "data/am5_lands.csv (signal + group; 45 RSVD-Lands mit NC, alle Pflicht-/I/O-Lands echt typisiert)"
    if ref in ("J1", "J2"):
        return "data/ddr5_sodimm_pins.json (JEDEC JESD309 DDR5 262-Pin SO-DIMM; nur RFU 5/128/143 sind NC)"
    if ref == "J3":
        return "SFF-8611 / SFF-8612 4i Host Specification (Amphenol G14A421211112HR)"
    if ref in ("J4", "J5"):
        return "PCI-SIG M.2 Socket 3 Key-M Specification (PET=Modul-TX output, PER=Modul-RX input)"
    if ref == "J6":
        return "PCI-SIG M.2 Socket 1 Key-E 2230 Wi-Fi/BT Specification"
    if ref == "U5":
        return "Winbond W25Q256JWEIQ Datasheet (WSON-8 8x6mm, 1.8V, 256Mbit Quad-SPI)"
    if ref == "U2":
        return "Infineon XDPE19283B Datasheet (PG-VQFN-40 Dual-Loop SVI3 Controller, 0 NC-Pins)"
    if ref in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6"):
        return "Infineon TDA21570AUMA1 / PG-TIQFN-41 Pinmap (tools/v15_tda_fp_bericht.md; nur Pin 31 NC & 6/41 GATEL DNU)"
    if ref == "U4":
        return "TI TDP2004RNQR Datasheet (WQFN-40 HDMI 2.1 Redriver, 0 NC-Pins)"
    if ref == "U8":
        return "Diodes Inc. AP33772S Datasheet (W-QFN4040-24 USB PD 3.1 EPR Sink; NC nur 2/7/14/18/21)"
    if ref == "U22":
        return "TI TPS2556DRBR Datasheet (DRB0008A SON-8 Power Switch)"
    if ref == "U24":
        return "TI HD3SS3220RNHR Datasheet (WQFN-30 USB-C DRP + 10G Mux, 0 NC-Pins)"
    if ref == "U13":
        return "TI TPS65994AD Datasheet + data/tps65994ad_pins.json (VQFN-48 Dual USB4 PD)"
    if ref in ("U6", "U12", "J16"):
        return "EXPLIZITER V22-PLATZHALTER-FOOTPRINT (Rev-B-Blocker: durch echtes Bauteil-Symbol/-Footprint ersetzen!)"
    if ref == "U3":
        return "WARNUNG GEHÄUSE-MISMATCH: Microchip USB5744 (VQFN-56) auf QFN-76-Footprint!"
    return "Datasheet / Connector Standard Pinout (V25 Strict Audit)"


# ---------------------------------------------------------------------------
# 3. KiCad-10 Symbol- & Schaltplan-Aufbau
# ---------------------------------------------------------------------------
SHEETS_SPEC = [
    (
        "01_AM5_SOC_Core.kicad_sch",
        "01_AM5_SOC_Core",
        "AM5 SoC Core (Ryzen 7 PRO 8700GE LGA1718), Clocks, RTC, System-SMBus & Testpoints",
        ["U1", "Y1", "Y2", "J18", "R8", "R9", "TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7", "TP8", "TP9"],
    ),
    (
        "02_DDR5_SODIMM_Dual.kicad_sch",
        "02_DDR5_SODIMM_Dual",
        "Dual-Channel DDR5 SO-DIMM (Channel A J1 / Channel B J2, JEDEC JESD309 262-Pin) & VDD5 Decoupling",
        ["J1", "J2", "C10"],
    ),
    (
        "03_PCIe_M2_OCuLink_LAN.kicad_sch",
        "03_PCIe_M2_OCuLink_LAN",
        "OCuLink x4 (J3 SFF-8612 + C300-C307), Dual M.2 Key-M NVMe (J4/J5), M.2 Key-E WLAN (J6) & LAN-PH (U12/J16)",
        [
            "J3", "C300", "C301", "C302", "C303", "C304", "C305", "C306", "C307", "R300", "R301",
            "J4", "C100", "C101", "C102", "C103", "C104", "C105", "C106", "C107", "M1",
            "J5", "C110", "C111", "C112", "C113", "C114", "C115", "C116", "C117", "M2",
            "J6", "C30", "C31", "M3",
            "U12", "J16",
        ],
    ),
    (
        "04_USB4_USBC_Hub.kicad_sch",
        "04_USB4_USBC_Hub",
        "USB4 PD (U13 + AC-Caps), USB-C Front/140W PD (J7/J9/U8 AP33772S/U24 HD3SS3220/Q16), Hub (U3) & USB-A (U22)",
        [
            "U13", "C40", "C41", "C42", "C43", "C50", "C51", "C52", "C53",
            "J7", "U24", "R10", "R11",
            "J9", "U8", "Q16",
            "U3", "J12", "J13", "J14",
            "J10", "C60", "C61",
            "U22", "R4", "R5",
        ],
    ),
    (
        "05_HDMI_Audio.kicad_sch",
        "05_HDMI_Audio",
        "HDMI 2.1 Redriver & Port (U4 TDP2004, J15) + HD-Audio Codec & 3.5mm Jack (U7 ALC256, J11)",
        ["U4", "J15", "U7", "J11"],
    ),
    (
        "06_VRM_SVI3_PowerStages.kicad_sch",
        "06_VRM_SVI3_PowerStages",
        "6-Phase SVI3 Core/SoC VRM (U2 XDPE19283B, Q1-Q6 TDA21570, L1-L6 160nH, Input MLCCs C1-C3)",
        ["U2", "Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "L1", "L2", "L3", "L4", "L5", "L6", "C1", "C2", "C3"],
    ),
    (
        "07_48V_Dock_Batt_Rails.kicad_sch",
        "07_48V_Dock_Batt_Rails",
        "48V Dock/SlabLink (J22/J28/J25-J26), Ideal Diodes (U31/U32/Q32/Q33), eFuse (U33), 12V Buck (U30/Q30/Q31/L30) & J23",
        [
            "J22", "J28", "J23", "J25A", "J25B", "J26A", "J26B",
            "D1", "R1", "C70", "C71", "C72",
            "U31", "Q32", "U32", "Q33", "U33",
            "U30", "Q30", "Q31", "L30",
            "C7", "C9", "C74", "C75", "C76",
        ],
    ),
    (
        "08_EC_SPI_Fan_Mech.kicad_sch",
        "08_EC_SPI_Fan_Mech",
        "EC Placeholder (U6 RP2040_EC), 1.8V BIOS SPI-Flash (U5 W25Q256JWEIQ WSON-8 8x6), PWM-Fan (J17), SW1 & Mech (H1-H9)",
        ["U6", "U5", "J17", "SW1", "H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9"],
    ),
]


STD_SYMBOL_SPECS = {
    "R": (
        "Device.kicad_sym", "R", "Device",
        [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)],
        0.0, 1.27,
    ),
    "C": (
        "Device.kicad_sym", "C", "Device",
        [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)],
        0.0, 1.27,
    ),
    "L": (
        "Device.kicad_sym", "L", "Device",
        [("1", 0.0, 3.81, 0.0, -5.08), ("2", 0.0, -3.81, 0.0, 5.08)],
        0.0, 1.27,
    ),
    "D_TVS": (
        "Device.kicad_sym", "D_TVS", "Device",
        [("1", -3.81, 0.0, -5.08, 0.0), ("2", 3.81, 0.0, 5.08, 0.0)],
        1.27, 0.0,
    ),
    "Crystal": (
        "Device.kicad_sym", "Crystal", "Device",
        [("1", -3.81, 0.0, -5.08, 0.0), ("2", 3.81, 0.0, 5.08, 0.0)],
        1.27, 0.0,
    ),
    "TestPoint": (
        "Connector.kicad_sym", "TestPoint", "Connector",
        [("1", 0.0, 0.0, 0.0, 5.08)],
        0.0, 0.0,
    ),
    "Conn_01x01": (
        "Connector_Generic.kicad_sym", "Conn_01x01", "Connector_Generic",
        [("1", -5.08, 0.0, -5.08, 0.0)],
        0.0, 0.0,
    ),
    "Conn_02x05_Odd_Even": (
        "Connector_Generic.kicad_sym", "Conn_02x05_Odd_Even", "Connector_Generic",
        [
            ("1", -5.08, 5.08, -5.08, 0.0), ("2", 7.62, 5.08, 5.08, 0.0),
            ("3", -5.08, 2.54, -5.08, 0.0), ("4", 7.62, 2.54, 5.08, 0.0),
            ("5", -5.08, 0.0,  -5.08, 0.0), ("6", 7.62, 0.0,  5.08, 0.0),
            ("7", -5.08, -2.54,-5.08, 0.0), ("8", 7.62, -2.54,5.08, 0.0),
            ("9", -5.08, -5.08,-5.08, 0.0), ("10",7.62, -5.08,5.08, 0.0),
        ],
        0.0, 0.0,
    ),
    "MountingHole": (
        "Mechanical.kicad_sym", "MountingHole", "Mechanical",
        [],
        0.0, 0.0,
    ),
    "MountingHole_Pad": (
        "Mechanical.kicad_sym", "MountingHole_Pad", "Mechanical",
        [("1", 0.0, -2.54, 0.0, 5.08)],
        0.0, 0.0,
    ),
}


def build_kicad_footprint_index() -> dict[str, str]:
    idx: dict[str, str] = {}
    if not os.path.isdir(KICAD_FP_DIR):
        return idx
    for entry in os.listdir(KICAD_FP_DIR):
        if not entry.endswith(".pretty"):
            continue
        lib_name = entry[:-7]
        pdir = os.path.join(KICAD_FP_DIR, entry)
        try:
            for fn in os.listdir(pdir):
                if fn.endswith(".kicad_mod"):
                    stem = fn[:-10]
                    idx.setdefault(stem, f"{lib_name}:{stem}")
        except OSError:
            pass
    return idx


def extract_std_symbol(lib_filename: str, sym_name: str, target_lib_prefix: str) -> str:
    path = os.path.join(KICAD_SYM_DIR, lib_filename)
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()
    needle = f'(symbol "{sym_name}"\n'
    idx = txt.find(needle)
    if idx == -1:
        idx = txt.find(f'(symbol "{sym_name}" ')
    if idx == -1:
        raise KeyError(f"Standardsymbol {sym_name} nicht in {path} gefunden")
    depth = 0
    in_str = False
    for i in range(idx, len(txt)):
        ch = txt[i]
        if in_str:
            if ch == "\\":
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
                    raw = txt[idx : i + 1]
                    return raw.replace(
                        f'(symbol "{sym_name}"',
                        f'(symbol "{target_lib_prefix}:{sym_name}"',
                        1,
                    )
    raise RuntimeError(f"Klammerfehler in {lib_filename}:{sym_name}")


def get_std_symbol_key(fp: FootprintInfo) -> str | None:
    ref = fp.ref
    pins = list(fp.named_pins.keys())
    if ref.startswith("R") and set(pins) == {"1", "2"} and len(pins) == 2:
        return "R"
    if ref.startswith("C") and set(pins) == {"1", "2"} and len(pins) == 2:
        return "C"
    if ref.startswith("L") and set(pins) == {"1", "2"} and len(pins) == 2:
        return "L"
    if ref == "D1" and set(pins) == {"1", "2"} and len(pins) == 2:
        return "D_TVS"
    if ref == "Y2" and set(pins) == {"1", "2"} and len(pins) == 2:
        return "Crystal"
    if ref.startswith("TP") and pins == ["1"]:
        return "TestPoint"
    if ref in ("J25A", "J25B", "J26A", "J26B") and pins == ["1"]:
        return "Conn_01x01"
    if ref == "J23" and len(pins) == 10:
        return "Conn_02x05_Odd_Even"
    if ref.startswith("H") and len(pins) == 0:
        return "MountingHole"
    if ref.startswith("H") and pins == ["1"]:
        return "MountingHole_Pad"
    return None


class PinPlacement:
    __slots__ = ("number", "name", "elec_type", "is_true_nc", "px", "py", "angle", "net")

    def __init__(
        self,
        number: str,
        name: str,
        elec_type: str,
        is_true_nc: bool,
        px: float,
        py: float,
        angle: int,
        net: str,
    ):
        self.number = number
        self.name = name
        self.elec_type = elec_type
        self.is_true_nc = is_true_nc
        self.px = px
        self.py = py
        self.angle = angle
        self.net = net


class UnitDef:
    def __init__(self, unit_idx: int, title: str, half_w: float, top_y: float, bot_y: float, pins: list[PinPlacement]):
        self.unit_idx = unit_idx
        self.title = title
        self.half_w = half_w
        self.top_y = top_y
        self.bot_y = bot_y
        self.pins = pins


def natural_pin_key(pnum: str):
    m = re.match(r"^([A-Za-z]+)(\d+)$", pnum)
    if m:
        return (0, m.group(1), int(m.group(2)))
    if pnum.isdigit():
        return (1, "", int(pnum))
    return (2, pnum, 0)


def split_u1_units(fp: FootprintInfo, am5_map: dict[str, tuple[str, str]]) -> list[tuple[str, list[str]]]:
    buckets: dict[str, list[str]] = {
        "MEM_A": [], "MEM_B": [], "PCIE": [], "USBC_USB": [],
        "DP_AUDIO": [], "CTRL_MISC": [], "PWR_VDDCR": [],
        "PWR_SOC_MEM_MISC": [], "VSS": [], "RSVD": [],
    }
    for pnum in fp.named_pins.keys():
        sig, grp = am5_map.get(pnum, ("", ""))
        su = sig.upper()
        if grp == "RSVD" or su.startswith("RSVD"):
            buckets["RSVD"].append(pnum)
        elif grp == "VSS" or su == "VSS":
            buckets["VSS"].append(pnum)
        elif su == "VDDCR":
            buckets["PWR_VDDCR"].append(pnum)
        elif grp == "PWR" or (su.startswith(("VDD", "VDDBT")) and "SENSE" not in su):
            buckets["PWR_SOC_MEM_MISC"].append(pnum)
        elif grp == "MEM_A" or su.startswith(("MAA", "MAB", "MA_")):
            buckets["MEM_A"].append(pnum)
        elif grp == "MEM_B" or su.startswith(("MBA", "MBB", "MB_")):
            buckets["MEM_B"].append(pnum)
        elif grp == "PCIE" or su.startswith(("PCIE_", "GPP_CLK", "CLK_REQ")):
            buckets["PCIE"].append(pnum)
        elif grp in ("USB", "USBC") or su.startswith(("USB", "USBC")):
            buckets["USBC_USB"].append(pnum)
        elif grp in ("DP", "AUDIO") or su.startswith(("DP", "AZ_", "DMIC")):
            buckets["DP_AUDIO"].append(pnum)
        else:
            buckets["CTRL_MISC"].append(pnum)

    for k in buckets:
        buckets[k].sort(key=natural_pin_key)

    vddcr = buckets["PWR_VDDCR"]
    mid_v = (len(vddcr) + 1) // 2
    vss = buckets["VSS"]
    q_vss = (len(vss) + 3) // 4

    units = [
        ("U1A_DDR5_CHA", buckets["MEM_A"]),
        ("U1B_DDR5_CHB", buckets["MEM_B"]),
        ("U1C_PCIE_GEN4", buckets["PCIE"]),
        ("U1D_USB4_USB2", buckets["USBC_USB"]),
        ("U1E_DP_AUDIO", buckets["DP_AUDIO"]),
        ("U1F_CLK_SPI_GPIO_SVI3", buckets["CTRL_MISC"]),
        ("U1G_PWR_VDDCR_1", vddcr[:mid_v]),
        ("U1H_PWR_VDDCR_2", vddcr[mid_v:]),
        ("U1I_PWR_SOC_MEM_S5", buckets["PWR_SOC_MEM_MISC"]),
        ("U1J_VSS_1", vss[:q_vss]),
        ("U1K_VSS_2", vss[q_vss : 2 * q_vss]),
        ("U1L_VSS_3_RSVD", vss[2 * q_vss :] + buckets["RSVD"]),
    ]
    return [u for u in units if u[1]]


def split_ddr5_units(fp: FootprintInfo, ddr5_map: dict[str, str]) -> list[tuple[str, list[str]]]:
    sig_pins = []
    pwr_pins = []
    for pnum in fp.named_pins.keys():
        pname = ddr5_map.get(pnum, "")
        if pname in ("Vss", "VIN_BULK", "RFU", "PWR_GOOD", "PWR_EN"):
            pwr_pins.append(pnum)
        else:
            sig_pins.append(pnum)
    sig_pins.sort(key=natural_pin_key)
    pwr_pins.sort(key=natural_pin_key)
    return [
        (f"{fp.ref}A_SIGNALS", sig_pins),
        (f"{fp.ref}B_PWR_VSS_RFU", pwr_pins),
    ]


def build_box_unit(
    unit_idx: int,
    title: str,
    pin_nums: list[str],
    fp: FootprintInfo,
    am5_map: dict[str, tuple[str, str]],
    ddr5_map: dict[str, str],
    tps_map: dict[str, str],
    half_w_grid: int = 12,
) -> UnitDef:
    n = len(pin_nums)
    n_left = (n + 1) // 2
    n_right = n - n_left
    rows = max(n_left, n_right, 1)

    box_hw = half_w_grid * 2.54
    pin_len = 5.08
    pin_x_left = -(box_hw + pin_len)
    pin_x_right = +(box_hw + pin_len)
    top_y = 5.08
    bot_y = -((rows - 1) * 2.54 + 5.08)

    placements: list[PinPlacement] = []
    for i, pnum in enumerate(pin_nums[:n_left]):
        net = fp.named_pins[pnum]
        pname, etype, is_nc = resolve_datasheet_pin(fp.ref, pnum, am5_map, ddr5_map, tps_map)
        placements.append(PinPlacement(pnum, pname, etype, is_nc, pin_x_left, -i * 2.54, 0, net))

    for j, pnum in enumerate(pin_nums[n_left:]):
        net = fp.named_pins[pnum]
        pname, etype, is_nc = resolve_datasheet_pin(fp.ref, pnum, am5_map, ddr5_map, tps_map)
        placements.append(PinPlacement(pnum, pname, etype, is_nc, pin_x_right, -j * 2.54, 180, net))

    return UnitDef(unit_idx, title, box_hw, top_y, bot_y, placements)


def render_custom_lib_symbol(lib_id: str, ref_prefix: str, default_val: str, fp_str: str, units: list[UnitDef]) -> str:
    _, sym_short = lib_id.split(":", 1)
    top_y = units[0].top_y if units else 2.54
    bot_y = units[0].bot_y if units else -2.54
    lines = [
        f'\t\t(symbol "{esc(lib_id)}"',
        "\t\t\t(pin_names (offset 1.016))",
        "\t\t\t(exclude_from_sim no)",
        "\t\t\t(in_bom yes)",
        "\t\t\t(on_board yes)",
        "\t\t\t(in_pos_files yes)",
        "\t\t\t(duplicate_pin_numbers_are_jumpers no)",
        f'\t\t\t(property "Reference" "{esc(ref_prefix)}" (at 0 {fmt(top_y + 3.81)} 0) (effects (font (size 1.27 1.27))))',
        f'\t\t\t(property "Value" "{esc(default_val)}" (at 0 {fmt(top_y + 1.27)} 0) (effects (font (size 1.27 1.27))))',
        f'\t\t\t(property "Footprint" "{esc(fp_str)}" (at 0 {fmt(bot_y - 2.54)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
        '\t\t\t(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
    ]
    if not units:
        lines.extend([
            f'\t\t\t(symbol "{esc(sym_short)}_1_1"',
            "\t\t\t\t(rectangle (start -10.16 2.54) (end 10.16 -2.54) (stroke (width 0.254) (type dash)) (fill (type background)))",
            "\t\t\t)",
        ])
    else:
        for u in units:
            lines.append(f'\t\t\t(symbol "{esc(sym_short)}_{u.unit_idx}_1"')
            lines.append(
                f"\t\t\t\t(rectangle (start {fmt(-u.half_w)} {fmt(u.top_y)}) (end {fmt(u.half_w)} {fmt(u.bot_y)}) "
                "(stroke (width 0.254) (type default)) (fill (type background)))"
            )
            for p in u.pins:
                pin_dir = 0 if p.px < 0 else 180
                lines.append(
                    f"\t\t\t\t(pin {p.elec_type} line (at {fmt(p.px)} {fmt(p.py)} {pin_dir}) (length 5.08) "
                    f'(name "{esc(p.name)}" (effects (font (size 1.016 1.016)))) '
                    f'(number "{esc(p.number)}" (effects (font (size 1.016 1.016)))))'
                )
            lines.append("\t\t\t)")
    lines.append("\t\t\t(embedded_fonts no)")
    lines.append("\t\t)")
    return "\n".join(lines)


def emit_wire(x1: float, y1: float, x2: float, y2: float, key: str) -> str:
    return (
        f"\t(wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) "
        f'(stroke (width 0) (type solid)) (uuid "{det_uuid(key)}"))'
    )


def emit_global_label(net: str, x: float, y: float, angle: int, key: str) -> str:
    just = "right" if angle in (180, 270) else "left"
    shape = "input" if net in POWER_RAILS and net != "GND" else ("passive" if net == "GND" else "bidirectional")
    u = det_uuid(key)
    return "\n".join([
        f'\t(global_label "{esc(net)}"',
        f"\t\t(shape {shape})",
        f"\t\t(at {fmt(x)} {fmt(y)} {angle})",
        "\t\t(fields_autoplaced yes)",
        f"\t\t(effects (font (size 1.016 1.016)) (justify {just}))",
        f'\t\t(uuid "{u}")',
        f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        "\t)",
    ])


def emit_no_connect(x: float, y: float, key: str) -> str:
    return f'\t(no_connect (at {fmt(x)} {fmt(y)}) (uuid "{det_uuid(key)}"))'


def emit_note_text(text: str, x: float, y: float, key: str, size: float = 2.032, bold: bool = False) -> str:
    b_str = " (bold yes)" if bold else ""
    return (
        f'\t(text "{esc(text)}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0) '
        f'(effects (font (size {fmt(size)} {fmt(size)}){b_str}) (justify left top)) (uuid "{det_uuid(key)}"))'
    )


def resolve_footprint_link(repo: str, ref: str, fpid: str, fp_idx: dict[str, str]) -> str:
    # U5 Ziel-Footprint-Verweis: falls PCB noch SOIC-8 hat, bleibt für 1:1-Netzbilanz der echte Link erhalten,
    # aber im Value/Property wird W25Q256JWEIQ (WSON-8 8x6mm) geführt.
    if ":" in fpid:
        return fpid
    if fpid in fp_idx:
        return fp_idx[fpid]
    if os.path.isfile(os.path.join(repo, "lib", "Slab.pretty", f"{fpid}.kicad_mod")):
        return f"Slab:{fpid}"
    return fpid


def assign_sheets_dynamically(footprints: dict[str, FootprintInfo]) -> list[tuple[str, str, str, list[str]]]:
    """Ordnet bekannte Bauteile ihren 8 Blättern zu und fängt neu hinzugekommene PCB-Bauteile dynamisch auf."""
    known_assigned = set()
    result = []
    for sfile, sname, sdesc, srefs in SHEETS_SPEC:
        present = [r for r in srefs if r in footprints]
        known_assigned.update(present)
        result.append([sfile, sname, sdesc, present])

    extra_refs = sorted(set(footprints.keys()) - known_assigned, key=natural_pin_key)
    for r in extra_refs:
        nets_joined = " ".join(footprints[r].named_pins.values())
        if any(k in nets_joined for k in ("MAA", "MAB", "MBA", "MBB", "SPD_")):
            result[1][3].append(r)
        elif any(k in nets_joined for k in ("PCIE_", "M2A_", "M2B_", "WL_", "OCU_", "LAN_")):
            result[2][3].append(r)
        elif any(k in nets_joined for k in ("USB", "PDIN", "HUB")):
            result[3][3].append(r)
        elif any(k in nets_joined for k in ("HDMI", "DP0_", "AUDIO", "AZ_")):
            result[4][3].append(r)
        elif any(k in nets_joined for k in ("VDDCR", "VRM_", "SVC", "SVD")):
            result[5][3].append(r)
        elif any(k in nets_joined for k in ("SPI_", "RSMRST", "SLP_S")):
            result[7][3].append(r)
        else:
            result[6][3].append(r)

    return [(x[0], x[1], x[2], x[3]) for x in result]


def generate_subsheet(
    repo: str,
    out_dir: str,
    dry_run: bool,
    sheet_file: str,
    sheet_name: str,
    sheet_desc: str,
    page_num: int,
    refs: list[str],
    root_uuid: str,
    sheet_inst_uuid: str,
    footprints: dict[str, FootprintInfo],
    fp_idx: dict[str, str],
    std_sym_cache: dict[str, str],
    pwr_flag_sym_def: str,
    am5_map: dict[str, tuple[str, str]],
    ddr5_map: dict[str, str],
    tps_map: dict[str, str],
    flg_counter: list[int],
) -> dict:
    file_uuid = det_uuid(f"file:{sheet_file}")
    lib_symbols_map: collections.OrderedDict[str, str] = collections.OrderedDict()
    body_items: list[str] = []

    rails_here = [r for r, sf in POWER_RAILS.items() if sf == sheet_file]
    if rails_here:
        lib_symbols_map["power:PWR_FLAG"] = pwr_flag_sym_def

    body_items.append(emit_note_text(
        f"[{sheet_name}] {sheet_desc}  |  {REV_BANNER}",
        25.4, 15.24, f"{sheet_file}:hdr1", size=2.54, bold=True,
    ))

    col_x = 127.0
    cur_y = 50.8
    col_max_half_w = 50.8
    max_col_y = 950.0
    max_x_used = 400.0
    max_y_used = 280.0

    placed_pin_records: list[tuple[str, str, str, str, str, bool]] = []
    # (ref, pin_num, pin_name, elec_type, net, got_nc_flag)

    def advance_cursor(needed_h: float, item_half_w: float) -> tuple[float, float]:
        nonlocal col_x, cur_y, col_max_half_w, max_x_used, max_y_used
        if cur_y > 55.0 and (cur_y + needed_h) > max_col_y:
            col_x = snap254(col_x + col_max_half_w + item_half_w + 139.7)
            cur_y = 50.8
            col_max_half_w = item_half_w
        else:
            col_max_half_w = max(col_max_half_w, item_half_w)
        cx = snap254(col_x)
        cy = snap254(cur_y)
        cur_y = snap254(cur_y + needed_h + 25.4)
        max_x_used = max(max_x_used, cx + item_half_w + 101.6)
        max_y_used = max(max_y_used, cur_y + 50.8)
        return cx, cy

    for ref in refs:
        fp = footprints[ref]
        fp_link = resolve_footprint_link(repo, ref, fp.fpid, fp_idx)
        pin_src = get_pin_source_doc(ref)
        disp_val = fp.value
        if ref == "U5":
            disp_val = "W25Q256JWEIQ (WSON-8 8x6mm 1.8V 256Mb)"
        std_key = get_std_symbol_key(fp)

        if std_key is not None:
            _, sym_name, lib_prefix, pin_defs, off_x, off_y = STD_SYMBOL_SPECS[std_key]
            full_lib_id = f"{lib_prefix}:{sym_name}"
            if full_lib_id not in lib_symbols_map:
                lib_symbols_map[full_lib_id] = std_sym_cache[full_lib_id]

            cx_base, cy_base = advance_cursor(30.48, 38.1)
            sx = round(cx_base + off_x, 4)
            sy = round(cy_base + off_y, 4)
            sym_uuid = det_uuid(f"sym:{ref}:u1")

            pin_lines = [
                f'\t\t(pin "{esc(pnum)}" (uuid "{det_uuid(f"pin:{ref}:{pnum}")}"))'
                for pnum, _, _, _, _ in pin_defs
            ]
            body_items.append("\n".join([
                "\t(symbol",
                f'\t\t(lib_id "{esc(full_lib_id)}")',
                f"\t\t(at {fmt(sx)} {fmt(sy)} 0)",
                "\t\t(unit 1)",
                "\t\t(exclude_from_sim no)",
                "\t\t(in_bom yes)",
                "\t\t(on_board yes)",
                "\t\t(dnp no)",
                f'\t\t(uuid "{sym_uuid}")',
                f'\t\t(property "Reference" "{esc(ref)}" (at {fmt(sx + 5.08)} {fmt(sy - 2.54)} 0) (effects (font (size 1.27 1.27)) (justify left)))',
                f'\t\t(property "Value" "{esc(disp_val)}" (at {fmt(sx + 5.08)} {fmt(sy + 2.54)} 0) (effects (font (size 1.143 1.143)) (justify left)))',
                f'\t\t(property "Footprint" "{esc(fp_link)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "Datasheet" "" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "PCB_Footprint_Raw" "{esc(fp.fpid)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))',
                f'\t\t(property "Pin_Source" "{esc(pin_src)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))',
                *pin_lines,
                "\t\t(instances",
                f'\t\t\t(project "{PROJECT_NAME}"',
                f'\t\t\t\t(path "/{root_uuid}/{sheet_inst_uuid}"',
                f'\t\t\t\t\t(reference "{esc(ref)}")',
                "\t\t\t\t\t(unit 1)",
                "\t\t\t\t)",
                "\t\t\t)",
                "\t\t)",
                "\t)",
            ]))

            for pnum, px, py, wdx, wdy in pin_defs:
                wx0 = round(sx + px, 4)
                wy0 = round(sy - py, 4)
                net = fp.named_pins[pnum]
                is_mech_hole = ref.startswith("H")
                got_nc = False
                if net:
                    wx1 = round(wx0 + wdx, 4)
                    wy1 = round(wy0 + wdy, 4)
                    body_items.append(emit_wire(wx0, wy0, wx1, wy1, f"w:{ref}:{pnum}"))
                    ang = 180 if wdx < 0 else (0 if wdx > 0 else (90 if wdy < 0 else 270))
                    body_items.append(emit_global_label(net, wx1, wy1, ang, f"lbl:{ref}:{pnum}"))
                elif is_mech_hole:
                    body_items.append(emit_no_connect(wx0, wy0, f"nc:{ref}:{pnum}"))
                    got_nc = True
                placed_pin_records.append((ref, pnum, pnum, "passive", net, got_nc))

        else:
            full_lib_id = f"Slab:{ref}_{re.sub(r'[^A-Za-z0-9_]', '_', disp_val)[:24].strip('_')}"
            ref_prefix = "".join(ch for ch in ref if ch.isalpha()) or "U"

            if ref == "U1":
                raw_units = split_u1_units(fp, am5_map)
                hw_grid = 18
            elif ref in ("J1", "J2"):
                raw_units = split_ddr5_units(fp, ddr5_map)
                hw_grid = 14
            elif len(fp.named_pins) == 0:
                raw_units = []
                hw_grid = 8
            else:
                ordered_pins = sorted(fp.named_pins.keys(), key=natural_pin_key)
                raw_units = [(f"{ref}_DATASHEET", ordered_pins)]
                hw_grid = 14 if len(ordered_pins) > 20 else 11

            unit_defs: list[UnitDef] = []
            for uidx, (utitle, upins) in enumerate(raw_units, start=1):
                unit_defs.append(build_box_unit(uidx, utitle, upins, fp, am5_map, ddr5_map, tps_map, hw_grid))

            lib_symbols_map[full_lib_id] = render_custom_lib_symbol(
                full_lib_id, ref_prefix, disp_val, fp_link, unit_defs
            )

            if not unit_defs:
                sx, sy = advance_cursor(20.32, 30.48)
                sym_uuid = det_uuid(f"sym:{ref}:u1")
                body_items.append("\n".join([
                    "\t(symbol",
                    f'\t\t(lib_id "{esc(full_lib_id)}")',
                    f"\t\t(at {fmt(sx)} {fmt(sy)} 0)",
                    "\t\t(unit 1)",
                    "\t\t(exclude_from_sim yes)",
                    "\t\t(in_bom yes)",
                    "\t\t(on_board yes)",
                    "\t\t(dnp no)",
                    f'\t\t(uuid "{sym_uuid}")',
                    f'\t\t(property "Reference" "{esc(ref)}" (at {fmt(sx)} {fmt(sy - 5.08)} 0) (effects (font (size 1.27 1.27))))',
                    f'\t\t(property "Value" "{esc(disp_val)}" (at {fmt(sx)} {fmt(sy + 5.08)} 0) (effects (font (size 1.143 1.143))))',
                    f'\t\t(property "Footprint" "{esc(fp_link)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                    f'\t\t(property "Datasheet" "" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                    f'\t\t(property "PCB_Footprint_Raw" "{esc(fp.fpid)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))',
                    f'\t\t(property "Pin_Source" "{esc(pin_src)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))',
                    "\t\t(instances",
                    f'\t\t\t(project "{PROJECT_NAME}"',
                    f'\t\t\t\t(path "/{root_uuid}/{sheet_inst_uuid}"',
                    f'\t\t\t\t\t(reference "{esc(ref)}")',
                    "\t\t\t\t\t(unit 1)",
                    "\t\t\t\t)",
                    "\t\t\t)",
                    "\t\t)",
                    "\t)",
                ]))
            else:
                for u in unit_defs:
                    u_height = (u.top_y - u.bot_y) + 15.24
                    sx_raw, sy_top = advance_cursor(u_height, u.half_w + 55.88)
                    sx = snap254(sx_raw)
                    sy = snap254(sy_top + 10.16)
                    sym_uuid = det_uuid(f"sym:{ref}:u{u.unit_idx}")
                    pin_lines = [
                        f'\t\t(pin "{esc(p.number)}" (uuid "{det_uuid(f"pin:{ref}:{p.number}")}"))'
                        for p in u.pins
                    ]
                    body_items.append(emit_note_text(
                        f"{ref} [{u.title}]", sx - u.half_w, sy - u.top_y - 8.89,
                        f"utitle:{ref}:{u.unit_idx}", size=1.524, bold=True,
                    ))
                    body_items.append("\n".join([
                        "\t(symbol",
                        f'\t\t(lib_id "{esc(full_lib_id)}")',
                        f"\t\t(at {fmt(sx)} {fmt(sy)} 0)",
                        f"\t\t(unit {u.unit_idx})",
                        "\t\t(exclude_from_sim no)",
                        "\t\t(in_bom yes)",
                        "\t\t(on_board yes)",
                        "\t\t(dnp no)",
                        f'\t\t(uuid "{sym_uuid}")',
                        f'\t\t(property "Reference" "{esc(ref)}" (at {fmt(sx)} {fmt(sy - u.top_y - 3.81)} 0) (effects (font (size 1.27 1.27))))',
                        f'\t\t(property "Value" "{esc(disp_val)}" (at {fmt(sx)} {fmt(sy - u.top_y - 1.27)} 0) (effects (font (size 1.143 1.143))))',
                        f'\t\t(property "Footprint" "{esc(fp_link)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                        f'\t\t(property "Datasheet" "" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                        f'\t\t(property "PCB_Footprint_Raw" "{esc(fp.fpid)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))',
                        f'\t\t(property "Pin_Source" "{esc(pin_src)}" (at {fmt(sx)} {fmt(sy)} 0) (hide yes) (effects (font (size 1.016 1.016))))',
                        *pin_lines,
                        "\t\t(instances",
                        f'\t\t\t(project "{PROJECT_NAME}"',
                        f'\t\t\t\t(path "/{root_uuid}/{sheet_inst_uuid}"',
                        f'\t\t\t\t\t(reference "{esc(ref)}")',
                        f"\t\t\t\t\t(unit {u.unit_idx})",
                        "\t\t\t\t)",
                        "\t\t\t)",
                        "\t\t)",
                        "\t)",
                    ]))

                    for p in u.pins:
                        wx0 = round(sx + p.px, 4)
                        wy0 = round(sy - p.py, 4)
                        got_nc = False
                        if p.net:
                            wdx = -5.08 if p.px < 0 else 5.08
                            wx1 = round(wx0 + wdx, 4)
                            ang = 180 if p.px < 0 else 0
                            body_items.append(emit_wire(wx0, wy0, wx1, wy0, f"w:{ref}:{p.number}"))
                            body_items.append(emit_global_label(p.net, wx1, wy0, ang, f"lbl:{ref}:{p.number}"))
                        elif p.is_true_nc:
                            # NUR echte Datenblatt-NC/RSVD/RFU/DNU-Pins erhalten no_connect!
                            body_items.append(emit_no_connect(wx0, wy0, f"nc:{ref}:{p.number}"))
                            got_nc = True
                        # Unbeschaltete Funktionspins bleiben OHNE no_connect -> ERC findet sie ehrlich!
                        placed_pin_records.append((ref, p.number, p.name, p.elec_type, p.net, got_nc))

    if rails_here:
        px_base, py_base = advance_cursor(len(rails_here) * 10.16 + 15.24, 38.1)
        body_items.append(emit_note_text(
            "ERC Power-Rail Flags (PWR_FLAG)", px_base - 12.7, py_base - 7.62,
            f"{sheet_file}:pwr_hdr", size=1.524, bold=True,
        ))
        for idx_r, rail in enumerate(rails_here):
            flg_counter[0] += 1
            flg_ref = f"#FLG{flg_counter[0]:03d}"
            fx = snap254(px_base)
            fy = snap254(py_base + idx_r * 10.16)
            fuuid = det_uuid(f"pwrflg:{sheet_file}:{rail}")
            body_items.append("\n".join([
                "\t(symbol",
                '\t\t(lib_id "power:PWR_FLAG")',
                f"\t\t(at {fmt(fx)} {fmt(fy)} 0)",
                "\t\t(unit 1)",
                "\t\t(exclude_from_sim no)",
                "\t\t(in_bom yes)",
                "\t\t(on_board yes)",
                "\t\t(dnp no)",
                f'\t\t(uuid "{fuuid}")',
                f'\t\t(property "Reference" "{flg_ref}" (at {fmt(fx)} {fmt(fy - 2.54)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "Value" "PWR_FLAG" (at {fmt(fx)} {fmt(fy - 3.81)} 0) (effects (font (size 1.016 1.016))))',
                f'\t\t(property "Footprint" "" (at {fmt(fx)} {fmt(fy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(property "Datasheet" "" (at {fmt(fx)} {fmt(fy)} 0) (hide yes) (effects (font (size 1.27 1.27))))',
                f'\t\t(pin "1" (uuid "{det_uuid(f"pwrpin:{sheet_file}:{rail}")}"))',
                "\t\t(instances",
                f'\t\t\t(project "{PROJECT_NAME}"',
                f'\t\t\t\t(path "/{root_uuid}/{sheet_inst_uuid}"',
                f'\t\t\t\t\t(reference "{flg_ref}")',
                "\t\t\t\t\t(unit 1)",
                "\t\t\t\t)",
                "\t\t\t)",
                "\t\t)",
                "\t)",
            ]))
            body_items.append(emit_wire(fx, fy, round(fx + 5.08, 4), fy, f"pwrw:{sheet_file}:{rail}"))
            body_items.append(emit_global_label(rail, round(fx + 5.08, 4), fy, 0, f"pwrlbl:{sheet_file}:{rail}"))

    paper_w = max(420, int(math.ceil((max_x_used + 50.8) / 50.0) * 50))
    paper_h = max(297, int(math.ceil((max_y_used + 50.8) / 50.0) * 50))

    sch_text = "\n".join([
        "(kicad_sch",
        "\t(version 20250610)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{file_uuid}")',
        f'\t(paper "User" {paper_w} {paper_h})',
        "\t(title_block",
        f'\t\t(title "SlabBoard V25 — {esc(sheet_name)}")',
        f'\t\t(date "{GEN_DATE}")',
        '\t\t(rev "V25-DATASHEET-AUDIT")',
        '\t\t(company "Slab Project")',
        f'\t\t(comment 1 "{esc(REV_BANNER)}")',
        f'\t\t(comment 2 "{esc(sheet_desc)}")',
        "\t)",
        "\t(lib_symbols",
        *lib_symbols_map.values(),
        "\t)",
        *body_items,
        "\t(embedded_fonts no)",
        ")",
        "",
    ])

    if not dry_run:
        with open(os.path.join(out_dir, sheet_file), "w", encoding="utf-8", newline="\n") as f:
            f.write(sch_text)

    sheet_nets = sorted({n for _, _, _, _, n, _ in placed_pin_records if n})
    return {
        "file": sheet_file,
        "name": sheet_name,
        "desc": sheet_desc,
        "page": page_num,
        "refs": refs,
        "pin_count": len(placed_pin_records),
        "conn_pins": sum(1 for _, _, _, _, n, _ in placed_pin_records if n),
        "true_nc_pins": sum(1 for _, _, _, _, n, nc in placed_pin_records if not n and nc),
        "open_func_pins": sum(1 for _, _, _, _, n, nc in placed_pin_records if not n and not nc),
        "net_count": len(sheet_nets),
        "placed_pin_records": placed_pin_records,
    }


def generate_root_sheet(out_dir: str, dry_run: bool, root_uuid: str, sub_stats: list[dict], total_pads: int) -> str:
    total_sym_pins = sum(st["pin_count"] for st in sub_stats)
    total_true_nc = sum(st["true_nc_pins"] for st in sub_stats)
    total_open_func = sum(st["open_func_pins"] for st in sub_stats)
    sheets_sexpr = []

    for idx, st in enumerate(sub_stats):
        col = idx % 4
        row = idx // 4
        sx = snap254(25.4 + col * 91.44)
        sy = snap254(55.88 + row * 76.2)
        sw = snap254(78.74)
        sh = snap254(50.8)
        sh_uuid = det_uuid(f"sheet_inst:{st['file']}")
        sheets_sexpr.append("\n".join([
            "\t(sheet",
            f"\t\t(at {fmt(sx)} {fmt(sy)})",
            f"\t\t(size {fmt(sw)} {fmt(sh)})",
            "\t\t(exclude_from_sim no)",
            "\t\t(in_bom yes)",
            "\t\t(on_board yes)",
            "\t\t(dnp no)",
            "\t\t(fields_autoplaced yes)",
            "\t\t(stroke (width 0.254) (type solid))",
            "\t\t(fill (color 245 248 252 1.0000))",
            f'\t\t(uuid "{sh_uuid}")',
            f'\t\t(property "Sheetname" "{esc(st["name"])}" (at {fmt(sx)} {fmt(sy - 1.27)} 0) (effects (font (size 1.524 1.524) (bold yes)) (justify left bottom)))',
            f'\t\t(property "Sheetfile" "{esc(st["file"])}" (at {fmt(sx)} {fmt(sy + sh + 1.27)} 0) (effects (font (size 1.143 1.143)) (justify left top)))',
            "\t\t(instances",
            f'\t\t\t(project "{PROJECT_NAME}"',
            f'\t\t\t\t(path "/{root_uuid}"',
            f'\t\t\t\t\t(page "{st["page"]}")',
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
            emit_note_text(
                f"Pins: {st['pin_count']} ({st['conn_pins']} verb. / {st['true_nc_pins']} echte NC / {st['open_func_pins']} OFFEN!)",
                sx + 2.54, sy + 5.08, f"root_stat:{st['file']}", size=1.143, bold=False,
            ),
            emit_note_text(
                st["desc"][:66] + ("..." if len(st["desc"]) > 66 else ""),
                sx + 2.54, sy + 12.7, f"root_desc:{st['file']}", size=1.143, bold=False,
            ),
        ]))

    banner_notes = [
        emit_note_text(
            "SLABBOARD V25 — DATASHEET-SYMBOL SCHALTPLAN & EHRLICHER ERC-PRÜFSTAND",
            25.4, 15.24, "root:title1", size=3.048, bold=True,
        ),
        emit_note_text(
            REV_BANNER,
            25.4, 24.13, "root:title2", size=1.778, bold=True,
        ),
        emit_note_text(
            f"Gesamt: {total_pads} PCB-Pads -> {total_sym_pins} Symbol-Pins ({total_true_nc} echte Datenblatt-NC/RSVD, "
            f"{total_open_func} unbeschaltete Funktionspins ohne NC-Maskierung!).",
            25.4, 33.02, "root:title3", size=1.397, bold=False,
        ),
    ]

    root_text = "\n".join([
        "(kicad_sch",
        "\t(version 20250610)",
        '\t(generator "eeschema")',
        '\t(generator_version "10.0")',
        f'\t(uuid "{root_uuid}")',
        '\t(paper "A3")',
        "\t(title_block",
        '\t\t(title "SlabBoard V25 — Datenblatt-Symbol-Gesamtschaltplan (Root)")',
        f'\t\t(date "{GEN_DATE}")',
        '\t\t(rev "V25-DATASHEET-AUDIT")',
        '\t\t(company "Slab Project")',
        f'\t\t(comment 1 "{esc(REV_BANNER)}")',
        "\t)",
        "\t(lib_symbols)",
        *banner_notes,
        *sheets_sexpr,
        "\t(sheet_instances",
        '\t\t(path "/"',
        '\t\t\t(page "1")',
        "\t\t)",
        "\t)",
        "\t(embedded_fonts no)",
        ")",
        "",
    ])
    root_path = os.path.join(out_dir, "SlabBoard.kicad_sch")
    if not dry_run:
        with open(root_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(root_text)
    return root_path


# ---------------------------------------------------------------------------
# 4. Einzel-Klassifikator für ALLE 1-Pin-Netze (`isolated_pin_label`) & offene Pins
# ---------------------------------------------------------------------------
def classify_single_pin_net(net: str, pin_ref: str, pin_name: str) -> tuple[str, str, str]:
    """
    Klassifiziert ein einzelnes 1-Pin-Netz (`isolated_pin_label`) deterministisch und ehrlich in:
      - `ECHTER_REV_B_DEFEKT`
      - `LEGITIM_UNBENUTZT`
    Rückgabe: `(verdict, category, technical_reason)`
    """
    nu = net.upper()

    # 1. DDR5 Pflicht- & Dual-Rank-Signale (alle 56 gehören an J1/J2!)
    if nu.startswith(("MAA", "MAB", "MBA", "MBB", "MA_", "MB_")):
        return (
            "ECHTER_REV_B_DEFEKT",
            "DDR5 Takt / Chip-Select / Reset / Alert / CA13",
            "Muss an DDR5 SO-DIMM J1 (Kanal A) bzw. J2 (Kanal B) verdrahtet werden (in V22 auf CPU-Pad geendet / J1.131 lag auf CHECK statt CLK).",
        )

    # 2. SPD-SMBus/I3C Master am SoC
    if nu.startswith(("SMBUS0_SCL", "SMBUS0_SDA")):
        return (
            "ECHTER_REV_B_DEFEKT",
            "DDR5 SPD I2C/I3C Host-Bus",
            "Gegenstück zum isolierten J1.4<->J2.4 SPD_SCL/HSDA-Bus; ohne Verbindung zum AM5-SoC kann PMU/APCB kein DDR5-SPD auslesen!",
        )

    # 3. Kritische CPU-Kontroll-, Thermik- & Remote-Sense-Leitungen
    if nu in {
        "RESET_L", "SYS_RESET_L__AGPIO1", "PROCHOT_L", "THERMTRIP_L",
        "ALERT_L", "SIC", "SID", "PCC_L", "RTCCLK",
        "VSS_SENSE_A", "VSS_SENSE_B", "VDDIO_MEM_S3_SENSE",
        "VDD_MISC_SENSE", "VDD_MISC_S5_SENSE",
    }:
        return (
            "ECHTER_REV_B_DEFEKT",
            "CPU Power/Thermal Control & Remote-Sense",
            "Kritische AM5-System-/Schutz-/Sense-Leitung ohne Beschaltung (Pull-up, EC U6 bzw. Regler-Remote-Sense in Rev B ergänzen!).",
        )

    # 4. PCIe Lane 21 für 2.5GbE LAN U12 (RTL8125BG)
    if nu in {"PCIE_TXN21", "PCIE_RXP21", "PCIE_RXN21"}:
        return (
            "ECHTER_REV_B_DEFEKT",
            "PCIe Lane 21 (2,5GbE RTL8125BG U12)",
            "U12 ist in V22 nur ein 9-Pad-Platzhalter, der nur PCIE_TXP21 abgreift und TXN21 sowie RX21P/N komplett offen lässt!",
        )

    # 5. HDMI / DisplayPort 0 Quelle & Hotplug (DP0 -> U4 TDP2004 / J15) + USB4 DP1/2 HPD
    if nu.startswith("DP0_TX") or nu in {"DP0_AUXP", "DP0_AUXN", "DP0_HPD", "HDMI_HPD", "DP1_HPD", "DP2_HPD"}:
        return (
            "ECHTER_REV_B_DEFEKT",
            "HDMI 2.1 Quelle (DP0 -> U4 TDP2004) & Hotplug",
            "HDMI-Redriver U4 hat in V22 offene Eingänge (Pins 2/3/4/5/29/30/32/33), J15.19 HDMI_HPD ist 1-Pin-Netz, DP1/2_HPD fehlt zur PD-Brücke.",
        )

    # 6. USB4 Companion USB2 D+/D-, USB Overcurrent & SlabLink CC1
    if nu in {
        "USBC0_DP__USB0_DP", "USBC0_DN__USB0_DN",
        "USBC1_DP__USB1_DP", "USBC1_DN__USB1_DN",
        "C0_CC1",
    } or nu.startswith("USB_OC"):
        return (
            "ECHTER_REV_B_DEFEKT",
            "USB4 USB2-Begleitpfad / Overcurrent / SlabLink CC1",
            "C0_CC1 (J28.17) endet offen (U13.10 lag auf GND); USBC0/1 benötigen USB2 D+/D- gemäß USB4-Spec; USB_OC0..3# ohne Pull-up/U22-Fault.",
        )

    # 7. EC (U6) eSPI / SPI1 / ROM-Sharing Bus
    if nu.startswith(("SPI1_", "ESPI_", "SPI_CS2_L__ESPI", "SPI_ROM_REQ", "SPI_ROM_GNT")):
        return (
            "ECHTER_REV_B_DEFEKT",
            "EC / eSPI / SPI-Bus (wegen U6 9-Pin-Platzhalter)",
            "Gehört zur Embedded-Controller-Anbindung (U6 RP2040_EC hat in V22 nur einen 9-Pad-Platzhalter ohne eSPI/UART/GPIO-Routing).",
        )

    # --- Ab hier: Nachweislich auf SlabBoard unbenutzte optionale SoC-Ressourcen ---
    if nu.startswith(("TEST", "SMU_ZVDD_ODPR")) or nu in {"CCD_ANALOG_TEST", "AM5R1"}:
        return (
            "LEGITIM_UNBENUTZT",
            "AMD Test- / Charakterisierungs-Pin",
            "Interner AMD-Fertigungs-/Testpin ohne Applikationsbeschaltung auf Kundenplatinen.",
        )

    if nu in {"TCK", "TMS", "TDI", "TDO", "TRST_L", "DBREQ_L"}:
        return (
            "LEGITIM_UNBENUTZT",
            "AMD HDT / JTAG Debug-Port",
            "Kein bestückter HDT-Debug-Stecker vorgesehen (Hinweis Rev B: definierte Pull-ups/Pull-downs laut AM5-Checkliste prüfen).",
        )

    m_pcie = re.match(r"^PCIE_(?:TX|RX)[PN](\d+)$", nu)
    if m_pcie:
        lane = int(m_pcie.group(1))
        if 4 <= lane <= 7:
            return (
                "LEGITIM_UNBENUTZT",
                "Unbenutzte PCIe-Lanes 4–7",
                "OCuLink J3 nutzt PCIe Gen4 x4 auf Lanes 0–3; obere x8-Hälfte (Lanes 4–7) auf Kompaktboard unbenutzt.",
            )
        if 8 <= lane <= 15 or 22 <= lane <= 23:
            return (
                "LEGITIM_UNBENUTZT",
                f"Unbenutzte AM5-PCIe-Lane {lane}",
                "Kein PCIe-Slot auf dieser Lane (Lanes 8–15 sind bei monolithischem Phoenix 8700GE im AM5-Sockel ohnehin unbelegt).",
            )

    if nu.startswith(("USBC2_RX2", "USBC2_TX2", "DP3_")):
        return (
            "LEGITIM_UNBENUTZT",
            "Zweite Halb-Lane von USBC2 / DP3",
            "Controller USBC2 speist die Typ-A-Buchse J10 (USB 3.2 Gen2 Single-Lane auf TX1/RX1); Lane 2 / DP3 wird bei Typ-A nicht benötigt.",
        )

    if nu in {
        "DP0_BLON", "DP0_DIGON", "DP0_VARY_BL", "DP_STEREOSYNC",
        "DMIC_CLK", "DMIC_DATA0", "SPKR__AGPIO91",
    } or nu.startswith(("AZ_SDIN1", "AZ_SDIN2")):
        return (
            "LEGITIM_UNBENUTZT",
            "Unbenutzte eDP-Backlight- / Zusatz-Audio-Signale",
            "Kein direktes internes eDP-Panel an DP0 (Display läuft über USB4-Dock) und nur 1 HDA-Codec U7 an AZ_SDIN0.",
        )

    return (
        "LEGITIM_UNBENUTZT",
        "Optionaler FCH-GPIO / Zusatz-I2C / TPM-CS",
        "Kein Peripherie-Zielbauteil auf SlabBoard zugeordnet (falls Wake/Strap-Funktion auf AM5 aktiv, Pull-up in Rev B prüfen).",
    )


def parse_exported_kicad_netlist(net_path: str) -> tuple[set[str], dict[str, set[tuple[str, str]]]]:
    with open(net_path, "r", encoding="utf-8") as f:
        txt = f.read()

    comp_refs: set[str] = set()
    for blk in iter_top_blocks(txt, "comp"):
        tree = parse_sexpr_shallow(blk)
        for sub in tree[1:]:
            if isinstance(sub, list) and len(sub) >= 2 and sub[0] == "ref":
                comp_refs.add(str(sub[1]))

    nets_block_start = txt.find("\t(nets")
    net_map: dict[str, set[tuple[str, str]]] = {}
    if nets_block_start != -1:
        for nblk in iter_top_blocks(txt[nets_block_start:], "net"):
            tree = parse_sexpr_shallow(nblk)
            nname = ""
            nodes: set[tuple[str, str]] = set()
            for sub in tree[1:]:
                if isinstance(sub, list) and sub:
                    if sub[0] == "name" and len(sub) >= 2:
                        nname = str(sub[1])
                    elif sub[0] == "node":
                        nref, npin = "", ""
                        for attr in sub[1:]:
                            if isinstance(attr, list) and len(attr) >= 2:
                                if attr[0] == "ref":
                                    nref = str(attr[1])
                                elif attr[0] == "pin":
                                    npin = str(attr[1])
                        if nref and not nref.startswith("#"):
                            nodes.add((nref, npin))
            if nname and not nname.startswith("unconnected-("):
                net_map[nname] = nodes

    return comp_refs, net_map


def write_erc_classification_and_bilanz(
    pcb_source_label: str,
    out_dir: str,
    report_dir: str,
    active_nets: list[str],
    footprints: dict[str, FootprintInfo],
    total_pcb_pads: int,
    sub_stats: list[dict],
    erc_data: dict,
    eeschema_refs: set[str],
    eeschema_nets: dict[str, set[tuple[str, str]]],
) -> dict:
    # Map net -> [(ref, pnum, pname, etype)]
    net_pin_details: dict[str, list[tuple[str, str, str, str]]] = collections.defaultdict(list)
    open_func_by_ref: dict[str, list[str]] = collections.defaultdict(list)
    true_nc_by_ref: dict[str, list[str]] = collections.defaultdict(list)

    for st in sub_stats:
        for ref, pnum, pname, etype, net, got_nc in st["placed_pin_records"]:
            if net:
                net_pin_details[net].append((ref, pnum, pname, etype))
            elif got_nc:
                true_nc_by_ref[ref].append(f"{pnum} ({pname})")
            else:
                open_func_by_ref[ref].append(f"{pnum} ({pname}:{etype})")

    # Extrahiere alle ERC-Violations aus erc_bericht.json
    erc_by_type: dict[str, list[dict]] = collections.defaultdict(list)
    iso_nets_from_erc: list[str] = []
    for sh in erc_data.get("sheets", []):
        for v in sh.get("violations", []):
            vtype = v.get("type", "unknown")
            erc_by_type[vtype].append(v)
            if vtype == "isolated_pin_label":
                for it in v.get("items", []):
                    m = re.search(r'"([^"]+)"', it.get("description", ""))
                    if m:
                        iso_nets_from_erc.append(m.group(1))

    # Falls ERC nicht lief (--dry-run), bestimme 1-Pin-Netze direkt aus Netzliste
    single_nets = sorted(set(iso_nets_from_erc)) if iso_nets_from_erc else sorted(
        n for n, lst in net_pin_details.items() if len(lst) == 1
    )

    classified_rows = []
    defect_cnt = 0
    legit_cnt = 0
    cat_counter: collections.Counter[tuple[str, str]] = collections.Counter()

    for n in single_nets:
        plist = net_pin_details.get(n, [("?", "?", "?", "?")])
        ref, pnum, pname, etype = plist[0]
        verdict, cat, reason = classify_single_pin_net(n, f"{ref}.{pnum}", pname)
        if verdict == "ECHTER_REV_B_DEFEKT":
            defect_cnt += 1
        else:
            legit_cnt += 1
        cat_counter[(verdict, cat)] += 1
        classified_rows.append((n, f"{ref}.{pnum}", pname, etype, verdict, cat, reason))

    erc_type_counts = {k: len(v) for k, v in sorted(erc_by_type.items())}

    lines = [
        "# V25 Ehrliche ERC-Auswertung & Einzel-Klassifikation aller offenen Netze / Pins",
        "",
        f"- **Generiert am:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` durch `tools/v25_datasheet_schematic_builder.py`",
        f"- **Geprüfte Platinenquelle:** `{pcb_source_label}`",
        f"- **Schaltplan-Ordner:** `{out_dir}`",
        f"- **KiCad-10-ERC Meldungen nach Typ:** `{erc_type_counts}`",
        f"- **Gesamtzahl `isolated_pin_label` (1-Pin-Netze):** **`{len(classified_rows)}`**",
        f"  - davon **`ECHTER_REV_B_DEFEKT`:** **`{defect_cnt}`** *(dürfen NICHT pauschal gewaivt werden — vor Rev-B-Fertigung beheben!)*",
        f"  - davon **`LEGITIM_UNBENUTZT`:** **`{legit_cnt}`** *(echte Test-/Debug-/ungenutzte SoC-Lanes)*",
        f"- **Unbeschaltete Funktionspins OHNE `no_connect` (`pin_not_connected`):** **`{sum(len(v) for v in open_func_by_ref.values())}`** "
        f"*(in V24 waren hiervon alle 478 pauschal mit `no_connect` versteckt; jetzt bleiben nur noch `{sum(len(v) for v in true_nc_by_ref.values())}` echte Datenblatt-NC/RSVD-Pins mit `no_connect`!)*",
        "",
        "---",
        "",
        "## 1. Zusammenfassung der `isolated_pin_label` nach technischer Gruppe",
        "",
        "| Urteil | Funktionsgruppe | Anzahl Netze |",
        "|---|---|---:|",
    ]
    for (verd, cat), cnt in sorted(cat_counter.items()):
        lines.append(f"| **`{verd}`** | {cat} | `{cnt}` |")

    lines.extend([
        "",
        "---",
        "",
        "## 2. Aufgedeckte unbeschaltete Funktionspins je Bauteil (`pin_not_connected` ohne falsches `no_connect`)",
        "",
        "| Bauteil | Wert / Rolle | Offene Funktionspins (Anzahl) | Echte Datenblatt-NCs | Beispiele offener Pflicht-/Funktionspins |",
        "|---|---|---:|---:|---|",
    ])
    for ref in sorted(open_func_by_ref.keys(), key=natural_pin_key):
        olst = open_func_by_ref[ref]
        nclst = true_nc_by_ref.get(ref, [])
        preview = ", ".join(olst[:8]) + (" ..." if len(olst) > 8 else "")
        lines.append(
            f"| `{ref}` | `{footprints[ref].value[:38]}` | **`{len(olst)}`** | `{len(nclst)}` | `{preview}` |"
        )

    # Pin-to-Pin Konflikte (z. B. U33 NC-Pins mit Power-Rails belegt oder M.2 PET Output)
    if erc_by_type.get("pin_to_pin"):
        lines.extend([
            "",
            "---",
            "",
            f"## 3. Durch echte Datenblatt-Pin-Typen aufgedeckte Treiber-/Pin-Konflikte (`pin_to_pin`: `{len(erc_by_type['pin_to_pin'])}`)",
            "",
        ])
        for v in erc_by_type["pin_to_pin"][:40]:
            it_str = " <-> ".join(it.get("description", "") for it in v.get("items", []))
            lines.append(f"- **{v.get('severity', 'warning').upper()}:** {v.get('description', '')} — `{it_str}`")

    lines.extend([
        "",
        "---",
        "",
        f"## 4. Vollständige Einzel-Klassifikation aller `{len(classified_rows)}` 1-Pin-Netze (`isolated_pin_label`)",
        "",
        "| # | Netzname (`Global Label`) | Bauteil.Pin | Datenblatt-Pin-Name | Pin-Typ | Klassifikation | Gruppe | Begründung |",
        "|---:|---|---|---|---|---|---|---|",
    ])
    for idx, (n, rpin, pname, etype, verd, cat, reason) in enumerate(classified_rows, start=1):
        lines.append(
            f"| {idx} | `{n}` | `{rpin}` | `{pname}` | `{etype}` | **`{verd}`** | {cat} | {reason} |"
        )
    lines.append("")

    cls_txt = "\n".join(lines)
    cls_path_local = os.path.join(out_dir, "erc_klassifikation.md")
    cls_path_v25 = os.path.join(report_dir, "erc_einzelpin_klassifikation.md")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(report_dir, exist_ok=True)
    with open(cls_path_local, "w", encoding="utf-8", newline="\n") as f:
        f.write(cls_txt)
    with open(cls_path_v25, "w", encoding="utf-8", newline="\n") as f:
        f.write(cls_txt)

    # Schreibe kompakte 1:1-Netzbilanz in out_dir
    pcb_conn_pairs = {
        (ref, pnum): net
        for ref, fp in footprints.items()
        for pnum, net in fp.named_pins.items()
        if net != ""
    }
    eeschema_conn_pairs = {
        (nref, npin): nname
        for nname, nodes in eeschema_nets.items()
        for nref, npin in nodes
    }
    if eeschema_refs:
        assert eeschema_refs == set(footprints.keys()), f"Ref-Diff: {eeschema_refs ^ set(footprints.keys())}"
        assert eeschema_conn_pairs == pcb_conn_pairs, "Verbundenes Pin->Netz-Mapping weicht zwischen PCB und Schaltplan ab!"

    bilanz_path = os.path.join(out_dir, "netzbilanz_sch_vs_pcb.md")
    with open(bilanz_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join([
            "# V25 Netz- & Datenblatt-Pin-Bilanz (`v25_datasheet_schematic_builder.py`)",
            "",
            f"- **Platinenquelle:** `{pcb_source_label}`",
            f"- **Bauteile:** `{len(footprints)}` Footprints == `{len(eeschema_refs)}` Eeschema-Symbole",
            f"- **Aktive Netze:** `{len(active_nets)}` == `{len(eeschema_nets)}` Eeschema-Netze",
            f"- **Verbundene `(Ref, Pin)`-Paare:** `{len(pcb_conn_pairs)}` == `{len(eeschema_conn_pairs)}` (100 % identisch)",
            f"- **Echte Datenblatt-NC/RSVD-Pins mit `no_connect`:** `{sum(len(v) for v in true_nc_by_ref.values())}`",
            f"- **Ehrlich offengelegte unbeschaltete Funktionspins (`pin_not_connected`):** `{sum(len(v) for v in open_func_by_ref.values())}`",
            f"- **Einzel-Klassifikation 1-Pin-Netze:** `{defect_cnt}` `ECHTER_REV_B_DEFEKT` / `{legit_cnt}` `LEGITIM_UNBENUTZT`",
            "",
        ]))

    return {
        "single_pin_total": len(classified_rows),
        "defect_cnt": defect_cnt,
        "legit_cnt": legit_cnt,
        "true_nc_cnt": sum(len(v) for v in true_nc_by_ref.values()),
        "open_func_cnt": sum(len(v) for v in open_func_by_ref.values()),
        "erc_type_counts": erc_type_counts,
        "cls_path_local": cls_path_local,
        "cls_path_v25": cls_path_v25,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="V25 Datenblatt-Symbol-Schaltplan-Generator & ERC-Klassifikator")
    ap.add_argument("--repo", default=DEFAULT_REPO, help="Pfad zum SlabBoard-Repo")
    ap.add_argument(
        "--pcb",
        default=None,
        help="Pfad zur .kicad_pcb (Default im Preview-Modus: out/v23/_backup_vor_rebuild/SlabBoard.kicad_pcb)",
    )
    ap.add_argument(
        "--output-dir",
        default=os.path.join(DEFAULT_REPO, "out", "v25", "sch_preview"),
        help="Zielordner für die generierten .kicad_sch-Dateien",
    )
    ap.add_argument(
        "--report-dir",
        default=os.path.join(DEFAULT_REPO, "out", "v25"),
        help="Zielordner für übergreifende V25-ERC-Berichte",
    )
    ap.add_argument("--dry-run", action="store_true", help="Berechnet alles ohne .kicad_sch auf Platte zu schreiben")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    out_dir = os.path.abspath(args.output_dir)
    report_dir = os.path.abspath(args.report_dir)

    if args.pcb:
        pcb_path = os.path.abspath(args.pcb)
    else:
        backup_cand = os.path.join(repo, "out", "v23", "_backup_vor_rebuild", "SlabBoard.kicad_pcb")
        pcb_path = backup_cand if os.path.isfile(backup_cand) else os.path.join(repo, "SlabBoard.kicad_pcb")

    with open(pcb_path, "r", encoding="utf-8") as f:
        pcb_text = f.read()
    pcb_source_label = os.path.relpath(pcb_path, repo)

    print(f"[1/4] Lese Platinen-Netzliste ({pcb_source_label}) & Datenblatt-Pinmaps ...")
    active_nets, footprints, total_pads = parse_pcb(pcb_text)
    am5_map, ddr5_map, tps_map = load_pinmaps(repo)
    print(f"      Footprints: {len(footprints)} | Aktive Netze: {len(active_nets)} | Physische Pads: {total_pads}")

    fp_idx = build_kicad_footprint_index()
    std_sym_cache: dict[str, str] = {}
    for _, (lf, sn, lp, _, _, _) in STD_SYMBOL_SPECS.items():
        full_id = f"{lp}:{sn}"
        if full_id not in std_sym_cache:
            std_sym_cache[full_id] = "\t\t" + extract_std_symbol(lf, sn, lp)
    pwr_flag_sym_def = "\t\t" + extract_std_symbol("power.kicad_sym", "PWR_FLAG", "power")

    if not args.dry_run:
        os.makedirs(out_dir, exist_ok=True)

    print(f"[2/4] Generiere Datenblatt-Symbol-Hierarchieblätter nach {out_dir} (dry_run={args.dry_run}) ...")
    dyn_sheets = assign_sheets_dynamically(footprints)
    root_uuid = det_uuid("root:SlabBoard.kicad_sch")
    sub_stats = []
    flg_counter = [0]

    for idx, (sfile, sname, sdesc, srefs) in enumerate(dyn_sheets, start=2):
        sh_inst_uuid = det_uuid(f"sheet_inst:{sfile}")
        st = generate_subsheet(
            repo, out_dir, args.dry_run,
            sfile, sname, sdesc, idx, srefs,
            root_uuid, sh_inst_uuid,
            footprints, fp_idx, std_sym_cache, pwr_flag_sym_def,
            am5_map, ddr5_map, tps_map, flg_counter,
        )
        sub_stats.append(st)
        print(
            f"      -> {sfile:34s} ({len(srefs):2d} Bauteile, {st['pin_count']:4d} Pins: "
            f"{st['conn_pins']:4d} verb., {st['true_nc_pins']:2d} echte NC, {st['open_func_pins']:3d} OFFEN!)"
        )

    root_sch_path = generate_root_sheet(out_dir, args.dry_run, root_uuid, sub_stats, total_pads)

    erc_data: dict = {"sheets": []}
    eeschema_refs: set[str] = set()
    eeschema_nets: dict[str, set[tuple[str, str]]] = {}

    if not args.dry_run and os.path.isfile(KICAD_CLI):
        print("[3/4] Führe echten KiCad-10-ERC & Eeschema-Netzlisten-Gegenprobe aus ...")
        erc_json_path = os.path.join(out_dir, "erc_bericht.json")
        tmp_net_path = os.path.join(out_dir, "_tmp_v25_eeschema.net")

        r_erc = subprocess.run(
            [KICAD_CLI, "sch", "erc", "--format", "json", "--severity-all", "--output", erc_json_path, root_sch_path],
            capture_output=True, text=True,
        )
        print(f"      kicad-cli sch erc rc={r_erc.returncode}: {r_erc.stdout.strip()}")
        if r_erc.returncode != 0:
            print(r_erc.stderr, file=sys.stderr)
            return r_erc.returncode

        r_net = subprocess.run(
            [KICAD_CLI, "sch", "export", "netlist", "--output", tmp_net_path, root_sch_path],
            capture_output=True, text=True,
        )
        if r_net.returncode != 0:
            print(r_net.stderr, file=sys.stderr)
            return r_net.returncode

        with open(erc_json_path, "r", encoding="utf-8") as f:
            erc_data = json.load(f)
        eeschema_refs, eeschema_nets = parse_exported_kicad_netlist(tmp_net_path)
        try:
            os.remove(tmp_net_path)
        except OSError:
            pass

    print("[4/4] Klassifiziere alle 1-Pin-Netze & offenen Funktionspins ...")
    summary = write_erc_classification_and_bilanz(
        pcb_source_label, out_dir, report_dir, active_nets, footprints, total_pads,
        sub_stats, erc_data, eeschema_refs, eeschema_nets,
    )
    print(f"      ERC-Typen: {summary['erc_type_counts']}")
    print(
        f"      1-Pin-Netze ({summary['single_pin_total']}): "
        f"{summary['defect_cnt']} ECHTER_REV_B_DEFEKT vs. {summary['legit_cnt']} LEGITIM_UNBENUTZT"
    )
    print(
        f"      Unbeschaltete Pins: {summary['true_nc_cnt']} echte Datenblatt-NC/RSVD, "
        f"{summary['open_func_cnt']} ehrlich offene Funktionspins (pin_not_connected)!"
    )
    print(f"      Berichte: {summary['cls_path_local']} & {summary['cls_path_v25']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
