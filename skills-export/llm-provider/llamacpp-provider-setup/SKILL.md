---
name: llamacpp-provider-setup
description: Configure local llama.cpp provider for Hermes
tags: [llm, provider, setup]
---
## Configure Local llama.cpp Provider for Hermes

**Trigger:** User wants to use a locally running llama.cpp server as an LLM provider in Hermes (e.g., for chat, generation, etc.)

### When to Use
- You have a locally running `llama-server` (from llama.cpp) on `http://localhost:8080` (or another host/port).
- You want Hermes to route LLM requests to this local server instead of external APIs.
- You need to set the model name and context size correctly.

### Setup Steps
1. **Ensure llama-server is running**  
   Start the server with sufficient context (e.g., `-c 65536` for 64K tokens) and on the desired port:
   ```bash
   llama-server -m /path/to/model.gguf -c 65536 -ngl 99 --host 0.0.0.0 --port 8080
   ```
   If your build supports `--api`, you may add it, but the `/completion` endpoint works without it.

2. **Test the endpoint**  
   Verify the server responds:
   ```bash
   curl -s -X POST http://localhost:8080/completion \
        -H "Content-Type: application/json" \
        -d '{"prompt":"Привет","n_predict":16}' | jq .
   ```
   You should see a JSON with a `content` field.

3. **Configure Hermes provider**  
   Set the `llamacpp` provider to point to your server:
   ```bash
   hermes config set providers.llamacpp.type llamacpp
   hermes config set providers.llamacpp.base_url http://localhost:8080
   hermes config set providers.llamacpp.model qwen2.5-7b-instruct-q4_k_m.gguf
   hermes config set model.default llamacpp
   ```
   - `base_url` must **not** include `/v1`; the `llamacpp` provider adds the correct endpoint (`/completion`).
   - `model` is the filename of the GGUF model (as used by `llama-server`).

4. **Verify the configuration**  
   ```bash
   hermes config show providers.llamacpp
   hermes config show model.default
   ```

5. **Test via Hermes**  
   Run a quick generation:
   ```bash
   hermes -z "Расскажи короткий анекдот про программиста."
   ```
   You should receive a response from your local model.

### Troubleshooting
- **404 on `/v1/completions`**: This means you have `/v1` in the `base_url`. Remove it; the provider expects the base URL without the version segment.
- **Server not responding**: Ensure `llama-server` is listening on `0.0.0.0:8080` (check with `ss -tlnp | grep :8080`).
- **Model not found**: Confirm the model file path is correct and accessible.
- **Context too large**: If you see OOM errors, reduce `-c` (context size) to match your GPU/VRAM.

### Notes
- The `llamacpp` provider in Hermes uses the `/completion` endpoint (text completion). It does **not** currently support chat mode (`/v1/chat/completions`). If you need chat, consider using the `openai` provider with a local OpenAI‑compatible server (e.g., `text-generation-webui` with `--api`) or wait for future Hermes updates.
- For voice-related tasks, consider using Piper TTS (see `xtts-voice-cloning` skill) as XTTS v2 is broken on ROCm/PyTorch for this hardware.

### References\n- `references/setup-steps.md` – detailed step‑by‑step guide with screenshots (if needed).\n- `scripts/test-connection.sh` – quick verification script.\n- `references/user-specific-notes.md` – user‑specific notes for Дипси (local deepseek‑coder‑v2‑16b Q4_0) on AMD 780M

### Related Skills
- `xtts-voice-cloning` – for voice output (uses Piper TTS as XTTS v2 is unavailable on this hardware).
- `hermes-agent` – for general Hermes configuration (bundled, cannot be edited).