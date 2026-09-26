---
name: llama-cpp-dashboard
description: "Web dashboard for llama.cpp model management"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [llama, dashboard, ai, model-management, web-interface]
    related_skills: [hermes-agent, systemd, python-debugpy]
---

# Llama.cpp Dashboard Skill

Provides a web-based dashboard for managing llama.cpp servers: loading/unloading models, switching models, generating text, and configuring systemd autostart.

## Trigger
When you need to manage a local llama.cpp server via a web interface, especially for development or testing multiple models, or when you want an easy way to switch models and generate text without touching the command line.

## Description
This skill sets up a Flask-based dashboard that communicates with a running llama.cpp server (default port 8080). It allows you to:
- Start/stop the llama.cpp server with a selected model
- Switch between models without restarting the whole dashboard
- Generate text from prompts with configurable parameters
- Monitor server status
- Optionally install as a systemd user service for autostart on login

The dashboard includes a system prompt to encourage concise, direct answers in Russian (or any language you configure).

## Requirements
- A working llama.cpp server binary (e.g., from https://github.com/ggerganov/llama.cpp)
- Model files in GGUF format (split parts must be combined into single .gguf files)
- Python 3 with Flask installed (`pip3 install flask`)
- Optional: systemd for autostart

## Setup Steps

1. **Prepare model files**
   - If you have split model files (e.g., `*-00001-of-00002.gguf`, `*-00002-of-00002.gguf`), combine them:
     ```bash
     cat part1.gguf part2.gguf > combined.gguf
     ```
   - Place all combined .gguf files in a directory, e.g., `/home/thomas/models/ollama_models/`.

2. **Install Flask**
   ```bash
   pip3 install flask
   ```

3. **Edit the dashboard configuration**
   - Open `/home/thomas/models/dashboard.py`
   - Adjust `MODELS_DIR` if your models are elsewhere.
   - Edit the `MODELS` dictionary to match your model files:
     - Key: the name that appears in the dropdown
     - Value: object with `file` (filename), `ctx` (context size, usually 8192), `ngl` (GPU layers, 99 for full offload)
   - Ensure the `LLAMA_SERVER` path points to your compiled `llama-server` binary.

4. **Test the dashboard manually**
   ```bash
   cd /home/thomas/models
   python3 dashboard.py &
   ```
   - Open http://127.0.0.1:5000 in a browser.
   - Use the interface to load a model and generate text.

5. **Install as systemd service (optional but recommended for autostart)**
   - Copy the service file to `~/.config/systemd/user/`:
     ```
     [Unit]
     Description=Llama.cpp Model Dashboard
     After=network.target

     [Service]
     Type=simple
     WorkingDirectory=/home/thomas/models
     ExecStart=/usr/bin/python3 /home/thomas/models/dashboard.py
     Restart=on-failure
     RestartSec=5

     [Install]
     WantedBy=default.target
     ```
   - Enable and start:
     ```bash
     systemctl --user daemon-reload
     systemctl --user enable llama-dashboard.service
     systemctl --user start llama-dashboard.service
     ```
   - Check status: `systemctl --user status llama-dashboard.service`
   - View logs: `journalctl --user -u llama-dashboard.service -f`

## Usage
- Navigate to http://127.0.0.1:5000
- Select a model from the dropdown
- Click "Загрузить модель" (Load Model) to start the server with that model
- Click "Переключить модель" (Switch Model) to change to another model without stopping the dashboard
- Enter a prompt, adjust `n_predict` (max tokens) and `temperature` (lower for more deterministic output), click "Сгенерировать" (Generate)
- The response appears in the result area below the form
- Click "Статус" (Status) to see current server state
- Click "Выгрузить модель" (Unload Model) to stop the llama.cpp server (dashboard remains)

## Living Code 23:00→07:00 Schedule (Dipsi)

When the llama.cpp server is meant to run as the **night-shift coder** (picking up tasks from the kurilka journal at 23:00, off at 07:00), there is a recurring failure mode that survives simple `systemctl enable`: the cron jobs that start/stop the server get **silently paused** (e.g. by an `hermes cron pause` from a different agent or session), and the user only notices weeks later when "Dipsi didn't code anything last night."

### Canonical layout on torquemada (27.08.26)
```
~/LocalLLM/deepseek-coder-v2-16b-Q4_0.gguf     # model, kept here, NOT in ~/Downloads
~/.hermes/scripts/llama-server-start.sh         # kills zombies on :8080/:8081, then starts fresh
~/.hermes/scripts/llama-server-stop-living-code.sh
~/.hermes/scripts/llama-proxy.py                # OpenAI-compat proxy → llama.cpp, listens :8082
```
The start script must `--port 8081` and **must** first kill any stray process holding the port (`pkill -9 -f llama-server || true`) — manual launches with truncated args (`-c 512 -t 4`) have been observed squatting :8080 while the cron tries :8081, which makes the cron appear to "start successfully" but with a server that immediately 400s anything longer than 512 tokens.

### Cron wiring (verify on every visit)
```bash
hermes cron list | grep -E "llama-server"
# Expect two rows, both enabled=true, state=scheduled:
#   llama-server-living-code       schedule="0 23 * * *"
#   llama-server-stop-living-code  schedule="0 7  * * *"
```
If either shows `enabled=false` / `state=paused` → resume it:
```bash
hermes cron resume <job_id>     # repeat for the second one
```
This is the **#1 reason** "Dipsi is silent again" reports happen.

### Health probe recipe (the one the user trusts)

A green `/health` is **not** proof the server works. The user explicitly demanded a real completion before any "ready" claim. Use the full probe:

```bash
time curl -s --max-time 180 http://127.0.0.1:8081/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"local","messages":[{"role":"user","content":"Напиши одно предложение о том, кто такой Дипси в этом доме."}],"max_tokens":150,"temperature":0.3}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['choices'][0]['message']['content']); print('TOK:', d.get('usage'))"
```

Expected on a healthy deepseek-coder-v2-16b Q4_0 + Vulkan 780M: ~70 completion tokens, **6–10 tok/s**, sensible Russian sentence about Dipsi.

Failure modes the probe surfaces (which `/health` does NOT):
- `curl: (7) Couldn't connect` → server not up (cron skipped, or start script killed by 02-from-tg pause).
- `curl: (52) Empty reply` → port held by a zombie with truncated `-c 512` (run `ss -tlnp | grep 8081`, then `kill -9`).
- HTTP 200 but content is `null` / garbage / repetitive → context got truncated; check start script args.

### Pitfalls
- **Health ≠ working**: never claim "ready" on `/health` alone for the night-shift role. Run the curl completion probe above.
- **Paused crons look invisible**: `hermes cron list` does not surface paused jobs prominently — always grep.
- **Split model files**: llama.cpp cannot use split parts directly; you must combine them into a single .gguf file before use.
- **Port conflict**: If another service is using port 8080, the server will fail to start. Change `--port` in the dashboard config or stop the conflicting service.
- **The "magic port 8080" zombie**: a stray `llama-server -c 512 -t 4 -b 32` started manually on the wrong port silently breaks the cron path. Always `pkill -9 -f llama-server` before restart.
- **Skill for related setup**: see `local-llm-user-setup` and `llamacpp-integration` for one-time wiring; this section is the **runtime** half.
- **GPU layers**: Ensure `ngl` matches your GPU capability; setting too high may cause errors. For AMD with ROCm, you may need `HIP_VISIBLE_DEVICES=0` set in the environment (already done in the script).
- **Temperature**: High temperature (>0.7) can cause verbose or off-topic answers; for code or factual answers, keep it ≤0.2.
- **Context size**: If you get truncation errors, reduce `n_predict` or ensure your prompt+response fits within `ctx`.
- **First load delay**: Starting the server takes a few seconds (model loading). Subsequent switches are faster as the server restarts with the new model.
- **Browser cache**: If the dashboard doesn't update after editing, hard-refresh (Ctrl+Shift+R) or disable cache in dev tools.

## References
- [llama.cpp GitHub](https://github.com/ggerganov/llama.cpp)
- [GGUF format explanation](https://github.com/ggerganov/llama.cpp/blob/master/docs/gguf.md)
- [Flask documentation](https://flask.palletsprojects.com/)

## Related Skills
- `hermes-agent` (for managing Hermes itself)
- `systemd` (if exists) for service management
- `python-debugpy` (if debugging needed)

## Support Files
- `templates/dashboard.py` — the working dashboard script (copy from `/home/thomas/models/dashboard.py`)
- `references/model-combine.md` — instructions for combining split GGUF files
- `references/systemd-service.md` — example systemd unit file