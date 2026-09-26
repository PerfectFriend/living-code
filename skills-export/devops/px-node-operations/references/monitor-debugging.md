# Monitor Debugging Session — 2026-08-19

## Problem
SuperGuard tray monitor stopped responding to clicks, showed gray square instead of eye icon, menu items didn't enable/disable correctly.

## Root Causes Found

### 1. Wrong Python Interpreter
- **Issue**: Running monitor via venv python (`/home/thomas/.hermes/hermes-agent/venv/bin/python3`) which lacks `gi` module
- **Fix**: Use system python3 (`/usr/bin/python3`) which has `gi` and `AyatanaAppIndicator3`
- **Install**: `sudo apt-get install python3-gi gir1.2-ayatanaappindicator3-0.1 python3-tk`

### 2. MenuItem.enabled Read-Only in AyatanaAppIndicator3
- **Issue**: pystray's `enabled` callback property doesn't work with Ayatana backend
- **Fix**: Recreate entire menu on state change instead of toggling `enabled`
```python
def _update_menu_state(self):
    status = self.manager.get_status()
    self.tray.menu = self._create_menu(status)  # Full rebuild works
```

### 3. Encoding Errors (latin-1 vs UTF-8)
- **Issue**: `logging.basicConfig()` uses latin-1 on some systems, crashes on em dash (—) and Cyrillic
- **Fix**: Explicit UTF-8 handlers for both file and console
```python
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
console_handler = logging.StreamHandler(sys.stdout)
root_logger.handlers.clear()
root_logger.addHandler(file_handler)
root_logger.addHandler(console_handler)
```

### 4. Process Detection Logic Flawed
- **Issue**: API (uvicorn) was classified as "bot" because both contained "superguard" in cmdline
- **Fix**: Exact pattern matching
```python
if 'superguard.main' in line: pids['bot'] = pid
elif 'uvicorn app.main:app' in line: pids['api'] = pid
elif 'vite' in line or 'npm' in line: pids['dashboard'] = pid
```

### 5. ROCm PyTorch Crashes on AMD 780M (gfx1103)
- **Issue**: `librocprofiler-register.so.0` missing, triton.language AttributeError
- **Fix**: Force CPU-only
```bash
CUDA_VISIBLE_DEVICES="" ROCR_VISIBLE_DEVICES="" HIP_VISIBLE_DEVICES="" python -m superguard.main
# triton: pip uninstall -y triton && pip install --no-deps triton --index-url https://download.pytorch.org/whl/cpu
```

## Verification
After fixes: all 4 processes running (Monitor PID 45364, API PID 45371, Dashboard PID 45402, Bot PID 45443), clean logs, menu fully functional.