---
name: telegram-reporting
description: Send reports to Telegram topic/chat via Hermes
version: 1
author: Hermes Agent
license: MIT
---
# Telegram Reporting Skill

## When to Use
Use when you need to send a report or message to a specific Telegram topic/chat via Hermes, especially for autonomous progress updates, test results, or development logs.

## Steps
1. **Verify configuration**: Ensure Telegram bot is set up in `~/.hermes/config.yaml` with correct `bot_token` and `allowed_chats` includes the target chat ID.
2. **Determine target**: Use format `telegram:<chat_id>:<topic_id>` for topics, or `telegram:<chat_id>` for chats. Obtain chat_id and topic_id from user or config.
3. **Prepare message**: Keep it concise, in Russian informal tone (братик), no fluff, no fake completion marks. Include key progress, results, and any relevant file paths.
4. **Send via Hermes**: Run `hermes send --to telegram:<chat_id>:<topic_id> "Your message"`. If `hermes send` cannot reach the Telegram bot — the gateway holds the polling connection and cannot restart itself from inside its own process (`hermes gateway restart`/`stop` are blocked from within the gateway), or the cron profile lacks `TELEGRAM_BOT_TOKEN` — bypass the gateway entirely: call the Telegram Bot API directly with `curl -s -X POST "https://api.telegram.org/bot<token>/sendDocument" -F chat_id=<chat_id> -F message_thread_id=<topic_id> -F caption=<caption> -F document="@<path>"`. Use the token from the intended bot's profile `.env` (read at runtime, never print).
5. **Verify success**: For `hermes send`, check output for "sent". For direct Bot API calls, assert `ok:true` and `message_id` in the JSON response — exit code 0 or absence of exception is not proof of delivery. After every file edit (patch/write), verify the result: `py_compile` for Python, re-read the changed lines for text/config, check API response `ok:true`. An unverified edit is treated as a false claim.
6. **Log locally**: Optionally append a copy to a local log file (e.g., `~/forge-history.md`) for records.
7. **Repeat**: For periodic updates, integrate into cron or autonomous loop with appropriate intervals.

## Report-file delivery (owner's standing rule)

Role/agent reports (coders, auditors, autonomous-loop roles) are NOT delivered as bare text. Standing rule: FIRST write the report to a Markdown file, THEN send the file itself to the target topic as a document, plus a rendered PNG preview.

1. Write `<role>-<YYYYMMDD-HHMM>.md` into the reports dir: header (role, model, when), then the structured report body.
2. Render a preview PNG: wrap the body in a self-contained dark-theme HTML and run headless chromium — `chromium --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --hide-scrollbars --screenshot=<png> --window-size=1000,<h> file://<html>` with `h ≈ 320 + 26 × line_count` (clamp 900..8000). Preview is optional — skip silently if no chromium.
3. Send the document, then the photo, via the direct Bot API (recipe: `references/file-report-delivery.md`, HTML shell: `templates/report-preview.html`). The Bot API pattern survives cron contexts where `hermes send` has no token, returns `ok:true`/`message_id` you can assert on, and carries files.
4. If the document send fails, fall back to a compact text message (≤3500 chars) via `hermes send` or plain sendMessage.
5. Delivery failure must never crash the run — catch, log an honest label, continue.

### Файлы > 50 МБ: MTProto через Telethon (Bot API режет)

Bot API `sendDocument` отвечает `413 Request Entity Too Large` на файлах >50 МБ. Клиентский протокол Telegram (MTProto) лимита не имеет — отправляй через Telethon:

1. Venv с Telethon (изолированно, не в глобальный Python): `/home/thomas/build/bin/python3.12 -m venv ~/.hermes/installs/tg-mtproto/venv && ~/.hermes/installs/tg-mtproto/venv/bin/pip install telethon`.
2. Credentials лежат в `~/.hermes/secrets/tg_mtproto.env` (600, вне git): `TG_API_ID`, `TG_API_HASH`, `TG_PHONE`. Session-файл — `~/.hermes/secrets/nexx_mtproto.session`. Значения не печатать в чат/логи.
3. Скрипт отправки: `~/Projects/TGSend/tg_send_file.py <path> [caption] [chat_id] [topic_id]`. Первый запуск требует кода из Telegram: процесс запускать с `pty=true`, код вводить через `process_manage(action='submit')`. Код живёт ~2 минуты — если протух (`PhoneCodeExpiredError`), перезапускать процесс и запрашивать новый.
4. В форуме-топике передавать `reply_to=<topic_id>` — это работает и для отправки файла, и для топика.
5. В группе может быть включён slow mode: `SlowModeWaitError` сообщает, сколько секунд ждать. Отправщик должен сам ждать и повторять (в `tg_send_file.py` это реализовано: до 4 попыток, ожидание FloodWait и slow mode).
6. Проверка доставки — чтением сообщения обратно: `~/Projects/TGSend/tg_verify.py <message_id>` печатает `chat`, `reply_to`, `topic_ok`, `file`, `size`. Успех = `ok:true`/`SENT id=` в выводе отправки И подтверждение чтением.
7. **Аудио шлётся как voice note по умолчанию**: `tg_send_file.py` для `.ogg/.mp3/.wav/.m4a` ставит `voice_note=True` (играется прямо в чате); `TG_VOICE=0` возвращает старое поведение (файл документом).

