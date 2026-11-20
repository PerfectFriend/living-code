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
The bot token and group ID live in the `cathedral` profile env (`~/.hermes/profiles/cathedral/.env`), NOT in any skill, chat, log, or git — never copy real tokens into documentation. The `default` profile has no working telegram delivery for MEDIA: `hermes send --to telegram:… "MEDIA:…"` from `default` exits 0 but returns «No deliverable text or media remained after processing MEDIA tags» — the attachment is silently NOT sent. Always use the cathedral profile.

```bash
# profile is mandatory — working invocation:
hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:/absolute/path/to/report.md"
# target: telegram:<chat_id>:<topic_id>, topic 252 = phase reports
```

## Pitfalls
- **Не отправлять несколько файлов в цикле `for`.** Второй-третий вызовы внутри одного bash-цикла возвращают `No deliverable text or media remained after processing MEDIA tags` (exit 0!) — файл просто не уходит. Отправлять по одному вызову на сообщение, при массовой отправке — с `sleep 3` между ними.
- Успех — слово `sent` в выводе; молчаливый «успех» без `sent` означает, что вложение не доехало, и это надо перепроверить.
- **Вызывать только из обычного `terminal`, обёрнутым в `timeout 60`** — `hermes send` способен зависать бесконечно; внутри `execute_code` такой вызов блокирует kernel до 300-секундного таймаута и состояние kernel теряется. Ожидаемый вывод: `sent`.
- **Не смешивать отправку отчёта с деструктивными командами (`pkill`, `rm`) в одной `&&`-цепочке** — такая цепочка попадает под запрос подтверждения пользователя и по таймауту не выполняется целиком (ни отчёт не уходит, ни сервер не гасится). Отправку отчёта и `pkill` делать отдельными короткими командами.
- **Отчёт, который уже лежит в репозитории, отправляй ОТТУДА** — если каноническая копия в `docs/audits/` (или рядом с кодом), шли `MEDIA:` этого пути, а не отдельной копии из `.hermes/reports/`: две копии разъезжаются, и получатель читает устаревшую версию. Путь в `MEDIA:` — абсолютный.
- **Топик выбирают по назначению, а не по привычке**: `252` — phase reports (туда идут отчёты по фазам и аудит-брифинги), `23616` — сборки/APK-экспорты. Ошибочный топик = отчёт доставлен, но никто его не читает.
- **Файлы > 50 МБ (APK) через Bot API НЕ ходят** — лимит 50 МБ на файл. Использовать MTProto-скрипт `~/Projects/TGSend/tg_send_file.py` (venv `~/.hermes/installs/tg-mtproto/venv/bin/python3`, session в `~/.hermes/secrets/`); при `OperationalError: database is locked` — клон session рядом в secrets + копия скрипта с подменённым именем (рецепт целиком в скилле `nexx-rust-messenger-client`, reference по сборке и доставке NeXX). Отправки в один топик — строго последовательно, ждать `SENT id=…`.

## Anti-Patterns (NEVER DO)
- ❌ `hermes send --to telegram "huge text content..."`
- ❌ `hermes send --to telegram --file /path/report.md` (sends as text, not attachment)
- ❌ Any plain text message over ~1000 chars

## Verification
- Command returns the single word `sent` with exit code 0. Anything else (or silence) means the attachment did not go through — re-check before claiming success.