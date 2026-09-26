#!/usr/bin/env python3
"""
ACE-Step Tier 2 GPU Music Generator
Генерирует музыку через lemonade ACE-Step API на GPU (ROCm/Vulkan)
Сохраняет MP3 в ~/acestep-mp3-export
"""

import os
import sys
import json
import time
import argparse
import subprocess
from pathlib import Path

# Настройки
API_URL = "http://127.0.0.1:13305"
EXPORT_DIR = Path.home() / "acestep-mp3-export"

def ensure_export_dir():
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    return EXPORT_DIR

def generate_music(prompt: str, duration: int = 30, lyrics: str = "", output_name: str = None) -> Path:
    """Генерирует музыку через lemonade ACE-Step API"""
    
    ensure_export_dir()
    
    if output_name is None:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_name = f"acestep_{timestamp}"
    
    wav_path = Path(f"/tmp/{output_name}.wav")
    mp3_path = EXPORT_DIR / f"{output_name}.mp3"
    
    # Подготавливаем payload
    payload = {
        "model": "ACE-Step-Music",
        "prompt": prompt,
        "duration": duration,
    }
    
    if lyrics:
        payload["lyrics"] = lyrics
    
    print(f"🎵 Generating: {prompt[:60]}...")
    print(f"   Duration: {duration}s")
    if lyrics:
        print(f"   Lyrics: {lyrics[:60]}...")
    
    start_time = time.time()
    
    # Генерируем WAV через API
    import requests
    try:
        response = requests.post(
            f"{API_URL}/v1/audio/generations",
            json={"model": "ACE-Step-Music", "prompt": prompt, "duration": duration, "lyrics": lyrics} if lyrics else {"model": "ACE-Step-Music", "prompt": prompt, "duration": duration},
            headers={"Content-Type": "application/json"},
            timeout=300  # 5 минут таймаут
        )
        
        if response.status_code != 200:
            raise Exception(f"API error {response.status_code}: {response.text[:200]}")
        
        # Сохраняем WAV
        with open(wav_path, "wb") as f:
            f.write(response.content)
        
        print(f"   ✅ WAV saved: {wav_path} ({len(response.content)/1024/1024:.1f} MB)")
        
    except requests.exceptions.Timeout:
        raise Exception("Generation timeout (>5 min)")
    except Exception as e:
        raise Exception(f"Generation failed: {e}")
    
    # Конвертируем в MP3
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", str(wav_path),
            "-c:a", "libmp3lame", "-b:a", "320k",
            str(mp3_path)
        ], check=True, capture_output=True)
        
        wav_path.unlink()  # Удаляем временный WAV
        
        elapsed = time.time() - start_time
        size_mb = mp3_path.stat().st_size / 1024 / 1024
        print(f"   ✅ MP3 saved: {mp3_path} ({size_mb:.1f} MB, {elapsed:.1f}s)")
        
        return mp3_path
        
    except subprocess.CalledProcessError as e:
        raise Exception(f"FFmpeg conversion failed: {e.stderr.decode() if e.stderr else e}")

def main():
    parser = argparse.ArgumentParser(description="ACE-Step Tier 2 GPU Music Generator")
    parser.add_argument("prompt", help="Music prompt/description")
    parser.add_argument("-d", "--duration", type=int, default=30, help="Duration in seconds (default: 30)")
    parser.add_argument("-l", "--lyrics", help="Lyrics for vocal generation")
    parser.add_argument("-o", "--output", help="Output filename (without extension)")
    parser.add_argument("--list", action="store_true", help="List generated files")
    
    args = parser.parse_args()
    
    if args.list:
        files = list(EXPORT_DIR.glob("*.mp3"))
        if files:
            print(f"📁 Generated files in {EXPORT_DIR}:")
            for f in sorted(files):
                size = f.stat().st_size / 1024 / 1024
                print(f"  {f.name} ({f.stat().st_size/1024/1024:.1f} MB)")
        else:
            print("No files yet")
        return
    
    if not args.prompt and not args.list:
        parser.print_help()
        sys.exit(1)
    
    try:
        mp3_path = generate_music(
            prompt=args.prompt,
            duration=args.duration,
            lyrics=args.lyrics,
            output_name=args.output
        )
        print(f"\n✅ Done! File: {mp3_path}")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()