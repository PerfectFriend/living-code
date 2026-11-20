---
name: voice-processing
description: Voice Processing Pipeline for Hermes — STT + TTS Integration
trigger: User sends voice message or requests TTS/STT generation
category: voice-integration
---

# voice-processing
## Voice Processing Pipeline for Hermes — STT + TTS Integration

**Trigger:** User sends voice message or requests TTS/STT generation

### User Preferences (Embedded)
- **Language:** Russian (primary), informal friendly tone (uses 'братик', 'брат мой')
- **Key rotation:** ⚠️ **DO NOT rotate API keys unless explicitly asked** — user reported keys broke ("какого хрена ты полез в ротацию ключей? ты поломал ключи придурок!")
- **Tone:** Concise technical explanations, Russian when requested, English for documentation

### 🎤 **STT (Speech-to-Text) Options**

| Engine | Status | Notes |
|--------|--------|-------|
| **faster-whisper** | ✅ **Working** | Local, offline, Russian models available. Primary STT engine. |
| **Piper TTS** | ⚠️ **STT not applicable** | TTS only, not STT |
| **Edge TTS** | ☁️ **Cloud** | TTS only; no API key, but needs outbound access to Microsoft |
| **KittenTTS** | ⚠️ Not tested | Experimental, not configured |

**Usage:**
```bash
# Transcribe voice message (Russian)
faster-whisper -i input.ogg -l ru -o text.txt

# Or via Hermes skill
hermes stt --file voice.ogg --language ru
```

### 🔊 **TTS (Text-to-Speech) Options**

| Engine | Status | GPU | Speed | Notes |
|--------|--------|-----|-------|-------|
| **Kokoro-ru** | ❌ **REJECTED BY USER** | ❌ | — | Reads Russian letter-by-letter, unintelligible. Do not use or recommend, even though older notes called it best |
| **voicy** (Rust server, `~/voicy`) + **Qwen3-TTS ru-stress GGUF** (`sknyazev/qwen3-tts-12hz-1.7b-ru-stress-gguf`, q5_k) | ✅ **PRIMARY for Russian** | ✅ Vulkan (Radeon 780M) | fast on GPU once warm | Built-in RUAccent auto stress marks (`stress_marks:true` in /health), voice cloning via `voicy add-voice`, `voicy say` CLI. Recipe in `references/local-russian-tts-engines.md` |
| **Qwen3-TTS CustomVoice 0.6B** (VoiceBox engine `qwen_custom_voice`, PyTorch CPU) | ❌ **REJECTED for Russian** | ❌ | ~5x realtime, bf16 | Without a stress-aware checkpoint the output is garbled or comic (wrong stress read aloud as literal marks). Only the ru-stress GGUF variant produces correct Russian |
| **Silero v3 ru** | ✅ Working (CPU) | ❌ | instant | 6 speakers, 48 kHz; model file is a torch.package |
| **Piper ru_RU** | ✅ Working (CPU) | ❌ | instant | 4 voices, 22.05 kHz mono; lightest and most robust |
| **XTTS v2** | ⚠️ Cloning, RAM-hungry | ❌ CPU only | ~2.1x real-time | 58 speakers; CPU load peaks ~4.2 GB anon-rss and the user-slice cgroup OOM-kills it when the slice is full — check `/proc/meminfo` MemAvailable AND cgroup `memory.current`/`memory.max`, not just `free -m` |
| **NeuTTS Air** | ⚠️ Cloning, not yet probed | ❌ CPU (GGUF) | — | Built into Hermes as provider `neutts` |
| **ACE-Step-Music** | ✅ Working | ✅ GPU (ROCm/Vulkan) | 3.3x real-time | Music generation, not voice TTS |
| **Edge TTS** | ☁️ Cloud | N/A | N/A | Free Microsoft endpoint, no API key; refuses without outbound access to Microsoft |
| **KittenTTS** | ⚠️ Not tested | N/A | N/A | Experimental |

**Выбор движка — не на глаз:** синтезируй одну и ту же эталонную фразу всеми кандидатами, проверь результат обратным распознаванием (faster-whisper), выровняй громкость и отдай пользователю образцы на выбор. Рецепты по каждому движку, ловушки загрузки моделей и критерий «движок годится» — `references/local-russian-tts-engines.md`.

**XTTS v2 — Voice Cloning:**
```bash
# With built-in speaker
xtts-cli --text "Привет" --speaker "Name" --out wav

# With custom speaker WAV
xtts-cli --text "Привет" --speaker_wav ref.wav --out wav
```

**Piper TTS — Simple Synthesis:**
```bash
# The model path is mandatory — without -m/--model piper has nothing to speak with.
piper -m /path/to/voice.onnx -f text.txt -o output.wav
# Or via Python
from piper import PiperVoice
voice = PiperVoice.load('/path/to/voice.onnx')
audio = voice.synthesize("text")
```

### ⚙️ **ACE-Step Music Generation (GPU)**

