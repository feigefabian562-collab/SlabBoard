# SlabBoard Cluster & Gaming Software-Stack (V19)

Fertige Setup-Anleitungen, Skripte und Konfigurationsvorlagen für **1–64+ SlabBoards (Ryzen 7 PRO 8700GE + Radeon 780M)** mit **OCuLink-eGPU** und/oder **Dual-V100-SXM2-Dock**.

## Enthaltene Dateien

| Datei | Einsatzzweck | Plattform |
|---|---|---|
| [`setup_unlimited_stack_mesh.sh`](setup_unlimited_stack_mesh.sh) | **Unlimited Slab Stacking (2–64+ Slabs)**: 1-Hop P2P `USB4NET` + `FRR/OSPF` + MTU 65520 + TCP BBR + RSS/RPS | Linux (Ubuntu/Debian) |
| [`setup_unlimited_stack_win.ps1`](setup_unlimited_stack_win.ps1) | **Unlimited Slab Stacking (2–64+ Slabs)**: 1-Hop P2P `USB4NET` + IP-Forwarding + Jumbo MTU + RSS + Multi-Hop-Routen | Windows 11 |
| [`optimize_dual_gpu_lsfg_gaming.ps1`](optimize_dual_gpu_lsfg_gaming.ps1) | **Dual-GPU LSFG 3.1 Optimizer**: weist `LosslessScaling.exe` der 780M iGPU & Spiele der OCuLink-eGPU zu + HAGS/Power-Tuning | Windows 11 |
| [`launch_dual_slab_gaming_offload.ps1`](launch_dual_slab_gaming_offload.ps1) | **2-Slab Gaming-Offload**: prüft `< 0,25 ms` 40G-Link zu Slab #2 (Server/OBS-NDI/Overlay) + High-Priority-Spielstart | Windows 11 |
| [`lsfg_dual_gpu_guide.md`](lsfg_dual_gpu_guide.md) | **Lossless Scaling 3.1 Dual-GPU Frame Generation** Guide (eGPU rendert + 780M rechnet 2×/3× FG ohne Basis-FPS-Verlust) | Windows 11 (Slab + OCuLink eGPU) |
| [`apollo_moonlight_config.json`](apollo_moonlight_config.json) | **Apollo (Sunshine-Fork) + SudoVDA Virtual Display** (auto-Resolution/Hz, 10-Bit HDR, AV1/HEVC, 5–15 ms LAN-Streaming) | Windows 11 Host + beliebiger Client |
| [`vllm_dual_v100.sh`](vllm_dual_v100.sh) | **Dual-V100-SXM2 LLM-Server** (vLLM TP=2 mit NVLink-Check, CUDA 12.x / R580-Guard, `llama.cpp -sm layer` Fallback) | Linux / WSL2 (Ubuntu 22.04/24.04) |
| [`flamenco_cluster.yaml`](flamenco_cluster.yaml) | **Blender Flamenco 3.x Renderfarm** für 2+ Slabs über 10GbE / USB4NET | Linux / Windows |

## Schnellstart-Empfehlung nach Szenario

1. **Ein Slab + Gaming-eGPU (z. B. RTX 4070 / RX 7800 XT über OCuLink):**
   - Monitor an den **Slab (Radeon 780M)** anschließen, Dummy-Plug an die eGPU → [`lsfg_dual_gpu_guide.md`](lsfg_dual_gpu_guide.md) für Dual-GPU-LSFG 3.1.
   - Für Remote-Gaming im ganzen Haus: **Apollo** mit [`apollo_moonlight_config.json`](apollo_moonlight_config.json) + **Moonlight/Artemis** auf Tablet/Laptop/TV.
2. **Ein Slab + Dual-V100-SXM2-Dock (KI / LLM / Compute):**
   - **Wichtig:** NVIDIA Treiber **R580 LTSB** + **CUDA 12.x** installieren (CUDA 13 entfernt Volta `sm_70`!).
   - [`vllm_dual_v100.sh`](vllm_dual_v100.sh) starten (erkennt automatisch, ob NVLink aktiv ist, und wählt optimales Backend).
3. **Zwei Slabs im 10GbE-Verbund (Rendering / Gaming-Cluster):**
   - **Gaming:** Slab A spielt/rendert, Slab B läuft als Dedicated Game-Server (Minecraft/Valheim/Palworld) oder Streaming-/Encode-Node (OBS NVENC AV1).
   - **3D-Rendering:** Beide Slabs als Worker in **Blender Flamenco** einbinden → [`flamenco_cluster.yaml`](flamenco_cluster.yaml).
   - **VM-Isolation:** Unter Linux KVM/VFIO + **Looking Glass B8** (verlustfreies Shared-Memory-Display mit HDR).

Siehe auch die vollständigen technischen Recherchen & Quellen in `research/UNLIMITED_STACK_UND_GAMING_SW_V19.md` und `research/V100_SXM2_UND_GAMING_STACK.md`.
