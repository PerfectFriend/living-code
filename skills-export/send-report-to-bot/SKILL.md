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
# always with the profile — see Configuration below for why:
hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:/absolute/path/to/report.md"
```

## Configuration
The bot token and group ID live in the `cathedral` profile env (`~/.hermes/profiles/cathedral/.env`), NOT in any skill, chat, log, or git — never copy real tokens into documentation. In the `default` profile the telegram gateway is not configured (`TELEGRAM_BOT_TOKEN` commented out there, «moved to profile 'cathedral'»); `hermes send --to telegram:…` from `default` fails with «Platform 'telegram' is not configured».

```bash
# profile is mandatory — working invocation:
hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:/absolute/path/to/report.md"
# target: telegram:<chat_id>:<topic_id>, topic 252 = phase reports
```

## Pitfalls
- **Не отправлять несколько файлов в цикле `for`.** Второй-третий вызовы внутри одного bash-цикла возвращают `No deliverable text or media remained after processing MEDIA tags` (exit 0!) — файл просто не уходит. Отправлять по одному вызову на сообщение, при массовой отправке — с `sleep 3` между ними.
- Успех — слово `sent` в выводе; молчаливый «успех» без `sent` означает, что вложение не доехало, и это надо перепроверить.

## Anti-Patterns (NEVER DO)
- ❌ `hermes send --to telegram "huge text content..."`
- ❌ `hermes send --to telegram --file /path/report.md` (sends as text, not attachment)
- ❌ Any plain text message over ~1000 chars

## Verification
- Command returns the single word `sent` with exit code 0. Anything else (or silence) means the attachment did not go through — re-check before claiming success.