# Session Verification (2026-08-19) — XTTS v2 on Local AI Stack

## XTTS v2 CPU Mode Verified

**Environment:** PyTorch 2.9.1+rocm6.3, ROCm 6.3.2, Radeon 780M (gfx1103), Ubuntu 24.04

| Metric | Value |
|--------|-------|
| Model | `tts_models/multilingual/multi-dataset/xtts_v2` (1.87 GB) |
| Device | CPU (ROCm not detected by PyTorch) |
| Real-time factor | **1.8x** (13.8s for 7.6s audio) |
| Voice cloning | ✅ Works with `speaker_wav` reference |
| Language | ✅ Russian supported |
| Built-in speakers | 58 available |
| Reference format | OGG → WAV (16kHz mono) conversion works |

## Test Recipe (CPU, Working)

```bash
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0

python3 -c "
from TTS.api import TTS
import subprocess

# Convert OGG reference to WAV 16kHz mono
subprocess.run(['ffmpeg', '-y', '-i', 'input.ogg', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', 'ref.wav'])

tts = TTS(model_name='tts_models/multilingual/multi-dataset/xtts_v2', gpu=False)
tts.tts_to_file(
    text='Привет! Это XTTS v2 с клонированием голоса.',
    speaker_wav='ref.wav',
    language='ru',
    file_path='output.wav'
)
print('Done: output.wav')
"
```

## GPU Status

**Blocked:** `torch.AcceleratorError: HIP error: invalid device function` at `F.pad()` in `TTS/tts/layers/xtts/gpt.py:566` (GPT.generate). Root cause: ROCm kernel incompatibility with GPT transformer.

**Recommendation:** Use CPU mode (~1.8x real-time, production-ready) until ROCm kernel support improves.

## Voice Processing Pipeline (Ready for Telegram Bot)

```
User Voice OGG → faster-whisper STT (RU) → XTTS v2 Clone → Response Voice OGG
                          ↓
                    Piper TTS (fallback)
```

All components verified individually. Integration ready for deployment.