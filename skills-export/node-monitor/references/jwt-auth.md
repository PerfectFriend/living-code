# JWT Authentication for node-monitor.py

## Problem
The monitor at `/home/thomas/bin/node-monitor.py` could not authenticate to the PXNode API.
The API requires a Bearer token (`Authorization: Bearer <token>`), and all protected endpoints
returned `401` when called without a valid token.

## Root Cause
The `_get_jwt()` function (lines 93-124 in `node-monitor.py`) had a fallback that searched for
the admin password in three locations:
1. `~/.local/share/ParanoidX/.admin_password` (primary, created by `install.sh`)
2. `$DATA_DIR/.admin_password` (secondary)
3. `PXNODE_ADMIN_PW` environment variable (tertiary, for legacy installs)

If none of these contained a password, `_get_jwt()` returned `None`, and all API calls
were made without an `Authorization` header, resulting in `401`.

## Fix
1. Ensure `.admin_password` exists. It is generated automatically by `bash
   /home/thomas/ParanoidX/scripts/install.sh` on first run.
2. If using a non-standard install, set the env var: `export PXNODE_ADMIN_PW='BabaYaga#878'`
3. The token is cached for 55 minutes (3300s) in the module-level `_jwt_token` dict to avoid
   re-logging on every poll cycle.

## Verification Steps
  1. Confirm the password file exists: `ls -la ~/.local/share/ParanoidX/.admin_password`
  2. Contents should be the 12-char admin password (e.g. `BabaYaga#878`)
  3. Restart the monitor: `pkill -f node-monitor.py; rm -f ~/.local/share/ParanoidX/node-monitor.pid
     nohup python3 /home/thomas/bin/node-monitor.py >/dev/null 2>&1 &`
  4. Log line: `jwt: login ok` should appear in `~/.local/share/ParanoidX/node-monitor.log`
  5. API calls should return data (e.g. `chat_status` no longer shows `_error: 'http 401'`)

## Debugging
To see the JWT flow in action, add `log("jwt: " + str(tok))` inside `_get_jwt()` and watch
the log. The token is refreshed automatically when `time.time() > _jwt_token["exp"] - 60`.

## Related
- The monitor also polls `/api/system/status` loopback-exempt (no auth required) for health.
- Telegram alerts are gated on `_send_tg_alert_cooldown` (60s between messages).
- Token is stored in module-scope `_jwt_token["v"]` / `_jwt_token["exp"]` so it survives
  across a single process lifetime.