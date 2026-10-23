---
name: send-report-to-bot
description: "Send markdown reports as Telegram document attachments"
category: autonomous-ai-agents
tags: [telegram, hermes, document, report, attachment]
---

# Send Document to Telegram Bot via Hermes

## Rules
1. **ALWAYS send reports as document attachments (MEDIA:), never as plain text.** Large text messages get flagged as spam and risk bot ban.
2. **ALL reports must be in Russian language only.** No English reports.

## Command
```bash
hermes send --to telegram:-1004431090317:252 "MEDIA:/absolute/path/to/report.md"
```

## Configuration (in ~/.hermes/.env)
```bash
TELEGRAM_BOT_TOKEN=8853927147:AAEMytN7FG6ycY-gFB2z1LvRs51HBRqSDXk
TELEGRAM_HOME_CHANNEL=-1004431090317  # Group ID (from t.me/c/4431090317)
TELEGRAM_CRON_THREAD_ID=252  # Forum topic ID for reports
TELEGRAM_HOME_CHANNEL_THREAD_ID=252
TELEGRAM_ALLOWED_USERS=143293811
```

## Command
```bash
hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:/absolute/path/to/report.md"
```

**Профиль обязателен.** В профиле `default` телеграм-гейтвей не настроен (в его `~/.hermes/.env` `TELEGRAM_BOT_TOKEN` закомментирован, с пометкой «moved to profile 'cathedral'»); `hermes send --to telegram:…` оттуда падает с «Platform 'telegram' is not configured». Рабочий токен и группа живут в профиле `cathedral`.

## Pitfalls
- **Не отправлять несколько файлов в цикле `for`.** Второй-третий вызовы внутри одного bash-цикла возвращают `No deliverable text or media remained after processing MEDIA tags` (exit 0!) — файл просто не уходит. Отправлять по одному вызову на сообщение, при массовой отправке — с `sleep 3` между ними.
- Успех — слово `sent` в выводе; молчаливый «успех» без `sent` означает, что вложение не доехало, и это надо перепроверить.

## Anti-Patterns (NEVER DO)
- ❌ `hermes send --to telegram "huge text content..."`
- ❌ `hermes send --to telegram --file /path/report.md` (sends as text, not attachment)
- ❌ Any plain text message over ~1000 chars

## Verification
- Command returns: `Sent to telegram home channel (chat_id: 143293811)` with exit code 0
- Telegram receives a downloadable `.md` file, not a text message