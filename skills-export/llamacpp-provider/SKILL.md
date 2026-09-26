---
name: llamacpp-provider
description: Enable llama.cpp provider with model switching for Hermes.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [llamacpp, model, provider, ai, local-server]
    related_skills: []
---
# llamacpp-provider

## Skill: llamacpp-provider
Configure Hermes Desktop to use a local llama.cpp server as a model provider with automatic model switching and memory management.

### Trigger
When the user wants to run Hermes agents with a local llama.cpp model provider and needs to switch between multiple models without manual restarting of the server or losing context.

### Prerequisites
- A working llama.cpp server binary (`llama-server`) installed and accessible.
- Model files in GGUF format stored in a known directory (e.g., `/home/thomas/models/ollama_models/`).
- Hermes Desktop installed and configurable via `~/.hermes/config.yaml`.
- Basic command-line tools: `curl`, `python3`.

### Setup
1. **Prepare model files**  
   Ensure each model is a single GGUF file. If you have split parts (e.g., `-00001-of-0002.gguf`), concatenate them:
   ```bash
   cat part1.gguf part2.gguf > model.gguf
   ```
   Do this for all models you intend to use.

2. **Install the model-switching wrapper**  
   Place the following script at `/home/thomas/models/llama_wrapper.py` (make it executable):
   ```python
   #!/usr/bin/env python3
   """
   Wrapper server for llama.cpp that handles dynamic model switching.
   Listens on port 8080, forwards to a backend llama-server on port 8082,
   switching the backend model as requested.
   """
   import os
   import json
   import subprocess
   import requests
   import time
   import sys
   import signal
   from threading import Lock
   from pathlib import Path
   from flask import Flask, request, jsonify, Response

   app = Flask(__name__)

   MODELS_DIR = Path("/home/thomas/models/ollama_models")
   LLAMA_SERVER = "/home/thomas/llama-b10470/llama-server"
   BACKEND_PORT = 8082
   BACKEND_URL = f"http://localhost:{BACKEND_PORT}"

   MODELS = {
       "qwen2.5-7b-instruct-q4_k_m": {
           "file": "qwen2.5-7b-instruct-q4_k_m.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "qwen2.5-7b-instruct-q8_0": {
           "file": "qwen2.5-7b-instruct-q8_0.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "qwen2.5-7b": {
           "file": "qwen2.5-coder-7b-q4_k_m.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "qwen2.5-14b": {
           "file": "qwen2.5-14b-q4_k_m.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "qwen2.5-7b-coder": {
           "file": "qwen2.5-coder-7b-q4_k_m.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "deepseek-coder-16b": {
           "file": "deepseek-coder-v2-16b-q4_k_m.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "gemma4-26b": {
           "file": "gemma4-26b-q4_k_m.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "qwen3.8-27b": {
           "file": "qwen3.8-27b-q2_k.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
       "qwen3-6-27b": {
           "file": "Qwen3.6-27B-Fable-Fus-711-UnHeretic-NM-DAU-NEO-MAX-NEO-IQ2_M.gguf",
           "ctx": 65536,
           "ngl": 99,
       },
   }

   class ModelManager:
       def __init__(self):
           self.current_model = None
           self.server_process = None
           self.lock = Lock()

       def get_model_path(self, model_name):
           if model_name not in MODELS:
               raise ValueError(f"Unknown model: {model_name}")
           return MODELS_DIR / MODELS[model_name]['file']

       def is_server_running(self):
           try:
               resp = requests.get(f"{BACKEND_URL}/health", timeout=2)
               return resp.status_code == 200
           except:
               return False

       def start_server(self, model_name):
           if self.is_server_running():
               self.stop_server()
               time.sleep(2)

           model_config = MODELS[model_name]
           model_path = self.get_model_path(model_name)

           if not model_path.exists():
               raise FileNotFoundError(f"Model file not found: {model_path}")

           cmd = [
               LLAMA_SERVER,
               "-m", str(model_path),
               "-ngl", str(model_config['ngl']),
               "-c", str(model_config['ctx']),
               "--port", str(BACKEND_PORT),
               "--host", "0.0.0.0",
           ]

           env = os.environ.copy()
           env["HIP_VISIBLE_DEVICES"] = "0"

           self.server_process = subprocess.Popen(
               cmd,
               env=env,
               stdout=subprocess.PIPE,
               stderr=subprocess.PIPE
           )

           # Wait for server to be ready
           for _ in range(30):
               try:
                   resp = requests.get(f"{BACKEND_URL}/health", timeout=2)
                   if resp.status_code == 200:
                       break
               except:
                   pass
               time.sleep(1)
           else:
               self.stop_server()
               raise RuntimeError("Server failed to start")

           self.current_model = model_name
           return f"Server started with model: {model_name}"

       def stop_server(self):
           if self.server_process:
               self.server_process.terminate()
               try:
                   self.server_process.wait(timeout=10)
               except subprocess.TimeoutExpired:
                   self.server_process.kill()
           self.server_process = None
           self.current_model = None
           return "Server stopped"

       def forward_request(self, json_data):
           # Forward to backend server
           try:
               resp = requests.post(
                   f"{BACKEND_URL}/completion",
                   json=json_data,
                   timeout=60
               )
           except requests.exceptions.RequestException as e:
               return jsonify({"error": str(e)}), 502
           # Return the backend's response as-is
           return Response(
               resp.content,
               status=resp.status_code,
               headers={"Content-Type": "application/json"}
           )

   manager = ModelManager()

   def signal_handler(sig, frame):
       print('Shutting down wrapper...')
       manager.stop_server()
       sys.exit(0)

   signal.signal(signal.SIGINT, signal_handler)
   signal.signal(signal.SIGTERM, signal_handler)

   @app.route('/v1/completions', methods=['POST'])
   def completions():
       if not request.is_json:
           return jsonify({"error": "Expected JSON"}), 400
       data = request.get_json(silent=True)
       if data is None:
           return jsonify({"error": "Invalid JSON"}), 400
       model_name = data.get("model")
       if model_name is None:
           # If no model specified, use default from config? we could default to first.
           model_name = list(MODELS.keys())[0]
       # Ensure model exists
       if model_name not in MODELS:
           return jsonify({"error": f"Unknown model: {model_name}"}), 400
       with manager.lock:
           if manager.current_model != model_name:
               print(f"Switching model from {manager.current_model} to {model_name}")
               manager.start_server(model_name)
       # Forward request
       return manager.forward_request(data)

   @app.route('/health', methods=['GET'])
   def health():
       # Check backend health
       try:
           resp = requests.get(f"{BACKEND_URL}/health", timeout=2)
           if resp.status_code == 200:
               return jsonify({"status": "ok", "model": manager.current_model}), 200
           else:
               return jsonify({"status": "backend_error", "detail": resp.text}), 502
       except Exception as e:
           return jsonify({"status": "error", "detail": str(e)}), 502

   if __name__ == '__main__':
       # Optionally start with a default model to avoid first request latency
       try:
           default_model = list(MODELS.keys())[0]
           manager.start_server(default_model)
           print(f"Started default model: {default_model}")
       except Exception as e:
           print(f"Could not start default model: {e}")
           print("Wrapper will still work; first request will trigger model load.")
       app.run(host='0.0.0.0', port=8080, debug=False)
   ```
   Make it executable: `chmod +x /home/thomas/models/llama_wrapper.py`.

