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
TELEGRAM_BOT_TOKEN=[REDACTED]
TELEGRAM_HOME_CHANNEL=-1004431090317  # Group ID (from t.me/c/4431090317)
TELEGRAM_CRON_THREAD_ID=252  # Forum topic ID for reports
TELEGRAM_HOME_CHANNEL_THREAD_ID=252
TELEGRAM_ALLOWED_USERS=143293811
```

## Command
```bash
hermes send --to telegram:-1004431090317:252 "MEDIA:/absolute/path/to/report.md"
```
This delivers to the group -1004431090317 in topic 252.

## Anti-Patterns (NEVER DO)
- ❌ `hermes send --to telegram "huge text content..."`
- ❌ `hermes send --to telegram --file /path/report.md` (sends as text, not attachment)
- ❌ Any plain text message over ~1000 chars

## Verification
- Command returns: `Sent to telegram home channel (chat_id: 143293811)` with exit code 0
- Telegram receives a downloadable `.md` file, not a text message