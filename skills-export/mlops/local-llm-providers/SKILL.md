---
name: local-llm-providers
description: "Configure local LLMs (Ollama, Lemonade, llama.cpp) in Hermes."
version: 1.0.0
category: mlops
tags: [hermes, ollama, lemonade, llamacpp, local-llm, openai-compatible]
---

# Local LLM Providers in Hermes Agent

Configure Hermes to use locally running models via Ollama, Lemonade, llama.cpp servers, or vLLM as OpenAI-compatible endpoints.

## Quick Setup

### Ollama (most common)
```bash
# Ollama serves at http://127.0.0.1:11434/v1 by default
hermes config set providers '[{"name": "ollama", "type": "openai_compatible", "base_url": "http://127.0.0.1:11434/v1", "api_key": "ollama", "models": ["qwen2.5-coder:7b", "deepseek-coder-v2:16b", "qwen2.5:14b"]}]'
```

### Lemonade (AMD/ROCm optimized)
```bash
# Lemonade serves at http://127.0.0.1:8000/v1 by default
hermes config set providers '[{"name": "lemonade", "type": "openai_compatible", "base_url": "http://127.0.0.1:8000/v1", "api_key": "lemonade", "models": ["DeepSeek-Qwen3-8B-GGUF", "Whisper-Large-v3-Turbo", "kokoro-v1"]}]'
```

### llama.cpp server
```bash
# llama.cpp --server --port 8080
hermes config set providers '[{"name": "llamacpp", "type": "openai_compatible", "base_url": "http://127.0.0.1:8080/v1", "api_key": "llamacpp", "models": ["qwen2.5-coder:7b"]}]'
```

### vLLM
```bash
# vllm serve <model> --port 8000
hermes config set providers '[{"name": "vllm", "type": "openai_compatible", "base_url": "http://127.0.0.1:8000/v1", "api_key": "vllm", "models": ["meta-llama/Meta-Llama-3.1-8B-Instruct"]}]'
```

## Multi-Provider Config (YAML format)

Add to `~/.hermes/config.yaml`:

```yaml
providers:
  - name: ollama
    type: openai_compatible
    base_url: http://127.0.0.1:11434/v1
    api_key: "ollama"
    models:
      - qwen2.5-coder:7b
      - deepseek-coder-v2:16b
      - qwen2.5:14b
      - hf.co/unsloth/Qwen3.8-27B-GGUF:UD-Q2_K_XL
      - gemma4:26b

  - name: lemonade
    type: openai_compatible
    base_url: http://127.0.0.1:8000/v1
    api_key: "lemonade"
    models:
      - DeepSeek-Qwen3-8B-GGUF
      - Whisper-Large-v3-Turbo
      - kokoro-v1
      - ACE-Step-Music
      - SDXL-Turbo
      - Qwen3.6-35B-A3B-MTP-GGUF
      - Flux-2-Klein-9B-GGUF
```

## Model Aliases for Quick Switching

```yaml
# In ~/.hermes/config.yaml
model:
  aliases:
    coder: ollama/qwen2.5-coder:7b
    coder-heavy: ollama/deepseek-coder-v2:16b
    auditor: ollama/qwen2.5:14b
    professor: ollama/hf.co/unsloth/Qwen3.8-27B-GGUF:UD-Q2_K_XL
    stt: lemonade/Whisper-Large-v3-Turbo
    tts: lemonade/kokoro-v1
    music: lemonade/ACE-Step-Music
    image: lemonade/SDXL-Turbo
```

Usage: `/model coder` in chat, or `hermes chat -q --model coder "..."`

## Fallback Chains

```yaml
fallback_model:
  provider: ollama
  model: qwen2.5:3b  # lightweight fallback
```

Or multi-level:
```bash
hermes fallback add ollama/qwen2.5-coder:7b ollama/qwen2.5:3b
hermes fallback add lemonade/Whisper-Large-v3-Turbo lemonade/Whisper-Base
```

## STT/TTS Providers

```yaml
stt:
  provider: local
  local:
    model: whisper-large-v3-turbo  # via Lemonade
    base_url: http://127.0.0.1:8000/v1

tts:
  provider: local
  local:
    model: kokoro-v1  # via Lemonade
    base_url: http://127.0.0.1:8000/v1
```

## Verification

