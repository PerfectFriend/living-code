---
name: rocm-pytorch-audio-stack
description: Set up ROCm PyTorch audio on AMD GPUs (Radeon 780M, RDNA 3).
category: mlops
tags: [rocm, pytorch, amd, tts, stt, audio, xtts, ace-step, whisper]
---

# ROCm PyTorch Audio Stack

## When to Use
- Setting up PyTorch with ROCm 6.3+ on AMD iGPU (Radeon 780M / gfx1103)
- Running Coqui XTTS v2, ACE-Step, faster-whisper, Piper TTS on ROCm
- Professional audio production with Ardour + Calf + Carla on Linux
- Fixing common ROCm audio stack issues (CUDA assertions, torchcodec, speaker management)

## Prerequisites
- AMD GPU with ROCm support (RDNA 3 / gfx1103 for 780M)
- Ubuntu 24.04+ or compatible
- 16GB+ RAM (32GB swap recommended for model loading)

## Environment Variables (Required)
Add to `~/.bashrc` and systemd services:
```bash
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0
```

> **Note:** `HSA_OVERRIDE_GFX_VERSION=11.0.3` covers the 780M (gfx1103). Some
> ROCm builds / PyTorch wheels need `11.0.0` instead — if `torch.cuda.is_available()`
> returns False, try switching the override to `11.0.0`. This same override is
> required for **ComfyUI** and any other ROCm-based diffusion workload on this
> iGPU.

## ComfyUI on 780M (Image Generation)

ComfyUI works on the 780M, but strictly low-VRAM models. Don't attempt Flux/SD3.

**Install (dedicated venv — PEP 668 blocks global pip):**
```bash
python3 -m venv /home/thomas/ComfyUI-venv
/home/thomas/ComfyUI-venv/bin/pip install comfy-cli
export PATH="/home/thomas/ComfyUI-venv/bin:$PATH"
comfy --skip-prompt install --amd --workspace /home/thomas/ComfyUI
```

**Always export the override before launching:**
```bash
export HSA_OVERRIDE_GFX_VERSION=11.0.3   # or 11.0.0 — see note above
comfy launch --background
```

**Model choice for 8 GB shared VRAM (iGPU):**
| Model | File | Size | Speed on 780M |
|-------|------|------|---------------|
| SD 1.5 | v1-5-pruned-emaonly.safetensors | ~4.3 GB | 2–5 min/gen |
| SDXL | sd_xl_base_1.0.safetensors | ~6.5 GB | 5–15 min/gen |
| Flux / SD3 / video | — | — | ❌ OOM / unusable |

Grab SD 1.5 with:
```bash
comfy model download \
  --url "https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/resolve/main/v1-5-pruned-emaonly.safetensors" \
  --relative-path models/checkpoints
```

## Installation Sequence

### 1. ROCm Runtime
```bash
# Add ROCm 6.3 repo and install
wget -qO - https://repo.radeon.com/rocm/rocm.gpg.key | sudo gpg --dearmor -o /etc/apt/trusted.gpg.d/rocm.gpg
echo "deb [arch=amd64] https://repo.radeon.com/rocm/apt/6.3.2 noble main" | sudo tee /etc/apt/sources.list.d/rocm.list
sudo apt update && sudo apt install -y rocm-opencl-runtime rocm-hip-runtime hipblas hipsparse roctracer-dev rocprofiler-dev rocm-dev miopen-hip hipblas rocblas rocfft
```

### 2. PyTorch ROCm 6.3
```bash
pip install --pre torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.3 --force-reinstall --no-deps
```
Verify: `python -c "import torch; print(torch.cuda.is_available(), torch.version.hip)"` → `True 6.3.x`

### 3. Audio Stack
```bash
# Core audio
pip install faster-whisper piper-tts TTS

# ACE-Step (music generation)
pip install git+https://github.com/ace-step/ace-step.git

# Professional DAW
sudo apt install -y ardour calf-plugins carla lv2-plugins ladspa-plugins
```

