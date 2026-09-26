#!/usr/bin/env python3
"""
XTTS v2 Voice Cloning Script
Usage: python3 xtts_clone.py --reference ref.wav --text "text" --language ru --output out.wav
"""

import os
import sys
import argparse

# Set ROCm environment BEFORE importing torch
os.environ['LD_LIBRARY_PATH'] = '/opt/rocm-6.3.2/lib:/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/torch/lib:' + os.environ.get('LD_LIBRARY_PATH', '')
os.environ['HSA_OVERRIDE_GFX_VERSION'] = '11.0.3'
os.environ['PYTORCH_ROCM_ARCH'] = 'gfx1103'
os.environ['HIP_VISIBLE_DEVICES'] = '0'

from TTS.api import TTS

def main():
    parser = argparse.ArgumentParser(description='XTTS v2 Voice Cloning')
    parser.add_argument('--reference', '-r', required=True, help='Reference audio file (WAV/MP3)')
    parser.add_argument('--text', '-t', required=True, help='Text to synthesize')
    parser.add_argument('--language', '-l', default='ru', help='Language code (ru, en, etc.)')
    parser.add_argument('--output', '-o', required=True, help='Output WAV file')
    parser.add_argument('--gpu', action='store_true', help='Use GPU (default: CPU)')
    
    args = parser.parse_args()
    
    # Validate reference file
    if not os.path.exists(args.reference):
        print(f"ERROR: Reference file not found: {args.reference}", file=sys.stderr)
        sys.exit(1)
    
    print(f"Loading XTTS v2 on {'GPU' if args.gpu else 'CPU'}...")
    tts = TTS(model_name='tts_models/multilingual/multi-dataset/xtts_v2', gpu=args.gpu)
    print("XTTS v2 loaded!")
    
    print(f"Synthesizing: '{args.text}'")
    print(f"Reference: {args.reference}")
    print(f"Language: {args.language}")
    
    try:
        tts.tts_to_file(
            text=args.text,
            speaker_wav=args.reference,
            language=args.language,
            file_path=args.output
        )
        size = os.path.getsize(args.output) if os.path.exists(args.output) else 0
        print(f"SUCCESS: {args.output} ({size} bytes)")
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()