# Telegram Bot API — verification recipe for the NeXXus monitor

Use when a monitor notification / `tg_send_test_cmd` «doesn't arrive». Goal: separate "Bot API side is broken" from "monitor process never sent / is unconfigured".

## 1. Direct Bot API check (never print the token)

```bash
TOKEN=$(cat ~/.hermes/secrets/cathedral_bot_token)   # do NOT echo $TOKEN
CHAT=$(cat ~/.hermes/secrets/nexxus_chat_id)
curl -s --max-time 10 "https://api.telegram.org/bot$TOKEN/getMe" | head -c 200
# expect: {"ok":true,"result":{"id":...,"username":"..._bot",...}}
curl -s --max-time 10 -X POST "https://api.telegram.org/bot$TOKEN/sendMessage" \
  -H 'Content-Type: application/json' \
  -d "{\"chat_id\":\"$CHAT\",\"text\":\"diag\",\"parse_mode\":\"HTML\"}"
# expect: {"ok":true,"result":{"message_id":N,...}}
```

Env overrides win over the files: `NEXXUS_TG_BOT_TOKEN`, `NEXXUS_TG_CHAT_ID`. A .desktop-launched monitor has NO env — it reads the files under `$HOME/.hermes/secrets/`.

## 2. Monitor-side resolution (telegram.rs)

`TelegramBot::new()`: env first → `~/.hermes/secrets/cathedral_bot_token` → `~/.hermes/secrets/nexxus_chat_id`. `is_configured()` = both present and non-empty after trim. Every `notify_*` returns `Ok(())` silently when unconfigured; call sites use `let _ = …`. So:

- no message + no error anywhere ⇒ either unconfigured (silent no-op) or an old binary without the wiring;
- `tg_send_test_cmd` is the only path that surfaces the `Err` to the UI — use it and read the error string.

## 3. Checklist when a notification is missing

1. Step 1 above from the same host/user: getMe 200 + sendMessage 200 = Bot API fine.
2. Secret files exist, mode 600, readable by the session user; `$HOME` in the .desktop session is the same home.
3. Running monitor binary mtime (`~/build/cache/cargo-target-nexxus/release/nexxus-desktop`) is after the last build — kill and relaunch from the .desktop if not.
4. reqwest client in telegram.rs has `connect_timeout(5s)` + `timeout(10s)` — a missing timeout turns any Telegram stall into a hung shutdown, not just a missing message.
