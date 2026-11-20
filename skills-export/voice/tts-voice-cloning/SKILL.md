---
name: tts-voice-cloning
description: Russian TTS and voice cloning skill for Hermes Agent.
---
# TTS Voice Cloning Skill for Hermes Agent

## Trigger
User sends voice message → transcribe → optionally clone voice → reply with cloned voice or TTS in Russian.

## Audio Pipeline (verified 2026-08-28)

0. Find user voice in cache (if needed)
   If you need to clone a specific user's voice, search the Hermes cache for their recent voice messages:
   ```bash
   ls -lt /home/thomas/.hermes/cache/audio/ | head -10
   ```
   Convert candidates to WAV and transcribe with faster-whisper to find the desired speech.
   See `references/voice_cache_processing.md` for detailed techniques.

### 1. Optional: Audio Preprocessing (for noisy inputs)
For low-quality or noisy audio (like voice2.ogg with 12 kbps bitrate):
```bash
ffmpeg -y -i input.ogg -af "highpass=f=200, lowpass=f=3000, loudnorm=I=-16:TP=-1.5:LRA=11" -c:a pcm_s16le -ar 16000 -ac 1 output.wav
```
- `highpass=f=200`: Removes rumble and low-frequency noise below 200Hz
- `lowpass=f=3000`: Reduces high-frequency hiss above 3kHz
- `loudnorm=I=-16:TP=-1.5:LRA=11`: Normalizes loudness to -16 LUFS
- Especially useful for Opus audio at low bitrates (<64 kbps)

### 2. Convert OGG to WAV (base)
```bash
ffmpeg -y -i input.ogg -ac 1 -ar 16000 -c:a pcm_s16le output.wav
```
- Sample rate: 16000 Hz mono (required for Whisper)
- Duration must be > 1s for reliable transcription
- Use `-y` to overwrite output without prompt

### 3. Transcribe (Faster-Whisper, ru-RU)
```python
from faster_whisper import WhisperModel
whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
segments, info = whisper_model.transcribe("output.wav", language="ru")
text = " ".join(seg.text for seg in segments).strip()
```
- Language must be explicitly set to `"ru"` for Russian
- Uses int8 quantization for CPU efficiency
- Faster-whisper is more reliable than Google Speech Recognition for Russian

### 4. Voice Cloning with XTTS v2
```bash
/home/thomas/.venv-tts11/bin/python /home/thomas/scripts/xtts_clone.py \\
  --reference reference.wav \\
  --text "Текст для синтеза" \\
  --language ru \\
  --output output.wav
```
- Requires the TTS package in the venv `/home/thomas/.venv-tts11` (Python 3.11) with **`transformers==4.40.2` pinned** — newer transformers breaks TTS 0.22 with `ImportError: BeamSearchScorer`. Invoke as `/home/thomas/.venv-tts11/bin/python`.
- **Do NOT use system Python 3.14** - it breaks XTTS v2

### 5. Telegram Delivery
- Convert WAV → OGG (opus, 12 kbit/s, mono, 24000 Hz)
```bash
ffmpeg -y -i output.wav -c:a libopus -b:a 12k -vbr on output.ogg
```
- Send as voice message with correct `message_thread_id` (topic ID)
- Ensure the bot has permission to post in the forum topic
- Use `chat_id=-1004431090317` and `message_thread_id=252` for the Master's reports topic

## Key Constraints (from session)