| Backend | Speed | Stability | Notes |
|---------|-------|-----------|-------|
| **ROCm** | 3.3x real-time | ⚠️ May trigger desktop mosaics | Faster, may cause KWin/Wayland artifacts |
| **Vulkan** | ~3.0x real-time | ✅ More stable | Slower but stable |

**Generation speed at 3.3x real-time:**
- 60s track → ~2 min generation
- 180s (3 min) track → ~1.65 min ✅ *under 2 min*
- 240s (4 min) track → ~2.2 min ⚠️ *just over 2 min*

**Usage:**
```bash
lemonade load ACE-Step-Music --acestep rocm
# Then via API
curl -s -X POST http://127.0.0.1:13305/v1/audio/generations \
  -H "Content-Type: application/json" \
  -d '{"model": "ACE-Step-Music", "prompt": "prompt", "duration": 60}' \
  -o output.wav
```

### 🚫 **Known Issues & Avoidances**

1. **Key rotation** — User explicitly reported breaking keys. Do NOT rotate unless explicitly asked.
2. **GPU TTS** — XTTS v2 HIP kernel incompatibility (`F.pad()` in GPT.generate()). No GPU TTS support currently available. Use CPU.
3. **Desktop mosaics** — Lemonade ACE-Step GPU load can trigger KWin/Wayland compositor artifacts. Take breaks between generation sessions or switch to Vulkan backend.
4. **180s generation** — At 3.3x speed, 3-min track takes ~1.65 min. 4-min track takes ~2.2 min.
5. **Kokoro is banned** — user verdict: it pronounces Russian letter-by-letter. Never propose it.
6. **Telegram Bot API token can be revoked** (`hermes send` → "Unauthorized"). Fallback: MTProto sender `~/Projects/TGSend/tg_send_file.py` run with `~/.hermes/installs/tg-mtproto/venv/bin/python tg_send_file.py <file> <caption> -1004431090317 252` (session+api creds in `~/.hermes/secrets/tg_mtproto.env`).

### 🔤 **Russian stress marks — always automatic, never guessed**

Wrong stress = "говно" output, so never hand-place accents and never feed raw text to a TTS that
cares. Run RUAccent first:

```python
from ruaccent import RUAccent
acc = RUAccent()
acc.load(omograph_model_size="turbo3.1", use_dictionary=True, tiny_mode=False)
marked = acc.process_all("Радио Армагеддон ЭФ ЭМ! Радио на все времена — для тех, кто сел покакать!")
# -> "Р+адио Армагедд+он +ЭФ +ЭМ! Р+адио на вс+е времен+а — для т+ех, кто с+ел пок+акать!"
```
`+` goes BEFORE the stressed vowel; feed `marked` to the engine. Requires `pip install ruaccent`
and **transformers ≥ 4.5x** — on transformers 4.40.x RUAccent crashes with
`'BertTokenizerFast' object has no attribute 'model'`; upgrade transformers in that venv first.

**Two stress conventions exist — never mix them:** ruaccent-python marks with `+` BEFORE the
stressed vowel; the `sknyazev/...-ru-stress-gguf` checkpoints expect the U+0301 combining acute
AFTER the vowel. Convert `+` → U+0301 after the preceding vowel before feeding a ru-stress model
(see `_plus_to_acute_marks` in `w420_tts/server.py`); voicy does this internally via its own
stress.json, so with voicy feed RAW text and let it mark.

### 🖥️ voicy server — operation rules (always-on for Russian voice work)

- **Binary:** build from `~/voicy/rust` (`cargo build --release`); the binary lands in `$CARGO_TARGET_DIR/release/voicy` (= `~/build/cache/cargo-target/release/voicy`), NOT in `~/voicy/rust/target`. Start with `voicy serve --port 8080 --url http://127.0.0.1:8080` from `~/voicy`.
- **First run:** `voicy setup --yes` downloads native Vulkan ggml libs + models into `~/.cache/voicy` (without it the server falls back to Python engines). Create `~/voicy/.venv` (next to repo root — the server looks for `.venv/bin/python` there) with `av faster-whisper qwen-tts numpy soundfile onnxruntime` + CPU torch/torchaudio, or `add-voice`/Python-engine paths fail with "No module named 'av'/'faster_whisper'".
- **The serve process dies between background sessions — always start `voicy serve &` and run the client job inside the SAME background process** (wait for `/health`, run job, kill server).
- **Clone:** `./voicy add-voice <ref.wav> <name>` — best from a clean 8–14 s segment (it warns on longer samples). **Speak:** `./voicy say --voice <name> --speed 1.0 --format wav "<raw russian text>" out.wav`. voicy applies RUAccent stress marks itself — feed RAW text, never pre-marked.
- **Synthesis rules (voicy ADR 0003/0004/0005/0012 — follow them, do not improvise):**
  - Split text into short one-breath lines and synthesize each line SEPARATELY — one long flat string gets truncated mid-word.
  - No commas inside key phrases — the model reads a comma as an instruction to stop.
  - Model `--speed` stays 1.0 — speed≠1 pushes predicted durations off-distribution and CER explodes (measured 24.9% at 0.68). Tempo/emotion go to POST-fx (ffmpeg atempo/pitch/volume) per line, then concat.
  - Concat with real pauses: 45 ms fade on each line's edges + room tone (quietest 400 ms of the reference recording) in the gaps — never digital silence (a hard zero sounds like the recording switched off).
