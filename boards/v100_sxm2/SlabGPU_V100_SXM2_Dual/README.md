> [!CAUTION]
> ⛔ STOPP - NICHT BESTELLEN / LEBENSGEFAHR FÜR GPU-MODUL (V22 DEFEKT, Neubau durch tool in `boards/v24_tool/`)

# [GESPERRT] SlabGPU_V100_SXM2_Dual (V22 Altbestand - DEFEKT)

Diese Platine ist **elektrisch lebensgefährlich für NVIDIA Tesla V100 SXM2-Module** und darf unter keinen Umständen gefertigt oder bestückt werden (siehe `docs/tool_v24/PRUEFUNG_V100_BOARDS_V22.md` §1 & §3):
- Erfundene und gespiegelte SXM2-Pinbelegung auf beiden Sockeln → **−12 V Verpolung** beider GPU-Module und direkter **Kurzschluss `+12V` ↔ `GND`**.
- 0 von 192 NVLink-Verbindungen verdrahtet, kein PCIe-Switch, durchgebohrte `GPU0_SDA` / `GPU1_SDA`-Leitungen an den OCuLink-NPTHs.
- Das alte Fertigungs-ZIP wurde nach `../_ARCHIV_DEFEKT_NICHT_BESTELLEN/` verschoben. Der korrekte Neubau entsteht in `boards/v24_tool/`.
