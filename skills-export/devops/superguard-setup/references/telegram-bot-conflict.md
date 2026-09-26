# Telegram Bot Conflict Resolution

## Symptom
When starting the SuperGuard API (`uvicorn app.main:app`), you see in the logs:
```
ERROR:    [Errno 98] error while attempting to bind on address ('127.0.0.1', 3001): address already in use
```
or
```
telegram.error.Conflict: Conflict: terminated by other getUpdates request; make sure that only one bot instance is running
```
The API may start but the Telegram bot fails to initialize, or the server fails to bind to port 3001.

## Root Cause
The SuperGuard API automatically starts a Telegram bot instance during lifespan startup (see `app/main.py`). If another process is already using the same bot token (e.g., a leftover bot process, a manually started bot, or another SuperGuard instance), the Telegram API rejects the new connection with a conflict error. Additionally, if another process is already listening on port 3001 (e.g., a previous uvicorn instance that didn't shut down cleanly), the bind fails.

## Resolution Steps

### 1. Kill Conflicting Processes
First, identify and kill any processes that might be using the Telegram bot token or port 3001.

```bash
# Find processes related to SuperGuard or Telegram bot
ps aux | grep -E "(superguard|telegram|uvicorn)" | grep -v grep

# Kill them (be careful to only kill processes you own)
pkill -f "superguard"
pkill -f "telegram"
pkill -f "uvicorn"
# Or kill specific PIDs from the ps output
kill -9 <PID>
```

### 2. Verify Port 3001 is Free
```bash
lsof -ti:3001
# If output is not empty, kill those processes:
lsof -ti:3001 | xargs kill -9 2>/dev/null || true
```

### 3. Check for Lingering Bot Sessions
Sometimes the Telegram bot's webhook or getUpdates loop lingers. Ensure no other instance is polling.

You can also check by trying to call `getMe` with your bot token via curl to see if you get a conflict, but killing processes is usually sufficient.

### 4. Restart the API
After cleaning up, start the API again:
```bash
cd /home/thomas/SuperGuard/superguard-api
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 3001
```

### 5. Prevent Future Conflicts
- Avoid manually running `python -m uvicorn` in multiple terminals.
- Use process managers like `pm2` or `systemd` to ensure only one instance runs.
- If you need to run multiple instances for development, use different ports or bot tokens (not recommended for production).
- Consider adding a lock file or checking for existing processes in a startup script (optional).

## Verification
After restarting, you should see in the logs:
```
INFO:     Application startup complete.
INFO:     app.services.telegram_bot: Telegram bot started successfully
```
and no bind errors or telegram conflict errors.

## References
- Telegram Bot API documentation: https://core.telegram.org/bots/api#getting-updates
- SuperGuard API source: `app/main.py` (lifespan event handlers)