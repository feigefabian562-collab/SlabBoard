# -*- coding: utf-8 -*-
"""bom/bom.csv sauber schreiben (korrektes CSV-Quoting, deutsche Kommas in Werten)."""
import csv, os

ROOT = r"."
OUT = os.path.join(ROOT, "bom", "bom.csv")

H = ["refs", "value", "footprint", "qty", "mpn", "unit_price_eur", "source", "note"]
R = [
 ["U1", "AM5 LGA1718 Sockel + ILM + Backplate", "Slab:AM5_LGA1718", 1, "Lotes AZIF0002-P00*C / AHSK0001-P001C", "offen", "https://kaztech.jp/wp-content/uploads/2024/05/Lotes-socket-introduction_E1_230131-1.pdf", "Sockelbestückung nur auf Anfrage"],
 ["U2", "SVI3-Controller 8 Phasen", "PG-VQFN-40 5x5", 1, "XDPE19283E-0000 (Ersatz: XDPE19283B0000XUMA1)", "5.67", "https://www.digikey.at/en/products/detail/infineon-technologies/XDPE19283B0000XUMA1/21676010", "Preis der B-Version, E-Version anfragen"],
 ["Q1 Q2 Q3 Q4 Q5 Q6", "Power Stage 70 A", "Slab_PowerStage_5x6_PH (TDA21490)", 6, "TDA21490AUMA1", "offen", "https://www.mouser.com/datasheet/2/196/infn_s_a0011580737_1-2271442.pdf", "Footprint fehlt (Infineon-Package-Zeichnung)"],
 ["Q7 Q8 Q9 Q10 Q11 Q12 Q13 Q16", "MOSFETs Lader/Eingang 30-40 V", "Vishay_PowerPAK_1212-8_Single", 8, "offen (Vishay PowerPAK 1212-8)", "offen", "research/parts.md", "Typen nach Schaltplan"],
 ["U3", "USB-Hub 4 Ports 10 Gbit/s", "QFN-76 9x9", 1, "VL822 (Ersatz: USB5744)", "2.95", "https://www.lcsc.com/product-detail/C2841047.html", "USD, LCSC out of stock"],
 ["U4", "HDMI-2.1-Redriver 12 Gbit/s", "WQFN-40 6x4", 1, "TDP2004", "offen", "https://www.ti.com/product/TDP2004", ""],
 ["U5", "SPI-Flash 32 MB 1,8 V", "SOIC-8", 1, "W25Q256JW oder MX25U25673G", "offen", "https://docs.dasharo.com/unified/msi/recovery/", "Spannung am MSI-Board messen"],
 ["U6", "EC (Platzhalter-Footprint)", "Slab_IC_10x10_PH", 1, "Microchip MEC1723", "offen", "research/parts.md", "Gehäuse/Footprint klären"],
 ["U7", "Audio-Codec (offen)", "QFN-48 6x6", 1, "offen", "offen", "research/parts.md", ""],
 ["U8", "USB-PD-Senke", "QFN-24 4x4", 1, "AP33772S", "offen", "https://diodes.com/part/view/AP33771C", ""],
 ["U9", "Akkuanzeige", "TSSOP-14", 1, "BQ34Z100-R2", "offen", "research/parts.md", ""],
 ["U10", "Lader", "WQFN-36 4x5", 1, "BQ25770G", "offen", "research/parts.md", ""],
 ["U12", "10GbE-Chip (Platzhalter)", "Slab_IC_9x9_PH", 1, "Realtek RTL8127", "offen", "research/parts.md", "LAN-Entscheidung offen"],
 ["U13", "USB4-PD", "VQFN-48 6x6", 1, "TPS65994AD", "offen", "research/parts.md", ""],
 ["U22", "5-V-Schalter vorn", "Texas_DRB0008A", 1, "TPS2556", "offen", "research/parts.md", ""],
 ["U24", "USB-C-Front CC-Logik/Weiche", "Texas_RNH0030A_WQFN-30-1EP_2.5x4.5mm_P0.4mm_EP1.2x3.2mm", 1, "HD3SS3220", "offen", "research/parts.md", ""],
 ["J1", "DDR5 SO-DIMM Kanal A (4,0 mm)", "Slab:Slab_DDR5_SODIMM_262_Amphenol_10157422_B", 1, "10157422-002RHLF", "offen", "https://www.digikey.at/en/products/detail/amphenol-cs-fci/10157422-002RHLF/17839062", "LCSC ca. 33,35 CNY"],
 ["J2", "DDR5 SO-DIMM Kanal B (8,0 mm)", "Slab:Slab_DDR5_SODIMM_262_Amphenol_10157422_B", 1, "10162981* (8 mm RVS – prüfen)", "offen", "https://www.amphenol-cs.com", "Entscheidung Fabian (STATUS.md Frage 7)"],
 ["J3", "OCuLink 4i", "Slab:Slab_OCuLink_4i_Amphenol_G14A421211112HR", 1, "G14A421211112HR", "3.44", "https://www.digikey.at/en/products/detail/amphenol-cs-commercial-products/G14A421211112HR/17075957", ""],
 ["J4 J5", "M.2 M-Key Sockel 2280", "TE_M.2_M_2x38-1MP_P0.5mm", 2, "offen (TE)", "offen", "lib/footprint_review.md", ""],
 ["J6", "M.2 E-Key Sockel 2230", "TE_M.2_E_2x38-1MP_P0.5mm", 1, "offen (TE)", "offen", "lib/footprint_review.md", ""],
 ["J7 J9", "USB-C Buchse", "USB_C_Receptacle_Amphenol_12401610E4-2A", 2, "Amphenol 12401610E4-2A", "offen", "research/parts.md", ""],
 ["J10 J12 J13 J14", "USB-A Buchse", "USB_A_Receptacle_XKB_U231-091N-4BLRA00-S", 4, "offen (XKB)", "offen", "research/parts.md", ""],
 ["J11", "Kopfhörer 3,5 mm", "Jack_3.5mm_CUI_SJ-3524-SMT_Horizontal", 1, "offen", "offen", "", ""],
 ["J15", "HDMI Buchse", "HDMI_A_Molex_208658-1001_Horizontal", 1, "Molex 208658-1001", "offen", "research/parts.md", ""],
 ["J16", "RJ45 10GbE (Platzhalter)", "Slab_RJ45_10G_PH", 1, "offen", "offen", "", "LAN-Entscheidung"],
 ["J17", "Lüfteranschluss 4-pol", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 1, "JST SM04B-SRSS-TB", "offen", "", ""],
 ["J18", "RTC-Akku 2-pol", "JST_SH_BM02B-SRSS-TB_1x02-1MP_P1.00mm_Vertical", 1, "JST BM02B-SRSS-TB", "offen", "", ""],
 ["J19", "Akku 6-pol", "Molex_Pico-Lock_205338-0006_1x06-1MP_P2.00mm_Horizontal", 1, "Molex 205338-0006", "offen", "", ""],
 ["J22", "Display-Dock 25-pol", "JAE_FF0825SA1_2Rows-25Pins_P0.40mm_Horizontal", 1, "JAE FF0825SA1", "offen", "research/parts.md", "Pogo-Baugruppe im Gehäuse"],
 ["BT1", "Akku 3S1P 11,1 V ca. 17 Wh", "Slab_Battery_3S_PH", 1, "offen (Zellen + PCM)", "offen", "research/v6_akku.md", ""],
 ["Y1", "48 MHz Quarz", "Crystal_SMD_3225-4Pin_3.2x2.5mm", 1, "offen", "offen", "", ""],
 ["Y2", "32,768 kHz Quarz", "Crystal_SMD_2012-2Pin_2.0x1.2mm", 1, "offen", "offen", "", ""],
 ["L1 L2 L3 L4 L5 L6", "160 nH 6 Phasen", "L_Coilcraft_XAL7030-161", 6, "XAL7030-161", "offen", "", ""],
 ["L8", "2,2 uH Lader", "L_Coilcraft_XAL7070-XXX", 1, "offen", "offen", "", ""],
 ["R1 R2 R3", "5 mR Shunt", "R_2512_6332Metric", 3, "offen (5 mR 1 %)", "offen", "", ""],
 ["SW1", "Einschalter", "SW_SPST_EVQP7A", 1, "Panasonic EVQP7A", "offen", "", ""],
 ["SW2", "Service-Schalter", "SW_SPST_PTS810", 1, "PTS810", "offen", "", ""],
 ["C1 C2 C3 C74 C75 C76", "22 uF 25 V", "C_1206_3216Metric", 6, "offen", "0.15", "geschätzt", ""],
 ["C70 C71 C72", "10 uF 50 V", "C_1206_3216Metric", 3, "offen", "0.20", "geschätzt", ""],
 ["C30 C31 C60 C61 C100-C107 C110-C117", "220 nF 0201", "C_0201_0603Metric", 20, "offen", "0.02", "geschätzt", ""],
 ["C40-C43 C50-C53", "220 nF 0201 USB4-TX", "C_0201_0603Metric", 8, "offen", "0.02", "geschätzt", ""],
 ["D1", "TVS 30 V", "D_SMB", 1, "SMBJ30A", "0.35", "geschätzt", ""],
 ["R4", "33,2 kΩ 1 % (ILIM 3 A)", "R_0603_1608Metric", 1, "33k2 1 % 0603", "0.02", "geschätzt", "TPS2556 Stromgrenze"],
 ["J23", "Power-Eingang 2x5 (vom PWR-Board)", "PinHeader_2x05_P2.54mm_Vertical", 1, "2x5 Stiftleiste 2,54 mm", "0.20", "geschätzt", "VSYS/5V/3V3/GND"],
 ["R5", "100 kΩ (FAULT-Pull-up)", "R_0603_1608Metric", 1, "100k 0603", "0.02", "geschätzt", "auf +3V3"],
 ["R6", "1 MΩ (BAT-Teiler oben)", "R_0603_1608Metric", 1, "1M 0603", "0.02", "geschätzt", "BQ34Z100"],
 ["R7", "100 kΩ (BAT-Teiler unten)", "R_0603_1608Metric", 1, "100k 0603", "0.02", "geschätzt", "BQ34Z100"],
 ["R8 R9", "10 kΩ (I2C-Pull-ups)", "R_0603_1608Metric", 2, "10k 0603", "0.02", "geschätzt", "I2C3 auf +3V3"],
 ["C7", "100 nF (REGIN)", "C_0603_1608Metric", 1, "100n 0603", "0.02", "geschätzt", "BQ34Z100"],
 ["C8", "1 uF (REG25)", "C_0603_1608Metric", 1, "1u 0603", "0.03", "geschätzt", "BQ34Z100"],
 ["TH1", "NTC 10k B3435 (Pack)", "R_0805_2012Metric", 1, "NTC 10k 0805", "0.15", "geschätzt", "Akku-Temperatur"],
 ["C9 C10", "100 nF (VCC33/VDD5 U24)", "C_0603_1608Metric", 2, "100n 0603", "0.02", "geschätzt", "HD3SS3220"],
 ["R10", "200 kΩ (DIR-Pull-up)", "R_0603_1608Metric", 1, "200k 0603", "0.02", "geschätzt", "HD3SS3220"],
 ["R11", "900 kΩ (VBUS_DET)", "R_0603_1608Metric", 1, "900k 0603", "0.02", "geschätzt", "HD3SS3220"],
 ["TP1-TP9", "Testpunkte D1,5 (Service + PWR)", "TestPoint_Pad_D1.5mm", 9, "Testpoint", "0.05", "geschätzt", ""],
 ["H1 H2", "M2,5-Befestigung 2,7 mm", "MountingHole_2.7mm_M2.5_Pad_Via", 2, "mechanisch", "0.10", "geschätzt", ""],
 ["H3 H4 H5 H6", "M4-Backplate-Bohrung 4,3 mm", "MountingHole_4.3mm_M4", 4, "0.00", "gebohrt", "", ""],
 ["H7 H8", "M2-Bolzen M.2", "MountingHole_2.2mm_M2", 2, "mechanisch", "0.10", "geschätzt", ""],
 ["H9", "Wuerth WA-SMSI M2 1,5 mm", "Mounting_Wuerth_WA-SMSI-M2_H1.5mm_9774015243", 1, "Wuerth 9774015243", "0.60", "geschätzt", ""],
 ["M1 M2", "SSD-Karten (3D-Referenz)", "Slab_M2_2280_Card", 2, "DNP", "0", "", "nicht bestellen"],
 ["M3", "WLAN-Karte (3D-Referenz)", "Slab_M2_2230_Card", 1, "DNP", "0", "", "nicht bestellen"],
]

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(H)
    for r in R:
        assert len(r) == len(H), r
        w.writerow(r)

# Validierung
rows = list(csv.reader(open(OUT, encoding="utf-8")))
bad = [(i + 1, len(x)) for i, x in enumerate(rows) if len(x) != len(H)]
print("geschrieben:", OUT, "| Datenzeilen:", len(rows) - 1, "| Spaltenfehler:", bad if bad else "keine")
print("Summe qty:", sum(int(x[3]) for x in rows[1:]))
print("offene Preise:", sum(1 for x in rows[1:] if x[5] == "offen"))

