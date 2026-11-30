# Project Slab (SlabBoard)

An open-source modular AMD AM5 home PC that can grow into a small local-AI and GPU compute cluster.

> **Work in progress. Do not order any of these PCBs yet.** Several boards are still going through Rev-B electrical fixes and schematic verification.

## Where to Look First

- [`SlabBoard.kicad_pcb`](SlabBoard.kicad_pcb) — AM5 mainboard PCB layout
- [`sch/`](sch/) — eight-sheet hierarchical mainboard schematics
- [`pwr/SlabPWR.kicad_pcb`](pwr/SlabPWR.kicad_pcb) — SlabPWR 48 V power delivery board
- [`tools/v25_strict_repo_check.py`](tools/v25_strict_repo_check.py) — automated repository and hardware verification
- [`tools/v24_si_stackup_calc.py`](tools/v24_si_stackup_calc.py) — signal-integrity and stackup calculator
- [`sim/`](sim/) — SPICE fail-safe and thermal simulations

## Hardware Preview

![Slab enclosure render](media/slab_enclosure.png)

| ![SlabBoard AM5 mainboard](media/slabboard_pcb.png) | ![SlabPWR power board](media/slabpwr_3d.png) | ![EPYC lane backplane](media/epyc_backplane_3d.png) |
|:---:|:---:|:---:|
| SlabBoard AM5 mainboard (KiCad 3D view) | SlabPWR auxiliary power board | EPYC lane backplane for multi-GPU setups |

## Overview

Project Slab is a compact, repairable home PC built around a custom chipsetless AMD AM5 mainboard (157.1 x 119.1 mm). The CPU, memory and storage are all replaceable: the board uses a standard AM5 socket, two DDR5 SO-DIMM slots and two M.2 2280 slots, and adds USB4 and OCuLink for external expansion.

The board sits in a thin CNC-machined aluminum enclosure. Several units can be stacked and linked into a small home cluster. Expansion boards cover NVIDIA V100 SXM2 carriers and docks, an EPYC multi-GPU backplane, and are meant to support other GPUs later.

## Repository Structure

- `SlabBoard.kicad_*`: Main AM5 mainboard KiCad project
- `sch/`: Hierarchical mainboard schematics
- `boards/`: Expansion boards (docks, EPYC backplane, power modules, V100 carriers)
- `pwr/`: Auxiliary 5-rail power board (SlabPWR)
- `cad/`: Enclosure models (STL/STEP)
- `blender/`: Render scenes and scripts
- `media/`: Images used in this README
- `bom/`: Bills of materials
- `sim/`: Power fail-safe and thermal simulation scripts
- `lib/`, `data/`: Custom footprints, 3D models and pinout tables
- `pcb/`, `tools/`: Layout, verification and build scripts
- `software/slab_cluster_setup/`: Cluster setup scripts

## Getting Started

Open `SlabBoard.kicad_pro` in KiCad 10. The project `fp-lib-table` loads the custom footprints from `${KIPRJMOD}/lib/Slab.pretty` automatically.

To run the supercapacitor hold-up simulation and an electrical rules check from the command line:

```
python sim/failsafe_sim.py
kicad-cli sch erc SlabBoard.kicad_sch
```

## Important Notes

- The older V100 carrier boards in `boards/v100*` have known pinout errors. They are kept for reference only and should not be manufactured.
- Rev-B electrical fixes on the mainboard (DDR5, M.2 and USB4 routing, footprint updates) and DRC/ERC cleanup on the companion boards are still in progress.

## License

Apache License 2.0. See [LICENSE](LICENSE).
