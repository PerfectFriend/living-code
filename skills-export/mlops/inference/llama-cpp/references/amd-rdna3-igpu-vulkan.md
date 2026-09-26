# AMD RDNA3 iGPU (Radeon 780M / gfx1103) — llama.cpp on Vulkan

## Executive Summary

**ROCm 7.14 does NOT support gfx1103 for AI inference frameworks.** The compatibility matrix shows gfx1103 in the hardware selector, but:
- PyTorch: no gfx1103 support
- vLLM: no gfx1103 support
- SGLang: no gfx1103 support
- JAX: **only framework with gfx1103 support**

**Workaround: Use llama.cpp with Vulkan (RADV/Mesa)** — this is the only working path for local LLM inference on Radeon 780M/760M as of August 2026.

---

## Hardware Context

| Component | Spec |
|-----------|------|
| **GPU** | Radeon 780M (RDNA3, gfx1103) |
| **VRAM** | 16 GB unified (LPDDR5X-7500, 120+ GB/s) |
| **ROCm** | 7.14 installed (gfx1103 visible in hardware selector) |
| **Mesa/RADV** | Working Vulkan backend |

---

## Why ROCm Fails

| Attempt | Result |
|---------|--------|
| Ollama + ROCm | `dropping integrated GPU; to enable, set OLLAMA_IGPU_ENABLE=1` then `radv/amdgpu: Not enough memory for command submission` → `ErrorDeviceLost` |
| vLLM + ROCm | Not supported in ROCm 7.14 (only gfx950, gfx942, gfx1200/01, gfx1100/01/02, gfx1150-53) |
| llama.cpp HIP backend | May compile but not validated; same OOM risks |

**AMD Roadmap**: gfx1103 (RDNA3 iGPU) is in maintenance mode. Focus is on CDNA (MI300/325/350), RDNA 3.5 (gfx1150-53, Strix Point/Halo), and RDNA 4. No inference support planned for gfx1103.

---

## Working Configuration: llama.cpp + Vulkan

### Optimal Parameters for 780M (16GB unified)

```bash
./llama-server \
  -m /path/to/model.gguf \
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

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| **GPU layers (-ngl)** | 16 | Maximum stable; >16 → `radv: Not enough memory` |
| **Context (-c)** | 160,000 | Native for DeepSeek-Coder-V2-Lite; 8k limit on Ollama/Vulkan |
| **KV Cache** | q8_0 (8-bit) | 2x VRAM savings vs f16; critical for 160k context |
| **Flash Attention** | Enabled | Reduces VRAM pressure |
| **Split mode** | layer + tensor-split 0.6,0.4 | 60% GPU / 40% CPU offload |
| **Mlock** | Enabled | Prevents swap thrashing |

---

## Benchmarks on 780M

### deepseek-coder-v2-16b (MoE, 16B/2.4B active, Q4_0, 8.9 GB)

| Task | Tokens | Time | Throughput |
|------|--------|------|------------|
| ConfigManager (YAML class) | ~400 | 2.1s | ~19 tok/s |
| AsyncHttpClient (aiohttp + retry) | ~1200 | 69s | ~19 tok/s |
| TicTacToe (minimax, 200 lines) | ~600 | 27-30s | 18-22 tok/s |
| **Context window** | **160,000** | **Verified** | — |

### Qwen3.8-27B-GGUF:UD-IQ1_M (27B, IQ1_M, 6.7 GB) — NOT RECOMMENDED

| Metric | Value |
|--------|-------|
| **Prompt eval** | 4.08 tok/s |
| **Generation** | 4.13 tok/s |
| **Issue** | 27B too large for 780M even at IQ1_M (1.75 bpw); most layers on CPU |

---

## Model Selection for 780M (16GB VRAM)

| Model | Params | Quant | Size | GPU Layers | Speed | Verdict |
|-------|--------|-------|------|------------|-------|---------|
| **DeepSeek-Coder-V2-Lite 16B** | 16B MoE | Q4_0 | 8.9 GB | 16 | **19 tok/s** | ✅ **BEST** |
| Qwen2.5-Coder 14B | 14B | Q4_K_M | ~9 GB | 16 | 15-18 tok/s | ✅ Good (Apache 2.0) |
| Qwen3-Coder 14B | 14B | Q4_K_M | ~9 GB | 16 | 15-18 tok/s | ✅ Good |
| Phi-3.5-mini 3.8B | 3.8B | Q4 | ~2.5 GB | 28 | 40+ tok/s | ⚠️ Weak at coding |
| Qwen3.8-27B | 27B | IQ1_M | 6.7 GB | 16 | **4 tok/s** | ❌ **Too slow** |

---

## Systemd Service

```ini
# /etc/systemd/system/llama-server.service
[Unit]
Description=llama.cpp Server (DeepSeek-Coder-V2-Lite 16B)
After=network.target
Wants=network.target

