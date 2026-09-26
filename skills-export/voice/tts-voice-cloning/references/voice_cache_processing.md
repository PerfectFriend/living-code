# Voice Cache Processing for Cloning

## Finding User Voice in Hermes Cache

Voice messages processed by Hermes are stored as OGG files in:
`/home/thomas/.hermes/cache/audio/`

Files are named like: `audio_<hash>.ogg`

## Processing Workflow

### 1. List and inspect cache files
```bash
ls -lt /home/thomas/.hermes/cache/audio/ | head -10
```

### 2. Convert to WAV for transcription (16kHz mono)
```bash
ffmpeg -y -i input.ogg -ac 1 -ar 16000 -c:a pcm_s16le output.wav
```

### 3. Transcribe with faster-whisper (Russian)
```python
from faster_whisper import WhisperModel
model = WhisperModel("base", device="cpu", compute_type="int8")
segments, info = model.transcribe("output.wav", language="ru")
text = " ".join(seg.text for seg in segments).strip()
```

### 4. Select best candidate
- Look for specific phrases in transcription
- Prefer longer durations (more voice data)
- Ensure language detection is Russian with high probability

### 5. Use selected voice as reference for XTTS cloning
```bash
/home/thomas/.venv-tts11/bin/python /home/thomas/scripts/xtts_clone.py \\
  --reference selected_voice.wav \\
  --text "Text to synthesize" \\
  --language ru \\
  --output cloned_output.wav
```

### 6. Convert to Telegram-compatible OGG
```bash
ffmpeg -y -i cloned_output.wav -c:a libopus -b:a 12k -vbr on output.ogg
```

## Example: Finding "Склонируй мой голос" phrase

From session 2026-08-28, the user's request phrase was found in:
`audio_157312702acb.ogg`

Transcription: "Склонируй мой голос, найди все голосовые сообщения и склонируй мой голос."

This made an excellent reference for voice cloning as it contained the user's voice saying the exact phrase we wanted to replicate.

## Tips

- Use `ls -lt` to see newest files first
- Focus on files from recent sessions
- Transcription quality improves with audio >1s duration
- Always verify language is "ru" with high probability (>0.9)