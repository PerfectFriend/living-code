# Living Code Pipeline — llama.cpp Server Cron Management (23:00–07:00)

## Overview

The llama.cpp server runs **only during living code agent hours** (23:00–07:00) via Hermes cron jobs, not as a systemd daemon. This saves RAM when agents aren't running and ensures fresh state daily.

## Cron Jobs

| Job ID | Name | Schedule | Action |
|--------|------|----------|--------|
| `1be98f732053` | `llama-server-living-code` | `0 23 * * *` | Start llama-server |
| `6c2e8046412d` | `llama-server-stop-living-code` | `0 7 * * *` | Stop llama-server |

## Start Script

**Location**: `/home/thomas/.hermes/scripts/llama-server-start.sh`

```bash
#!/bin/bash
LOG_FILE="/home/thomas/llama-server.log"
WORKDIR="/home/thomas/llama-b10470"
BIN="./llama-server"
MODEL="/home/thomas/deepseek-coder-v2-16b-Q4_0.gguf"

# Check if already running
if ss -tlnp | grep -q ':8081'; then
    echo "$(date) INFO: llama-server already running" >> "$LOG_FILE"
    exit 0
fi

cd "$WORKDIR" && nohup "$BIN" \
    -m "$MODEL" \
    -c 160000 -ngl 16 --flash-attn on \
    --cache-type-k q8_0 --cache-type-v q8_0 \
    --mlock --no-mmap --split-mode layer --tensor-split 0.6,0.4 \
    --port 8081 --host 0.0.0.0 \
    >> "$LOG_FILE" 2>&1 &

# Health check wait (30s max)
for i in $(seq 1 30); do
    if curl -s http://localhost:8081/health > /dev/null 2>&1; then
        echo "$(date) INFO: llama-server started" >> "$LOG_FILE"
        exit 0
    fi
    sleep 2
done
echo "$(date) ERROR: llama-server failed to start" >> "$LOG_FILE"
exit 1
```

## Stop Logic (07:00)

```bash
# In cron job prompt or separate script
if ss -tlnp | grep -q ':8081'; then
    kill $(pgrep -f "llama-server.*8081")
    echo "$(date) INFO: llama-server stopped" >> /home/thomas/llama-server.log
fi
```

## Systemd Service — DISABLED

```bash
sudo systemctl stop llama-server && sudo systemctl disable llama-server
# Verify:
systemctl is-enabled llama-server  # should be "disabled"
```

## Memory Management

### Swap Cleanup (run after stopping llama-server)

```bash
# Clear swap completely
sudo swapoff -a
sudo mkswap /swapfile
sudo swapon /swapfile

# Drop caches
sync && echo 3 | sudo tee /proc/sys/vm/drop_caches
```

### Before/After (observed 2026-08-20)

| Metric | Before | After |
|--------|--------|-------|
| RAM used | 4.4 GiB | 7.2 GiB (Hermes + browsers) |
| Swap used | 2.9 GiB | 0 B |
| Available | 10 GiB | 8.2 GiB |

**Note**: llama-server held ~8.6 GiB RSS + 12.4 GiB peak + 21.6 GiB swap. Stopping it and clearing swap freed ~30 GiB virtual memory.

## Hermes Provider Config (Working)

```yaml
providers:
  llamacpp:
    name: "llama.cpp (DeepSeek-Coder-V2-Lite 16B)"
    base_url: "http://localhost:8081/v1"
    model: "deepseek-coder-v2-16b"
    discover_models: false
    models:
      deepseek-coder-v2-16b:
        context_length: 160000
        thinking: false
    context_length: 160000
```

## Pipeline Behavior

- **23:00** → llama-server starts, agents use `llamacpp` provider (deepseek 160k ctx)
- **07:00** → llama-server stops, port 8081 free
- **07:00–23:00** → agents fall back to NVIDIA cloud models via `nvidia` provider

## Verification Checklist

At 23:00 cron run:
- [ ] `llama-server-start.sh` executes
- [ ] `curl -s http://localhost:8081/health` → `{"status":"ok"}`
- [ ] Test generation < 5s
- [ ] Log entry in `/home/thomas/llama-server.log`

At 07:00 cron run:
- [ ] Process killed
- [ ] Port 8081 free (`ss -ltnp | grep 8081` empty)
- [ ] Log entry written

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Server won't start | Check `/home/thomas/llama-server.log`; verify model path exists |
| Health check fails | Increase wait time in script; check Vulkan/RADV errors in journalctl |
| Port already in use | `kill $(pgrep -f "llama-server.*8081")` then retry |
| High memory pressure | Run swap cleanup; ensure no other heavy processes |

## Related Files

- Start script: `/home/thomas/.hermes/scripts/llama-server-start.sh`
- Log file: `/home/thomas/llama-server.log`
- Model: `/home/thomas/deepseek-coder-v2-16b-Q4_0.gguf`
- Binary: `/home/thomas/llama-b10470/llama-server`