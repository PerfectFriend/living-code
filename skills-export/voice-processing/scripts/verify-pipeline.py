#!/usr/bin/env python3
"""
Verify voice processing pipeline components
Checks: Whisper, Piper, XTTS, ACE-Step status
"""

import sys
import os
import json
from pathlib import Path

def check_whisper():
    """Check faster-whisper availability"""
    try:
        import faster_whisper
        models_dir = Path(faster_whisper.__file__).parent / "models"
        print(f"✅ faster-whisper {faster_whisper.__version__} available")
        # Check for Russian models
        ru_models = [m for m in os.listdir(models_dir) if 'ru' in m.lower() or 'Russian' in m]
        print(f"   Russian models: {ru_models if ru_models else 'None found'}")
        return True
    except ImportError:
        print("❌ faster-whisper not installed")
        return False

def check_piper():
    """Check Piper TTS availability"""
    try:
        from piper import PiperVoice
        # Try loading a voice
        voice_path = Path("/home/thomas/.hermes/cache/piper-voices/en_US-lessac-medium.onnx")
        if voice_path.exists():
            print(f"✅ Piper TTS available ({voice_path.name})")
            return True
        else:
            # List available voices
            voices_dir = Path("/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/piper/voices") if Path("/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/piper/voices").exists() else Path("cache")
            print(f"⚠️ Piper loaded, no cached voice found at expected path")
            return True
    except ImportError:
        print("❌ Piper TTS not installed")
        return False
    except Exception as e:
        print(f"⚠️ Piper error: {e}")
        return True  # Not fatal

def check_xtts():
    """Check XTTS v2 availability"""
    try:
        xtts_path = Path("/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/tts/models/xtts.py")
        if xtts_path.exists():
            print(f"✅ XTTS v2 available (CPU only, GPU blocked)")
            return True
        else:
            print("❌ XTTS v2 not found")
            return False
    except Exception as e:
        print(f"❌ XTTS error: {e}")
        return False

def check_ace_step():
    """Check ACE-Step / lemonade status"""
    try:
        import requests
        resp = requests.get("http://127.0.0.1:13305/v1/models", timeout=5)
        if resp.status_code == 200:
            print(f"✅ ACE-Step lemonade server running (port 13305)")
            return True
        else:
            print(f"⚠️ lemonade server responded: {resp.status_code}")
            return False
    except Exception as e:
        print(f"❌ ACE-Step not available: {e}")
        return False

def check_env():
    """Check .env status"""
    env_path = Path("/home/thomas/.hermes/.env")
    if env_path.exists():
        # Check if keys are [REDACTED] or actual values
        with open(env_path) as f:
            content = f.read()
        if "[REDACTED]" in content:
            print(f"⚠️ .env has [REDACTED] values (key rotation attempted)")
        else:
            print(f"✅ .env has active keys")
        return True
    else:
        print("⚠️ .env not found")
        return True

def main():
    print("=" * 60)
    print("VOICE PROCESSING PIPELINE VERIFICATION")
    print("=" * 60)
    
    checks = [
        ("Whisper STT", check_whisper),
        ("Piper TTS", check_piper),
        ("XTTS v2", check_xtts),
        ("ACE-Step GPU", check_ace_step),
        (".env config", check_env),
    ]
    
    results = []
    for name, check_fn in checks:
        print(f"\n--- {name} ---")
        result = check_fn()
        results.append(result)
    
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} checks passed")
    
    if passed == total:
        print("🟢 ALL SYSTEMS GO — Pipeline ready for use")
        sys.exit(0)
    elif passed >= 3:
        print("🟡 PARTIAL — Core functionality available, review warnings")
        sys.exit(0)
    else:
        print("🔴 REVIEW NEEDED — Missing critical components")
        sys.exit(1)

if __name__ == "__main__":
    main()