---
name: hermes-gateway-management
description: Use when managing Hermes Agent gateway profiles and bots.
---

# Hermes Gateway Management

Manage Hermes Agent messaging gateways: start/stop all profiles, debug startup failures, handle per-profile Telegram bots.

## When to use
- User says "подними гейтвей", "запусти все гейты", "гейтвей упал", "не работает бот".
- Need to bring up more than one profile (default + godmodecoder + reports, etc.).
- Gateway log shows "token rejected", "already running", "no connected platforms".

## Key facts
- Gateway is a systemd **user** service: `hermes-gateway.service` in `~/.config/systemd/user/`.
- Profile list lives in `~/.hermes/profiles/<name>/`; `default` profile lives in `~/.hermes/` directly (no subdir).
- `hermes gateway run` accepts `--profile <name>`; `hermes gateway start` does NOT take a profile (it only manages the default systemd unit). To run a non-default profile you must spawn `hermes --profile <name> gateway run` directly (or via a per-profile systemd unit like `hermes-gateway-godmodecoder.service`).
- Per-profile env/state: each profile has its own `.env`, `config.yaml`, and `gateway.pid` under its profile dir.

## Startup commands
- Single default gateway: `hermes gateway start` (or `restart` / `stop`).
- All profiles at once: use `scripts/start-all-gateways.sh` (spawns each profile as a background nohup process, logs to `~/.hermes/logs/gateway-<profile>.log`).
- Custom profile in foreground: `hermes --profile <name> gateway run` (add `--replace` to auto-kill a stale instance).
- Check status: `hermes gateway list` → shows each profile + PID + running/stopped.

### Sending via a specific profile
Telegram delivery targets a chat in a profile. Use `--profile <name>` so the right bot token and thread are used:
```bash
hermes send --profile cathedral --to telegram:-1004431090317:252 "MEDIA:<path>"
```
Without `--profile`, Hermes uses the default profile's token; if the target chat belongs to a different profile's bot, the send hangs or fails.

### No self-restart from inside the gateway
`hermes gateway stop` and `hermes gateway restart` are blocked when invoked from within the gateway process itself (SIGTERM propagates to the caller). **Fix:** kill the gateway PID externally (`kill <pid>` from a separate shell), then `hermes gateway start`. Never attempt `stop`/`restart` from a command the gateway is executing.

## CRITICAL PITFALL: Telegram token conflict
Each Telegram **bot token** can only be connected by ONE gateway at a time. If two profiles share the same `TELEGRAM_BOT_TOKEN`, the second fails with:
`telegram: Telegram bot token already in use by the 'default' profile gateway (PID ...)`
or (if the token itself is wrong) `telegram: Telegram bot token rejected`.
**Fix:** every profile that is its own bot must have a UNIQUE token in its own `.env`. To add a new bot: create it via @BotFather, put its token in that profile's `.env`, then start. See `references/telegram-token-conflict.md`.

## CRITICAL PITFALL: stale PID file blocks restart
If a gateway crashed, its `gateway.pid` may point at a dead PID. `hermes --profile <name> gateway run` then prints "Gateway already running (PID X)" and exits. **Fix:** `rm -f <profile_dir>/gateway.pid` then re-run, or use `gateway run --replace`.

