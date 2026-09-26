# Llama.cpp + Hermes Integration Notes

## Context Length Mismatch Issue

**Problem**: Hermes reads `n_ctx` from llama-server's `/v1/models` live probe (default 32768 for many models) instead of `custom_providers.context_length` configured in `~/.hermes/config.yaml`.

**Error**: `Model ... has a context window of 32,768 tokens, which is below the minimum 64,000`

**Root cause**: `get_model_context_length()` in Hermes prioritizes live model metadata over config overrides.

**Workarounds**:
1. Patch Hermes to prefer `config_context_length` when explicitly set
2. Ensure llama-server reflects `-c` value in `/v1/models` response (currently doesn't)
3. Use `--model` flag with explicit context via provider params

## UI Improvements Applied

### Prompt Input Field
- **Before**: `<input type="text">` - single line, ~2-3 words visible
- **After**: `<textarea>` with `rows=4`, `style="width:100%; max-width:600px; min-height:80px;"` - multi-line, comfortable for long prompts

### System Prompt Removal
- **Issue**: Injected system prompt "Ты — полезный ассистент. Отвечай кратко и по делу на русском языке." caused infinite self-repetition loops
- **Fix**: Removed all injected system prompts; user prompts drive behavior directly

## Configuration Template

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
    base_url: http://localhost:8080  # NOT /v1 - llama.cpp uses /completion endpoint
    model: Qwen3.8-27B-UD-IQ1_M.gguf
```

## Llama-server Launch Command

```bash
/home/thomas/llama-b10470/llama-server \
    -m /home/thomas/models/ollama_models/Qwen3.8-27B-UD-IQ1_M.gguf \
    -c 65536 \
    -ngl 99 \
    --host 0.0.0.0 \
    --port 8080
```

- `-c 65536`: Context window (64K tokens)
- `-ngl 99`: GPU layers (99 = all possible on Radeon 780M)
- `--host 0.0.0.0`: Listen on all interfaces
- `--port 8080`: API port

## Endpoints

| Purpose | Endpoint | Notes |
|---------|----------|-------|
| Generation | `POST /completion` | llama.cpp native (not `/v1/completions`) |
| Models list | `GET /v1/models` | OpenAI-compatible, returns `n_ctx: 32768` (incorrect default) |
| Health | `GET /health` | Returns `{"status":"ok"}` |

## Tested Models

| Model | Size | Quant | Context | Status |
|-------|------|-------|---------|--------|
| qwen2.5-coder-7b-q4_k_m.gguf | ~4GB | Q4_K_M | 65536 | ✅ Working |
| Qwen3.8-27B-UD-IQ1_M.gguf | 6.3GB | IQ1_M | 65536 | ✅ Working |

## Voice Pipeline Status

| Component | Engine | Status |
|-----------|--------|--------|
| TTS | Piper (ru_RU-irina-medium) | ✅ Working |
| STT | faster-whisper (base) | ✅ Working |
| Voice Clone | XTTS v2 (CPU) | ✅ Working |

## Files Modified This Session

- `/home/thomas/.hermes/skills/llama-cpp-dashboard/templates/dashboard.py` - Updated prompt field, context to 65536, removed system prompt
- `/home/thomas/.hermes/config.yaml` - Updated model config
- `/home/thomas/.hermes/hermes-agent/plugins/model-providers/llamacpp/__init__.py` - Created provider plugin
- `/home/thomas/.hermes/hermes-agent/plugins/model-providers/llamacpp/plugin.yaml` - Created plugin manifest