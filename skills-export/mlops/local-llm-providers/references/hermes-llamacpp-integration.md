# Hermes + llama.cpp Integration (torquemada, 2026-08-19)

## Working Configuration

### llama.cpp Server
```bash
# Systemd service: llama-server.service
# Binary: /home/thomas/llama-b10470/llama-server
# Model: /home/thomas/deepseek-coder-v2-16b-Q4_0.gguf
# Port: 8081 (OpenAI-compatible /v1)
```

### Hermes Config (~/.hermes/config.yaml)
```yaml
model:
  default: nemotron-3-ultra-550b-a55b
  provider: nvidia  # REQUIRED - without this Hermes doesn't know which provider to use as default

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

  nvidia:
    name: "NVIDIA Cloud"
    base_url: "https://integrate.api.nvidia.com/v1"
    model: "nemotron-3-ultra-550b-a55b"
    discover_models: false
    models:
      nemotron-3-ultra-550b-a55b: {context_length: 1000000, thinking: true}
      nemotron-3.5-lightning-30b-a3b: {context_length: 128000, thinking: true}
      nemotron-4-340b: {context_length: 128000, thinking: true}
```

## Verified Working Paths

| Method | Status | Latency | Notes |
|--------|--------|---------|-------|
| `curl localhost:8081/v1/chat/completions` | ✅ Works | ~1-2s | 19-20 tok/s, 160k context |
| `hermes chat --provider nvidia --model "nvidia/nemotron-3.5-lightning-30b-a3b"` | ✅ Works | ~5-10s | Cloud API |
| `hermes chat --provider llamacpp --model deepseek-coder-v2-16b` | ❌ **Hangs** | timeout | Hermes CLI bug with llamacpp provider |

## Key Findings

1. **Direct HTTP API to llama.cpp is reliable** - agents should use `curl`/`httpx` directly to `http://localhost:8081/v1/chat/completions` for local inference. Bypasses Hermes CLI entirely.

2. **Hermes CLI `model.provider` must be set** - without `hermes config set model.provider nvidia`, Hermes doesn't know which provider to use as default.

3. **Hermes CLI + llamacpp provider is broken** - times out after 60+ seconds with no response. Likely connection handling bug in Hermes CLI when talking to local OpenAI-compatible endpoint.

4. **NVIDIA model names need prefix** - use `nvidia/nemotron-3.5-lightning-30b-a3b` not just `nemotron-3.5-lightning-30b-a3b`

## Recommended Agent Workflow

```python
# For local llama.cpp (code generation)
import httpx

async def local_llama_cpp(prompt: str, model: str = "deepseek-coder-v2-16b"):
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            "http://localhost:8081/v1/chat/completions",
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 4000,
                "temperature": 0.1
            }
        )
        return resp.json()["choices"][0]["message"]["content"]

# For cloud NVIDIA (review/debug) - use Hermes CLI
subprocess.run(["hermes", "chat", "--provider", "nvidia", 
                "--model", "nvidia/nemotron-3.5-lightning-30b-a3b",
                "-q", prompt], capture_output=True)
```

## Health Checks

```bash
# llama.cpp server health
curl -s http://localhost:8081/health
# {"status":"ok"}

# List models
curl -s http://localhost:8081/v1/models

# NVIDIA API key check
grep NVIDIA_API_KEY ~/.hermes/.env
```