## Sending a test message to verify a bot is alive
Use the Bot API directly (token read from the profile's `.env` at runtime — never print the token). Minimal: `GET https://api.telegram.org/bot<TOKEN>/getMe` returns the bot username (proves token is real, not masked). `sendMessage` to `TELEGRAM_HOME_CHANNEL` (+ `message_thread_id` if a topic). See `references/telegram-token-conflict.md` for the probe script.

## Mapping profiles to bot identities
The user may refer to a bot by its BotFather name while profile dirs carry unrelated names — profile name ≠ bot name. To find which profile owns which bot: read `TELEGRAM_BOT_TOKEN` from every candidate .env (`~/.hermes/.env` for the default profile + each `~/.hermes/profiles/<name>/.env` — the default one is easy to forget) and call `GET api.telegram.org/bot<token>/getMe`; the response's `username`/`first_name` is the bot's identity. Read tokens at runtime only — never print or log them. A successful getMe also proves the token is live; 401 means dead/revoked.

## Making a profile INTERACTIVE (bot answers commands, not just sends reports)
A profile gateway that only delivers cron reports will silently IGNORE incoming user messages unless configured as a full agent. Checklist for "reports бот не видит мои ответы / молчит на команды":
1. `.env` of the profile MUST contain `TELEGRAM_ALLOWED_USERS=<user_id>` — without it the gateway filters out the user's messages (bot receives nothing).
2. Profile needs its own `config.yaml` (`~/.hermes/profiles/<name>/config.yaml`) with an LLM provider (e.g. `model: {default: hy3-free, provider: opencode-free}`) — no config = agent has no model = bot never replies even though polling works.
3. `TELEGRAM_HOME_CHANNEL=<user_id>` for DM delivery; leave `TELEGRAM_HOME_CHANNEL_THREAD_ID` empty for personal chat (topics only exist in groups).
4. Config changes require a gateway RESTART to take effect: kill the profile's PID from `<profile>/gateway.pid` + its parent wrapper shell, then re-run `start-all-gateways.sh`. Verify with `hermes gateway list` and by tailing `~/.hermes/logs/gateway-<profile>.log` ("Connecting to Telegram (attempt 1/8)" → poller up; test via Bot API sendMessage probe).

## Restart gotchas
- Killing/restarting gateway processes is an APPROVAL-gated action: `pkill -f "hermes gateway run"` matches the agent's own ancestry and can SIGTERM the session itself (exit -15). Prefer killing specific PIDs from each profile's `gateway.pid` + the `bash -lic ... gateway run --replace` wrapper, then relaunch via script.
- Startup warning "Stale systemd unit detected: TimeoutStopSec=90s but drain_timeout=180s" is non-blocking; fix later with `hermes gateway install --force`.
- After mass restart, Telegram connect can take ~30-60s per gateway before the log shows activity — don't declare failure too early.

## User-correction note (embedded workflow)
The agent once falsely told the user "I can't write tokens to .env because the tool masks secrets". This is WRONG. `write_file`/`patch` mask secrets only in the **terminal/display output** (shown as `***`), NOT in the actual file contents. Tokens written via terminal Python (`open().write()`) land in the file cleanly. To verify a token is real (not `***`), call `getMe` via the Bot API — it returns the bot username. Do not refuse to write credentials; write them via terminal and verify with `getMe`.

## When the gateway cannot self-restart — bypass via Bot API
`hermes gateway stop` and `hermes gateway restart` are blocked when invoked from within the gateway process itself (SIGTERM propagates to the caller, exit -15). If you need to change a bot token or profile and the gateway won't restart:
1. Kill the gateway PID externally from a separate shell (never from a command the gateway is executing).
2. Start again: `hermes gateway start` (default profile) or `hermes --profile <name> gateway run` (non-default profile).
3. OR bypass the gateway entirely: deliver reports via `curl` + Telegram Bot API directly (`POST https://api.telegram.org/bot<TOKEN>/sendDocument` with `-F document=@<file>`). This is the working delivery path when the gateway is blocked; do not fall back to `hermes send` which will hang or fail.

## GodModeCoder bot as report delivery target
When the user wants all Living Code reports through the GodModeCoder bot instead of Cathedral:
1. Put the GodModeCoder token in the profile's `.env`: `TELEGRAM_BOT_TOKEN=<godmodecoder_token>` (never print the token; verify with `GET /getMe` via Bot API).
2. Set `TELEGRAM_HOME_CHANNEL=-1004431090317` and `TELEGRAM_HOME_CHANNEL_THREAD_ID=252` in that profile's `.env` (the group/topic for reports).
3. Start that profile's gateway OR bypass it entirely via Bot API curl.
4. In all role prompts and wrapper scripts: replace `hermes send --to telegram ... MEDIA:<path>` with `curl ... sendDocument ... -F document=@<path> -F chat_id=<chat> -F message_thread_id=<thread>`.
5. Delete every `hermes send` reference from active code; only historical `.patch`/`.orig` files may keep it.

## Telegram rate limit (429) handling
When Telegram returns `{"ok":false,"error_code":429,"parameters":{"retry_after":N}}`:
- Wait exactly `retry_after` seconds before the next request; never burst-send.
- Send one file/document at a time, with a pause between requests (e.g. 20s).
- If a send fails with 429, retry the same document after the wait — do not skip it.

## CRITICAL PITFALL: flaky systemd-resolved DNS → fatal Telegram adapter error → unclean gateway exit
When the system resolver (systemd-resolved stub 127.0.0.53) intermittently fails upstream, `api.telegram.org` lookups return `Temporary failure in name resolution`. During such an outage the Telegram adapter's `updater.stop()` misses the network-recovery deadline and the gateway logs `Fatal telegram adapter error (telegram_network_error)` and exits uncleanly — the next start records `previous_unclean_exit` in `~/.hermes/logs/gateway-exit-diag.log` and `exited UNCLEANLY` in the lifecycle_ledger. Diagnose crash history by counting those tags in the exit-diag log and grepping gateway.log for the fatal adapter line.
**Fix:** pin the endpoints in `/etc/hosts` (`files` wins over `dns` in nsswitch): `149.154.166.110 api.telegram.org` plus the current CloudFront IPs for `integrate.api.nvidia.com` (get them via `dig +short @8.8.8.8 <host>`). Editing /etc/hosts needs interactive sudo — piping into `sudo tee` from a non-TTY shell fails auth; run sudo from an interactive shell or hand the block to the user.

## Memory pressure from cron children inside the gateway cgroup
`systemctl --user status hermes-gateway` shows the cgroup Memory line (drop-ins set MemoryHigh/MemoryMax) and the process tree: external cron workers and their builds (e.g. Gradle daemons) run as children of the gateway and share its cgroup. Heavy cron children push the gateway to `Agent cache pressure: anon RSS … over budget` (gateway.log) and system-wide swap pressure — a contributor to hangs and unclean kills. When diagnosing slowness, check this Memory line and `free -h` before blaming the model provider; provider-side stream stalls (ReadTimeout / "Stream stale … Killing connection") are a separate, provider-caused class that the client already retries.