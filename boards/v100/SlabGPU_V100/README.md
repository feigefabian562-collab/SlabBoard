> [!CAUTION]
> ⛔ STOPP - NICHT BESTELLEN / LEBENSGEFAHR FÜR GPU-MODUL (V22 DEFEKT, Neubau durch tool in `boards/v24_tool/`)

# [GESPERRT] SlabGPU_V100 (PCIe-Karten-Dock Single, V22 Altbestand - DEFEKT)

Diese Platine ist **elektrisch defekt** und darf nicht bestellt werden (siehe `docs/tool_v24/PRUEFUNG_V100_BOARDS_V22.md` §1, §3.6 & §3.7):
- OCuLink-Haltestift-NPTH bohrt **`PERST#`** auf `B.Cu` durch (`hole_clearance` war auf `ignore`).
- PCIe-Lanes und Seitenbandsignale am OCuLink gegeneinander vertauscht (mit keinem Kabeltyp gleichzeitig funktionsfähig).
- Keine Eingangssicherung, 3,3-V-LDO überhitzt unter Last.
- Das alte Fertigungs-ZIP wurde nach `../_ARCHIV_DEFEKT_NICHT_BESTELLEN/` verschoben. Neubau in `boards/v24_tool/`.
