# Troubleshooting Guide for Llama.cpp Dashboard

## Common Issues and Solutions

### 1. Port Already in Use (Address already in use)
**Symptom:** 
- "Address already in use" error when starting dashboard
- Systemd service fails with exit code 1
- Journal shows: "Port 5000 is in use by another program"

**Solution:**
```bash
# Find what's using port 5000
ss -tlnp | grep :5000

# Kill the process (replace PID with actual value)
kill <PID>

# Or change the port in dashboard.py:
# - Change app.run(port=5000) to another port like 5001
# - Change SERVER_URL = "http://localhost:5000" to match
```

### 2. Flask Not Installed
**Symptom:**
- ModuleNotFoundError: No module named 'flask'
- Systemd service fails repeatedly

**Solution:**
```bash
# Install Flask system-wide
sudo apt install python3-flask

# Verify installation
python3 -c "import flask; print('Flask version:', flask.__version__)"
```

### 3. Model Files Not Found
**Symptom:**
- FileNotFoundError: Model file not found
- Dashboard shows errors when trying to load models

**Solution:**
```bash
# Check your models directory
ls -la /home/thomas/models/ollama_models/

# Ensure files match those in MODELS dictionary:
# dashboard.py and manage_models.py both have MODELS dict
# Example entry: "qwen2.5-7b": {"file": "qwen2.5-coder-7b-q4_k_m.gguf", ...}

# If needed, download models or update the MODELS dict
```

### 4. Systemd Service Fails to Start
**Symptom:**
- systemctl --user status llama-dashboard.service shows "failed"
- Journal shows various errors depending on root cause

**Solution:**
```bash
# Check the logs
journalctl --user -u llama-dashboard.service -n 20 --no-pager

# Common fixes based on error:
# - Flask not installed → see above
# - Port conflict → see above  
# - Model path wrong → verify MODELS dict and file existence
# - Permission issues → check file permissions on scripts
```

### 5. GPU Visibility Issues (AMD/HIP)
**Symptom:**
- Server starts but doesn't utilize GPU
- llama-server shows low performance or falls back to CPU
- HIP_VISIBLE_DEVICES errors in logs

**Solution:**
```bash
# Verify AMD GPU is visible
rocminfo | grep gpu

# The scripts already set: export HIP_VISIBLE_DEVICES=0
# Adjust if you have multiple GPUs or different setup
# For NVIDIA, you might need CUDA_VISIBLE_DEVICES instead
```

### 6. Dashboard Not Accessible
**Symptom:**
- Cannot connect to http://127.0.0.1:5000
- Connection refused or timeout

**Solution:**
```bash
# Check if dashboard process is running
ps aux | grep dashboard.py

# Check if port is listening
ss -tlnp | grep :5000

# Check systemd service status
systemctl --user status llama-dashboard.service

# Check firewall (if applicable)
sudo ufw status
```

## Manual Testing Commands

### Test Server Health
```bash
curl -s http://localhost:8080/health
# Should return: {"status":"ok"}
```

### Test Dashboard Health
```bash
curl -s http://localhost:5000/
# Should return HTML dashboard
```

### Test Model Switching
```bash
curl -s -X POST http://localhost:5000/switch \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen2.5-7b"}' | jq .
```

### Test Text Generation
```bash
curl -s -X POST http://localhost:5000/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Hello world","n_predict":10}' | jq .
```

## Directory Structure Reference
After setting up this skill, you should have:

```
/home/thomas/
├── models/
│   ├── dashboard.py              # Web dashboard (this skill)
│   ├── manage_models.py          # CLI model manager (referenced)
│   └── ollama_models/            # Your GGUF model files
│       ├── qwen2.5-coder-7b-q4_k_m.gguf
│       ├── gemma4-26b-q4_k_m.gguf
│       └── ... other models
├── .hermes/
│   └── skills/
│       └── llama-model-management/
│           ├── SKILL.md          # This skill documentation
│           └── references/
│               └── troubleshooting-guide.md  # This file
└── .config/
    └── systemd/
        └── user/
            └── llama-dashboard.service  # Auto-start service
```

## When to Re-run Setup
Re-run the setup process if you:
- Add new model files to your models directory
- Change the port configuration
- Modify the MODELS dictionary in the scripts
- Update system or dependencies that might affect Flask or llama-server