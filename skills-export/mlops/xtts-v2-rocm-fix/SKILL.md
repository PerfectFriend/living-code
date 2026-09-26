---
name: xtts-v2-rocm-fix
description: "Fix XTTS v2 on AMD ROCm: CUDA assert, weights_only, speaker."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [xtts, tts, rocm, amd, gpu, pytorch]
    related_skills: [local-ai-stack, mlops/ace-step-rocm-windows]
---

# XTTS v2 on AMD ROCm (Radeon 780M) — Fixes & Workarounds

**Date:** 2026-08-15  
**Environment:** PyTorch 2.9.1+rocm6.3, ROCm 6.3.2, Radeon 780M (gfx1103), Ubuntu 24.04

---

## Problem 1: CUDA assertion in TTS Synthesizer

**File:** `TTS/utils/synthesizer.py` line 90  
**Error:** `assert torch.cuda.is_available(), "CUDA is not available on this machine."`

**Fix:** Patch to support ROCm (HIP):

```python
# Original:
if self.use_cuda:
    assert torch.cuda.is_available(), "CUDA is not availabe on this machine."

# Patched:
if self.use_cuda:
    # Support both CUDA and ROCm (AMD)
    cuda_available = torch.cuda.is_available()
    rocm_available = hasattr(torch.version, 'hip') and torch.version.hip is not None
    assert cuda_available or rocm_available, "CUDA/ROCm is not available on this machine."
```

**File location:** `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/synthesizer.py`

---

## Problem 2: PyTorch 2.6+ weights_only default change

**File:** `TTS/utils/io.py` function `load_fsspec`  
**Error:** `_pickle.UnpicklingError: Weights only load failed... Unsupported global: GLOBAL TTS.tts.configs.xtts_config.XttsConfig`

**Root cause:** PyTorch 2.6 changed `torch.load` default `weights_only=False` → `True`. XTTS checkpoints contain custom classes not in the default safe globals.

**Fix:** Force `weights_only=False` in TTS's `load_fsspec`:

```python
# In load_fsspec function, both branches:
return torch.load(f, map_location=map_location, weights_only=False, **kwargs)
```

**File location:** `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/io.py`

---

## Problem 3: Speaker manager empty after load

**Symptom:** XTTS v2 loads but `speaker_manager` is `None`, `speakers` dict empty.  
**Cause:** Model downloaded but speaker embeddings not loaded into manager.  
**Workaround:** Provide speaker reference WAV or access `tts.synthesizer.tts_model.speaker_manager` after loading a speaker reference.

---

## Required Environment

```bash
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0
```

---

## Verification

```bash
LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH" \
python3 -c "
from TTS.api import TTS
tts = TTS(model_name='tts_models/multilingual/multi-dataset/xtts_v2', gpu=True)
print('XTTS v2 loaded successfully!')
# Note: speaker reference WAV required for synthesis
"
```

---

## Voice Cloning Usage (CPU Mode - Working)

GPU mode currently fails with `HIP error: invalid device function` at `F.pad()` in GPT.generate(). CPU mode works perfectly.

```bash
# Environment setup
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0

# Voice cloning with reference audio
python3 -c "
from TTS.api import TTS
tts = TTS(model_name='tts_models/multilingual/multi-dataset/xtts_v2', gpu=False)
tts.tts_to_file(
    text='Привет, это тест клонирования голоса.',
    speaker_wav='path/to/reference.wav',
    language='ru',
    file_path='output.wav'
)
"
```

**Performance (CPU):** ~2.1x real-time factor, 58 built-in speakers, multilingual (17 languages)

**Created scripts:**
- `scripts/xtts_clone.py` — CLI for voice cloning
- `scripts/telegram_voice_clone.sh` — Telegram OGG→WAV→XTTS→OGG pipeline

---

## GPU Status

**GPU mode blocked:** `torch.AcceleratorError: HIP error: invalid device function` at `F.pad()` in `TTS/tts/layers/xtts/gpt.py:566` (GPT.generate). Root cause: ROCm kernel incompatibility with GPT transformer. No fix without upstream PyTorch/ROCm updates.

**Recommendation:** Use CPU mode (~2.1x real-time, production-ready) until ROCm kernel support improves.

---

## Model Download

XTTS v2 auto-downloads ~1.87 GB to `~/.local/share/tts/tts_models--multilingual--multi-dataset--xtts_v2` on first load. Accept CPML license interactively or pre-accept.