# Pytest Conversion Lessons (SuperGuard Session)

## Context
Converted standalone Python test scripts (with custom `check()` function and `sys.exit()`) to proper pytest format for SuperGuard project.

## Common Issues & Fixes

### 1. Standalone Scripts → Pytest
**Problem**: Scripts used `check(name, fn)`, global counters, `print()`, `sys.exit(1 if FAIL else 0)`
**Fix**: Convert each `check()` call to a proper `def test_...` function with `tmp_path` fixture.

```python
# Before (standalone)
def check(name, fn):
    global PASS, FAIL
    try:
        fn()
        PASS += 1
        print(f"  ✓ {name}")
    except Exception as e:
        FAIL += 1
        print(f"  ✗ {name}: {e}")

check("test name", test_function)
sys.exit(1 if FAIL else 0)

# After (pytest)
def test_function(tmp_path):
    bot = make_bot(tmp_path)
    # assertions...
```

### 2. MockConfig Requirements for SuperGuardBot
Bot initialization requires these attributes on config:
- `base_dir` — for `_state_dir()` method
- `actuators` — empty list `[]` for ActuatorManager init
- `frame_dir` — for frame storage
- `detection.update_every`, `detection.detect_every` — for timing

```python
class MockConfig:
    def __init__(self, tmp_path):
        self.base_dir = str(tmp_path)  # REQUIRED
        self.actuators = []  # REQUIRED
        self.frame_dir = str(tmp_path / "frames")  # REQUIRED
        self.detection = type('Detection', (), {
            'update_every': 0.01,
            'detect_every': 0.01,
        })()
```

### 3. FakeActuatorManager.camera_bindings Property
The real `ActuatorManager` has a `camera_bindings` property. Tests failed when `write_status()` accessed it.

```python
class FakeActuatorManager:
    @property
    def camera_bindings(self):
        return self._camera_bindings
```

### 4. I18n Translations Missing
Tests checking for Russian strings failed because `i18n/ru.json` didn't exist.
**Fix**: Create the file with all keys used by `tr()` calls.

### 5. trigger_alarm Must Call Desktop Bridge Methods
For desktop monitor integration, `trigger_alarm()` must call:
```python
self.write_status()
self.write_alarm_frame(frame)
```

### 6. Starting Background Threads in Tests
For `_update_loop` tests, manually start the thread and feed `_annotated_frames`:

```python
def start_update_loop(bot, cam_id):
    thread = threading.Thread(target=bot._update_loop, args=(cam_id,), daemon=True)
    thread.start()
    return thread

# In test:
thread = start_update_loop(bot, 2)
bot._annotated_frames[2].annotated = bot.camera_manager.cameras[2].latest
# ... assertions ...
thread.join(timeout=1)
```

## Key Principle
Every test must be self-contained, runnable with `pytest`, and produce deterministic pass/fail without custom harness code.