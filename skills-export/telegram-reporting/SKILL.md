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
4. **Send via Hermes**: Run `hermes send --to telegram:<chat_id>:<topic_id> "Your message"`.
5. **Verify success**: Check output for "sent". If permission denied, ensure the message does not contain file paths that cause shell expansion issues; avoid referencing files directly in the message text.
6. **Log locally**: Optionally append a copy to a local log file (e.g., `~/forge-history.md`) for records.
7. **Repeat**: For periodic updates, integrate into cron or autonomous loop with appropriate intervals.

## Pitfalls
- **Shell escaping**: Messages containing special characters (like backticks, quotes, dollar signs) may break the command. Use plain text without shell metatypes.
- **File paths in message**: Including paths like `/home/thomas/forge-history.md` can cause "Permission denied" errors because the shell tries to interpret them. Either omit paths or use basenames only.
- **Rate limits**: Telegram may throttle if sending too frequently; respect minimum intervals (e.g., 30 seconds).
- **Missing config**: If `bot_token` is not set, the send will fail silently; verify via `hermes config get telegram.bot_token`.
- **Topic vs chat**: Ensure you include `:<topic_id>` if sending to a topic; otherwise message goes to chat main thread.

## References
- See `references/hermes-send-command.md` for detailed examples of `hermes send` usage.
- See `references/telegram-format.md` for guidance on Russian informal tone and concise messaging.

## Examples
```bash
# Send a simple progress update
hermes send --to telegram:143293811:252 "Цикл 7 complete: Dynamic position sizing and risk models implemented"

# Send a message with a result file reference (use basename only)
hermes send --to telegram:143293811:252 "Отчёт сохранён в forge-history.md"
```