---
name: llama-model-management
description: "Manage Llama.cpp server with web UI and systemd auto-start."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [llama, ai, model, dashboard, systemd, web-interface]
    related_skills: [hermes-agent, godmode-coder, turbocoder]
---
# Llama.cpp Model Management Skill

## Overview
This skill provides a complete workflow for managing Llama.cpp servers including:
- Model file management and switching
- Web-based dashboard for monitoring and control
- Systemd service integration for auto-start on boot
- REST API for programmatic control
- Text generation capabilities

## Files Created
This skill creates the following files in `/home/thomas/models/`:
- `dashboard.py` - Flask web dashboard for model management
- `manage_models.py` - Command-line model management utility
- Systemd service file: `~/.config/systemd/user/llama-dashboard.service`

## Workflow
### 1. Model Preparation
Ensure your GGUF model files are in `/home/thomas/models/ollama_models/` or update the MODELS dictionary in the scripts.

### 2. Start the Dashboard
```bash
# Manual start
cd /home/thomas/models && python3 dashboard.py

# Or via systemd (recommended for persistence)
systemctl --user start llama-dashboard.service
```

### 3. Access the Web Interface
Open your browser to: http://127.0.0.1:5000

### 4. Using the Dashboard
- Select a model from the dropdown
- Click "Загрузить модель" (Load Model) or "Переключить модель" (Switch Model)
- Use the generation form to test the model
- Monitor server status in the status panel

### 5. API Endpoints
The dashboard provides these REST endpoints:
- `GET /status` - Check if server is running and current model
- `POST /load` - Load a specific model
- `POST /unload` - Unload current model
- `POST /switch` - Switch to a different model
- `POST /generate` - Generate text from a prompt

## Systemd Service
The skill installs a user systemd service for auto-start:
- Service file: `~/.config/systemd/user/llama-dashboard.service`
- Enabled with: `systemctl --user enable llama-dashboard.service`
- Started with: `systemctl --user start llama-dashboard.service`
- Status: `systemctl --user status llama-dashboard.service`
- Logs: `journalctl --user -u llama-dashboard.service -f`

## Pitfalls and Troubleshooting
### Port Conflicts
If you see "Address already in use" errors:
1. Check what's using the port: `ss -tlnp | grep :5000` (dashboard) or `ss -tlnp | grep :8080` (llama-server)
2. Kill the process: `kill <PID>` or `pkill -f llama-server`
3. Or change the port in dashboard.py (both app.run() and SERVER_URL) / llama-server `--port` argument

### Flask Not Installed
If you get `ModuleNotFoundError: No module named 'flask'`:
```bash
sudo apt install python3-flask
```

### Model Files Not Found
Ensure model files exist in `/home/thomas/models/ollama_models/` and match the filenames in the MODELS dictionary.

### Systemd Service Fails to Start
Check logs with: `journalctl --user -u llama-dashboard.service -n 20` (dashboard) or `journalctl --user -u llama-server.service -n 20` (server)

### GPU Visibility Issues
The scripts set `HIP_VISIBLE_DEVICES=0` for AMD GPU compatibility. Adjust as needed for your hardware.

### Context Length Too Large (OOM on Load)
On systems with limited VRAM/shared memory (e.g., 24GB LPDDR5X unified memory on Radeon 780M), a 160k context will fail to load with "failed to fit params to free device memory". 
**Fix**: Reduce context to 8192 in both:
- llama-server startup: `-c 8192`
- Hermes config: `hermes config set providers.llamacpp.context_length 8192` and `hermes config set providers.llamacpp.models.deepseek-coder-v2-16b.context_length 8192`

### Model File Format
If you have split model files (e.g., `*-00001-of-00002.gguf`, `*-00002-of-00002.gguf`), combine them first:
```bash
cat part1.gguf part2.gguf > combined.gguf
```
llama.cpp cannot load split parts directly. The dashboard expects single .gguf files.

## Security Notes
- The dashboard binds to `0.0.0.0` making it accessible on all network interfaces
- In production, consider restricting access or adding authentication
- No API keys are required for the Llama.cpp server itself
- The dashboard does not implement any authentication - use at your own risk in trusted networks

## Customization
### Changing Models
Edit the `MODELS` dictionary in both `dashboard.py` and `manage_models.py` to add or remove models.

### Changing Ports
Modify these values in both scripts:
- `SERVER_PORT = 5000` (for dashboard)
- Llama.cpp server port: `--port 8080` (can be changed if 8080 is busy)

### Adjusting Generation Parameters
Modify default values in the `/generate` endpoint or pass different values in the request.

## Related Tools
This skill works well with:
- `hermes-agent` - For general Hermes management
- `godmode-coder` - For evolutionary system restoration
- `turbocoder` - For instant session startup