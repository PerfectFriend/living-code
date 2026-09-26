# Ollama Custom Model Configuration Reference

## Session Context (2026-08-19)

User ran into multiple issues configuring a custom Ollama model (`qwen2.5-coder:7b-64k`) with 65536 context length in Hermes Agent.

## Full Audit Results (2026-08-19)

### 1. Installed Model
| Model | ID | Size | Context (model) | Context (runtime) | Quant | Capabilities |
|-------|-----|------|-----------------|-------------------|-------|--------------|
| qwen2.5-coder:7b-64k | 45eef0902f56 | 4.7 GB | 32768 | **65536** | Q4_K_M | completion, tools, insert |

**Note:** Model is a custom derivative of `qwen2.5-coder:7b` with `num_ctx=65536` set in Modelfile. Ollama runtime shows `num_ctx 65536` confirmed via `ollama show`.

### 2. Systemd Configuration
**Base unit:** `/etc/systemd/system/ollama.service`
- Runs as user `ollama`, group `ollama`
- Restart always, 3s delay

**Drop-in override:** `/etc/systemd/system/ollama.service.d/override.conf`
```ini
[Service]
Environment="OLLAMA_CONTEXT_LENGTH=65536"
```
This sets default `num_ctx` for all requests without explicit override.

### 3. Environment Variables
```
OLLAMA_NUM_GPU_LAYERS=35    # All 35 layers on AMD 780M (ROCm)
OLLAMA_CONTEXT_LENGTH=65536  # From systemd override
```

### 4. Model Storage
```
/usr/share/ollama/.ollama/models/
├── blobs/      # GGUF files (content-addressed)
└── manifests/  # sha256 -> blob mapping
```
Owner: `ollama:ollama`

### 5. Ollama Version
```
0.32.14
```

### 6. GPU Offload
- All 35 layers on AMD Radeon 780M (ROCm)
- Shared VRAM: 24GB LPDDR5X unified memory
- 120+ GB/s bandwidth

---

## Key Findings

### 1. Creating a Custom Model with Extended Context
```bash
# Create Modelfile
cat > /tmp/Modelfile << 'EOF'
FROM qwen2.5-coder:7b
PARAMETER num_ctx 65536
EOF

# Create the model
ollama create qwen2.5-coder:7b-64k -f /tmp/Modelfile
```

### 2. Hermes Config for Custom Ollama Model (ollamacustom provider)

```yaml
model:
  provider: ollamacustom
  base_url: http://localhost:11434/v1
  default: qwen2.5-coder:7b-64k

providers:
  ollamacustom:
    name: Ollama
    base_url: http://localhost:11434/v1
    model: qwen2.5-coder:7b-64k
    discover_models: false
    models:
      qwen2.5-coder:7b-64k:
        context_length: 65536
        thinking: false  # Critical: disables thinking for models that don't support it
    context_length: 65536

auxiliary:
  compression:
    model: qwen2.5-coder:7b-64k
    base_url: http://localhost:11434/v1
    context_length: 65536

models:
  - qwen2.5-coder:7b-64k
```

### 3. Critical Settings

| Setting | Value | Why |
|---------|-------|-----|
| `provider: ollamacustom` | Not `ollama` | Custom provider avoids cloud model recommendations |
| `discover_models: false` | Prevents UI from showing all Ollama models | Only shows explicitly listed models |
| `thinking: false` | Per-model config | Fixes "does not support thinking" HTTP 400 error |
| `context_length: 65536` | Provider, model, AND compression level | Triple redundancy ensures 64k context is used |
| `OLLAMA_CONTEXT_LENGTH=65536` | Systemd drop-in | Sets Ollama server default for any request |

### 4. Common Pitfalls

1. **Agent cannot write to `~/.hermes/config.yaml`** - Hermes blocks agent writes to config. User must apply manually via terminal:
   ```bash
   cat > ~/.hermes/config.yaml << 'EOF'
   # ... config content ...
   EOF
   ```

2. **"Recommended" cloud models (glm-5.2, minimax-m3, gemma4) are hardcoded in UI** - Cannot be disabled via config. Only workaround: use `ollamacustom` provider and `discover_models: false`.

3. **Model name mismatch** - The `default` field must exactly match the model name in `models:` and what Ollama returns (`ollama list`).

4. **Thinking parameter** - Hermes defaults to enabling thinking for "coder" models. Must explicitly disable per-model: `thinking: false`.

5. **Model context vs runtime context** - Base model has 32k context, but runtime runs at 64k via rope scaling. Quality may degrade at tail.

### 5. Verification Commands
```bash
# Check Ollama serves the model
curl -s http://localhost:11434/v1/models | jq '.data[].id'

# Check model context in Ollama
ollama show qwen2.5-coder:7b-64k | grep -i context

# Check systemd override
cat /etc/systemd/system/ollama.service.d/override.conf

# Check service status
systemctl status ollama --no-pager

# Check GPU layers
env | grep OLLAMA_NUM_GPU_LAYERS

# Verify Hermes config
cat ~/.hermes/config.yaml

# Test model
hermes chat -q --model ollamacustom/qwen2.5-coder:7b-64k "Write a hello world in Python"
```

### 6. Full Working Hermes Config (from live session)

```yaml
model:
  provider: ollamacustom
  base_url: http://localhost:11434/v1
  default: qwen2.5-coder:7b-64k

providers:
  ollamacustom:
    name: Ollama
    base_url: http://localhost:11434/v1
    model: qwen2.5-coder:7b-64k
    discover_models: false
    models:
      qwen2.5-coder:7b-64k:
        context_length: 65536
        thinking: false
    context_length: 65536

agent:
  max_iterations: 60
  reasoning_effort: ''

terminal:
  backend: local
  cwd: /home/thomas/models

auxiliary:
  compression:
    model: qwen2.5-coder:7b-64k
    base_url: http://localhost:11434/v1
    context_length: 65536

_config_version: 37
models:
  - qwen2.5-coder:7b-64k

plugins:
  enabled: []
```

---

## Template: Minimal Working Config

```yaml
model:
  provider: ollamacustom
  base_url: http://localhost:11434/v1
  default: YOUR_MODEL_NAME

providers:
  ollamacustom:
    name: Ollama
    base_url: http://localhost:11434/v1
    model: YOUR_MODEL_NAME
    discover_models: false
    models:
      YOUR_MODEL_NAME:
        context_length: 65536
        thinking: false
    context_length: 65536

agent:
  max_iterations: 60
  reasoning_effort: ''

terminal:
  backend: local
  cwd: /home/thomas/models

auxiliary:
  compression:
    model: qwen3-coder:latest
    base_url: http://localhost:11434/v1
    context_length: 65536

_config_version: 37
models:
  - qwen3-coder:latest

plugins:
  enabled: []
```

Replace `YOUR_MODEL_NAME` with the actual Ollama model tag (e.g., `qwen2.5-coder:7b-64k`).