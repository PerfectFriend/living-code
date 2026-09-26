# Local LLM Setup: llama.cpp on Vulkan (Radeon 780M)

## Context
This session configured local inference for the Living Code protocol on **torquemada** (Beelink SER9, Ryzen 9 7940HS, Radeon 780M, 24GB LPDDR5X unified memory).

## Hardware Constraints
- **GPU**: Radeon 780M (RDNA3, gfx1103)
- **VRAM**: 16GB shared (unified LPDDR5X-7500, 120+ GB/s)
- **ROCm**: 7.14 installed but gfx1103 NOT supported in AI inference stack (PyTorch, vLLM, SGLang)
- **Vulkan/RADV**: Only working GPU backend for inference

## llama.cpp Server Setup

### Binary
```
/home/thomas/llama-b10470/llama-server
```

### Working Model: deepseek-coder-v2-lite-16b (MoE, 16B/2.4B active)
- **GGUF**: `/home/thomas/deepseek-coder-v2-16b-Q4_0.gguf` (8.9 GB, Q4_0)
- **Context**: 160,000 tokens (native)
- **GPU Layers**: 16 (stable on 780M via Vulkan)
- **KV Cache**: q8_0 (8-bit, 2x VRAM savings vs f16)
- **Split Mode**: `layer` + `tensor-split 0.6,0.4` (GPU/CPU split)

### Launch Command
```bash
./llama-server \
  -m /home/thomas/deepseek-coder-v2-16b-Q4_0.gguf \
  -c 160000 \
  -ngl 16 \
  --flash-attn on \
  --cache-type-k q8_0 \
  --cache-type-v q8_0 \
  --mlock \
  --no-mmap \
  --split-mode layer \
  --tensor-split 0.6,0.4 \
  --port 8081 \
  --host 0.0.0.0
```

### Benchmarks (warm)
| Task | Time | Throughput |
|------|------|------------|
| ConfigManager (YAML class, ~400 tok) | 2.1s | ~19 tok/s |
| AsyncHttpClient (aiohttp + retry, ~1200 tok) | 69s | ~19 tok/s |
| TicTacToe (minimax, ~600 tok) | 27-30s | 18-22 tok/s |

### Systemd Service (DISABLED — runs via cron only)
- File: `/etc/systemd/system/llama-server.service`
- **Disabled**: `sudo systemctl disable llama-server`
- Runs **only via cron** at 23:00-07:00

### Cron Jobs
| Job ID | Schedule | Purpose |
|--------|----------|---------|
| `1be98f732053` | `0 23 * * *` | Start llama-server |
| `6c2e8046412d` | `0 7 * * *` | Stop llama-server |

### Start Script
`/home/thomas/.hermes/scripts/llama-server-start.sh`
- Checks if port 8081 already in use
- Starts server, waits for `/health` (30s timeout)
- Logs to `/home/thomas/llama-server.log`

## Failed Model: unsloth/Qwen3.8-27B-GGUF:UD-IQ1_M
- **Params**: 26.9B, **Size**: 6.7 GB (IQ1_M = 1.75 bpw)
- **Result**: ~4 tok/s (too slow — most layers on CPU)
- **Verdict**: 27B too large for 780M even with aggressive quantization

## Model Recommendations for 780M (16GB VRAM)
| Model | Params | Quant | Size | Expected Speed |
|-------|--------|-------|------|----------------|
| **deepseek-coder-v2-lite-16b** | 16B MoE | Q4_0 | 8.9 GB | **18-22 tok/s** ✅ |
| Qwen2.5-Coder 14B | 14B | Q4_K_M | ~9 GB | 15-18 tok/s |
| Qwen3-Coder 14B | 14B | Q4_K_M | ~9 GB | 15-18 tok/s |
| Phi-3.5-mini | 3.8B | Q4 | ~2 GB | 40+ tok/s (weaker coding) |

## Key Learnings
1. **ROCm on 780M is dead for inference** — PyTorch/vLLM/SGLang don't support gfx1103; only Vulkan/RADV works
2. **llama.cpp manages memory better than Ollama** — q8_0 KV cache + split-mode + tensor-split enables 160k ctx on 16GB
3. **MoE models (deepseek-v2-lite)** are ideal — 16B params but only 2.4B active = fast
4. **Cron-only daemon** — avoids 24/7 RAM pressure; swap cleaned, system responsive during day
5. **IQ1_M quantization** on >20B models = CPU fallback = unusable for code gen

## Hermes Integration
```yaml
providers:
  llamacpp:
    name: "llama.cpp (DeepSeek-Coder-V2-Lite 16B)"
    base_url: "http://localhost:8081/v1"
    model: "deepseek-coder-v2-16b"
    context_length: 160000
```
Used for **code generation agents** in Living Code pipeline.
NVIDIA cloud (nemotron) used for **review/debug/architecture**.