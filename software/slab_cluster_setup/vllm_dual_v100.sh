#!/usr/bin/env bash
# SlabBoard V17 — Dual NVIDIA Tesla V100 SXM2 LLM-Server Launcher (Linux / WSL2)
# WICHTIG: V100 (Volta sm_70) benoetigt Treiber R580 LTSB + CUDA 12.x (CUDA 13 streicht sm_70!).
set -euo pipefail

MODEL="${MODEL:-Qwen/Qwen2.5-32B-Instruct-AWQ}"
PORT="${PORT:-8000}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-8192}"
GPU_MEM_UTIL="${GPU_MEM_UTIL:-0.90}"

echo "=== SlabBoard Dual-V100-SXM2 Check ==="
if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "FEHLER: nvidia-smi nicht gefunden. Treiber R580 + CUDA 12.x installieren." >&2
  exit 1
fi

GPU_COUNT=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l)
nvidia-smi --query-gpu=index,name,memory.total,temperature.gpu,power.draw --format=csv
echo "Erkannte GPUs: ${GPU_COUNT}"

# Pruefen, ob echtes NVLink (SXM2-Baseplate / Direct-NVLink) aktiv ist
NVLINK_ACTIVE=0
if nvidia-smi nvlink --status 2>/dev/null | grep -qi "Active"; then
  NVLINK_ACTIVE=1
  echo "NVLink 2.0: AKTIV -> Tensor Parallelism (TP=${GPU_COUNT}) optimal!"
else
  echo "NVLink 2.0: NICHT AKTIV (PCIe/OCuLink-Modus) -> Empfehlung: llama.cpp -sm layer oder NCCL ohne P2P."
  export NCCL_P2P_DISABLE=1
fi

# CUDA-Version pruefen (Warnung bei CUDA 13+)
CUDA_VER=$(nvidia-smi | sed -n 's/.*CUDA Version: \([0-9]*\)\..*/\1/p' | head -n1 || true)
if [[ -n "${CUDA_VER}" && "${CUDA_VER}" -ge 13 ]]; then
  echo "WARNUNG: CUDA ${CUDA_VER} erkannt. PyTorch/vLLM-Wheel muss mit CUDA 12.x (sm_70) gebaut sein!"
fi

export CUDA_VISIBLE_DEVICES="0,1"
export VLLM_ATTENTION_BACKEND="XFORMERS"   # Volta (sm_70) unterstuetzt kein FlashAttention-2 (erst Ampere sm_80+)
export NCCL_DEBUG="WARN"

if command -v vllm >/dev/null 2>&1; then
  echo "Starte vLLM OpenAI-API auf Port ${PORT} (TP=${GPU_COUNT}, dtype=float16)..."
  exec vllm serve "${MODEL}" \
    --host 0.0.0.0 \
    --port "${PORT}" \
    --tensor-parallel-size "${GPU_COUNT}" \
    --dtype float16 \
    --max-model-len "${MAX_MODEL_LEN}" \
    --gpu-memory-utilization "${GPU_MEM_UTIL}"
else
  echo "vLLM nicht installiert. Alternative (oft schneller ohne NVLink): llama.cpp"
  echo "Beispiel:"
  echo "  llama-server -m model-Q6_K.gguf --host 0.0.0.0 --port ${PORT} -ngl 99 -sm layer -ts 1,1 -c ${MAX_MODEL_LEN}"
  exit 0
fi
