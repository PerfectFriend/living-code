# MasterVoice Procedure: Sending Voice Messages in Your Own Cloned Voice

This document describes how to send a voice message (e.g., wisdom, joke, report) using your own cloned voice (MasterVoice) via the Telegram bot, as used in the session.

## Overview

The procedure uses:
- Your voice reference: `/home/thomas/.hermes/voice-memos/MasterVoice/master_voice.ogg` (captured from your incoming voice messages to the bot).
- The synthesis script: `/home/thomas/scripts/telegram_voice_clone.sh` (which uses the CPU‑only XTTS v2 venv at `/home/thomas/.venv-tts11/bin/python`).
- The Telegram Bot API to send the resulting OGG voice message to the reports topic (chat_id `-1004431090317`, thread `252`).

## Steps

### 1. Prepare the text
Choose the text you want to send (wisdom, joke, or a short report). Keep it concise for better synthesis.

### 2. Synthesize the voice
Run the cloning script with your MasterVoice reference:

```bash
cd /home/thomas/scripts
bash telegram_voice_clone.sh \
  /home/thomas/.hermes/voice-memos/MasterVoice/master_voice.ogg \
  "<YOUR_TEXT_HERE>" \
  ru \
  /tmp/master_voice_out.ogg
```

Verify the output file exists and is about 100KB+ (OGG/Opus).

### 3. Send via Telegram Bot API
Retrieve the bot token from `/home/thomas/.hermes/.env` (do not expose it) and send the voice:

```bash
TOKEN=$(grep -oE '^TELEGRAM_BOT_TOKEN=.+' /home/thomas/.hermes/.env | cut -d= -f2-)
curl -s -F "chat_id=-1004431090317" \
     -F "message_thread_id=252" \
     -F "voice=@/tmp/master_voice_out.ogg" \
     -F "caption=Голосовое сообщение (MasterVoice)" \
     "https://api.telegram.org/bot$TOKEN/sendVoice"
```

Check the response for `{"ok":true}`. If you get an error, verify the token and that the file path is correct.

### 4. Cleanup (optional)
Remove the temporary OGG file if desired:

```bash
rm -f /tmp/master_voice_out.ogg
```

## Notes

- The MasterVoice reference must be a voice message you sent to the bot (it captures your vocal characteristics). Do not use `/home/thomas/.hermes/voice-memos/hello_voice.ogg` (that is an old reference, not your voice).
- The synthesis runs in CPU mode only (the XTTS v2 on ROCm/AMD GPU is broken; the CPU venv is the working one).
- The procedure was validated in the session by sending wisdom and joke voice messages to the user's own bot in topic 252.
- For sending the latest Kurilka entry as a voice message, see the reference `references/kurilka-voice.md` (if available) or adapt the above steps using the text extracted from the Kurilka file.