# -*- coding: utf-8 -*-
"""A6 – Verifikation der IC-Netzzuweisungen: pro IC Pad->Netz + Plausibilitaetschecks."""
import pcbnew, os, re
from collections import defaultdict

ROOT = r"."
board = pcbnew.LoadBoard(os.path.join(ROOT, "SlabBoard.kicad_pcb"))

# Erwartete Pinbelegungen (aus den Datenblaettern, Runde 41-52)
EXPECT = {
    "U22": {  # TPS2556
        "1": "GND", "2": "+5V", "3": "+5V", "4": "GND", "5": "ILIM",
        "6": "+5V_USBA_R", "7": "+5V_USBA_R", "8": "FAULT_L", "9": "GND",
    },
    "U9": {  # BQ34Z100-R2
        "1": "GND", "2": "GND", "3": "GND", "4": "BAT_DIV", "5": "VSYS",
        "6": "VSYS", "7": "REG25", "8": "GND", "9": "BAT_N", "10": "GND",
        "11": "TS_NTC", "13": r"SMBUS1_SCL__I2C3_SCL__I3C3_SCL__AGPIO19",
        "14": r"SMBUS1_SDA__I2C3_SDA__I3C3_SDA__AGPIO20",
    },
    "U24": {  # HD3SS3220
        "1": "F_CC2", "2": "F_CC1", "3": "GND", "4": "GND", "5": "VBUS_DET_F",
        "8": "+3V3", "11": "DIR_L", "12": "GND", "13": "GND", "22": "GND",
        "23": "GND", "24": "+5V", "30": "GND", "31": "GND",
    },
    "U8": {  # AP33772S
        "1": "ISEN_P", "3": "GND", "4": "USBC_I2C_SDA", "5": "USBC_I2C_SCL",
        "6": "PD_FLIP", "8": "PD_LED", "9": "PD_INT", "12": "PD_V18",
        "13": "PD_NTC", "15": "PD_IFB", "16": "PDIN_CC2", "17": "PDIN_CC1",
        "20": "V5V_PD", "22": "VBUS_IN", "23": "PD_PWR_EN", "24": "VBUS_IN", "25": "GND",
    },
    "U4": {  # TDP2004
        "1": "GND", "6": "HDMI_PD", "9": "HDMI_D2_N", "10": "HDMI_D2_P",
        "12": "HDMI_CLK_N", "13": "HDMI_CLK_P", "16": "HDMI_D1_N", "17": "HDMI_D1_P",
        "19": "HDMI_D0_N", "20": "HDMI_D0_P", "14": "+3V3", "15": "+3V3",
        "34": "+3V3", "35": "+3V3", "22": "GND", "23": "GND", "24": "GND",
        "25": "GND", "26": "HDMI_SCL", "27": "HDMI_SDA",
    },
}

fails = 0
lines = ["# A6 – Verifikation der IC-Netzzuweisungen", ""]
for ref, exp in EXPECT.items():
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        lines.append("- **%s fehlt**" % ref)
        fails += 1
        continue
    actual = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}
    lines.append("## %s – %s" % (ref, fp.GetValue()[:50]))
    lines.append("")
    lines.append("| Pad | erwartet | ist | Status |")
    lines.append("|---|---|---|---|")
    for pad, want in sorted(exp.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 999):
        got = actual.get(pad, "")
        ok = got == want
        if not ok:
            fails += 1
        lines.append("| %s | %s | %s | %s |" % (pad, want, got or "–", "✔" if ok else "✘"))

with open(os.path.join(ROOT, "sch", "verify_ic_nets.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n\n**Abweichungen: %d**\n" % fails)
print("Abweichungen:", fails)
print("Bericht: sch/verify_ic_nets.md")