```bash
# Check config
hermes config get providers
hermes config get model.aliases

# Test model
hermes chat -q --model ollama/qwen2.5-coder:7b "Write a hello world in Python"

# List available models from provider
curl -s http://127.0.0.1:11434/v1/models | jq '.data[].id'
curl -s http://127.0.0.1:8000/v1/models | jq '.data[].id'
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| "Connection refused" | Check service running: `ollama serve` / `lemonade server` / `llama-server` |
| "Model not found" | Pull model: `ollama pull qwen2.5-coder:7b` or download GGUF to model path |
| Wrong format in config | Use `hermes config edit` to fix YAML |
| API key errors | Use dummy key: `"ollama"`, `"lemonade"`, `"vllm"`, `"llamacpp"` |
| Slow first request | Models load on first use; pre-warm with `ollama run model` |
| Hermes CLI hangs with llamacpp provider | **Known issue**: `hermes chat --provider llamacpp` hangs indefinitely. **Workaround**: Use direct HTTP API to llama.cpp server (`curl http://localhost:8081/v1/chat/completions`) or use the `llm_local.py` wrapper script. See `references/hermes-llamacpp-issues.md`. |

## Hermes + llama.cpp Integration Patterns

### Direct HTTP API (Recommended for Agents)
```bash
# Health check
curl -s http://localhost:8081/health

# Code generation (19-25 tok/s on AMD 780M)
curl -s -X POST http://localhost:8081/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "deepseek-coder-v2-16b", "messages": [{"role": "user", "content": "..."}], "temperature": 0.1, "max_tokens": 8000}'
```

### Wrapper Script for Agents
Use `/home/thomas/LivingCode/scripts/llm_local.py` (symlinked to `~/.local/bin/llm-local`):
```bash
llm-local "Write a Python async HTTP client with retry"
llm-local --system "Output only code, no markdown" "Python fibonacci"
cat prompt.txt | llm-local --json
llm-local --health  # verify server before use
```

### Hermes Config for llama.cpp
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

model:
  provider: nvidia  # default for chat
  default: nemotron-3-ultra-550b-a55b
  aliases:
    local-coder: llamacpp/deepseek-coder-v2-16b
```

### Systemd Service for llama.cpp Server
```ini
# /etc/systemd/system/llama-server.service
[Unit]
Description=llama.cpp Server (DeepSeek-Coder-V2-Lite 16B)
After=network.target

[Service]
Type=simple
User=thomas
WorkingDirectory=/home/thomas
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
    --host 0.0.0.0 \
    --n-predict -1 \
    --batch-size 2048 \
    --ubatch-size 512 \
    --threads 8 \
    --threads-batch 8 \
    --parallel 1 \
    --cont-batching
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Performance Notes (AMD Radeon 780M)
- **Model**: deepseek-coder-v2-lite-16b (MoE, 16B/2.4B active), Q4_0 (8.9 GB)
- **GPU Layers**: 16/28 (Vulkan/RADV)
- **Context**: 160,000 tokens native
- **Throughput**: ~19-25 tok/s
- **VRAM**: ~4.2 GB (within 8GB limit)
- **KV Cache**: q8_0 (8-bit, 2x VRAM savings)

## Hardware Notes (AMD 780M iGPU)

- **Ollama**: Uses ROCm via `rocm` build, works on 780M shared VRAM
- **Lemonade**: Optimized for ROCm, best for Whisper/kokoro/ACE-Step
- **VRAM**: 2-4GB shared → use Q4_K_M / Q3_K_M quantizations
- **RAM**: 32GB → can run 7-14B models comfortably

## References

- [Hermes Providers Docs](https://hermes-agent.nousresearch.com/docs/integrations/providers)
- [Ollama OpenAI Compatible API](https://github.com/ollama/ollama/blob/main/docs/openai.md)
- [Lemonade Server](https://github.com/lemonade-sdk/lemonade)
- [vLLM OpenAI Compatible](https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html)

## Supporting Files

- `references/ollama-custom-model-config.md` — Complete audit and working config for custom Ollama models with extended context (e.g., qwen2.5-coder:7b-64k with 65536 context on AMD 780M). Includes systemd drop-in, Hermes config with triple context redundancy, GPU offload verification, and all pitfalls discovered in production session 2026-08-19.
- `references/hermes-llamacpp-issues.md` — Known issues with Hermes CLI + llamacpp provider, workarounds, and agent integration patterns.
- `references/agent-llm-quickref.md` — Living Code agent LLM quick reference with local llama.cpp commands, health checks, and troubleshooting. Includes `llm_local.py` usage patterns and `tt_achtung.py` daily health check.
- `references/16gb-vram-model-selection.md` — VRAM selection guide for AMD 780M iGPU.
- `references/hermes-llamacpp-integration-2026-08-26.md` — **АКТУАЛЬНАЯ**: b10470 discovery bug (n_ctx 32768 vs -c 65536), Python-прокси на :8082 с rewrite, `--timeout 300`, key-rotation fix в monitor_llm_keys.sh