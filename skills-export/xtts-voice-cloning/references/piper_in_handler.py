#!/usr/bin/env python3
"""
Piper TTS integration for Telegram Voice Cloning Handler

This script replaces the XTTS v2 call in the Telegram handler with
a working Piper TTS implementation.

Usage from the handler:
    from piper_in_handler import synthesize_piper_response
    audio_path = synthesize_piper_response(text, output_wav)
"""

import os
import numpy as np
import soundfile as sf
from piper import PiperVoice

# Cache the voice model to avoid re-loading
_voice_cache = {}

def get_voice_model(model_name='ru_RU-erik-medium.onnx'):
    """Load and cache Piper voice model."""
    if model_name not in _voice_cache:
        voice_path = os.path.join('/home/thomas/.hermes/cache/piper-voices/', model_name)
        if os.path.exists(voice_path):
            _voice_cache[model_name] = PiperVoice.load(voice_path)
        else:
            # List available voices
            voices_dir = '/home/thomas/.hermes/cache/piper-voices/'
            available = [f for f in os.listdir(voices_dir) if f.endswith('.onnx')]
            raise FileNotFoundError(
                f"Voice model not found: {model_name}\n"
                f"Available: {available}"
            )
    return _voice_cache[model_name]


def synthesize_piper(text, output_path=None, model_name='ru_RU-erik-medium.onnx'):
    """
    Synthesize speech using Piper TTS.
    
    Args:
        text: Text to synthesize (Russian)
        output_path: Path to save WAV (default: /tmp/piper_synthesized.wav)
        model_name: Piper voice model filename
    
    Returns:
        Path to the synthesized WAV file
    """
    if output_path is None:
        output_path = '/tmp/piper_synthesized.wav'
    
    voice = get_voice_model(model_name)
    
    audio_gen = voice.synthesize(text)
    chunk = next(audio_gen)
    float_array = chunk.audio_float_array
    sample_rate = chunk.sample_rate
    
    # Convert to int16 PCM
    int16_array = (float_array * 32767).astype(np.int16)
    
    # Write WAV file
    sf.write(output_path, int16_array, sample_rate)
    
    return output_path


# For direct CLI usage
if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: piper_in_handler.py <text> [--output /path/to.wav]")
        sys.exit(1)
    
    text = sys.argv[1]
    output = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == '--output' else None
    path = synthesize_piper(text, output)
    print(f"Synthesized: {path}")