3. **Create a systemd user service for the wrapper**  
   Create `~/.config/systemd/user/llama-wrapper.service`:
   ```ini
   [Unit]
   Description=Llama.cpp model‑switching wrapper for Hermes
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=simple
   WorkingDirectory=/home/thomas/models
   ExecStart=/usr/bin/python3 /home/thomas/models/llama_wrapper.py
   Restart=on-failure
   RestartSec=5

   [Install]
   WantedBy=default.target
   ```
   Enable and start it:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now llama-wrapper.service
   ```

4. **Configure Hermes Desktop**  
   Edit `~/.hermes/config.yaml` and set the `model` section:
   ```yaml
   model:
     provider: llamacpp
     base_url: http://localhost:8080   # note: no /v1 suffix
     default: qwen2.5-7b-instruct-q4_k_m.gguf
     context_length: 65536
   ```
   Ensure no other `model` sections override this.

5. **(Optional) Disable power saving**  
   To prevent the session from sleeping and stopping the server:
   ```bash
   gsettings set org.gnome.desktop.session idle-delay 0
   gsettings set org.gnome.desktop.screensaver lock-enabled false
   systemctl --user mask sleep.target suspend.target hibernate.target hybrid-sleep.target
   loginctl enable-linger $USER
   xset s off -dpms
   ```

### Usage
- Start Hermes Desktop as usual.
- In the model selection dropdown, choose any model from the list (they correspond to the keys in `MODELS`).
- Hermes will send a request to `http://localhost:8080/v1/completions` with the selected model name.
- The wrapper will detect if the requested model differs from the currently loaded one, stop the current `llama‑server`, start the new one, and forward the request.
- Memory of the previous model is freed when its process terminates.
- Subsequent requests reuse the loaded model until a different one is requested.

### Pitfalls
- **Model files must be single GGUF files.** If you have split parts, concatenate them first; the wrapper does not handle split files.
- **Ensure the llama-server binary supports the `-ngl` and `-c` flags** (standard llama.cpp builds do).
- **Port conflict:** The wrapper uses port 8080 for its API and forwards to a backend on port 8082. Ensure these ports are free.
- **First request latency:** The first request after a model switch includes the time to load the model into memory (typically a few seconds). Subsequent requests are fast.
- **Context length:** Hermes requires at least 64K context; the wrapper sets `ctx: 65536` for all models. If a model truly supports less, you may need to adjust per-model, but most GGUF models support at least this.
- **Memory usage:** Only one model resides in GPU/CPU memory at a time. Switching frees the previous model’s memory.
- **llama.cpp b10470 discovery bug:** Versions of llama.cpp around b10470 have a bug where they advertise `n_ctx: 32768` in the `/v1/models` endpoint regardless of the actual `-c` value used at startup. This can cause Hermes to incorrectly limit context size. Workarounds include:
  * Using a proxy that rewrites the n_ctx value in /v1/models responses (see references/llama-discovery-bug-fix.md)
  * Setting `model.context_length` explicitly in Hermes config to override discovery
  * Using `--disable-mmap` flag when starting llama-server to improve stability
- **Stability tips for llama.cpp on limited VRAM:** 
  * Use `--no-mmap` to prevent memory mapping issues
  * Limit `--ngl` (GPU layers) based on your VRAM availability
  * Use `--parallel 1` to avoid contention on limited hardware
  * Consider `--timeout` values to prevent hanging connections

### References
- https://github.com/ggerganov/llama.cpp – original llama.cpp repository.
- https://github.com/alerce/llamacpp-wrapper – similar idea (not required).