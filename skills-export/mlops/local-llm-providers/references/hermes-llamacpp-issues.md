# Hermes CLI + llama.cpp Provider — Known Issues & Workarounds

## Problem: Hermes CLI Hangs with llamacpp Provider

**Symptom**: `hermes chat --provider llamacpp --model deepseek-coder-v2-16b -q "..."` hangs indefinitely (tested up to 300s timeout).

**Root Cause**: Hermes CLI appears to have a bug/limitation when using the `llamacpp` provider directly. The OpenAI-compatible API at `http://localhost:8081/v1` works perfectly (1-2s response), but Hermes CLI cannot complete requests through its internal provider abstraction.

**Environment**:
- Hermes Agent v0.20.4
- llama.cpp server b10470
- Model: deepseek-coder-v2-16b-Q4_0.gguf
- Server: http://localhost:8081/v1
- Config: `providers.llamacpp.base_url: "http://localhost:8081/v1"`

## Verified Working Alternatives

### 1. Direct HTTP API (Fastest, Recommended for Agents)
```bash
# Health check
curl -s http://localhost:8081/health

# Generation
curl -s -X POST http://localhost:8081/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "deepseek-coder-v2-16b", "messages": [{"role": "user", "content": "..."}], "temperature": 0.1, "max_tokens": 8000}'
```
**Performance**: 19-25 tok/s, 160k context, ~1-2s per request.

### 2. Python Wrapper Script (`llm_local.py`)
Location: `/home/thomas/LivingCode/scripts/llm_local.py` (symlinked to `~/.local/bin/llm-local`)

```bash
llm-local "Write a Python async HTTP client with retry"
llm-local --system "Output only code, no markdown" "Python fibonacci"
cat prompt.txt | llm-local --json
llm-local --health  # verify server before use
```

### 3. Hermes CLI with NVIDIA Cloud (Works)
```bash
hermes chat --provider nvidia --model "nvidia/nemotron-3.5-lightning-30b-a3b" -q "Say hello"
```
**Note**: Must use full model ID `nvidia/nemotron-...` not short name.

## Agent Integration Pattern

For Living Code Protocol agents (coders, auditors, producer, lord):

```python
# In agent wrapper scripts:
def call_local_llm(prompt, system=None):
    """Call llama.cpp directly via HTTP, fallback to Hermes NVIDIA."""
    try:
        # Try local llama.cpp first
        return call_llama_cpp_direct(prompt, system, temperature=0.1, max_tokens=8000)
    except Exception as e:
        print(f"Local llama.cpp failed: {e}, falling back to Hermes NVIDIA...")
        return run_hermes_agent(prompt, model="nvidia/nemotron-3.5-lightning-30b-a3b", provider="nvidia")
```

This pattern is implemented in `/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py`.

## Cron Wrapper Updates

All Living Code cron wrappers updated to use local llama.cpp:
- `wrapper_superguard.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- `wrapper_elemental_life.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- `wrapper_elemental_life_2.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- `wrapper_cybertarot.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- `wrapper_producer.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- `wrapper_auditor.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- `wrapper_lord.sh` → `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`

All use `/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py` which tries local first, falls back to Hermes NVIDIA chain.

## Test Results

| Method | Status | Latency |
|--------|--------|---------|
| `curl localhost:8081/v1/chat/completions` | ✅ Works | 1-2s |
| `llm-local "prompt"` | ✅ Works | 1-2s |
| `hermes chat --provider nvidia --model "nvidia/..."` | ✅ Works | 5-10s |
| `hermes chat --provider llamacpp --model deepseek-coder-v2-16b` | ❌ Hangs | ∞ |

## Configuration (Working)

```yaml
# ~/.hermes/config.yaml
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
  provider: nvidia
  default: nemotron-3-ultra-550b-a55b
  aliases:
    local-coder: llamacpp/deepseek-coder-v2-16b
```

## Systemd Service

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

## Files Created This Session

- `/home/thomas/LivingCode/scripts/llm_local.py` — Main wrapper script
- `/home/thomas/LivingCode/scripts/AGENT_LLM_QUICKREF.md` — Agent quick reference
- `/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py` — Smart wrapper with fallback
- Updated cron wrappers in `/home/thomas/.hermes/scripts/wrappers/` and `/home/thomas/.hermes/scripts/`

## Next Steps / TODO

- [ ] Report Hermes CLI llamacpp provider bug upstream
- [ ] Test if newer Hermes version fixes the issue
- [ ] Consider adding llama.cpp native Python bindings as alternative to HTTP