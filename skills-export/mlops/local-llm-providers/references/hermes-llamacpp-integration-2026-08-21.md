# Hermes + llama.cpp (llama-server) Integration — Session 2026-08-21

## Summary
Successfully connected Hermes Agent to a local llama.cpp server (`llama-server` from build b10470) running on AMD Radeon 780M iGPU. Models: Qwen3.8-27B (IQ1_M) and qwen2.5-coder-7b (Q4_K_M).

## Key Differences from Previous Session (hermes-llamacpp-issues.md)

| Aspect | Previous Session | This Session |
|--------|------------------|--------------|
| **Hermes CLI** | `hermes chat --provider llamacpp` hangs | Works with `--provider llamacpp --model` flags |
| **Base URL** | `http://localhost:8081/v1` | `http://localhost:8080` (no `/v1`) |
| **Endpoint** | `/v1/chat/completions` | `/completion` (native) |
| **Context Length** | 160k (deepseek-coder) | 65,536 (Qwen models) |
| **GPU Layers** | 16 (MoE 16B) | 99 (all possible on 780M) |

## Working Configuration

```yaml
# ~/.hermes/config.yaml
model:
  provider: llamacpp
  context_length: 65536
  custom_providers:
    - base_url: "http://localhost:8080"
      models:
        Qwen3.8-27B-UD-IQ1_M.gguf:
          context_length: 65536
providers:
  llamacpp:
    type: llamacpp
    base_url: http://localhost:8080  # NOT /v1
    model: Qwen3.8-27B-UD-IQ1_M.gguf
```

## Provider Plugin Created

```
~/.hermes/hermes-agent/plugins/model-providers/llamacpp/
├── plugin.yaml
└── __init__.py
```

Registers a `ProviderProfile` for llama.cpp with `openai_compatible: false` and custom `get_model_context_length()` override.

## Critical Pitfalls Discovered

### 1. Base URL Must NOT Have `/v1`
- **Wrong**: `base_url: http://localhost:8080/v1`
- **Right**: `base_url: http://localhost:8080`
- llama.cpp server uses `/completion` endpoint, not `/v1/completions`

### 2. Context Length Mismatch
- **Error**: `Model ... has a context window of 32,768 tokens, which is below the minimum 64,000`
- **Cause**: Hermes reads `n_ctx` from `/v1/models` live probe (returns 32768 default), ignoring `custom_providers.context_length`
- **Workaround**: None yet - needs Hermes patch or llama-server fix to report actual `-c` value

### 3. Prompt Input Field Too Small
- **Before**: `<input type="text">` - single line, ~2-3 words
- **After**: `<textarea rows=4 style="width:100%; max-width:600px; min-height:80px;">`

### 4. System Prompt Causes Infinite Loops
- **Issue**: Injected system prompt "Ты — полезный ассистент..." triggers self-repetition
- **Fix**: Removed all injected system prompts

## Llama-server Launch Command

```bash
/home/thomas/llama-b10470/llama-server \
    -m /home/thomas/models/ollama_models/Qwen3.8-27B-UD-IQ1_M.gguf \
    -c 65536 \
    -ngl 99 \
    --host 0.0.0.0 \
    --port 8080
```

## Endpoints Verified

| Purpose | Endpoint | Works |
|---------|----------|-------|
| Generation | `POST /completion` | ✅ |
| Models list | `GET /v1/models` | ✅ (but wrong n_ctx) |
| Health | `GET /health` | ✅ |

## Test Results

```bash
hermes -z "Привет, как дела?" --provider llamacpp --model Qwen3.8-27B-UD-IQ1_M.gguf
# → Привет! У меня всё хорошо, спасибо за вопрос. А как твои дела? 😊
```

## Files Modified

- `/home/thomas/.hermes/skills/llama-cpp-dashboard/templates/dashboard.py` - UI fixes
- `/home/thomas/.hermes/config.yaml` - Config updates
- `/home/thomas/.hermes/hermes-agent/plugins/model-providers/llamacpp/__init__.py` - Provider plugin
- `/home/thomas/.hermes/hermes-agent/plugins/model-providers/llamacpp/plugin.yaml` - Plugin manifest

## Voice Pipeline (Separate but Related)

| Component | Engine | Status |
|-----------|--------|--------|
| TTS | Piper (ru_RU-irina-medium) | ✅ Working |
| STT | faster-whisper (base) | ✅ Working |
| Voice Clone | XTTS v2 (CPU) | ✅ Working |

## Next Steps

1. [ ] Patch Hermes to prefer `config_context_length` over live probe
2. [ ] Or patch llama-server to reflect `-c` in `/v1/models` response
3. [ ] Test with more models (Llama-3.1, etc.)