**Bot API token может быть отозван** (ответ `Unauthorized` на любой вызов) — тогда весь Bot API мёртв, и единственный путь доставки — MTProto-отправка выше (сеанс в `~/.hermes/secrets/tg_mtproto.env`). Не пытайся чинить отозванный токен перезапуском gateway.

### Direct curl Bot API delivery (gateway bypass)

When hermes send is unreachable (gateway cannot restart itself, cron profile missing token), use inline curl against the Telegram Bot API — no external deps, survives cron contexts:

TG_TOKEN=<read from intended profile .env at runtime>
TG_CHAT=-1004431090317
TG_THREAD=252
CAPTION=<role> — отчёт слота · <model>
curl -s -X POST "https://api.telegram.org/bot$TG_TOKEN/sendDocument" \
  -F chat_id="$TG_CHAT" \
  -F message_thread_id="$TG_THREAD" \
  -F caption="$CAPTION" \
  -F document="@/path/to/report.md"

Parse the JSON response: ok:true + message_id = delivered. Any other response = failure; log honestly, continue.
Map profile to bot before choosing a token: call GET /getMe with each candidate token; the response username/first_name identifies the bot. Auto token resolution may pick the wrong bot in multi-profile setups.
On HTTP 429 Too Many Requests with retry_after: sleep exactly that many seconds, then retry once. Do not retry immediately — it compounds the backoff.
For PNG preview: sendPhoto with -F document="@/path/to/preview.png", sleep ~2 s between document and photo sends.

## Pitfalls
- **Wrong bot identity in multi-profile setups**: token auto-detection (env var → profile .env files in a fixed order) may resolve to a different bot than the one the report should come from. When the sender identity matters, pass the token explicitly via env from the intended profile's .env — read it at runtime, never print it. Identify which profile owns which bot by probing `GET api.telegram.org/bot<token>/getMe` per profile and reading the returned `username`.
- **429 Too Many Requests** on back-to-back sends (document then photo): sleep ~2 s before the second send and retry once after ~5 s.
- **Verify delivery by exit code / `ok:true`**, not by absence of an exception — a fire-and-forget subprocess that failed looks identical to one that sent.
- **Shell escaping**: Messages containing special characters (like backticks, quotes, dollar signs) may break the command. Use plain text without shell metatypes.
- **File paths in message**: Including paths like `/home/thomas/forge-history.md` can cause "Permission denied" errors because the shell tries to interpret them. Either omit paths or use basenames only.
- **Rate limits**: Telegram may throttle if sending too frequently; respect minimum intervals (e.g., 30 seconds).
- **Missing config**: If `bot_token` is not set, the send will fail silently; verify via `hermes config get telegram.bot_token`.
- **Cron context**: `hermes send` from a cron profile can lack `TELEGRAM_BOT_TOKEN` (the token lives in the profile env, not the global one) — a send verified interactively may still fail when cron runs it. In cron-spawned code check the return code (not just absence of an exception) and, on missing token, fall back to the Bot API directly (`POST api.telegram.org/bot<token>/sendMessage`).
- **Message length**: Telegram rejects messages over 4096 chars and `hermes send` does not split — cap or split long reports yourself (a ~3500-char tail with a header leaves safe margin).
- **Topic vs chat**: Ensure you include `:<topic_id>` if sending to a topic; otherwise message goes to chat main thread.

## References
- See `references/file-report-delivery.md` for the MD→PNG→document pipeline: Bot API sender pattern (multipart, MEDIA:/PHOTO: prefixes, target env), token/bot-identity mapping across profiles, renderer flags.
- See `references/hermes-send-command.md` for detailed examples of `hermes send` usage.
- See `references/telegram-format.md` for guidance on Russian informal tone and concise messaging.

## Examples
```bash
# Send a simple progress update
hermes send --to telegram:143293811:252 "Цикл 7 complete: Dynamic position sizing and risk models implemented"

# Send a message with a result file reference (use basename only)
hermes send --to telegram:143293811:252 "Отчёт сохранён в forge-history.md"
```