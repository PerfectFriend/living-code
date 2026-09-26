# Monitor Logging & Alerts Improvements (PXNode)

This document describes changes made to the PXNode monitor (`node-monitor.py`) to reduce log noise and add meaningful Telegram alerts for service lifecycle events.

## Changes

### 1. Suppressed Routine Tab-Rendering Logs
- In `_refresh_ui()`, removed `log(f"rendered {name}")` calls for each tab.
- Only errors during tab rendering are now logged (`log(f"{name} error: {e}")`).
- This reduces log file growth and eliminates noise from normal UI updates.

### 2. Added Telegram Alerts for Service Lifecycle Events
- **Node start/stop/restart**: 
  - `_do_start()` sends `"🚀 node-monitor: нода запущена через launch-node.sh"` or `"🚀 node-monitor: нода запущена напрямую (без launch-node.sh)"`
  - `_do_stop()` sends `"🛑 node-monitor: нода остановлена (ручная команда)"`
  - `_do_restart()` sends `"🔄 node-monitor: нода перезапущена через systemctl"`
- **Docker stack restart**:
  - `_do_restart_docker()` sends `"🐳 node-monitor: docker стек перезапущен"` on success, or `"⚠️ node-monitor: docker compose dir not found"` if the compose directory is missing.
- **Auto-heal and recovery events** already had alerts (unchanged).

### 3. Verification
- After changes, the monitor log (`/home/thomas/.local/share/ParanoidX/logs/node-monitor.log`) contains only:
  - JWT login/logout messages
  - Poll cycle timing
  - Error messages (e.g., docker logs timeout, poll error)
  - Service lifecycle alerts (as above)
  - No "rendered …" lines.

### 4. Implementation Notes
- The `_send_tg_alert()` helper is used for all Telegram notifications, respecting the existing cooldown mechanism (`_alert_cooldown`).
- Docker restart function was added to the indicator menu (`"🐳  Restart Docker Stack"`).

## Files Modified
- `/home/thomas/bin/node-monitor.py`:
  - `_refresh_ui()`: removed rendered logs
  - `_do_start()`, `_do_stop()`, `_do_restart()`: added `_send_tg_alert()` calls
  - Added `_do_restart_docker()` function
  - Updated `_build_indicator_menu()` to include the new docker restart action

## Testing
- Restart the monitor and verify the log file does not contain "rendered" strings.
- Use the indicator menu to start/stop/restart the node and docker stack, and confirm Telegram messages are received.
- Check that the node's health status updates correctly in the monitor UI.