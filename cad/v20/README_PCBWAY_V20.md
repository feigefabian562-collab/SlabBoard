# SlabBoard V20 (Konzept C - Sculpted Rear-Step Shoulder) · 12 Manifold-STLs für PCBWay / JLCPCB

Stand: **V20 Final (2026-11-23)** · Alle **12 STL- & OBJ-Dateien** in `cad/v20/` sind automatisiert mit Blender 4.4.3 auf **100 % geschlossene, druckbare Mesh-Geometrie** (`is_manifold: true`, `non_manifold_edges: 0`, `non_manifold_verts: 0`, Maßstab **1:1 in Millimetern**) verifiziert (siehe [`stl_verification_report.json`](stl_verification_report.json)).

---

## 1. Konzept C („Sculpted Rear-Step Shoulder“) - Formschlüssiges Puzzleteil-Stapeln

- **2,6 mm abgesetzte 45°-CNC-Rückschulter (`y = +33,5..+62,5 mm`, 29 mm tief):** Über die gesamte Breite von `Slab V20`, `Slab Max V20` und `Slab Mini V20` verläuft hinten eine markante, stufig gefaste dunkle Satin-Terrasse (`#16181D`) mit bündiger Ton-in-Ton Metall-Schutzklappe über dem vergoldeten `SlabLink_V17` (`cy = +48,0 mm`, 0 lose Teile!).
- **2,45 mm integrale Formschluss-Gegenlippe am Boden (`Slab_V20_Bodenplatte`, `Slab_Max_V20_Unterteil`):** Beim Stapeln greift die hintere Gegenlippe jedes oberen Moduls verdrehsicher mit `0,15 mm` Präzisionsspiel in die `2,6 mm` Rückschulter des unteren Slabs (bzw. in die passende Formschluss-Rinne von `SlabDock V20` und beiden `GPU-Docks`).
- **0 sichtbare Schrauben oben/vorn/seitlich (0 Snap-Fit-Clips):** 100 % von unten verschraubt (`M3 DIN 7991` Senkkopf unter bündigen Gummifüßen → blinde `Ruthex M3` im Oberteil).
- **0,000-mm Sync zu den realen `65,89 mm` V100-SXM2-PCBs (`#65/#73/#76`):** `Single` (`(-3,5, -9,0)`, M3 `±76/±46`), `Dual` (`(-18, ±43)`, M3 `±91,5/±81,5`, `(-91,5, 0)`, `(91,5, -68)`), `SlabMax` (`(-18, -8,5)`, M3 `±88,0/±49,0`).

---

## 2. Alle 12 verifizierten STLs (`cad/v20/`)

| # | STL-Datei (`.obj` liegt bei) | Außenmaße (mm) | Volumen (cm³) | Manifold (`nm=0`) |
|---:|---|---:|---:|:---:|
| 1 | `Slab_V20_Bodenplatte.stl` (inkl. 2,45 mm Formschluss-Lippe) | `206,0 × 125,0 × 6,45` | 66,60 | ✅ |
| 2 | `Slab_V20_Deckel.stl` (2,6 mm 45°-Rückschulter) | `206,0 × 125,0 × 18,0` | 129,81 | ✅ |
| 3 | `Slab_Mini_V20_Bodenplatte.stl` | `128,0 × 125,0 × 4,0` | 35,17 | ✅ |
| 4 | `Slab_Mini_V20_Deckel.stl` (Konzept-C Rückschulter) | `128,0 × 125,0 × 28,0` | 95,28 | ✅ |
| 5 | `SlabDock_V20_Unterteil.stl` | `218,0 × 137,0 × 9,0` | 80,60 | ✅ |
| 6 | `SlabDock_V20_Oberteil.stl` (2,6 mm Formschluss-Rinne) | `218,0 × 137,0 × 7,0` | 122,81 | ✅ |
| 7 | `Slab_Max_V20_Unterteil.stl` (inkl. 2,45 mm Lippe, `±88/±49`) | `206,0 × 125,0 × 28,45` | 116,26 | ✅ |
| 8 | `Slab_Max_V20_Oberteil.stl` (2,6 mm Rückschulter) | `206,0 × 125,0 × 28,0` | 152,29 | ✅ |
| 9 | `GPU_Dock_Single_V20_Unterteil.stl` (`(-3,5, -9,0)` Sync) | `236,0 × 172,0 × 32,0` | 182,04 | ✅ |
| 10 | `GPU_Dock_Single_V20_Oberteil.stl` (45°-Mulde + Rinne) | `236,0 × 172,0 × 29,2` | 228,91 | ✅ |
| 11 | `GPU_Dock_Dual_V20_Unterteil.stl` (`(-18, ±43)` Sync) | `246,0 × 218,0 × 40,0` | 248,20 | ✅ |
| 12 | `GPU_Dock_Dual_V20_Oberteil.stl` (45°-Mulde + Rinne) | `246,0 × 218,0 × 33,2` | 316,15 | ✅ |

- **Fertigung:** **MJF PA12 Nylon Black (Vapor-Smoothed)** oder **CNC Alu 6061-T6 (Type III Matte Black `#111215` + Satin `#16181D`)** · Einheit **mm**, Toleranz `±0,2 mm` · Ruthex `M3×5,7` / `M3S×4,0` · intern ausschließlich `Noctua chromax.black` + schwarz eloxierte 1U-Kühler.
- **Blender-Master & 11 Studio-/Desk-Renders (`2560 × 1440`):** `blender/v20_cases/Slab_V20_ConceptC.blend` & `out/v20/parts/V20_01`..`V20_11_*.png`.
