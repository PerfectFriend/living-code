# Telegram Bot Token Issues

## Overview
Common issues with Telegram Bot API integration in SuperGuard.

## Symptoms
- `TG getUpdates HTTP 404: {"ok":false,"error_code":404,"description":"Not Found"}`
- All Telegram API calls return 404
- Bot doesn't receive messages, can't send messages

## Root Cause
**Invalid or placeholder bot token** - `SG_TELEGRAM_BOT_TOKEN=8711875181:***` instead of real token from @BotFather.

## Solution
1. **Get real token from @BotFather**
   - Message @BotFather on Telegram
   - `/newbot` or select existing bot
   - Copy the token (format: `123456789:AA...`)

2. **Update config**
   ```bash
   # In sguard.env
   SG_TELEGRAM_BOT_TOKEN=8711875181:AAEXplOLwvsxMRV1iSR7i7f5Wygf-JK5Av8
   ```

3. **Kill stale instances before restart**
   ```python
   def kill_other_instances():
       import psutil, os
       mypid = os.getpid()
       for proc in psutil.process_iter(["pid", "name", "cmdline"]):
           if proc.info["pid"] == mypid:
               continue
           if "python" not in (proc.info["name"] or "").lower():
               continue
           cmdline = " ".join(proc.info["cmdline"] or [])
           if "superguard.main" in cmdline or "panic_mode" in cmdline:
               proc.kill()
   ```

## Debugging
```bash
# Test token manually
curl "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"

# Should return: {"ok":true,"result":{"id":...,"first_name":"...","username":"..."}}
```

## Common Mistakes
- Using placeholder token from example config
- Token with trailing spaces/newlines
- Multiple bot instances polling same token (409 Conflict)
- Chat ID mismatch (bot can't send to unauthorized chat)