- **⚠️ Short clips < 1s**: May fail transcription and cloning
- **⚠️ Sample rate must be 16000 Hz**: 22050 Hz causes Whisper failures
- **⚠️ `--language ru` required**: Default English model produces poor Russian quality
- **⚠️ Use isolated VENV**: XTTS v2 must be run from `/home/thomas/.venv-tts11/bin/python` to avoid conflicts with system Python
- **⚠️ Message thread ID**: When replying in a forum topic, include `message_thread_id` in Telegram API calls
- **⚠️ User skill is read-only**: `xtts-voice-cloning` skill cannot be patched (created_by=None)
- **⚠️ Neural TTS memory gate:** any local neural TTS (XTTS, VibeVoice) needs ~4–6 GB of *allocatable* RAM — check BOTH `MemAvailable` in `/proc/meminfo` AND the user-slice cgroup headroom (`memory.current` vs `memory.max` under `/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/`) before loading; on this box the kill comes from the cgroup ("Memory cgroup out of memory" in dmesg), so `free -m` alone lies. If short, stay on espeak-ng (instant, zero model) and treat the neural engine as optional/auto-fallback

## Alternatives (no GPU) — verified local engines

| Engine | Russian quality | Cost | Notes |
|---|---|---|---|
| **Kokoro-ru** | Best of the local set | Free, local | 3 voices; needs espeak-ng data merged with the model's `ru_dict` |
| **Silero v3 ru** | Clean, neural | Free, local | 6 speakers; model file is a torch.package |
| **Piper ru_RU** | Even but flatter | Free, local | 4 voices, 22.05 kHz mono; lightest and most robust |
| **XTTS v2** | Best for cloning | Free, local | CPU-only; load peaks ~4.2 GB anon-rss and the user-slice cgroup OOM-kills it when the slice is full — check cgroup headroom, not just `free -m` |
| **VibeVoice-Realtime-0.5B** | EN-first; RU only via voice-sample clone | Free, local | Streaming TTS ~200–300 ms to first audio; model ~2 GB (`microsoft/VibeVoice-Realtime-0.5B` on HF). Voice is a cached prompt `.pt`, NOT a raw WAV — load presets with `torch.load(..., weights_only=False)` (trusted source only). On CPU load bf16 (fp32 OOMs under ~8 GB free); needs `transformers==4.51.x` (5.x breaks it) + `vibevoice` pip package from the GitHub repo. GGUF q4_k (699 MB) exists (`cstr/vibevoice-realtime-0.5b-GGUF`). No RU preset ships with it — clone RU via the fork's 1.5B long-form model (`voice_samples=[[wav]]` API) or build a custom `.pt` from a 24 kHz sample. Keep espeak-ng as instant prod fallback when RAM/GPU is insufficient |
| **NeuTTS Air** | Cloning, GGUF | Free, local | Built into Hermes as provider `neutts` |
| **Edge TTS** | Basic | Free | Cloud endpoint — needs working outbound access to Microsoft |
| **ElevenLabs** | High | Paid | API key required |

Evaluation order: synthesize the same reference phrase in every candidate, ASR-check it
with faster-whisper, normalize loudness, deliver MP3 samples and let the user pick by ear.
Recipes and pitfalls: `voice-processing/references/local-russian-tts-engines.md`.

## 6. Audio Enhancement for MP3 (Bass Boost)  
For creating MP3 with enhanced bass (as requested: "Делай mp3 всегда, но каким-то прикольным голосом, мужским басом"):
```bash
ffmpeg -y -i input.ogg -af "bass=f=200:g=10, lowpass=f=4000, loudnorm=I=-16:TP=-1.5:LRA=11" -b:a 320k output.mp3
```
- `bass=f=200:g=10`: Boosts bass around 200Hz with 10dB gain
- `lowpass=f=4000`: Cuts high frequencies above 4kHz for warmer sound
- `loudnorm=I=-16:TP=-1.5:LRA=11`: Normalizes loudness to -16 LUFS
- `-b:a 320k`: High-quality MP3 encoding at 320 kbps
- Works well for voice messages to add masculine bass character

## Support Files (curator-managed)

- `references/voice-transcription-pipeline.md` — condensed pipeline guide
- `scripts/tts_clone_verify.sh` — audio verification before cloning
- `templates/tts-config.yaml` — provider/voice configuration template
- `references/telegram_voice_clone_handler.md` — details of the handler implementation (see skills/voice-processing)
- `references/voice_cache_processing.md` — techniques for finding and processing user voice in Hermes cache