### 4. Lemonade Services (Optional)
```bash
# Install lemonade for managed services
# ACE-Step on :8002, whisper.cpp on :8001
```

## Critical Fixes (Apply After Installation)

### Fix 1: CUDA Assertion in XTTS (TTS/utils/synthesizer.py:90)
```python
# Support both CUDA and ROCm (AMD)
cuda_available = torch.cuda.is_available()
rocm_available = hasattr(torch.version, 'hip') and torch.version.hip is not None
assert cuda_available or rocm_available, "CUDA/ROCm is not available on this machine."
```

### Fix 2: weights_only=False for PyTorch 2.6+ (TTS/utils/io.py)
```python
return torch.load(f, map_location=map_location, weights_only=False, **kwargs)
```

### Fix 3: Replace torchaudio.load with soundfile (TTS/tts/models/xtts.py:69)
```python
import soundfile as sf
audio, lsr = sf.read(audiopath)
# stereo to mono
if audio.ndim > 1:
    audio = audio.mean(axis=0, keepdims=True)
else:
    audio = audio[None, :]
audio = torch.from_numpy(audio).float()
```

### Fix 4: SpeakerManager.name_to_id returns dict (TTS/tts/layers/xtts/xtts_manager.py)
```python
@property
def name_to_id(self):
    return {name: idx for idx, name in enumerate(self.speakers.keys())}
```

### Fix 5: XTTS speaker_name → speaker_id conversion (TTS/utils/synthesizer.py:310)
```python
if self.tts_config.model == "xtts" and speaker_name:
    speaker_id = self.tts_model.speaker_manager.name_to_id[speaker_name]
```

## Usage Patterns

### XTTS v2 (CPU Mode - Recommended)
```python
from TTS.api import TTS
tts = TTS(model_name='tts_models/multilingual/multi-dataset/xtts_v2', gpu=False)
tts.tts_to_file(text='Hello world', speaker='Claribel Dervla', language='en', file_path='out.wav')
```
✅ Works perfectly on CPU (~1.5x real-time factor)
❌ GPU mode fails with `HIP error: invalid device function` (kernel compatibility issue)

### ACE-Step via Lemonade
```bash
curl -X POST http://127.0.0.1:8002/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "electronic ambient music", "duration": 30, "guidance_scale": 3.0}'
```

### STT Options
```python
# faster-whisper (GPU accelerated)
from faster_whisper import WhisperModel
model = WhisperModel("large-v3", device="cuda", compute_type="float16")

# whisper.cpp via lemonade (port 8001)
# REST API or websocket
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `torch.cuda.is_available()` False | Check `LD_LIBRARY_PATH`, `HSA_OVERRIDE_GFX_VERSION=11.0.3` |
| `torchcodec` import error | Uninstall torchcodec; use soundfile instead |
| XTTS GPU OOM | Use CPU mode (`gpu=False`) - works reliably |
| `name_to_id` not subscriptable | Apply Fix 4 (SpeakerManager patch) |
| `CUDA assertion` error | Apply Fix 1 (ROCm support in synthesizer.py) |
| Checkpoint load fails | Apply Fix 2 (weights_only=False in io.py) |
| Audio load fails | Apply Fix 3 (soundfile instead of torchaudio) |

## Verification Commands
```bash
# GPU stack
python -c "import torch; print('CUDA:', torch.cuda.is_available(), 'ROCm:', torch.version.hip, 'Device:', torch.cuda.get_device_name(0))"

# XTTS
python -c "from TTS.api import TTS; tts=TTS('tts_models/multilingual/multi-dataset/xtts_v2', gpu=False); print('OK')"

# ACE-Step
curl http://127.0.0.1:8002/health

# Audio stack
python -c "import faster_whisper, piper, TTS; print('All audio imports OK')"
```

## Related Skills
- `mlops/local-ai-stack` — Local model serving on AMD iGPU
- `mlops/ollama-cpu-worker` — Ollama for LLM inference