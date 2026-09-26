---
name: llamacpp-integration
description: Set up Hermes to use local llama.cpp server.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
tags: [llamacpp, llama, llm, model, inference, config, dashboard]

---
# LlamaCPP Integration Skill

This skill enables Hermes Agent to work with a locally hosted llama.cpp server, allowing agents to use LLMs via the `llamacpp` provider without relying on remote APIs.

## 📋 When to Use
- You want Hermes to use a local LLM (e.g., quantized GGUF models) for chat, code generation, or tool use.
- You have a llama.cpp server running on `http://localhost:8080/v1` (or another port).
- You need to set a sufficient context window (>= 65536 tokens) for Hermes agent loops.
- You want to manage models via a simple dashboard or the `manage_models.py` helper.

## 🛠️ Setup Steps

### 1. Prepare the Model Files
Place your GGUF model files (including split parts if applicable) in `/home/thomas/models/ollama_models/`.
If your model comes in multiple parts (e.g., `*-00001-of-0002.gguf`), concatenate them:
```bash
cat model-00001-of-0002.gguf model-00002-of-0002.gguf > model.gguf
```
Ensure the resulting file is named exactly as referenced in `MODELS` (see below).

### 2. Configure Hermes Agent
Edit `~/.hermes/config.yaml` (or the profile-specific config) under the `providers:` section:

```yaml
providers:
  llamacpp:
    type: llamacpp
    base_url: http://localhost:8080/v1   # matches your llama.cpp server endpoint
    model: qwen2.5-7b-instruct-q4_k_m.gguf   # filename in ollama_models/
```

Set the model as default and provider:
```yaml
model:
  base_url: http://localhost:8080/v1
  default: llamacpp
  provider: llamacpp
  context_length: 65536   # must be >= 64K for Hermes agent
```

### 3. Start the llama.cpp Server
Use the provided helper script:
```bash
cd /home/thomas/models
python3 manage_models.py start qwen2.5-7b-instruct-q4_k_m
```
Or start the server directly:
```bash
HIP_VISIBLE_DEVICES=0 /home/thomas/llama-b10470/llama-server \
  -m /home/thomas/models/ollama_models/qwen2.5-7b-instruct-q4_k_m.gguf \
  -ngl 99 -c 65536 --port 8080 --host 0.0.0.0
```
The server will be available at `http://localhost:8080/v1`.

### 4. (Optional) Use the LlamaCPP Dashboard
A lightweight web dashboard is available at `http://127.0.0.1:5000` (served by `/home/thomas/models/dashboard.py`). It lets you:
- Start/stop/switch models.
- View server status.
- Generate test text.
The dashboard is managed via a systemd user service `llama-dashboard.service` (enabled via `loginctl enable-linger $USER`).

### 5. Verify Integration
Run a simple chat:
```bash
hermes chat -q "Привет как дела?" -m llamacpp
```
You should receive a concise Russian reply.

## ⚙️ Parameters & Tuning
- **ctx**: Context length in tokens (set to 65536 or higher if your model supports it).
- **ngl**: Number of GPU layers offload (adjust based on your GPU memory; 99 means full offload if possible).
- **temperature**: Lower values (0.0‑0.2) yield more deterministic outputs; higher values increase creativity.
- **repeat_penalty**: >1.0 reduces repeated phrases (we use 1.1).
- **top_k**: Limits sampling to top‑k tokens (we use 40).
- **stop**: Sequences that halt generation (we use `["\\n"]` to stop at first newline).

## 🧪 Troubleshooting
- **Connection error**: Ensure the llama.cpp server is running and reachable at the `base_url`. Check with `curl http://localhost:8080/v1/health`.
- **Model not found**: Verify the filename in `config.yaml` matches the file in `ollama_models/` (including split concatenation).
- **Context too low**: Hermes requires `context_length >= 65536`. Increase in `config.yaml` under `model:`.
- **Server fails to start**: Check logs (`llama.out` or terminal output) for errors like missing files or invalid split names.

## 📚 References
- llama.cpp server documentation: https://github.com/ggerganov/llama.cpp
- GGUF model format: https://github.com/ggerganov/llama.cpp/blob/master/docs/gguf.md
- Hermes provider configuration: https://hermes-agent.nousresearch.com/docs/configuration#providers