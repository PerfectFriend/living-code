# File-report delivery pipeline (MD → PNG → Telegram document)

Recipe for delivering role/agent reports per the standing rule: write the report to an MD file, then send the FILE to the topic, plus a preview image. Text-only delivery is the fallback, not the default.

## 1. Write the MD report

- Path: `<reports_dir>/<role-slug>-<YYYYMMDD-HHMM>.md`.
- Header: `# Отчёт — <role>`, then a meta line (`**Модель:** … · **Когда:** DD.MM.YYYY HH:MM`), a `---`, then the structured body.
- Extract the structured body from the agent's stdout: locate the report contract block (known section headers) and cut at known service footers; if no contract found, fall back to the last ~3500 chars so a report always exists.

## 2. Direct Bot API sender (the workhorse)

`hermes send` works interactively but in cron-spawned contexts may lack the bot token or the gateway may hold the polling connection. The reliable sender is a small direct-Bot-API script (in this deployment: `~/LivingCode/orchestration/scripts/tg_send.py`, ~100 lines, stdlib only):

- `sendMessage` / `sendDocument` / `sendPhoto` via multipart POST to `https://api.telegram.org/bot<token>/<method>`.
- CLI: `tg_send.py "text"`, `tg_send.py MEDIA:/path/file "caption"` (sendDocument), `tg_send.py PHOTO:/path.png "caption"` (sendPhoto).
- Target via env: `TG_CHAT_ID` (default `-1004431090317`), `TG_THREAD_ID` (default `252`).
- Prints `message_id` on success and exits 0 only on `ok:true` — assert on the exit code.
- If the deployment lacks such a script, recreate it: multipart boundary upload, ~60 s timeout, no external deps.

### Token and bot identity

- Token resolution order matters: explicit `TG_BOT_TOKEN` env wins, then profile .env files in a fixed order. In multi-profile deployments the auto-order may resolve to the WRONG bot — when sender identity matters, pass `TG_BOT_TOKEN` explicitly, read at runtime from the intended profile's `~/.hermes/profiles/<name>/.env`. Never print, log, or embed the token.
- Map profiles to bots once per session: for each candidate .env read `TELEGRAM_BOT_TOKEN` and call `GET /getMe`; the response's `username`/`first_name` tells you which bot it is. This is also the token-liveness check.

## 3. PNG preview (headless chromium)

- Wrap the body in a self-contained HTML (template: `templates/report-preview.html`) — no network fonts, dark GitHub-style theme, fixed ~932 px content width.
- Render: `chromium --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --hide-scrollbars --screenshot=<png> --window-size=1000,<h> file://<html>` with `h = max(900, min(8000, 320 + 26 × (newlines + 12)))`.
- Accept the PNG only if it exists and is > 5 KB; otherwise skip the preview (the document alone satisfies the rule).
- `CHROME_BIN` env overrides the binary; fall back through chromium → google-chrome → chromium-browser.

## 4. Send sequence and retries

1. `sendDocument(MD, caption="<role> — отчёт слота · <model>")`.
2. sleep 2 s; `sendPhoto(PNG, caption="превью — <role>")`.
3. On `429 Too Many Requests`: retry once after ~5 s. Do not retry on 4xx other than 429 (that is a config/caption problem, not throttling).
4. If the document channel fails entirely: compact text fallback (≤3500 chars + header), via the Bot API sender or `hermes send --to telegram:<chat>:<topic>`.
5. Log each step's outcome honestly (`доставлено` / `не ушло: <reason>`); never raise into the run.

## 5. Wiring into a role engine

- Hook delivery at the ENGINE (single funnel all roles pass through), gated by an optional env target so individual wrappers can override the destination; default to the standing target topic.
- Wrapper exports only the role label (e.g. `LIVING_CODE_ROLE`) — that becomes the report title. Engine defaults keep sleeping wrappers delivering too.
