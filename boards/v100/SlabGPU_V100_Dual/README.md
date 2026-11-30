> [!CAUTION]
> ⛔ STOPP - NICHT BESTELLEN / LEBENSGEFAHR FÜR GPU-MODUL (V22 DEFEKT, Neubau durch tool in `boards/v24_tool/`)

# [GESPERRT] SlabGPU_V100_Dual (PCIe-Karten-Dock Dual, V22 Altbestand - DEFEKT)

Diese Platine ist **elektrisch defekt** und darf nicht bestellt werden (siehe `docs/tool_v24/PRUEFUNG_V100_BOARDS_V22.md` §1, §3.6 & §3.7):
- OCuLink-Haltestift-NPTHs bohren **`PERST#`** (`J2`) und **`SCL1`** (`J12`) auf `B.Cu` durch (`hole_clearance` war auf `ignore`).
- PCIe-Lanes und Seitenbandsignale am OCuLink gegeneinander vertauscht.
- Das alte Fertigungs-ZIP wurde nach `../_ARCHIV_DEFEKT_NICHT_BESTELLEN/` verschoben. Neubau in `boards/v24_tool/`.
