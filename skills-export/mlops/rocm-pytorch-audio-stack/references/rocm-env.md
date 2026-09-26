# ROCm Environment Setup for systemd/cron

## Required Environment Variables

These MUST be set for any process using ROCm PyTorch (systemd services, cron jobs, scripts):

```bash
# Core ROCm + PyTorch library paths
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"

# GPU identification for RDNA 3 (Radeon 780M = gfx1103)
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0
```

## systemd Service Template

For services that need GPU access (e.g., TTS servers, training jobs):

```ini
# /etc/systemd/system/xtts-server.service
[Unit]
Description=XTTS v2 TTS Server
After=network.target

[Service]
Type=simple
User=thomas
WorkingDirectory=/home/thomas
Environment=LD_LIBRARY_PATH=/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib
Environment=HSA_OVERRIDE_GFX_VERSION=11.0.3
Environment=PYTORCH_ROCM_ARCH=gfx1103
Environment=HIP_VISIBLE_DEVICES=0
Environment=PYTHONPATH=/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages
ExecStart=/home/thomas/.hermes/hermes-agent/venv/bin/python /home/thomas/xtts_server.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

# GPU access
DeviceAllow=/dev/kfd rw
DeviceAllow=/dev/dri rw
SupplementaryGroups=render video

[Install]
WantedBy=multi-user.target
```

## Cron Job Wrapper

For cron jobs that need GPU:

```bash
#!/bin/bash
# /home/thomas/.hermes/scripts/run-with-rocm.sh
# Usage: run-with-rocm.sh <command>

export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0

# Source venv
source /home/thomas/.hermes/hermes-agent/venv/bin/activate

exec "$@"
```

Make executable: `chmod +x /home/thomas/.hermes/scripts/run-with-rocm.sh`

Cron usage:
```cron
0 */4 * * * /home/thomas/.hermes/scripts/run-with-rocm.sh python /home/thomas/xtts_batch_job.py
```

## Hermes Cron Integration

When creating Hermes cron jobs that need GPU:

```bash
hermes cron create "every 4h" \
  --name "xtts-batch-generation" \
  --script "run-with-rocm.sh python /home/thomas/xtts_batch_job.py" \
  --skill "rocm-pytorch-audio-stack" \
  --no-agent \
  --deliver local
```

Or with workdir and env in the cron job:
```bash
hermes cron create "every 4h" \
  --name "xtts-batch-generation" \
  --prompt "Run XTTS batch generation with ROCm environment" \
  --skill "rocm-pytorch-audio-stack" \
  --workdir "/home/thomas" \
  --model "nvidia/nemotron-3-ultra-550b-a55b" \
  --provider "nvidia"
```

## Verification

Test the environment is correctly set:

```bash
# Quick test
LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH" \
HSA_OVERRIDE_GFX_VERSION=11.0.3 \
PYTORCH_ROCM_ARCH=gfx1103 \
HIP_VISIBLE_DEVICES=0 \
python3 -c "import torch; print('CUDA:', torch.cuda.is_available(), 'ROCm:', torch.version.hip, 'Device:', torch.cuda.get_device_name(0))"
```

Expected output:
```
CUDA: True ROCm: 6.3.x Device: AMD Radeon 780M Graphics
```

## Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| `CUDA: False` | Missing LD_LIBRARY_PATH | Set env vars before python import |
| `HIP error: invalid device function` | GPU kernel incompatibility | Use CPU mode (`gpu=False`) for XTTS |
| `torchcodec` import error | ROCm doesn't support torchcodec | Uninstall torchcodec, use soundfile |
| OOM on GPU | Limited VRAM (shared system RAM) | Use CPU mode or reduce batch size |
| `libtorch_hip.so not found` | PyTorch ROCm libs not in LD_LIBRARY_PATH | Add `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib` |

## Notes

- **Always use CPU mode for XTTS v2** on ROCm - GPU mode has kernel compatibility issues
- **ACE-Step runs via lemonade** on port 8002 (separate process, manages its own GPU)
- **faster-whisper works on GPU** via ctranslate2 ROCm backend
- **Professional DAW (Ardour/Calf/Carla)** uses native ALSA/PipeWire, not ROCm