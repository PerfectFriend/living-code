---
name: telegram-voice-changer
description: "Voice bot: Whisper + Piper TTS (Rus) + cmds."
version: 1.0
author: Hermes Agent
---

# Telegram Voice Changer with Russian Voice Support

**Trigger:** User wants to set up a Telegram bot that can receive voice messages, transcribe them to text (Russian), and respond with a synthesized voice using Piper TTS (with Russian voice support). Also supports voice changing via commands.

### Setup
1. **Install Piper voices (including Russian)**
   ```bash
   # Install the Russian voice (irina-medium) if not already installed
   python -m piper.download_voices --download-dir /home/thomas/.hermes/cache/piper-voices ru_RU-irina-medium
   # Optional: install additional voices
   python -m piper.download_voices --download-dir /home/thomas/.hermes/cache/piper-voices ru_Yaroslava-medium
   python -m piper.download_voices --download-dir /home/thomas/.hermes/cache/piper-voices ru_Svetlana-medium
   ```

2. **Deploy the handler script**
   - Copy the handler script to a persistent location (e.g., `/home/thomas/scripts/telegram_voice_changer_handler.py`)
   - Ensure the script is executable: `chmod +x /home/thomas/scripts/telegram_voice_changer_handler.py`

3. **Configure environment variables**
   - Ensure `BOT_TOKEN`, `CHAT_ID`, and `TOPIC_ID` are set in the script or environment.
   - These are typically sourced from `~/.hermes/.env` (see `.env` example below).

4. **Run the handler in the background**
   ```bash
   nohup python3 /home/thomas/scripts/telegram_voice_changer_handler.py > /tmp/vc_handler.log 2>&1 &
   # Or use a process manager like systemd/supervisord for production
   ```

5. **Verify the handler is running**
   ```bash
   ps aux | grep telegram_voice_changer_handler | grep -v grep
   ```

### Usage
- **Send a voice message** to the Telegram bot (in the specified chat and topic).
- The bot will:
  1. Transcribe the voice to text using Whisper STT (Russian language).
  2. Synthesize a response using Piper TTS with the current voice.
  3. Send the synthesized voice back as a voice message.
- **Change the voice** using commands:
  - `/voice` - Cycle to the next available voice.
  - `/voices` - List all available voices and show the current one.
  - `/voice <voice_name>` - Switch to a specific voice (e.g., `/voice ru_Yaroslava-medium`).

### Available Voices
- **Russian voices** (prioritized):
  - `ru_RU-irina-medium` (default)
  - `ru_Yaroslava-medium` (if installed)
  - `ru_Svetlana-medium` (if installed)
  - `ru_Anna-medium` (if installed)
- **English voices** (fallback):
  - `en_US-lessac-medium`
  - `en_US-kathleen-low` (if installed)

### Configuration Example (`~/.hermes/.env`)
```ini
# Telegram Integration
TELEGRAM_BOT_TOKEN=8883516682:***  # Obtain from @BotFather
TELEGRAM_ALLOWED_USERS=143293811
TELEGRAM_HOME_CHANNEL=-1004431090317
TELEGRAM_HOME_CHANNEL_THREAD_ID=252
TELEGRAM_CLEANUP_CHAT_ID=-1004431090317
```

### Notes
- The handler uses `faster-whisper` for speech-to-text (Russian language) and `Piper` for text-to-speech.
- Ensure the system has sufficient resources (RAM, CPU) for real-time processing.
- For production, consider using a process manager (e.g., systemd, supervisord) to keep the handler running.
- The handler script includes detailed logging; check `/tmp/vc_handler.log` for troubleshooting.

### Related Files
- `scripts/telegram_voice_changer_handler.py` - The main handler script.
- `references/russian_piper_install.md` - Details on installing the Russian Piper voice.
- `references/voice_bot_report_ru.md` - Full report on the voice bot setup.