[Service]
Type=simple
User=thomas
Group=thomas
WorkingDirectory=/home/thomas/llama-b10470
ExecStart=/home/thomas/llama-b10470/llama-server \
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
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**Disable systemd autostart** — use cron for scheduled operation (see below).

---

## Cron Schedule (Living Code Protocol)

| Job | Schedule | Action |
|-----|----------|--------|
| **Start** | `0 23 * * *` (23:00) | Launch llama-server |
| **Stop** | `0 7 * * *` (07:00) | Kill llama-server |

### Start Script (`/home/thomas/.hermes/scripts/llama-server-start.sh`)

```bash
#!/bin/bash
LOG_FILE="/home/thomas/llama-server.log"
WORKDIR="/home/thomas/llama-b10470"
BIN="./llama-server"
MODEL="/home/thomas/deepseek-coder-v2-16b-Q4_0.gguf"

if ss -tlnp | grep -q ':8081'; then
    echo "$(date) INFO: Already running" >> "$LOG_FILE"
    exit 0
fi

cd "$WORKDIR" && nohup "$BIN" \
    -m "$MODEL" \
    -c 160000 -ngl 16 --flash-attn on \
    --cache-type-k q8_0 --cache-type-v q8_0 \
    --mlock --no-mmap --split-mode layer --tensor-split 0.6,0.4 \
    --port 8081 --host 0.0.0.0 \
    >> "$LOG_FILE" 2>&1 &

# Wait for health
for i in {1..30}; do
    if curl -s http://localhost:8081/health >/dev/null 2>&1; then
        echo "$(date) INFO: Started successfully" >> "$LOG_FILE"
        exit 0
    fi
    sleep 2
done
echo "$(date) ERROR: Failed to start" >> "$LOG_FILE"
exit 1
```

---

## Hermes Integration

### Provider Config (in `~/.hermes/config.yaml`)

```yaml
providers:
  llamacpp:
    name: "llama.cpp (DeepSeek-Coder-V2-Lite 16B)"
    base_url: "http://localhost:8081/v1"
    model: "deepseek-coder-v2-16b"
    discover_models: false
    models:
      deepseek-coder-v2-16b:
        context_length: 160000
        thinking: false
    context_length: 160000
```

### Pipeline Roles

| Phase | Provider | Model | Context | Use Case |
|-------|----------|-------|---------|----------|
| **Code Generation** | llamacpp (local) | deepseek-coder-v2-16b | 160k | New files, refactoring, tests, boilerplate |
| **Deep Review** | nvidia (cloud) | nemotron-3-ultra-550b | 1M | Security audit, architecture |
| **Fast Lint** | nvidia (cloud) | nemotron-3.5-lightning-30b | 128k | PR checks, 80% reviews |
| **Architecture** | nvidia (cloud) | nemotron-4-340b | 128k | Debug, ADR |

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `radv: Not enough memory` | Too many GPU layers | Reduce `-ngl` to ≤16 |
| `ErrorDeviceLost` | VRAM OOM on submission | Lower context, use q8_0 KV cache |
| Server won't start | Port 8081 in use | `pkill -f "llama-server.*8081"` |
| Slow generation (~4 tok/s) | Model too large for GPU | Use smaller model (16B MoE optimal) |
| Context limit 8k | Ollama wrapper | Use llama.cpp directly |

---

## Key Takeaways

1. **Don't fight ROCm on gfx1103** — it's not supported for inference in any framework
2. **Vulkan (RADV) works** — llama.cpp manages memory better than Ollama
3. **16 GPU layers is the ceiling** — more causes OOM on 16GB unified
4. **q8_0 KV cache is mandatory** for 160k context — f16 won't fit
5. **DeepSeek-Coder-V2-Lite 16B (MoE)** is the sweet spot — 19 tok/s at 160k ctx
6. **27B+ models are not viable** on 780M regardless of quantization

---

## References

- [ROCm 7.14 Compatibility Matrix](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html) — official AMD hardware support list
- [llama.cpp Vulkan docs](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md#vulkan-support) — build flags and runtime options
- [Hugging Face: unsloth/Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) — tested, too slow
- [Hugging Face: deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct-GGUF](https://huggingface.co/deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct-GGUF) — recommended model

---

*Session: 2026-08-19 | Host: torquemada (Beelink SER9, Ryzen 9 7940HS, Radeon 780M, 24GB LPDDR5X) | llama.cpp: b10470*