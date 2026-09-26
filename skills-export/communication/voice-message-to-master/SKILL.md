---
name: voice-message-to-master
description: Send voice message to Master via Hermes XTTS v2 pipeline.
version: 1.0.0
author: Кафедральная код-машина
license: MIT
metadata:
  hermes:
    tags: [telegram, voice, xtts, whisper, master, communication]
    related_skills: [hermes-agent, telegram-reporting]
---

# Voice Message to Master (Торквемада)

## When to Use
Use this skill whenever a user, agent, or script needs to deliver a voice message
to the Master (Торквемада) inside his Telegram chat — through the Hermes
voice-clone pipeline. Covers the real target (group -1004431090317, topic 252),
the three send paths (manual / Bot API / curl), and repair notes for the XTTS v2
environment if the pipeline ever breaks again.

Send a voice message to the Master's Telegram chat through the Hermes voice-clone
pipeline. The pipeline listens in one specific place, transcribes, and replies with
the Master's own cloned voice (XTTS v2, reference = the incoming audio itself).

## Target (verified from telegram_voice_clone_handler.py)

- **Group chat_id:** `-1004431090317`
- **Topic (message_thread_id):** `252`
- **Bot token:** from `~/.hermes/.env` (Hermes bots: @CathedralMaster_bot and others)
- **Handler:** `/home/thomas/scripts/telegram_voice_clone_handler.py`
  - Polls `getUpdates` filtered to topic 252.
  - Whisper (`faster-whisper`, `base`, int8, cpu) transcribes `language="ru"`.
  - XTTS v2 clones voice using the incoming audio as the speaker reference.
  - Replies via `sendVoice` into the same topic.

## How to send (3 ways)

### 1. Manual — Telegram client
1. Open the group (ID `-1004431090317`).
2. Select topic **252** (or reply inside that topic).
3. Record and send a voice message.
4. The handler picks it up, transcribes, and replies with a voice message in the
   Master's cloned voice.

### 2. Via a Hermes agent (Bot API)
Any Hermes bot with group access can send `sendVoice`:

```
POST https://api.telegram.org/bot<TOKEN>/sendVoice
form-data:
  chat_id=-1004431090317
  message_thread_id=252
  voice=@/path/to/voice.ogg   (or .wav)
  caption=optional
```

`<TOKEN>` comes from `~/.hermes/.env`.

### 3. Direct curl (if you have the TOKEN)
```bash
curl -F "chat_id=-1004431090317" \
     -F "message_thread_id=252" \
     -F "voice=@/path/to/voice.ogg" \
     https://api.telegram.org/bot<TOKEN>/sendVoice
```

## IMPORTANT (real constraints, not guesses)

- **Must be in topic 252.** The handler skips any message where
  `message_thread_id != 252`. A voice sent outside topic 252 lands in the group
  but gets NO reply.
- **Format:** OGG/Opus or WAV — any. The handler converts to 16 kHz mono WAV
  with `ffmpeg` before Whisper.
- **Reply voice = your voice.** XTTS v2 clones the speaker embedding from the
  incoming audio, so the reply sounds like whoever sent it (cloned from input).
- **Handler must be running.** If `telegram_voice_clone_handler.py` is not live,
  the voice just sits in the topic with no reply.
  - Run: `python3 /home/thomas/scripts/telegram_voice_clone_handler.py`
  - Needs a venv with `faster-whisper` + `TTS`. XTTS v2 itself runs in the
    pinned venv `/home/thomas/.venv-tts11/bin/python` (python3.11,
    torch 2.1.2 + transformers 4.33.3 + numpy 1.24.3 + TTS 0.22.0).

## XTTS v2 environment note (if you must repair it)

The pipeline broke after system python went to 3.14 (Coqui TTS needs <3.12).
Restored stack lives in `/home/thomas/.venv-tts11`:
- `uv venv --python 3.11 /home/thomas/.venv-tts11`
- `uv pip install --python /home/thomas/.venv-tts11/bin/python \
     "torch==2.1.2" "torchaudio==2.1.2" "numpy==1.24.3" \
     "transformers==4.33.3" "TTS==0.22.0"`
- Model cache symlink: `~/.cache/tts -> ~/.local/share/tts` (model already present).

`/home/thomas/scripts/telegram_voice_clone.sh` drives the clone end-to-end
(OGG→WAV→XTTS→WAV→OGG) and is wired to use `/home/thomas/.venv-tts11/bin/python`.
Calling it with `--gpu` is invalid (argparse `store_true`); CPU mode is default.

## Verification
- Manual: send a voice to topic 252, confirm a cloned-voice reply arrives.
- Script: `bash /home/thomas/scripts/telegram_voice_clone.sh \
     /home/thomas/.hermes/voice-memos/hello_voice.ogg "тест" ru /tmp/out.ogg`
  must produce a valid Opus OGG.

## LIVE STATUS (verified 2026-08-28)
- **Pipeline WORKS end-to-end.** Sent a voice to Master in topic 252; Hermes
  replied with a voice message in Master's OWN cloned voice. Confirmed by Master.
- XTTS v2 is ALIVE in CPU mode (`/home/thomas/.venv-tts11`). It did NOT die on
  ROCm — the break was only system python jumping to 3.14; the pinned 3.11 venv
  is intact and is the real engine. Do NOT report XTTS as "dead/broken" — verify
  with `.venv-tts11/bin/python -c "import TTS"` before claiming anything.
- Cloned speaker reference: `/home/thomas/.hermes/voice-memos/hello_voice.ogg`
  (Master's voice, used by the clone handler as the embedding source).
- Pitfall for agents: a compacted session summary may falsely claim "XTTS dead,
  Piper CPU" — that was an agent error. Trust the live venv, not the summary.
