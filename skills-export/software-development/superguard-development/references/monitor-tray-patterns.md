# SuperGuard Monitor/Tray Application Patterns

## Overview
Patterns for building a system tray monitor application using pystray with AyatanaAppIndicator3 on Linux (Ubuntu/GNOME).

## Key Patterns

### 1. Logging Setup with UTF-8 (Fixes latin-1 encoding errors)
```python
def setup_logging():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    
    # Clear existing handlers
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    
    logging.root.setLevel(logging.DEBUG)
    logging.root.addHandler(file_handler)
    logging.root.addHandler(console_handler)
    
    # Suppress noisy third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("pystray").setLevel(logging.WARNING)
    
    return logging.getLogger("SuperGuardMonitor")
```

### 2. Process Detection via pgrep/ps (Cross-platform PID tracking)
```python
def get_superguard_pids() -> Dict[str, int]:
    """Find PIDs of SuperGuard components by command line inspection."""
    pids = {}
    try:
        result = subprocess.run(
            ["pgrep", "-f", "superguard"],
            capture_output=True, text=True
        )
        for line in result.stdout.strip().split("\n"):
            if line.strip():
                pid = int(line)
                try:
                    cmd = subprocess.run(
                        ["ps", "-p", str(pid), "-o", "cmd="],
                        capture_output=True, text=True
                    ).stdout.lower()
                    # Check in order of specificity
                    if "superguard.main" in cmd:
                        pids["bot"] = pid
                    elif "vite" in cmd or "npm" in cmd:
                        pids["dashboard"] = pid
                    elif "uvicorn" in cmd and "app.main:app" in cmd:
                        pids["api"] = pid
                except:
                    pass
    except Exception as e:
        logger.debug(f"Error finding pids: {e}")
    return pids
```

### 3. Health Check Loop with External Process Detection
```python
def _status_check_loop(self):
    while self._running:
        try:
            # Status from managed processes
            manager_status = self.manager.get_status()
            
            # External detection via pgrep (for processes started outside manager)
            pids = get_superguard_pids()
            external_status = {
                "api": "api" in pids and is_process_running(pids["api"]),
                "dashboard": "dashboard" in pids and is_process_running(pids["dashboard"]),
                "bot": "bot" in pids and is_process_running(pids["bot"]),
            }
            
            # Merge: running if in manager OR found externally
            status = {
                "api": manager_status.get("api", False) or external_status.get("api", False),
                "dashboard": manager_status.get("dashboard", False) or external_status.get("dashboard", False),
                "bot": manager_status.get("bot", False) or external_status.get("bot", False),
            }
            # ... notification logic
```

### 4. System Tray Icon Generation (Eye with Lightning)
```python
def generate_monitor_icon(size: int = 64) -> Image.Image:
    """Generate monitor icon (eye with lightning) in memory - no file I/O."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = size / 2
    s = size / 64.0
    
    # Dark theme colors
    BG_DARK = (10, 20, 45, 255)
    BG_DARKER = (5, 10, 25, 255)
    EYE_WHITE = (235, 242, 255, 255)
    EYE_BLUE = (88, 166, 255, 255)
    PUPIL = (15, 25, 45, 255)
    LIGHTNING = (255, 210, 0, 255)
    
    # Eye shape (almond)
    eye_points = [
        (cx - 22*s, cy), (cx - 15*s, cy - 10*s), (cx, cy - 12*s),
        (cx + 15*s, cy - 10*s), (cx + 22*s, cy), (cx + 15*s, cy + 10*s),
        (cx, cy + 12*s), (cx - 15*s, cy + 10*s)
    ]
    d.polygon(eye_points, fill=EYE_WHITE)
    
    # Pupil
    d.ellipse([cx - 6*s, cy - 6*s, cx + 6*s, cy + 6*s], fill=PUPIL)
    
    # Highlight
    d.ellipse([cx - 3*s, cy - 4*s, cx - 1*s, cy - 2*s], fill=(255,255,255,200))
    
    # Lightning bolt
    bolt_points = [
        (cx + 2*s, cy - 10*s), (cx + 8*s, cy - 2*s), (cx + 2*s, cy - 2*s),
        (cx + 10*s, cy + 8*s), (cx + 2*s, cy + 2*s), (cx - 4*s, cy + 2*s),
        (cx - 2*s, cy - 8*s), (cx + 2*s, cy - 10*s)
    ]
    d.polygon(bolt_points, fill=LIGHTNING)
    
    return img
```

### 5. PyTorch ROCm → CPU-only for AMD 780M (gfx1103 unsupported)
```python
# In bot launch env:
env["CUDA_VISIBLE_DEVICES"] = ""
env["ROC_VISIBLE_DEVICES"] = ""
# Install CPU-only PyTorch:
# pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
# pip install triton --index-url https://download.pytorch.org/whl/cpu
```

### 6. Linux Dependencies for Tray Support
```bash
# Ubuntu/Debian:
sudo apt-get install -y python3-gi gir1.2-ayatanaappindicator3-0.1 python3-tk

# For venv, use system python3 with --break-system-packages:
/usr/bin/python3 -m pip install pystray pillow --break-system-packages
```

### 7. Process Management with start_new_session=True
```python
proc = subprocess.Popen(
    cmd,
    cwd=working_dir,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    start_new_session=True,  # Creates new process group for clean kill
    env=env
)
self.processes[name] = proc

# Clean shutdown:
os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
proc.wait(timeout=10)
```

## Common Pitfalls & Fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| `latin-1` codec error | Logger encoding mismatch | Explicit UTF-8 FileHandler + StreamHandler |
| Tray icon shows as grey square | Missing AyatanaAppIndicator3 | Install `gir1.2-ayatanaappindicator3-0.1` + use system python3 |
| Tkinter ModuleNotFoundError | `python3-tk` not installed | `sudo apt-get install python3-tk` |
| Bot classified as API | pgrep matches uvicorn in both | Check `superguard.main` first, then `uvicorn app.main:app` |
| Dashboard fails to start | Wrong working_dir | Use `dashboard_working_dir` from config |
| PyTorch ROCm crash | `librocprofiler-register.so.0` missing | Force CPU-only with env vars |

## File Structure
```
superguard_monitor.py          # Main entry point
~/.config/superguard-monitor/
├── config.json                # User config
├── monitor.log                # UTF-8 logs
└── superguard.pid             # PID lock file
```

## Session Reproduction (2026-08-19)
- **Error**: `'latin-1' codec can't encode character '\\u2014'`
- **Error**: `ModuleNotFoundError: No module named 'tkinter'`
- **Error**: `superguard-api`/`web-dashboard` not found (wrong working_dir)
- **Error**: Bot detection failing (uvicorn matched as bot)
- **Fix**: All resolved in this session - see superguard_monitor.py v2