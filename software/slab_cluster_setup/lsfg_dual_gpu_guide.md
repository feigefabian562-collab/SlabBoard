# Lossless Scaling 3.1 - Dual-GPU Frame Generation Guide (SlabBoard 780M + OCuLink eGPU)

## Warum das funktioniert
Im Dual-GPU-Modus rendert die **OCuLink-eGPU** das Spiel zu 100 % nativ, während die im Ryzen 7 PRO 8700GE integrierte **AMD Radeon 780M** ausschließlich die **LSFG 3.1 Frame Generation (2×/3×)** berechnet und das fertige Bild ausgibt. Das spart ~15–25 % Render-Overhead auf der Haupt-GPU.

## 1. Verkabelung & Windows-Topologie
1. **Monitor direkt an den SlabBoard-HDMI/DP-Ausgang (Radeon 780M)** anschließen - NICHT an die eGPU!
2. **HDMI- oder DisplayPort-Dummy-Plug** (~3 €) an die eGPU stecken und in Windows „Diese Anzeigen erweitern“ wählen (verhindert, dass der Treiber die eGPU mangels Display in den Tiefschlaf schickt).
3. **BIOS auf dem SlabBoard:** `Above 4G Decoding = Enabled`, `Resizable BAR = Enabled`, iGPU `UMA Frame Buffer = Auto` oder `2–4 GB`.

## 2. Windows-Grafikeinstellungen
- `Einstellungen → System → Bildschirm → Grafik`:
  - **Spiele (`.exe`):** auf **Hohe Leistung (OCuLink-eGPU)** zwingen.
  - **LosslessScaling.exe:** auf **Energiesparen (AMD Radeon 780M)** setzen.

## 3. Empfohlene Lossless Scaling 3.1 Einstellungen

| Einstellung | 1080p / 1440p (OCuLink 4.0 x4) | 4K HDR (OCuLink 4.0 x4) |
|---|---|---|
| **Frame Generation** | `LSFG 3.1` | `LSFG 3.1` |
| **Mode** | `Fixed` → **2×** (oder 3× bei 180 Hz+) | `Fixed` → **2×** |
| **Performance Mode** | Aus (bei Bedarf An) | **Ein (Pflicht bei 4K über x4!)** |
| **Flow Scale** | `75–100 %` (1080p) / `75 %` (1440p) | `50–65 %` |
| **Capture API** | `WGC` (Windows 11 24H2+) oder `DXGI` | `WGC` |
| **Preferred GPU** | **AMD Radeon 780M** | **AMD Radeon 780M** |
| **Sync Mode** | `Off (Allow Tearing)` oder `Default` (bei VRR/FreeSync) | `Default` (VRR) |
| **Max Frame Latency** | `1` (niedrigste Latenz) | `1–2` |
| **HDR Support** | Nach Monitor | **Ein** |

## 4. Basis-FPS-Cap (Pflicht gegen PCIe-x4-Stutter!)
- **RivaTuner Statistics Server (RTSS)** oder In-Game-Limiter auf einen sauberen Teiler der Monitor-Hz stellen:
  - 120-Hz-Monitor → **60 FPS** Cap (2× = 120 FPS)
  - 144-Hz-Monitor → **72 FPS** Cap (2× = 144 FPS) oder **48 FPS** (3× = 144 FPS)
  - 165-Hz-Monitor → **55 FPS** Cap (3× = 165 FPS)
- **Spiel im Rahmenlosen Fenstermodus (Borderless Windowed)** starten (exklusiver Vollbildmodus blockiert LSFG).
- Optional: **OptiScaler 0.9.4+** für FSR/XeSS-Upscaling vorab im Spiel aktivieren (nicht in Online-Spielen mit Kernel-Anti-Cheat verwenden!).