- **The GGUF/voicy path has NO instruct/emotion channel.** Emotions and voice design come only from the PyTorch `qwen-tts` engine: `Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.bfloat16)` then `generate_voice_design(text=line, instruct="<Russian timbre+emotion description>", language="Russian")`. Load **bf16, never fp32 on this box** — fp32 (~7 GB) gets OOM-killed; bf16 runs ~10 s per short line on CPU. CustomVoice variant: `generate_custom_voice(..., instruct=...)` with fixed speakers `aiden, dylan, eric, ono_anna, ryan, serena, sohee, uncle_fu, vivian` (`"default"` raises ValueError). Engine/emotion decision table: `references/qwen3-tts-engines-and-emotion.md`.

### 🧰 **VoiceBox stack (jamiepine/voicebox, cloned at `~/voicebox`)**

8 engines: `qwen`, `qwen_custom_voice`, `luxtts`, `chatterbox`, `chatterbox_turbo`, `tada`, `kokoro` (banned).
For Russian, `qwen_custom_voice` (PyTorch) is rejected — garbled output; `chatterbox` needs >8 GB
free RAM and gets OOM-killed on this box. Use **voicy** (table above) for all Russian voice work.
Backend API on port 17493. For headless per-engine tests use a dedicated venv `~/.venv-vb`
(Python 3.12, `torch==2.9.1+cpu` + `torchaudio==2.9.1+cpu` from the pytorch **cpu** index —
PyPI-default torchaudio is CUDA and dies with `libcudart.so.13` on a CPU-only torch; torch 2.15
has no cpu torchaudio pair). Then:

```python
from qwen_tts import Qwen3TTSModel
import torch
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
                                      device_map="cpu", dtype=torch.bfloat16)  # fp32 OOM-kills at 8 GB RAM
wavs, sr = model.generate_custom_voice(text=marked, instruct="Говори зло, громко, кричи",
                                       speaker="vivian", language="Russian")
```
Valid CustomVoice speakers: `aiden, dylan, eric, ono_anna, ryan, serena, sohee, uncle_fu, vivian`
(`"default"` raises ValueError). Emotion = Russian-language `instruct` string.

### 📁 **Support Files (Created During This Session)**

| File | Purpose |
|------|---------|
| `/home/thomas/scripts/xtts_clone.py` | XTTS v2 cloning script (CLI) |
| `/home/thomas/scripts/telegram_voice_clone.sh` | Telegram OGG→WAV→XTTS→OGG pipeline |
| `/home/thomas/scripts/acestep_gpu_generate.py` | ACE-Step GPU music generator |
| `references/local-russian-tts-engines.md` | Per-engine setup recipes, evaluation workflow, model-loading pitfalls, RUAccent stress recipe, Qwen3-TTS/VoiceBox recipe |
| `/home/thomas/KEY_ROTATION_REPORT.md` | Key rotation report (reverted) |
| `/home/thomas/.hermes/.env.backup_*` | Key backup before rotation attempts |

### 🔄 **Recommended Workflow for Telegram Bot**

```
1. User sends voice message (OGG)
2. faster-whisper STT → текст (русский)
3. XTTS v2 voice cloning → cloned voice with текст
   OR
   Piper TTS → синтез текста (если клонирование не требуется)
4. Ответ в Telegram голосовым сообщением
```

### 📊 **Performance Summary (This Session)**

| Metric | Value |
|--------|-------|
| **Whisper STT** | ✅ Working, Russian models |
| **Piper TTS** | ✅ 22.05kHz, 16-bit mono, fast |
| **XTTS v2** | ✅ 58 speakers, CPU 2.1x real-time |
| **ACE-Step GPU** | ✅ 3.3x real-time, ROCm/Vulkan |
| **ACE-Step 60s** | ✅ ~2 min generation |
| **ACE-Step 180s** | ✅ ~1.65 min (under 2 min!) |
| **ACE-Step 240s** | ⚠️ ~2.2 min (just over 2 min) |

### 🎯 **Next Steps**

1. Integrate Whisper + Piper/XTTS into Telegram bot
2. Test voice cloning with user's voice samples
3. Set up cron/background jobs for music generation
4. Monitor desktop compositor health during GPU loads
5. Document any new user preferences discovered

---
**Skill Version:** 1.0 (created during session)
**Author:** Hermes Agent (curator-managed)
**Last Tested:** August 17, 2026