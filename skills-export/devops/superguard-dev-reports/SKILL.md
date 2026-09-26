---
name: superguard-dev-reports
description: Use when sending SuperGuard dev reports to Telegram bot.
version: 1
author: Hermes Agent
license: MIT
category: devops
metadata.hermes:
  tags: [superguard, telegram, reporting]
  related_skills: []
---

# SuperGuard development reports via its own Telegram bot

## Trigger
Use when you need to send development status, logs, or test results from SuperGuard to its dedicated Telegram bot (or a specific topic in a supergroup).

## Steps
1. Ensure the SuperGuard bot is running and its token/chat ID are set in `sguard.env`:
   - `SG_TELEGRAM_BOT_TOKEN` – token from BotFather
   - `SG_CHAT_ID` – target chat ID (can be a supergroup chat ID)
   - For topic replies, also note the desired `message_thread_id` (e.g., 252).

2. To send a simple text report:
   ```bash
   curl -s -X POST "https://api.telegram.org/bot${SG_TELEGRAM_BOT_TOKEN}/sendMessage" \
        -d chat_id="${SG_CHAT_ID}" \
        -d text="🛠️ *Отчёт*\\n- Тесты пройдены\\n- Все зелёно" \
        -d parse_mode="Markdown"
   ```

3. If you need to send to a specific topic (e.g., thread 252), add `message_thread_id`:
   ```bash
   curl -s -X POST "https://api.telegram.org/bot${SG_TELEGRAM_BOT_TOKEN}/sendMessage" \
        -d chat_id="${SG_CHAT_ID}" \
        -d message_thread_id=252 \
        -d text="Ваш текст здесь" \
        -d parse_mode="Markdown"
   ```

4. For sending a photo (e.g., a frozen alarm frame):
   ```bash
   curl -s -X POST "https://api.telegram.org/bot${SG_TELEGRAM_BOT_TOKEN}/sendPhoto" \
        -F chat_id="${SG_CHAT_ID}" \
        -F photo@/path/to/frame.jpg \
        -F caption="🚨 Тревога: красная машина" \
        -F parse_mode="Markdown"
   ```

5. To automate from Python inside SuperGuard, use the provided `telegram_bot.py` helper:
   ```python
   from app.services.telegram_bot import send_alert
   await send_alert(chat_id, text, photo_path=None, thread_id=252)
   ```

## Pitfalls
- Forgetting to set `parse_mode` leads to plain text without markdown formatting.
- Using the wrong chat ID (personal vs supergroup) results in messages going to the wrong place.
- Sending large photos without checking size may hit Telegram limits; compress or send as document.
- Not handling `reply_to_message_id` when you want to thread inside a topic (use `message_thread_id` for topic, `reply_to_message_id` for replying to a specific message).

## Verification
- Send a test message using the steps above and confirm it appears in the intended chat/topic.
- Check the bot logs for any errors (`journalctl -u superguard-api -f` or stdout).

## References
- See `references/telegram_api.md` for official Bot API method details.