#!/usr/bin/env python3
"""
Verify ROCm PyTorch Audio Stack is working correctly.
Run this after installation and applying fixes.
"""

import sys
import subprocess
import os

def run_cmd(cmd, description):
    print(f"\n🔍 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            print(f"✅ {description}")
            if result.stdout.strip():
                print(f"   {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description}")
            if result.stderr.strip():
                print(f"   Error: {result.stderr.strip()}")
            return False
    except subprocess.TimeoutExpired:
        print(f"⏱️ {description} (timeout)")
        return False
    except Exception as e:
        print(f"❌ {description}: {e}")
        return False

def check_env_vars():
    print("\n🔍 Checking environment variables...")
    required = {
        'LD_LIBRARY_PATH': '/opt/rocm-6.3.2/lib',
        'HSA_OVERRIDE_GFX_VERSION': '11.0.3',
        'PYTORCH_ROCM_ARCH': 'gfx1103',
        'HIP_VISIBLE_DEVICES': '0'
    }
    all_ok = True
    for var, expected in required.items():
        value = os.environ.get(var, '')
        if expected in value:
            print(f"✅ {var}: OK")
        else:
            print(f"❌ {var}: Missing or incorrect (expected '{expected}' in '{value}')")
            all_ok = False
    return all_ok

def main():
    print("=" * 60)
    print("ROCm PyTorch Audio Stack Verification")
    print("=" * 60)
    
    all_passed = True
    
    # Check environment
    all_passed &= check_env_vars()
    
    # PyTorch ROCm
    all_passed &= run_cmd(
        "python3 -c \"import torch; print(f'CUDA: {torch.cuda.is_available()}, ROCm: {torch.version.hip}, Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"N/A\"}')\"",
        "PyTorch ROCm GPU detection"
    )
    
    # XTTS v2
    all_passed &= run_cmd(
        "python3 -c \"from TTS.api import TTS; tts=TTS('tts_models/multilingual/multi-dataset/xtts_v2', gpu=False); print('XTTS v2 loaded OK')\"",
        "XTTS v2 CPU mode"
    )
    
    # Audio imports
    all_passed &= run_cmd(
        "python3 -c \"import faster_whisper, piper, TTS; print('All audio imports OK')\"",
        "Audio stack imports"
    )
    
    # ACE-Step (if lemonade running)
    all_passed &= run_cmd(
        "curl -s http://127.0.0.1:8002/health | head -c 100",
        "ACE-Step lemonade service"
    )
    
    # Professional DAW
    all_passed &= run_cmd(
        "which ardour && which carla && echo 'DAW tools found'",
        "Professional DAW (Ardour/Carla)"
    )
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ ALL CHECKS PASSED - ROCm Audio Stack Ready!")
    else:
        print("❌ SOME CHECKS FAILED - Review output above")
    print("=" * 60)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())