> [!CAUTION]
> ⛔ STOPP - NICHT BESTELLEN / LEBENSGEFAHR FÜR GPU-MODUL (V22 DEFEKT, Neubau durch tool in `boards/v24_tool/`)

# [GESPERRT] SlabMax_V100_SXM2 (V22 Altbestand - DEFEKT)

Diese Platine ist **elektrisch lebensgefährlich für ein NVIDIA Tesla V100 SXM2-Modul** und darf unter keinen Umständen gefertigt oder bestückt werden (siehe `docs/tool_v24/PRUEFUNG_V100_BOARDS_V22.md` §1 & §3):
- Gleicher fehlerhafter Baustein `sxm2_unit.py` → **−12 V Verpolung** des GPU-Moduls und direkter **Kurzschluss `+12V` ↔ `GND`**.
- OCuLink-NPTH bohrt `GPU0_SDA` auf `B.Cu` durch; AC-Koppelkondensatoren und `PWR_EN` fehlen.
- Das alte Fertigungs-ZIP wurde nach `../_ARCHIV_DEFEKT_NICHT_BESTELLEN/` verschoben. Der korrekte Neubau (`SlabGPU S1`) entsteht in `boards/v24_tool/`.
