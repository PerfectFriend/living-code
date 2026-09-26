# FreeToken Edge-Native MoE Serving — AMD Evaluation Reference

## TL;DR: INCOMPATIBLE WITH AMD 780M ❌

FreeToken is **NVIDIA CUDA-only** inference engine. Hard dependencies on NVIDIA-specific components.

## Why It Won't Work on AMD

| Component | NVIDIA | AMD Status |
|-----------|--------|------------|
| FlashInfer | CUDA kernels | ❌ No ROCm port |
| SGLang-kernel | CUDA kernels | ❌ No ROCm port |
| freetoken-kernel-cache | Prebuilt cu130 cubins | ❌ No HIP equivalent |
| Triton kernels | sm_90/sm_100/sm_120 | ⚠️ Kernels not ported to HIP |
| CUDA Graphs | Yes | ❌ No ROCm equivalent |
| PCIe bandwidth calibration | `ft bench bw` | ❌ NVIDIA-specific |

## Code Evidence

```python
# python/freetoken/utils/arch.py
def _get_torch_cuda_version():
    if not torch.cuda.is_available() or not torch.version.cuda:
        return None  # AMD returns None here

# python/freetoken/kernel/fla/utils.py
# "For AMD GPUs, the triton backend is 'hip', while for Nvidia GPUs, the triton backend is 'cuda'."
# "However, the torch backend is 'cuda' for both Nvidia and AMD GPUs."
# "Nvidia Ampere or newer, haven't check AMD and intel yet."
```

```bash
# install.sh checks
if command -v nvidia-smi >/dev/null 2>&1; then
    say "GPU: $(nvidia-smi...)"
else
    warn "nvidia-smi not found — the runtime needs an NVIDIA GPU + CUDA-capable driver."
fi
if command -v nvcc >/dev/null 2>&1; then
    # CUDA toolkit required
else
    warn "nvcc (CUDA toolkit) not found..."
fi
```

## What FreeToken Delivers (on NVIDIA)

| Hardware | Model | Throughput | Notes |
|----------|-------|------------|-------|
| RTX 5090 | Qwen3.6-35B-A3B | 77-83 tok/s | 1.5-2.3x > baselines |
| RTX 5090 | DeepSeek-V4-Flash (284B) | 22-25 tok/s | |
| RTX 4060 Laptop (8GB) | Qwen3.6-35B-A3B | 39.3 tok/s | > Codex median (33 tok/s) |
| 32GB Desktop | DeepSeek-V4-Flash | Interactive | 284B on desktop! |
| RTX PRO 6000 | GLM-5.2 (753B) | 2x llama.cpp | Single workstation GPU! |

## Key Innovations (Paper)

1. **Bandwidth-adaptive execution** ($q^\star$ policy) — dynamically partitions cache misses between PCIe transfer (GPU) and CPU execution
2. **Semantic-aware caching** — semantic anchor checkpoints at thinking/tool-call boundaries, shared LRU expert cache
3. **Elastic memory management** — runtime VRAM re-allocation between expert cache and KV cache without restart

## Supported Models (20+ MoE)
- DeepSeek-V4-Flash (284B)
- Qwen3.6-35B-A3B / Qwen3.5-35B-A3B  
- GLM-5.2 (753B) / GLM-4.7
- GPT-OSS 120B/20B
- Gemma-4 MoE
- MiniMax-M2.5, Muse-Glimmer

## Alternatives for AMD 780M (24GB Unified RAM)

| Task | Working Solution |
|------|-----------------|
| Local MoE (30B active) | `llama.cpp` + Vulkan (Qwen3-30B-A3B, GPT-OSS-20B) |
| Dense 70B+ | `llama.cpp` + Vulkan (Qwen3-27B, Llama-3.1-70B) |
| OpenAI-compatible API | `ollama serve` / `llama.cpp server` |
| Agentic workloads | `llama.cpp` + manual semantic caching |

## Hermes Integration (If NVIDIA GPU Available)

```bash
ft serve --model deepseek-ai/DeepSeek-V4-Flash-0731 --port 1919
ft launch hermes --model deepseek-ai/DeepSeek-V4-Flash-0731
# Auto-patches ~/.hermes/config.yaml:
# model:
#   default: "deepseek-ai/DeepSeek-V4-Flash-0731"
#   provider: "custom"
#   base_url: "http://127.0.0.1:1919/v1"
#   api_key: "freetoken-local"
#   context_length: 128000+
```

## Source
- Paper: https://arxiv.org/html/2608.16157v1
- Repo: https://github.com/FlashML-org/FreeToken
- Evaluated: 2026-08-23 on AMD Radeon 780M (Ryzen 9 7940HS)

*Added: 2026-08-23 | For: Textbook Section 4 (AI/ML on AMD Radeon 780M)*