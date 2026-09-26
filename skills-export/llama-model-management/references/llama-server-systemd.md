# Llama.cpp Server Systemd Service Template

For running the llama.cpp server as a user systemd service (auto-start on login, auto-restart on crash).

## Service File: `~/.config/systemd/user/llama-server.service`

```ini
[Unit]
Description=Llama.cpp Server (DeepSeek-Coder-V2 16B)
After=network.target

[Service]
Type=simple
Environment=LD_LIBRARY_PATH=/home/thomas/llama-b10470
Environment=HIP_VISIBLE_DEVICES=0
WorkingDirectory=/home/thomas/llama-b10470
ExecStart=/home/thomas/llama-b10470/llama-server -m /home/thomas/deepseek-coder-v2-16b-Q4_0.gguf -ngl 99 -c 8192 --port 8080 --host 0.0.0.0
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

## Key Settings Explained

| Setting | Value | Reason |
|---------|-------|--------|
| `LD_LIBRARY_PATH` | `/home/thomas/llama-b10470` | Required for llama.cpp shared libs (libggml, libllama, etc.) |
| `HIP_VISIBLE_DEVICES` | `0` | AMD GPU (Radeon 780M / gfx1103) - only Vulkan works, ROCm unsupported |
| `-ngl 99` | 99 layers | Offload all possible layers to GPU |
| `-c 8192` | 8192 context | **Critical**: 160k OOMs on 24GB unified memory |
| `--port 8080` | 8080 | Default llama.cpp server port |
| `--host 0.0.0.0` | 0.0.0.0 | Bind all interfaces for LAN access |

## Commands

```bash
# Install & enable
systemctl --user daemon-reload
systemctl --user enable llama-server.service
systemctl --user start llama-server.service

# Status & logs
systemctl --user status llama-server.service
journalctl --user -u llama-server.service -f

# Restart after config changes
systemctl --user restart llama-server.service
```

## Health Check

```bash
curl http://localhost:8080/health
# Returns: {"status":"ok"} when ready
```

## Troubleshooting

### "couldn't bind HTTP server socket" (port 8080 in use)
```bash
pkill -f llama-server
systemctl --user restart llama-server.service
```

### Model loads but health stays 503 "Loading model"
Wait 20-30s for 16B model to load into VRAM. Check logs: `journalctl --user -u llama-server.service -f`

### Hermes config mismatch
Ensure Hermes config matches server context:
```bash
hermes config set providers.llamacpp.context_length 8192
hermes config set providers.llamacpp.models.deepseek-coder-v2-16b.context_length 8192
```