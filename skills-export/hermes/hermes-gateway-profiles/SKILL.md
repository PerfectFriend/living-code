---
name: hermes-gateway-profiles
description: "Start Hermes gateway profiles at once; avoid token clash."
version: 1.0.0
author: autonomous-curator
license: MIT
metadata:
  hermes:
    tags: [hermes, gateway, profiles, telegram, multi-profile]
    related_skills: [hermes-agent]
---

# Hermes Gateway — Multi-Profile Management

## When to Use
- User asks to start all Hermes gateways / "подними все гейты" / bring up every profile.
- User runs multiple profiles (e.g. default + godmodecoder + reports) and only `default` auto-starts.
- A gateway shows as "running" but Telegram never connects — suspect the shared-token conflict below.

When the user runs more than one Hermes profile (each with its own Telegram/Discord
bot, memory, and sessions), the single `hermes-gateway.service` systemd unit only
covers the **default** profile. The other profiles need to be started separately,
and they are NOT auto-started by `hermes gateway start`.

## Key commands

```bash
hermes gateway list                 # shows every profile + PID/status
hermes gateway status               # status of the default systemd unit
hermes gateway stop                 # stops ONLY the default unit
hermes gateway start                # starts ONLY the default unit (NO --profile flag!)
hermes --profile <name> gateway run # foreground run of a specific profile
```

**CRITICAL:** `hermes gateway start` does NOT accept `--profile`. To bring up a
non-default profile you must run it in the foreground/background yourself:

```bash
hermes --profile godmodecoder gateway run      # foreground (Ctrl+C to stop)
# or backgrounded:
nohup hermes --profile godmodecoder gateway run >~/hermes/logs/gateway-godmodecoder.log 2>&1 &
```

The default profile has no `--profile` flag because its `HERMES_HOME` is
`~/.hermes` (not `~/.hermes/profiles/default`). Start it with plain
`hermes gateway run` (no flag).

## Where profiles live

- `default`   → `~/.hermes`            (HERMES_HOME=/home/thomas/.hermes)
- `<name>`    → `~/.hermes/profiles/<name>`

Per-profile systemd units exist when installed:
`~/.config/systemd/user/hermes-gateway.service` (default) and
`~/.config/systemd/user/hermes-gateway-<name>.service` (others).

## One-script startup (all profiles)

See `templates/start-all-gateways.sh` — a ready-to-use script that discovers every
profile under `~/.hermes/profiles/`, plus `default`, skips any already running,
and background-launches the rest. Install it to `~/.hermes/scripts/` and run
`bash ~/.hermes/scripts/start-all-gateways.sh`.

## PITFALL — shared Telegram token conflict

Two gateway profiles CANNOT both connect to Telegram with the **same bot token**.
The second one fails with:

```
✗ telegram failed to connect
Gateway started with no connected platforms — 1 platform(s) queued for retry:
telegram: Telegram bot token already in use by the '<other>' profile gateway (PID ...).
Stop that gateway first (hermes --profile <other> gateway stop).
```

Symptom: the process is "running" (PID listed) but its log shows no platforms
connected, just a retry loop.

**Fixes (pick one):**
1. Give the conflicting profile its OWN Telegram bot (own token in
   `~/.hermes/profiles/<name>/.env`). Then both run in parallel, no conflict.
2. If the profile only *sends* reports into the same chat/topic as `default`,
   leave it stopped and let `default` deliver. Don't run it as a separate bot.
3. Disable Telegram in the conflicting profile's config so it doesn't try to
   claim the token.

Always verify with `hermes gateway list` AND a quick `grep -i telegram
~/.hermes/logs/gateway-<name>.log | tail` — "running" ≠ "connected".

## Verification checklist

- [ ] `hermes gateway list` shows every expected profile with a PID
- [ ] Each profile's log shows `Connecting to Telegram (attempt N/8)…` and NOT a
      "token already in use" error
- [ ] Restart behaviour: `hermes gateway stop` only kills default; re-run the
      script (or the per-profile unit) for the others
