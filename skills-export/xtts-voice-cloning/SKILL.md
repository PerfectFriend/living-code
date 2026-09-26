# xtts-voice-cloning
## XTTS v2 Voice Cloning Skill for Hermes

**Trigger:** User sends voice message to Telegram → clone voice → reply with cloned voice

### ⚠️ Known Limitation — ROCm/PyTorch Incompatibility
XTTS v2 **cannot load on AMD GPU via ROCm** on this hardware. The `GPT.generate()` function throws:
> `HIP error: invalid device function at F.pad()` in `GPT.generate()`

This is an **upstream PyTorch/ROCm bug** — the `torch.nn.functional.pad` HIP kernel doesn't support gfx1103 (Radeon 780M). Workaround: use **CPU-only mode** (slower but stable) or switch to **Piper TTS** (see below).

### 🔄 Working Alternative: Piper TTS
Since XTTS v2 is broken on this hardware, **Piper TTS** is the recommended working alternative:

```bash
# Install: pip install piper-tts soundfile numpy
from piper import PiperVoice
import numpy as np, soundfile as sf

voice = PiperVoice.load('/home/thomas/.hermes/cache/piper-voices/en_US-lessac-medium.onnx')
text = 'Привет, это тест'
audio_gen = voice.synthesize(text)
chunk = next(audio_gen)
float_array = chunk.audio_float_array
sample_rate = chunk.sample_rate
int16_array = (float_array * 32767).astype(np.int16)
sf.write('/tmp/output.wav', int16_array, sample_rate)
```

### Setup
```bash
# Environment (add to ~/.bashrc or systemd)
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0

# For CPU-only XTTS (if ROCm fixed upstream):
export PYTORCH_ENABLE_MPS_FALLBACK=1
```

### Usage — XTTS v2 (CPU only, if ROCm fixed upstream)
```bash
python3 /home/thomas/scripts/xtts_clone.py \
  --reference /path/to/reference.wav \
  --text "Текст для синтеза" \
  --language ru \
  --output /path/to/output.wav
```

### Usage — Piper TTS (recommended, works now)
```bash
python3 -c "
from piper import PiperVoice
import numpy as np, soundfile as sf

voice = PiperVoice.load('/home/thomas/.hermes/cache/piper-voices/ru_RU-erik-medium.onnx')
text = 'Привет, это автоматически отвечающий бот'
audio_gen = voice.synthesize(text)
chunk = next(audio_gen)
float_array = chunk.audio_float_array
sample_rate = chunk.sample_rate
int16_array = (float_array * 32767).astype(np.int16)
sf.write('/tmp/output.wav', int16_array, sample_rate)
"
```

### Telegram Integration
1. User sends voice message → Bot downloads OGG
2. Convert OGG → WAV (16kHz mono) via ffmpeg
3. **Piper TTS**: synthesize text → audio (✅ works now)
   **OR** XTTS v2: clone voice (❌ broken on ROCm, wait for upstream fix)
4. Bot replies with audio message in Telegram

### Files to Create
- `/home/thomas/scripts/xtts_clone.py` — main cloning script (XTTS v2, broken on ROCm)
- `/home/thomas/.hermes/scripts/telegram_voice_clone.sh` — Telegram handler
- `/home/thomas/.hermes/skills/xtts-voice-cloning/SKILL.md` — this skill

### Dependencies
- `piper-tts` + `soundfile` + `numpy` — **recommended, works now**
- `TTS` (Coqui) with ROCm patches — **broken on current hardware**, wait for upstream fix
- `ffmpeg` for OGG ↔ WAV conversion
- `faster-whisper` for STT