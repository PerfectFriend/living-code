---
name: local-llm-server-management
description: "Manage local llama.cpp servers for Hermes Desktop 24/7."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [llama.cpp, ollama, hermes-desktop, dynamic-model-switching, systemd, 24x7, memory-management, unsloth]
    related_skills: [systemd-service-management, model-management, hermes-desktop-configuration]
---

# Local LLM Server Management

## Overview
Manage local LLM inference servers (llama.cpp, Ollama, vLLM) with dynamic model switching for Hermes Desktop and other clients. Handles model lifecycle, memory management, automatic model switching, and 24/7 operation via systemd.

## Key Components

### 1. llama.cpp Server (torquemada node — LIVING CODE / "Дипси")
- **Port 8081**: The REAL llama-server (OpenAI-compatible `/v1/chat/completions`, `/v1/models`, `/health`). Model: `/home/thomas/LocalLLM/deepseek-coder-v2-16b-Q4_0.gguf`, 65536 ctx, `-ngl 16`, q8_0 KV, `--flash-attn on`, `--no-mmap`, `--parallel 2`.
- **Port 8082**: The n_ctx-rewrite PROXY (`~/.hermes/scripts/llama-proxy.py`). b10470 has a bug: it advertises `n_ctx=32768` on `/v1/models` even when started with `-c 65536`. The proxy intercepts `/v1/models` and rewrites `n_ctx` to the real 65536. Clients that read context from `/v1/models` MUST hit **:8082**, not :8081.
- **Port 8080 = DANGER**: this is llama.cpp's DEFAULT port. If anyone runs `./llama-server` manually without `-p 8081`, it silently lands on :8080 with whatever args were typed (seen: `-c 512 -t 4`, a useless config). The start script greps for `:8081` and never sees this stray → server looks "down" but a zombie is actually holding GPU/RAM. ALWAYS kill strays on the wrong port before starting.
- **Start script**: `~/.hermes/scripts/llama-server-start.sh` (kills strays, launches on :8081, then starts the :8082 proxy).
- **Stop script**: `~/.hermes/scripts/llama-server-stop-living-code.sh` (kills :8081 server + :8082 proxy).
- **CRON-GATE ROOT CAUSE (2026-08-27)**: the server was dead because the two Hermes cron jobs were PAUSED — `llama-server-living-code` (START 23:00, job `1be98f732053`) and `llama-server-stop-living-code` (STOP 07:00, job `6c2e8046412d`). If the server is down during living-code hours, CHECK CRON FIRST: `cronjob action=list`, find those two, confirm `enabled=true`. A paused cron = no auto-start = "server mysteriously not running".

### 2. Model Management
- **Location**: `/home/thomas/LocalLLM/` (CANONICAL — all local-LLM files live here; the old `/home/thomas/models/ollama_models/` path is stale and must not be used for new models)
- **Format**: Single-file .gguf models (split parts must be concatenated: `cat part1 part2 > model.gguf`)
- **Context Length**: 65536 tokens minimum (Hermes requirement)
- **GPU Offload**: `-ngl 99` for full GPU offload on AMD ROCm (`HIP_VISIBLE_DEVICES=0`)

### 3. Hermes Desktop Integration
- **Config**: `~/.hermes/config.yaml`
```yaml
model:
  provider: llamacpp
  base_url: http://localhost:8080   # NO /v1 - Hermes adds it
  default: qwen2.5-7b-instruct-q4_k_m.gguf
  context_length: 65536
```
- **Auxiliary Compression Model**: Must have ≥64K context
```yaml
auxiliary.compression.model: qwen2.5-7b-instruct-q4_k_m.gguf
auxiliary.compression.context_length: 65536
```

### 4. Systemd User Service (24/7 Operation)
```ini
# ~/.config/systemd/user/llama-wrapper.service
[Unit]
Description=Llama.cpp model-switching wrapper for Hermes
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
- Enable: `systemctl --user enable --now llama-wrapper.service`
- Persistence: `loginctl enable-linger $USER` (survives logout/sleep)

### 4. Power Management (24/7)
```bash
# Disable sleep/suspend/hibernate
gsettings set org.gnome.desktop.session idle-delay 0
gsettings set org.gnome.desktop.screensaver lock-enabled false
gsettings set org.gnome.desktop.screensaver idle-activation-enabled false
systemctl --user mask sleep.target suspend.target hibernate.target hybrid-sleep.target
xset s off -dpms
loginctl enable-linger $USER
```

### 6. Model Management Scripts
- **`manage_models.py`**: CLI for start/stop/switch/generate
- **`llama_wrapper.py`**: Flask wrapper with dynamic switching

## Common Operations

### Diagnose a "server is down" during living-code hours (23:00–07:00)
1. `cronjob action=list` → confirm `llama-server-living-code` (23:00) and `llama-server-stop-living-code` (07:00) are `enabled=true`. PAUSED cron is the #1 root cause — re-enable before anything else.
2. `ss -tlnp | grep -E '8080|8081|8082'` — which ports are live?
   - **:8080 only** → a STRAY manual llama-server. `kill` its pid, then run the start script.
   - **nothing** → just run `bash ~/.hermes/scripts/llama-server-start.sh`.
3. Verify for real (never trust the log line "started successfully" alone):
```bash
curl -s --max-time 5 localhost:8081/health
curl -s --max-time 5 localhost:8082/v1/models | python3 -c "import sys,json;d=json.load(sys.stdin);print(d['data'][0]['id'],'n_ctx=',d['data'][0]['meta']['n_ctx'])"
curl -s --max-time 30 localhost:8081/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"local","messages":[{"role":"user","content":"ping"}],"max_tokens":16}' | python3 -c "import sys,json;print(json.load(sys.stdin)['choices'][0]['message']['content'])"
```

### Relaunch safely (kill stray first)
```bash
for p in $(ss -tlnp 2>/dev/null | grep -oP 'pid=\K[0-9]+(?=.*llama-server)'); do kill "$p"; done
sleep 2
bash /home/thomas/.hermes/scripts/llama-server-start.sh
```

### Move a model into canonical storage
`mv` within `/home/thomas` is same-FS → instant, no extra disk used. Never leave `.gguf` in the home root or `~/Downloads`.
```bash
mkdir -p ~/LocalLLM && mv ~/deepseek-coder-v2-16b-Q4_0.gguf ~/LocalLLM/
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Server "down" but a process exists | `ss -tlnp` — if on :8080 it's a STRAY; kill it, the real one is :8081 |
| Port 8080 in use | `for p in $(ss -tlnp|grep -oP 'pid=\K[0-9]+(?=.*llama-server)'); do kill $p; done; bash ~/.hermes/scripts/llama-server-start.sh` |
| /v1/models reports n_ctx=32768 | Hit **:8082** (proxy rewrites to 65536), NOT :8081 — b10470 advertises wrong n_ctx |
| No auto-start at 23:00 | CHECK CRON: `cronjob action=list`, re-enable `llama-server-living-code` + `llama-server-stop-living-code` |
| Model not found | Confirm file in `/home/thomas/LocalLLM/`, path matches start script `MODEL=` |
| Context too small | Start with `-c 65536`; for client reads use :8082 |
| llama.cpp binary | `/home/thomas/llama-b10470/llama-server` |

