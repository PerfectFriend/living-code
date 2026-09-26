# XTTS v2 ROCm Error — Diagnosis and Workaround

## Error
```
HIP error: invalid device function at F.pad() in GPT.generate()
```

Occurs when trying to load XTTS v2 on AMD Radeon 780M (gfx1103) with ROCm 6.3.2 + PyTorch 2.9.1+rocm6.3.

## Root Cause
Upstream PyTorch/ROCm bug: `torch.nn.functional.pad` HIP kernel doesn't support gfx1103 architecture. The `GPT.generate()` function in XTTS v2 uses `F.pad()` which triggers this incompatible HIP call.

## Hardware
- AMD Radeon Graphics (gfx1103)
- ROCm 6.3.2
- PyTorch 2.9.1+rocm6.3

## Working Alternative: Piper TTS
Since XTTS v2 is broken on this hardware, Piper TTS is the recommended working solution:

```bash
# Install
pip install piper-tts soundfile numpy

# Usage
python3 -c "
from piper import PiperVoice
import numpy as np, soundfile as sf

voice = PiperVoice.load('/home/thomas/.hermes/cache/piper-voices/ru_RU-erik-medium.onnx')
text = 'Привет, это тест'
audio_gen = voice.synthesize(text)
chunk = next(audio_gen)
float_array = chunk.audio_float_array
sample_rate = chunk.sample_rate
int16_array = (float_array * 32767).astype(np.int16)
sf.write('/tmp/output.wav', int16_array, sample_rate)
print(f'Generated {len(int16_array)} samples at {sample_rate}Hz')
"
```

### Piper Russian Voices Available
- `en_US-lessac-medium.onnx` — English (tested, works)
- Look for `ru_RU-*` voices in `/home/thomas/.hermes/cache/piper-voices/`

### Comparison: XTTS vs Piper on this hardware

| Feature | XTTS v2 | Piper TTS |
|---------|---------|-----------|
| GPU support | ❌ Broken (ROCm bug) | ✅ Works on CPU |
| Voice cloning | ✅ 58 speakers | ❌ No cloning (TTS only) |
| Russian support | ✅ 58 speakers | ⚠️ Need Russian voice model |
| Real-time speed | ~2.1x (CPU) | ~3-5x faster (CPU) |
| Stability | ❌ Crashes on load | ✅ Stable |
| Recommended | ❌ Wait for PyTorch/ROCm fix | ✅ Use now |

## Resolution Path
Wait for upstream PyTorch/ROCm fix (issue on PyTorch GitHub for `F.pad()` HIP kernel gfx1103). Until then, use Piper TTS for all TTS needs, or compile PyTorch from source with patched HIP kernels.

---
*Documented during session on 2026-08-17 — symptoms and workaround for future reference.*