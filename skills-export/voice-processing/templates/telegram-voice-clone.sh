# Telegram Voice Processing — Starter Template
## Copy this script and modify for your bot token and chat settings

#!/bin/bash
# telegram_voice_clone.sh — Telegram Voice Cloning Handler
# Usage: ./telegram_voice_clone.sh <input_ogg> <text> <language> <output_ogg>

set -e

INPUT_OGG="$1"
TEXT="$2"
LANGUAGE="${3:-ru}"
OUTPUT_OGG="${4:-/tmp/response.ogg}"

# Конвертируем OGG в WAV (22050Hz mono для XTTS)
ffmpeg -y -i "$INPUT_OGG" \
  -acodec pcm_s16le -ar 22050 -ac 1 \
  /tmp/voice_input.wav 2>/dev/null

# Клонируем голос через XTTS v2
python3 /home/thomas/scripts/xtts_clone.py \
  --reference /home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/gradio/test_data/test_audio.wav \
  --text "$TEXT" \
  --language "$LANGUAGE" \
  --output /tmp/voice_output.wav

# Конвертируем WAV обратно в OGG для Telegram
ffmpeg -y -i /tmp/voice_output.wav \
  -c:a libopus -b:a 64k "$OUTPUT_OGG" 2>/dev/null

# Отправляем в Telegram
/home/thomas/.local/bin/hermes send --to telegram "MEDIA:/$OUTPUT_OGG"

# Cleanup
rm -f /tmp/voice_input.wav /tmp/voice_output.wav

echo "✅ Voice clone sent to Telegram"