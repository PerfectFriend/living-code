#!/bin/bash
# telegram_voice_clone.sh — Telegram Voice Cloning Handler
# Usage: ./telegram_voice_clone.sh <input_ogg> <text> <language> <output_ogg>

set -e

INPUT_OGG="$1"
TEXT="$2"
LANGUAGE="${3:-ru}"
OUTPUT_OGG="$4"

if [ $# -lt 3 ]; then
    echo "Usage: $0 <input_ogg> <text> <language> <output_ogg>"
    echo "Example: $0 voice.ogg 'Привет мир' ru reply.ogg"
    exit 1
fi

# Paths
SCRIPT_DIR="/home/thomas/scripts"
TMP_WAV="/tmp/xtts_input_$(date +%s).wav"
TMP_OUT_WAV="/tmp/xtts_output_$(date +%s).wav"

# Convert OGG to WAV (22050Hz mono for XTTS)
echo "Converting OGG to WAV..."
ffmpeg -y -i "$INPUT_OGG" -ar 22050 -ac 1 "$TMP_WAV" 2>/dev/null

# Run XTTS cloning
echo "Running XTTS v2 voice cloning..."
python3 "$SCRIPT_DIR/xtts_clone.py" \
    --reference "$TMP_WAV" \
    --text "$TEXT" \
    --language "$LANGUAGE" \
    --output "$TMP_OUT_WAV" \
    --gpu false

# Convert WAV back to OGG (Opus for Telegram)
echo "Converting WAV to OGG..."
ffmpeg -y -i "$TMP_OUT_WAV" -c:a libopus -b:a 64k "$OUTPUT_OGG" 2>/dev/null

# Cleanup
rm -f "$TMP_WAV" "$TMP_OUT_WAV"

echo "Done: $OUTPUT_OGG"
ls -la "$OUTPUT_OGG"