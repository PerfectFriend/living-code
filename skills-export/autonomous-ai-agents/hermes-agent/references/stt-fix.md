# STT (faster-whisper) Fix — libgomp.so Resolution

## Problem
`faster_whisper` / `ctranslate2` failed to import with:
```
OSError: libgomp.so: cannot open shared object file: No such file or directory
```

## Root Cause
The Whisper model backend (ctranslate2) depends on libgomp (GCC OpenMP), but the system library path wasn't being picked up by the Python venv.

## Solution (3 approaches)

### Approach 1: Set LD_LIBRARY_PATH (recommended)
```bash
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
# Then run Python / Hermes
hermes chat -q "transcribe this audio"
```

### Approach 2: Load libgomp via ctypes (before any other import)
```python
import ctypes
ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libgomp.so.1', mode=ctypes.RTLD_GLOBAL)
# Now import faster_whisper / torch freely
import faster_whisper
```

### Approach 3: Install missing system package
```bash
# libgomp1 is typically already installed on Ubuntu
dpkg -s libgomp1 2>&1 | head -3
# If not installed:
sudo apt-get install libgomp1
```

## Verification
After fixing, confirm:
```bash
LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu python3 -c "
import faster_whisper
model = faster_whisper.WhisperModel('base', device='cpu', compute_type='int8')
print('STT is working!')
"
```

## Context
This fix enables the `stt.provider: local` configuration in `~/.hermes/config.yaml` which uses `faster-whisper` with the Whisper `base` model for transcribing voice messages from messaging platforms (Telegram, etc.).
