# Living Code Pipeline — Local llama.cpp Integration for Coder Agents

## Overview

As of 2026-08-19, all Living Code coder agents now use **local llama.cpp (deepseek-coder-v2-16b)** instead of NVIDIA cloud models for code generation. This saves API costs and provides 160k context with 19-25 tok/s throughput on AMD Radeon 780M.

## Architecture

```
Living Code Pipeline (4-hour cycle)
    │
    ├── Coders (run via cron, ~1h each)
    │   ├── SuperGuard Coder
    │   ├── Elemental Life Coder
    │   ├── Elemental Life 2 Coder
    │   └── CyberTarot Coder
    │
    └── All coders now use:
        ├─ Primary: Local llama.cpp (deepseek-coder-v2-16b) @ http://localhost:8081/v1
        └─ Fallback: NVIDIA cloud (nemotron-3.5-lightning / nemotron-4-340b / nemotron-3-super)
```

## Implementation Details

### Cron Wrapper Scripts Updated

All coder wrapper scripts in `/home/thomas/.hermes/scripts/wrappers/` now use:

```bash
MODEL="deepseek-coder-v2-16b"
PROVIDER="llamacpp"
```

And invoke the smart wrapper:
```bash
/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py "$PROMPT" "$NEXT_JOB_ID" "$MODEL" "$PROVIDER"
```

### Smart Wrapper Logic (`living_code_agent_wrapper_v2.py`)

1. **Health check** llama.cpp server (`/health` endpoint)
2. **Try local first** — direct HTTP POST to `http://localhost:8081/v1/chat/completions`
3. **Fallback chain** if local fails:
   - `nvidia/nemotron-3.5-lightning-30b-a3b` (fast, 128k ctx)
   - `nvidia/nemotron-4-340b` (architecture, 128k ctx)
   - `nvidia/nemotron-3-super-120b-a12b` (deep review, 1M ctx)
4. **Trigger next cron job** on success

### Agent Quick Reference

Created: `/home/thomas/LivingCode/scripts/AGENT_LLM_QUICKREF.md` (also in skill references)

Agents can use:
```bash
# Direct (fastest)
llm-local "Write a Python async HTTP client with retry"

# With system prompt
llm-local --system "Output only code, no markdown" "Python fibonacci"

# Health check
llm-local --health
```

## Model Specifications

| Parameter | Value |
|-----------|-------|
| **Model** | deepseek-coder-v2-lite-16b (MoE, 16B/2.4B active) |
| **Quantization** | Q4_0 (8.9 GB) |
| **Context** | 160,000 tokens native |
| **GPU Layers** | 16/28 (Vulkan/RADV on Radeon 780M) |
| **Throughput** | ~19-25 tok/s |
| **VRAM** | ~4.2 GB |
| **KV Cache** | q8_0 (8-bit, 2x VRAM savings) |

## Systemd Service

```ini
# /etc/systemd/system/llama-server.service
ExecStart=/home/thomas/llama-b10470/llama-server \
    -m /home/thomas/deepseek-coder-v2-16b-Q4_0.gguf \
    -c 160000 -ngl 16 --flash-attn on \
    --cache-type-k q8_0 --cache-type-v q8_0 \
    --mlock --no-mmap --split-mode layer \
    --tensor-split 0.6,0.4 --port 8081 --host 0.0.0.0 \
    --batch-size 2048 --ubatch-size 512 \
    --threads 8 --threads-batch 8 --parallel 1 --cont-batching
```

## Hermes Config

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

## Known Issues & Workarounds

**Hermes CLI hangs with llamacpp provider**: `hermes chat --provider llamacpp` hangs indefinitely. 

**Workaround**: Use direct HTTP API or `llm_local.py` wrapper. See `references/hermes-llamacpp-issues.md` for details.

## Cost Analysis

| Component | Before (NVIDIA) | After (Local) |
|-----------|-----------------|---------------|
| Coder agents (4 × ~1h/cycle × 6 cycles/day) | ~$50-200/mo API | $0 |
| Electricity (SER9 24/7) | ~$15/mo | ~$15/mo |
| **Total** | **~$65-215/mo** | **~$15/mo** |

## Verification Checklist

At pipeline start (LV-cycle-start), verify:
- [ ] `llm-local --health` → ✅
- [ ] `curl -s http://localhost:8081/health` → `{"status":"ok"}`
- [ ] Test generation < 5s
- [ ] All 7 wrapper scripts use `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`

## Related Files

- `scripts/llm_local.py` — Main wrapper script
- `scripts/living_code_agent_wrapper.py` — Smart wrapper with fallback
- `references/hermes-llamacpp-issues.md` — Known issues & workarounds
- `references/agent-llm-quickref.md` — Agent quick reference card