## Unsloth Studio
- Runs on port 8888 (web UI only, no API)
- Access: `http://localhost:8888`
- For programmatic access, use Unsloth Python API directly

## References
- `references/llama-wrapper.py` - Full wrapper implementation
- `references/manage_models.py` - Model management CLI
- `references/config.yaml` - Hermes config template
- `references/llama-wrapper.service` - Systemd unit file
- `references/ollama-model-config.md` - Ollama model context configuration (num_ctx baked at creation)
- `references/torquemada-living-code-setup.md` - Live "Дипси" topology: ports 8081/8082, stray-:8080 gotcha, cron-gate root cause, start/stop scripts, real verification recipe

## Telegram bot-gateway for the LLM toggle (2026-08-27)

When the user wants physical buttons next to the input field to turn the local LLM server on/off (instead of cron-driven only), run a separate **polling bot** under its own Hermes profile. Do NOT hijack existing report gateways (godmodecoder/reports) — they have no inbound polling and breaking them breaks daily reports.

### Layout
- **Profile dir**: `~/.hermes/profiles/llama-gateway/.env` (chmod 600)
  - `TELEGRAM_BOT_TOKEN` (new bot from @BotFather, OR confirmed-orphan old token)
  - `TELEGRAM_ALLOWED_USERS=<user_id>` (numeric, comma-separated)
  - `LLAMA_PROXY_URL=http://127.0.0.1:8082`
  - `LLAMA_START_SCRIPT` / `LLAMA_STOP_SCRIPT` (the same scripts cron uses)
- **Bot script**: `~/.hermes/scripts/llama_button_bot.py` (single file, stdlib + `python-dotenv`)
  - Reply keyboard with 3 buttons: `🟢 LLM-ON`, `🧪 TEST`, `🔴 LLM-OFF`
  - Allowed-users gate (silently drop unknown user_ids — do not echo, do not leak the bot exists)
  - ON: runs start script, then real-verifies `:8081/health` (proxy-alive check)
  - OFF: runs stop script, then verifies health is now DOWN (no false-positive on rc=0)
  - TEST: real POST to `:8082/v1/chat/completions` with max_tokens=60, replies with text + latency
- **Run mode**: `nohup python3 ~/.hermes/scripts/llama_button_bot.py > ~/.local/share/llama-gateway/bot.log 2>&1 &` OR systemd user unit. NOT inside an existing profile gateway.

### Pitfalls
- **Token re-use check**: BEFORE writing the token to `.env`, `grep -rln <token>` over `/home/thomas/LivingCode`, `/home/thomas/.hermes`, `/home/thomas/scripts`, `~/.config/systemd` to confirm it's truly orphan. Old Living Code scripts sometimes have stale references.
- **chat_id typing**: `from.id` not `chat.id` for the gate — bot may receive messages in groups/channels the user didn't expect.
- **Proxy URL swap in TEST**: hit `:8082` (the n_ctx-rewrite proxy), not `:8081` directly, so the client sees the right context length.
- **Hand-edit gates**: NEVER inline-handle Telegram tokens in shell heredoc without asking; user has burned fingers on this. Always stage through `~/.hermes/profiles/<new>/.env` with chmod 600.
- **Provider registration in `~/.hermes/config.yaml`** is a SEPARATE step from the bot — bot gives buttons, provider makes the model appear in `hermes models list`. If the user reports "model not in menu", the bot is not the cause; check `model.providers` in config.yaml and `models:` whitelist.

## User Preferences (Thomas)
- Language: Russian informal ("братик", "брат мой")
- High autonomy: "заранее разрешаю, можешь не спрашивать"
- 24/7 operation mandatory, no manual intervention
- Frustration with false claims: "хватит обманывать", "не работает"
- Values: automation, zero manual intervention, 24/7 uptime
- Models stored in `/home/thomas/LocalLLM/` (canonical; was `/home/thomas/models/ollama_models/`)
- llama.cpp binary at `/home/thomas/llama-b10470/llama-server`
- Unsloth Studio on port 8888 (web UI only)
- Unsloth models in `~/.unsloth/`