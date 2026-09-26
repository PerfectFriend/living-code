# Piper TTS Quick-Start Script

## Purpose
One-liner to synthesize speech from Russian text using Piper TTS. Intended for reuse in Telegram bot handlers and other automation scripts.

## Usage
```bash
# Basic synthesis
python3 /home/thomas/scripts/piper_tts.py "Привет, это тестовое сообщение"

# With custom output
python3 /home/thomas/scripts/piper_tts.py "Текст" --output /path/to/output.wav
```

## Script: `/home/thomas/scripts/piper_tts.py`
```python
#!/usr/bin/env python3
import sys
import os
import argparse
import numpy as np
import soundfile as sf
from piper import PiperVoice

def main():
    parser = argparse.ArgumentParser(description='Piper TTS synthesis')
    parser.add_argument('text', help='Text to synthesize')
    parser.add_argument('--output', '-o', default='/tmp/piper_output.wav',
                        help='Output WAV file path')
    parser.add_argument('--voice', '-v', default='ru_RU-erik-medium.onnx',
                        help='Piper voice model filename (in ~/.hermes/cache/piper-voices/)')
    
    args = parser.parse_args()
    
    # Load voice model
    voice_path = os.path.join('/home/thomas/.hermes/cache/piper-voices/', args.voice)
    if not os.path.exists(voice_path):
        print(f"Voice model not found: {voice_path}")
        print("Available voices:")
        voices_dir = '/home/thomas/.hermes/cache/piper-voices/'
        if os.path.isdir(voices_dir):
            for f in os.listdir(voices_dir):
                if f.endswith('.onnx'):
                    print(f"  - {f}")
        sys.exit(1)
    
    voice = PiperVoice.load(voice_path)
    
    # Synthesize
    audio_gen = voice.synthesize(args.text)
    chunk = next(audio_gen)
    float_array = chunk.audio_float_array
    sample_rate = chunk.sample_rate
    
    # Convert to int16
    int16_array = (float_array * 32767).astype(np.int16)
    
    # Write WAV
    sf.write(args.output, int16_array, sample_rate)
    print(f"Synthesized '{args.text[:50]}...' -> {args.output}")
    print(f"  {len(int16_array)} samples at {sample_rate}Hz, mono 16-bit")

if __name__ == '__main__':
    main()
```

## Dependencies
```bash
pip install piper-tts soundfile numpy
```

## Available Piper Voices (in /home/thomas/.hermes/cache/piper-voices/)
- `en_US-lessac-medium.onnx` — English (tested, works)
- `ru_RU-erik-medium.onnx` — Russian (likely available, test)
- Other voices may be available; list with `ls /home/thomas/.hermes/cache/piper-voices/`

## Notes
- Piper defaults to 22050Hz, mono, 16-bit PCM
- Russian voice models may need to be downloaded separately
- For Telegram bot integration, convert WAV → OGG (Opus 64kbit) before sending