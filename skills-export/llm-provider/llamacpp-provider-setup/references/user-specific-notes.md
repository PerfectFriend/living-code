# User-specific notes for Дипси (local deepseek-coder-v2-16b Q4_0) on AMD 780M

## Environment
- Model: `/home/thomas/LocalLLM/deepseek-coder-v2-16b-Q4_0.gguf` (8.3G)
- Server binary: `/home/thomas/llama-b10470/llama-server`
- VRAM: 8 GB (AMD Radeon RX 6600 XT / 780M? Actually from rocminfo: APU, but VRAM total 8GB)
- Living code hours: 23:00 - 07:00 (cron start/stop)

## Recommended startup parameters (based on session 2026-08-28)
To avoid OOM errors and fit in VRAM:
```bash
cd /home/thomas/llama-b10470 && ./llama-server \\
    -m /home/thomas/LocalLLM/deepseek-coder-v2-16b-Q4_0.gguf \\
    -c 4096 \\
    -ngl 10 \\
    --flash-attn on \\
    --cache-type-k q8_0 \\
    --cache-type-v q8_0 \\
    --load-mode mmap \\
    --parallel 1 \\
    --timeout 120 \\
    --port 8081 \\
    --host 0.0.0.0
```
Notes:
- `-c 4096` reduces context to fit in VRAM with -ngl 10.
- `--load-mode mmap` is required (--no-mmap is deprecated and caused issues).
- The server listens on :8081; a proxy on :8082 rewrites n_ctx for compatibility (see llama-proxy.py).
- For higher GPU utilization, increase -ngl but reduce -c accordingly. Monitor VRAM with `rocm-smi --showmeminfo vram`.

## Testing
After server is ready (check logs for "listening on http://0.0.0.0:8081"):
```bash
curl -s -X POST http://localhost:8081/completion \
     -H "Content-Type: application/json" \
     -d '{"prompt":"Привет, как дела?","max_tokens":50,"temperature":0.7}' | jq .
```
Expected output: a JSON with generated text.

## Hermes configuration
To use this server as the default provider:
```bash
hermes config set providers.llamacpp.type llamacpp
hermes config set providers.llamacpp.base_url http://localhost:8081
hermes config set providers.llamacpp.model deepseek-coder-v2-16b-Q4_0.gguf
hermes config set model.default llamacpp
```
Note: base_url should not have trailing slash and should match the port (8081).

## Troubleshooting
- If you see "failed to fit params to free device memory", reduce -c or -ngl.
- If the server fails to start, check the log at `/home/thomas/llama-server.log`.
- The proxy script (`llama-proxy.py`) must be running on :8082 for n_ctx rewrite if needed by Hermes.