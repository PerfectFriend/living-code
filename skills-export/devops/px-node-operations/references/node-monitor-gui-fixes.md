# node-monitor.py GUI Fixes — Session 2026-08-20

## Problem
The GTK3 + AyatanaAppIndicator3 tray monitor (`/home/thomas/ParanoidX/node-monitor.py`) had multiple issues preventing correct health display:

1. **Wrong shebang** — `#!/usr/bin/env python3` used Hermes venv python3 (lacks `gi` module)
2. **Incorrect bridge status source** — Read `bridge` from `/api/health` (which has no such field) instead of `/api/chat/status`
3. **Indentation errors** — `_poll()` function nested inside `_poller_loop()`, mixed 4/8/12 space indentation
4. **Missing debug visibility** — No logging to trace poll execution

## Fixes Applied

### 1. Shebang Fix
```python
# Line 1
#!/usr/bin/env /usr/bin/python3
```
System python3 has `gi` + `AyatanaAppIndicator3` installed via `python3-gi` + `gir1.2-ayatanaappindicator3-0.1`.

### 2. Status Logic Fix
```python
# OLD (broken) - line 690
data["_bridge"] = h.get("bridge", False)  # /api/health has no "bridge" field → always False

# NEW - bridge from correct endpoint
data["chat_status"] = cs  # from /api/chat/status
# Status logic uses chat_status.bridge
elif not data.get("chat_status", {}).get("bridge", True):
    self.health_status = "syncing"
```

### 3. Indentation Cleanup
- `_poller_loop()` and `_poll()` now at class level (4 spaces)
- Function bodies at 8 spaces
- `with self.lock:` blocks at 12 spaces
- Removed nested `_poll` inside `_poller_loop`

### 4. Auto-Heal Triggers Working
- `healthy` — API up + bridge connected → Green
- `degraded` — API up but bridge down / disk issues → Yellow
- `syncing` — API up, bridge down (auto-heal trigger) → Blue/Yellow
- `down` — API unreachable → Red

Auto-heal after 3 consecutive polls with bridge down restarts node via systemctl.

### 5. Debug Logging
```python
log("DEBUG: _poll started")
log("DEBUG: health done")
log(f"DEBUG: chat_status={cs}")
log(f"DEBUG: health_status={self.health_status}")
```

### 6. Path Normalization
All `simplex-node` paths → `ParanoidX`:
- `~/.local/share/simplex-node` → `~/.local/share/ParanoidX`
- `~/bin/simplex-node` → `~/bin/ParanoidX`
- Docker container names: `simplex-node-*` → `ParanoidX-*`
- Compose dir: `~/simplex-node/docker` → `~/ParanoidX/docker`

## Running the Monitor
```bash
cd /home/thomas/ParanoidX
/usr/bin/python3 node-monitor.py &
```

Log file: `~/.local/share/ParanoidX/node-monitor.log`

## Verification
```bash
# Check process
ps aux | grep node-monitor

# Check log
tail -f ~/.local/share/ParanoidX/node-monitor.log

# Expected output pattern:
# DEBUG: _poll started
# DEBUG: health done
# DEBUG: chat_status={'bridge': False, ...}
# DEBUG: health_status=syncing
```