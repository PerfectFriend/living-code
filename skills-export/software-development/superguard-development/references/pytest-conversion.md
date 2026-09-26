# Pytest Conversion from Legacy Scripts

## Overview
Converting standalone Python test scripts (using `check(name, fn)` + `sys.exit()`) to proper pytest format.

## Legacy Pattern (Avoid)
```python
PASS = 0
FAIL = 0
FAILURES = []

def check(name, fn):
    global PASS, FAIL
    try:
        fn()
        PASS += 1
        print(f"  ✓ {name}")
    except Exception as e:
        FAIL += 1
        FAILURES.append((name, e))
        print(f"  ✗ {name}: {e}")

# ... test functions ...

if __name__ == "__main__":
    check("test name", test_function)
    sys.exit(1 if FAIL else 0)
```

## Pytest Pattern (Preferred)
```python
import pytest
from pathlib import Path

# Fixtures for test isolation
@pytest.fixture
def mock_config(tmp_path):
    class MockConfig:
        def __init__(self):
            self.base_dir = str(tmp_path)
            # ... other config
    return MockConfig()

# Tests as plain functions
def test_alarm_sets_active_camera(tmp_path):
    bot = create_bot(tmp_path)
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    bot.trigger_alarm("test", frame, cam_id=5)
    assert bot.alarm.active_camera_id == 5
    assert bot.camera_manager.active_id == 5

def test_live_update_loop(tmp_path):
    bot = create_bot(tmp_path)
    thread = threading.Thread(target=bot._update_loop, args=(2,), daemon=True)
    thread.start()
    # ... assertions ...
    thread.join(timeout=1)
```

## Key Changes
1. **Remove global counters** - pytest tracks pass/fail automatically
2. **Use `tmp_path` fixture** - isolated temp directory per test
3. **Plain `assert` statements** - pytest provides rich diff output
4. **Mock external deps** - FakeTelegram, FakeCamera, FakeActuatorManager classes
5. **Background threads** - Start with `threading.Thread(daemon=True)`, join in cleanup
6. **No `sys.exit()`** - pytest handles exit codes

## Async Tests
```python
@pytest.mark.asyncio
async def test_async_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
```

## Running
```bash
pytest tests/ -v           # Verbose
pytest tests/ -x           # Stop on first failure
pytest tests/ -k "alarm"   # Filter by name
pytest tests/ --tb=short   # Short tracebacks
```

## Common Migration Issues
- **Import paths** - Use `sys.path.insert(0, BASE_DIR)` at top of test file
- **Fixture scope** - `tmp_path` is function-scoped by default
- **Async fixtures** - Use `@pytest.fixture(scope="function")` with `async def`
- **Mock cleanup** - Ensure background threads joined in test teardown