# XTTS v2 Voice Cloning — Reference Guide
## Session-specific details and reproduction recipes

### Model Information
- **Model:** XTTS v2 (Coqui TTS)
- **Device:** CPU only (GPU HIP kernel incompatibility blocked)
- **Speakers:** 58 built-in speakers
- **Voice cloning methods:**
  - `speaker='Name'` — use pre-computed speaker embeddings from model
  - `speaker_wav='path/to/file'` — use custom reference audio file

### Environment Setup
```bash
# Environment variables for ROCm/PyTorch compatibility
export LD_LIBRARY_PATH="/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:$LD_LIBRARY_PATH"
export HSA_OVERRIDE_GFX_VERSION=11.0.3
export PYTORCH_ROCM_ARCH=gfx1103
export HIP_VISIBLE_DEVICES=0

# XTTS v2 works on CPU with these settings
python3 -c "
import os
os.environ['LD_LIBRARY_PATH'] = '/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:' + os.environ.get('LD_LIBRARY_PATH', '')
"
```

### CLI — XTTS v2 Voice Cloning
```bash
# Basic usage with built-in speaker
python3 /home/thomas/scripts/xtts_clone.py \
  --reference /home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/gradio/test_data/test_audio.wav \
  --text "Привет, это тест клонирования голоса" \
  --language ru \
  --output /tmp/cloned_voice.wav

# With custom speaker WAV
python3 /home/thomas/scripts/xtts_clone.py \
  --reference /path/to/reference.wav \
  --text "Текст для клонирования" \
  --language ru \
  --output /tmp/custom_voice.wav
```

### Performance
- **Speed:** ~2.1x real-time on CPU (Radeon 780M)
- **Audio quality:** High, 58 pre-trained speakers
- **Language:** Russian supported natively

### Known Issues
- ❌ **GPU mode blocked** — HIP error at `F.pad()` in `GPT.generate()`
- ❌ **No ROCm/PyTorch GPU acceleration** — upstream PyTorch/ROCm incompatibility
- ✅ **CPU mode works stably** — recommended for production use

### Reference Audio Files (Built-in Speakers)
The XTTS v2 model contains pre-computed speaker embeddings for 58 speakers. Use `speaker='Name'` where Name matches one of the available speakers. List available speakers via the XTTS CLI or check the model's speakers file.

### Backup & Recovery
- Always keep `.hermes/.env.backup_*` before any key manipulation
- Revert with: `cp /home/thomas/.hermes/.env.backup_YYYYMMDD_HHMMSS /home/thomas/.hermes/.env`
- **User explicitly warned against key rotation** — do not rotate unless explicitly asked

### Troubleshooting
| Problem | Solution |
|---------|----------|
| Audio too quiet | Check `speaker='Name'` is correct, normalize audio post-processing |
| Unknown speaker error | Use `speaker_wav` with valid WAV file, or select from built-in 58 speakers |
| Generation timeout | Reduce text length, XTTS has token limits per generation |
| Audio artifacts | Ensure clean reference WAV (noise-free, 22050+Hz, 16-bit) |